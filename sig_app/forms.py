"""Formulaire de signalement citoyen.

Adaptation du `PointForm` du workshop du prof (forms.py) :
ModelForm + LeafletWidget pour saisir le point sur la carte,
auquel on ajoute les champs métier du sujet (type, téléphone, photo, quartier).
"""

from django import forms
from django.contrib.gis.geos import Point
from leaflet.forms.widgets import LeafletWidget

from .models import Commune, Signalement


class SignalementForm(forms.ModelForm):
    class Meta:
        model = Signalement
        fields = [
            "nom_citoyen",
            "telephone",
            "type_depot",
            "description",
            "quartier",
            "photo",
            "geom",
        ]
        widgets = {
            "nom_citoyen": forms.TextInput(attrs={"class": "form-control"}),
            "telephone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ex. 77 123 45 67"}
            ),
            "type_depot": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "quartier": forms.Select(attrs={"class": "form-select"}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "geom": LeafletWidget(
                attrs={"map_height": "350px", "map_width": "100%"}
            ),
        }
        labels = {
            "nom_citoyen": "Votre nom",
            "telephone": "Votre téléphone (pour que la commune puisse vous recontacter)",
            "type_depot": "Type de dépôt",
            "description": "Description du dépôt",
            "quartier": "Quartier concerné",
            "photo": "Photo du dépôt",
            "geom": "Position du dépôt (cliquez sur la carte ou déplacez le marqueur)",
        }

    def clean_geom(self):
        """Le point doit être dans le polygone de Thiès Nord (lookup __within)."""
        geom = self.cleaned_data["geom"]
        if geom is None:
            raise forms.ValidationError("Cliquez sur la carte pour placer le dépôt.")
        if not isinstance(geom, Point):
            geom = Point(geom.x, geom.y, srid=4326)
        commune = Commune.objects.first()
        if commune is not None and not commune.geom.contains(geom):
            raise forms.ValidationError(
                "Ce point est hors de Thiès Nord. Déplacez le marqueur dans la commune."
            )
        return geom

    def clean(self):
        cleaned = super().clean()
        # La commune est déduite du point (toujours Thiès Nord dans ce projet).
        cleaned["commune"] = Commune.objects.first()
        return cleaned
