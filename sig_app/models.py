"""Modèles GeoDjango du WebSIG de Thiès Nord.

Correspond au MPD de l'étape 3 (Livrable_Etape3_MCD_MPD_Thies_Nord.md)
et au cours GeoDjango §9 : champs spatiaux avec srid=4326.
"""

from django.conf import settings
from django.contrib.gis.db import models


class Commune(models.Model):
    """Limite administrative de la commune (1 ligne : Thiès Nord)."""

    nom = models.CharField(max_length=100)
    population = models.IntegerField(null=True, blank=True)
    source = models.CharField(max_length=200, blank=True)
    geom = models.PolygonField(srid=4326)

    class Meta:
        verbose_name = "Commune"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Quartier(models.Model):
    """Quartier de la commune (points nommés OSM pour l'instant)."""

    nom = models.CharField(max_length=100)
    population = models.IntegerField(null=True, blank=True)
    commune = models.ForeignKey(
        Commune, on_delete=models.CASCADE, related_name="quartiers"
    )
    geom = models.PointField(srid=4326)

    class Meta:
        verbose_name = "Quartier"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Signalement(models.Model):
    """Signalement citoyen d'un dépôt sauvage, géolocalisé, avec photo."""

    class TypeDepot(models.TextChoices):
        ORDURES = "ordures_menageres", "Ordures ménagères"
        GRAVATS = "gravats", "Gravats et décombres"
        PLASTIQUES = "plastiques", "Déchets plastiques"
        ENCOMBRANTS = "encombrants", "Vieux meubles et encombrants"
        AUTRE = "autre", "Autre"

    class Statut(models.TextChoices):
        SIGNALE = "signale", "Signalé"
        VERIFIE = "verifie", "Vérifié"
        EN_COURS = "en_cours", "En traitement"
        RESOLU = "resolu", "Résolu"

    type_depot = models.CharField(max_length=30, choices=TypeDepot.choices)
    description = models.TextField(blank=True)
    statut = models.CharField(
        max_length=20, choices=Statut.choices, default=Statut.SIGNALE
    )
    date_signalement = models.DateTimeField(auto_now_add=True)
    nom_citoyen = models.CharField(max_length=100)
    telephone = models.CharField(max_length=20)
    photo = models.ImageField(
        upload_to="photos/", null=True, blank=True
    )
    quartier = models.ForeignKey(
        Quartier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="signalements",
    )
    commune = models.ForeignKey(
        Commune, on_delete=models.CASCADE, related_name="signalements"
    )
    traite_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="signalements_traites",
        help_text="Agent/admin ayant traité ce signalement",
    )
    geom = models.PointField(srid=4326)

    class Meta:
        verbose_name = "Signalement"
        ordering = ["-date_signalement"]

    def __str__(self):
        return f"{self.get_type_depot_display()} ({self.statut}) — {self.quartier}"


class Voirie(models.Model):
    """Couche de référence : tronçons de rues (non modifiables par les utilisateurs)."""

    nom = models.CharField(max_length=150, blank=True)
    type_voie = models.CharField(max_length=30)
    geom = models.MultiLineStringField(srid=4326)

    class Meta:
        verbose_name = "Voirie"

    def __str__(self):
        return self.nom or f"Rue ({self.type_voie})"
