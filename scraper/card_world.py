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
    'TR': [dict(id='bonus', bank='Garanti BBVA', card='Bonus Card', url='https://www.bonus.com.tr/kampanyalar', link=r'bonus\.com\.tr/kampanyalar/[a-z0-9-]+$'),
           dict(id='maximum', bank='İşbank', card='Maximum Card', url='https://www.maximum.com.tr/kampanyalar', link=r'maximum\.com\.tr/kampanyalar/(?![a-z-]*-kampanyalari$)[a-z0-9-]+$', wait=5000),
           dict(id='world', bank='Yapı Kredi', card='World Card', url='https://www.worldcard.com.tr/kampanyalar', link=r'worldcard\.com\.tr/kampanyalar/[a-z0-9-]+$')],
    'IN': [dict(id='hdfc', bank='HDFC Bank', card='HDFC Bank Cards', url='https://www.hdfc.bank.in/ps/offers/all', kind='hdfc'),
           dict(id='icici', bank='ICICI Bank', card='ICICI Bank Cards', url='https://www.icici.bank.in/offers', link=r'icici\.bank\.in/offers/(?!categories)[a-z0-9-]+/?[a-z0-9-]*$'),
           dict(id='rbl', bank='RBL Bank', card='RBL Bank Cards', url='https://www.rbl.bank.in/offers', link=r'rbl\.bank\.in/offers-and-promotions/[a-z0-9-]+$', wait=1500, name='slug'),
           dict(id='visa', bank='Visa (any bank)', card='Visa Cards', url='https://www.visa.co.in/en_IN/visa-offers-and-perks/',
                link=r'visa\.co\.in/en_IN/visa-offers-and-perks/[a-z0-9-]+/\d+$', kind='visa', more='^more$|Load more|Show more'),
           dict(id='au', bank='AU Small Finance Bank', card='AU Bank Cards', url='https://offers.au.bank.in/', kind='textcards', marker='Claim Offer')],
    'SA': [dict(id='alrajhi', bank='Al Rajhi Bank', card='Al Rajhi Bank Cards', url='https://www.alrajhibank.com.sa/en/Personal/Discounts', link=r'alrajhibank\.com\.sa/en/Personal/Offers/(CardsOffers/Start-Right|mokafaaOffers)/[^#]+')],
    'KW': [dict(id='cbk', bank='CBK', card='CBK Cards', url='https://www.cbk.com/Promotions/Credit-Cards-Offers', link=r'cbk\.com/Promotions/[^#]+'),
           dict(id='kfh', bank='KFH', card='KFH Cards', url='https://www.kfh.com/en/home/Personal/Cards/Offers-Promotions.html', link=r'kfh\.com/en/home/Personal/Cards/(Offers-Promotions|Promotions)/[^#]+\.html')],
    'BD': [dict(id='brac', bank='BRAC Bank', card='BRAC Bank Cards', url='https://www.bracbank.com/en/offers', link=r'bracbank\.com/(en/)?offers/[a-z0-9-]+$')],
}
MAX_PER_SOURCE = 80

# India: banks tried every day. A bank whose offers page opens and shows offers is added by itself
# (new banks, or banks that stop blocking). Indian banks now all use <name>.bank.in addresses.
AUTO_IN = [
    ('sbi', 'SBI', ['https://www.sbicard.com/en/personal/offers.page', 'https://sbi.bank.in/web/personal-banking/offers']),
    ('axis', 'Axis Bank', ['https://www.axis.bank.in/offers']),
    ('kotak', 'Kotak Bank', ['https://www.kotak.bank.in/en/offers.html']),
    ('idfc', 'IDFC FIRST Bank', ['https://www.idfcfirst.bank.in/offers']),
    ('yes', 'Yes Bank', ['https://www.yes.bank.in/offers']),
    ('federal', 'Federal Bank', ['https://www.federal.bank.in/offers']),
    ('indusind', 'IndusInd Bank', ['https://www.indusind.bank.in/in/en/personal/offers.html']),
    ('pnb', 'Punjab National Bank', ['https://www.pnb.bank.in/offers.html', 'https://pnb.bank.in/offers']),
    ('bob', 'Bank of Baroda', ['https://www.bankofbaroda.bank.in/offers', 'https://www.bobcard.co.in/offers']),
    ('canara', 'Canara Bank', ['https://canarabank.bank.in/offers']),
    ('union', 'Union Bank of India', ['https://www.unionbankofindia.bank.in/en/offers']),
    ('boi', 'Bank of India', ['https://bankofindia.bank.in/offers']),
    ('indian', 'Indian Bank', ['https://www.indianbank.bank.in/offers/']),
    ('iob', 'Indian Overseas Bank', ['https://www.iob.bank.in/en/offer-zone']),
    ('central', 'Central Bank of India', ['https://www.centralbank.bank.in/en/offers']),
    ('idbi', 'IDBI Bank', ['https://www.idbi.bank.in/offers.aspx']),
    ('bandhan', 'Bandhan Bank', ['https://www.bandhan.bank.in/debit-card-offers']),
    ('sc', 'Standard Chartered', ['https://www.sc.bank.in/credit-cards/offers/', 'https://www.sc.com/in/credit-cards/offers/']),
    ('hsbc', 'HSBC India', ['https://www.hsbc.co.in/credit-cards/offers/']),
    ('dbs', 'DBS Bank India', ['https://www.dbs.com/in/personal/promotions/default.page']),
    ('southindian', 'South Indian Bank', ['https://www.southindianbank.bank.in/offers']),
    ('kvb', 'Karur Vysya Bank', ['https://www.kvb.bank.in/offers/']),
    ('dcb', 'DCB Bank', ['https://www.dcb.bank.in/offers']),
    ('csb', 'CSB Bank', ['https://www.csb.bank.in/offers']),
    ('equitas', 'Equitas Bank', ['https://www.equitas.bank.in/offers']),
    ('ujjivan', 'Ujjivan Bank', ['https://www.ujjivan.bank.in/offers']),
    ('jk', 'J&K Bank', ['https://www.jkbank.bank.in/offers']),
    ('onecard', 'OneCard', ['https://www.getonecard.app/offers/']),
]


def auto_sources(cc):
    if cc != 'IN': return []
    have = {s['id'] for s in SOURCES['IN']}
    out = []
    for bid, bank, urls in AUTO_IN:
        if bid in have: continue
        for u in urls:
            host = re.escape(urlparse(u).netloc.replace('www.', ''))
            out.append(dict(id=bid, bank=bank, card=f'{bank} Cards', url=u, auto=True, wait=1500,
                            link=host + r'/[^?#]*(offer|deal|promotion)[^?#]*/[a-z0-9][a-z0-9._-]+/?$'))
    return out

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
    if src.get('name') == 'slug':  # page title is the offer; the address names the shop
        best = best or title
        title = urlparse(url).path.rstrip('/').split('/')[-1].replace('-', ' ').title()
    if title.isupper(): title = title.title()
    if best.isupper(): best = best.capitalize()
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


HDFC_JS = '''() => [...document.querySelectorAll('h3')].map(h => {
  let c = h; while (c.parentElement && !/Valid till/.test(c.innerText)) c = c.parentElement;
  if (!/Valid till/.test(c.innerText)) return null;
  const a = c.querySelector('a[href*="/ps/offers/"]'), m = c.querySelector('a[href*="/ps/offers/"][href*="-1"], a[href*="/ps/offers/"][href*="-9"]');
  return {merchant: h.innerText.trim(), offer: (c.querySelector('h2')||{}).innerText || '',
          cards: (c.querySelector('h2 ~ p, p.line-clamp-2')||{}).innerText || '',
          valid: ((c.innerText.match(/Valid till:\\s*([^\\n]+)/)||[])[1]||''), url: (m||a||{}).href || ''};
}).filter(Boolean)'''

HDFC_VARIANTS = ['INFINIA', 'DINERS BLACK', 'REGALIA GOLD', 'REGALIA', 'MILLENNIA', 'TATA NEU INFINITY', 'TATA NEU PLUS', 'SWIGGY', 'MARRIOTT', 'IRCTC', 'PIXEL']


def hdfc_cards(elig):
    """'ALL CREDIT/DEBIT CARDS (EXCEPT CO-BRANDED) REGALIA INFINIA' -> card ids"""
    e = elig.upper(); ids = set()
    if re.search(r'ALL CREDIT/DEBIT|ALL CREDIT CARDS|OTHER CREDIT CARDS', e): ids.add('credit')
    if re.search(r'ALL CREDIT/DEBIT|ALL DEBIT CARDS|DEBIT', e): ids.add('debit')
    for v in HDFC_VARIANTS:
        if v in e: ids.add(v.lower().replace(' ', '-')); e = e.replace(v, '')
    return ids or {'credit'}


HDFC_COBRANDED = {'tata-neu-infinity', 'tata-neu-plus', 'swiggy', 'marriott', 'irctc'}


def read_hdfc(ctx, cc, src):
    from cards import category
    pg = ctx.new_page(); deals = []; today = date.today().isoformat()
    try:
        pg.goto(src['url'], wait_until='domcontentloaded', timeout=60000)
        try: pg.wait_for_load_state('networkidle', timeout=15000)
        except Exception: pass
        n, same = 0, 0
        for _ in range(250):  # press "View More" until every offer is on the page
            items = pg.evaluate('() => document.querySelectorAll("h3").length')
            same = same + 1 if items == n else 0
            if same >= 3 or items > 2500: break
            n = items
            b = pg.get_by_role('button', name='View More').first
            try: b.scroll_into_view_if_needed(timeout=3000); b.click(timeout=4000)
            except Exception: same += 1
            pg.wait_for_timeout(1500)
        rows = pg.evaluate(HDFC_JS)
        log(f'   HDFC: {len(rows)} offers on the page')
        seen = set()
        for r in rows:
            off = re.sub(r'\s+', ' ', r['offer']).strip()
            if not off or not r['merchant'].strip() or re.search(r'^unlock exciting|^explore loan', off + ' ' + r['merchant'], re.I) \
                    or (r['merchant'], off) in seen: continue
            seen.add((r['merchant'], off))
            ds = dates_in(r['valid']); valid = ds[0].isoformat() if ds else ''
            if valid and valid < today: continue
            pcts = [int(x) for x in re.findall(r'(\d{1,2})\s?%', off)]
            for k in sorted(hdfc_cards(r['cards'])):
                deals.append({'card': f'in-hdfc-{k}', 'merchant': r['merchant'][:80], 'category': category(r['merchant'], off),
                              'discount': max(pcts) if pcts else 0, 'text': off[:200], 'cities': ['All'], 'cap': '',
                              'days': '', 'validTill': valid, 'url': r['url']})
    except Exception as e:
        log('   HDFC FAILED', str(e)[:150])
    finally:
        pg.close()
    log(f'== HDFC: {len(deals)} card offers')
    return deals


HDFC_NAMES = {'credit': 'HDFC Bank Credit Card', 'debit': 'HDFC Bank Debit Card'}


def read_textcards(ctx, cc, src):
    """Listing pages where each offer shows as: Brand / Offer / <marker button>."""
    from cards import category
    pg = ctx.new_page(); deals = []
    try:
        pg.goto(src['url'], wait_until='domcontentloaded', timeout=60000)
        try: pg.wait_for_load_state('networkidle', timeout=15000)
        except Exception: pass
        last = 0
        for _ in range(40):  # endless scroll / load more
            pg.mouse.wheel(0, 8000); pg.wait_for_timeout(1200)
            for lab in ('Load More', 'View More', 'Show More'):
                b = pg.get_by_text(lab, exact=True)
                if b.count():
                    try: b.first.click(timeout=2500); pg.wait_for_timeout(1500)
                    except Exception: pass
            n = pg.inner_text('body').count(src['marker'])
            if n == last: break
            last = n
        lines = [l.strip() for l in pg.inner_text('body').split('\n') if l.strip()]
        seen = set()
        for i, l in enumerate(lines):
            if l != src['marker'] or i < 2: continue
            name, off = lines[i - 2], lines[i - 1]
            if (name, off) in seen or len(name) > 60: continue
            seen.add((name, off))
            pcts = [int(x) for x in re.findall(r'(\d{1,2}(?:\.\d)?)\s?%', off) for x in [float(x)]]
            deals.append({'card': f'{cc.lower()}-{src["id"]}', 'merchant': name, 'category': category(name, off),
                          'discount': max(pcts) if pcts else 0, 'text': off[:200], 'cities': ['All'], 'cap': '', 'days': '',
                          'validTill': '', 'url': src['url']})
    except Exception as e:
        log(f'   {src["card"]} FAILED', str(e)[:150])
    finally:
        pg.close()
    log(f'== {src["card"]} ({cc}): {len(deals)} offers')
    return deals


VISA_TIERS = ['Classic', 'Gold', 'Platinum', 'Signature', 'Infinite']


def read_visa(ctx, cc, src):
    """Visa's offers page: offers for every bank's Visa card, split by card level."""
    from cards import category
    pg = ctx.new_page(); deals = []; today = date.today().isoformat()
    try:
        links = listing_links(pg, dict(src, more=src['more']))
        log(f'   Visa: {len(links)} offer pages')
        for u in links[:200]:
            pg.wait_for_timeout(500)
            try:
                title, _, _, _ = read_offer(pg, u, src)
                body = pg.inner_text('body')
            except Exception as e:
                log('     skip', u, str(e)[:60]); continue
            # this offer's own text only (the page also shows other offers)
            lines = [l.strip() for l in body.split('\n') if l.strip()]
            i = lines.index('offer header') + 1 if 'offer header' in lines else 0
            head = next((l for l in lines[i:i + 6] if len(l) >= 8 and l.lower() != title.lower()
                         and not re.search(r'terms and conditions|redeem|individuals|businesses', l, re.I)), '')
            det = body.split('Details', 1)[-1].split('Visa T&Cs', 1)[0]
            pl = next((l.strip() for l in det.split('\n') if re.search(r'\d{1,2}\s?%', l) and len(l.strip()) < 200), '')
            text = head if re.search(r'\d\s?%|off|free|cashback|discount', head, re.I) else (pl or head)
            pcts = [int(x) for x in re.findall(r'(\d{1,2})\s?%', text + ' ' + pl)]
            pct = max(pcts) if pcts else 0
            vm = re.search(r'Offer valid[^\n]*', det)
            ds = dates_in(vm.group(0)) if vm else []
            valid = max(ds).isoformat() if ds else ''
            # only offers you can use in this country
            m = re.search(r'Redeem(?:able)? in[:\s]+([^\n]+)', body, re.I)
            where = (m.group(1) if m else body[:3000])
            if 'india' not in where.lower() and 'all countries' not in where.lower(): continue
            if not title or not text or re.search(r'IndividualsBusinesses', text) or (valid and valid < today): continue
            tiers = [t for t in VISA_TIERS if re.search(r'\bVisa ' + t + r'\b|\b' + t + r'\b', body)] or VISA_TIERS
            for t in tiers:
                deals.append({'card': f'{cc.lower()}-visa-{t.lower()}', 'merchant': title, 'category': category(title, text),
                              'discount': pct if pct <= 90 else 0, 'text': text, 'cities': ['All'], 'cap': '', 'days': '',
                              'validTill': valid, 'url': u})
    except Exception as e:
        log('   Visa FAILED', str(e)[:150])
    finally:
        pg.close()
    log(f'== Visa ({cc}): {len(deals)} card offers')
    return deals


def read_source(ctx, cc, src):
    from cards import category
    if src.get('kind') == 'visa':
        return read_visa(ctx, cc, src)
    if src.get('kind') == 'hdfc':
        return read_hdfc(ctx, cc, src)
    if src.get('kind') == 'textcards':
        return read_textcards(ctx, cc, src)
    pg = ctx.new_page()
    deals = []
    try:
        links = listing_links(pg, src)
        log(f'   {src["card"]} ({cc}): {len(links)} offer pages')
        today = date.today().isoformat()
        blocked = 0
        for u in links[:30 if src.get('auto') else MAX_PER_SOURCE]:
            if blocked >= 3:
                log('     site is blocking, stop'); break
            pg.wait_for_timeout(src.get('wait', 600))
            try:
                title, text, pct, valid = read_offer(pg, u, src)
            except Exception as e:
                blocked += bool(re.search(r'blocked|CONNECTION_RESET|ERR_HTTP2|Timeout', str(e)))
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
            done = set()
            for src in SOURCES[cc] + auto_sources(cc):
                if src['id'] in done: continue  # second address of a bank that already worked
                cid = f'{cc.lower()}-{src["id"]}'
                got = read_source(ctx, cc, src)
                if not got:  # keep yesterday's offers of a page that failed today
                    got = [d for d in old.get('deals', []) if d.get('card') == cid or d.get('card', '').startswith(cid + '-')]
                if src.get('auto') and len(got) < 3:
                    continue  # page did not open or shows no real offers (yet)
                if got: done.add(src['id'])
                for c in dict.fromkeys(d['card'] for d in got):
                    k = c[len(cid) + 1:]
                    if src.get('kind') == 'visa':
                        name = f'Visa {k.title()} Card (any bank)'
                    else:
                        name = src['card'] if c == cid else HDFC_NAMES.get(k, 'HDFC ' + k.replace('-', ' ').title() + ' Credit Card')
                    card = {'id': c, 'bank': src['bank'], 'name': name, 'source': src['url']}
                    if src.get('kind') == 'hdfc' and k not in ('credit', 'debit') and k not in HDFC_COBRANDED:
                        card['also'] = [f'{cid}-credit']  # a premium card also gets every "all credit cards" offer
                    cards.append(card)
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
