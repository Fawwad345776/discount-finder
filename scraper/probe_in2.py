import re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
U = ['https://idfcfirstrewards.poshvine.com/', 'https://offers.aubank.in/', 'https://www.indusmoments.com/', 'https://grabdeals.axisbank.com/allcategories',
     'https://www.iob.bank.in/en/offer-zone', 'https://www.bandhan.bank.in/special-offers', 'https://www.idfcfirst.bank.in/credit-card-offer',
     'https://www.yes.bank.in/offers', 'https://www.federalbank.co.in/offers', 'https://www.rblbank.com/offers', 'https://www.sc.com/in/offers/', 'https://www.au.bank.in/offers']
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, locale='en-IN')
    for u in U:
        pg = ctx.new_page()
        try:
            r = pg.goto(u, wait_until='domcontentloaded', timeout=40000)
            try: pg.wait_for_load_state('networkidle', timeout=12000)
            except Exception: pass
            for _ in range(4): pg.mouse.wheel(0, 5000); pg.wait_for_timeout(700)
            t = pg.inner_text('body')
            hs = pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
            host = urlparse(pg.url).netloc
            det = sorted({h.split('#')[0] for h in hs if urlparse(h).netloc == host and re.search(r'offer|deal|merchant|brand', h, re.I)})
            print(f'R {r.status if r else "-"} pct={len(re.findall(r"\d\s?%", t))} len={len(t)} det={len(det)} {u} -> {pg.url}')
            print('  T', show(t, 700)); print('  L', det[:12], flush=True)
        except Exception as e: print('R ERR', u, str(e)[:90])
        finally: pg.close()
    br.close()
