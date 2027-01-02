import json,cv2,numpy as np,bold
from bold import idx,C,LAB,ink,rd
B=json.load(open('bold.json')); T={}
for k,o in B.items():
    for l in o:
        if l['f']=='label' and l['text'] in('POWER','ABILITY','ARMOR','MANEUVER') and (l['text'],l['inv']) not in T and abs(l['em']*.706-40)<.6:
            im=rd('scans/'+idx[k]['scan']).max(axis=2); x0=l['c'][0][2];x1=l['c'][-1][3];y=int(l['b']); T[(l['text'],l['inv'])]=(cv2.GaussianBlur(im[y-46:y+6,x0-6:x1+6],(0,0),2),l['k'])
print(list(T)); R={}; n=0
for k,v in idx.items():
    f=(C.get(k) or {}).get('front') or {}
    w=[(a,A) for A,a in LAB.items() if str(f.get(a)) in('0','1','6','7','8','9')]
    if not w or v['w']>1600: continue
    im=rd('scans/'+v['scan'])
    if im is None or im.shape[0]<im.shape[1]: continue
    g=im.max(axis=2); H=g.shape[0]; a,b=int(H*.63),int(H*.80); z=cv2.GaussianBlur(g[a:b],(0,0),2); out=[]
    for fld,A in w:
        if str(f[fld])=='1' and n>60: continue
        best=max(((cv2.minMaxLoc(cv2.matchTemplate(z,t,cv2.TM_CCOEFF_NORMED))[1::2],inv,t) for (nm,inv),(t,_) in T.items() if nm==A),key=lambda q:q[0][0],default=None)
        if best is None or best[0][0]<.72: continue
        (mx,(x,y)),inv,t=best; xr=x+t.shape[1]+2; r=ink(g,xr,min(g.shape[1],xr+150),a+y-8,a+y+t.shape[0]+6)
        if not r: continue
        cc=[c for c in r[3] if 32<c[3]-c[2]<50 and 10<c[1]-c[0] and c[1]<146]
        if cc: c=cc[0]; n+=1; out.append(dict(f='num',n=len(out),text=str(f[fld]),em=40.1/.706,res=0.,k=0.,b=float(a+y-8+c[3]-(.5 if str(f[fld]) in '17' else .8)),bg=float(r[1]),ik=float(r[2]),inv=bool(r[0]),c=[[0,str(f[fld]),int(c[0]+xr),int(c[1]+xr),0,0]]))
    if out: R[k]=out
json.dump(R,open('bold3.json','w')); import collections; print(collections.Counter(l['text'] for o in R.values() for l in o))
