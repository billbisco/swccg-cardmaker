"""outlines.json (1000 units/em, cap 752, baseline 0, x from the ink's left edge) and spacing.json (side bearings, kerning, word space) from the scans"""
import pickle,json,numpy as np,collections
from tdraw import pts,O
R=pickle.load(open('tout.pkl','rb')); BASE=867.45; CAP=146.5; K0=1000/972; K=752/(BASE-CAP); S=K/K0; print('scale',S)
out={};W={}
for c,segs in R.items():
    P=np.vstack([pts(s) for s in segs]); x0=P[:,0].min(); base=870. if c in '035689' else BASE; 
    if c.isdigit(): yb=pts(segs[0])[:,1]; base=yb.max() if c not in '0356 89' else yb.max()-3
    ky=K; f=lambda p:(round(float((p[0]-x0)*K),1),round(float((base-p[1])*ky),1)); out[c]=[[[s[0]]+[v for p in s[1:] for v in f(p)] for s in seg] for seg in segs]; W[c]=float(P[:,0].max()-x0)*K
    if c.isdigit():   # digits to the cap line (they were cut to their own height)
        top=max(v for seg in out[c] for s in seg for v in s[2::2]); k=(752 if c in '147' else 756)/top; out[c]=[[[s[0]]+[round(v*k,1) if i%2 else v for i,v in enumerate(s[1:])] for s in seg] for seg in out[c]]
# the dot: a circle
im=O['•']['img']; ys,xs=np.where(im>.5); ok=abs(xs-im.shape[1]/2)<135; ys,xs=ys[ok],xs[ok]; r=np.sqrt(ok.sum()/np.pi)*K; cy=(BASE-ys.mean()-.5)*K; k=.5523*r; print('dot r',r,'cy',cy)
q=lambda x,y:(round(r+x,1),round(cy+y,1)); out['•']=[[['C',*q(-r,0),*q(-r,k),*q(-k,r),*q(0,r)],['C',*q(0,r),*q(k,r),*q(r,k),*q(r,0)],['C',*q(r,0),*q(r,-k),*q(k,-r),*q(0,-r)],['C',*q(0,-r),*q(-k,-r),*q(-r,-k),*q(-r,0)]]]; W['•']=2*r
D=collections.defaultdict(list); SP=collections.defaultdict(list)
for src,wt in(('dc',1),('pc',1)):
    for k,o in json.load(open(src+'-align.json')).items():
        for l in o:
            if l['res']>1.6 or not 78<l['em']<88: continue
            C=l['c']; t=l['text']; u=1000*S/l['em']
            for a,b in zip(C,C[1:]):
                if len(a[1])>1 or len(b[1])>1: continue
                g=(b[2]-a[3])*u
                if b[0]==a[0]+1: D[(a[1],b[1])].append(g)
                elif b[0]==a[0]+2: SP[(a[1],b[1])].append(g)
            for a in C:
                if len(a[1])==2 and all(c in W for c in a[1]): D[tuple(a[1])].append((a[3]-a[2])*u-W[a[1][0]]-W[a[1][1]])
ch=sorted(out); ix={c:i for i,c in enumerate(ch)}; n=len(ch); rows=[];y=[];w=[]
OLD=json.load(open('oldspacing.json')) if 'V1' not in globals() else V1; pr=lambda c,q:(OLD[q].get(c) if OLD[q].get(c) is not None else 18.6)*1000/931
for p in list(D): D[p]=[g for g in D[p] if -45<g<130]
D={p:v for p,v in D.items() if v}
M={p:(float(np.median(v)),len(v)) for p,v in D.items() if p[0] in ix and p[1] in ix}
for (a,b),(g,m) in M.items(): r_=np.zeros(2*n); r_[n+ix[a]]=1; r_[ix[b]]=1; rows.append(r_);y.append(g);w.append(min(m,25)**.5)
reg=[];rv=[]
for i,c in enumerate(ch):
    if c in 'IlHoOi0': r_=np.zeros(2*n); r_[i]=3; r_[n+i]=-3; reg.append(r_); rv.append(0)
    for j,qq in((i,'L'),(n+i,'R')): r_=np.zeros(2*n); r_[j]=.9; reg.append(r_); rv.append(.9*pr(c,qq))
Wt=np.array(w); X=np.array(rows);y=np.array(y)
for it in range(12):
    s=np.linalg.lstsq(np.vstack([X*Wt[:,None],reg]),np.r_[y*Wt,rv],rcond=None)[0]; e=y-X@s; Wt=np.array(w)/np.maximum(1,abs(e)/6)
L={c:float(s[ix[c]]) for c in ch}; Rr={c:float(s[n+ix[c]]) for c in ch}
seen=collections.Counter(c for p,(g,m) in M.items() for c in p for _ in range(m))
for c in '0123456789':   # figures: one shape of bearing, few printings
    if seen[c]<12: L[c]=Rr[c]=float(np.median([L[d] for d in '023568' if seen[d]>=5]+[20]))
kern={a+b:round(g-Rr[a]-L[b]) for (a,b),(g,m) in M.items() if m>=6 and abs(g-Rr[a]-L[b])>=9 and np.std(D[(a,b)])<22}
space=float(np.median([v-Rr[a]-L[b] for (a,b),l in SP.items() if a in ix and b in ix for v in l])); res=[abs(e_) for e_,m in zip(e,w) if m>2]
print('space',space,'pairs',len(M),'kern',len(kern),kern); print('median residual units',np.median(res)); print({c:(round(L[c]),round(W[c]),round(Rr[c]),seen[c]) for c in ch})
json.dump(out,open('outlines.json','w'),ensure_ascii=False); json.dump(dict(space=round(space),L={c:round(v,1) for c,v in L.items()},R={c:round(v,1) for c,v in Rr.items()},kern=kern),open('spacing.json','w'),ensure_ascii=False,indent=0)
