from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from rec117.models import (
    Artiste,
    ConfigurationSite,
    Extrait,
    GenreMusical,
    Interview,
    Lieu,
    ProfilUtilisateur,
    Question,
    QuestionExtrait,
)


class ModelsTests(TestCase):
    def setUp(self):
        self.genre = GenreMusical.objects.create(nomGenre='Rock', codeCouleur='#1DB954')
        self.artiste = Artiste.objects.create(nomArtiste='Rivkah')
        self.artiste.genres.add(self.genre)
        self.lieu = Lieu.objects.create(nomLieu='Astrolabe', villeLieu='Orléans', paysLieu='France')
        self.interview = Interview.objects.create(
            titreInterview='Interview Rivkah',
            artiste=self.artiste,
            lieu=self.lieu,
        )

    def test_representations_str(self):
        question_longue = Question.objects.create(texteQuestion='Q' * 80)
        extrait = Extrait.objects.create(
            titreExtrait='E' * 60,
            ordreSequence=1,
            interview=self.interview,
        )
        lien = QuestionExtrait.objects.create(extrait=extrait, question=question_longue, timecode=42)
        utilisateur = User.objects.create_user('camille', password='x')
        profil = ProfilUtilisateur.objects.create(user=utilisateur)
        config = ConfigurationSite.objects.create(nombre_videos_carrousel=8)

        self.assertEqual(str(self.genre), 'Rock')
        self.assertEqual(str(self.artiste), 'Rivkah')
        self.assertEqual(str(self.lieu), 'Astrolabe (Orléans)')
        self.assertEqual(str(question_longue), 'Q' * 50)
        self.assertEqual(str(self.interview), 'Rivkah - Interview Rivkah')
        self.assertEqual(str(extrait), f"Rivkah - {'E' * 40}")
        self.assertEqual(str(lien), f"{extrait.titreExtrait} - 42 s - {'Q' * 50}")
        self.assertEqual(str(profil), 'Profil de camille')
        self.assertEqual(str(config), 'Configuration du site')

    def test_interview_duree_totale(self):
        # Aucun extrait -> None
        self.assertIsNone(self.interview.duree_totale)

        # Extrait sans durée -> None
        Extrait.objects.create(titreExtrait='Sans durée', ordreSequence=1, interview=self.interview)
        self.assertIsNone(self.interview.duree_totale)

        # Somme des durées non nulles
        Extrait.objects.create(titreExtrait='Part 2', ordreSequence=2, duree=120, interview=self.interview)
        Extrait.objects.create(titreExtrait='Part 3', ordreSequence=3, duree=45, interview=self.interview)
        self.assertEqual(self.interview.duree_totale, 165)

    def test_extrait_ordre_et_unicite(self):
        e2 = Extrait.objects.create(titreExtrait='Deuxième', ordreSequence=2, interview=self.interview)
        e1 = Extrait.objects.create(titreExtrait='Premier', ordreSequence=1, interview=self.interview)
        self.assertEqual(list(self.interview.extraits.all()), [e1, e2])

        with self.assertRaises(IntegrityError), transaction.atomic():
            Extrait.objects.create(titreExtrait='Doublon', ordreSequence=1, interview=self.interview)

    def test_question_extrait_ordre_unicite_et_protection(self):
        extrait = Extrait.objects.create(titreExtrait='Extrait 1', ordreSequence=1, interview=self.interview)
        q1 = Question.objects.create(texteQuestion='Question tardive')
        q2 = Question.objects.create(texteQuestion='Question initiale')

        l1 = QuestionExtrait.objects.create(extrait=extrait, question=q1, timecode=90)
        l2 = QuestionExtrait.objects.create(extrait=extrait, question=q2, timecode=10)
        self.assertEqual(list(extrait.timecodes.all()), [l2, l1])
        self.assertCountEqual(list(extrait.questions.all()), [q1, q2])

        # Même couple (extrait, question) interdit
        with self.assertRaises(IntegrityError), transaction.atomic():
            QuestionExtrait.objects.create(extrait=extrait, question=q1, timecode=120)

        # Question protégée tant qu'elle est liée à un extrait
        with self.assertRaises(ProtectedError):
            q1.delete()

        # Suppression de l'extrait supprime les QuestionExtrait en cascade
        extrait.delete()
        self.assertFalse(QuestionExtrait.objects.exists())

    def test_profil_utilisateur_defaut(self):
        utilisateur = User.objects.create_user('visiteur', password='x')
        profil = ProfilUtilisateur.objects.create(user=utilisateur)
        self.assertEqual(profil.lecteurPrefere, 'YOUTUBE')

    def test_configuration_site_singleton_et_bornes(self):
        c1 = ConfigurationSite.objects.create(nombre_videos_carrousel=12)
        c2 = ConfigurationSite(nombre_videos_carrousel=20)
        c2.save()
        self.assertEqual(c1.pk, 1)
        self.assertEqual(c2.pk, 1)
        self.assertEqual(ConfigurationSite.objects.count(), 1)
        self.assertEqual(ConfigurationSite.objects.get().nombre_videos_carrousel, 20)

        # Bornes 1..50
        with self.assertRaises(ValidationError):
            ConfigurationSite(nombre_videos_carrousel=0).full_clean()
        with self.assertRaises(ValidationError):
            ConfigurationSite(nombre_videos_carrousel=51).full_clean()
        ConfigurationSite(nombre_videos_carrousel=1).full_clean()
        ConfigurationSite(nombre_videos_carrousel=50).full_clean()
