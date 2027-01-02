"""Light.json: the fitted lore letters, drawn at the width the Players Committee prints them (51.1 scan px to the em at CardMaker's 58 px); Decipher's are 2.7 % wider"""
import json,pickle
from outl import *
from mkjson import kern
K=51.1/58
def run():
    F=json.load(open('faces.json'))['Light']; W=json.load(open('cm/assets/fonts/HolotableText/source/pc_widths.json'))['regular']
    S,sp=sb('lore.pkl','align.json','lore',False,52.5,dict(up=62.545,Uy=.6976,lvl=.5)); Q,sq=sb('lore_inv.pkl','align.json','lore',True,52.5,dict(up=62.87,Uy=.7015,lvl=.42))
    xs=.7046/12*(51.1/52.5)/58*1000; o=shapes('Light',xs); J={}
    o[':']=o['.']+[[(s[0],*[q+[0,358] for q in s[1:]]) for s in ct] for ct in o['.']]; o[';']=o[',']+[[(s[0],*[q+[0,358] for q in s[1:]]) for s in ct] for ct in o['.']]
    top=max(q[1] for ct in o[','] for s in ct for q in s[1:]); w=width(o[',']); o['’']=[[(s[0],*[q+[0,706-top] for q in s[1:]]) for s in ct] for ct in o[',']]; lo=min(q[1] for ct in o['’'] for s in ct for q in s[1:]); o['‘']=[[(s[0],*[np.array([w,706+lo])-q for q in s[1:]]) for s in ct] for ct in o['’']]
    o['#']=[[(s[0],*[q*[.86,1] for q in s[1:]]) for s in ct] for ct in o['#']]
    w9=width(o['9']); o['6']=[[(s[0],*[np.array([w9,706])-q for q in s[1:]]) for s in ct] for ct in o['9']]   # no print of a lore 6: the 9 turned round, as the face draws it
    for c,cs in o.items():
        w=width(cs); a=[];l=[]
        for X in(S,Q):
            if c in X and min(X[c][3])>=6: n=min(min(X[c][3]),40); a.append(((X[c][0]+X[c][1]+X[c][2])*K,n)); l.append(((X[c][0]-X[c][1])/2*K,n))
        if c.isdigit(): a=[]; l=[]
        prior=387/.985 if c.isdigit() else W.get(c,(w+70)/K)*.985*K; n=sum(q for _,q in a); A=(sum(v*q for v,q in a)+prior*12)/(n+12); d=sum(v*q for v,q in l)/(n+12)
        L=(A-w)/2+d if c not in 'bhiklmnprBDEFHIKLMNPRuU' else None
        J[c]=dict(adv=A,lsb=L,w=w,ct=cs)
    sb0={True:sum(S[c][0]*K*min(S[c][3]) for c in 'bhiklmnpru')/sum(min(S[c][3]) for c in 'bhiklmnpru'),False:sum(S[c][0]*K*min(S[c][3]) for c in 'BDEFHILMNPR')/sum(min(S[c][3]) for c in 'BDEFHILMNPR')}
    for c,j in J.items():
        if j['lsb'] is None: j['lsb']=sb0[c.islower()]
        J[c]=dict(adv=round(j['adv']),lsb=round(j['lsb'],1),ct=[[[s[0]]+[round(float(v),1) for q in s[1:] for v in q] for s in ct] for ct in j['ct']])
    J['_kern']={a:round(v*K*(.6 if a[0]=='T' and a[1].islower() else 1)) for a,v in kern().items()}; J['_space']=round((sp*.5+268*.5)*K); print('space',sp,sq,J['_space'],'stem sb',sb0)
    json.dump(J,open('src/Light.json','w'),ensure_ascii=False); return J
if __name__=='__main__': J=run(); print({c:(j['adv'],j['lsb']) for c,j in J.items() if c[0]!='_'})
