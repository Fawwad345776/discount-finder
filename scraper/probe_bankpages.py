import re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
H = {'meezan': 'https://www.meezanbank.com/', 'hbl': 'https://www.hbl.com/', 'ubl': 'https://www.ubldigital.com/', 'mcb': 'https://www.mcb.com.pk/',
     'alfalah': 'https://www.bankalfalah.com/', 'askari': 'https://askaribank.com/', 'bop': 'https://www.bop.com.pk/', 'allied': 'https://www.abl.com/',
     'hbl-islamic': 'https://www.hbl.com/islamic', 'faysalbank': 'https://www.faysalbank.com/', 'hmb': 'https://www.habibmetro.com/',
     'albaraka': 'https://www.albaraka.com.pk/', 'easypaisa': 'https://easypaisa.com.pk/', 'bahl': 'https://www.bankalhabib.com/'}
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2000})
    for k, u in H.items():
        pg = ctx.new_page()
        try:
            r = pg.goto(u, wait_until='domcontentloaded', timeout=35000); pg.wait_for_timeout(4000)
            host = urlparse(pg.url).netloc.replace('www.', '')
            hs = pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>[x.href,x.innerText.trim().slice(0,40)])')
            c = [f'{h} [{t}]' for h, t in hs if host in h and re.search(r'discount|deal|offer|privilege|promotion|peekaboo', h + t, re.I)]
            print('B', k, r.status if r else '-', pg.url); [print('   ', x) for x in list(dict.fromkeys(c))[:8]]
            ifr = [f.url for f in pg.frames if 'peekaboo' in f.url]
            if ifr: print('    IFRAME', ifr[:2])
        except Exception as e: print('B', k, 'ERR', str(e)[:80])
        finally: pg.close()
    br.close()
