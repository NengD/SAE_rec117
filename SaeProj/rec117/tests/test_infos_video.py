import datetime
import json
from unittest import mock

from django.test import TestCase

from rec117 import infos_video


PAGE_YOUTUBE = '''<html><meta property="og:title" content="Interview Rivkah &amp; Cie">
<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"1NYQ65FTEC8","lengthSeconds":"253",
"shortDescription":"Rivkah parle de son univers.\\nBonne \\u00e9coute !","author":"Studio"},
"microformat":{"playerMicroformatRenderer":{"publishDate":"2025-01-15T02:00:00-08:00"}}};</script></html>'''


def faux_reseau(adresse):
    if 'youtube.com/oembed' in adresse:
        return json.dumps({
            'title': 'Interview Rivkah - rec117',
            'author_name': 'Studio Orléans',
            'thumbnail_url': 'https://i.ytimg.com/vi/1NYQ65FTEC8/hqdefault.jpg',
        })
    if 'youtube.com/watch' in adresse:
        return PAGE_YOUTUBE
    if 'vimeo.com/api/oembed' in adresse:
        return json.dumps({
            'title': 'Gontard extrait',
            'author_name': 'Studio',
            'duration': 95,
            'description': 'Description Vimeo',
            'upload_date': '2025-02-01 10:00:00',
            'thumbnail_url': 'https://i.vimeocdn.com/video/123-d_295x166',
        })
    raise OSError('pas de réseau')


class AnalyseUrlTests(TestCase):
    def test_formats_youtube(self):
        for url in [
            'https://www.youtube.com/watch?v=1NYQ65FTEC8&t=10s',
            'https://youtu.be/1NYQ65FTEC8',
            'youtube.com/shorts/1NYQ65FTEC8',
            'https://m.youtube.com/watch?v=1NYQ65FTEC8',
            'https://www.youtube.com/embed/1NYQ65FTEC8',
            'https://music.youtube.com/watch?v=1NYQ65FTEC8',
            'https://www.youtube-nocookie.com/live/1NYQ65FTEC8',
            'https://youtube.com/v/1NYQ65FTEC8',
        ]:
            self.assertEqual(infos_video.analyser_url(url), ('youtube', '1NYQ65FTEC8'), url)

    def test_formats_vimeo(self):
        self.assertEqual(infos_video.analyser_url('https://vimeo.com/1128762950'), ('vimeo', '1128762950'))
        self.assertEqual(
            infos_video.analyser_url('https://player.vimeo.com/video/1128762950?h=ab12cd34ef'),
            ('vimeo', '1128762950/ab12cd34ef'),
        )
        self.assertEqual(
            infos_video.analyser_url('https://vimeo.com/1128762950/ab12cd34ef'),
            ('vimeo', '1128762950/ab12cd34ef'),
        )
        self.assertEqual(
            infos_video.analyser_url('vimeo.com/channels/staffpicks/1128762950'),
            ('vimeo', '1128762950'),
        )

    def test_urls_inconnues_ou_vides(self):
        for url in [
            None,
            '',
            '   ',
            'https://example.com/video',
            'https://youtu.be/',
            'https://youtube.com/channel/UC123',
            'https://vimeo.com/about',
        ]:
            self.assertEqual(infos_video.analyser_url(url), (None, None), repr(url))

    def test_url_propre(self):
        self.assertEqual(infos_video.url_propre('youtube', 'ABC123'), 'https://youtu.be/ABC123')
        self.assertEqual(infos_video.url_propre('vimeo', '123456/abcdef'), 'https://vimeo.com/123456/abcdef')


class OutilsInfosVideoTests(TestCase):
    def test_telecharger(self):
        fausse_reponse = mock.MagicMock()
        fausse_reponse.__enter__.return_value = fausse_reponse
        fausse_reponse.read.return_value = b'bonjour \xc3\xa9 \xff'

        with mock.patch.object(infos_video, 'urlopen', return_value=fausse_reponse) as mock_open:
            contenu = infos_video._telecharger('https://example.com/test')

        self.assertEqual(contenu, 'bonjour é \ufffd')
        requete, kwargs = mock_open.call_args.args[0], mock_open.call_args.kwargs
        self.assertEqual(requete.full_url, 'https://example.com/test')
        self.assertEqual(kwargs['timeout'], infos_video.DELAI)

    def test_date(self):
        self.assertEqual(infos_video._date('2025-01-15T10:00:00-08:00'), datetime.date(2025, 1, 15))
        self.assertEqual(infos_video._date('2025-02-01 10:00:00'), datetime.date(2025, 2, 1))
        self.assertIsNone(infos_video._date('pas-une-date'))
        self.assertIsNone(infos_video._date(''))

    def test_duree_iso(self):
        self.assertEqual(infos_video._duree_iso('PT1H4M13S'), 3853)
        self.assertEqual(infos_video._duree_iso('P1DT2H3M4S'), 93784)
        self.assertEqual(infos_video._duree_iso('PT45S'), 45)
        self.assertIsNone(infos_video._duree_iso('P'))
        self.assertIsNone(infos_video._duree_iso(''))
        self.assertIsNone(infos_video._duree_iso(None))
        self.assertIsNone(infos_video._duree_iso('invalid'))

    def test_chaine_json(self):
        page = r'{"shortDescription":"Ligne 1\n\u00e9","casse":"\x"}'
        self.assertEqual(infos_video._chaine_json(page, 'shortDescription'), 'Ligne 1\né')
        self.assertIsNone(infos_video._chaine_json(page, 'inexistant'))
        self.assertIsNone(infos_video._chaine_json(page, 'casse'))

    def test_meta(self):
        page = (
            '<meta property="og:title" content="Rock &amp; Roll">'
            '<meta content="PT2M10S" itemprop="duration">'
            '<meta name="description" content="Texte &#39;ok&#39;">'
        )
        self.assertEqual(infos_video._meta(page, 'og:title'), 'Rock & Roll')
        self.assertEqual(infos_video._meta(page, 'duration'), 'PT2M10S')
        self.assertEqual(infos_video._meta(page, 'description'), "Texte 'ok'")
        self.assertIsNone(infos_video._meta(page, 'absent'))

    def test_lire_page_youtube_fallbacks(self):
        # Pas de lengthSeconds valide -> utilise meta duration, og:description, datePublished, ownerChannelName
        page = (
            '<html>'
            '<meta itemprop="duration" content="PT3M05S">'
            '<meta property="og:description" content="Desc meta">'
            '<meta itemprop="datePublished" content="2024-11-20">'
            '<meta property="og:title" content="Titre meta">'
            '<script>{"lengthSeconds":"abc","ownerChannelName":"ChaineB"}</script>'
            '</html>'
        )
        infos = infos_video.lire_page_youtube(page)
        self.assertEqual(infos['duree'], 185)
        self.assertEqual(infos['description'], 'Desc meta')
        self.assertEqual(infos['date'], datetime.date(2024, 11, 20))
        self.assertEqual(infos['titre'], 'Titre meta')
        self.assertEqual(infos['auteur'], 'ChaineB')

    def test_lire_page_youtube_vide(self):
        infos = infos_video.lire_page_youtube('<html></html>')
        self.assertEqual(
            infos,
            {'duree': None, 'description': None, 'date': None, 'titre': None, 'auteur': None},
        )


@mock.patch.object(infos_video, '_telecharger', side_effect=faux_reseau)
class RecupererInfosTests(TestCase):
    def test_youtube(self, _):
        infos = infos_video.recuperer_infos('https://www.youtube.com/watch?v=1NYQ65FTEC8')
        self.assertEqual(infos['plateforme'], 'youtube')
        self.assertEqual(infos['url'], 'https://youtu.be/1NYQ65FTEC8')
        self.assertEqual(infos['titre'], 'Interview Rivkah - rec117')
        self.assertEqual(infos['auteur'], 'Studio Orléans')
        self.assertEqual(infos['duree'], 253)
        self.assertEqual(infos['description'], 'Rivkah parle de son univers.\nBonne écoute !')
        self.assertEqual(infos['date'], datetime.date(2025, 1, 15))
        self.assertIsNone(infos['erreur'])

    def test_vimeo(self, _):
        infos = infos_video.recuperer_infos('https://vimeo.com/1128786403')
        self.assertEqual(infos['plateforme'], 'vimeo')
        self.assertEqual(infos['url'], 'https://vimeo.com/1128786403')
        self.assertEqual(infos['titre'], 'Gontard extrait')
        self.assertEqual(infos['duree'], 95)
        self.assertEqual(infos['date'], datetime.date(2025, 2, 1))
        self.assertEqual(infos['description'], 'Description Vimeo')
        self.assertIsNone(infos['erreur'])

    def test_url_non_reconnue(self, _):
        infos = infos_video.recuperer_infos('  https://example.com/autre  ')
        self.assertIsNone(infos['plateforme'])
        self.assertEqual(infos['url'], 'https://example.com/autre')
        self.assertIn('YouTube ou Vimeo', infos['erreur'])


class ReseauPartielEtPanneTests(TestCase):
    @mock.patch.object(infos_video, '_telecharger', side_effect=OSError)
    def test_youtube_sans_reseau(self, _):
        infos = infos_video.recuperer_infos('https://youtu.be/1NYQ65FTEC8')
        self.assertIsNone(infos['titre'])
        self.assertIn('YouTube', infos['erreur'])
        # La miniature YouTube se déduit de l'identifiant, même sans réseau
        self.assertEqual(infos['miniature'], 'https://i.ytimg.com/vi/1NYQ65FTEC8/hqdefault.jpg')

    @mock.patch.object(infos_video, '_telecharger', side_effect=OSError)
    def test_vimeo_sans_reseau(self, _):
        infos = infos_video.recuperer_infos('https://vimeo.com/1128786403')
        self.assertIsNone(infos['titre'])
        self.assertIsNone(infos['miniature'])
        self.assertIn('Vimeo', infos['erreur'])

    def test_youtube_oembed_en_panne_mais_page_ok(self):
        def uniquement_page(adresse):
            if 'oembed' in adresse:
                raise OSError('oEmbed KO')
            return PAGE_YOUTUBE

        with mock.patch.object(infos_video, '_telecharger', side_effect=uniquement_page):
            infos = infos_video.recuperer_infos('https://youtu.be/1NYQ65FTEC8')

        self.assertEqual(infos['titre'], 'Interview Rivkah & Cie')
        self.assertEqual(infos['auteur'], 'Studio')
        self.assertEqual(infos['duree'], 253)
        self.assertEqual(infos['miniature'], 'https://i.ytimg.com/vi/1NYQ65FTEC8/hqdefault.jpg')
        self.assertIsNone(infos['erreur'])

    def test_youtube_page_en_panne_mais_oembed_ok(self):
        def uniquement_oembed(adresse):
            if 'oembed' in adresse:
                return faux_reseau(adresse)
            raise OSError('page KO')

        with mock.patch.object(infos_video, '_telecharger', side_effect=uniquement_oembed):
            infos = infos_video.recuperer_infos('https://youtu.be/1NYQ65FTEC8')

        self.assertEqual(infos['titre'], 'Interview Rivkah - rec117')
        self.assertIsNone(infos['duree'])
        self.assertIsNone(infos['erreur'])
