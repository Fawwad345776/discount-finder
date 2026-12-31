"""One-off probe: read a bank's public deals widget the way a visitor sees it."""
import re
from playwright.sync_api import sync_playwright

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n=1500: re.sub(r'\s*\n\s*', ' | ', t)[:n]

def open_home(pg, u):
    pg.goto(u, wait_until='domcontentloaded', timeout=45000)
    try: pg.wait_for_load_state('networkidle', timeout=15000)
    except Exception: pass
    try: pg.locator('text=Karachi').first.click(timeout=5000); pg.wait_for_timeout(3000)
    except Exception: pass

def see_all(pg):
    for _ in range(40):
        b = pg.locator('text=See More')
        if not b.count(): break
        try: b.first.click(timeout=3000); pg.wait_for_timeout(1500)
        except Exception: break

with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    pg = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000}).new_page()
    # 1) other banks' widgets
    for b in ['mcb', 'ubl', 'alfalah', 'bankalfalah', 'faysal', 'askari', 'bop', 'js', 'scb', 'bankislami', 'soneri', 'nbp', 'habibmetro', 'silk', 'sc']:
        u = f'https://{b}-web.peekaboo.guru/'
        try:
            r = pg.goto(u, wait_until='domcontentloaded', timeout=25000)
            pg.wait_for_timeout(5000)
            print('BANK', b, r.status if r else '-', show(pg.inner_text('body'), 300), flush=True)
        except Exception as e:
            print('BANK', b, 'ERR', str(e)[:100], flush=True)
    # 2) Meezan: pick a card, expand, and look at city menu + a deal detail
    u = 'https://meezan-web.peekaboo.guru/'
    open_home(pg, u)
    pg.locator('text=Select Your Card').first.click(timeout=6000); pg.wait_for_timeout(2000)
    pg.locator('text=Platinum Visa Debit Card').first.click(timeout=6000); pg.wait_for_timeout(5000)
    see_all(pg)
    t = pg.inner_text('body')
    print('MEEZAN-PLAT', len(t), show(t, 4000), flush=True)
    pg.locator('text=Karachi, Pakistan').first.click(timeout=6000); pg.wait_for_timeout(2500)
    print('CITYMENU', show(pg.inner_text('body'), 1500), flush=True)
    pg.keyboard.press('Escape')
    open_home(pg, u)
    try:
        pg.locator('text=Esquires Coffee Pakistan').first.click(timeout=6000); pg.wait_for_timeout(5000)
        print('DETAIL', pg.url, show(pg.inner_text('body'), 2500), flush=True)
    except Exception as e: print('DETAIL ERR', str(e)[:150])
    # 3) HBL card picker
    open_home(pg, 'https://hbl-web.peekaboo.guru/')
    try:
        pg.locator('text=HBL Cards').first.click(timeout=6000); pg.wait_for_timeout(2500)
        print('HBL-PICKER', show(pg.inner_text('body'), 2500), flush=True)
    except Exception as e: print('HBL ERR', str(e)[:150])
    br.close()
