"""One-off probe #3: Peekaboo Guru deal widgets used by Pakistani banks. What API calls give the deals?"""
from playwright.sync_api import sync_playwright

WIDGETS = ['https://hbl-web.peekaboo.guru/', 'https://alfalah-web-deals.peekaboo.guru/', 'https://ubl-web.peekaboo.guru/',
           'https://mcb-web.peekaboo.guru/', 'https://meezan-web.peekaboo.guru/']
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200})
    for u in WIDGETS:
        print('\n######', u, flush=True)
        seen = []
        pg = ctx.new_page()
        pg.on('request', lambda r: seen.append(r) if 'secure-sdk' in r.url or (r.resource_type in ('xhr', 'fetch') and 'peekaboo' in r.url) else None)
        try:
            resp = pg.goto(u, wait_until='domcontentloaded', timeout=45000)
            print('  STATUS', resp.status if resp else None)
            try: pg.wait_for_load_state('networkidle', timeout=15000)
            except Exception: pass
            for step in ['text=Karachi', 'text=Food', 'text=Restaurants', 'text=Dining']:
                try:
                    pg.locator(step).first.click(timeout=4000); pg.wait_for_timeout(5000); print('  clicked', step)
                except Exception:
                    pass
            for _ in range(4):
                pg.mouse.wheel(0, 2500); pg.wait_for_timeout(1200)
            txt = pg.inner_text('body')
            print('  TEXTLEN', len(txt))
            print('  TEXT', txt[:2500].replace('\n', ' | '))
        except Exception as e:
            print('  ERROR', str(e)[:300])
        for r in seen[:40]:
            try:
                rs = r.response(); body = rs.text() if rs else ''
            except Exception:
                body = ''
            hdr = {k: v for k, v in r.headers.items() if k.lower() not in ('user-agent', 'accept', 'accept-language', 'sec-ch-ua', 'sec-ch-ua-mobile', 'sec-ch-ua-platform', 'referer')}
            print('  REQ', r.method, r.url[:200])
            print('    HDR', str(hdr)[:500])
            if r.post_data:
                print('    POST', r.post_data[:700])
            print('    RESP', len(body), body[:1800].replace('\n', ' '))
        pg.close()
    br.close()
