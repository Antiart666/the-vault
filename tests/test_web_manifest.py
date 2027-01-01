import json
import struct
import unittest
from pathlib import Path
from unittest.mock import mock_open, patch

import index


ROOT = Path(__file__).resolve().parents[1]
LINKS = (
    '<meta name="theme-color" content="#0d1117">',
    '<link rel="icon" type="image/png" sizes="32x32" href="favicon-32x32.png">',
    '<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">',
    '<link rel="manifest" href="manifest.json">',
)


class WebManifestTests(unittest.TestCase):
    def test_manifest_and_png_dimensions(self):
        manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['name'], 'The Vault of Antichrister')
        self.assertEqual(manifest['short_name'], 'The Vault')
        self.assertEqual(manifest['display'], 'standalone')
        self.assertEqual(manifest['theme_color'], '#0d1117')
        self.assertEqual(manifest['background_color'], '#0d1117')
        self.assertTrue((ROOT / manifest['start_url']).is_file())
        self.assertEqual({icon['src'] for icon in manifest['icons']}, {'icon-192.png', 'icon-512.png'})
        sizes = {
            'favicon-32x32.png': 32, 'apple-touch-icon.png': 180,
            'icon-192.png': 192, 'icon-512.png': 512,
        }
        for icon in manifest['icons']:
            self.assertEqual(icon['type'], 'image/png')
            self.assertIn('maskable', icon['purpose'].split())
            size = sizes[icon['src']]
            self.assertEqual(icon['sizes'], f'{size}x{size}')
        for name, size in sizes.items():
            with self.subTest(name=name), (ROOT / name).open('rb') as image:
                header = image.read(24)
                self.assertEqual(header[:8], b'\x89PNG\r\n\x1a\n')
                self.assertEqual(struct.unpack('>II', header[16:24]), (size, size))

    def test_all_published_pages_include_icon_metadata(self):
        for path in ROOT.glob('*.html'):
            with self.subTest(page=path.name), path.open(encoding='utf-8') as page:
                head = page.read(8192).split('</head>', 1)[0]
                if head.strip() == f'google-site-verification: {path.name}':
                    continue
                for link in LINKS:
                    self.assertIn(link, head)

    def test_published_pages_with_mobile_menu_load_its_stylesheet(self):
        pages_with_menu = 0
        for path in ROOT.glob('*.html'):
            with path.open(encoding='utf-8') as page:
                head = page.read(12000).split('</head>', 1)[0]
            if 'google-site-verification:' not in head:
                pages_with_menu += 1
                with self.subTest(page=path.name):
                    self.assertIn(f'<link rel="stylesheet" href="mobile-menu.css?v={index.ASSET_VERSION}">', head)
        self.assertGreater(pages_with_menu, 0)

    def test_published_pages_include_visitor_counter(self):
        for path in ROOT.glob('*.html'):
            with self.subTest(page=path.name):
                page = path.read_text(encoding='utf-8')
                if page.strip() == f'google-site-verification: {path.name}':
                    continue
                self.assertEqual(page.count(index.FOOTER), 1)
                self.assertEqual(page.count(index.FOOTER_CSS), 1)
                self.assertIn('<script defer src="visitor-counter.js?v=7"></script>', page)

    def test_generator_includes_icon_metadata(self):
        files = mock_open()
        item = {'fname': 'artikel.html', 'cat': 'Artiklar', 'title': 'Artikel', 'content': '<p>Text</p>'}
        with patch.object(index, 'process_manus', return_value=[item]), \
             patch.object(index, 'read_filmlista', return_value=[]), \
             patch.object(index, 'process_pressklipp', return_value=[]), \
             patch.object(index, 'reading_room_items', side_effect=lambda cat: [index.READING_ROOMS[cat]]), \
             patch.object(index, 'reading_room_routes', return_value={}), \
             patch.object(index.os.path, 'isfile', return_value=True), \
             patch('builtins.open', files):
            index.write_site()
        pages = [call.args[0] for call in files().write.call_args_list
                 if call.args[0].startswith('<!DOCTYPE html>')]
        self.assertTrue(pages)
        for page in pages:
            for link in LINKS:
                self.assertIn(link, page)
            self.assertIn(index.FOOTER, page)
            self.assertIn(index.FOOTER_CSS, page)
            self.assertIn('<script defer src="visitor-counter.js?v=7"></script>', page)
            self.assertIn(f'<link rel="stylesheet" href="mobile-menu.css?v={index.ASSET_VERSION}">', page)
            self.assertIn(index.EXTERNAL_MOBILE, page)
            self.assertIn(index.LOGO_LINK, page)
            self.assertIn(
                '<a href="#" style="max-width: 110px; line-height: 1.2;">'
                'Mondofilmer ▼</a>',
                page,
            )
            self.assertIn(
                '<a href="sensationsfilmer_och_mondofilmer_en_genomgång_av.html" '
                'class="mobile-tile">Mondofilmer</a>',
                page,
            )

    def test_information_navigation_links_directly_to_text_page(self):
        files = mock_open()
        items = [
            {'fname': 'artikel.html', 'cat': 'Artiklar', 'title': 'Artikel', 'content': '<p>Text</p>'},
            {
                'fname': 'information_om_the_vault.html',
                'cat': 'Information om The Vault',
                'title': 'Information om The Vault',
                'content': '<p>Text</p>',
            },
        ]
        with patch.object(index, 'process_manus', return_value=items), \
             patch.object(index, 'read_filmlista', return_value=[]), \
             patch.object(index, 'process_pressklipp', return_value=[]), \
             patch.object(index, 'reading_room_items', side_effect=lambda cat: [index.READING_ROOMS[cat]]), \
             patch.object(index, 'reading_room_routes', return_value={}), \
             patch.object(index.os.path, 'isfile', return_value=True), \
             patch('builtins.open', files):
            index.write_site()

        pages = [call.args[0] for call in files().write.call_args_list
                 if call.args[0].startswith('<!DOCTYPE html>')]
        self.assertTrue(pages)
        for page in pages:
            self.assertIn(
                '<a href="information_om_the_vault.html">information om the vault ▼</a>',
                page,
            )
            self.assertIn(
                '<a href="information_om_the_vault.html" class="mobile-tile">'
                'information om the vault</a>',
                page,
            )
            self.assertIn('<a href="#">artiklar ▼</a>', page)

    def test_removed_mondofilmer_pages_redirect_to_the_essay_preface(self):
        routes = (
            'mondofilmer_19992025__nytt_förord_till_uppsats.html',
            'artiklar_mondofilmer_19992025__nytt_förord_til.html',
            'artiklar_mondofilmer_19992025__nytt_förord_till_uppsatsen_14.html',
        )
        destination = 'sensationsfilmer_och_mondofilmer_en_genomgång_av.html#forord'
        title = 'MONDOFILMER (1999/2025) – Nytt förord till uppsatsen'
        for route in routes:
            with self.subTest(route=route):
                page = (ROOT / route).read_text(encoding='utf-8')
                self.assertIn(destination, page)
                self.assertNotIn(title, page)
        essay = (ROOT / 'sensationsfilmer_och_mondofilmer_en_genomgång_av.html').read_text(encoding='utf-8')
        self.assertIn('<h2 id="forord">Förord</h2>', essay)


if __name__ == '__main__':
    unittest.main()
