import re, sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
U = ['https://lifestyle.emiratesnbd.com/en/deals', 'https://www.alrajhibank.com.sa/en/Personal/Discounts', 'https://www.alrajhibank.com.sa/en/personal/offers',
     'https://www.cimb.com.my/en/personal/cimb-deals.html', 'https://www.sbicard.com/en/personal/offers.page',
     'https://www.kotak.bank.in/en/personal-banking/cards/credit-cards/credit-card-offers.html', 'https://www.mashreq.com/en/uae/neo/offers/', 'https://www.rakbank.ae/en/cards/card-offers']
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, locale='en-US')
    for u in U:
        pg = ctx.new_page()
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=45000)
            try: pg.wait_for_load_state('networkidle', timeout=12000)
            except Exception: pass
            for _ in range(5): pg.mouse.wheel(0, 5000); pg.wait_for_timeout(700)
            hs = pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
            clickable = pg.evaluate("()=>[...document.querySelectorAll('[onclick],[data-href],[data-url],[routerlink]')].slice(0,5).map(e=>e.outerHTML.slice(0,200))")
            host = urlparse(pg.url).netloc.split('.', 1)[-1]
            same = sorted({h.split('#')[0] for h in hs if host in urlparse(h).netloc})
            print('P', u, '->', pg.url, 'links', len(same))
            for h in same[:70]: print('  ', h)
            print('  CLICK', clickable)
            print('  TXT', re.sub(r'\s*\n\s*', ' | ', pg.inner_text('body'))[:900])
        except Exception as e: print('P ERR', u, str(e)[:100])
        finally: pg.close()
    br.close()
