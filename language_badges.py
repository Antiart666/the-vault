"""Mark the reviewed English texts and their links, including legacy pages."""

import html
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent
ENGLISH_PAGES = frozenset(json.loads((ROOT / 'english-pages.json').read_text(encoding='utf-8')))
BADGE = '<span class="lang-badge">ENG</span>'
STYLESHEET = '<link rel="stylesheet" href="lang-badge.css">'
BADGE_PATTERN = re.compile(r'<span class="lang-badge">ENG</span>')

# These legacy collections contain several texts rather than one article.
REVIEW_TITLES = (
    'A Blade in the Dark', 'American Cyborg - Steel Warrior', 'Bare Breasted Countess',
    'Bunman - the Untold Story', 'Caligula - The Untold Story', 'Carnosaur II',
    'Death scenes', 'Deep Rising', 'Eastern Condors', 'Evil Dead Trap', 'Evil Dead Trap 2',
    'Emanuelle And The Last Cannibals', 'Fight Club', 'Fist of the North Star',
    'Full Contact', 'House On The Edge Of The Park', 'Living Dead at Manchester Morgue',
    'Love Camp', 'The Ninja Mission', 'Pedicab Driver', 'Sleepy Hollow',
    'Tetsuo - The Iron Man', 'The House On Haunted Hill', 'The Phantom Of The Opera',
)
COLLECTIONS = {
    'del_1.html': REVIEW_TITLES,
    'del_1_recensioner.html': REVIEW_TITLES,
    'del_1_artiklar_om_film.html': (
        'Tied by conventions', 'Stockholm film festival 1999',
        'Argento speaks! Interview by Andrea Giorgi',
    ),
    'oundvikliga_uppföljare_och_kopior_artiklar_om_film.html': (
        'THEY CALL US MISFITS! (DOM KALLAR OSS MODS)',
    ),
    'intervjuer_violent_vision_och_swegore.html': (
        'THE AROMA OF TROMA', 'FROM PSYCHOPATHIC TO ECCLESIASTIC!',
        'DAVID HESS (2009)', 'INTERVJU: JACK STEVENSON',
    ),
    'intervjuer_intervjuer_violent_vision_och_swegore_0.html': (
        'THE AROMA OF TROMA', 'FROM PSYCHOPATHIC TO ECCLESIASTIC!',
        'DAVID HESS (2009)', 'INTERVJU: JACK STEVENSON',
    ),
}


def without_badges(text):
    return BADGE_PATTERN.sub('', text)


def mark_page(name, page):
    # Rebuild the annotations so rerunning the build is idempotent.
    page = without_badges(page)
    if name in ENGLISH_PAGES:
        page = re.sub(r'(<h1\b[^>]*>)(.*?)(</h1>)',
                      lambda m: m.group(1) + m.group(2) + BADGE + m.group(3),
                      page, count=1, flags=re.IGNORECASE | re.DOTALL)

    def mark_link(match):
        href = html.unescape(match.group(2))
        url = urlsplit(href)
        if url.scheme or url.netloc or unquote(url.path) not in ENGLISH_PAGES:
            return match.group()
        return match.group(1) + match.group(2) + match.group(3) + BADGE + match.group(4)

    page = re.sub(
        r'(<a\b[^>]*\bhref=["\'])([^"\']+)(["\'][^>]*>.*?)(</a>)',
        mark_link, page, flags=re.IGNORECASE | re.DOTALL,
    )
    if name in COLLECTIONS:
        def mark_collection(match):
            content = match.group(2)
            for title in COLLECTIONS[name]:
                suffix = r'(?: by Christer Persson(?: \(min första recension!\))?)?' if name in (
                    'del_1.html', 'del_1_recensioner.html') else ''
                pattern = r'(?m)^(' + re.escape(title) + suffix + r')[ \t]*(?=\r?$)'
                content = re.sub(pattern, lambda m: m.group(1) + BADGE, content, count=1)
            return match.group(1) + content + match.group(3)

        page = re.sub(r'(<div class=[\'"]content[\'"]>)(.*?)(</div>)',
                      mark_collection, page, count=1, flags=re.DOTALL)
    if BADGE in page and STYLESHEET not in page:
        page = page.replace('</head>', STYLESHEET + '\n</head>', 1)
    return page


def sync_language_badges(directory='.'):
    for path in Path(directory).glob('*.html'):
        if path.name == 'googlec60cbe2d5f543c36.html':
            continue
        page = path.read_text(encoding='utf-8', errors='surrogateescape')
        if '</head>' not in page or '</body>' not in page:
            continue
        updated = mark_page(path.name, page)
        if updated != page:
            path.write_text(updated, encoding='utf-8', errors='surrogateescape', newline='')
