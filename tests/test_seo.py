import tempfile
import unittest
from pathlib import Path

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
            self.assertIn(f'href="{index.SITE_URL}/las.html"', first['kapitel.html'].decode())
            sitemap = first['sitemap.xml'].decode()
            self.assertEqual(sitemap.count('<loc>'), 1)
            self.assertIn(f'<loc>{url}</loc>', sitemap)


if __name__ == '__main__':
    unittest.main()
