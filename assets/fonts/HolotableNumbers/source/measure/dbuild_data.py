import sys,pickle,json,numpy as np; sys.path.insert(0,'/home/claude/text-font')
from tdraw import pts
from outl import orient
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
A,R=pickle.load(open('dout.pkl','rb')); F={}
for f in('dfit_2460.pkl','dfit_3.pkl'):
    try: F.update(pickle.load(open(f,'rb')))
    except Exception as e: print(e)
K=676/652; J={}
def put(c,cs):
    cs=orient([[(s[0],*[np.array(q,float) for q in s[1:]]) for s in ct] for ct in cs]); x0=min(pts([list(s) for s in ct])[:,0].min() for ct in cs); J[c]=[[[s[0]]+[round(float(v),1) for q in s[1:] for v in (q[0]-x0,q[1])] for s in ct] for ct in cs]
for c in '01234567':
    if c in F and c!='4': put(c,F[c]); continue
    P=np.vstack([pts(s) for s in R[c]]); base=P[:,1].max()-(14/K if c=='5' else 0); put(c,[[(s[0],*[np.array([q[0]*K,(base-q[1])*K]) for q in s[1:]]) for s in ct] for ct in R[c]])
six=F['6']; mx=max(pts([list(s) for s in ct])[:,0].max() for ct in six); ys=np.vstack([pts([list(s) for s in ct]) for ct in six])[:,1]; h=ys.max()+ys.min(); put('9',[[(s[0],*[np.array([mx-q[0],h-q[1]]) for q in s[1:]]) for s in ct] for ct in six])
f=TTFont('cm/assets/fonts/HolotableNumbers/HolotableNumbers-Extended.otf'); gs=f.getGlyphSet(); p=DecomposingRecordingPen(gs); gs[f.getBestCmap()[56]].draw(p); cs=[];cur=None; k=(676+28)/672
for op,a in p.value:
    a=[np.array([q[0],q[1]*k]) for q in a]
    if op=='moveTo': cur=[];st=pt=a[0]
    elif op=='lineTo': cur.append(('L',pt,a[0])); pt=a[0]
    elif op=='curveTo': cur.append(('C',pt,*a)); pt=a[2]
    else:
        if np.hypot(*(pt-st))>1: cur.append(('L',pt,st))
        cs.append(cur)
put('8',cs); W={c:max(pts([[s[0],*np.array(s[1:]).reshape(-1,2)] for s in ct])[:,0].max() for ct in J[c]) for c in J}; print({c:(round(W[c]),[round(v) for v in (min(v for ct in J[c] for s in ct for v in s[2::2]),max(v for ct in J[c] for s in ct for v in s[2::2]))]) for c in sorted(J)})
json.dump({c:dict(ct=J[c],adv=750,lsb=round((750-W[c])/2,1)) for c in sorted(J)},open('Destiny.json','w'))
# 1, 5, 7: the same points, joined by hand
H={'1':'M192,0 192,498 C150,472 80,458 0,458 L0,565 C90,575 170,605 211,675 L358,675 358,0',
'7':'M115,0 C148,185 215,385 401,548 L0,548 0,674 618,674 618,567 C440,450 330,290 295,0',
'5':'M0,185 L137,202 C165,145 230,115 321,115 C415,115 483,165 483,243 C483,325 415,369 317,369 C245,369 195,345 165,298 L27,298 58,674 627,674 627,551 205,551 196,434 C240,462 310,478 385,478 C550,478 654,390 654,240 C654,90 530,-14 330,-14 C140,-14 25,62 0,185'}
D=json.load(open('Destiny.json')); import re
for c,t in H.items():
    cur=None;st=None;ct=[];mode='L';buf=[]
    for tok in t.split():
        if tok[0] in 'MLC': mode=tok[0]; tok=tok[1:]
        p=[float(v) for v in tok.split(',')]
        if mode=='M': cur=st=p; mode='L'; continue
        if mode=='L': ct.append(['L',*cur,*p]); cur=p
        else:
            buf+=p
            if len(buf)==6: ct.append(['C',*cur,*buf]); cur=buf[4:]; buf=[]
    if cur!=st: ct.append(['L',*cur,*st])
    D[c]['ct']=[ct]; D[c]['lsb']=round((750-max(v for s in ct for v in s[1::2]))/2,1)
json.dump(D,open('Destiny.json','w'))
