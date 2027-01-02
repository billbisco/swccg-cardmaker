import pickle; from mix import mix
B=(57.5,62.1,.692)
up=mix([('typ.pkl',57.5,62.1,.692,.5),('typ_inv.pkl',57.5,62.2,.692,.45),('lab.pkl',56.75,62.1,.684,.5),('lab_inv.pkl',56.75,62.1,.684,.46)],B,list('ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'mb1.pkl')
lo=mix([('pc_reg.pkl',58.8,62.2,.736,.5),('pc_reg_inv.pkl',58.8,62.2,.736,.45)],B,list('abcdefghijklmnopqrstuvwxyz0123456789:;.,'),'mb2.pkl',pre='*')
l2=mix([('lore.pkl',43.7,62.545,.6976,.5),('lore_inv.pkl',43.7,62.87,.7015,.42)],B,list('abcdefghijklmnopqrstuvwxyz0123456789'),'mb3.pkl',pre='*')
O=dict(l2); O.update({c:v for c,v in lo.items() if c not in l2 or v['n']>=3 or v['n']>=l2[c]['n']}); O.update(up); pickle.dump(O,open('mix_bold.pkl','wb')); print({c:O[c]['n'] for c in sorted(O)})
n=(56.75,62.1,.684)
mix([('num.pkl',56.75,62.1,.684,.5),('num_inv.pkl',56.75,62.1,.684,.45)],n,list('0123456789'),'mix_num.pkl',rot={'9':'6','6':'9'})
