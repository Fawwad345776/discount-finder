import re, sys
sys.path.insert(0, 'scraper')
import card_widgets as w
from playwright.sync_api import sync_playwright
show = lambda t, n: re.sub(r'\s*\n\s*', ' | ', t)[:n]
U = ['https://meezan-web.peekaboo.guru/karachi/detail/9946/esquires-coffee-pakistan', 'https://ubl-web.peekaboo.guru/karachi/detail/9946/esquires-coffee-pakistan',
     'https://hbl-web.peekaboo.guru/karachi/detail/9946/esquires-coffee-pakistan', 'https://mcb-web.peekaboo.guru/karachi/detail/9946/esquires-coffee-pakistan']
with sync_playwright() as p:
    br = p.chromium.launch(args=['--no-sandbox'])
    ctx = br.new_context(user_agent=w.UA, viewport={'width': 1280, 'height': 2200})
    for u in U:
        pg = ctx.new_page()
        try:
            pg.goto(u, wait_until='domcontentloaded', timeout=45000)
            pg.get_by_text('Terms Applied').first.wait_for(timeout=15000)
            before = pg.inner_text('body')
            print('U', u); print('  CAPWORDS', re.findall(r'[^\n]*(?:max|cap|upto|up to|limit|PKR|Rs\.?)[^\n]*', before, re.I)[:8])
            pg.get_by_text('Terms Applied').first.click(timeout=5000); pg.wait_for_timeout(3000)
            after = pg.inner_text('body')
            extra = after.replace(before, '') if len(after) > len(before) else ''
            print('  AFTER-CLICK', len(before), len(after), show(after[:200], 10))
            idx = after.find('Terms')
            m = [l for l in after.split('\n') if re.search(r'max|cap|limit|PKR|Rs\.?\s?\d|valid|minimum|per card|per day|per month', l, re.I)]
            print('  TNC', m[:15])
            print('  DIALOG', show(pg.locator('[role=dialog], mat-dialog-container, .modal, .cdk-overlay-pane').first.inner_text(timeout=3000), 1500) if pg.locator('[role=dialog], mat-dialog-container, .modal, .cdk-overlay-pane').count() else 'none')
        except Exception as e: print('ERR', u, str(e)[:150])
        finally: pg.close()
    br.close()
