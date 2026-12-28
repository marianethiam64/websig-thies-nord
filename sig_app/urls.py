"""URLs de l'application sig_app (routage du cours §4)."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.carte, name="carte"),
    path("signalements.geojson", views.signalements_geojson, name="signalements_geojson"),
    path("limite.geojson", views.limite_geojson, name="limite_geojson"),
    path("quartiers.geojson", views.quartiers_geojson, name="quartiers_geojson"),
    path("voirie.geojson", views.voirie_geojson, name="voirie_geojson"),
    path("tuiles/<int:z>/<int:x>/<int:y>.png", views.tuile_osm, name="tuile_osm"),
    path("signaler/", views.signaler, name="signaler"),
    path("tableau-de-bord/", views.tableau_de_bord, name="tableau_de_bord"),
    path("signalement/<int:pk>/", views.detail_signalement, name="detail_signalement"),
]
