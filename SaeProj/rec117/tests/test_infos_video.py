import datetime
import json
from unittest import mock

from django.test import TestCase

from rec117 import infos_video


class AnalyseUrlTests(TestCase):
    def test_formats_youtube(self):
        for url in ['https://www.youtube.com/watch?v=1NYQ65FTEC8&t=10s', 'https://youtu.be/1NYQ65FTEC8',
                    'youtube.com/shorts/1NYQ65FTEC8', 'https://m.youtube.com/watch?v=1NYQ65FTEC8',
                    'https://www.youtube.com/embed/1NYQ65FTEC8']:
            self.assertEqual(infos_video.analyser_url(url), ('youtube', '1NYQ65FTEC8'), url)

    def test_formats_vimeo(self):
        self.assertEqual(infos_video.analyser_url('https://vimeo.com/1128762950'), ('vimeo', '1128762950'))
        self.assertEqual(infos_video.analyser_url('https://player.vimeo.com/video/1128762950?h=ab12cd34ef'),
                         ('vimeo', '1128762950/ab12cd34ef'))
        self.assertEqual(infos_video.analyser_url('https://vimeo.com/1128762950/ab12cd34ef'),
                         ('vimeo', '1128762950/ab12cd34ef'))

    def test_url_inconnue(self):
        self.assertEqual(infos_video.analyser_url('https://example.com/video'), (None, None))


PAGE_YOUTUBE = '''<html><meta property="og:title" content="Interview Rivkah">
<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"1NYQ65FTEC8","lengthSeconds":"253",
"shortDescription":"Rivkah parle de son univers.\\nBonne \\u00e9coute !","author":"Studio"},
"microformat":{"playerMicroformatRenderer":{"publishDate":"2025-01-15T02:00:00-08:00"}}};</script></html>'''


def faux_reseau(adresse):
    if 'youtube.com/oembed' in adresse:
        return json.dumps({'title': 'Interview Rivkah - rec117', 'author_name': 'Studio Orléans',
                           'thumbnail_url': 'https://i.ytimg.com/vi/1NYQ65FTEC8/hqdefault.jpg'})
    if 'youtube.com/watch' in adresse:
        return PAGE_YOUTUBE
    if 'vimeo.com/api/oembed' in adresse:
        return json.dumps({'title': 'Gontard extrait', 'author_name': 'Studio', 'duration': 95,
                           'description': 'Description Vimeo', 'upload_date': '2025-02-01 10:00:00',
                           'thumbnail_url': 'https://i.vimeocdn.com/video/123-d_295x166'})
    raise OSError('pas de réseau')


@mock.patch.object(infos_video, '_telecharger', side_effect=faux_reseau)
class RecupererInfosTests(TestCase):
    def test_youtube(self, _):
        infos = infos_video.recuperer_infos('https://www.youtube.com/watch?v=1NYQ65FTEC8')
        self.assertEqual(infos['url'], 'https://youtu.be/1NYQ65FTEC8')
        self.assertEqual(infos['titre'], 'Interview Rivkah - rec117')
        self.assertEqual(infos['auteur'], 'Studio Orléans')
        self.assertEqual(infos['duree'], 253)
        self.assertEqual(infos['description'], 'Rivkah parle de son univers.\nBonne écoute !')
        self.assertEqual(infos['date'], datetime.date(2025, 1, 15))
        self.assertIsNone(infos['erreur'])

    def test_vimeo(self, _):
        infos = infos_video.recuperer_infos('https://vimeo.com/1128786403')
        self.assertEqual(infos['duree'], 95)
        self.assertEqual(infos['date'], datetime.date(2025, 2, 1))
        self.assertEqual(infos['description'], 'Description Vimeo')


class SansReseauTests(TestCase):
    @mock.patch.object(infos_video, '_telecharger', side_effect=OSError)
    def test_sans_reseau(self, _):
        infos = infos_video.recuperer_infos('https://youtu.be/1NYQ65FTEC8')
        self.assertIsNone(infos['titre'])
        self.assertTrue(infos['erreur'])
        # La miniature YouTube se déduit de l'identifiant, même sans réseau
        self.assertEqual(infos['miniature'], 'https://i.ytimg.com/vi/1NYQ65FTEC8/hqdefault.jpg')
