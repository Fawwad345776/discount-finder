"""Bank card discounts read from the banks' public deals pages (the Peekaboo-powered pages each bank
links to), exactly as a visitor sees them: open the page, pick a city, pick a card, read the list.
No keys or private APIs are used.

read_all() -> (cards, deals) in the same shape as cards.py writes.
Run alone for a test:  python scraper/card_widgets.py [bank] [maxCardsPerBank]
"""
import re, sys, time, json
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urljoin

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
log = lambda *a: print(*a, flush=True)

BANKS = [  # subdomain, bank name
    ('meezan', 'Meezan Bank'), ('hbl', 'HBL'), ('ubl', 'UBL'), ('mcb', 'MCB'),
    ('alfalah', 'Bank Alfalah'), ('askari', 'Askari Bank'), ('bop', 'Bank of Punjab'),
    ('allied', 'Allied Bank'), ('hbl-islamic', 'HBL Islamic'), ('faysalbank', 'Faysal Bank'), ('hmb', 'Habib Metro'),
    ('albaraka', 'Al Baraka Bank'), ('easypaisa', 'Easypaisa'), ('bahl', 'Bank AL Habib'),
]
# each bank's OWN deals page on its website (shown as the source link)
BANK_PAGE = {
    'meezan': 'https://www.meezanbank.com/', 'hbl': 'https://www.hbl.com/personal/cards/hbl-deals-and-discounts',
    'ubl': 'https://www.ubldigital.com/Loans/Cards-Products/Discount-Alliance', 'mcb': 'https://www.mcb.com.pk/personal/cards/deal-discounts',
    'alfalah': 'https://www.bankalfalah.com/conventional/discounts-privileges', 'askari': 'https://askaribank.com/',
    'bop': 'https://www.bop.com.pk/', 'allied': 'https://www.abl.com/latest-offers/', 'hbl-islamic': 'https://www.hbl.com/islamic',
    'faysalbank': 'https://www.faysalbank.com/', 'hmb': 'https://www.habibmetro.com/digital-banking/cards/visa-local-offers/',
    'albaraka': 'https://www.albaraka.com.pk/page/al-baraka-deals-and-discounts/', 'easypaisa': 'https://easypaisa.com.pk/',
    'bahl': 'https://www.bankalhabib.com/deals-and-discounts',
}
CITIES = ['Karachi', 'Lahore', 'Islamabad']
import os
if os.environ.get('CARD_CITIES'): CITIES = os.environ['CARD_CITIES'].split(',')
SKIP_LINE = re.compile(r'^(\d+(\.\d+)?|[a-z_]+|open now|closed|up to|card deals|.*\bbranch(es)?\b.*|.*\boffers?$|\d+%|'
                       r'see more|back|terms applied|new|trending|card deals?|\d+ card deals?|discount|offers? available)$', re.I)

slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def card_name(bank, n):
    """'Platinum Debit Card' -> 'Meezan Bank Platinum Debit Card'; keeps names that already say the bank."""
    words = [w for w in re.findall(r'[a-z]+', bank.lower()) if w not in ('bank', 'of', 'al')]
    return n if any(w in n.lower() for w in words) else f'{bank} {n}'


def settle(pg, ms=2500):
    try: pg.wait_for_load_state('networkidle', timeout=8000)
    except Exception: pass
    pg.wait_for_timeout(ms)


def open_city(pg, base, city):
    pg.goto(base, wait_until='domcontentloaded', timeout=45000)
    settle(pg, 3000)
    if pg.get_by_text('Search for your City').count():
        c = pg.get_by_text(city, exact=True).first
        c.wait_for(timeout=25000); c.click(timeout=8000)
    else:  # page remembered another city: open the city menu
        cur = pg.get_by_text(re.compile(r', Pakistan$')).first
        if city.lower() not in (cur.inner_text(timeout=5000) or '').lower():
            cur.click(timeout=5000); settle(pg, 1500)
            pg.get_by_text(city, exact=True).first.click(timeout=8000)
    settle(pg, 3000)


def picker(pg):
    pg.get_by_text('credit_cards', exact=True).first.locator('xpath=..').click(timeout=8000)
    pg.wait_for_timeout(1500)


def card_names(pg):
    picker(pg)
    names = pg.evaluate("""() => [...document.querySelectorAll('[role=option], mat-option, .ng-option, .p-dropdown-item')]
        .map(e => e.innerText.trim()).filter(Boolean)""")
    if not names:  # fall back to the text between "Search Cards" and the list
        t = pg.inner_text('body').split('Search Cards', 1)[-1]
        names = [l.strip() for l in t.split('\n') if re.search(r'card', l, re.I) and len(l) < 70][:40]
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    return [n for n in dict.fromkeys(names) if not re.search(r'^qr\b|scan to pay', n, re.I)]


def choose(pg, name):
    pg.reload(wait_until='domcontentloaded'); settle(pg, 2500)
    x = pg.get_by_text('close', exact=True)
    if x.count():  # clear the card chosen before
        try: x.first.click(timeout=3000); settle(pg, 1500)
        except Exception: pass
    try: picker(pg)
    except Exception as e: raise RuntimeError('picker: ' + str(e)[:80])
    opt = pg.locator('[role=option], mat-option, .ng-option, .p-dropdown-item').filter(has_text=name)
    (opt.first if opt.count() else pg.get_by_text(name, exact=True).last).click(timeout=8000)
    settle(pg, 3000)


def see_all(pg):
    for _ in range(60):
        b = pg.get_by_text('See More', exact=True)
        if not b.count(): break
        try: b.first.click(timeout=4000); pg.wait_for_timeout(1100)
        except Exception: break


def items(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('a[href*="/detail/"]')]
        .map(a => ({href: a.href, text: a.innerText}))""")


def parse_item(it):
    lines = [l.strip() for l in it['text'].split('\n') if l.strip()]
    pcts = [int(x) for x in re.findall(r'(\d{1,2})\s?%', it['text'])]
    name = next((l for l in lines if not SKIP_LINE.match(l) and len(l) < 80 and re.search(r'[^\W\d_]{2}', l)), '')  # a real name has letters ('--' = no rating)
    m = re.search(r'/detail/(\d+)/([^/?#]+)', it['href'])
    if not name and m: name = m.group(2).replace('-', ' ').title()
    upto = bool(re.search(r'up to', it['text'], re.I))
    return (m.group(1) if m else it['href']), name, (max(pcts) if pcts else 0), upto


HOSTS = {'alfalah': ('https://alfalah-web-deals.peekaboo.guru/', 'https://www.bankalfalah.com/')}  # page at another address
EXPIRY_FILE = Path(__file__).resolve().parent.parent / 'data' / 'live' / 'cards' / 'pk-expiry.json'
MONTHS = 'january february march april may june july august september october november december'.split()


def parse_expiry(text, today=None):
    """Detail page of one place -> {card name (lower): 'YYYY-MM-DD'} from its offers."""
    today = today or date.today()
    out, best = {}, ''
    for block in re.split(r'\n\s*\d{1,2}% off\s*\n', '\n' + text)[1:]:
        block = block.split('Terms Applied')[0]
        m = re.search(r'Expires\s+(?:on\s+)?([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d\d)', block)
        d = ''
        if m and m.group(1).lower() in MONTHS:
            d = date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2))).isoformat()
        else:
            r = re.search(r'Expires in\s+(\d+|a|an)\s+(day|week|month|year)s?', block, re.I)
            if r:
                n = 1 if r.group(1) in ('a', 'an') else int(r.group(1))
                d = (today + timedelta(days=n * {'day': 1, 'week': 7, 'month': 30, 'year': 365}[r.group(2).lower()])).isoformat()
        if not d: continue
        best = max(best, d)
        for l in block.split('\n'):
            l = l.strip()
            if re.search(r'card', l, re.I) and not re.search(r'more cards|expires|available', l, re.I):
                out[l.lower()] = d
    if best: out['*'] = best  # cards hidden behind "+ 2 More Cards"
    return out


def parse_branches(text):
    """'Branches' list on a place's page -> ['Dolmen Mall Clifton — Second Floor, Dolmen Mall, …', …]"""
    t = text.split('Terms Applied')[-1]
    if 'Branches' not in t: return []
    t = t.split('Branches', 1)[1]
    t = re.split(r'\n\s*(See All Branches|Socialize|Gallery|Consumer Reviews)\s*\n', t)[0]
    lines = [l.strip() for l in t.split('\n') if l.strip() and not re.match(r'^(open now|closed|opens? .*|closes? .*|[a-z_]+)$', l.strip(), re.I)]
    out = []
    for i in range(0, len(lines) - 1, 2):
        out.append(f'{lines[i]} — {lines[i + 1]}'[:160])
    return out[:12]


def parse_cap(text):
    """'Maximum discount cap is of Rs 6,000 per transaction.' -> 'Max discount PKR 6,000 per transaction'"""
    for l in text.split('\n'):
        if re.search(r'max(imum)?\.?\s*(discount|cap)|discount\s*capp?ing|capped at|cap of', l, re.I):
            m = re.search(r'(?:rs\.?|pkr)\s*([\d,]{3,})|([\d,]{3,})\s*(?:/-|rs|pkr)', l, re.I)
            if m:
                amt = m.group(1) or m.group(2)
                per = next((p for p in ('transaction', 'day', 'month', 'card', 'visit', 'bill') if 'per ' + p in l.lower()), '')
                return f'Max discount PKR {amt.strip(",")}' + (f' per {per}' if per else '')
    return ''


def read_bank(br, sub, bank, max_cards=99, t_end=None):
    from cards import category
    base, ref = HOSTS.get(sub, (f'https://{sub}-web.peekaboo.guru/', None))
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, extra_http_headers={'Referer': ref} if ref else None)
    cards, deals, hrefs = [], {}, {}
    try:
        for city in CITIES:
            pg = ctx.new_page()
            try:
                open_city(pg, base, city)
                names = card_names(pg)[:max_cards]
                log(f'   {bank} {city}: {len(names)} cards')
                for n in names:
                    cid = f'w-{sub}-{slug(n)}'
                    if not any(c['id'] == cid for c in cards):
                        cards.append({'id': cid, 'bank': bank, 'name': card_name(bank, n), 'source': BANK_PAGE.get(sub, '')})
                    try:
                        choose(pg, n); see_all(pg)
                    except Exception as e:
                        log('     card failed', n, str(e)[:100]); pg.close(); pg = ctx.new_page(); open_city(pg, base, city); continue
                    got = items(pg)
                    for it in got:
                        key, name, pct, upto = parse_item(it)
                        if not name or not pct: continue
                        hrefs.setdefault(key, it['href'].split('?')[0])
                        d = deals.setdefault((cid, key), {
                            'card': cid, 'merchant': name, 'category': category(name), 'discount': pct,
                            'text': f"{'Up to ' if upto else ''}{pct}% off with this card", 'cities': [],
                            'cap': '', 'days': '', 'validTill': '', 'url': BANK_PAGE.get(sub, '')})
                        if city not in d['cities']: d['cities'].append(city)
                    log(f'     {n}: {len(got)} places')
            except Exception as e:
                log(f'   {bank} {city} FAILED', str(e)[:150])
            finally:
                pg.close()
        expiry = add_expiry(ctx, sub, cards, deals, hrefs, t_end)
    finally:
        ctx.close()
    return cards, merge_same(deals.values()), expiry


def merge_same(deals):
    """One shop is often listed more than once; show it once per card, with all its cities."""
    out = {}
    for d in deals:
        k = (d['card'], re.sub(r'[^a-z0-9]', '', d['merchant'].lower()))
        if k in out:
            o = out[k]
            o['cities'] += [c for c in d['cities'] if c not in o['cities']]
            if d['discount'] > o['discount']: o.update(discount=d['discount'], text=d['text'])
            o['validTill'] = max(o['validTill'], d['validTill'])
        else:
            out[k] = dict(d, cities=list(d['cities']))
    return list(out.values())


def add_expiry(ctx, sub, cards, deals, hrefs, t_end):
    """Valid-till dates come from each place's own page. Pages are opened a few hundred a day and remembered,
    so after a few days every deal has its date; a place is checked again after 7 days."""
    try: cache = json.loads(EXPIRY_FILE.read_text())
    except Exception: cache = {}
    today = date.today().isoformat(); new = {}
    old = lambda k: (cache.get(k) or {}).get('t', '') < (date.today() - timedelta(days=7)).isoformat() or 'c' not in (cache.get(k) or {})
    todo = [k for k in hrefs if old(f'{sub}:{k}')]
    log(f'   expiry: {len(hrefs) - len(todo)} places known, {len(todo)} to check')
    pg = ctx.new_page()
    for k in todo:
        if (t_end and time.time() > t_end) or len(new) >= 600: break
        try:
            pg.goto(hrefs[k], wait_until='domcontentloaded', timeout=30000)
            pg.get_by_text('Terms Applied').first.wait_for(timeout=12000)
            body = pg.inner_text('body')
            cap = ''
            try:  # the offer's terms say the most you can save
                pg.get_by_text('Terms Applied').first.click(timeout=4000); pg.wait_for_timeout(1800)
                cap = parse_cap(pg.inner_text('body'))
            except Exception:
                pass
            new[f'{sub}:{k}'] = {'t': today, 'e': parse_expiry(body), 'b': parse_branches(body), 'c': cap}
        except Exception:
            new[f'{sub}:{k}'] = {'t': today, 'e': {}}
    pg.close()
    log(f'   expiry: checked {len(new)} places')
    cache.update(new)
    names = {c['id']: c['name'].lower() for c in cards}
    for (cid, key), d in deals.items():
        e = (cache.get(f'{sub}:{key}') or {}).get('e') or {}
        n = names.get(cid, '')
        d['place'] = f'{sub}:{key}'
        d['cap'] = (cache.get(f'{sub}:{key}') or {}).get('c', '') or d.get('cap', '')
        d['validTill'] = next((v for c, v in e.items() if c != '*' and (c in n or n.endswith(c))), e.get('*', ''))
    return new


def bank_name(sub):
    for b, n in BANKS:
        if b == sub: return n
    try:
        from card_banks import CANDIDATES
        return dict(CANDIDATES).get(sub, sub.title())
    except Exception:
        return sub.title()


def read_all(only=None, max_cards=99, budget_min=80):
    from playwright.sync_api import sync_playwright
    t0, cards, deals, ok, expiry = time.time(), [], [], [], {}
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--no-sandbox'])
        todo = [(only, bank_name(only))] if only else BANKS
        for sub, bank in todo:
            if time.time() - t0 > budget_min * 60:
                log('   time budget used, skipping', bank); continue
            c, d, e = read_bank(br, sub, bank, max_cards, t_end=t0 + budget_min * 60)
            log(f'== {bank}: {len(c)} cards, {len(d)} discounts, {sum(1 for x in d if x["validTill"])} with valid-till')
            expiry.update(e)
            if d:
                cards += c; deals += d; ok.append(sub)
        br.close()
    return cards, deals, ok, expiry


if __name__ == '__main__':
    # python scraper/card_widgets.py <bank|all> [maxCards] [out.json]
    import json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    c, d, ok, ex = read_all(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != 'all' else None,
                        int(sys.argv[2]) if len(sys.argv) > 2 else 99)
    if len(sys.argv) > 3 and d:
        open(sys.argv[3], 'w').write(json.dumps({'ok': ok, 'cards': c, 'deals': d, 'expiry': ex}, ensure_ascii=False))
    for x in d[:5]: log('  ', x)
