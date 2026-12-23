import html
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from docx import Document

import index
from scripts.build_reading_rooms import ROOT, ROOMS, build_content, build_room, heading_label


class ReadingRoomParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.headings = []
        self.links = []
        self.paragraphs = []
        self.in_article = False
        self.in_toc = False
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'article' and attrs.get('id') == 'document':
            self.in_article = True
        if tag == 'ol' and attrs.get('id') == 'toc-list':
            self.in_toc = True
        if self.in_toc and tag == 'a':
            self.links.append(attrs['href'])
        if self.in_article and tag in ('p', 'h2', 'li'):
            self.current = [tag, attrs.get('id'), '']

    def handle_data(self, data):
        if self.current is not None:
            self.current[2] += data

    def handle_endtag(self, tag):
        if self.current is not None and tag == self.current[0]:
            kind, anchor, text = self.current
            self.paragraphs.append(text)
            if kind == 'h2':
                self.headings.append(anchor)
            self.current = None
        if tag == 'article':
            self.in_article = False
        if tag == 'ol' and self.in_toc:
            self.in_toc = False


class ReadingRoomsTests(unittest.TestCase):
    def test_complete_source_in_order_with_unique_linked_headings(self):
        for category, (source, output) in ROOMS.items():
            with self.subTest(category=category):
                document = Document(ROOT / source)
                page = (ROOT / output).read_text(encoding='utf-8')
                parser = ReadingRoomParser()
                parser.feed(page)
                expected = [
                    re.sub(r'^Titel:\s*', '', paragraph.text)
                    if heading_label(category, paragraph, i) is not None else paragraph.text
                    for i, paragraph in enumerate(document.paragraphs)
                    if not (
                        category == 'Uppsats'
                        and paragraph.text == 'C uppsats med nytt förord 2025: Omstrukturerad version'
                    )
                ]
                if category == 'Uppsats':
                    expected = [
                        text.replace('Genrom mina filmvetenskapliga studier',
                                     'Genom mina filmvetenskapliga studier', 1)
                        if text.startswith('Genrom mina filmvetenskapliga studier') else text
                        for text in expected
                    ]
                    self.assertNotIn('Genrom', page)
                    self.assertTrue(any(text.startswith('Genom mina filmvetenskapliga studier')
                                        for text in parser.paragraphs))
                self.assertEqual(parser.paragraphs, expected)
                self.assertEqual(len(parser.ids), len(set(parser.ids)))
                self.assertEqual(parser.links, ['#' + anchor for anchor in parser.headings])
                self.assertEqual(
                    len(parser.headings),
                    sum(heading_label(category, p, i) is not None
                        for i, p in enumerate(document.paragraphs)),
                )
                self.assertNotIn('mammoth', page.lower())
                self.assertNotIn('raw.githubusercontent.com', page)

    def test_essay_heading_prefix_across_formatted_runs(self):
        document = Document()
        heading = document.add_paragraph()
        heading.add_run('Tit').bold = True
        heading.add_run('el: ').italic = True
        heading.add_run('Kapitel ').bold = True
        heading.add_run('ett').italic = True
        document.add_paragraph('Text med Titel: kvar.')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source.docx'
            document.save(source)
            content = build_content('Uppsats', source)
        self.assertIn('<h2 id="kapitel-ett"><strong>Kapitel </strong><em>ett</em></h2>', content)
        self.assertIn('<p>Text med Titel: kvar.</p>', content)
        self.assertIn('<a href="#kapitel-ett">Kapitel ett</a>', content)

    def test_film_history_heading_prefix_across_formatted_runs(self):
        document = Document()
        heading = document.add_paragraph()
        heading.add_run('Titel: ').bold = True
        heading.add_run('1. Kapitel ').italic = True
        heading.add_run('ett').bold = True
        document.add_paragraph('Titel 2. Nästa kapitel')
        document.add_paragraph('Mellanliggande stycke.')
        document.add_paragraph('Brödtext med Titel: kvar.')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source.docx'
            document.save(source)
            content = build_content('Filmhistoria', source)
        self.assertIn(
            '<h2 id="1-kapitel-ett"><em>1. Kapitel </em><strong>ett</strong></h2>',
            content,
        )
        self.assertIn(
            '<h2 id="2-nasta-kapitel">2. Nästa kapitel</h2>',
            content,
        )
        self.assertIn('<p>Brödtext med Titel: kvar.</p>', content)
        self.assertNotIn('<h2 id="1-kapitel-ett">Titel:', content)

    def test_essay_draft_subtitle_is_omitted_without_changing_prose(self):
        document = Document()
        document.add_paragraph('Förord')
        document.add_paragraph('C uppsats med nytt förord 2025: Omstrukturerad version')
        document.add_paragraph('Förordstexten ska vara kvar.')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source.docx'
            document.save(source)
            content = build_content('Uppsats', source)
        self.assertNotIn('C uppsats med nytt förord 2025: Omstrukturerad version', content)
        self.assertIn('<p>Förordstexten ska vara kvar.</p>', content)

    def test_generator_is_repeatable(self):
        for category, (source, output) in ROOMS.items():
            with self.subTest(category=category), tempfile.TemporaryDirectory() as tmp:
                page = Path(tmp) / 'reader.html'
                original = (ROOT / output).read_text(encoding='utf-8')
                page.write_text(original, encoding='utf-8')
                build_room(category, ROOT / source, page)
                self.assertEqual(page.read_text(encoding='utf-8'), original)

    def test_readers_use_site_navigation_without_download_links(self):
        home = (ROOT / 'index.html').read_text(encoding='utf-8')
        site_nav = re.search(r'<nav class="main-nav">.*?</nav>', home, re.DOTALL).group()
        mobile_nav = re.search(
            r'<div id="mobileMenuOverlay">.*?</div></div>', home, re.DOTALL
        ).group()
        for category, (_, output) in ROOMS.items():
            with self.subTest(category=category):
                page = (ROOT / output).read_text(encoding='utf-8')
                self.assertIn(site_nav, page)
                self.assertIn(mobile_nav, page)
                self.assertIn('<div class="reading-room"><h1>', page)
                self.assertIn('background-image: url(\'background.jpg\')', page)
                self.assertIn('position: sticky; top: 0', page)
                self.assertIn('scroll-margin-top:130px', page)
                self.assertIn('scroll-margin-top:100px', page)
                self.assertNotRegex(page, r'href=["\'][^"\']*\.docx')
                self.assertNotIn('Till The Vaults startsida', page)

    def test_generated_search_routes_resolve_to_section_anchors(self):
        rooms = {cat: index.reading_room_items(cat) for cat in ROOMS}
        entries = index.process_manus()
        routes = index.reading_room_routes(entries, rooms)
        for item in entries:
            if item['cat'] in ROOMS:
                with self.subTest(item=item['title']):
                    href = routes[item['fname']]
                    path, anchor = href.split('#', 1)
                    self.assertEqual(path, ROOMS[item['cat']][1])
                    self.assertIn(f'id="{anchor}"', (ROOT / path).read_text(encoding='utf-8'))

    def test_homepage_and_archive_link_to_reading_room_sections(self):
        page = (ROOT / 'index.html').read_text(encoding='utf-8')
        archive = (ROOT / 'arkiv.html').read_text(encoding='utf-8')
        essay = (ROOT / ROOMS['Uppsats'][1]).read_text(encoding='utf-8')
        self.assertIn(
            '<h1>Sensationsfilmer och mondofilmer – komplett uppsats</h1>',
            essay,
        )
        match = re.search(r'const readingRoomRoutes = (\{.*?\});', archive)
        self.assertIsNotNone(match)
        routes = json.loads(match.group(1))
        self.assertIn('readingRoomRoutes[d.fname] || d.fname', archive)
        for cat in ROOMS:
            with self.subTest(category=cat):
                label = 'Mondofilmer' if cat == 'Uppsats' else cat.lower()
                nav_style = ' style="max-width: 110px; line-height: 1.2;"' if cat == 'Uppsats' else ''
                nav = re.search(
                    r'<li class="nav-item"><a href="#"' + re.escape(nav_style) + '>' + label
                    + r' ▼</a><div class="dropdown-content">(.*?)</div></li>',
                    page,
                )
                self.assertIsNotNone(nav)
                links = [html.unescape(href) for href in re.findall(r'href="([^"]+)"', nav.group(1))]
                self.assertEqual(links, [item['fname'] for item in index.reading_room_items(cat)])
                self.assertIn(
                    f'<a href="{ROOMS[cat][1]}" class="mobile-tile">{label}</a>',
                    page,
                )
                for href in routes.values():
                    if href.startswith(ROOMS[cat][1] + '#'):
                        self.assertIn(href, links)


if __name__ == '__main__':
    unittest.main()
