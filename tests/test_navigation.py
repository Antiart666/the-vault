import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

import index


ROOT = Path(__file__).resolve().parents[1]


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.append(dict(attrs))


class NavigationTests(unittest.TestCase):
    def test_mobile_menu_items_have_fixed_equal_width(self):
        css = (ROOT / 'mobile-menu.css').read_text(encoding='utf-8')
        grid = re.search(r'#mobileMenuOverlay \.mobile-grid \{([^}]*)\}', css).group(1)
        tiles = re.search(r'#mobileMenuOverlay \.mobile-tile \{([^}]*)\}', css).group(1)
        self.assertIn('#mobileMenuOverlay .mobile-grid :is(a, button, li),', css)
        for declaration in ('display: flex;', 'flex-direction: column;',
                            'align-items: center;', 'gap: 12px;'):
            self.assertIn(declaration, grid)
        for declaration in ('display: flex;', 'align-items: center;',
                            'justify-content: center;', 'width: 220px;',
                            'min-width: 220px;', 'max-width: 220px;',
                            'box-sizing: border-box;', 'text-align: center;'):
            self.assertIn(declaration, tiles)
        parser = LinkParser()
        parser.feed(index.MOBILE_OVERLAY)
        self.assertTrue(parser.links)
        self.assertTrue(all('mobile-tile' in link.get('class', '').split() for link in parser.links))

    def test_mobile_logo_header_is_transparent_and_above_menu(self):
        mobile = (ROOT / 'mobile-menu.css').read_text(encoding='utf-8')
        nav = re.search(r'    \.main-nav \{([^}]*)\}', mobile).group(1)
        container = re.search(r'    \.main-nav \.nav-container \{([^}]*)\}', mobile).group(1)
        overlay = re.search(r'    #mobileMenuOverlay\.is-open \{([^}]*)\}', mobile).group(1)
        logo = re.search(r'    \.main-nav a\.logo-link \{([^}]*)\}', mobile).group(1)
        for rule in (nav, container):
            self.assertRegex(rule, r'background:\s*transparent\b')
            self.assertRegex(rule, r'border:\s*none\b')
            self.assertRegex(rule, r'box-shadow:\s*none\b')
        # En z-index på headern skulle stänga in bokens z-index under menyn.
        self.assertIn('z-index: auto !important;', nav)
        self.assertIn('position: fixed;', logo)
        self.assertIn('overflow-y: auto;', overlay)
        logo_z = int(re.search(r'z-index:\s*(\d+)', logo).group(1))
        overlay_z = int(re.search(r'z-index:\s*(\d+)', overlay).group(1))
        self.assertGreater(logo_z, overlay_z)

    def test_mobile_instagram_label_is_short(self):
        self.assertIn(index.INSTAGRAM_ICON + 'Instagram</a>', index.MOBILE_OVERLAY)
        self.assertNotIn('@antichrister_antiart', index.MOBILE_OVERLAY.replace(
            'instagram.com/antichrister_antiart/', ''))

    def test_published_menus_load_current_accent_styles(self):
        pages_with_menu = 0
        for path in ROOT.glob('*.html'):
            page = path.read_text(encoding='utf-8')
            if not re.search(r'<nav class=["\']main-nav["\']', page):
                continue
            pages_with_menu += 1
            with self.subTest(page=path.name):
                self.assertIn(f'href="menu-accent.css?v={index.ASSET_VERSION}"', page)
        self.assertGreater(pages_with_menu, 0)

    def test_external_links_in_both_homepage_menus(self):
        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        nav = re.search(r'<nav class="main-nav">.*?</nav>', page, re.DOTALL).group()
        mobile = re.search(r'<div id="mobileMenuOverlay">.*?</div></div>', page, re.DOTALL).group()
        for menu in (nav, mobile):
            with self.subTest(menu=menu[:30]):
                parser = LinkParser()
                parser.feed(menu)
                for url in ('https://the-art-vault-six.vercel.app/',
                            'https://www.instagram.com/antichrister_antiart/'):
                    link = next(link for link in parser.links if link.get('href') == url)
                    self.assertEqual(link['target'], '_blank')
                    self.assertEqual(link['rel'], 'noopener noreferrer')
                self.assertIn(index.INSTAGRAM_ICON, menu)
                self.assertNotIn('href="arkiv.html"', menu)
        self.assertNotIn('<details', mobile)
        for url in ('https://the-art-vault-six.vercel.app/',
                    'https://www.instagram.com/antichrister_antiart/'):
            self.assertIn(f'<a class="mobile-tile" href="{url}"', mobile)
        self.assertIn('max-width: 252px', index.CSS_CODE)
        self.assertIn('max-width: 117px', index.CSS_CODE)

    def test_sync_preserves_content_and_is_repeatable_for_old_menus(self):
        dropdown = ('<details class="external-mobile"><summary>Länkar</summary>'
                    '<section class="external-panel">' + index.EXTERNAL_LINKS + '</section></details>')
        pages = {
            'modern.html': ('<nav class="main-nav"><ul class="nav-links">'
                            '<li class="nav-item"><a href="arkiv.html">sök</a></li>'
                            '<li class="nav-item"><a href="the_vault.html">the vault</a></li>'
                            '</ul></nav><p>Artikel</p>'),
            'legacy.html': ("<nav class='main-nav'><ul>"
                            '<li><a href="arkiv.html">SÖK I ARKIVET</a></li>'
                            '<li class="external-legacy">' + dropdown + '</li>'
                            '<li class="external-legacy-direct"><a href="x">x</a></li>'
                            '</ul></nav><p>Artikel</p>'),
            'overlay.html': ('<nav class="main-nav"><ul class="nav-links"></ul></nav>'
                             '<div id="mobileMenuOverlay"><div class="mobile-grid">'
                             '<a href="index.html" class="mobile-tile">hem</a>'
                             + dropdown + '</div></div><p>Artikel</p>'),
            'standalone.html': ('<nav class="main-nav"><ul class="nav-links"></ul></nav>'
                                '<div class="external-standalone">' + dropdown
                                + '</div><p>Artikel</p>'),
            'no-nav.html': '<p>Artikel</p>',
            'random.html': ('<nav class="main-nav"><div class="nav-container">'
                            '<img src="logo.png" onclick="goToRandom()" class="vault-logo hide-on-mobile">'
                            '<ul class="nav-links"></ul></div></nav><p>Artikel</p>'),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, contents in pages.items():
                (Path(tmp) / name).write_text('<html><head></head><body>' + contents + '</body></html>', encoding='utf-8')
            index.sync_page_assets(tmp)
            first = {name: (Path(tmp) / name).read_text(encoding='utf-8') for name in pages}
            index.sync_page_assets(tmp)
            for name, contents in first.items():
                with self.subTest(page=name):
                    self.assertEqual((Path(tmp) / name).read_text(encoding='utf-8'), contents)
                    self.assertIn('<p>Artikel</p>', contents)
                    self.assertNotIn('href="arkiv.html"', contents)
                    self.assertNotIn('href="the_vault.html"', contents)
                    self.assertIn(index.INSTAGRAM_ICON, contents)
                    self.assertEqual(contents.count(index.MOBILE_OVERLAY), 1)
                    self.assertEqual(contents.count(index.MOBILE_BUTTON), 1)
                    self.assertNotIn('external-standalone', contents)
                    self.assertNotIn('external-legacy', contents)
                    self.assertEqual(contents.count('class="logo-link"'), 1)
            self.assertIn('onclick="goToRandom()"', first['random.html'])
            self.assertNotIn('hide-on-mobile', first['random.html'])

    def test_published_mobile_menus_have_direct_external_links(self):
        pages = 0
        for href, _ in index.MOBILE_LINKS:
            self.assertTrue((ROOT / href).is_file(), href)
        for path in ROOT.glob('*.html'):
            page = path.read_text(encoding='utf-8')
            if page.strip() == f'google-site-verification: {path.name}':
                continue
            pages += 1
            with self.subTest(page=path.name):
                self.assertEqual(page.count(index.MOBILE_OVERLAY), 1)
                self.assertEqual(page.count(index.MOBILE_BUTTON), 1)
                self.assertNotIn('external-standalone', page)
                self.assertNotIn('external-legacy', page)
                nav = re.search(r'<nav class=["\']main-nav.*?</nav>', page, re.DOTALL).group()
                self.assertNotIn('href="the_vault.html"', nav)
                self.assertEqual(nav.count('class="logo-link"'), 1)
                self.assertRegex(nav, r'<a href="index\.html" class="logo-link"[^>]*><img\b[^>]*class="vault-logo"')
                parser = LinkParser()
                parser.feed(index.MOBILE_OVERLAY)
                hrefs = [link['href'] for link in parser.links]
                self.assertEqual(len(hrefs), len(set(hrefs)))
                self.assertNotIn('the_vault.html', hrefs)
        self.assertGreater(pages, 600)

    def test_search_fields_are_removed(self):
        for name in ('arkiv.html', 'the_vault.html', 'samlingen.html', 'databas.html'):
            with self.subTest(page=name):
                page = (ROOT / name).read_text(encoding='utf-8')
                self.assertNotRegex(page, r'<input[^>]*(?:Search|Sök)')


if __name__ == '__main__':
    unittest.main()
