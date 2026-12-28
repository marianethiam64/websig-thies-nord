"""Importe les couches GeoPackage de l'étape 2 dans les modèles Django.

 inspired du script `load_admin_limit` du workshop GeoDjango du cours.
Usage :
    python manage.py import_thies_nord
Les fichiers sont lus dans <dossier projet>/../data/thies_nord/*.gpkg
(couches préparées sous QGIS — cours GeoDjango §11).
La commande est relançable : les objets sont mis à jour, pas doublonnés.
"""

import datetime

from django.contrib.gis.gdal import DataSource
from django.contrib.gis.geos import GEOSGeometry
from django.core.management.base import BaseCommand
from django.utils import timezone

from sig_app.models import Commune, Quartier, Signalement, Voirie

TYPE_MAP = {
    "Ordures ménagères": Signalement.TypeDepot.ORDURES,
    "Gravats et décombres": Signalement.TypeDepot.GRAVATS,
    "Déchets plastiques": Signalement.TypeDepot.PLASTIQUES,
    "Vieux meubles et encombrants": Signalement.TypeDepot.ENCOMBRANTS,
}
STATUT_MAP = {
    "signale": Signalement.Statut.SIGNALE,
    "verifie": Signalement.Statut.VERIFIE,
    "en_cours": Signalement.Statut.EN_COURS,
    "resolu": Signalement.Statut.RESOLU,
}


def _geom(ogr_geom):
    """Géométrie OGR (GDAL) -> GEOSGeometry en EPSG:4326."""
    g = GEOSGeometry(ogr_geom.wkb, srid=4326)
    return g


class Command(BaseCommand):
    help = "Importe limite, quartiers, voirie et dépôts de test de Thiès Nord (étape 2)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--data-dir",
            default="../data/thies_nord",
            help="Dossier contenant les fichiers .gpkg (défaut : ../data/thies_nord)",
        )

    def handle(self, *args, **options):
        from pathlib import Path

        data_dir = (Path.cwd() / options["data_dir"]).resolve()

        # 1) Commune (limite) -------------------------------------------------
        ds = DataSource(str(data_dir / "limite_thies_nord.gpkg"))
        lyr = ds[0]
        feat = next(iter(lyr))
        commune, _ = Commune.objects.update_or_create(
            nom="Thiès Nord",
            defaults={
                "source": "OpenStreetMap, relation 13058977 (Commune de Thiès Nord), ODbL",
                "geom": _geom(feat.geom),
            },
        )
        self.stdout.write(f"Commune : {commune} ({Commune.objects.count()} ligne)")

        # 2) Quartiers --------------------------------------------------------
        ds = DataSource(str(data_dir / "quartiers_thies_nord.gpkg"))
        for f in ds[0]:
            Quartier.objects.update_or_create(
                nom=f["name"].as_string(),
                defaults={"commune": commune, "geom": _geom(f.geom)},
            )
        self.stdout.write(f"Quartiers : {Quartier.objects.count()} lignes")

        # 3) Voirie (2680 tronçons : bulk_create) -----------------------------
        Voirie.objects.all().delete()
        ds = DataSource(str(data_dir / "voirie_thies_nord.gpkg"))
        troncons = [
            Voirie(
                nom=f["name"].as_string() or "",
                type_voie=f["highway"].as_string(),
                geom=_geom(f.geom),
            )
            for f in ds[0]
        ]
        Voirie.objects.bulk_create(troncons, batch_size=500)
        self.stdout.write(f"Voirie : {Voirie.objects.count()} tronçons")

        # 4) Dépôts de TEST ----------------------------------------------------
        ds = DataSource(str(data_dir / "depots_test_thies_nord.gpkg"))
        nb = 0
        for f in ds[0]:
            nom = f["nom"].as_string()
            type_depot = TYPE_MAP.get(
                f["type_depot"].as_string(), Signalement.TypeDepot.AUTRE
            )
            statut = STATUT_MAP.get(
                f["statut"].as_string(), Signalement.Statut.SIGNALE
            )
            date_txt = f["date_signalement"].as_string()
            dt = datetime.datetime.strptime(date_txt.replace("/", "-"), "%Y-%m-%d")
            dt = timezone.make_aware(dt)
            quartier_nom = f["quartier"].as_string()
            quartier = Quartier.objects.filter(nom=quartier_nom).first()
            geom = _geom(f.geom)
            sig, _ = Signalement.objects.update_or_create(
                geom=geom,
                defaults={
                    "type_depot": str(type_depot),
                    "statut": str(statut),
                    "telephone": f["telephone"].as_string(),
                    "nom_citoyen": f["nom_citoyen"].as_string(),
                    "description": f["description"].as_string(),
                    "quartier": quartier,
                    "commune": commune,
                },
            )
            # auto_now_add écrase la date à la création : on force ensuite la date de test
            Signalement.objects.filter(pk=sig.pk).update(date_signalement=dt)
            nb += 1
        self.stdout.write(f"Dépôts de test : {nb} points ({Signalement.objects.count()} en base)")

        self.stdout.write(self.style.SUCCESS("Import terminé : OK"))
