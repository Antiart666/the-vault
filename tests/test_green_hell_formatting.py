import html
import json
import re
import unittest
from pathlib import Path

import index


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'articles/Verklighet vs fiktion i filmen Cannibal Holocaust.txt'
PAGE = ROOT / 'det_gröna_helvetet_-_verklighet_vs_fiktion_i_filme.html'


class GreenHellFormattingTests(unittest.TestCase):
    def test_source_is_rendered_as_complete_paragraphs_and_separate_notes(self):
        entry = index.parse_source_file(str(SOURCE.relative_to(ROOT)), 'Artiklar')[0]
        content = entry['content']
        expected = [line for line in SOURCE.read_text(encoding='utf-8').splitlines()[1:] if line]
        actual = [
            html.unescape(re.sub(r'<[^>]+>', '', paragraph))
            for paragraph in content
        ]
        self.assertEqual(actual, expected)
        self.assertTrue(any(p.startswith('<blockquote><p>') for p in content))
        for number in range(1, 23):
            self.assertTrue(any(re.match(fr'^<p>{number} ', p) for p in content), number)
        self.assertIn('<p class="section-heading">lil. Den italienska kannibalfilmens uppgång och fall</p>', content)

    def test_page_and_search_data_match_the_source(self):
        item = next(item for item in index.process_manus() if item['fname'] == PAGE.name)
        page = PAGE.read_text(encoding='utf-8')
        self.assertIn('<div class="content">' + item['content'] + '</div>', page)
        db = json.loads(re.search(r'const db = (.*);', page).group(1))
        indexed = next(entry for entry in db if entry['fname'] == PAGE.name)
        self.assertEqual(indexed['content'], item['content'])


if __name__ == '__main__':
    unittest.main()
