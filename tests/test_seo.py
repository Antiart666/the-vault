import tempfile
import unittest
from pathlib import Path
from urllib.robotparser import RobotFileParser

import index


def page(heading):
    return (f'<html><head><title>{index.SITE_NAME}</title></head><body>'
            f'<h1>{heading}</h1><p>{"Text om filmen. " * 20}</p></body></html>')


class SeoTests(unittest.TestCase):
    def test_apply_seo_writes_tags_and_sitemap_idempotently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('vampyrer_å.html', 'gammal_kopia.html', 'kapitel.html'):
                heading = 'Kapitel' if name == 'kapitel.html' else 'Vampyrer &amp; "mer"'
                (root / name).write_text(page(heading), encoding='utf-8')
            verification = 'google-site-verification: google123.html'
            (root / 'google123.html').write_text(verification, encoding='utf-8')
            args = (['vampyrer_å.html'], {'kapitel.html': 'las.html'}, tmp)

            index.apply_seo(*args)
            first = {p.name: p.read_bytes() for p in root.iterdir()}
            index.apply_seo(*args)
            self.assertEqual(first, {p.name: p.read_bytes() for p in root.iterdir()})

            url = f'{index.SITE_URL}/vampyrer_%C3%A5.html'
            copy = first['gammal_kopia.html'].decode()
            self.assertIn(f'<link rel="canonical" href="{url}">', copy)
            self.assertIn(f'<title>Vampyrer &amp; &quot;mer&quot; – {index.SITE_NAME}</title>', copy)
            self.assertEqual(copy.count('name="description"'), 1)
            for name in ('vampyrer_å.html', 'gammal_kopia.html', 'kapitel.html'):
                content = first[name].decode()
                head, body = content.split('</head>')
                self.assertEqual(head.count(index.AI_META), 1)
                self.assertEqual(head.count(index.COPYRIGHT_META), 1)
                self.assertEqual(head.count(index.FOOTER_CSS), 1)
                self.assertEqual(body.count(index.FOOTER), 1)
            self.assertEqual(first['google123.html'].decode(), verification)
            self.assertIn(f'href="{index.SITE_URL}/las.html"', first['kapitel.html'].decode())
            sitemap = first['sitemap.xml'].decode()
            self.assertEqual(sitemap.count('<loc>'), 1)
            self.assertIn(f'<loc>{url}</loc>', sitemap)
            robots = RobotFileParser()
            robots.parse(first['robots.txt'].decode().splitlines())
            for bot in index.AI_CRAWLERS:
                self.assertFalse(robots.can_fetch(bot, '/some-page'))
            for bot in ('Googlebot', 'Googlebot-Image', 'Bingbot', 'OtherBot'):
                self.assertTrue(robots.can_fetch(bot, '/some-page'))
            self.assertIn(f'Sitemap: {index.SITE_URL}/sitemap.xml', first['robots.txt'].decode())

    def test_legacy_footers_are_combined_idempotently(self):
        source = page('Kapitel').replace(
            '</body>', index.OLD_COUNTER + '\n    ' + index.OLD_COPYRIGHT_FOOTER
            + '<script defer src="visitor-counter.js?v=6"></script></body>')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'kapitel.html'
            path.write_text(source, encoding='utf-8')
            index.apply_seo(['kapitel.html'], {}, tmp)
            content = path.read_text(encoding='utf-8')
            self.assertEqual(content.count(index.FOOTER), 1)
            self.assertNotIn(index.OLD_COUNTER, content)
            self.assertNotIn(index.OLD_COPYRIGHT_FOOTER, content)
            self.assertIn('visitor-counter.js?v=7', content)
            self.assertEqual(index.add_protection(content), content)


if __name__ == '__main__':
    unittest.main()
