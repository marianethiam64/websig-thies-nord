"""Administration géographique (cours GeoDjango §13 : GISModelAdmin)."""

from django.contrib.gis import admin

from .models import Commune, Quartier, Signalement, Voirie


@admin.register(Commune)
class CommuneAdmin(admin.GISModelAdmin):
    list_display = ("nom", "population", "source")


@admin.register(Quartier)
class QuartierAdmin(admin.GISModelAdmin):
    list_display = ("nom", "commune", "population")
    list_filter = ("commune",)


@admin.register(Signalement)
class SignalementAdmin(admin.GISModelAdmin):
    list_display = (
        "type_depot",
        "statut",
        "quartier",
        "nom_citoyen",
        "date_signalement",
    )
    list_filter = ("statut", "type_depot", "quartier")
    search_fields = ("description", "nom_citoyen", "telephone")


@admin.register(Voirie)
class VoirieAdmin(admin.GISModelAdmin):
    list_display = ("nom", "type_voie")
    list_filter = ("type_voie",)
    search_fields = ("nom",)
