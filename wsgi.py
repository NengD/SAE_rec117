"""
Point d'entrée WSGI pour l'hébergement Gandi (Simple Hosting Python).

Gandi exige un fichier wsgi.py à la RACINE du dépôt, qui expose une variable
nommée « application ». Le projet Django étant dans le sous-dossier SaeProj/,
on ajoute ce dossier au chemin de recherche de Python avant de charger Django.

Les réglages de production (DEBUG, SECRET_KEY, base de données...) sont lus par
settings.py dans le fichier .env placé à côté de ce fichier.
"""
import os
import sys
from pathlib import Path

DOSSIER_DJANGO = Path(__file__).resolve().parent / 'SaeProj'
sys.path.insert(0, str(DOSSIER_DJANGO))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SaeProj.settings')
# Encodage UTF-8 pour les noms et textes accentués (recommandé par la doc Gandi).
os.environ.setdefault('LC_ALL', 'en_US.UTF-8')
os.environ.setdefault('LANG', 'en_US.UTF-8')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()

# Plan B (facultatif) : si la console SSH de Gandi ne permet pas de lancer
# « manage.py migrate » et « collectstatic », mettre DJANGO_PREPARER_AU_DEMARRAGE=1
# dans le .env : ces deux commandes sont alors lancées à chaque démarrage du site
# (sans danger : elles ne refont rien si tout est déjà à jour).
if os.environ.get('DJANGO_PREPARER_AU_DEMARRAGE', '0') == '1':
    from django.core.management import call_command  # noqa: E402

    call_command('migrate', interactive=False, verbosity=0)
    call_command('collectstatic', interactive=False, verbosity=0)