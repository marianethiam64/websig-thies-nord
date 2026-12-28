# WebSIG de signalement et de suivi des dépôts sauvages — Thiès Nord

**Licence 3 Géomatique · UIDT (Université Iba Der Thiam de Thiès)**
Module : Systèmes d'Information Géographique / Développement WebSIG avec Django.

Application web permettant aux citoyens de **signaler des dépôts sauvages**
(formulaire géolocalisé avec photo, sans compte), à la commune de les
**visualiser sur une carte interactive** et d'en **suivre le traitement**
(statuts : signalé → vérifié → en traitement → résolu).

## Fonctionnalités

- Carte Leaflet centrée sur Thiès Nord : fonds satellite local / OpenStreetMap (via proxy Django), couches limites, quartiers et voirie activables
- Marqueurs colorés par statut + légende dynamique, pop-ups et page détail par signalement
- Filtres : par statut, par type de dépôt, par quartier
- Formulaire citoyen de signalement (nom, téléphone, photo, position cliquée sur la carte), validé dans les limites de la commune
- Administration GeoDjango (`LeafletGeoAdmin`/`GISModelAdmin`) réservée aux agents/admins : changement des statuts
- Tableau de bord statistique : totaux, taux de résolution, graphiques par statut / type / quartier

## Stack technique

- Python 3.12 + Django 5.2 + **GeoDjango** (cours §8-13)
- **PostgreSQL + PostGIS** (base `websig_thies_nord`)
- **Leaflet** (django-leaflet) + **Bootstrap 5**
- Données : limites et voirie OpenStreetMap (ODbL), limites administratives HDX/OCHA (Gouvernement du Sénégal), population régionale HDX/ANSD — voir `../data/thies_nord/SOURCES.md` dans le dossier du projet
- ⚠️ Les points de dépôts fournis sont des **données de démonstration (TEST)**, à remplacer par des relevés terrain (GPS + photos)

## Installation

Prérequis : Python 3.12, PostgreSQL 16 + PostGIS, QGIS (fournit GDAL/GEOS sous Windows — adapter `GDAL_LIBRARY_PATH`/`GEOS_LIBRARY_PATH` dans `websig/settings.py`).

```powershell
# 1. Environnement virtuel
py -m venv mon_env
.\mon_env\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Base de données (dans pgAdmin ou psql)
#    CREATE DATABASE websig_thies_nord;
#    \c websig_thies_nord
#    CREATE EXTENSION postgis;

# 3. Fichier .env à la racine du projet
#    DEBUG=True
#    DB_NAME=websig_thies_nord
#    DB_USER=postgres
#    DB_PASSWORD=votre_mot_de_passe
#    DB_HOST=localhost
#    DB_PORT=5432

# 4. Migrations + données + compte admin
python manage.py migrate
python manage.py import_thies_nord   # attend les GeoPackage dans ../data/thies_nord/
python manage.py createsuperuser

# 5. Lancer le site
python manage.py runserver
# Carte :  http://127.0.0.1:8000/
# Admin :  http://127.0.0.1:8000/admin/
```

## Structure

```
websig_thies_nord/
├── manage.py
├── requirements.txt
├── websig/          # configuration du projet (settings PostGIS, .env, LEAFLET_CONFIG)
└── sig_app/         # application WebSIG : modèles, vues, formulaires, admin, templates
    ├── models.py    # Commune, Quartier, Signalement, Voirie (champs spatiaux SRID 4326)
    ├── views.py     # carte, GeoJSON, proxy tuiles OSM, formulaire, tableau de bord
    ├── forms.py     # SignalementForm (LeafletWidget)
    └── management/commands/import_thies_nord.py
```

Projet réalisé en suivant les cours du module (Django, GeoDjango, ORM, Leaflet, Git) et le workshop GeoDjango de l'enseignant.
