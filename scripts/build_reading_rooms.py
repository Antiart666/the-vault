"""Build the two static reading rooms from their Word source documents."""

import html
import re
import unicodedata
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parent.parent
ROOMS = {
    'Filmhistoria': (
        'Manus/Filmhistoria/FIlmkompendie Bio Roxy 2001.docx',
        'filmkompendie_2001_av_christer_persson_och_anne_ha.html',
    ),
    'Uppsats': (
        'Manus/Uppsats/C uppsats med nytt förord 2025.docx',
        'sensationsfilmer_och_mondofilmer_en_genomgång_av.html',
    ),
}
START = '<!-- reader-content-start -->'
END = '<!-- reader-content-end -->'


def heading_label(category, paragraph, position):
    text = paragraph.text
    prefix = re.match(r'^Titel:?\s*', text)
    if prefix:
        return text[prefix.end():].strip()
    if category == 'Filmhistoria' and position in (0, 2):
        return text
    if category == 'Uppsats' and text == 'Förord':
        return text
    return None


def heading_id(label, used):
    normalized = unicodedata.normalize('NFKD', label.lower())
    ascii_text = ''.join(c for c in normalized if not unicodedata.combining(c))
    base = re.sub(r'[^a-z0-9]+', '-', ascii_text).strip('-') or 'avsnitt'
    candidate = base
    number = 2
    while candidate in used:
        candidate = f'{base}-{number}'
        number += 1
    used.add(candidate)
    return candidate


def paragraph_html(paragraph, skip=0):
    if ''.join(run.text for run in paragraph.runs) != paragraph.text:
        raise ValueError(f'Unsupported paragraph content: {paragraph.text[:80]}')
    rendered = []
    for run in paragraph.runs:
        run_text = run.text
        if skip:
            skipped = min(skip, len(run_text))
            run_text = run_text[skipped:]
            skip -= skipped
        if not run_text:
            continue
        text = html.escape(run_text)
        if run.bold:
            text = f'<strong>{text}</strong>'
        if run.italic:
            text = f'<em>{text}</em>'
        if run.underline:
            text = f'<u>{text}</u>'
        rendered.append(text)
    return ''.join(rendered)


def build_content(category, source):
    document = Document(source)
    if document.tables:
        raise ValueError(f'Tables require explicit conversion: {source}')
    used = {'document', 'toc', 'toc-list', 'download'}
    sections = []
    content = []
    list_tag = None
    for position, paragraph in enumerate(document.paragraphs):
        if (category == 'Uppsats'
                and paragraph.text == 'C uppsats med nytt förord 2025: Omstrukturerad version'):
            continue
        label = heading_label(category, paragraph, position)
        num = paragraph._p.pPr.numPr if paragraph._p.pPr is not None else None
        wanted_list = ('ol' if category == 'Filmhistoria' else 'ul') if num is not None else None
        if list_tag != wanted_list:
            if list_tag:
                content.append(f'</{list_tag}>')
            if wanted_list:
                content.append(f'<{wanted_list}>')
            list_tag = wanted_list
        prefix = re.match(r'^Titel:?\s*', paragraph.text) if label is not None else None
        text = paragraph_html(paragraph, prefix.end() if prefix else 0)
        if category == 'Uppsats' and paragraph.text.startswith('Genrom mina filmvetenskapliga studier'):
            text = text.replace('Genrom mina filmvetenskapliga studier',
                                'Genom mina filmvetenskapliga studier', 1)
        if label is not None:
            anchor = heading_id(label, used)
            sections.append((anchor, label))
            content.append(f'<h2 id="{anchor}">{text}</h2>')
        elif list_tag:
            content.append(f'<li>{text}</li>')
        else:
            content.append(f'<p>{text}</p>')
    if list_tag:
        content.append(f'</{list_tag}>')
    links = '\n'.join(
        f'<li><a href="#{anchor}">{html.escape(label)}</a></li>'
        for anchor, label in sections
    )
    return (
        f'{START}\n<details id="toc" aria-label="Innehållsförteckning">'
        f'<summary>Hoppa till avsnitt</summary><ol id="toc-list">\n{links}\n'
        f'</ol></details>\n<article id="document">\n'
        + '\n'.join(content) + f'\n</article>\n{END}'
    )


def build_room(category, source, output):
    page = output.read_text(encoding='utf-8')
    site_page = (ROOT / 'index.html').read_text(encoding='utf-8')
    for pattern in (
        r'<nav class="main-nav">.*?</nav>',
        r'<button type="button" class="mobile-menu-btn".*?</button><div id="mobileMenuOverlay">.*?</div></div>',
    ):
        match = re.search(pattern, site_page, flags=re.DOTALL)
        if match is None:
            raise ValueError(f'Missing site navigation in {ROOT / "index.html"}')
        page, count = re.subn(pattern, lambda _: match.group(), page, count=1, flags=re.DOTALL)
        if count != 1:
            raise ValueError(f'Missing navigation target in {output}')
    content = build_content(category, source)
    if START in page and END in page:
        before, tail = page.split(START, 1)
        _, after = tail.split(END, 1)
    else:
        before, tail = page.split('<div id="status">', 1)
        _, after = tail.split('</article>', 1)
        after = re.sub(r'<script src="https://cdn\.jsdelivr\.net/[^"]+"></script>\s*'
                       r'<script>.*?</script>', '', after, flags=re.DOTALL)
    if 'html{scroll-behavior:smooth}' not in before:
        before = before.replace('<style>\n', '<style>\nhtml{scroll-behavior:smooth}\n', 1)
    output.write_text(before + content + after, encoding='utf-8')


if __name__ == '__main__':
    for category, (source, output) in ROOMS.items():
        build_room(category, ROOT / source, ROOT / output)
