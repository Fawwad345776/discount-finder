import re, collections
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def go(pg, u, w=3500):
    pg.goto(u, wait_until='domcontentloaded', timeout=45000); pg.wait_for_timeout(w)
    return pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    pg = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000}).new_page()
    B = 'https://takhfif-pk.vercel.app'
    hosts = collections.defaultdict(set)   # bank-site host -> examples
    places, cards = set(), set()
    for u in [B + '/rankings', B + '/deals', B + '/find-card', B + '/']:
        try:
            for h in go(pg, u):
                if '/place/' in h: places.add(h)
                if '/card/' in h: cards.add(h)
        except Exception as e: print('ERR', u)
    print('CARDS', len(cards), sorted({re.sub(r'/[^/]+$', '', c) for c in cards}))
    # one card page per bank -> its places -> source host
    per_bank = {}
    for c in sorted(cards):
        b = c.split('/card/')[1].split('/')[0]
        per_bank.setdefault(b, c)
    for b, c in per_bank.items():
        try:
            pl = [h for h in go(pg, c) if '/place/' in h][:3]
            for u in pl:
                for h in go(pg, u, 2500):
                    d = urlparse(h).netloc
                    if re.search(r'peekaboo|bank|bl\.com|hbl|ubl|mcb|meezan|jsbl|faysal|sc\.com|dib|soneri|metro|alfalah|askari|abl|islami|baraka|easypaisa|jazzcash', d):
                        hosts[d].add(b)
        except Exception as e: print('ERR', b, str(e)[:80])
    for d, s in sorted(hosts.items()): print('HOST', d, sorted(s))
    br.close()
