"""One-off probe: what does each bank's discounts page really give us? (text, links, JSON APIs it calls)"""
import json
from playwright.sync_api import sync_playwright

URLS = {
    'HBL': ['https://www.hbl.com/dd', 'https://www.hbl.com/personal/cards/hbl-deals-and-discounts'],
    'Meezan': ['https://www.meezanbank.com/discounts/', 'https://www.meezanbank.com/debit-card-discounts/', 'https://www.meezanbank.com/'],
    'Alfalah': ['https://www.bankalfalah.com/personal-banking/cards/privileges-discounts/discounts'],
    'UBL': ['https://www.ubldigital.com/Deals-and-Discounts', 'https://www.ubldigital.com/Loans/Cards-Products/UBL-Visa-Infinite-Debit-Card'],
    'MCB': ['https://www.mcb.com.pk/personal/cards/deal-discounts/', 'https://www.mcb.com.pk/privilege/privilege-deal-discounts'],
}
out = {}
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36')
    for bank, urls in URLS.items():
        for u in urls:
            apis = []

            def on_resp(r):
                try:
                    ct = r.headers.get('content-type', '')
                    if ('json' in ct or r.request.resource_type in ('xhr', 'fetch')) and len(apis) < 40:
                        body = r.text()
                        apis.append({'url': r.url, 'status': r.status, 'ct': ct, 'len': len(body), 'sample': body[:1500]})
                except Exception:
                    pass
            pg = ctx.new_page()
            pg.on('response', on_resp)
            rec = {'url': u}
            try:
                resp = pg.goto(u, wait_until='domcontentloaded', timeout=40000)
                try:
                    pg.wait_for_load_state('networkidle', timeout=15000)
                except Exception:
                    pass
                for _ in range(4):
                    pg.mouse.wheel(0, 3000)
                    pg.wait_for_timeout(1000)
                txt = pg.inner_text('body')
                links = pg.eval_on_selector_all('a', "els=>els.map(a=>[a.innerText.trim().slice(0,60),a.href]).filter(x=>/discount|deal|offer|alliance|privilege/i.test(x[0]+x[1]))")
                rec.update(status=resp.status if resp else None, final=pg.url, text_len=len(txt), text=txt[:6000],
                           pct_lines=[l for l in txt.split('\n') if '%' in l][:60], links=links[:80], apis=apis)
            except Exception as e:
                rec['error'] = str(e)[:300]
            pg.close()
            out.setdefault(bank, []).append(rec)
            print(bank, u, rec.get('status'), rec.get('text_len'), len(rec.get('apis', [])), rec.get('error', ''), flush=True)
    br.close()
json.dump(out, open('probe.json', 'w'), indent=1, ensure_ascii=False)
# print a compact report into the job log
for bank, recs in out.items():
    for r in recs:
        print('\n######', bank, r['url'], '->', r.get('final'), r.get('status'), 'text', r.get('text_len'), r.get('error', ''))
        for a in r.get('apis', []):
            if a['len'] > 1500:
                print('  API', a['status'], a['len'], a['url'][:200])
                print('  API-SAMPLE', a['sample'][:700].replace('\n', ' '))
        for l in r.get('links', [])[:40]:
            print('  LINK', l[0][:50], '|', l[1][:160])
        for l in r.get('pct_lines', [])[:25]:
            print('  PCT', l[:160])
        print('  TEXT', (r.get('text') or '')[:2500].replace('\n', ' | '))
