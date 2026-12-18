from django import forms
from django.contrib.auth.models import User
from django.test import TestCase

from rec117.forms import (
    ConfigurationSiteForm,
    DureeField,
    ExtraitForm,
    InscriptionForm,
    InterviewForm,
    ProfilUtilisateurForm,
    QuestionExtraitForm,
    QuestionExtraitFormSet,
    UrlForm,
    formater_duree,
)
from rec117.models import (
    Artiste,
    Extrait,
    GenreMusical,
    Interview,
    Lieu,
    ProfilUtilisateur,
    Question,
    QuestionExtrait,
)


def donnees_formset(lignes, initial=0):
    """Construit un dictionnaire POST pour QuestionExtraitFormSet (prefix='questions')."""
    data = {
        'questions-TOTAL_FORMS': str(len(lignes)),
        'questions-INITIAL_FORMS': str(initial),
        'questions-MIN_NUM_FORMS': '0',
        'questions-MAX_NUM_FORMS': '1000',
    }
    for i, ligne in enumerate(lignes):
        for cle, valeur in ligne.items():
            data[f'questions-{i}-{cle}'] = valeur
    return data


class DureeEtFormaterTests(TestCase):
    def test_formater_duree(self):
        self.assertEqual(formater_duree(None), '')
        self.assertEqual(formater_duree(''), '')
        self.assertEqual(formater_duree(0), '0:00')
        self.assertEqual(formater_duree(5), '0:05')
        self.assertEqual(formater_duree(253), '4:13')
        self.assertEqual(formater_duree(3853), '1:04:13')

    def test_duree_field_prepare_et_to_python(self):
        champ = DureeField(required=False)
        self.assertEqual(champ.prepare_value(253), '4:13')
        self.assertEqual(champ.prepare_value('4:13'), '4:13')
        self.assertIsNone(champ.prepare_value(None))

        self.assertIsNone(champ.to_python(''))
        self.assertIsNone(champ.to_python('   '))
        self.assertIsNone(champ.to_python(None))
        self.assertEqual(champ.to_python('253'), 253)
        self.assertEqual(champ.to_python('4:13'), 253)
        self.assertEqual(champ.to_python('1:04:13'), 3853)

        for invalide in ['abc', '1:2:3:4', '-10', '4:123']:
            with self.assertRaises(forms.ValidationError):
                champ.to_python(invalide)


class FormulairesSimplesTests(TestCase):
    def test_inscription_form_commit_false_et_true(self):
        form = InscriptionForm(data={
            'username': 'nouvel_utilisateur',
            'password1': 'MotDePasse-solide-123',
            'password2': 'MotDePasse-solide-123',
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(set(form.fields), {'username', 'password1', 'password2'})

        user_non_sauve = form.save(commit=False)
        self.assertFalse(user_non_sauve.is_staff)
        self.assertFalse(user_non_sauve.is_superuser)
        self.assertIsNone(user_non_sauve.pk)

        user_sauve = form.save(commit=True)
        self.assertTrue(User.objects.filter(pk=user_sauve.pk, is_staff=False, is_superuser=False).exists())

    def test_profil_utilisateur_form(self):
        user = User.objects.create_user('u1', password='x')
        profil = ProfilUtilisateur.objects.create(user=user)
        form_ok = ProfilUtilisateurForm(data={'lecteurPrefere': 'VIMEO'}, instance=profil)
        self.assertTrue(form_ok.is_valid())
        form_ko = ProfilUtilisateurForm(data={'lecteurPrefere': 'AUTRE'}, instance=profil)
        self.assertFalse(form_ko.is_valid())

    def test_configuration_site_form(self):
        self.assertTrue(ConfigurationSiteForm(data={'nombre_videos_carrousel': 10}).is_valid())
        self.assertFalse(ConfigurationSiteForm(data={'nombre_videos_carrousel': 0}).is_valid())
        self.assertFalse(ConfigurationSiteForm(data={'nombre_videos_carrousel': 51}).is_valid())

    def test_url_form(self):
        self.assertTrue(UrlForm(data={'url': 'https://youtu.be/abc'}).is_valid())
        self.assertFalse(UrlForm(data={'url': ''}).is_valid())


class InterviewFormTests(TestCase):
    def setUp(self):
        self.genre = GenreMusical.objects.create(nomGenre='Rock', codeCouleur='#112233')
        self.artiste = Artiste.objects.create(nomArtiste='Rivkah')

    def _base_data(self, **extras):
        data = {
            'titreInterview': 'Interview Test',
            'dateMiseEnLigne': '2025-03-01',
            'artiste': self.artiste.pk,
        }
        data.update(extras)
        return data

    def test_erreurs_validation(self):
        # Ni artiste ni nouvel_artiste
        form = InterviewForm(data={'titreInterview': 'X', 'dateMiseEnLigne': '2025-03-01'})
        self.assertFalse(form.is_valid())
        self.assertIn('artiste', form.errors)

        # Nouveau lieu sans ville
        form = InterviewForm(data=self._base_data(nouveau_lieu='Salle A', ville_nouveau_lieu=''))
        self.assertFalse(form.is_valid())
        self.assertIn('ville_nouveau_lieu', form.errors)

        # Couleur invalide
        form = InterviewForm(data=self._base_data(nouveau_genre='Jazz', couleur_nouveau_genre='rouge'))
        self.assertFalse(form.is_valid())
        self.assertIn('couleur_nouveau_genre', form.errors)

    def test_creation_nouvel_artiste_genres_et_lieu(self):
        form = InterviewForm(data={
            'titreInterview': 'Session Tours',
            'dateMiseEnLigne': '2025-03-01',
            'nouvel_artiste': '  Zed  ',
            'genres_nouvel_artiste': [self.genre.pk],
            'nouveau_genre': 'Électro',
            'couleur_nouveau_genre': '',  # doit retomber sur #888888
            'nouveau_lieu': 'Le Temps Machine',
            'ville_nouveau_lieu': 'Joué-lès-Tours',
            'pays_nouveau_lieu': 'France',
        })
        self.assertTrue(form.is_valid(), form.errors)
        interview = form.save()
        self.assertEqual(interview.artiste.nomArtiste, 'Zed')
        self.assertEqual(interview.lieu.nomLieu, 'Le Temps Machine')
        electro = GenreMusical.objects.get(nomGenre='Électro')
        self.assertEqual(electro.codeCouleur, '#888888')
        self.assertCountEqual(list(interview.artiste.genres.all()), [self.genre, electro])

    def test_reutilisation_artiste_et_genre_existants_insensible_casse(self):
        form = InterviewForm(data={
            'titreInterview': 'Session 2',
            'dateMiseEnLigne': '2025-03-01',
            'nouvel_artiste': 'rivkah',
            'nouveau_genre': 'ROCK',
            'couleur_nouveau_genre': '#FFFFFF',
        })
        self.assertTrue(form.is_valid(), form.errors)
        interview = form.save(commit=False)
        self.assertEqual(interview.artiste.pk, self.artiste.pk)
        self.assertEqual(Artiste.objects.count(), 1)
        self.assertEqual(GenreMusical.objects.count(), 1)
        self.assertIsNone(interview.pk)


class ExtraitEtQuestionFormSetTests(TestCase):
    def setUp(self):
        self.artiste = Artiste.objects.create(nomArtiste='Rivkah')
        self.interview = Interview.objects.create(titreInterview='Interview Rivkah', artiste=self.artiste)
        self.q1 = Question.objects.create(texteQuestion='Présentation')
        self.q2 = Question.objects.create(texteQuestion='Influences')

    def test_extrait_form_validations_et_ordre_auto(self):
        # Sans URL YouTube ni Vimeo
        form = ExtraitForm(data={
            'titreExtrait': 'Sans lien',
            'dateMiseEnLigne': '2025-03-01',
            'interview': self.interview.pk,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('urlYoutube', form.errors)

        # Ordre automatique = 1 puis 2
        f1 = ExtraitForm(data={
            'titreExtrait': 'E1',
            'urlYoutube': 'https://youtu.be/e1',
            'dateMiseEnLigne': '2025-03-01',
            'interview': self.interview.pk,
            'duree': '4:13',
        })
        self.assertTrue(f1.is_valid(), f1.errors)
        e1 = f1.save()
        self.assertEqual(e1.ordreSequence, 1)
        self.assertEqual(e1.duree, 253)

        f2 = ExtraitForm(data={
            'titreExtrait': 'E2',
            'urlVimeo': 'https://vimeo.com/2',
            'dateMiseEnLigne': '2025-03-01',
            'interview': self.interview.pk,
        })
        self.assertTrue(f2.is_valid(), f2.errors)
        e2 = f2.save()
        self.assertEqual(e2.ordreSequence, 2)

    def test_question_extrait_form_unitaire(self):
        extrait = Extrait.objects.create(
            titreExtrait='E1', ordreSequence=1, duree=200,
            urlYoutube='https://youtu.be/e1', interview=self.interview,
        )
        # Ni question ni nouvelle_question -> erreur
        form_vide = QuestionExtraitForm(data={'question': '', 'nouvelle_question': '   ', 'timecode': ''})
        self.assertFalse(form_vide.is_valid())
        self.assertIn('question', form_vide.errors)
        self.assertEqual(form_vide.texte_question(), '')

        # DELETE coché -> ignore la validation
        form_del = QuestionExtraitForm(data={'question': '', 'nouvelle_question': '', 'DELETE': 'on'})
        form_del.fields['DELETE'] = forms.BooleanField(required=False)
        self.assertTrue(form_del.is_valid(), form_del.errors)

        # Réutilisation d'une question existante insensible à la casse via nouvelle_question + timecode par défaut 0
        form_reuse = QuestionExtraitForm(data={'nouvelle_question': 'présentation', 'timecode': ''})
        self.assertTrue(form_reuse.is_valid(), form_reuse.errors)
        self.assertEqual(form_reuse.texte_question(), 'présentation')
        lien = form_reuse.save(commit=False)
        lien.extrait = extrait
        lien.save()
        self.assertEqual(lien.question_id, self.q1.pk)
        self.assertEqual(lien.timecode, 0)
        self.assertEqual(Question.objects.count(), 2)

        # En édition, __init__ pré-sélectionne initial['question']
        form_edit = QuestionExtraitForm(instance=lien)
        self.assertEqual(form_edit.initial['question'], self.q1.pk)

    def test_formset_erreurs_doublon_timecode_et_aucune_question(self):
        extrait = Extrait.objects.create(
            titreExtrait='E1', ordreSequence=1, duree=100,
            urlYoutube='https://youtu.be/e1', interview=self.interview,
        )

        # 0 question (ligne vide non modifiée) -> erreur globale
        fs_vide = QuestionExtraitFormSet(
            data=donnees_formset([{'question': '', 'nouvelle_question': '', 'timecode': ''}]),
            instance=extrait,
            prefix='questions',
        )
        self.assertFalse(fs_vide.is_valid())
        self.assertIn('Ajoutez au moins une question', str(fs_vide.non_form_errors()))

        # Erreur individuelle sur une ligne (timecode invalide) -> arrêt anticipé dans clean()
        fs_err = QuestionExtraitFormSet(
            data=donnees_formset([{'question': str(self.q1.pk), 'timecode': 'invalide'}]),
            instance=extrait,
            prefix='questions',
        )
        self.assertFalse(fs_err.is_valid())
        self.assertIn('timecode', fs_err.forms[0].errors)

        # Doublon (question existante + même texte dans nouvelle_question)
        fs_doublon = QuestionExtraitFormSet(
            data=donnees_formset([
                {'question': str(self.q1.pk), 'timecode': '0:10'},
                {'nouvelle_question': 'PRÉSENTATION', 'timecode': '0:30'},
            ]),
            instance=extrait,
            prefix='questions',
        )
        self.assertFalse(fs_doublon.is_valid())
        self.assertIn('déjà dans la liste', str(fs_doublon.forms[1].errors))

        # Timecode dépassant la durée de l'extrait (100 s)
        fs_depasse = QuestionExtraitFormSet(
            data=donnees_formset([{'question': str(self.q1.pk), 'timecode': '2:00'}]),
            instance=extrait,
            prefix='questions',
        )
        self.assertFalse(fs_depasse.is_valid())
        self.assertIn('dépasse la durée', str(fs_depasse.forms[0].errors))

    def test_formset_sauvegarde_et_suppression_ligne(self):
        extrait = Extrait.objects.create(
            titreExtrait='E1', ordreSequence=1, duree=300,
            urlYoutube='https://youtu.be/e1', interview=self.interview,
        )
        # Ajout de 2 questions (une existante + une nouvelle) + 1 ligne vide ignorée
        fs = QuestionExtraitFormSet(
            data=donnees_formset([
                {'question': str(self.q1.pk), 'timecode': '0:15'},
                {'nouvelle_question': 'Nouvelle question ?', 'timecode': '1:30'},
                {'question': '', 'nouvelle_question': '', 'timecode': ''},
            ]),
            instance=extrait,
            prefix='questions',
        )
        self.assertTrue(fs.is_valid(), (fs.errors, fs.non_form_errors()))
        fs.save()
        liens = list(extrait.timecodes.all())
        self.assertEqual(len(liens), 2)
        self.assertEqual(liens[0].timecode, 15)
        self.assertEqual(liens[1].timecode, 90)
        self.assertEqual(liens[1].question.texteQuestion, 'Nouvelle question ?')

        # Suppression de la première ligne et conservation de la deuxième
        fs_edit = QuestionExtraitFormSet(
            data=donnees_formset([
                {'idQuestionExtrait': str(liens[0].pk), 'question': str(liens[0].question_id), 'timecode': '0:15', 'DELETE': 'on'},
                {'idQuestionExtrait': str(liens[1].pk), 'question': str(liens[1].question_id), 'timecode': '1:45'},
            ], initial=2),
            instance=extrait,
            prefix='questions',
        )
        self.assertTrue(fs_edit.is_valid(), (fs_edit.errors, fs_edit.non_form_errors()))
        fs_edit.save()
        liens_apres = list(extrait.timecodes.all())
        self.assertEqual(len(liens_apres), 1)
        self.assertEqual(liens_apres[0].timecode, 105)
