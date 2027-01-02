import os
import re
import json
import csv
import html
from urllib.parse import quote
from docx import Document
from language_badges import sync_language_badges, without_badges

# --- 1. KONFIGURATION ---
SITE_NAME = "the vault of antichrister"
BASE_INPUT = 'Manus'
CSV_FILE = 'Filmlista - Blad1.csv'
PDF_INPUT = 'Pressklipp'
VAULT_PASSWORD = '46275Thevault'
# Räkna upp när menyresurserna ändras (cache-busting).
ASSET_VERSION = 17
# Sajtens live-adress (utan avslutande snedstreck); används i canonical, sitemap.xml och robots.txt.
SITE_URL = 'https://the-vault-of-antichrister.vercel.app'
AI_CRAWLERS = (
    'GPTBot', 'ChatGPT-User', 'CCBot', 'anthropic-ai', 'ClaudeBot',
    'Google-Extended', 'Applebot-Extended', 'Bytespider', 'FacebookBot',
)
AI_META = '<meta name="robots" content="noai, noimageai">'
COPYRIGHT_META = '<meta name="copyright" content="© Antichrister / Antiart. All rights reserved.">'
OLD_COPYRIGHT_FOOTER = (
    '<footer id="vault-copyright" style="padding:12px 16px;text-align:center;'
    'color:#c7bca9;background:rgba(13,17,23,.85);font:0.8rem Georgia,serif;">'
    '© 2027 Antiart / Antichrister. All rights reserved. No AI training permitted.</footer>'
)
OLD_COUNTER = '<footer class="vault-footer" id="vault-visitor-counter" hidden></footer>'
FOOTER_CSS = '<link rel="stylesheet" href="footer.css?v=1">'
FOOTER = (
    '<footer class="site-footer" id="vault-footer">'
    '<span id="vault-copyright">© 2027 Antiart / Antichrister. All rights reserved. '
    'No AI training permitted.</span>'
    '<span id="vault-visitor-counter" hidden></span></footer>'
)
HOME_DESCRIPTION = ('The Vault of Antichrister – filmrecensioner, artiklar, intervjuer, uppsatser '
                    'och filmhistoria om skräck, exploitation och kultfilm.')
OLD_LOGO = '<img src="logo.png" onclick="handleLogoClick()" class="vault-logo">'
# Länken går till startsidan; på mobil styr den menyn.
LOGO_LINK = ('<a href="index.html" class="logo-link" aria-label="Meny och startsida">'
             '<img src="logo.png" class="vault-logo" alt=""></a>')
MOBILE_ONLY_LOGO = LOGO_LINK.replace('class="logo-link"', 'class="logo-link" data-mobile-only')
INSTAGRAM_ICON = ('<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" '
                  'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                  'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
                  'aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>'
                  '<path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>'
                  '<line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line></svg>')
EXTERNAL_LINKS = (
    '<a href="https://the-art-vault-six.vercel.app/" target="_blank" rel="noopener noreferrer">The Art Vault</a>'
    '<a href="https://www.instagram.com/antichrister_antiart/" target="_blank" rel="noopener noreferrer">'
    + INSTAGRAM_ICON + 'Instagram (@antichrister_antiart)</a>'
)
EXTERNAL_DESKTOP = ('<li class="nav-item external-links"><a href="#">Länkar ▼</a>'
                    '<div class="dropdown-content">' + EXTERNAL_LINKS + '</div></li>')
EXTERNAL_MOBILE = (EXTERNAL_LINKS.replace('<a href=', '<a class="mobile-tile" href=')
                   .replace('Instagram (@antichrister_antiart)', 'Instagram'))
MOBILE_LINKS = (
    ('index.html', 'hem'),
    ('cat_recensioner.html', 'recensioner'),
    ('cat_artiklar.html', 'artiklar'),
    ('sensationsfilmer_och_mondofilmer_en_genomgång_av.html', 'Mondofilmer'),
    ('cat_intervjuer.html', 'intervjuer'),
    ('filmkompendie_2001_av_christer_persson_och_anne_ha.html', 'filmhistoria'),
    ('cat_pressklipp.html', 'pressklipp'),
    ('information_om_the_vault.html', 'information om the vault'),
)
MOBILE_NAV = ''.join(
    f'<a href="{html.escape(href, quote=True)}" class="mobile-tile">{html.escape(label)}</a>'
    for href, label in MOBILE_LINKS
) + EXTERNAL_MOBILE
MOBILE_BUTTON = ('<button type="button" class="mobile-menu-btn" aria-controls="mobileMenuOverlay" '
                 'aria-expanded="false">MENY</button>')
MOBILE_OVERLAY = ('<div id="mobileMenuOverlay">'
                  '<button type="button" class="close-menu" aria-label="Stäng menyn">&times;</button>'
                  '<div class="mobile-grid">' + MOBILE_NAV + '</div></div>')
CATEGORIES = ['Recensioner', 'Artiklar', 'Uppsats', 'Intervjuer', 'Filmhistoria', 'Information om The Vault']
ALPHABETICAL_CATEGORIES = {'Recensioner', 'Artiklar', 'Intervjuer', 'Information om The Vault'}
EXTRA_CATEGORY_DIRS = {
    'Recensioner': ['reviews'],
    'Artiklar': ['articles'],
    'Intervjuer': ['interviews'],
    'Information om The Vault': ['vault_info'],
}

# These two collections are presented as continuous reading documents.
# Their original Word files are rendered with section navigation by the reader pages.
READING_ROOMS = {
    'Filmhistoria': {
        'title': 'Filmkompendiet Bio Roxy 2001 – komplett läsversion',
        'fname': 'filmkompendie_2001_av_christer_persson_och_anne_ha.html',
    },
    'Uppsats': {
        'title': 'Sensationsfilmer och mondofilmer – komplett uppsats',
        'fname': 'sensationsfilmer_och_mondofilmer_en_genomgång_av.html',
    },
}

def reading_room_items(cat):
    room = READING_ROOMS[cat]
    with open(room['fname'], encoding='utf-8') as f:
        page = f.read()
    toc = re.search(r'<ol id="toc-list">(.*?)</ol>', page, re.DOTALL)
    if not toc:
        raise ValueError(f"Missing section navigation in {room['fname']}")
    links = re.findall(r'<a href="#([a-z0-9-]+)">(.*?)</a>', toc.group(1))
    if not links:
        raise ValueError(f"Empty section navigation in {room['fname']}")
    return [room] + [
        {'title': html.unescape(title), 'fname': f"{room['fname']}#{anchor}"}
        for anchor, title in links
    ]

def reading_room_routes(site_data, room_items):
    targets = {}
    for cat, items in room_items.items():
        titles = {}
        raw_titles = {}
        for item in items[1:]:
            key = normalize_title_for_category(cat, item['title']).lower()
            titles.setdefault(key, item['fname'])
            raw_titles.setdefault(item['title'].strip().lower(), item['fname'])
        for item in site_data:
            if item['cat'] != cat:
                continue
            key = normalize_title_for_category(cat, item['title']).lower()
            target = titles.get(key) or raw_titles.get(item['title'].strip().lower())
            if target is None:
                raise ValueError(f"Missing reading-room anchor for {cat}: {item['title']}")
            targets[item['fname']] = target
    return targets

# Recensioner ursprungligen publicerade på SweGore (matchas på normaliserad titel i gemener)
SWEGORE_TITLES = {
    'black christmas',
    'caged',
    'dead air',
    'deep red',
    'djävla djur. box',
    'donkey punch',
    'eden log',
    'maniac',
    'phenomena',
    'rats – nattens terror',
    'skin in the fifties – the flesh merchant',
    'skräcken har 1000 ögon',
    'the abandoned',
    'the nightmare on elm street collection',
    'the nightmare on elm street collect',
    'the sexploiters',
    'trick or treat',
    'two evil eyes',
    'the beyond',
    'stage fright',
    'district 9',
    'fascination',
    'fredagen 13:e del 3',
    'lucio fulci remembered vol. 1',
    'lucio fulci remembered vol 1',
    'scandinavian blue: erotic cinema of sweden and denmark in the 1960s and 1970s',
    'scandinavian blue: erotic cinema of',
}

# Artiklar ursprungligen publicerade på bloggarna Dawn of the Blog och Mondo Madness
BLOG_TITLES = {
    'dokumentärfilm',
    "don\u2019t call me motherfucker, motherfucker",
    "don\u2019t call me motherfucker, motherfucker!",
    'exploitation: den svårfångade genren',
    'filmtips till halloween.',
    'filmtips till halloween',
    'hur jag slutade oroa mig om bomben och istället älska dess efterdyningar i italiensk filmindustri',
    'hur jag slutade oroa mig om bomben och istället älska dess efterdyningar i italiensk filmindustri!',
    'komedier',
    'mondo movie madness – varför tittar vi?',
    'mondo movie madness  varför tittar vi',
    'människans gryning... full av monster, bystiga tjejer och sämsta smaken',
    'människans gryning... full av monster, bystiga tjejer och sämsskinnsbeklädda hjältar.',
    'riktigt otäcka filmer!',
    'riktigt otäcka filmer',
    'russ meyer: thanks for the mammaries!',
    'russ meyer thanks for the mammaries',
    'sex lögner om videovåld',
    'tack för minnet!',
    'tack för minnet',
    'the big four eller en thrashares bekännelser!',
    'the big four eller en thrashares bekännelser',
    'the dead walk!',
    'the dead walk',
    'the texas chainsaw massacre – 40 år',
    'the texas chainsaw massacre  40 år',
    'these reboots are made for stalking!',
    'these reboots are made for stalking',
    'these reboots are made for stalking! fredag den 13:e',
}

# --- 2. HJÄLPFUNKTIONER ---
def slugify(text):
    if not text: return "sida.html"
    text = text[:50].lower().strip().replace(" ", "_")
    text = re.sub(r'[^\w\s-]', '', text)
    if not text.endswith(".html"): text += ".html"
    return text

def stada_text(text):
    return re.sub(r'([.,!?;:])([a-zA-ZåäöÅÄÖ])', r'\1 \2', text)

def normalize_title(text):
    """Normalisera titel utan att tvinga fram Title Case på varje ord."""
    if not text:
        return text

    normalized = re.sub(r'\s{2,}', ' ', text).strip()
    if not normalized:
        return normalized

    # Om titeln är helt versal/gemen: gör den läsbar i enkel meningsform.
    if normalized.isupper() or normalized.islower():
        lowered = normalized.lower()
        return re.sub(r'([a-zåäö])', lambda m: m.group(1).upper(), lowered, count=1)

    # Vid blandad case antar vi att källan redan har avsedd formatering.
    return normalized

def clean_review_title(text):
    title = normalize_title(text)
    if not title:
        return title

    # Klipp bort vanliga metadata-suffix i recensionsrubriker.
    for marker in (' publicerad i ', ' skribent ', ' by '):
        idx = title.lower().find(marker)
        if idx > 0:
            title = title[:idx].strip()
            break

    # Ta bort avslutande parenteser om de innehåller metadata, men behåll t.ex. årtal.
    while True:
        m = re.search(r'\s*\(([^()]*)\)\s*$', title)
        if not m:
            break
        paren_text = m.group(1).lower()
        if any(token in paren_text for token in ('publicerad', 'skribent', 'violent vision', 'by ')):
            title = title[:m.start()].strip()
        else:
            break

    title = re.sub(r'\s{2,}', ' ', title).strip(' -_')
    return title or normalize_title(text)

def extract_publication_note(text):
    title = normalize_title(text)
    if not title:
        return ''

    # Hitta och behåll var texten publicerats.
    m = re.search(r'\b(publicerad i [^\]\)]+)', title, flags=re.IGNORECASE)
    if not m:
        return ''

    note = m.group(1).strip(' .;,:-_')
    if not note:
        return ''
    return note[0].upper() + note[1:]

def normalize_title_for_category(cat, text):
    title = normalize_title(text)
    if cat in {'Recensioner', 'Artiklar'}:
        cleaned = clean_review_title(title)
        # Specialfall: Tied by conventions blir förkortad till bara Tied
        if cleaned == 'Tied' and 'by conventions' in title.lower():
            return 'Tied by conventions'
        return cleaned
    if cat == 'Filmhistoria' and title == 'Filmkompendie VT 2001 – av Christer Persson och Anne Hammenroth':
        return 'Filmkompendie 2001 av Christer Persson och Anne Hammenroth'
    if cat == 'Intervjuer' and 'psychopathic' in title.lower() and 'morghen' in title.lower():
        return 'John Morghen - From Psychopathic to Ecclesiastic!'
    if cat == 'Intervjuer' and title.lower().startswith('intervju: jack stevenson'):
        return 'Jack Stevenson and the Swedish sin!'
    if cat == 'Intervjuer' and 'jack stevenson' in title.lower() and 'violent vision #1, 1999' in title.lower():
        return 'Jack Stevenson intervju 1999'
    if cat == 'Intervjuer' and title == 'Bruce Campbell - Confessions of a B-Movie Actor':
        return 'Interview with Bruce Campbell 1997'
    return title

def extrahera_nummer(filename):
    match = re.match(r'(\d+)', filename)
    return int(match.group()) if match else 999

def titel_fran_filnamn(filename):
    base = os.path.splitext(os.path.basename(filename))[0]
    return normalize_title(re.sub(r'[_-]+', ' ', base))

def make_unique_slug(base_slug, used_slugs):
    if base_slug not in used_slugs:
        used_slugs.add(base_slug)
        return base_slug
    stem, ext = os.path.splitext(base_slug)
    idx = 2
    while True:
        candidate = f"{stem}_{idx}{ext}"
        if candidate not in used_slugs:
            used_slugs.add(candidate)
            return candidate
        idx += 1

def html_till_text(raw_html):
    raw_html = without_badges(raw_html)
    cleaned = re.sub(r'<script.*?</script>', ' ', raw_html, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r'<style.*?</style>', ' ', cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r'<[^>]+>', '\n', cleaned)
    cleaned = html.unescape(cleaned)
    return cleaned

def hamta_reading_room_block(raw_html):
    lower = raw_html.lower()
    marker = '<div class="reading-room"'
    idx = lower.find(marker)
    if idx == -1:
        return raw_html
    tail = raw_html[idx:]
    script_match = re.search(r'<script\b', tail, flags=re.IGNORECASE)
    if script_match:
        tail = tail[:script_match.start()]
    return tail

def hamta_html_rader_och_titel(path, fallback_title):
    source_path = path
    if os.path.isfile(path) and os.path.getsize(path) == 0 and os.path.isfile(path + ".html"):
        source_path = path + ".html"

    try:
        with open(source_path, 'r', encoding='utf-8', errors='ignore') as f:
            raw = f.read()
    except Exception:
        return normalize_title(fallback_title), []

    reading_room = hamta_reading_room_block(raw)
    h1_match = re.search(r'<h1[^>]*>(.*?)</h1>', reading_room, flags=re.IGNORECASE | re.DOTALL)
    if h1_match:
        heading = re.sub(r'<[^>]+>', ' ', without_badges(h1_match.group(1)))
        parsed_title = normalize_title(html.unescape(heading).strip())
    else:
        parsed_title = ''

    text = html_till_text(reading_room)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return (parsed_title or normalize_title(fallback_title)), lines

def rad_ar_rubrik(rad):
    txt = rad.strip()
    if not txt:
        return False
    # Matchar rubriker som "I. Inledning", "1. Bakgrund", "1.2 Mondofilm", "1.3. Metod".
    # Kräver punkt efter första siffran för att undvika fotnotrader som "1 Källa".
    return bool(re.match(r'^(?:[IVXLCDM]+\.\s+\S.*|\d+\.(?:\d+\.)*\d*\s+\S.*)$', txt, flags=re.IGNORECASE))

def rad_ar_markdown_rubrik(rad):
    return bool(re.match(r'^#{2,3}\s+\S', rad.strip()))

def rendera_markdown_inline(text):
    # Enkel markdown-stöd för **fet** och *kursiv* i txt-källor.
    rendered = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    rendered = re.sub(r'(?<!\*)\*(.+?)\*(?!\*)', r'<em>\1</em>', rendered)
    return rendered

def rad_till_paragraf(rad):
    txt = rad.strip()

    if rad_ar_markdown_rubrik(txt):
        rubrik_text = re.sub(r'^#{2,3}\s+', '', txt)
        rubrik_text = rendera_markdown_inline(stada_text(rubrik_text))
        if '<strong>' not in rubrik_text:
            rubrik_text = f"<strong>{rubrik_text}</strong>"
        return f"<p class=\"section-heading\">{rubrik_text}</p>"

    paragraf_text = stada_text(txt)
    if '**' in txt or re.search(r'(?<!\*)\*[^*]+\*(?!\*)', txt):
        paragraf_text = rendera_markdown_inline(paragraf_text)

    css_class = ' class="section-heading"' if rad_ar_rubrik(txt) else ''
    return f"<p{css_class}>" + paragraf_text + "</p>"

def markera_rubriker_i_html(content_html):
    pattern = re.compile(r'<p>(\s*(?:[IVXLCDM]+\.\s+[^<]+|\d+\.(?:\d+\.)*\d*\s+[^<]+)\s*)</p>', re.IGNORECASE)
    return pattern.sub(r'<p class="section-heading">\1</p>', content_html)

def parse_category_page_entries(cat):
    entries = []
    cat_page = f"cat_{slugify(cat)}"
    if not os.path.isfile(cat_page):
        return entries

    with open(cat_page, 'r', encoding='utf-8', errors='ignore') as f:
        raw = f.read()

    reading_room = hamta_reading_room_block(raw)
    link_matches = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', reading_room, flags=re.IGNORECASE | re.DOTALL)

    for href, link_text in link_matches:
        href = href.strip()
        if not href.lower().endswith('.html'):
            continue
        if not os.path.isfile(href):
            continue

        clean_link_title = normalize_title(html.unescape(re.sub(r'<[^>]+>', ' ', link_text)).strip() or titel_fran_filnamn(href))
        title, lines = hamta_html_rader_och_titel(href, clean_link_title)
        if not lines:
            continue

        content = [rad_till_paragraf(line) for line in lines]
        if content:
            entries.append({'title': title, 'cat': cat, 'content': content})

    return entries

def skapa_entries_fran_rader(lines, cat, fallback_title):
    entries = []
    current = None
    has_titel_blocks = False

    for line in lines:
        txt = line.strip()
        if not txt:
            continue
        if txt.lower().startswith('titel:'):
            raw_title = txt.split(':', 1)[1].strip() or fallback_title
            title = normalize_title_for_category(cat, raw_title)
            # Argento speaks! hör till Intervjuer – hoppas över i Artiklar (finns i interviews/)
            if cat == 'Artiklar' and 'argento speaks' in raw_title.lower():
                current = None
                has_titel_blocks = True
                continue
            current = {'title': title, 'cat': cat, 'content': []}
            if cat in {'Recensioner', 'Artiklar'}:
                publication_note = extract_publication_note(raw_title)
                if publication_note:
                    current['content'].append("<p><em>" + stada_text(publication_note) + "</em></p>")
            entries.append(current)
            has_titel_blocks = True
            continue
        if current is not None:
            current['content'].append(rad_till_paragraf(txt))

    if has_titel_blocks:
        return entries

    content = [rad_till_paragraf(line.strip()) for line in lines if line.strip()]
    if content:
        return [{'title': normalize_title(fallback_title), 'cat': cat, 'content': content}]
    return []

def parse_source_file(path, cat):
    fallback_title = titel_fran_filnamn(path)
    lower = path.lower()

    try:
        if lower.endswith('.docx'):
            doc = Document(path)
            lines = []
            for paragraph in doc.paragraphs:
                text = paragraph.text
                runs = [run for run in paragraph.runs if run.text.strip()]
                if cat == 'Intervjuer' and runs and all(run.italic is True for run in runs):
                    text = f'*{text}*'
                lines.append(text)
            return skapa_entries_fran_rader(lines, cat, fallback_title)

        if lower.endswith('.txt'):
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.read().splitlines()
            if cat == 'Intervjuer' and os.path.normpath(path) == os.path.normpath(
                os.path.join('interviews', 'Interview with Bruce Campbell 1997.txt')
            ):
                title = lines[0].removeprefix('# ').strip()
                content = []
                for line in lines[1:]:
                    if not line.strip():
                        continue
                    content.append(f'<p>{rendera_markdown_inline(html.escape(line))}</p>')
                return [{'title': title, 'cat': cat, 'content': content}]
            if cat == 'Artiklar' and os.path.normpath(path) == os.path.normpath(
                os.path.join('articles', 'Verklighet vs fiktion i filmen Cannibal Holocaust.txt')
            ):
                title = lines[0].split(':', 1)[1].strip()
                content = []
                for line in lines[1:]:
                    text = line.strip()
                    if not text:
                        continue
                    escaped = html.escape(text)
                    if rad_ar_rubrik(text) or text.startswith('lil. Den italienska'):
                        content.append(f'<p class="section-heading">{escaped}</p>')
                    elif text.startswith('"') and len(text) > 80:
                        content.append(f'<blockquote><p>{escaped}</p></blockquote>')
                    else:
                        content.append(f'<p>{escaped}</p>')
                return [{'title': title, 'cat': cat, 'content': content}]
            return skapa_entries_fran_rader(lines, cat, fallback_title)

        if lower.endswith(('.html', '.htm')):
            title, lines = hamta_html_rader_och_titel(path, fallback_title)
            return skapa_entries_fran_rader(lines, cat, title)
    except Exception:
        return []

    return []

# --- 3. DESIGN (CSS) ---
CSS_CODE = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Lora:ital,wght@0,400;0,500;1,400&family=Playfair+Display:ital,wght@1,600&display=swap');

:root {
  --bg-color: #0d1117;
  --paper-base: #e2dac7; 
  --card-paper: #f4e4bc; 
  --text-dark: #2a2a2a;
  --text-bright: #ffffff;
  --border: #444c56;
  --accent: #f85149;
}

html { overflow-y: scroll; }

body {
  margin: 0; padding: 0; 
  font-family: 'Inter', sans-serif;
  background-color: var(--bg-color);
  background-image: url('background.jpg');
  background-attachment: fixed; 
  background-size: cover;
  background-position: center;
}

.main-nav { background: rgba(13, 17, 23, 0.98); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 1000; height: 110px; width: 100%; }
.nav-container { max-width: 1400px; margin: 0 auto; padding: 0 30px; height: 110px; display: flex; justify-content: flex-end; align-items: center; position: relative; }

.vault-logo { 
    max-width: 252px; position: absolute; left: 30px; top: 20px;
    cursor: pointer; z-index: 1100; filter: drop-shadow(0 0 20px rgba(0,0,0,0.6));
    transform: rotate(-5deg); transition: transform 0.3s ease;
    will-change: transform;
}
.vault-logo:hover { transform: rotate(-2deg) scale(1.04); }

.nav-links { list-style: none; display: flex; gap: 0; margin: 0; padding: 0; height: 100%; }
.nav-item { position: relative; display: flex; align-items: center; height: 110px; padding: 0 15px; }
.nav-item > a { color: var(--text-bright); text-decoration: none; font-size: 0.9rem; text-transform: lowercase; transition: color 0.2s; display: block; line-height: 110px; }
.nav-item:hover > a { color: var(--accent); }

.dropdown-content { 
    display: none; position: absolute; top: 110px; right: 0; 
    background: #1c2128; min-width: 280px; border: 1px solid var(--border);
    box-shadow: 0 15px 40px rgba(0,0,0,0.8);
    max-height: 70vh;
    overflow-y: auto;
    overflow-x: hidden;
}
.dropdown-content a { display: block; padding: 14px 20px; color: white; text-decoration: none; border-bottom: 1px solid var(--border); font-size: 0.85rem; }
.dropdown-content a:hover { background: #2d333b; color: var(--accent); }
.nav-item:hover .dropdown-content { display: block; }

.reading-room { background-color: var(--paper-base); color: var(--text-dark); max-width: 1000px; margin: 60px 5% 80px 400px; padding: 60px 50px; font-family: 'Lora', serif; border-radius: 8px; box-shadow: 40px 40px 90px rgba(0,0,0,0.8); position: relative; }
.reading-room h1 { font-family: 'Playfair Display', serif; font-size: 2.8rem; text-align: center; margin-bottom: 30px; font-style: italic; }
.reading-room .content p.section-heading { margin-top: 1.1em; }

.film-table { width: 100%; border-collapse: collapse; margin-top: 20px; table-layout: fixed; }
.film-table td { padding: 12px; border-bottom: 1px solid rgba(0,0,0,0.1); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.film-title-link { color: var(--text-dark); text-decoration: none; cursor: pointer; transition: text-shadow 0.2s; }
.film-title-link:hover { text-shadow: 0.5px 0 0 var(--text-dark), -0.5px 0 0 var(--text-dark); color: var(--accent); }

#filmCardOverlay { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.85); z-index: 6000; overflow-y: auto; padding: 20px; }
.archival-card { background-color: var(--card-paper); color: var(--text-dark); max-width: 500px; margin: 40px auto; padding: 30px; font-family: 'Lora', serif; border-radius: 4px; position: relative; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }
.archival-card h2 { font-family: 'Playfair Display', serif; font-size: 2rem; border-bottom: 1px solid var(--text-dark); padding-bottom: 10px; margin-bottom: 20px; font-style: italic; text-align: center; }
.card-close { position: absolute; top: 10px; right: 15px; font-size: 35px; cursor: pointer; }
.card-item { margin-bottom: 10px; display: flex; border-bottom: 1px dashed rgba(0,0,0,0.15); padding-bottom: 5px; }
.card-label { font-weight: 600; font-family: 'Inter', sans-serif; text-transform: lowercase; font-size: 0.8rem; width: 140px; color: rgba(0,0,0,0.6); }
.card-value { flex: 1; }
.imdb-btn { display: block; width: 100%; max-width: 180px; margin: 25px auto 0 auto; background: #f5c518; color: black; text-align: center; padding: 10px; text-decoration: none; border-radius: 4px; font-weight: bold; font-family: 'Inter', sans-serif; text-transform: uppercase; font-size: 0.75rem; letter-spacing: 1px; }

.page-nav { display: flex; justify-content: space-between; margin-top: 50px; padding-top: 30px; border-top: 1px solid rgba(0,0,0,0.1); }
.nav-btn { color: var(--text-dark); text-decoration: none; font-weight: bold; font-size: 0.9rem; border: 1px solid var(--text-dark); padding: 8px 15px; border-radius: 4px; }
.nav-btn.hidden { visibility: hidden; }

@media (max-width: 1000px) {
    .nav-links { display: none; }
    .main-nav { height: 80px; }
    .nav-container { height: 80px; }
    .vault-logo { max-width: 117px; top: 15px; left: 15px; transform: rotate(-3deg); }
    .reading-room { margin: 20px auto; width: 92%; padding: 25px 15px; }
    .archival-card { width: 95%; padding: 20px; }
    .card-item { flex-direction: column; }
    .card-label { width: 100%; margin-bottom: 2px; }
}
"""

# --- 4. DATA-HANTERING ---
def read_filmlista():
    films = []
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            for row in reader:
                film_data = {key: row.get(key, '') for key in fieldnames}
                film_data['id'] = slugify(row.get('Titel', ''))
                films.append(film_data)
    return films

def process_manus():
    data_list = []
    used_slugs = set()
    seen_by_cat = {cat: set() for cat in CATEGORIES}

    def lagg_till_entry(entry):
        raw_title = entry['title'].strip()
        display_title = normalize_title_for_category(entry['cat'], raw_title)
        if (
            entry['cat'] == 'Artiklar'
            and display_title.casefold().rstrip('.')
            == 'mondofilmer (1999/2025) – nytt förord till uppsatsen'
        ):
            return
        normalized_title = display_title.lower()
        if normalized_title in seen_by_cat.get(entry['cat'], set()):
            return
        # Bygg slug från normaliserad visningstitel för stabila och korta filnamn.
        slug = slugify(display_title)
        if entry['cat'] == 'Intervjuer' and display_title == 'Interview with Bruce Campbell 1997':
            slug = 'bruce_campbell_-_confessions_of_a_b-movie_actor.html'
        entry['fname'] = make_unique_slug(slug, used_slugs)
        entry['title'] = display_title
        # Injicera SweGore-not om titeln matchar och ingen publikationsnot redan finns
        if entry['cat'] == 'Recensioner' and normalized_title in SWEGORE_TITLES:
            swegore_note = "<p><em>Publicerad på SweGore</em></p>"
            content = entry['content']
            if not any('publicerad' in p.lower() for p in content):
                entry['content'] = [swegore_note] + content
        # Injicera blogg-not om titeln matchar och ingen publikationsnot redan finns
        if entry['cat'] == 'Artiklar' and normalized_title in BLOG_TITLES:
            blog_note = "<p><em>Artikel från bloggarna Dawn of the Blog och Mondo Madness</em></p>"
            content = entry['content']
            if not any('dawn of the blog' in p.lower() or 'mondo madness' in p.lower() for p in content):
                entry['content'] = [blog_note] + content
        data_list.append(entry)
        seen_by_cat.setdefault(entry['cat'], set()).add(normalized_title)

    for cat in CATEGORIES:
        # Prioritize EXTRA_CATEGORY_DIRS (articles/, reviews/, interviews/) over Manus/ to prevent truncation
        source_dirs = EXTRA_CATEGORY_DIRS.get(cat, []) + [os.path.join(BASE_INPUT, cat)]
        for source_dir in source_dirs:
            if not os.path.isdir(source_dir):
                continue

            files = []
            for name in os.listdir(source_dir):
                lower = name.lower()
                if name.startswith('~$'):
                    continue
                if lower.endswith(('.docx', '.txt', '.html', '.htm')):
                    files.append(name)

            files = sorted(files, key=lambda f: (extrahera_nummer(f), f.lower()))
            for file in files:
                path = os.path.join(source_dir, file)
                entries = parse_source_file(path, cat)
                for entry in entries:
                    lagg_till_entry(entry)

        # Fallback behövs just nu för legacy-intervjuer (t.ex. David Hess) som saknar källfil i Manus/interviews.
        if cat == 'Intervjuer':
            for entry in parse_category_page_entries(cat):
                lagg_till_entry(entry)

    ordered = []
    for cat in CATEGORIES:
        cat_items = [item for item in data_list if item['cat'] == cat]
        if cat in ALPHABETICAL_CATEGORIES:
            cat_items = sorted(cat_items, key=lambda i: i['title'].lower())
        ordered.extend(cat_items)
    data_list = ordered

    for i in data_list:
        i['content'] = markera_rubriker_i_html("".join(i['content']))
    return data_list

def process_pressklipp():
    files_list = []
    if os.path.exists(PDF_INPUT):
        files = [f for f in os.listdir(PDF_INPUT) if f.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png'))]
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            title = f.replace(ext, "").replace("_", " ")
            files_list.append({'title': title, 'filename': f, 'fname': slugify("press_" + title), 'is_img': ext != '.pdf'})
    # Sortera Pressklipp alfabetiskt enligt svensk bokstavsordning.
    def swedish_sort_key(value):
        normalized = value.lower().strip()
        return normalized.translate(str.maketrans({'å': '{', 'ä': '|', 'ö': '}'}))
    files_list = sorted(files_list, key=lambda i: swedish_sort_key(i['title']))
    return files_list

# --- 5. GENERERING ---
def write_site():
    site_data = process_manus()
    filmlista = read_filmlista()
    pressklipp = process_pressklipp()
    all_content_slugs = [d['fname'] for d in site_data] + [p['fname'] for p in pressklipp]
    room_items = {cat: reading_room_items(cat) for cat in READING_ROOMS}
    room_routes = reading_room_routes(site_data, room_items)
    
    nav_html = '<li class="nav-item"><a href="index.html">hem</a></li>'
    
    nav_categories = [cat for cat in CATEGORIES if cat != 'Information om The Vault']
    if pressklipp:
        nav_categories.append('Pressklipp')
    nav_categories.append('Information om The Vault')

    for cat in nav_categories:
        items = (room_items[cat] if cat in READING_ROOMS else ([d for d in site_data if d['cat'] == cat] if cat != 'Pressklipp' else pressklipp))
        if items:
            label = 'Mondofilmer' if cat == 'Uppsats' else cat.lower()
            nav_style = ' style="max-width: 110px; line-height: 1.2;"' if cat == 'Uppsats' else ''
            desktop_href = items[0]['fname'] if cat == 'Information om The Vault' else '#'
            nav_html += (
                f'<li class="nav-item"><a href="{html.escape(desktop_href, quote=True)}"'
                f'{nav_style}>{html.escape(label)} ▼</a><div class="dropdown-content">'
            )
            for item in items: nav_html += f'<a href="{html.escape(item["fname"], quote=True)}">{html.escape(item["title"][:35])}</a>'
            nav_html += '</div></li>'
    nav_html += EXTERNAL_DESKTOP

    master_template = """<!DOCTYPE html><html lang="sv"><head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>[[SITENAME]]</title>
    <meta name="theme-color" content="#0d1117">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-title" content="The Vault">
    <link rel="icon" type="image/png" sizes="32x32" href="favicon-32x32.png">
    <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
    <link rel="manifest" href="manifest.json">
    <style>[[CSS]]</style>
    <link rel="stylesheet" href="mobile-menu.css?v=[[ASSET_VERSION]]">
    <link rel="stylesheet" href="menu-accent.css?v=[[ASSET_VERSION]]">
    [[FOOTER_CSS]]
    <script defer src="menu-active.js?v=[[ASSET_VERSION]]"></script>
    </head><body>
    <nav class="main-nav"><div class="nav-container">[[LOGO]]<ul class="nav-links">[[NAV]]</ul></div></nav>
    [[MOBILE_BUTTON]][[MOBILE_OVERLAY]]
    
    <div id="filmCardOverlay"><div class="archival-card" onclick="event.stopPropagation()"><span class="card-close" onclick="closeCard()">&times;</span><h2 id="cardTitle"></h2><div id="cardContent" class="card-details"></div><a href="#" id="cardIMDB" target="_blank" class="imdb-btn">Visa på IMDB</a></div></div>

    [[BODY]]
    [[FOOTER]]
    <script defer src="visitor-counter.js?v=7"></script>
    
    <script>
    const VAULT_PASSWORD = [[VAULT_PASSWORD_JSON]];
    const VAULT_ACCESS_KEY = 'the_vault_access';

    function hasVaultAccess() { return sessionStorage.getItem(VAULT_ACCESS_KEY) === '1'; }
    function requestVaultAccess() {
        const entered = window.prompt('Lösenord för The Vault:');
        if (entered === null) return false;
        if (entered === VAULT_PASSWORD) {
            sessionStorage.setItem(VAULT_ACCESS_KEY, '1');
            return true;
        }
        window.alert('Fel lösenord.');
        return false;
    }
    function goToVault(event) {
        if (event) event.preventDefault();
        if (hasVaultAccess() || requestVaultAccess()) {
            window.location.href = 'the_vault.html';
            return true;
        }
        return false;
    }
    
    const filmDb = [[FILM_DB_JSON]];
    function openCard(id) {
        const f = filmDb.find(x => x.id === id); if(!f) return;
        document.getElementById("cardTitle").innerText = f.Titel;
        const keys = ['År', 'Regi', 'Land', 'Genre', 'Längd', 'Skådespelare', 'Skådespelare 2', 'Skådespelare 3', 'Producent', 'Musik', 'Specialeffekter'];
        let c = ""; keys.forEach(k => { if (f[k]) c += `<div class="card-item"><span class="card-label">${k}:</span> <span class="card-value">${f[k]}</span></div>`; });
        document.getElementById("cardContent").innerHTML = c;
        document.getElementById("cardIMDB").href = "https://www.imdb.com/find?q=" + encodeURIComponent(f.Titel + " " + (f.År || ""));
        document.getElementById("filmCardOverlay").style.display = "block";
        document.body.style.overflow = "hidden";
    }
    function closeCard() { document.getElementById("filmCardOverlay").style.display = "none"; document.body.style.overflow = "auto"; }
    document.getElementById("filmCardOverlay").onclick = closeCard;

    const allPages = [[SLUGS]];
    const currentPath = decodeURIComponent(window.location.pathname.split('/').pop() || 'index.html');
    const currentIndex = allPages.indexOf(currentPath);
    window.onload = function() {
        if (currentPath === 'the_vault.html' && !(hasVaultAccess() || requestVaultAccess())) {
            window.location.href = 'index.html';
            return;
        }
        const p = document.getElementById('prevBtn'); const n = document.getElementById('nextBtn');
        if (currentIndex > 0 && p) { p.href = readingRoomRoutes[allPages[currentIndex-1]] || allPages[currentIndex-1]; p.classList.remove('hidden'); }
        if (currentIndex < allPages.length-1 && currentIndex !== -1 && n) { n.href = readingRoomRoutes[allPages[currentIndex+1]] || allPages[currentIndex+1]; n.classList.remove('hidden'); }
    };

    const readingRoomRoutes = [[ROOM_ROUTES_JSON]];
    </script></body></html>"""

    def render(body, show_btns=True):
        t = master_template.replace("[[ASSET_VERSION]]", str(ASSET_VERSION)).replace("[[LOGO]]", LOGO_LINK).replace("[[SITENAME]]", SITE_NAME).replace("[[CSS]]", CSS_CODE).replace("[[NAV]]", nav_html).replace("[[MOBILE_BUTTON]]", MOBILE_BUTTON).replace("[[MOBILE_OVERLAY]]", MOBILE_OVERLAY).replace("[[SLUGS]]", json.dumps(all_content_slugs)).replace("[[FILM_DB_JSON]]", json.dumps(filmlista)).replace("[[ROOM_ROUTES_JSON]]", json.dumps(room_routes)).replace("[[VAULT_PASSWORD_JSON]]", json.dumps(VAULT_PASSWORD))
        nav_btns = '<div class="page-nav"><a id="prevBtn" class="nav-btn hidden">← föregående</a><a id="nextBtn" class="nav-btn hidden">nästa →</a></div>' if show_btns else ''
        return (t.replace("[[BODY]]", body.replace("[[NAV_BTNS]]", nav_btns))
                .replace("[[FOOTER_CSS]]", FOOTER_CSS).replace("[[FOOTER]]", FOOTER))

    # Protected files must never be regenerated: they contain manually maintained
    # or restored material. Validate their presence before writing ANY generated file.
    PROTECTED_FILES = {
        'the_dead_walk.html',
        'allt_du_vill_veta_om_alejandro_jodorowsky.html',
        'dokumentärfilm.html',
        'exploitation_den_svårfångade_genren.html',
        'filmtips_till_halloween.html',
        'människans_gryning_full_av_monster_bystiga_tje.html',
        'riktigt_otäcka_filmer.html',
        'sex_lögner_om_videovåld.html',
        'the_big_four_eller_en_thrashares_bekännelser.html',
        'vampyrer.html',
        'c_uppsats_med_nytt_förord_2025.html',
        'filmkompendie_bio_roxy_2001.html',
        'cat_filmhistoria.html',
        'cat_uppsats.html',
        'filmkompendie_2001_av_christer_persson_och_anne_ha.html',
        'sensationsfilmer_och_mondofilmer_en_genomgång_av.html',
    }
    missing_protected = sorted(name for name in PROTECTED_FILES if not os.path.isfile(name))
    if missing_protected:
        raise FileNotFoundError(
            "Site generation aborted before writing files. Protected pages are missing: "
            + ", ".join(missing_protected)
        )

    protected_files = PROTECTED_FILES | {
        item['fname'] for item in site_data if item['cat'] in READING_ROOMS
    }

    for item in site_data:
        # Skip protected files to avoid overwriting manually maintained content
        if item['fname'] in protected_files:
            continue
        with open(item['fname'], "w", encoding="utf-8") as f: f.write(render(f'<div class="reading-room"><h1>{item["title"]}</h1><div class="content">{item["content"]}</div>[[NAV_BTNS]]</div>'))

    # Legacy URL compatibility: keep old Jack Stevenson interview path alive.
    legacy_path = "intervju_jack_stevenson.html"
    canonical_path = "jack_stevenson_and_the_swedish_sin.html"
    if legacy_path not in protected_files and os.path.isfile(canonical_path):
        with open(canonical_path, "r", encoding="utf-8", errors="ignore") as src:
            canonical_html = src.read()
        with open(legacy_path, "w", encoding="utf-8") as dst:
            dst.write(canonical_html)

    for p in pressklipp:
        if p['fname'] in protected_files:
            continue
        with open(p['fname'], "w", encoding="utf-8") as f:
            path = f"{PDF_INPUT}/{p['filename']}"
            media = f'<img src="{path}" style="max-width:100%; cursor:zoom-in;">' if p['is_img'] else f'<embed src="{path}" type="application/pdf" style="width:100%; height:80vh;">'
            f.write(render(f'<div class="reading-room"><h1>{p["title"]}</h1>{media}[[NAV_BTNS]]</div>'))

    for cat in CATEGORIES + (['Pressklipp'] if pressklipp else []):
        category_path = f"cat_{slugify(cat)}"
        if category_path in protected_files:
            continue
        items = ([READING_ROOMS[cat]] if cat in READING_ROOMS else ([d for d in site_data if d['cat'] == cat] if cat != 'Pressklipp' else pressklipp))
        if items:
            list_html = "".join([f'<div style="margin-bottom:15px; border-bottom:1px solid rgba(0,0,0,0.05); padding-bottom:5px;"><a href="{i["fname"]}" style="color:var(--text-dark); text-decoration:none; font-weight:600;">{i["title"]}</a></div>' for i in items])
            with open(category_path, "w", encoding="utf-8") as f: f.write(render(f'<div class="reading-room"><h1>{cat.lower()}</h1>{list_html}[[NAV_BTNS]]</div>', show_btns=False))

    if filmlista and "the_vault.html" not in protected_files:
        rows = "".join([f'<tr><td><span class="film-title-link" onclick="openCard(\'{f["id"]}\')">{f["Titel"]}</span></td><td>{f["År"]}</td><td>{f.get("Regi","")}</td></tr>' for f in filmlista])
        vault_body = f'<div class="reading-room"><h1>the vault</h1><div style="overflow-x:auto;"><table class="film-table" id="vaultTable"><thead><tr><th>Titel</th><th>År</th><th>Regi</th></tr></thead><tbody>{rows}</tbody></table></div>[[NAV_BTNS]]</div>'
        with open("the_vault.html", "w", encoding="utf-8") as f: f.write(render(vault_body, show_btns=False))

    if "arkiv.html" not in protected_files:
        with open("arkiv.html", "w", encoding="utf-8") as f:
            f.write(render('<div class="reading-room"><h1>Arkiv</h1><p>Välj en kategori i menyn för att utforska arkivet.</p></div>', show_btns=False))
    
    if "index.html" not in protected_files:
        with open("index.html", "w", encoding="utf-8") as f: f.write(render('<div style="height:60vh;"></div>[[NAV_BTNS]]', show_btns=False))

    # Publika sidor för sitemap.xml samt dubbletter som ska peka på en läsversion.
    public_pages = (
        ['index.html', 'arkiv.html']
        + [f"cat_{slugify(cat)}" for cat in CATEGORIES if any(d['cat'] == cat for d in site_data)]
        + (['cat_pressklipp.html'] if pressklipp else [])
        + [room['fname'] for room in READING_ROOMS.values()]
        + [d['fname'] for d in site_data if d['cat'] not in READING_ROOMS]
        + [p['fname'] for p in pressklipp]
    )
    duplicates = {fname: target.split('#')[0] for fname, target in room_routes.items()}
    return list(dict.fromkeys(public_pages)), duplicates

def page_url(fname):
    return f"{SITE_URL}/" if fname == 'index.html' else f"{SITE_URL}/{quote(fname)}"

def html_text(fragment):
    fragment = without_badges(fragment)
    fragment = re.sub(r'<(script|style|nav)\b.*?</\1>', ' ', fragment, flags=re.DOTALL | re.IGNORECASE)
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', fragment)).split())

def page_heading(page):
    body = re.sub(r'<script\b.*?</script>', '', page.partition('</head>')[2], flags=re.DOTALL)
    match = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.DOTALL)
    if not match:
        return '', body
    return html_text(match.group(1)), body[match.end():]

def page_meta(fname, page):
    if fname == 'index.html':
        return f"{SITE_NAME} – film, recensioner och intervjuer", HOME_DESCRIPTION
    heading, rest = page_heading(page)
    if fname == 'arkiv.html':
        heading = 'Arkiv'
        description = f"Utforska recensioner, artiklar och intervjuer på {SITE_NAME}."
    elif fname == 'the_vault.html':
        heading = 'the vault'
        description = f"Filmlistan på {SITE_NAME}."
    elif fname.startswith('cat_'):
        heading = heading[:1].upper() + heading[1:]
        description = f"{heading} på {SITE_NAME}: {html_text(rest.split('<footer')[0])}"
    else:
        paragraphs = (html_text(p) for p in re.findall(r'<p\b[^>]*>(.*?)</p>', rest, re.DOTALL))
        description = next((p for p in paragraphs if len(p) >= 60),
                           f"{heading} – läs på {SITE_NAME}.")
    if len(description) > 160:
        description = description[:157].rsplit(' ', 1)[0].rstrip(' ,.;:–-') + '…'
    return f"{heading} – {SITE_NAME}" if heading else SITE_NAME, description

def set_head_meta(page, title, description, canonical):
    head, separator, body = page.partition('</head>')
    head = re.sub(r'\s*<meta name="description"[^>]*>|\s*<link rel="canonical"[^>]*>', '', head)
    tags = (f'<title>{html.escape(title)}</title>\n'
            f'    <meta name="description" content="{html.escape(description)}">\n'
            f'    <link rel="canonical" href="{html.escape(canonical)}">')
    head, found = re.subn(r'<title>.*?</title>', lambda _: tags, head, count=1, flags=re.DOTALL)
    if not found:
        head += f'    {tags}\n    '
    return head + separator + body

def add_protection(page):
    head, separator, body = page.partition('</head>')
    if not separator or '</body>' not in body:
        return page
    tags = AI_META + '\n    ' + COPYRIGHT_META + '\n    '
    head = head.replace(tags, '')
    if FOOTER_CSS not in head:
        head += FOOTER_CSS + '\n    '
    page = head + tags + separator + body
    if 'id="vault-footer"' not in page:
        if OLD_COUNTER in page:
            page = page.replace(OLD_COUNTER, FOOTER, 1)
            page = page.replace('\n    ' + OLD_COPYRIGHT_FOOTER, '', 1)
        elif OLD_COPYRIGHT_FOOTER in page:
            page = page.replace(OLD_COPYRIGHT_FOOTER, FOOTER, 1)
        else:
            page = page.replace('</body>', FOOTER + '\n</body>', 1)
    return page.replace('visitor-counter.js?v=6', 'visitor-counter.js?v=7')

def robots_txt():
    return ('User-agent: *\nAllow: /\n\n'
            + ''.join(f'User-agent: {bot}\nDisallow: /\n\n' for bot in AI_CRAWLERS)
            + f'Sitemap: {SITE_URL}/sitemap.xml\n')

def apply_seo(public_pages, duplicates, directory='.'):
    """Uppdaterar sidmetadata, copyright, robots.txt och sitemap.xml."""
    pages = {}
    for name in sorted(os.listdir(directory)):
        if name.endswith('.html'):
            with open(os.path.join(directory, name), encoding='utf-8', errors='surrogateescape', newline='') as f:
                page = f.read()
            if '</head>' in page and '</body>' in page:
                pages[name] = page

    # Äldre varianter av en publik sida (samma rubrik) får canonical till den publika.
    def heading_key(page):
        return normalize_title(page_heading(page)[0]).lower()

    by_heading = {}
    for name in public_pages:
        if name in pages and heading_key(pages[name]):
            by_heading.setdefault(heading_key(pages[name]), name)

    for name, page in pages.items():
        target = duplicates.get(name) or (name if name in public_pages
                                          else by_heading.get(heading_key(page), name))
        new = add_protection(set_head_meta(page, *page_meta(name, page), page_url(target)))
        if new != page:
            with open(os.path.join(directory, name), 'w', encoding='utf-8', errors='surrogateescape', newline='') as f:
                f.write(new)

    urls = ''.join(f'  <url><loc>{html.escape(page_url(name))}</loc></url>\n'
                   for name in public_pages if name in pages)
    with open(os.path.join(directory, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f'{urls}</urlset>\n')
    with open(os.path.join(directory, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(robots_txt())

def sync_page_assets(directory='.'):
    """Synkronisera navigering och resurser utan att skriva över sidornas innehåll."""
    def update_navigation(match):
        nav = match.group()
        nav = re.sub(rb'<li(?:\s+class="nav-item")?>\s*<a href="arkiv\.html"[^>]*>s(?:\xc3\xb6|\xc3\x96)k(?:\s+i\s+arkivet)?</a>\s*</li>',
                     b'', nav, flags=re.IGNORECASE)
        nav = re.sub(rb'(?m)^[ \t]+$', b'', nav)
        nav = re.sub(rb'<li\b[^>]*>\s*<a\b[^>]*href=["\']the_vault\.html["\'][^>]*>.*?</a>\s*</li>',
                     b'', nav, flags=re.IGNORECASE | re.DOTALL)
        nav = re.sub(rb'<li class="external-legacy-direct">.*?</li>', b'', nav, flags=re.DOTALL)
        legacy_external = (b'<li class="dropdown external-links"><a href="#" class="dropbtn">L\xc3\xa4nkar \xe2\x96\xbe</a>'
                           b'<div class="dropdown-content">' + EXTERNAL_LINKS.encode() + b'</div></li>')
        nav = re.sub(rb'<li class="external-legacy">.*?</li>',
                     lambda _: legacy_external, nav, flags=re.DOTALL)
        nav = re.sub(rb'<button\b[^>]*class="mobile-menu-btn"[^>]*>.*?</button>', b'', nav, flags=re.DOTALL)
        logo = re.search(rb'<a href="index\.html" class="logo-link"[^>]*>.*?</a>', nav, re.DOTALL)
        if logo:
            image = re.search(rb'<img\b[^>]*>', logo.group())
            replacement = (MOBILE_ONLY_LOGO if b'data-mobile-only' in logo.group() else LOGO_LINK).encode()
            if image and b'onclick="goToRandom()"' in image.group():
                replacement = replacement.replace(b'<img src="logo.png" class="vault-logo" alt="">', image.group())
            nav = nav[:logo.start()] + replacement + nav[logo.end():]
        else:
            image = re.search(rb'<img\b(?=[^>]*class="[^"]*\bvault-logo\b)[^>]*>', nav)
            if image:
                existing = image.group().replace(b' hide-on-mobile', b'')
                replacement = LOGO_LINK.encode().replace(b'<img src="logo.png" class="vault-logo" alt="">', existing)
                nav = nav[:image.start()] + replacement + nav[image.end():]
            else:
                start = nav.find(b'>') + 1
                nav = nav[:start] + MOBILE_ONLY_LOGO.encode() + nav[start:]
        if b'external-links' not in nav:
            if b'class="nav-links"' in nav:
                addition = EXTERNAL_DESKTOP.encode()
            else:
                addition = legacy_external
            pos = nav.rfind(b'</ul>')
            if pos != -1:
                nav = nav[:pos] + addition + nav[pos:]
        return nav

    for name in os.listdir(directory):
        if not name.endswith('.html'):
            continue
        path = os.path.join(directory, name)
        with open(path, 'rb') as f:
            old = f.read()
        if b'</head>' not in old or b'</body>' not in old:
            continue
        if b'name="viewport"' not in old and b"name='viewport'" not in old:
            old_head_end = old.find(b'</head>')
            if old_head_end != -1:
                old_with_viewport = (old[:old_head_end] +
                                     b'<meta name="viewport" content="width=device-width, initial-scale=1.0">\n' +
                                     old[old_head_end:])
            else:
                old_with_viewport = old
        else:
            old_with_viewport = old
        new = re.sub(rb'(mobile-menu\.css)(?:\?v=\d+)?', rb'\g<1>?v=%d' % ASSET_VERSION, old_with_viewport)
        new = re.sub(rb'(menu-accent\.css|menu-active\.js)\?v=\d+',
                     rb'\g<1>?v=%d' % ASSET_VERSION, new)
        new = re.sub(
            rb'(?m)^[ \t]*(?:\.mobile-grid|\.mobile-tile|\.mobile-menu-btn|#mobileMenuOverlay) '
            rb'\{[^\n{}]*\}\r?\n', b'', new,
        )
        for asset in ('mobile-menu.css', 'menu-accent.css'):
            if asset.encode() not in new:
                new = new.replace(b'</head>', f'<link rel="stylesheet" href="{asset}?v={ASSET_VERSION}">\n</head>'.encode(), 1)
        if b'menu-active.js' not in new:
            new = new.replace(b'</head>', f'<script defer src="menu-active.js?v={ASSET_VERSION}"></script>\n</head>'.encode(), 1)
        new = new.replace(OLD_LOGO.encode(), LOGO_LINK.encode())
        new = re.sub(rb'    function handleLogoClick\(\) \{[^\n]*\}\n', b'', new)
        new = re.sub(rb'    function toggleMenu\(\) \{[^\n]*\}\n', b'', new)
        new = re.sub(rb'<div id="mobileMenuOverlay">.*?</div></div>', b'', new, flags=re.DOTALL)
        new = re.sub(rb'<div class="external-standalone">.*?</div>', b'', new, flags=re.DOTALL)
        new = re.sub(rb'<button\b[^>]*class="mobile-menu-btn"[^>]*>.*?</button>', b'', new, flags=re.DOTALL)
        new = re.sub(rb'<nav class=["\']main-nav(?: fallback-nav)?["\']>.*?</nav>', update_navigation, new,
                     count=1, flags=re.DOTALL)
        nav_end = re.search(rb'<nav class=["\']main-nav(?: fallback-nav)?["\']>.*?</nav>', new, re.DOTALL)
        if not nav_end:
            desktop = ''.join(f'<li><a href="{html.escape(href, quote=True)}">{html.escape(label)}</a></li>'
                              for href, label in MOBILE_LINKS)
            fallback = ('<nav class="main-nav fallback-nav">' + MOBILE_ONLY_LOGO
                        + '<ul>' + desktop + EXTERNAL_DESKTOP + '</ul></nav>').encode()
            body = re.search(rb'<body\b[^>]*>', new, re.IGNORECASE)
            if not body:
                raise ValueError(f'Missing body in {name}')
            new = new[:body.end()] + fallback + new[body.end():]
            nav_end = re.search(rb'<nav class="main-nav fallback-nav">.*?</nav>', new, re.DOTALL)
        new = new[:nav_end.end()] + MOBILE_BUTTON.encode() + MOBILE_OVERLAY.encode() + new[nav_end.end():]
        new = new.replace(MOBILE_OVERLAY.encode() + b'\n    \n', MOBILE_OVERLAY.encode() + b'\n\n')

        new = re.sub(rb'<input\b[^>]*\bid="(?:vaultSearch|samlingSearch)"[^>]*>', b'', new)
        if name == 'arkiv.html':
            new = re.sub(
                rb'<div class="reading-room" style="background:transparent;box-shadow:none;">.*?</div></div>',
                b'<div class="reading-room"><h1>Arkiv</h1><p>V\xc3\xa4lj en kategori i menyn f\xc3\xb6r att utforska arkivet.</p></div>',
                new, count=1, flags=re.DOTALL,
            )
        if b'function doSearch()' in new:
            new = re.sub(rb'    const db = .*?;\n', b'', new, count=1)
            new = re.sub(rb'    function doSearch\(\) \{.*?\n    \}\n(?=    </script>)',
                         b'', new, count=1, flags=re.DOTALL)
        new = re.sub(rb'    function filterVault\(\) \{.*?\n    \}\n',
                     b'', new, count=1, flags=re.DOTALL)
        new = re.sub(rb'function filterTable\(\) \{[^{}]*\{[^{}]*\}[^{}]*\}', b'', new, count=1)
        if name in ('samlingen.html', 'databas.html'):
            new = re.sub(rb'(?m)^[ \t]+$', b'', new)
        if new != old:
            with open(path, 'wb') as f:
                f.write(new)

if __name__ == "__main__":
    public_pages, duplicates = write_site()
    sync_page_assets()
    apply_seo(public_pages, duplicates)
    sync_language_badges()
    print("✅ Uppdatering klar! Sidan är redo för Vercel.")