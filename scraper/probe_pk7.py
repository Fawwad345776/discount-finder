import re
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
U = ['https://www.bankalfalah.com/discount-category/karachi', 'https://soneribank.com/discounts-offers', 'https://soneribank.com/deals-and-discounts',
     'https://www.mcbislamicbank.com/personal/digital-banking/debit-cards/discount-hub/', 'https://www.mcbislamicbank.com/discounts/',
     'https://bankislami.com.pk/discounts/', 'https://bankislami.com.pk/debit-card-discounts/', 'https://jsbl.com/personal/debit-card/', 'https://jsbl.com/discounts/',
     'https://www.sc.com/pk/promotions/', 'https://www.sc.com/pk/the-good-life/']
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200})
    for u in U:
        pg = ctx.new_page()
        try:
            r = pg.goto(u, wait_until='domcontentloaded', timeout=40000)
            try: pg.wait_for_load_state('networkidle', timeout=12000)
            except Exception: pass
            pg.wait_for_timeout(2500)
            t = pg.inner_text('body'); hs = list(dict.fromkeys(pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')))
            print('U', r.status if r else '-', u, '->', pg.url, len(t), 'pct', len(re.findall(r'\d\s?%', t)))
            print('  T', show(t[:3000], 1800))
            print('  PDF', [h for h in hs if '.pdf' in h.lower()][:12])
            print('  L', [h for h in hs if re.search(r'discount|deal|offer|hub|newsletter', h, re.I)][:20], flush=True)
        except Exception as e: print('U ERR', u, str(e)[:100])
        finally: pg.close()
    br.close()
