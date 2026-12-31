"""One-off: find which bank pages hold card discounts (via Takhfif's source links) + test Alfalah pages."""
import re, collections
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    pg = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000}).new_page()
    seen, pages = set(), ['https://takhfif-pk.vercel.app/']
    links = collections.defaultdict(set)
    i = 0
    while pages and i < 40:
        u = pages.pop(0); i += 1
        if u in seen: continue
        seen.add(u)
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=40000); pg.wait_for_timeout(3500)
        except Exception as e:
            print('ERR', u, str(e)[:80]); continue
        if i <= 2: print('PAGE', u, show(pg.inner_text('body'), 1500))
        for h in pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)'):
            d = urlparse(h).netloc
            if 'takhfif' in d:
                if h.split('#')[0] not in seen and len(pages) < 200 and re.search(r'/(bank|banks|city|deal|deals)s?/', h): pages.append(h.split('#')[0])
            elif d and not re.search(r'vercel|github|twitter|x\.com|facebook|instagram|linkedin|google', d):
                links[d].add(h)
    print('VISITED', i)
    for d, s in sorted(links.items(), key=lambda x: -len(x[1])):
        print('SRC', d, len(s), ' || '.join(sorted(s)[:6]))
    for u in ['https://www.bankalfalah.com/discount-category/karachi', 'https://www.bankalfalah.com/discount']:
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=45000); pg.wait_for_timeout(5000)
            t = pg.inner_text('body')
            print('ALFALAH', u, len(t), show(t, 2500))
            print('ALFALAH-LINKS', [h for h in pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)') if re.search(r'discount|page/', h)][:40])
        except Exception as e: print('ALFALAH ERR', u, str(e)[:100])
    br.close()
