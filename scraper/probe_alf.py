import re, sys
sys.path.insert(0, 'scraper')
import card_widgets as w
from playwright.sync_api import sync_playwright
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=w.UA, viewport={'width': 1280, 'height': 2200})
    pg = ctx.new_page()
    try:
        w.open_city(pg, 'https://alfalah-web-deals.peekaboo.guru/', 'Karachi')
        print('A1', show(pg.inner_text('body'), 800))
        names = w.card_names(pg); print('ACARDS', names[:20])
        if names:
            w.choose(pg, names[0]); w.see_all(pg); it = w.items(pg); print('AITEMS', len(it), [w.parse_item(x) for x in it[:4]])
    except Exception as e: print('AERR', str(e)[:200])
    for u in ['https://meezan-web.peekaboo.guru/karachi/detail/9946/esquires-coffee-pakistan', 'https://ubl-web.peekaboo.guru/karachi/detail/9946/esquires-coffee-pakistan']:
        pg = ctx.new_page()
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=45000); pg.wait_for_timeout(9000)
            print('D', u, show(pg.inner_text('body'), 2500))
        except Exception as e: print('DERR', str(e)[:100])
    br.close()
