import socket
names = ('allied abl alliedbank hblislamic hbl-islamic js jsbank jsbl faysal faysalbank fbl scb standardchartered sc-pk '
         'dib dibpak dubaiislamic habibmetro hmb metro soneri soneribank bankislami bip albaraka mcbislamic mib alfalah '
         'easypaisa jazzcash nbp silkbank samba summit sindh sindhbank fwbl zarai ztbl bahl bankalhabib habib').split()
for n in names:
    for pat in ('{}-web.peekaboo.guru', '{}.peekaboo.guru'):
        h = pat.format(n)
        try: print('OK', h, socket.gethostbyname(h))
        except Exception: pass
