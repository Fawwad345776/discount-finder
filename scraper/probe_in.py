import re
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, locale='en-IN')
    pg = ctx.new_page()
    for u in ['https://www.hdfc.bank.in/ps/offers/all', 'https://specials.priceless.com/en-ap/', 'https://www.visa.co.in/en_IN/visa-offers-and-perks/']:
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=60000)
            try: pg.wait_for_load_state('networkidle', timeout=15000)
            except Exception: pass
            pg.wait_for_timeout(3000)
            t = pg.inner_text('body')
            print('U', u, '->', pg.url, len(t)); print('  T', show(t, 2500))
            hs = pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
            print('  L', [h for h in dict.fromkeys(hs) if re.search(r'offer', h, re.I)][:40])
            print('  BTN', pg.evaluate("()=>[...document.querySelectorAll('button')].map(b=>b.innerText.trim()).filter(Boolean).slice(0,40)"))
            el = pg.get_by_text('Valid till', exact=False).first
            if el.count():
                print('  CARDHTML', el.evaluate("e=>{let x=e;for(let i=0;i<6&&x.parentElement;i++)x=x.parentElement;return x.outerHTML.slice(0,2500)}"))
        except Exception as e: print('U ERR', u, str(e)[:120])
    br.close()
