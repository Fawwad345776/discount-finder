"""Bank card discounts (Pakistan) read from the banks' OWN public web pages.

Sources (each bank's own website, no third-party widgets):
  - HBL: Konnect Debit Card discount table
  - Bank AL Habib: Platinum Debit Card discount pages
Writes data/live/cards/PK.json. Run once a day by .github/workflows/card-deals.yml
(python scraper/cards.py <folder of card_widgets.py results>).
"""
import json, re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'live' / 'cards' / 'PK.json'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
log = lambda *a: print(*a, flush=True)

CARDS = [
    {'id': 'hbl-konnect', 'bank': 'HBL', 'name': 'HBL Konnect Debit Card',
     'source': 'https://www.hbl.com/personal/konnect/konnect-account/konnect-debit-card-package'},
    {'id': 'bahl-platinum', 'bank': 'Bank AL Habib', 'name': 'AL Habib Platinum Debit Card',
     'source': 'https://www.bankalhabib.com/platinum-discounts'},
]

CAT_RULES = [
    ('Food', r'restaurant|cafe|café|coffee|pizza|grill|bake|biryani|burger|nihari|kitchen|dining|food|deli|tikka|karahi|bbq|bar\.?b\.?q|'
             r'sweet|chicken|donut|steak|tea|chai|juice|ice ?cream|dessert|sushi|wok|shawarma|kabab|kebab|bistro|lounge cafe|eatery|mughlai|seafood'),
    ('Health', r'pharma|medical|hospital|clinic|lab\b|laborator|dental|health|optic'),
    ('Travel', r'hotel|resort|airport|lounge|travel|tour|inn\b|guest ?house'),
    ('Beauty', r'salon|spa|beauty|toni|makeup|cosmetic|barber|parlou?r'),
    ('Fashion', r'jewel|fashion|collection|cloth|apparel|shoe|wear|boutique|accessor|\bsuits?\b|lawn|kurta|kurti|shalwar|unstitched|stitched|pret|textile|tailor|abaya|saree|sari|denim|jeans|bag|watch'),
    ('Other', r'.'),
]


def category(name, hint=''):
    s = f'{hint} {name}'.lower()
    if re.search(r'restaurant|food|caf', hint.lower()):
        return 'Food'
    for cat, rx in CAT_RULES:
        if re.search(rx, s):
            return cat
    return 'Other'


def pk_cities():
    try:
        return [c[0] for c in json.loads((ROOT / 'data/cities/PK.json').read_text())]
    except Exception:
        return ['Karachi', 'Lahore', 'Islamabad', 'Rawalpindi', 'Faisalabad', 'Multan', 'Peshawar', 'Hyderabad', 'Quetta', 'Sialkot']


def split_cities(s, known):
    parts = [p.strip() for p in re.split(r'[-,/&]|\band\b', s) if p.strip()]
    if any(re.search(r'nation|country|all\s?(over)?\s?pakistan|pan pakistan', p, re.I) for p in parts):
        return ['All']
    kl = {k.lower(): k for k in known}
    out = [kl.get(p.lower(), p.title()) for p in parts if len(p) <= 30]
    return out or ['All']


def hbl_konnect(page, known):
    card = CARDS[0]
    page.goto(card['source'], wait_until='domcontentloaded', timeout=45000)
    try: page.wait_for_load_state('networkidle', timeout=12000)
    except Exception: pass
    deals, seen = [], set()
    for line in page.inner_text('body').split('\n'):
        cols = [c.strip() for c in line.split('\t') if c.strip()]
        if len(cols) < 3 or '%' not in cols[-1] or cols[0].lower() in ('brand', 'brands'):
            continue
        m = re.search(r'(\d{1,2})\s?%', cols[-1])
        if not m:
            continue
        name = cols[0]
        key = (name.lower(), cols[1].lower())
        if key in seen:
            continue
        seen.add(key)
        deals.append({'card': card['id'], 'merchant': name, 'category': category(name), 'discount': int(m.group(1)),
                      'text': cols[-1] if 'off' in cols[-1].lower() else f'{m.group(1)}% off', 'cities': split_cities(cols[1], known),
                      'cap': '', 'days': '', 'validTill': '', 'url': card['source']})
    log(f'   HBL Konnect: {len(deals)} discounts')
    return deals


MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}


def parse_valid(s):
    m = re.search(r'(\d{1,2})\s+([A-Za-z]{3})[a-z]*,?\s+(\d{4})', s)
    if not m:
        return ''
    try:
        return datetime(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).date().isoformat()
    except Exception:
        return ''


def bahl_platinum(page, known):
    card = CARDS[1]
    page.goto(card['source'], wait_until='domcontentloaded', timeout=45000)
    try: page.wait_for_load_state('networkidle', timeout=12000)
    except Exception: pass
    for _ in range(6):
        page.mouse.wheel(0, 3000); page.wait_for_timeout(600)
    links = sorted({h for h in page.eval_on_selector_all('a', 'els=>els.map(a=>a.href)') if '/discounts-platinum/' in h and '#' not in h})
    deals, today = [], datetime.now(timezone.utc).date().isoformat()
    for url in links:
        try:
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            page.wait_for_timeout(800)
            txt = page.inner_text('body')
        except Exception as e:
            log('   BAHL page failed', url, str(e)[:80]); continue
        lines = [l.strip() for l in txt.split('\n') if l.strip()]
        valid = next((parse_valid(l) for l in lines if l.lower().startswith('valid till')), '')
        if valid and valid < today:
            continue  # offer over
        try:
            i = next(i for i, l in enumerate(lines) if l.lower().startswith('valid till'))
            name, hint = lines[i + 1], lines[i + 2] if i + 2 < len(lines) else ''
        except StopIteration:
            name, hint = url.rstrip('/').split('/')[-1].replace('_', ' ').title(), ''
        start = next((i for i, l in enumerate(lines) if l.lower() == 'discount deals'), None)
        end = next((i for i, l in enumerate(lines) if l.lower().startswith(('terms', 'addresses'))), len(lines))
        body = lines[start + 1:end] if start is not None else []
        pcts = [int(x) for l in body for x in re.findall(r'(\d{1,2})\s?%', l)]
        cap = next((re.sub(r'[()]', '', m.group(0)).strip() for l in body for m in [re.search(r'(max(imum)?\.?\s)?discount capping[^)]*', l, re.I)] if m), '')
        days = next((l for l in body if re.search(r'valid on|only on|every (mon|tue|wed|thu|fri|sat|sun)', l, re.I)), '')
        addr_i = next((i for i, l in enumerate(lines) if l.lower() == 'addresses'), None)
        cities = []
        if addr_i is not None:
            for l in lines[addr_i + 1:addr_i + 40]:
                if l in known and l not in cities:
                    cities.append(l)
        if not pcts and not body:
            continue
        deals.append({'card': card['id'], 'merchant': name[:60], 'category': category(name, hint),
                      'discount': max(pcts) if pcts else 0, 'text': (body[0] if body else 'Special deal')[:160],
                      'cities': cities or ['All'], 'cap': cap[:80], 'days': days[:80], 'validTill': valid, 'url': url})
    log(f'   Bank AL Habib Platinum: {len(deals)} discounts from {len(links)} pages')
    return deals


def widget_parts(folder):
    """Results of card_widgets.py, one JSON per bank (from the daily card-deals workflow)."""
    cards, deals, ok, expiry = [], [], [], {}
    for f in sorted(Path(folder).glob('**/*.json')) if folder else []:
        try:
            j = json.loads(f.read_text())
            cards += j['cards']; deals += j['deals']; ok += j['ok']; expiry.update(j.get('expiry') or {})
        except Exception as e:
            log('   bad part', f, str(e)[:100])
    if expiry:  # remember the valid-till dates read today
        from card_widgets import EXPIRY_FILE
        try: known = json.loads(EXPIRY_FILE.read_text())
        except Exception: known = {}
        known.update(expiry)
        EXPIRY_FILE.write_text(json.dumps(known, separators=(',', ':')))
        log(f'   valid-till dates known for {len(known)} places')
    return cards, deals, ok


def update_cards(parts=None):
    from card_widgets import BANKS, card_name
    w_cards, w_deals, w_ok = widget_parts(parts)
    for x in w_cards:  # 'Bank AL Habib AL Habib Gold ...' -> 'AL Habib Gold ...'
        raw = x['name'][len(x['bank']) + 1:] if x['name'].startswith(x['bank'] + ' ') else x['name']
        x['name'] = card_name(x['bank'], raw)
    from playwright.sync_api import sync_playwright
    known = pk_cities()
    deals, ok_cards = [], []
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--no-sandbox'])
        page = br.new_context(user_agent=UA).new_page()
        have = {x['name'].lower() for x in w_cards}
        for fn, card in ((hbl_konnect, CARDS[0]), (bahl_platinum, CARDS[1])):
            if card['name'].lower() in have:  # the widget already gives this card
                continue
            try:
                got = fn(page, known)
                if got:
                    deals += got; ok_cards.append(card)
            except Exception as e:
                log('   CARD SOURCE FAILED', card['name'], str(e)[:150])
        br.close()
    if not deals and not w_deals:
        log('== Card deals: nothing read, keeping the old file')
        return False
    old = {}
    try:
        old = json.loads(OUT.read_text())
    except Exception:
        pass
    have = {x['name'].lower() for x in w_cards}
    cards = [c for c in CARDS if c in ok_cards] + w_cards
    deals += w_deals
    # a source that failed today keeps yesterday's data instead of disappearing
    failed = {c['id'] for c in CARDS if c not in ok_cards and c['name'].lower() not in have}
    failed_banks = tuple(f'w-{b}-' for b, _ in BANKS if b not in w_ok)
    keep = lambda cid: cid in failed or cid.startswith(failed_banks)
    cards += [c for c in old.get('cards', []) if keep(c['id']) and c['id'] not in {x['id'] for x in cards}]
    deals += [d for d in old.get('deals', []) if keep(d.get('card', ''))]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'updatedAt': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                               'cards': [{k: c[k] for k in ('id', 'bank', 'name', 'source')} for c in cards],
                               'deals': sorted(deals, key=lambda d: (d['card'], -d['discount'], d['merchant']))},
                              ensure_ascii=False, indent=0))
    log(f'== Card deals: {len(deals)} discounts saved for {len(cards)} cards')
    return True


def due(hours=22):
    try:
        t = datetime.fromisoformat(json.loads(OUT.read_text())['updatedAt'].replace('Z', '+00:00'))
        return (datetime.now(timezone.utc) - t).total_seconds() > hours * 3600
    except Exception:
        return True


if __name__ == '__main__':
    import sys
    update_cards(sys.argv[1] if len(sys.argv) > 1 else None)
