"""Pakistani banks whose deals are on their OWN website (not a deals widget): read daily.
Writes a part file in the same shape as card_widgets.py, merged by cards.py.
    python scraper/card_pk_sites.py out.json
"""
import json, re, sys
from datetime import date

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
log = lambda *a: print(*a, flush=True)
MONTHS = 'january february march april may june july august september october november december'.split()
CITIES = ['Karachi', 'Lahore', 'Islamabad', 'Rawalpindi', 'Faisalabad', 'Multan', 'Peshawar', 'Quetta', 'Hyderabad', 'Sialkot', 'Gujranwala']


def cap_of(t):
    m = re.search(r'(?:capping|cap|max(?:imum)?\s*discount)[:\s-]*(?:of\s*)?(?:rs\.?|pkr)?\s*([\d,]{3,})', t, re.I)
    return f'Max discount PKR {m.group(1).strip(",")}' if m else ''


def cities_of(t):
    if re.search(r'nationwide|all over pakistan|all cities', t, re.I): return ['All']
    c = [x for x in CITIES if x.lower() in t.lower()]
    return c or ['All']


def bankislami(ctx):
    from cards import category
    names = {'Titanium': 'BankIslami Titanium Debit Mastercard', 'Classic': 'BankIslami Classic Debit Mastercard', 'PayPak': 'BankIslami PayPak Debit Card'}
    cats = {'Eateries', 'Education', 'Food & Dining', 'Healthcare', 'International Offers', 'Language Center', 'Lifestyle', 'Other Offers', 'Sports'}
    deals, today = [], date.today().isoformat()
    pg = ctx.new_page()
    for n in range(1, 30):
        url = 'https://bankislami.com.pk/deals/' + (f'page/{n}/' if n > 1 else '')
        try:
            r = pg.goto(url, wait_until='domcontentloaded', timeout=40000)
            if r and r.status == 404: break
            pg.wait_for_timeout(1500)
        except Exception as e:
            log('   BankIslami page failed', n, str(e)[:80]); break
        t = pg.inner_text('body').split('Search', 1)[-1]
        lines = [l.strip() for l in t.split('\n') if l.strip()]
        start, got = 0, 0
        for i, l in enumerate(lines):
            if l != 'Available On' or i + 1 >= len(lines): continue
            block = lines[start:i]; start = i + 2
            while block and block[0] not in cats: block = block[1:]
            if len(block) < 3: continue
            cat, merchant, rest = block[0], block[1], block[2:]
            valid = ''
            if 'VALID TILL' in rest:
                k = rest.index('VALID TILL')
                m = re.match(r'([A-Za-z]+)\s+(\d{1,2}),\s*(20\d\d)', rest[k + 1] if k + 1 < len(rest) else '')
                if m and m.group(1).lower() in MONTHS:
                    valid = date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2))).isoformat()
                rest = rest[:k]
            if valid and valid < today: continue
            text = ' '.join(rest)[:220]
            pcts = [int(x) for x in re.findall(r'(\d{1,2})\s?%', text)]
            for c in [w for w in names if w in lines[i + 1]]:
                deals.append({'card': f'w-bankislami-{c.lower()}', 'merchant': merchant[:80], 'category': category(merchant + ' ' + cat, text),
                              'discount': max(pcts) if pcts else 0, 'text': text, 'cities': cities_of(text), 'cap': cap_of(text),
                              'days': '', 'validTill': valid, 'url': 'https://bankislami.com.pk/deals/'})
            got += 1
        log(f'   BankIslami page {n}: {got} deals')
        if not got: break
    pg.close()
    cards = [{'id': f'w-bankislami-{k.lower()}', 'bank': 'BankIslami', 'name': v, 'source': 'https://bankislami.com.pk/deals/'}
             for k, v in names.items() if any(d['card'] == f'w-bankislami-{k.lower()}' for d in deals)]
    return cards, deals


def alfalah_probe(ctx):
    pg = ctx.new_page()
    try:
        pg.goto('https://www.bankalfalah.com/conventional/discounts-privileges/', wait_until='domcontentloaded', timeout=45000)
        for _ in range(6): pg.wait_for_timeout(3000); pg.mouse.wheel(0, 3000)
        t = pg.inner_text('body'); log('   Alfalah page text', len(t), re.sub(r'\s*\n\s*', ' | ', t)[:1500])
    except Exception as e: log('   Alfalah failed', str(e)[:100])
    pg.close()


if __name__ == '__main__':
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from playwright.sync_api import sync_playwright
    cards, deals, ok = [], [], []
    with sync_playwright() as p:
        br = p.chromium.launch(args=['--no-sandbox'])
        ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200})
        for name, fn in [('bankislami', bankislami)]:
            try:
                c, d = fn(ctx)
                log(f'== {name}: {len(c)} cards, {len(d)} discounts')
                if d: cards += c; deals += d; ok.append(name)
            except Exception as e:
                log(f'== {name} FAILED', str(e)[:150])
        alfalah_probe(ctx)
        br.close()
    for x in deals[:6]: log('  ', x)
    if len(sys.argv) > 1 and deals:
        open(sys.argv[1], 'w').write(json.dumps({'ok': ok, 'cards': cards, 'deals': deals}, ensure_ascii=False))
