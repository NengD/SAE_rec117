"""Crée le compte d'administration par défaut s'il n'existe encore aucun super-utilisateur.

Utilisé par lancer.sh / lancer.bat :   python manage.py creer_admin
- En local (DEBUG=True) : compte admin / rec117, comme avant.
- En production (DEBUG=False) : le mot de passe est lu dans la variable
  DJANGO_ADMIN_PASSWORD (fichier .env) ; sans elle, la commande refuse de
  créer un compte avec le mot de passe de démonstration.
"""
import os

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

IDENTIFIANT = 'admin'
MOT_DE_PASSE_DEMO = 'rec117'


class Command(BaseCommand):
    help = "Crée le compte admin s'il n'y a encore aucun super-utilisateur."

    def handle(self, *args, **options):
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write('Compte administrateur deja present.')
            return
        mot_de_passe = os.environ.get('DJANGO_ADMIN_PASSWORD', '')
        if not mot_de_passe:
            if not settings.DEBUG:
                raise CommandError(
                    "Production : definissez DJANGO_ADMIN_PASSWORD dans le fichier .env "
                    "(ou utilisez « manage.py createsuperuser »)."
                )
            mot_de_passe = MOT_DE_PASSE_DEMO
        User.objects.create_superuser(IDENTIFIANT, '', mot_de_passe)
        if mot_de_passe == MOT_DE_PASSE_DEMO:
            self.stdout.write(f'Compte administrateur cree : {IDENTIFIANT} / {mot_de_passe}')
        else:
            self.stdout.write(f'Compte administrateur cree : {IDENTIFIANT} (mot de passe du .env)')