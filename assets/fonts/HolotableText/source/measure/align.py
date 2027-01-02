"""forced alignment of each printed line to its known text; stores per character: scan, style, x0,x1 of the ink, line geometry"""
import json,cv2,numpy as np,sys,re
from multiprocessing import Pool
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
F=TTFont('cm/assets/fonts/HolotableText/HolotableTextPC-Regular.ttf'); gs=F.getGlyphSet(); cm=F.getBestCmap(); U=F['head'].unitsPerEm
def ink(c):
    if c not in ink.m:
        g=cm.get(ord(c)); 
        if not g: ink.m[c]=None
        else:
            b=BoundsPen(gs); gs[g].draw(b); ink.m[c]=(gs[g].width/U,(b.bounds or (0,0,0,0))[0]/U,(b.bounds or (0,0,0,0))[2]/U)
    return ink.m[c]
ink.m={}
import os as _o
T=json.load(open('w_lore.json')) if _o.path.exists('w_lore.json') else {}
def ink2(c):
    if c in T: return T[c]
    k=ink(c); return k and tuple(v*.985 for v in k)
import os
DS=os.environ.get('DS','')
def rd(p):
    im=cv2.imread(p)
    return cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC) if im is not None and im.shape[1]<1200 and im.shape[0]<1200 else im
idx=json.load(open(DS+'idx.json')); LN=json.load(open(DS+'lines.json'))
FLAT=set('hnmirfkHIKLMNPRTAFEXYZ1247xzl')   # feet on the baseline
ASC=set('hklbdHIKLMNPRTFEDBXYZ'); XH=set('xzvwnmrui')
def clusters(b,minarea=12):
    n,lab,st,_=cv2.connectedComponentsWithStats(b,connectivity=4); C=[]
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<minarea: continue
        C.append([x,x+w,y,y+h,a])
    C.sort(); out=[]
    for c in C:
        if out:
            p=out[-1]; ov=min(p[1],c[1])-max(p[0],c[0])
            if ov>0.45*min(p[1]-p[0],c[1]-c[0]): p[0]=min(p[0],c[0]);p[1]=max(p[1],c[1]);p[2]=min(p[2],c[2]);p[3]=max(p[3],c[3]);p[4]+=c[4]; continue
        out.append(c)
    return out
def dp(P,C,tol):
    n,m=len(P),len(C); INF=1e9; D=np.full((n+1,m+1),INF); B={}
    D[0,0]=0
    for i in range(n+1):
        for j in range(m+1):
            d=D[i,j]
            if d>=INF: continue
            for a,b in((1,1),(2,1),(3,1),(4,1),(1,2)):
                if i+a>n or j+b>m: continue
                e=abs(P[i][0]-C[j][0])+abs(P[i+a-1][1]-C[j+b-1][1]); e=min(e/tol,12)+(a-1)*.6+(b-1)*(0 if P[i][2] in '“”"' else 3)
                if d+e<D[i+a,j+b]: D[i+a,j+b]=d+e; B[i+a,j+b]=(a,b)
            if j<m and d+6<D[i,j+1]: D[i,j+1]=d+6; B[i,j+1]=(0,1)
    if D[n,m]>=INF: return None
    i,j=n,m; out=[]
    while i or j:
        a,b=B[i,j]; i-=a; j-=b
        if a: out.append((i,a,j,b))
    return out[::-1]
def line(g,text,box,ink=ink):
    if re.search(r'[√π{}]',text): return None
    st='';mk=[];T_=''
    for ch in text:
        if ch in '_*': st='' if st else ch; continue
        T_+=ch; mk.append(st)
    text=T_
    x0,y0,x1,y1=box; Y0=max(0,y0-14); Y1=min(g.shape[0],y1+14); X0=max(0,x0-25); X1=min(g.shape[1],x1+25)
    s=g[Y0:Y1,X0:X1].astype(np.float32); bg=np.median(s); ik=np.percentile(s,1.5)
    inv=False
    if bg<110 and np.percentile(s,98.5)-bg>70: s=255-s; bg=np.median(s); ik=np.percentile(s,1.5); inv=True
    if bg-ik<50: return None
    d=(bg-s)/(bg-ik); bl=cv2.GaussianBlur(d,(0,0),1.0); b=(bl>.55).astype(np.uint8)
    # the line's own rows: only components centred near it
    C=clusters(b); rows=b.sum(1); 
    H=Y1-Y0; C=[c for c in C if c[3]>H*.2 and c[2]<H*.85 and c[3]-c[2]<H*.98 and c[1]-c[0]<260]
    if len(C)<4: return None
    chars=[];x=0;tix=[]
    for ti,ch in enumerate(text):
        k=ink(ch)
        if k is None: return None
        if ch!=' ': chars.append((x+k[1],x+k[2],ch)); tix.append(ti)
        x+=k[0]
    while C and C[0][4]<40 : C=C[1:]
    if len(C)<4: return None
    A=(C[-1][1]-C[0][0])/(chars[-1][1]-chars[0][0]); O=C[0][0]-A*chars[0][0]
    for it in range(3):
        P=[(O+A*a,O+A*b_,c) for a,b_,c in chars]; m=dp(P,C,3.0)
        if not m: return None
        xs=[];ys=[]
        for i,a,j,b_ in m:
            xs+=[chars[i][0]+chars[i+a-1][1]]; ys+=[C[j][0]+C[j+b_-1][1]]
        xs=np.array(xs)/2;ys=np.array(ys)/2; A_,O_=np.polyfit(xs,ys,1); r=ys-(A_*xs+O_); ok=abs(r)<max(3,2.5*np.median(abs(r)))
        if ok.sum()>4: A_,O_=np.polyfit(xs[ok],ys[ok],1)
        A,O=A_,O_
    res=float(np.median(abs(ys-(A*xs+O))))
    if res>3 or sum(a for _,a,_,_ in m)<len(chars): return None
    R=[];bx=[];by=[];hx=[];hy=[];xx=[];xy=[]
    for i,a,j,b_ in m:
        cs=mk[tix[i]]+''.join(c for *_,c in chars[i:i+a]); c0=C[j];c1=C[j+b_-1]
        t,bo=min(c0[2],c1[2]),max(c0[3],c1[3]); R.append([tix[i],cs,int(c0[0])+X0,int(c1[1])+X0,int(t)+Y0,int(bo)+Y0])
        if all(c in FLAT for c in cs.lstrip('_*')): bx.append((c0[0]+c1[1])/2+X0); by.append(bo+Y0)
        if a==1 and cs in ASC: hx.append((c0[0]+c1[1])/2+X0); hy.append(t+Y0)
        if a==1 and cs in XH-{'i'}: xx.append((c0[0]+c1[1])/2+X0); xy.append(t+Y0)
    if len(bx)<5: return None
    sl=[(by[j]-by[i])/(bx[j]-bx[i]) for i in range(len(bx)) for j in range(i+1,len(bx)) if bx[j]-bx[i]>80]
    if not sl: return None
    k=float(np.median(sl)); b0=float(np.median(np.array(by)-k*np.array(bx))); r=np.array(by)-(k*np.array(bx)+b0); ok=abs(r)<1.6
    if ok.sum()<4 : return None
    k,b0=np.polyfit(np.array(bx)[ok],np.array(by)[ok],1)
    return dict(inv=inv,text=text,em=float(A),off=float(O+X0),res=res,k=float(k),b=float(b0),asc=float(np.median([k*a+b0-c for a,c in zip(hx,hy)])) if len(hx)>1 else None,xh=float(np.median([k*a+b0-c for a,c in zip(xx,xy)])) if len(xx)>1 else None,bg=float(bg),ik=float(ik),c=R)
def one(k):
    im=rd(DS+'scans/'+idx[k]['scan'])
    if im is None or not LN.get(k): return k,[]
    g=im.max(axis=2); o=[]
    for f,n,t,box,r in LN[k]:
        q=line(g,t,box,ink2 if f=='lore' else ink)
        if q and abs(q['k'])<.03: q.update(f=f,n=n); o.append(q)
    return k,o
if __name__=='__main__':
    with Pool(2) as p: R=dict(p.imap_unordered(one,list(LN)))
    json.dump(R,open(DS+'align.json','w'),ensure_ascii=False)
    for f in('lore','game_text'):
        q=[l for o in R.values() for l in o if l['f']==f]; tot=sum(1 for k in LN for l in LN[k] or [] if l[0]==f)
        print(f,len(q),'of',tot,'em',np.percentile([l['em'] for l in q],[5,25,50,75,95]).round(1),'asc',np.percentile([l['asc'] for l in q if l['asc']],[5,25,50,75,95]).round(1),'xh',np.percentile([l['xh'] for l in q if l['xh']],[5,25,50,75,95]).round(1),'res',np.median([l['res'] for l in q]).round(2))
        import collections; print(collections.Counter(c[1] for l in q for c in l['c'] if len(c[1])>1).most_common(25))
