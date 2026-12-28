"""Vues du WebSIG Thiès Nord (cours GeoDjango §11-12 : GeoJSON + Leaflet)."""

import json
import urllib.error
import urllib.request

from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import SignalementForm
from .models import Commune, Quartier, Signalement, Voirie


def carte(request):
    """Page principale : carte interactive Leaflet de Thiès Nord."""
    commune = Commune.objects.first()
    centre = [14.805, -16.924]
    if commune is not None:
        c = commune.geom.centroid
        centre = [c.y, c.x]  # Leaflet attend [latitude, longitude]
    return render(
        request,
        "sig_app/carte.html",
        {
            # Chaînes formatées avec un point décimal : en locale "fr",
            # Django écrirait 14,807... ce qui casserait le JavaScript.
            "centre_lat": f"{centre[0]:.6f}",
            "centre_lon": f"{centre[1]:.6f}",
            "statuts": Signalement.Statut.choices,
            "types": Signalement.TypeDepot.choices,
            "quartiers": Quartier.objects.all(),
        },
    )


def _feature_signalement(sig):
    """Un signalement -> une Feature GeoJSON (sans le téléphone : donnée privée)."""
    try:
        photo_url = sig.photo.url if sig.photo else None
    except ValueError:
        photo_url = None
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [sig.geom.x, sig.geom.y]},
        "properties": {
            "id": sig.pk,
            "type_depot": str(sig.type_depot),
            "type_libelle": sig.get_type_depot_display(),
            "statut": str(sig.statut),
            "statut_libelle": sig.get_statut_display(),
            "description": sig.description,
            "quartier": sig.quartier.nom if sig.quartier else "",
            "date": sig.date_signalement.strftime("%d/%m/%Y") if sig.date_signalement else "",
            "photo": photo_url,
            "detail_url": f"/signalement/{sig.pk}/",
        },
    }


def signalements_geojson(request):
    """API GeoJSON des signalements, filtrable (?statut=&type_depot=&quartier=)."""
    qs = Signalement.objects.select_related("quartier", "commune").all()
    statut = request.GET.get("statut")
    if statut:
        qs = qs.filter(statut=statut)
    type_depot = request.GET.get("type_depot")
    if type_depot:
        qs = qs.filter(type_depot=type_depot)
    quartier = request.GET.get("quartier")
    if quartier:
        qs = qs.filter(quartier_id=quartier)
    data = {
        "type": "FeatureCollection",
        "features": [_feature_signalement(s) for s in qs],
    }
    return JsonResponse(data)


def _geoj_response(qs, geometry_field="geom", fields=("nom",)):
    from django.core.serializers import serialize

    data = serialize("geojson", qs, geometry_field=geometry_field, fields=fields)
    return HttpResponse(data, content_type="application/geo+json")


def limite_geojson(request):
    return _geoj_response(Commune.objects.all(), fields=("nom", "population"))


def quartiers_geojson(request):
    return _geoj_response(Quartier.objects.all(), fields=("nom", "population"))


def voirie_geojson(request):
    return _geoj_response(Voirie.objects.all(), fields=("nom", "type_voie"))


def signaler(request):
    """Formulaire public (sans compte) : créer un signalement géolocalisé."""
    if request.method == "POST":
        form = SignalementForm(request.POST, request.FILES)
        if form.is_valid():
            sig = form.save(commit=False)
            sig.commune = form.cleaned_data["commune"]
            sig.statut = Signalement.Statut.SIGNALE  # jamais choisi par le citoyen
            sig.save()
            return redirect("detail_signalement", pk=sig.pk)
    else:
        form = SignalementForm()
    return render(request, "sig_app/signalement_form.html", {"form": form})


def tuile_osm(request, z, x, y):
    """Proxy tuiles OpenStreetMap.

    Le navigateur de ce poste est bloqué en 403 par tile.openstreetmap.org
    (politique d'utilisation des tuiles OSM). Le serveur Django récupère
    donc la tuile avec un User-Agent identifiant l'application (conforme
    à la politique OSM, usage éducatif à faible volume) et la renvoie
    au navigateur. Données © OpenStreetMap contributors (ODbL).
    """
    if not (0 <= z <= 19 and 0 <= x < 2**z and 0 <= y < 2**z):
        return HttpResponse("coordonnées de tuile invalides", status=502)
    url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "WebSIG-ThiesNord-L3Geomatique/1.0 "
                "(projet étudiant UIDT, usage éducatif)"
            ),
            "Referer": "https://www.openstreetmap.org/",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            contenu = resp.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        return HttpResponse(f"tuile OSM indisponible : {exc}", status=502)
    reponse = HttpResponse(contenu, content_type="image/png")
    reponse["Cache-Control"] = "public, max-age=86400"
    return reponse


def tableau_de_bord(request):
    """Tableau de bord : statistiques des signalements (agrégations ORM, fiche cours)."""
    import json as _json

    from django.db.models import Count

    qs = Signalement.objects.all()
    total = qs.count()
    resolus = qs.filter(statut=Signalement.Statut.RESOLU).count()

    par_statut = {
        label: qs.filter(statut=code).count()
        for code, label in Signalement.Statut.choices
    }
    par_type = {
        label: qs.filter(type_depot=code).count()
        for code, label in Signalement.TypeDepot.choices
    }
    # annotate/Count : nombre de signalements par quartier (fiche ORM §4)
    par_quartier_qs = (
        Quartier.objects.annotate(nb=Count("signalements"))
        .order_by("-nb", "nom")
    )
    par_quartier = {q.nom: q.nb for q in par_quartier_qs}

    return render(
        request,
        "sig_app/tableau_de_bord.html",
        {
            "total": total,
            "resolus": resolus,
            "taux_resolution": round(resolus * 100 / total) if total else 0,
            "par_statut_json": _json.dumps(par_statut),
            "par_type_json": _json.dumps(par_type),
            "par_quartier_json": _json.dumps(par_quartier),
            "par_quartier": par_quartier_qs,
        },
    )


def detail_signalement(request, pk):
    sig = get_object_or_404(
        Signalement.objects.select_related("quartier", "commune", "traite_par"),
        pk=pk,
    )
    return render(request, "sig_app/detail.html", {"sig": sig})
