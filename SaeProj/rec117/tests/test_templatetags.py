import io
import json
from unittest import mock

from django.test import TestCase

from rec117.models import Artiste, Extrait, Interview
from rec117.templatetags import videos


class TemplateTagsVideosTests(TestCase):
    def setUp(self):
        videos.miniature_oembed.cache_clear()
        self.artiste = Artiste.objects.create(nomArtiste='Rivkah')

    def tearDown(self):
        videos.miniature_oembed.cache_clear()

    def test_miniature_oembed_succes_et_cache(self):
        flux = io.BytesIO(json.dumps({'thumbnail_url': 'https://img.example/yt.jpg'}).encode('utf-8'))
        fausse_reponse = mock.MagicMock()
        fausse_reponse.__enter__.return_value = flux

        with mock.patch.object(videos, 'urlopen', return_value=fausse_reponse) as mock_open:
            url1 = videos.miniature_oembed('youtube', 'https://youtu.be/abc')
            url2 = videos.miniature_oembed('youtube', 'https://youtu.be/abc')

        self.assertEqual(url1, 'https://img.example/yt.jpg')
        self.assertEqual(url2, 'https://img.example/yt.jpg')
        self.assertEqual(mock_open.call_count, 1)

    def test_miniature_oembed_erreur_reseau(self):
        with mock.patch.object(videos, 'urlopen', side_effect=OSError('timeout')):
            self.assertEqual(videos.miniature_oembed('vimeo', 'https://vimeo.com/123'), '')

    @mock.patch.object(videos, 'miniature_oembed', side_effect=lambda p, u: f'{p}:{u}')
    def test_filtre_miniature(self, _):
        self.assertEqual(
            videos.miniature('https://youtu.be/a', 'https://vimeo.com/1'),
            'youtube:https://youtu.be/a',
        )
        self.assertEqual(videos.miniature('', 'https://vimeo.com/1'), 'vimeo:https://vimeo.com/1')
        self.assertEqual(videos.miniature('', ''), '')

    @mock.patch.object(videos, 'miniature_oembed', side_effect=lambda p, u: f'{p}:{u}')
    def test_filtre_miniature_de(self, _):
        # None -> chaîne vide
        self.assertEqual(videos.miniature_de(None), '')

        # Interview avec urlMiniature enregistrée
        interview_avec_img = Interview.objects.create(
            titreInterview='Avec image',
            artiste=self.artiste,
            urlMiniature='https://img.example/direct.jpg',
        )
        self.assertEqual(videos.miniature_de(interview_avec_img), 'https://img.example/direct.jpg')

        # Interview sans image et sans extrait -> ''
        interview_vide = Interview.objects.create(titreInterview='Vide', artiste=self.artiste)
        self.assertEqual(videos.miniature_de(interview_vide), '')

        # Interview sans image mais avec extrait -> prend celle du 1er extrait
        extrait = Extrait.objects.create(
            titreExtrait='Premier',
            ordreSequence=1,
            urlYoutube='https://youtu.be/premier',
            interview=interview_vide,
        )
        self.assertEqual(videos.miniature_de(interview_vide), 'youtube:https://youtu.be/premier')

        # Extrait avec urlMiniature directe
        extrait.urlMiniature = 'https://img.example/extrait.jpg'
        extrait.save()
        self.assertEqual(videos.miniature_de(extrait), 'https://img.example/extrait.jpg')
        self.assertEqual(videos.miniature_de(interview_vide), 'https://img.example/extrait.jpg')

    def test_filtre_duree(self):
        self.assertEqual(videos.duree(253), '4:13')
        self.assertEqual(videos.duree(3853), '1:04:13')
        self.assertEqual(videos.duree(0), '0:00')
        self.assertEqual(videos.duree(None), '')
