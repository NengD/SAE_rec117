import datetime
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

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


@mock.patch('rec117.templatetags.videos.miniature_oembed', return_value='')
class AccueilEtPlaylistTests(TestCase):
    def test_redirections_racine_et_mindmap_court(self, _):
        self.assertRedirects(self.client.get('/'), '/rec117/', fetch_redirect_response=False)
        self.assertRedirects(self.client.get('/mindmap/'), '/rec117/mindmap/', fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('home_base')).status_code, 200)

    def test_affiche_les_dix_derniers_contenus_par_defaut_et_selon_config(self, _):
        artiste = Artiste.objects.create(nomArtiste='Rivkah')
        question = Question.objects.create(texteQuestion='Présentation')
        interviews = [
            Interview.objects.create(titreInterview=f'Interview {index}', artiste=artiste)
            for index in range(12)
        ]
        extraits = []
        for index, interview in enumerate(interviews):
            extrait = Extrait.objects.create(
                titreExtrait=f'Extrait {index}',
                ordreSequence=1,
                interview=interview,
            )
            QuestionExtrait.objects.create(extrait=extrait, question=question, timecode=0)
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
        self.assertEqual(reponse.context['interview_a_la_une'], interviews[-1])

        # ConfigurationSite limite le nombre affiché
        ConfigurationSite.objects.create(nombre_videos_carrousel=4)
        reponse = self.client.get(reverse('home'))
        self.assertEqual(len(reponse.context['dernieres_interviews']), 4)
        self.assertEqual(len(reponse.context['derniers_extraits']), 4)

    def test_tri_par_date_mise_en_ligne(self, _):
        artiste = Artiste.objects.create(nomArtiste='Rivkah')
        ancienne = Interview.objects.create(
            titreInterview='Ancienne',
            artiste=artiste,
            dateMiseEnLigne=datetime.date(2024, 1, 1),
        )
        recente = Interview.objects.create(
            titreInterview='Récente',
            artiste=artiste,
            dateMiseEnLigne=datetime.date(2025, 6, 1),
        )
        encore_plus_ancienne = Interview.objects.create(
            titreInterview='Créée après mais datée avant',
            artiste=artiste,
            dateMiseEnLigne=datetime.date(2023, 5, 1),
        )

        reponse = self.client.get(reverse('home'))
        self.assertEqual(
            list(reponse.context['dernieres_interviews']),
            [recente, ancienne, encore_plus_ancienne],
        )

    def test_interview_en_playlist_et_bifurcations(self, _):
        artiste1 = Artiste.objects.create(nomArtiste='Rivkah')
        artiste2 = Artiste.objects.create(nomArtiste='Gontard')
        question = Question.objects.create(texteQuestion='Présentation')

        interview1 = Interview.objects.create(titreInterview='Interview Rivkah', artiste=artiste1)
        e2 = Extrait.objects.create(
            titreExtrait='Extrait 2', ordreSequence=2, urlYoutube='https://youtu.be/deux', interview=interview1,
        )
        e1 = Extrait.objects.create(
            titreExtrait='Extrait 1', ordreSequence=1, urlYoutube='https://youtu.be/un', interview=interview1,
        )
        QuestionExtrait.objects.create(extrait=e1, question=question, timecode=15)
        QuestionExtrait.objects.create(extrait=e2, question=question, timecode=0)

        interview2 = Interview.objects.create(titreInterview='Interview Gontard', artiste=artiste2)
        e3 = Extrait.objects.create(
            titreExtrait='Extrait Gontard', ordreSequence=1, urlYoutube='https://youtu.be/trois', interview=interview2,
        )
        QuestionExtrait.objects.create(extrait=e3, question=question, timecode=42)

        page = self.client.get(reverse('home')).content.decode()
        self.assertIn('Lancer la playlist', page)
        # Les extraits de la playlist sont dans l'ordre de l'interview
        self.assertLess(
            page.index('data-youtube="https://youtu.be/un"'),
            page.index('data-youtube="https://youtu.be/deux"'),
        )
        # Bifurcation vers l'autre artiste avec son timecode
        self.assertIn(f'data-fiche="extrait-{e3.pk}" data-debut="42"', page)


@mock.patch('rec117.templatetags.videos.miniature_oembed', return_value='')
class MindMapTests(TestCase):
    def test_mindmap_genere_noeuds_et_relations(self, _):
        genre = GenreMusical.objects.create(nomGenre='Rap', codeCouleur='#FF0000')
        artiste = Artiste.objects.create(nomArtiste='Rivkah')
        artiste.genres.add(genre)
        lieu = Lieu.objects.create(nomLieu='Astrolabe', villeLieu='Orléans', paysLieu='France')
        question = Question.objects.create(texteQuestion='Ton parcours ?')
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=artiste, lieu=lieu)
        extrait = Extrait.objects.create(
            titreExtrait='Extrait Parcours', ordreSequence=1, urlYoutube='https://youtu.be/abc', interview=interview,
        )
        QuestionExtrait.objects.create(extrait=extrait, question=question, timecode=10)

        reponse = self.client.get(reverse('mind_map'))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, f'data-id="artiste-{artiste.pk}"')
        self.assertContains(reponse, f'data-id="lieu-{lieu.pk}"')
        self.assertContains(reponse, f'data-id="genre-{genre.pk}"')
        self.assertContains(reponse, f'data-id="question-{question.pk}"')
        self.assertContains(reponse, f'data-id="interview-{interview.pk}"')
        self.assertContains(reponse, f'data-id="extrait-{extrait.pk}"')
        self.assertContains(reponse, f'question-{question.pk}')


@mock.patch('rec117.templatetags.videos.miniature_oembed', return_value='')
class AuthentificationEtProfilTests(TestCase):
    def test_inscription_cree_un_compte_non_staff_et_redirige_si_connecte(self, _):
        # GET anonyme
        self.assertEqual(self.client.get(reverse('inscription')).status_code, 200)

        # POST invalide -> 200 avec erreurs
        reponse_ko = self.client.post(reverse('inscription'), {
            'username': 'invalide',
            'password1': 'MotDePasse-solide-123',
            'password2': 'Different-123',
        })
        self.assertEqual(reponse_ko.status_code, 200)
        self.assertTrue(reponse_ko.context['form'].errors)

        # POST valide (tente en plus d'injecter is_staff / is_superuser)
        reponse = self.client.post(reverse('inscription'), {
            'username': 'nouveau',
            'password1': 'MotDePasse-solide-123',
            'password2': 'MotDePasse-solide-123',
            'is_staff': 'on',
            'is_superuser': 'on',
        })
        self.assertRedirects(reponse, reverse('home'))
        utilisateur = User.objects.get(username='nouveau')
        self.assertFalse(utilisateur.is_staff)
        self.assertFalse(utilisateur.is_superuser)
        self.assertTrue(reponse.wsgi_request.user.is_authenticated)

        # Déjà connecté -> redirigé vers home
        self.assertRedirects(self.client.get(reverse('inscription')), reverse('home'))

    def test_compte_standard_connexion_redirection_et_deconnexion(self, _):
        User.objects.create_user('visiteur', password='MotDePasse-solide-123')
        self.assertEqual(self.client.get(reverse('connexion')).status_code, 200)

        reponse = self.client.post(reverse('connexion'), {
            'username': 'visiteur',
            'password': 'MotDePasse-solide-123',
        })
        self.assertRedirects(reponse, reverse('home'))
        self.assertTrue(self.client.get(reverse('home')).wsgi_request.user.is_authenticated)

        # Déjà connecté sur /connexion/ -> redirigé vers home (redirect_authenticated_user=True)
        self.assertRedirects(self.client.get(reverse('connexion')), reverse('home'))

        reponse = self.client.post(reverse('deconnexion'))
        self.assertRedirects(reponse, reverse('home'))
        self.assertFalse(self.client.get(reverse('home')).wsgi_request.user.is_authenticated)

    def test_profil_demande_une_connexion_utilisateur(self, _):
        url = reverse('profil')
        reponse = self.client.get(url)
        self.assertRedirects(reponse, f'{reverse("connexion")}?next={url}')

    def test_utilisateur_standard_voit_ses_informations(self, _):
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

    def test_utilisateur_peut_enregistrer_son_lecteur_video_prefere(self, _):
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

    def test_page_profil_est_reservee_aux_comptes_non_staff(self, _):
        staff = User.objects.create_user('chef', password='x', is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse('profil')).status_code, 403)

    def test_lien_profil_visible_uniquement_aux_utilisateurs_standard(self, _):
        url = reverse('profil')
        utilisateur = User.objects.create_user('visiteur', password='x')
        self.client.force_login(utilisateur)
        self.assertContains(self.client.get(reverse('home')), url)

        staff = User.objects.create_user('chef', password='x', is_staff=True)
        self.client.force_login(staff)
        self.assertNotContains(self.client.get(reverse('home')), url)
