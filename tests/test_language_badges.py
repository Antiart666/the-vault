import tempfile
import unittest
from pathlib import Path

import index
from language_badges import BADGE, ENGLISH_PAGES, STYLESHEET, mark_page, sync_language_badges


class LanguageBadgeTests(unittest.TestCase):
    def test_links_and_heading_are_marked_without_changing_swedish_titles(self):
        page = ('<html><head></head><body><nav>'
                '<a href="a_blade_in_the_dark.html">A Blade in the Dark</a>'
                '<a href="black_christmas.html">Black Christmas</a></nav>'
                '<h1>A Blade in the Dark</h1></body></html>')
        result = mark_page('a_blade_in_the_dark.html', page)
        self.assertIn('A Blade in the Dark' + BADGE + '</a>', result)
        self.assertIn('<h1>A Blade in the Dark' + BADGE + '</h1>', result)
        self.assertIn('>Black Christmas</a>', result)
        self.assertIn(STYLESHEET, result)
        self.assertEqual(mark_page('a_blade_in_the_dark.html', result), result)
        self.assertEqual(index.page_heading(result)[0], 'A Blade in the Dark')

    def test_collection_marks_individual_english_titles_only(self):
        page = ("<head></head><body><div class='content'>"
                "A Blade in the Dark by Christer Persson\nEnglish text\n"
                "Death scenes\nEnglish text\nDel 2\nRecensioner Swegore\n"
                "THE ABANDONED (2006)</div></body>")
        result = mark_page('del_1_recensioner.html', page)
        self.assertIn('A Blade in the Dark by Christer Persson' + BADGE, result)
        self.assertIn('Death scenes' + BADGE, result)
        self.assertNotIn('THE ABANDONED (2006)' + BADGE, result)
        self.assertEqual(mark_page('del_1_recensioner.html', result), result)

    def test_legacy_and_encoded_links_and_verification_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            verification = root / 'googlec60cbe2d5f543c36.html'
            verification.write_text('<head></head><body>unchanged</body>', encoding='utf-8')
            page = root / 'overview.html'
            page.write_text(
                '<head></head><body><a href="a_blade_in_the_dark%C2%A0by_christer_persson.html">'
                'A Blade in the Dark</a></body>', encoding='utf-8')
            sync_language_badges(root)
            first = page.read_text(encoding='utf-8')
            self.assertIn(BADGE, first)
            sync_language_badges(root)
            self.assertEqual(page.read_text(encoding='utf-8'), first)
            self.assertEqual(verification.read_text(encoding='utf-8'),
                             '<head></head><body>unchanged</body>')

    def test_swedish_legacy_page_with_embedded_english_article(self):
        page = ("<head></head><body><h1>OUNDVIKLIGA UPPFÖLJARE OCH KOPIOR</h1>"
                "<div class='content'>Svensk text\n"
                "THEY CALL US MISFITS! (DOM KALLAR OSS MODS)\nEnglish text</div></body>")
        result = mark_page('oundvikliga_uppföljare_och_kopior_artiklar_om_film.html', page)
        self.assertIn('THEY CALL US MISFITS! (DOM KALLAR OSS MODS)' + BADGE, result)
        self.assertIn('<h1>OUNDVIKLIGA UPPFÖLJARE OCH KOPIOR</h1>', result)

    def test_collection_title_with_trailing_whitespace(self):
        page = ("<head></head><body><div class='content'>"
                "FROM PSYCHOPATHIC TO ECCLESIASTIC! \nEnglish text</div></body>")
        result = mark_page('intervjuer_violent_vision_och_swegore.html', page)
        self.assertIn('FROM PSYCHOPATHIC TO ECCLESIASTIC!' + BADGE + '\n', result)

    def test_manifest_points_to_existing_pages(self):
        root = Path(index.__file__).parent
        self.assertFalse([name for name in ENGLISH_PAGES if not (root / name).is_file()])


if __name__ == '__main__':
    unittest.main()
