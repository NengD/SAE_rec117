from unittest import mock

from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from rec117.models import (
    Artiste, ConfigurationSite, Extrait, GenreMusical, Interview, Lieu, ProfilUtilisateur,
    Question, QuestionExtrait,
)


class AccueilNouveautesTests(TestCase):
    def test_affiche_les_dix_derniers_contenus(self):
        artiste = Artiste.objects.create(nomArtiste='Rivkah')
        question = Question.objects.create(texteQuestion='Présentation')
        interviews = [
            Interview.objects.create(titreInterview=f'Interview {index}', artiste=artiste)
            for index in range(12)
        ]
        extraits = []
        for index, interview in enumerate(interviews):
            extrait = Extrait.objects.create(
                titreExtrait=f'Extrait {index}', ordreSequence=1, interview=interview,
            )
            QuestionExtrait.objects.create(extrait=extrait, question=question)
            extraits.append(extrait)

        reponse = self.client.get(reverse('home'))

        self.assertEqual(
            list(reponse.context['dernieres_interviews']),
            list(reversed(interviews[-10:])),
        )
        self.assertEqual(
            list(reponse.context['derniers_extraits']),
            list(reversed(extraits[-10:])),
        )

    def test_seul_un_staff_peut_modifier_la_limite(self):
        url = reverse('admin_configuration')
        reponse = self.client.post(url, {'nombre_videos_carrousel': 6})

        self.assertRedirects(reponse, reverse('admin_connexion') + '?next=' + url)
        self.assertFalse(ConfigurationSite.objects.exists())

        User.objects.create_user('chef', password='x', is_staff=True)
        self.client.login(username='chef', password='x')
        reponse = self.client.post(url, {'nombre_videos_carrousel': 6})

        self.assertRedirects(reponse, reverse('admin_videos'))
        self.assertEqual(ConfigurationSite.objects.get().nombre_videos_carrousel, 6)


class PagesQueryCountTests(TestCase):
    def setUp(self):
        self.artiste = Artiste.objects.create(nomArtiste='Rivkah')
        self.artiste.genres.add(GenreMusical.objects.create(nomGenre='Pop', codeCouleur='#1DB954'))
        lieu = Lieu.objects.create(nomLieu='Studio', villeLieu='Orléans', paysLieu='France')
        question = Question.objects.create(texteQuestion='Présentation')
        self.interviews = []
        self.extraits = []

        for index in range(8):
            interview = Interview.objects.create(
                titreInterview=f'Interview {index}',
                artiste=self.artiste,
                lieu=lieu,
            )
            extrait = Extrait.objects.create(
                titreExtrait=f'Extrait {index}',
                ordreSequence=1,
                interview=interview,
            )
            QuestionExtrait.objects.create(extrait=extrait, question=question)
            self.interviews.append(interview)
            self.extraits.append(extrait)

    def assert_page_query_count_bounded(self, url):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertLess(len(queries), 35)

    def test_accueil_precharge_les_relations_des_fiches(self):
        self.assert_page_query_count_bounded(reverse('home'))

    def test_carte_mentale_precharge_les_relations_de_la_carte_et_des_fiches(self):
        self.assert_page_query_count_bounded(reverse('mind_map'))

    def test_artiste_est_directement_relie_aux_interviews_et_aux_extraits(self):
        response = self.client.get(reverse('mind_map'))

        artiste_data = response.content.decode().split(
            f'data-id="artiste-{self.artiste.idArtiste}"', 1,
        )[1].split('</span>', 1)[0]
        relations = artiste_data.partition('data-relations="')[2].partition('"')[0].split(',')

        self.assertIn(f'interview-{self.interviews[0].idInterview}', relations)
        self.assertIn(f'extrait-{self.extraits[0].idExtrait}', relations)

    @override_settings(ADMINISTRATION_OUVERTE=True)
    def test_accueil_administration_precharge_les_relations_des_lignes(self):
        self.client.force_login(User.objects.create_user('chef', is_staff=True))
        self.assert_page_query_count_bounded(reverse('admin_videos'))


class PageProfilTests(TestCase):
    def test_profil_demande_une_connexion_utilisateur(self):
        url = reverse('profil')
        reponse = self.client.get(url)
        self.assertRedirects(reponse, f'{reverse("connexion")}?next={url}')

    def test_utilisateur_standard_voit_ses_informations(self):
        utilisateur = User.objects.create_user(
            username='visiteur', password='x', email='visiteur@example.com',
            first_name='Camille', last_name='Martin',
        )
        self.client.force_login(utilisateur)

        reponse = self.client.get(reverse('profil'))

        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'visiteur')
        self.assertContains(reponse, 'Camille Martin')
        self.assertNotContains(reponse, 'Adresse e-mail')
        self.assertNotContains(reponse, 'visiteur@example.com')

    def test_utilisateur_peut_enregistrer_son_lecteur_video_prefere(self):
        utilisateur = User.objects.create_user('visiteur', password='x')
        self.client.force_login(utilisateur)

        reponse = self.client.get(reverse('profil'))
        profil = ProfilUtilisateur.objects.get(user=utilisateur)
        self.assertEqual(profil.lecteurPrefere, 'YOUTUBE')
        self.assertContains(reponse, '<option value="YOUTUBE" selected>')
        self.assertContains(reponse, '<option value="VIMEO">')

        reponse = self.client.post(reverse('profil'), {'lecteurPrefere': 'VIMEO'})
        self.assertRedirects(reponse, reverse('profil'))
        profil.refresh_from_db()
        self.assertEqual(profil.lecteurPrefere, 'VIMEO')
        self.assertContains(self.client.get(reverse('profil')), '<option value="VIMEO" selected>')

    def test_lecteur_prefere_est_selectionne_dans_les_fiches_video(self):
        utilisateur = User.objects.create_user('visiteur', password='x')
        ProfilUtilisateur.objects.create(user=utilisateur, lecteurPrefere='VIMEO')
        artiste = Artiste.objects.create(nomArtiste='Rivkah')
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=artiste)
        Extrait.objects.create(
            titreExtrait='Extrait Rivkah', ordreSequence=1, interview=interview,
            urlYoutube='https://youtu.be/youtube', urlVimeo='https://vimeo.com/vimeo',
        )
        self.client.force_login(utilisateur)

        for page in ('home', 'mind_map'):
            with self.subTest(page=page):
                reponse = self.client.get(reverse(page))
                self.assertContains(reponse, '<option value="vimeo" selected>')
                self.assertNotContains(reponse, '<option value="youtube" selected>')

    def test_page_profil_est_reservee_aux_comptes_non_staff(self):
        staff = User.objects.create_user('chef', password='x', is_staff=True)
        self.client.force_login(staff)

        self.assertEqual(self.client.get(reverse('profil')).status_code, 403)

    def test_lien_profil_visible_uniquement_aux_utilisateurs_standard(self):
        url = reverse('profil')
        utilisateur = User.objects.create_user('visiteur', password='x')
        self.client.force_login(utilisateur)
        self.assertContains(self.client.get(reverse('home')), url)

        staff = User.objects.create_user('chef', password='x', is_staff=True)
        self.client.force_login(staff)
        self.assertNotContains(self.client.get(reverse('home')), url)


@mock.patch('rec117.templatetags.videos.miniature_oembed', return_value='')
class PlaylistTests(TestCase):
    def test_interview_en_playlist(self, _):
        artiste = Artiste.objects.create(nomArtiste='Rivkah')
        question = Question.objects.create(texteQuestion='Présentation')
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=artiste)
        for ordre, video in [(2, 'https://youtu.be/deux'), (1, 'https://youtu.be/un')]:
            extrait = Extrait.objects.create(
                titreExtrait=f'Extrait {ordre}', ordreSequence=ordre, urlYoutube=video, interview=interview,
            )
            QuestionExtrait.objects.create(extrait=extrait, question=question)
        page = self.client.get(reverse('home')).content.decode()
        self.assertIn('Lancer la playlist', page)
        # Les extraits de la playlist sont dans l'ordre de l'interview
        self.assertLess(page.index('data-youtube="https://youtu.be/un"'), page.index('data-youtube="https://youtu.be/deux"'))
