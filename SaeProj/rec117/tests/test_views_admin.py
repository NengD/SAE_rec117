from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from rec117 import infos_video
from rec117.models import Artiste, ConfigurationSite, Extrait, GenreMusical, Interview, Question, QuestionExtrait
from .test_infos_video import faux_reseau


def donnees_formset_questions(lignes, initial=0):
    """Construit les données POST du formset de questions préfixé « questions »."""
    data = {
        'questions-TOTAL_FORMS': str(len(lignes)),
        'questions-INITIAL_FORMS': str(initial),
        'questions-MIN_NUM_FORMS': '0',
        'questions-MAX_NUM_FORMS': '1000',
    }
    for index, ligne in enumerate(lignes):
        for champ, valeur in ligne.items():
            data[f'questions-{index}-{champ}'] = valeur
    return data


@mock.patch.object(infos_video, '_telecharger', side_effect=faux_reseau)
@mock.patch('rec117.templatetags.videos.miniature_oembed', return_value='')
class PageAdministrationTests(TestCase):
    def setUp(self):
        self.rivkah = Artiste.objects.create(nomArtiste='Rivkah')
        self.question = Question.objects.create(texteQuestion='Présentation')
        self.admin = User.objects.create_user('chef', password='x', is_staff=True)

    @override_settings(ADMINISTRATION_OUVERTE=True)
    def test_acces_ouvert_a_tous(self, *_):
        self.assertEqual(self.client.get(reverse('admin_videos')).status_code, 200)
        self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'Libre', 'artiste': self.rivkah.pk})
        self.assertTrue(Interview.objects.filter(titreInterview='Libre').exists())

    @override_settings(ADMINISTRATION_OUVERTE=False)
    def test_acces_reserve_au_staff(self, *_):
        url = reverse('admin_videos')
        self.assertRedirects(self.client.get(url), reverse('admin_connexion') + '?next=' + url)
        User.objects.create_user('visiteur', password='x')
        self.client.login(username='visiteur', password='x')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username='chef', password='x')
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_bouton_admin_visible_uniquement_au_staff(self, *_):
        url = reverse('admin_videos')
        self.assertNotContains(self.client.get(reverse('mind_map')), url)
        self.client.force_login(User.objects.create_user('visiteur', password='x'))
        self.assertNotContains(self.client.get(reverse('mind_map')), url)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('mind_map')), url)

    def test_inscription_cree_un_compte_non_staff(self, *_):
        from rec117.forms import InscriptionForm

        self.assertEqual(set(InscriptionForm().fields), {'username', 'password1', 'password2'})
        response = self.client.post(reverse('inscription'), {
            'username': 'nouveau',
            'password1': 'MotDePasse-solide-123',
            'password2': 'MotDePasse-solide-123',
            'is_staff': 'on',
            'is_superuser': 'on',
        })
        self.assertRedirects(response, reverse('home'))
        utilisateur = User.objects.get(username='nouveau')
        self.assertFalse(utilisateur.is_staff)
        self.assertFalse(utilisateur.is_superuser)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_compte_standard_peut_se_connecter_et_se_deconnecter(self, *_):
        User.objects.create_user('visiteur', password='MotDePasse-solide-123')
        reponse = self.client.post(reverse('connexion'), {
            'username': 'visiteur',
            'password': 'MotDePasse-solide-123',
        })
        self.assertRedirects(reponse, reverse('home'))
        self.assertTrue(self.client.get(reverse('home')).wsgi_request.user.is_authenticated)

        reponse = self.client.post(reverse('deconnexion'))
        self.assertRedirects(reponse, reverse('home'))
        self.assertFalse(self.client.get(reverse('home')).wsgi_request.user.is_authenticated)

    def test_formulaire_pre_rempli(self, *_):
        self.client.force_login(self.admin)
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=self.rivkah)
        reponse = self.client.get(reverse('admin_ajouter', args=['extrait']),
                                  {'url': 'https://www.youtube.com/watch?v=1NYQ65FTEC8'})
        form = reponse.context['form']
        self.assertEqual(form.initial['titreExtrait'], 'Interview Rivkah - rec117')
        self.assertEqual(form.initial['interview'], interview.pk)  # artiste trouvé dans le titre
        self.assertEqual(form.initial['urlYoutube'], 'https://youtu.be/1NYQ65FTEC8')
        self.assertEqual(form.initial['duree'], 253)
        self.assertContains(reponse, '4:13')
        self.assertNotIn('question', reponse.context['auto'])

    def test_ajout_modification_suppression(self, *_):
        self.client.force_login(self.admin)
        reponse = self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'Interview Zed',
            'nouvel_artiste': 'Zed', 'nouveau_lieu': 'Salle', 'ville_nouveau_lieu': 'Tours',
            'pays_nouveau_lieu': 'France',
        })
        self.assertRedirects(reponse, reverse('admin_videos'))
        interview = Interview.objects.get(titreInterview='Interview Zed')
        self.assertEqual(interview.artiste.nomArtiste, 'Zed')
        self.assertEqual(interview.lieu.villeLieu, 'Tours')

        # Extrait : numéro automatique et nouvelle question
        reponse = self.client.post(reverse('admin_ajouter', args=['extrait']), {
            'titreExtrait': 'Zed 1', 'urlVimeo': 'https://vimeo.com/1',
            'dateMiseEnLigne': '2025-03-01', 'interview': interview.pk,
            **donnees_formset_questions([{'nouvelle_question': 'Pourquoi ?', 'timecode': '0'}]),
        })
        self.assertRedirects(reponse, reverse('admin_videos'))
        reponse = self.client.post(reverse('admin_ajouter', args=['extrait']), {
            'titreExtrait': 'Zed 2', 'urlYoutube': 'https://youtu.be/zed2',
            'dateMiseEnLigne': '2025-03-01', 'interview': interview.pk,
            **donnees_formset_questions([{'question': str(self.question.pk), 'timecode': '0'}]),
        })
        self.assertRedirects(reponse, reverse('admin_videos'))
        self.assertEqual([e.ordreSequence for e in interview.extraits.all()], [1, 2])

        extrait = Extrait.objects.get(titreExtrait='Zed 2')
        lien = extrait.timecodes.get()
        reponse = self.client.post(reverse('admin_modifier', args=['extrait', extrait.pk]), {
            'titreExtrait': 'Zed 2 bis', 'urlYoutube': 'https://youtu.be/zed2',
            'dateMiseEnLigne': '2025-03-01', 'interview': interview.pk,
            'ordreSequence': 2, 'duree': '1:02:03',
            **donnees_formset_questions([{
                'idQuestionExtrait': str(lien.pk),
                'question': str(self.question.pk),
                'timecode': '0',
            }], initial=1),
        })
        self.assertRedirects(reponse, reverse('admin_videos'))
        extrait.refresh_from_db()
        self.assertEqual((extrait.titreExtrait, extrait.duree), ('Zed 2 bis', 3723))
        self.assertEqual(interview.duree_totale, 3723)  # somme des durées des extraits

        # Suppression : confirmation d'abord, puis suppression en cascade des extraits
        url = reverse('admin_supprimer', args=['interview', interview.pk])
        self.assertContains(self.client.get(url), '2 extraits')
        self.assertTrue(Interview.objects.filter(pk=interview.pk).exists())
        self.client.post(url)
        self.assertFalse(Interview.objects.filter(pk=interview.pk).exists())
        self.assertFalse(Extrait.objects.exists())

    def test_interviews_et_leurs_extraits(self, *_):
        self.client.force_login(self.admin)
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=self.rivkah)
        extrait = Extrait.objects.create(
            titreExtrait='Rivkah 1', ordreSequence=1, urlYoutube='https://youtu.be/un', interview=interview,
        )
        QuestionExtrait.objects.create(extrait=extrait, question=self.question)
        page = self.client.get(reverse('admin_videos')).content.decode()
        # L'extrait est dans la ligne cachée qui suit son interview
        self.assertLess(page.index(f'id="extraits-{interview.pk}" hidden'), page.index('Rivkah 1'))
        # « Ajouter un extrait à cette interview » pré-sélectionne l'interview
        reponse = self.client.get(reverse('admin_ajouter', args=['extrait']), {'interview': interview.pk})
        self.assertEqual(str(reponse.context['form'].initial['interview']), str(interview.pk))

    def test_nouveau_genre(self, *_):
        self.client.force_login(self.admin)
        self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'Interview Rivkah', 'artiste': self.rivkah.pk,
            'nouveau_genre': 'Électro', 'couleur_nouveau_genre': '#1DB954',
        })
        genre = GenreMusical.objects.get(nomGenre='Électro')
        self.assertEqual(genre.codeCouleur, '#1DB954')
        self.assertIn(genre, self.rivkah.genres.all())  # ajouté à l'artiste choisi
        # Couleur invalide : refusée
        reponse = self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'X', 'artiste': self.rivkah.pk, 'nouveau_genre': 'Jazz', 'couleur_nouveau_genre': 'rouge',
        })
        self.assertIn('couleur_nouveau_genre', reponse.context['form'].errors)


    def test_erreurs(self, *_):
        self.client.force_login(self.admin)
        reponse = self.client.post(reverse('admin_ajouter', args=['interview']), {'titreInterview': 'X'})
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('artiste', reponse.context['form'].errors)
        self.assertFalse(Interview.objects.exists())

        # Un extrait doit avoir sa propre vidéo
        reponse = self.client.post(reverse('admin_ajouter', args=['extrait']), {'titreExtrait': 'Y'})
        self.assertIn('urlYoutube', reponse.context['form'].errors)
        self.assertFalse(Extrait.objects.exists())
