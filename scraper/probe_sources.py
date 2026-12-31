import re, collections
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
def go(pg, u, w=4000):
    pg.goto(u, wait_until='domcontentloaded', timeout=45000); pg.wait_for_timeout(w)
    return pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    pg = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000}).new_page()
    hs = go(pg, 'https://takhfif-pk.vercel.app/')
    pat = collections.Counter(re.sub(r'/[^/]+$', '/*', h) for h in hs)
    print('TK-PATTERNS', pat.most_common(25))
    place = [h for h in hs if re.search(r'/(place|places|venue|merchant)/', h)][:2]
    for u in place:
        ex = go(pg, u)
        print('TK-PLACE', u, show(pg.inner_text('body'), 1500))
        print('TK-EXT', [h for h in ex if 'takhfif' not in h][:30])
    for u in ['https://takhfif-pk.vercel.app/sitemap.xml', 'https://takhfif-pk.vercel.app/robots.txt']:
        try: go(pg, u, 1000); print('TK-FILE', u, show(pg.inner_text('body'), 1200))
        except Exception as e: print('TK-FILE ERR', u)
    for u in ['https://www.bankalfalah.com/conventional/discounts-privileges/', 'https://www.bankalfalah.com/islamic/discounts-privileges']:
        try:
            hs = go(pg, u, 6000); t = pg.inner_text('body')
            print('ALF', u, len(t), show(t, 2000))
            print('ALF-LINKS', sorted({h for h in hs if re.search(r'discount|deal|\.pdf', h, re.I)})[:50])
        except Exception as e: print('ALF ERR', u, str(e)[:100])
    br.close()
