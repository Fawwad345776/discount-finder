"""Which Pakistani banks/wallets have a public deals page today. Prints a JSON list for the workflow matrix.
Known banks are always in; new ones (e.g. a new digital bank) are added automatically as soon as their page exists."""
import json, socket, sys
from card_widgets import BANKS

CANDIDATES = [  # page name -> shown name
    ('raqami', 'Raqami'), ('raqamibank', 'Raqami'), ('sadapay', 'SadaPay'), ('nayapay', 'NayaPay'), ('jazzcash', 'JazzCash'),
    ('mashreq', 'Mashreq Pakistan'), ('bankislami', 'BankIslami'), ('bip', 'BankIslami'), ('js', 'JS Bank'), ('jsbank', 'JS Bank'),
    ('jsbl', 'JS Bank'), ('soneri', 'Soneri Bank'), ('soneribank', 'Soneri Bank'), ('nbp', 'National Bank'), ('silkbank', 'Silkbank'),
    ('sc', 'Standard Chartered'), ('scb', 'Standard Chartered'), ('standardchartered', 'Standard Chartered'), ('dib', 'Dubai Islamic Bank'),
    ('dibpak', 'Dubai Islamic Bank'), ('mcbislamic', 'MCB Islamic'), ('mib', 'MCB Islamic'), ('summit', 'Summit Bank'),
    ('sindhbank', 'Sindh Bank'), ('fwbl', 'First Women Bank'), ('bok', 'Bank of Khyber'), ('askari-islamic', 'Askari Islamic'),
    ('ubl-ameen', 'UBL Ameen'), ('meezan-islamic', 'Meezan'), ('hblmfb', 'HBL Microfinance'), ('telenor', 'Telenor Bank'),
    ('upaisa', 'UPaisa'), ('zindigi', 'Zindigi'), ('keenu', 'Keenu'), ('abhi', 'Abhi'),
]


def live():
    out = [b for b, _ in BANKS]
    seen = {n for _, n in BANKS}
    for sub, name in CANDIDATES:
        if name in seen: continue
        try:
            socket.gethostbyname(f'{sub}-web.peekaboo.guru')
            out.append(sub); seen.add(name)
            print('new bank page found:', sub, name, file=sys.stderr)
        except OSError:
            pass
    return out


if __name__ == '__main__':
    print(json.dumps(live()))
