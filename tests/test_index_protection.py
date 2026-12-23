import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import mock_open, patch

import index


ARTICLE_FILES = {
    'allt_du_vill_veta_om_alejandro_jodorowsky.html',
    'dokumentärfilm.html',
    'exploitation_den_svårfångade_genren.html',
    'filmtips_till_halloween.html',
    'människans_gryning_full_av_monster_bystiga_tje.html',
    'riktigt_otäcka_filmer.html',
    'sex_lögner_om_videovåld.html',
    'the_big_four_eller_en_thrashares_bekännelser.html',
    'the_dead_walk.html',
    'vampyrer.html',
}
READING_FILES = {
    'c_uppsats_med_nytt_förord_2025.html',
    'filmkompendie_bio_roxy_2001.html',
    'cat_filmhistoria.html',
    'cat_uppsats.html',
    'filmkompendie_2001_av_christer_persson_och_anne_ha.html',
    'sensationsfilmer_och_mondofilmer_en_genomgång_av.html',
}


def entry(name, category='Artiklar'):
    return {'fname': name, 'cat': category, 'title': name, 'content': 'text'}


class GeneratorProtectionTests(unittest.TestCase):
    def test_interview_questions_are_italic_body_paragraphs(self):
        interviews = {item['title']: item['content'] for item in index.process_manus()
                      if item['cat'] == 'Intervjuer'}
        examples = {
            'Argento speaks! Interview by Andrea Giorgi (Publicerad i Violent Vision 1995-1999)':
                ('Your films have been good examples', 7),
            'David Hess (2009)': ('SWEGORE: You are most famous', 9),
            'Interview with Bruce Campbell 1997': ('What have you been up to lately?', 13),
            'Jack Stevenson and the Swedish sin!': ('How is it that an American', 4),
            'Jack Stevenson intervju 1999': ('INTERVJUARE: Hello! Why are you doing this?', 16),
            'John Morghen - From Psychopathic to Ecclesiastic!': ('SWEGORE: Even though movies', 11),
            'THE AROMA OF TROMA (Lloyd Kaufman)': ('At Troma you make', 15),
        }
        self.assertEqual(set(interviews), set(examples))
        for title, (question, count) in examples.items():
            with self.subTest(title=title):
                content = interviews[title]
                self.assertIn(f'<p><em>{question}', content)
                self.assertEqual(content.count('<p><em>'), count)
        self.assertIn('<p>David Hess: Hard to say?', interviews['David Hess (2009)'])
        self.assertIn('<p>INTERVJUARE: It probably was...', interviews['Jack Stevenson intervju 1999'])

    def test_bruce_interview_preserves_markdown_and_legacy_url(self):
        entries = index.process_manus()
        matches = [item for item in entries if item['title'] == 'Interview with Bruce Campbell 1997']
        self.assertEqual(len(matches), 1)
        interview = matches[0]
        self.assertEqual(interview['fname'], 'bruce_campbell_-_confessions_of_a_b-movie_actor.html')
        self.assertIn('<p><em>What have you been up to lately?</em></p>', interview['content'])
        self.assertIn('<em>Escape From L.A....</em>', interview['content'])
        self.assertIn('L.A.?', interview['content'])
        self.assertIn('Thou Shalt Not Kill...Except', interview['content'])
        self.assertNotIn('INTERVJUARE:', interview['content'])

    def test_protected_files_and_reading_categories_are_never_written(self):
        fixed_outputs = {'index.html', 'arkiv.html', 'the_vault.html',
                         'intervju_jack_stevenson.html'}
        protected = ARTICLE_FILES | READING_FILES | fixed_outputs | {'filmkapitel.html'}
        items = [entry(name) for name in ARTICLE_FILES | READING_FILES]
        items += [entry(name, 'Filmhistoria') for name in fixed_outputs]
        items.append(entry('filmkapitel.html', 'Uppsats'))
        items.append(entry('vanlig_artikel.html'))
        press = [
            {'fname': name, 'title': name, 'filename': 'test.jpg', 'is_img': True}
            for name in ('vampyrer.html', 'filmkapitel.html', 'press_ok.html')
        ]
        files = mock_open()
        with patch.object(index, 'process_manus', return_value=items), \
             patch.object(index, 'read_filmlista', return_value=[{'Titel': 'Film', 'År': '2000', 'id': 'film'}]), \
             patch.object(index, 'process_pressklipp', return_value=press), \
             patch.object(index, 'reading_room_items', side_effect=lambda cat: [index.READING_ROOMS[cat]]), \
             patch.object(index, 'reading_room_routes', return_value={}), \
             patch.object(index.os.path, 'isfile', return_value=True), \
             patch('builtins.open', files):
            index.write_site()

        written = {call.args[0] for call in files.call_args_list if call.args[1] == 'w'}
        self.assertFalse(written & protected)
        self.assertIn('vanlig_artikel.html', written)
        self.assertIn('press_ok.html', written)
        self.assertIn('cat_artiklar.html', written)

    def test_missing_protected_file_aborts_before_writing(self):
        files = mock_open()
        with patch.object(index, 'process_manus', return_value=[]), \
             patch.object(index, 'read_filmlista', return_value=[]), \
             patch.object(index, 'process_pressklipp', return_value=[]), \
             patch.object(index, 'reading_room_items', side_effect=lambda cat: [index.READING_ROOMS[cat]]), \
             patch.object(index, 'reading_room_routes', return_value={}), \
             patch.object(index.os.path, 'isfile', side_effect=lambda name: name != 'vampyrer.html'), \
             patch('builtins.open', files):
            with self.assertRaisesRegex(FileNotFoundError, 'vampyrer.html'):
                index.write_site()
        files.assert_not_called()

    def test_article_source_takes_priority_over_manus_for_same_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            articles = root / 'articles'
            manus = root / 'Manus' / 'Artiklar'
            articles.mkdir()
            manus.mkdir(parents=True)
            (articles / 'source.txt').write_text('Blogger', encoding='utf-8')
            (manus / 'source.txt').write_text('Manus', encoding='utf-8')

            def parse(path, category):
                return [{'title': 'Samma artikel', 'cat': category,
                         'content': [Path(path).read_text(encoding='utf-8')]}]

            with patch.object(index, 'CATEGORIES', ['Artiklar']), \
                 patch.object(index, 'BASE_INPUT', os.fspath(root / 'Manus')), \
                 patch.object(index, 'EXTRA_CATEGORY_DIRS', {'Artiklar': [os.fspath(articles)]}), \
                 patch.object(index, 'parse_source_file', side_effect=parse):
                items = index.process_manus()

        self.assertEqual(len(items), 1)
        self.assertIn('Blogger', items[0]['content'])
        self.assertNotIn('Manus', items[0]['content'])

    def test_duplicate_mondofilmer_preface_is_excluded_only_from_articles(self):
        title = 'MONDOFILMER (1999/2025) – Nytt förord till uppsatsen.'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for category in ('Artiklar', 'Uppsats'):
                directory = root / category
                directory.mkdir()
                (directory / 'source.txt').write_text('source', encoding='utf-8')

            def parse(path, category):
                return [{'title': title, 'cat': category, 'content': ['<p>Text</p>']}]

            with patch.object(index, 'CATEGORIES', ['Artiklar', 'Uppsats']), \
                 patch.object(index, 'BASE_INPUT', os.fspath(root)), \
                 patch.object(index, 'EXTRA_CATEGORY_DIRS', {}), \
                 patch.object(index, 'parse_source_file', side_effect=parse):
                items = index.process_manus()

        self.assertEqual([item['cat'] for item in items], ['Uppsats'])
        self.assertEqual(items[0]['title'], title)


if __name__ == '__main__':
    unittest.main()
