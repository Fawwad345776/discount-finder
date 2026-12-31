"""One-off probe #2: how do the deals load (Peekaboo widget API, Alfalah, UBL)?"""
from playwright.sync_api import sync_playwright

PAGES = [
    ('HBL', 'https://www.hbl.com/personal/cards/hbl-deals-and-discounts'),
    ('Alfalah', 'https://www.bankalfalah.com/conventional/discounts-privileges/'),
    ('UBL', 'https://www.ubldigital.com/discounts'),
    ('UBL2', 'https://www.ubldigital.com/Loans/Cards-Products/Discount-Alliance'),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000})
    for bank, u in PAGES:
        print('\n######', bank, u, flush=True)
        seen = []

        def on_req(r):
            if r.resource_type in ('xhr', 'fetch') or 'peekaboo' in r.url:
                seen.append(r)

        pg = ctx.new_page()
        pg.on('request', on_req)
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=45000)
            try: pg.wait_for_load_state('networkidle', timeout=15000)
            except Exception: pass
            for _ in range(5):
                pg.mouse.wheel(0, 2500); pg.wait_for_timeout(800)
            # try clicking a city / first deal tile so the widget loads deals
            for sel in ['text=Karachi', '[class*=city] >> nth=0', '[class*=deal] >> nth=0', '[class*=card] >> nth=0']:
                try:
                    pg.locator(sel).first.click(timeout=3000); pg.wait_for_timeout(4000)
                    print('  clicked', sel)
                    break
                except Exception:
                    pass
            for fr in pg.frames:
                if fr != pg.main_frame:
                    print('  FRAME', fr.url[:200])
            txt = pg.inner_text('body')
            print('  TEXTLEN', len(txt))
            print('  TEXT', txt[:3000].replace('\n', ' | '))
        except Exception as e:
            print('  ERROR', str(e)[:300])
        for r in seen[:60]:
            try:
                resp = r.response()
                body = resp.text() if resp else ''
            except Exception:
                body = ''
            print('  REQ', r.method, r.url[:220])
            if r.post_data:
                print('    POST', r.post_data[:600])
            if body:
                print('    RESP', len(body), body[:900].replace('\n', ' '))
        pg.close()
    br.close()
