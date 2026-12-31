"""One-off probe #5: banks' OWN public discount pages (no third-party widget). What text/links do they give?"""
import re
from playwright.sync_api import sync_playwright

PAGES = [
    ('BAHL list', 'https://www.bankalhabib.com/discounts-platinum'),
    ('BAHL list2', 'https://www.bankalhabib.com/discounts'),
    ('BAHL merchant', 'https://www.bankalhabib.com/discounts-platinum/ginsoy'),
    ('HBL Konnect', 'https://www.hbl.com/personal/konnect/konnect-account/konnect-debit-card-package'),
    ('Alfalah wp', 'https://www.bankalfalah.com/discounts/'),
    ('Askari', 'https://askaribank.com/discounts/'),
    ('Faysal', 'https://www.faysalbank.com/en/discounts/'),
    ('JS Bank', 'https://jsbl.com/discounts/'),
    ('BankIslami', 'https://bankislami.com.pk/discounts/'),
]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA)
    for name, u in PAGES:
        print('\n######', name, u, flush=True)
        pg = ctx.new_page()
        try:
            r = pg.goto(u, wait_until='domcontentloaded', timeout=40000)
            try: pg.wait_for_load_state('networkidle', timeout=12000)
            except Exception: pass
            for _ in range(3):
                pg.mouse.wheel(0, 3000); pg.wait_for_timeout(800)
            txt = pg.inner_text('body')
            frames = [f.url for f in pg.frames if f != pg.main_frame and f.url.startswith('http')]
            links = pg.eval_on_selector_all('a', "els=>els.map(a=>[a.innerText.trim().slice(0,50),a.href]).filter(x=>/discount|deal|alliance|offer|\\.pdf/i.test(x[1]))")
            pdfs = sorted({l[1] for l in links if l[1].lower().endswith('.pdf')})
            print('  STATUS', r.status if r else None, 'FINAL', pg.url, 'TEXTLEN', len(txt), 'FRAMES', frames[:5])
            print('  PCT LINES', len([l for l in txt.split('\n') if '%' in l]))
            for l in [l for l in txt.split('\n') if '%' in l][:15]:
                print('   %', l[:150])
            print('  LINKS', len(links), 'PDFS', len(pdfs))
            for l in links[:25]:
                print('   L', l[0], '|', l[1][:150])
            for pdf in pdfs[:10]:
                print('   PDF', pdf[:200])
            print('  TEXT', re.sub(r'\s+', ' ', txt)[:1500])
        except Exception as e:
            print('  ERROR', str(e)[:300])
        pg.close()
    br.close()
