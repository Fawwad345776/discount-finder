"""One-off probe: what does a bank's public deals widget SHOW a visitor (city -> card picker -> places)?
Reads only the visible page, like a person browsing."""
import re
from playwright.sync_api import sync_playwright

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t: re.sub(r'\s*\n\s*', ' | ', t)[:2500]
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    pg = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000}).new_page()
    for u in ['https://meezan-web.peekaboo.guru/', 'https://hbl-web.peekaboo.guru/']:
        print('\n######', u, flush=True)
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=45000)
            try: pg.wait_for_load_state('networkidle', timeout=15000)
            except Exception: pass
            try: pg.locator('text=Karachi').first.click(timeout=5000); pg.wait_for_timeout(4000); print('  city chosen')
            except Exception as e: print('  no city click', str(e)[:80])
            print('  HOME', show(pg.inner_text('body')))
            # open the card picker
            pg.locator('text=Select Your Card').first.click(timeout=6000); pg.wait_for_timeout(2500)
            print('  PICKER', show(pg.inner_text('body')))
            html = pg.content()
            print('  PICKER-HTML-SNIP', re.sub(r'\s+', ' ', html[html.find('Select Your Card') - 200: html.find('Select Your Card') + 2500])[:2700])
        except Exception as e:
            print('  ERROR', str(e)[:300])
    br.close()
