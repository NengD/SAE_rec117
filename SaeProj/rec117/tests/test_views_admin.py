import datetime
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from rec117 import infos_video, views_admin
from rec117.models import Artiste, ConfigurationSite, Extrait, GenreMusical, Interview, Question, QuestionExtrait
from rec117.tests.test_forms import donnees_formset
from rec117.tests.test_infos_video import faux_reseau


class UtilitairesViewsAdminTests(TestCase):
    def setUp(self):
        self.rivkah = Artiste.objects.create(nomArtiste='Rivkah')

    def test_deviner_artiste(self):
        self.assertEqual(views_admin._deviner_artiste({'titre': 'Session Rivkah', 'auteur': None}), self.rivkah)
        self.assertEqual(views_admin._deviner_artiste({'titre': 'Live', 'auteur': 'RIVKAH Officiel'}), self.rivkah)
        self.assertIsNone(views_admin._deviner_artiste({'titre': 'Inconnu', 'auteur': 'Autre'}))

    def test_valeurs_initiales_interview_et_extrait(self):
        # Interview avec artiste inconnu -> nouvel_artiste = auteur
        infos_inconnu = {
            'plateforme': 'vimeo',
            'url': 'https://vimeo.com/123',
            'miniature': 'https://img.example/1.jpg',
            'titre': 'Session Inconnue',
            'auteur': 'Nouvel Artiste',
            'description': 'Desc',
            'date': datetime.date(2025, 1, 1),
            'duree': 120,
        }
        valeurs, auto = views_admin._valeurs_initiales('interview', infos_inconnu)
        self.assertEqual(valeurs['urlVimeo'], 'https://vimeo.com/123')
        self.assertEqual(valeurs['nouvel_artiste'], 'Nouvel Artiste')
        self.assertNotIn('artiste', valeurs)
        self.assertEqual(auto, set(valeurs))

        # Interview avec artiste connu -> artiste = pk
        infos_connu = {**infos_inconnu, 'plateforme': 'youtube', 'url': 'https://youtu.be/abc', 'titre': 'Rivkah Live'}
        valeurs, _ = views_admin._valeurs_initiales('interview', infos_connu)
        self.assertEqual(valeurs['artiste'], self.rivkah.pk)
        self.assertEqual(valeurs['urlYoutube'], 'https://youtu.be/abc')

        # Extrait avec artiste connu mais sans interview existante
        valeurs, _ = views_admin._valeurs_initiales('extrait', infos_connu)
        self.assertNotIn('interview', valeurs)

        # Extrait avec artiste connu ayant déjà des interviews -> prend la dernière
        Interview.objects.create(titreInterview='Ancienne', artiste=self.rivkah)
        derniere = Interview.objects.create(titreInterview='Dernière', artiste=self.rivkah)
        valeurs, _ = views_admin._valeurs_initiales('extrait', infos_connu)
        self.assertEqual(valeurs['interview'], derniere.pk)

    def test_doublons(self):
        self.assertEqual(views_admin._doublons(''), [])
        interview = Interview.objects.create(titreInterview='I', artiste=self.rivkah)
        e1 = Extrait.objects.create(
            titreExtrait='E1', ordreSequence=1, urlYoutube='https://youtu.be/dup', interview=interview,
        )
        self.assertEqual(views_admin._doublons('https://youtu.be/dup'), [e1])
        self.assertEqual(views_admin._doublons('https://youtu.be/autre'), [])


@mock.patch.object(infos_video, '_telecharger', side_effect=faux_reseau)
@mock.patch('rec117.templatetags.videos.miniature_oembed', return_value='')
class PageAdministrationTests(TestCase):
    def setUp(self):
        self.rivkah = Artiste.objects.create(nomArtiste='Rivkah')
        self.question = Question.objects.create(texteQuestion='Présentation')
        self.admin = User.objects.create_user('chef', password='x', is_staff=True)

    @override_settings(ADMINISTRATION_OUVERTE=True)
    def test_acces_ouvert_a_tous(self, *_):
        reponse = self.client.get(reverse('admin_videos'))
        self.assertEqual(reponse.status_code, 200)
        # Non staff : pas de formulaire de configuration globale
        self.assertNotIn('configuration_form', reponse.context)

        self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'Libre',
            'artiste': self.rivkah.pk,
            'dateMiseEnLigne': '2025-03-01',
        })
        self.assertTrue(Interview.objects.filter(titreInterview='Libre').exists())

    @override_settings(ADMINISTRATION_OUVERTE=False)
    def test_acces_reserve_au_staff(self, *_):
        url = reverse('admin_videos')
        self.assertRedirects(self.client.get(url), reverse('admin_connexion') + '?next=' + url)
        User.objects.create_user('visiteur', password='x')
        self.client.login(username='visiteur', password='x')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username='chef', password='x')
        reponse = self.client.get(url)
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('configuration_form', reponse.context)

    def test_connexion_admin_selon_statut(self, *_):
        User.objects.create_user('visiteur', password='x')
        # Un non-staff qui se connecte via admin_connexion est renvoyé vers home
        reponse_user = self.client.post(reverse('admin_connexion'), {'username': 'visiteur', 'password': 'x'})
        self.assertRedirects(reponse_user, reverse('home'))

        # Un staff est renvoyé vers admin_videos
        reponse_staff = self.client.post(reverse('admin_connexion'), {'username': 'chef', 'password': 'x'})
        self.assertRedirects(reponse_staff, reverse('admin_videos'))

    def test_configuration_carrousel(self, *_):
        url = reverse('admin_configuration')
        # Anonyme redirigé vers admin_connexion
        reponse = self.client.post(url, {'nombre_videos_carrousel': 6})
        self.assertRedirects(reponse, reverse('admin_connexion') + '?next=' + url)
        self.assertFalse(ConfigurationSite.objects.exists())

        self.client.force_login(self.admin)
        # GET redirige simplement vers admin_videos
        self.assertRedirects(self.client.get(url), reverse('admin_videos'))

        # POST invalide -> message d'erreur, rien enregistré
        reponse_ko = self.client.post(url, {'nombre_videos_carrousel': 0}, follow=True)
        self.assertRedirects(reponse_ko, reverse('admin_videos'))
        self.assertContains(reponse_ko, 'invalide')
        self.assertFalse(ConfigurationSite.objects.exists())

        # POST valide -> enregistré
        reponse_ok = self.client.post(url, {'nombre_videos_carrousel': 6}, follow=True)
        self.assertRedirects(reponse_ok, reverse('admin_videos'))
        self.assertEqual(ConfigurationSite.objects.get().nombre_videos_carrousel, 6)

    def test_bouton_admin_visible_uniquement_au_staff(self, *_):
        url = reverse('admin_videos')
        self.assertNotContains(self.client.get(reverse('mind_map')), url)
        self.client.force_login(User.objects.create_user('visiteur', password='x'))
        self.assertNotContains(self.client.get(reverse('mind_map')), url)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('mind_map')), url)

    def test_type_video_invalide_redirige(self, *_):
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get(reverse('admin_ajouter', args=['inconnu'])), reverse('admin_videos'))
        self.assertRedirects(
            self.client.get(reverse('admin_modifier', args=['inconnu', 1])), reverse('admin_videos'),
        )
        self.assertRedirects(
            self.client.get(reverse('admin_supprimer', args=['inconnu', 1])), reverse('admin_videos'),
        )

    def test_formulaire_pre_rempli_url_invalide_et_doublon(self, *_):
        self.client.force_login(self.admin)

        # URL non reconnue -> message d'erreur + redirection
        reponse_ko = self.client.get(
            reverse('admin_ajouter', args=['extrait']),
            {'url': 'https://example.com/inconnue'},
            follow=True,
        )
        self.assertRedirects(reponse_ko, reverse('admin_videos'))
        self.assertContains(reponse_ko, 'YouTube ou Vimeo')

        # URL reconnue -> pré-remplissage + durée formatée
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=self.rivkah)
        reponse = self.client.get(
            reverse('admin_ajouter', args=['extrait']),
            {'url': 'https://www.youtube.com/watch?v=1NYQ65FTEC8'},
        )
        form = reponse.context['form']
        self.assertEqual(form.initial['titreExtrait'], 'Interview Rivkah - rec117')
        self.assertEqual(form.initial['interview'], interview.pk)
        self.assertEqual(form.initial['urlYoutube'], 'https://youtu.be/1NYQ65FTEC8')
        self.assertEqual(form.initial['duree'], 253)
        self.assertContains(reponse, '4:13')

        # Doublon déjà enregistré -> avertissement affiché
        Extrait.objects.create(
            titreExtrait='Déjà là', ordreSequence=1, urlYoutube='https://youtu.be/1NYQ65FTEC8', interview=interview,
        )
        reponse_dup = self.client.get(
            reverse('admin_ajouter', args=['extrait']),
            {'url': 'https://www.youtube.com/watch?v=1NYQ65FTEC8'},
        )
        self.assertContains(reponse_dup, 'déjà enregistrée')

    def test_ajout_modification_suppression(self, *_):
        self.client.force_login(self.admin)
        reponse = self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'Interview Zed',
            'dateMiseEnLigne': '2025-03-01',
            'nouvel_artiste': 'Zed',
            'nouveau_lieu': 'Salle',
            'ville_nouveau_lieu': 'Tours',
            'pays_nouveau_lieu': 'France',
        })
        self.assertRedirects(reponse, reverse('admin_videos'))
        interview = Interview.objects.get(titreInterview='Interview Zed')
        self.assertEqual(interview.artiste.nomArtiste, 'Zed')
        self.assertEqual(interview.lieu.villeLieu, 'Tours')

        # Extrait 1 : numéro automatique et nouvelle question
        data_e1 = {
            'titreExtrait': 'Zed 1',
            'urlVimeo': 'https://vimeo.com/1',
            'dateMiseEnLigne': '2025-03-01',
            'interview': interview.pk,
            **donnees_formset([{'nouvelle_question': 'Pourquoi ?', 'timecode': '0:05'}]),
        }
        self.assertRedirects(self.client.post(reverse('admin_ajouter', args=['extrait']), data_e1), reverse('admin_videos'))

        # Extrait 2 : question existante
        data_e2 = {
            'titreExtrait': 'Zed 2',
            'urlYoutube': 'https://youtu.be/zed2',
            'dateMiseEnLigne': '2025-03-01',
            'interview': interview.pk,
            **donnees_formset([{'question': str(self.question.pk), 'timecode': '0:00'}]),
        }
        self.assertRedirects(self.client.post(reverse('admin_ajouter', args=['extrait']), data_e2), reverse('admin_videos'))
        self.assertEqual([e.ordreSequence for e in interview.extraits.all()], [1, 2])

        # Modification de l'extrait 2 (GET puis POST avec durée et timecode)
        extrait = Extrait.objects.get(titreExtrait='Zed 2')
        lien = extrait.timecodes.first()
        self.assertEqual(self.client.get(reverse('admin_modifier', args=['extrait', extrait.pk])).status_code, 200)
        data_modif = {
            'titreExtrait': 'Zed 2 bis',
            'urlYoutube': 'https://youtu.be/zed2',
            'dateMiseEnLigne': '2025-03-01',
            'interview': interview.pk,
            'ordreSequence': 2,
            'duree': '1:02:03',
            **donnees_formset([
                {'idQuestionExtrait': str(lien.pk), 'question': str(self.question.pk), 'timecode': '0:30'},
            ], initial=1),
        }
        self.assertRedirects(
            self.client.post(reverse('admin_modifier', args=['extrait', extrait.pk]), data_modif),
            reverse('admin_videos'),
        )
        extrait.refresh_from_db()
        self.assertEqual((extrait.titreExtrait, extrait.duree), ('Zed 2 bis', 3723))
        self.assertEqual(interview.duree_totale, 3723)
        self.assertEqual(extrait.timecodes.first().timecode, 30)

        # Suppression d'un seul extrait (GET confirmation -> extraits_lies vide, puis POST)
        extrait1 = Extrait.objects.get(titreExtrait='Zed 1')
        url_suppr_e1 = reverse('admin_supprimer', args=['extrait', extrait1.pk])
        resp_get_e1 = self.client.get(url_suppr_e1)
        self.assertEqual(resp_get_e1.context['extraits_lies'], [])
        self.assertRedirects(self.client.post(url_suppr_e1), reverse('admin_videos'))
        self.assertFalse(Extrait.objects.filter(pk=extrait1.pk).exists())
        self.assertTrue(Interview.objects.filter(pk=interview.pk).exists())

        # Suppression de l'interview : confirmation d'abord, puis cascade sur les extraits restants
        url_suppr_int = reverse('admin_supprimer', args=['interview', interview.pk])
        self.assertContains(self.client.get(url_suppr_int), '1 extrait')
        self.assertTrue(Interview.objects.filter(pk=interview.pk).exists())
        self.assertRedirects(self.client.post(url_suppr_int), reverse('admin_videos'))
        self.assertFalse(Interview.objects.filter(pk=interview.pk).exists())
        self.assertFalse(Extrait.objects.exists())

    def test_interviews_et_leurs_extraits(self, *_):
        self.client.force_login(self.admin)
        interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=self.rivkah)
        extrait = Extrait.objects.create(
            titreExtrait='Rivkah 1', ordreSequence=1, urlYoutube='https://youtu.be/un', interview=interview,
        )
        QuestionExtrait.objects.create(extrait=extrait, question=self.question, timecode=0)

        page = self.client.get(reverse('admin_videos')).content.decode()
        self.assertLess(page.index(f'id="extraits-{interview.pk}" hidden'), page.index('Rivkah 1'))

        # « Ajouter un extrait à cette interview » pré-sélectionne l'interview
        reponse = self.client.get(reverse('admin_ajouter', args=['extrait']), {'interview': interview.pk})
        self.assertEqual(str(reponse.context['form'].initial['interview']), str(interview.pk))

    def test_nouveau_genre(self, *_):
        self.client.force_login(self.admin)
        self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'Interview Rivkah',
            'artiste': self.rivkah.pk,
            'dateMiseEnLigne': '2025-03-01',
            'nouveau_genre': 'Électro',
            'couleur_nouveau_genre': '#1DB954',
        })
        genre = GenreMusical.objects.get(nomGenre='Électro')
        self.assertEqual(genre.codeCouleur, '#1DB954')
        self.assertIn(genre, self.rivkah.genres.all())

        # Couleur invalide : refusée
        reponse = self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'X',
            'artiste': self.rivkah.pk,
            'dateMiseEnLigne': '2025-03-01',
            'nouveau_genre': 'Jazz',
            'couleur_nouveau_genre': 'rouge',
        })
        self.assertIn('couleur_nouveau_genre', reponse.context['form'].errors)

    def test_erreurs_et_atomicite_formset(self, *_):
        self.client.force_login(self.admin)
        reponse = self.client.post(reverse('admin_ajouter', args=['interview']), {
            'titreInterview': 'X',
            'dateMiseEnLigne': '2025-03-01',
            '_auto': ['titreInterview'],
        })
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('artiste', reponse.context['form'].errors)
        self.assertIn('titreInterview', reponse.context['auto'])
        self.assertFalse(Interview.objects.exists())

        # Un extrait sans URL YouTube/Vimeo est refusé
        interview = Interview.objects.create(titreInterview='I', artiste=self.rivkah)
        reponse = self.client.post(reverse('admin_ajouter', args=['extrait']), {
            'titreExtrait': 'Y',
            'dateMiseEnLigne': '2025-03-01',
            'interview': interview.pk,
            **donnees_formset([{'question': str(self.question.pk), 'timecode': '0:00'}]),
        })
        self.assertIn('urlYoutube', reponse.context['form'].errors)
        self.assertFalse(Extrait.objects.exists())

        # Extrait valide mais formset sans question -> extrait NON créé en base
        reponse_sans_q = self.client.post(reverse('admin_ajouter', args=['extrait']), {
            'titreExtrait': 'Sans question',
            'urlYoutube': 'https://youtu.be/sansq',
            'dateMiseEnLigne': '2025-03-01',
            'interview': interview.pk,
            **donnees_formset([{'question': '', 'nouvelle_question': '', 'timecode': ''}]),
        })
        self.assertEqual(reponse_sans_q.status_code, 200)
        self.assertFalse(Extrait.objects.exists())
