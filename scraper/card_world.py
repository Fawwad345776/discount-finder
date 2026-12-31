"""Bank card offers outside Pakistan, read from each bank's OWN public offers pages.

For each source: open the listing page, collect links to single offer pages, open each one and read
the offer (title, % / discount line, valid-till date). Writes data/live/cards/<CC>.json in the same
shape as PK.json. Run:  python scraper/card_world.py [CC ...] [--out folder]
"""
import json, re, sys, time
from datetime import datetime, timezone, date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
log = lambda *a: print(*a, flush=True)

# country -> sources: id, bank, card (what the user picks), listing page, regex for offer-page links
SOURCES = {
    'AE': [dict(id='enbd', bank='Emirates NBD', card='Emirates NBD Cards', url='https://lifestyle.emiratesnbd.com/en/deals',
                link=r'lifestyle\.emiratesnbd\.com/en/deals?/[^/?#]+/?[^/?#]*$', more='See all|Load more|View more')],
    'TR': [dict(id='bonus', bank='Garanti BBVA', card='Bonus Card', url='https://www.bonus.com.tr/kampanyalar', link=r'bonus\.com\.tr/kampanyalar/[a-z0-9-]+$'),
           dict(id='maximum', bank='İşbank', card='Maximum Card', url='https://www.maximum.com.tr/kampanyalar', link=r'maximum\.com\.tr/kampanyalar/[a-z0-9-]+$'),
           dict(id='world', bank='Yapı Kredi', card='World Card', url='https://www.worldcard.com.tr/kampanyalar', link=r'worldcard\.com\.tr/kampanyalar/[a-z0-9-]+$')],
    'IN': [dict(id='icici', bank='ICICI Bank', card='ICICI Bank Cards', url='https://www.icici.bank.in/offers', link=r'icici\.bank\.in/offers/(?!categories)[a-z0-9-]+/?[a-z0-9-]*$'),
           dict(id='sbi', bank='SBI Card', card='SBI Credit Card', url='https://www.sbicard.com/en/personal/offers.page', link=r'sbicard\.com/en/personal/offers/[^#]+'),
           dict(id='axis', bank='Axis Bank', card='Axis Bank Cards', url='https://www.axis.bank.in/offers', link=r'axis\.bank\.in/(grab-deals|offers)/[a-z0-9-]+/?[a-z0-9-]*$', wait=4000),
           dict(id='kotak', bank='Kotak Bank', card='Kotak Bank Cards', url='https://www.kotak.bank.in/en/personal-banking/cards/credit-cards/credit-card-offers.html', link=r'kotak\.bank\.in/en/offers/[^#]+\.html')],
    'SA': [dict(id='alrajhi', bank='Al Rajhi Bank', card='Al Rajhi Bank Cards', url='https://www.alrajhibank.com.sa/en/Personal/Discounts', link=r'alrajhibank\.com\.sa/en/Personal/(Discounts|Offers)/[^#]+')],
    'KW': [dict(id='cbk', bank='CBK', card='CBK Cards', url='https://www.cbk.com/Promotions/Credit-Cards-Offers', link=r'cbk\.com/Promotions/[^#]+'),
           dict(id='kfh', bank='KFH', card='KFH Cards', url='https://www.kfh.com/en/home/Personal/Cards/Offers-Promotions.html', link=r'kfh\.com/en/home/Personal/Cards/(Offers-Promotions|Promotions)/[^#]+\.html')],
    'BD': [dict(id='brac', bank='BRAC Bank', card='BRAC Bank Cards', url='https://www.bracbank.com/en/offers', link=r'bracbank\.com/(en/)?offers/[a-z0-9-]+$')],
    'MY': [dict(id='cimb', bank='CIMB', card='CIMB Cards', url='https://www.cimb.com.my/en/personal/cimb-deals.html', link=r'cimb\.com\.my/en/personal/(cimb-deals|promotions)/[^#]+\.html')],
}
MAX_PER_SOURCE = 80

MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
TR_MONTHS = ['ocak', 'şubat', 'mart', 'nisan', 'mayıs', 'haziran', 'temmuz', 'ağustos', 'eylül', 'ekim', 'kasım', 'aralık']
OFFER_RX = re.compile(r'\d{1,2}\s?%|%\s?\d{1,2}|\boff\b|discount|cashback|cash back|buy 1|buy one|bogo|complimentary|free\b|indirim|taksit|puan|chip-para|bonus|iade', re.I)


def dates_in(t):
    out = []
    for d, m, y in re.findall(r'\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b', t):
        out.append((int(y), int(m), int(d)))
    for d, mon, y in re.findall(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-zçğıöşüÇĞİÖŞÜ]{3,9})[,\s]+(20\d\d)\b', t):
        mon = mon.lower()
        if mon[:3] in MONTHS: out.append((int(y), MONTHS.index(mon[:3]) + 1, int(d)))
        elif mon in TR_MONTHS: out.append((int(y), TR_MONTHS.index(mon) + 1, int(d)))
    for mon, d, y in re.findall(r'\b([A-Za-z]{3,9})\s+(\d{1,2}),?\s+(20\d\d)\b', t):
        if mon.lower()[:3] in MONTHS: out.append((int(y), MONTHS.index(mon.lower()[:3]) + 1, int(d)))
    ok = []
    for y, m, d in out:
        try: ok.append(date(y, m, d))
        except ValueError: pass
    return ok


def read_offer(pg, url, src):
    pg.goto(url, wait_until='domcontentloaded', timeout=35000)
    try: pg.wait_for_load_state('networkidle', timeout=8000)
    except Exception: pass
    pg.wait_for_timeout(1200)
    title = ''
    for sel in ('h1', 'meta[property="og:title"]', 'title'):
        try:
            el = pg.locator(sel).first
            title = (el.get_attribute('content') if sel.startswith('meta') else el.inner_text(timeout=2000)) or ''
            title = re.sub(r'\s+', ' ', title).strip()
            if title: break
        except Exception: pass
    title = re.sub(r'\s*[|\-–]\s*(%s).*$' % re.escape(src['bank'].split()[0]), '', title, flags=re.I).strip()
    try: body = pg.locator('main').first.inner_text(timeout=3000)
    except Exception: body = pg.inner_text('body')
    lines = [re.sub(r'\s+', ' ', l).strip() for l in body.split('\n')]
    lines = [l for l in lines if 12 <= len(l) <= 220]
    best = next((l for l in lines if re.search(r'\d{1,2}\s?%|%\s?\d{1,2}', l) and OFFER_RX.search(l)), '') or \
           next((l for l in lines if OFFER_RX.search(l)), '')
    pcts = [int(x) for x in re.findall(r'(?:(\d{1,2})\s?%|%\s?(\d{1,2}))', (title + ' ' + best)) for x in x if x]
    ds = [d for d in dates_in(body) if d.year >= 2025]
    if re.search(r'access denied|forbidden|just a moment|attention required', title + body[:300], re.I):
        raise RuntimeError('blocked')
    title = merchant_name(title, best + ' ' + ' '.join(lines[:30]), url, src)
    return title[:120], best[:200], (max(pcts) if pcts else 0), (max(ds).isoformat() if ds else '')


GENERIC = re.compile(r'^(promotions?|offers?|deals?( & offers)?|discounts?|undefined|home|campaigns?|kampanyalar|'
                     r'deals & offers, discount coupons & vouchers|.*\bbank\b.*\|.*)$', re.I)


def merchant_name(title, text, url, src):
    t = re.sub(r'\s*\|\s*undefined', '', title or '').strip()
    if t and not GENERIC.match(t) and src['bank'].split()[0].lower() not in t.lower()[:len(src['bank']) + 2]:
        return t
    m = re.search(r"\b(?:at|on|from|with)\s+([A-Z][\w'&.\- ]{1,40}?)(?:\s+(?:with|using|on|for|only|outlet|in)\b|[.,!|]|$)", text)
    if m and src['bank'].split()[0].lower() not in m.group(1).lower():
        return m.group(1).strip()
    slug = urlparse(url).path.rstrip('/').split('/')[-1]
    return re.sub(r'\.(html?|page)$', '', slug).replace('-', ' ').replace('_', ' ').title()


def listing_links(pg, src):
    pg.goto(src['url'], wait_until='domcontentloaded', timeout=45000)
    try: pg.wait_for_load_state('networkidle', timeout=12000)
    except Exception: pass
    pg.wait_for_timeout(2500)
    for _ in range(8):  # load more / scroll
        pg.mouse.wheel(0, 6000); pg.wait_for_timeout(800)
        if src.get('more'):
            b = pg.get_by_text(re.compile(src['more'], re.I))
            if b.count():
                try: b.first.click(timeout=2500); pg.wait_for_timeout(1500)
                except Exception: pass
    hs = pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
    rx = re.compile(src['link'], re.I)
    links = [h.split('#')[0].split('?')[0] for h in hs]
    return [h for h in dict.fromkeys(links) if rx.search(h) and h.rstrip('/') != src['url'].rstrip('/')]


def read_source(ctx, cc, src):
    from cards import category
    pg = ctx.new_page()
    deals = []
    try:
        links = listing_links(pg, src)
        log(f'   {src["card"]} ({cc}): {len(links)} offer pages')
        today = date.today().isoformat()
        blocked = 0
        for u in links[:MAX_PER_SOURCE]:
            if blocked >= 3:
                log('     site is blocking, stop'); break
            pg.wait_for_timeout(src.get('wait', 600))
            try:
                title, text, pct, valid = read_offer(pg, u, src)
            except Exception as e:
                blocked += 'blocked' in str(e)
                log('     skip', u, str(e)[:80]); continue
            if not title or not text or (valid and valid < today):
                continue
            deals.append({'card': f'{cc.lower()}-{src["id"]}', 'merchant': title, 'category': category(title, text),
                          'discount': pct if pct <= 90 else 0, 'text': text, 'cities': ['All'], 'cap': '', 'days': '',
                          'validTill': valid, 'url': u})
    except Exception as e:
        log(f'   {src["card"]} FAILED', str(e)[:150])
    finally:
        pg.close()
    log(f'== {src["card"]} ({cc}): {len(deals)} offers')
    return deals


def update(countries=None, out_dir=None):
    from playwright.sync_api import sync_playwright
    out_dir = Path(out_dir) if out_dir else ROOT / 'data' / 'live' / 'cards'
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--no-sandbox'])
        ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, locale='en-US')
        for cc in countries or list(SOURCES):
            f = out_dir / f'{cc}.json'
            old = {}
            try: old = json.loads((ROOT / 'data/live/cards' / f'{cc}.json').read_text())
            except Exception: pass
            cards, deals = [], []
            for src in SOURCES[cc]:
                cid = f'{cc.lower()}-{src["id"]}'
                got = read_source(ctx, cc, src)
                if not got:  # keep yesterday's offers of a page that failed today
                    got = [d for d in old.get('deals', []) if d.get('card') == cid]
                if got:
                    cards.append({'id': cid, 'bank': src['bank'], 'name': src['card'], 'source': src['url']})
                    deals += got
            if deals:
                f.write_text(json.dumps({'updatedAt': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                                         'cards': cards, 'deals': deals}, ensure_ascii=False, indent=0))
                log(f'== {cc}: {len(deals)} card offers saved')
        br.close()


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    args = sys.argv[1:]
    out = None
    if '--out' in args:
        i = args.index('--out'); out = args[i + 1]; args = args[:i] + args[i + 2:]
    update([a.upper() for a in args] or None, out)
