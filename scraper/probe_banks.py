"""One-off probe #6: Bank AL Habib's own discount listing pages + sitemap."""
import re
from collections import Counter
import requests
from playwright.sync_api import sync_playwright

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
for sm in ['https://www.bankalhabib.com/sitemap.xml', 'https://www.bankalhabib.com/sitemap']:
    try:
        r = requests.get(sm, timeout=30, headers={'User-Agent': UA})
        urls = re.findall(r'https?://[^\s<"]+', r.text)
        disc = [u for u in urls if 'discount' in u]
        print('SITEMAP', sm, r.status_code, len(r.text), 'urls', len(urls), 'discount urls', len(disc))
        print('  prefixes', Counter(u.split('/')[3] for u in disc if u.count('/') >= 4).most_common(20))
        for u in disc[:10]: print('  ', u)
    except Exception as e:
        print('SITEMAP ERR', sm, e)
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    pg = br.new_context(user_agent=UA).new_page()
    for u in ['https://www.bankalhabib.com/platinum-discounts', 'https://www.bankalhabib.com/deals-and-discounts']:
        print('\n######', u)
        try:
            r = pg.goto(u, wait_until='domcontentloaded', timeout=40000)
            try: pg.wait_for_load_state('networkidle', timeout=12000)
            except Exception: pass
            for _ in range(6):
                pg.mouse.wheel(0, 3000); pg.wait_for_timeout(700)
            links = pg.eval_on_selector_all('a', "els=>els.map(a=>[a.innerText.trim().slice(0,50),a.href])")
            dl = [l for l in links if re.search(r'/discounts?-[a-z-]+/', l[1])]
            print('  STATUS', r.status if r else None, 'links', len(links), 'merchant links', len(dl))
            print('  card-type prefixes', Counter(l[1].split('/')[3] for l in dl).most_common(15))
            for l in dl[:15]: print('   ', l[0], '|', l[1])
            other = sorted({l[1] for l in links if 'discount' in l[1]})
            for o in other[:30]: print('   D', o)
            print('  TEXT', re.sub(r'\s+', ' ', pg.inner_text('body'))[:1200])
        except Exception as e:
            print('  ERROR', e)
    br.close()
