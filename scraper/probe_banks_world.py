"""One-off: which banks' public offer pages can be read (11 countries)."""
import re, sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
U = {
 'IN': ['https://www.icicibank.com/offers', 'https://offers.hdfcbank.com/', 'https://www.sbicard.com/en/personal/offers.page', 'https://www.axisbank.com/grab-deals/online-offers', 'https://www.kotak.com/en/offers.html'],
 'AE': ['https://www.emiratesnbd.com/en/deals', 'https://www.adcb.com/en/personal/cards/offers', 'https://www.bankfab.com/en-ae/personal/deals', 'https://www.mashreq.com/en/uae/neo/offers/', 'https://www.rakbank.ae/en/personal/offers'],
 'KW': ['https://www.nbk.com/kuwait/personal/offers.html', 'https://www.kfh.com/home/personal/offers.html', 'https://www.gulfbank.com.kw/en/personal/offers', 'https://www.burgan.com/offers', 'https://www.cbk.com/en/personal/offers'],
 'SA': ['https://www.alrajhibank.com.sa/en/personal/offers', 'https://www.alahli.com/en/pages/personal-banking/offers', 'https://www.riyadbank.com/en/personal-banking/offers', 'https://www.sab.com/en/personal/offers/', 'https://www.alinma.com/en/personal/offers'],
 'TR': ['https://www.bonus.com.tr/kampanyalar', 'https://www.maximum.com.tr/kampanyalar', 'https://www.worldcard.com.tr/kampanyalar', 'https://www.axess.com.tr/kampanyalar', 'https://www.cardfinans.com.tr/kampanyalar'],
 'MY': ['https://www.maybank2u.com.my/maybank2u/malaysia/en/personal/promotions/index.page', 'https://www.cimb.com.my/en/personal/promotions.html', 'https://www.pbebank.com/en/promotions/', 'https://www.hlb.com.my/en/personal-banking/promotions.html', 'https://www.rhbgroup.com/promotions/index.html'],
 'BD': ['https://www.citybankplc.com/offers', 'https://www.ebl.com.bd/offers', 'https://www.bracbank.com/en/offers', 'https://www.dutchbanglabank.com/offers', 'https://www.primebank.com.bd/offers'],
 'GB': ['https://www.americanexpress.com/en-gb/benefits/offers/', 'https://www.barclaycard.co.uk/personal/offers', 'https://www.natwest.com/banking-with-natwest/natwest-rewards.html'],
 'US': ['https://usa.visa.com/visa-everywhere/offers.html', 'https://www.mastercard.us/en-us/personal/offers-and-promotions.html', 'https://www.americanexpress.com/en-us/benefits/offers/'],
 'CA': ['https://www.scotiabank.com/ca/en/personal/credit-cards/offers.html', 'https://www.rbcroyalbank.com/offers/index.html', 'https://www.td.com/ca/en/personal-banking/offers', 'https://www.visa.ca/en_CA/visa-offers.html'],
 'AU': ['https://www.commbank.com.au/digital-banking/commbank-yello.html', 'https://www.westpac.com.au/personal-banking/offers/', 'https://www.anz.com.au/personal/credit-cards/offers/', 'https://www.nab.com.au/personal/credit-cards/offers'],
}
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
only = sys.argv[1:] or list(U)
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=UA, viewport={'width': 1280, 'height': 2200}, locale='en-US')
    for cc in only:
        for u in U[cc]:
            pg = ctx.new_page()
            try:
                r = pg.goto(u, wait_until='domcontentloaded', timeout=35000)
                try: pg.wait_for_load_state('networkidle', timeout=10000)
                except Exception: pass
                pg.wait_for_timeout(2500)
                t = pg.inner_text('body')
                links = pg.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)')
                host = urlparse(pg.url).netloc
                det = sorted({h.split('?')[0] for h in links if urlparse(h).netloc == host and re.search(r'offer|deal|promo|kampanya|discount', h, re.I) and h.split('?')[0].rstrip('/') != u.rstrip('/')})
                print(f'R {cc} {r.status if r else "-"} pct={len(re.findall(r"\d\s?%", t))} len={len(t)} det={len(det)} {u} -> {pg.url}')
                print(f'  T {show(t, 500)}')
                print(f'  L {det[:6]}', flush=True)
            except Exception as e:
                print(f'R {cc} ERR {u} {str(e)[:90]}', flush=True)
            finally:
                pg.close()
    br.close()
