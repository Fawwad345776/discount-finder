import re
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, geolocation={'latitude': 24.86, 'longitude': 67.0}, permissions=['geolocation'])
    pg = ctx.new_page()
    pg.goto('https://alfalah-web.peekaboo.guru/', wait_until='domcontentloaded', timeout=45000); pg.wait_for_timeout(12000)
    print('W1', show(pg.inner_text('body'), 1200))
    try:
        box = pg.get_by_placeholder(re.compile('city', re.I)).first
        box.fill('Karachi'); pg.wait_for_timeout(5000); print('W2', show(pg.inner_text('body'), 1200))
        pg.get_by_text('Karachi', exact=True).first.click(timeout=8000); pg.wait_for_timeout(8000)
        print('W3', show(pg.inner_text('body'), 1500))
    except Exception as e: print('WERR', str(e)[:200])
    pg2 = ctx.new_page()
    for u in ['https://www.bankalfalah.com/conventional/discounts-privileges']:
        pg2.goto(u, wait_until='domcontentloaded', timeout=45000)
        try: pg2.wait_for_load_state('networkidle', timeout=15000)
        except Exception: pass
        pg2.wait_for_timeout(4000)
        print('S1', show(pg2.inner_text('body'), 2500))
        print('SL', [h for h in dict.fromkeys(pg2.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')) if re.search(r'discount|deal|offer|\.pdf', h, re.I)][:40])
        print('SF', [f.url for f in pg2.frames][:6])
    br.close()
