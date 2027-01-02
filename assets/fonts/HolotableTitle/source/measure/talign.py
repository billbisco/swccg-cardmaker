"""align every letter of the printed card titles; output in text-font's align.json layout (field 'title')"""
import json,cv2,numpy as np,sys,os,re
from multiprocessing import Pool
from PIL import ImageFont
TF='/home/claude/text-font/'
SRC=sys.argv[1] if __name__=='__main__' else 'dc'
D=TF+('pc/' if SRC=='pc' else '')
idx=json.load(open(D+'idx.json'))
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
F=TTFont('/home/claude/text-font/cm/assets/fonts/HolotableTitle/HolotableTitle-Regular.otf'); gs=F.getGlyphSet(); cm=F.getBestCmap(); U=F['head'].unitsPerEm
M={}
for o,g in cm.items():
    b=BoundsPen(gs); gs[g].draw(b); q=b.bounds or (0,0,0,0); M[chr(o)]=(gs[g].width/U,q[0]/U,q[2]/U)
def rd(p):
    im=cv2.imread(p)
    return cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC) if im is not None and im.shape[1]<1200 and im.shape[0]<1200 else im
sys.path.insert(0,TF)
def clusters(b,minarea=25):
    n,lab,st,_=cv2.connectedComponentsWithStats(b,connectivity=4); C=[]
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a>=minarea: C.append([x,x+w,y,y+h,a])
    C.sort(); out=[]
    for c in C:
        if out:
            p=out[-1]; ov=min(p[1],c[1])-max(p[0],c[0])
            if ov>0.45*min(p[1]-p[0],c[1]-c[0]): p[0]=min(p[0],c[0]);p[1]=max(p[1],c[1]);p[2]=min(p[2],c[2]);p[3]=max(p[3],c[3]);p[4]+=c[4]; continue
        out.append(c)
    return out
def dp(P,C,tol):
    n,m=len(P),len(C); INF=1e9; D=[[INF]*(m+1) for _ in range(n+1)]; B={}; D[0][0]=0
    for i in range(n+1):
        for j in range(max(0,i//4-1),min(m,i+4)+1):
            d=D[i][j]
            if d>=INF: continue
            if j<m:
                for a in (1,2,3,4):
                    if i+a>n: break
                    e=(abs(P[i][0]-C[j][0])+abs(P[i+a-1][1]-C[j][1]))/tol; e=min(e,14)+(a-1)*.8+d
                    if e<D[i+a][j+1]: D[i+a][j+1]=e; B[i+a,j+1]=(a,1)
                if d+6<D[i][j+1]: D[i][j+1]=d+6; B[i,j+1]=(0,1)
    if D[n][m]>=INF: return None
    i,j=n,m; out=[]
    while i or j:
        a,b=B[i,j]; i-=a; j-=b
        if a: out.append((i,a,j,b))
    return out[::-1]
BASE=set('ABDEFHIKLMNPRTXZabcdefhiklmnorstuvwxz124'); CAP=set('BDEFHIKLMNPRTXZ'); XH=set('uvwxzmnri')-{'i'}; ASC=set('bdhkl')
def title(k):
    v=idx[k]; t=v['title'].replace("'",'’').replace('<>','◊'); t=re.sub(r'\s*\((V|AI)\)$','',t)
    im=rd(D+'scans/'+v['scan'])
    if im is None or im.shape[0]<im.shape[1]: return k,[]
    dark=v['side']=='Dark'; X0,Y0,Y1=290,110,222
    g=(im.min(axis=2) if dark else im.max(axis=2)); s=g[Y0:Y1,X0:1215].astype(np.float32)
    if dark: s=255-s
    bgim=cv2.medianBlur(s.astype(np.uint8),0 or 101).astype(np.float32)
    ik=float(np.percentile(s,1.0)); bg=float(np.median(bgim))
    d=(bgim-s)/(np.maximum(bgim-ik,30)); b=(cv2.GaussianBlur(d,(0,0),1.)>.5).astype(np.uint8)
    C=[c for c in clusters(b) if c[2]>12 and c[3]<108 and c[3]-c[2]<80 and c[1]-c[0]<330]
    big=[c for c in C if c[3]-c[2]>38]
    if len(big)<3: return k,[]
    base=np.median([c[3] for c in big]); top=np.median([c[2] for c in big])
    C=[c for c in C if c[2]>top-16 and c[3]<base+22]
    chars=[];x=0
    for ti,ch in enumerate(t):
        if ch not in M: return k,[]
        q=M[ch]
        if ch!=' ': chars.append((x+q[1],x+q[2],ch,ti))
        x+=q[0]
    if len(chars)<3 or len(C)<3: return k,[]
    best=None
    for A0 in (82,80,84,78):
        if best and best[0]<1: break
        for off in (0,1,2):
            if off>=len(C) or (best and best[0]<1): continue
            A=A0; O=C[off][0]-A*chars[0][0]
            for it in range(4):
                P=[(O+A*a,O+A*b_,c) for a,b_,c,_ in chars]; m=dp(P,C,3.)
                if not m: break
                xs=np.array([(chars[i][0]+chars[i+a-1][1])/2 for i,a,j,_ in m]);ys=np.array([(C[j][0]+C[j][1])/2 for _,_,j,_ in m])
                if len(xs)<3: m=None;break
                ok=np.ones(len(xs),bool)
                for _ in range(2):
                    A,O=np.polyfit(xs[ok],ys[ok],1); r=abs(ys-(A*xs+O)); ok=r<max(3,2.5*np.median(r))
                    if ok.sum()<3: break
            if not m: continue
            res=float(np.median(abs(ys-(A*xs+O))))
            if 55<A<95 and (best is None or res<best[0]): best=(res,A,O,m)
    if not best or best[0]>2.5: return k,[]
    res,A,O,m=best; R=[];bx=[];by=[];cp=[];xh=[];asc=[]
    for i,a,j,_ in m:
        cs=''.join(c[2] for c in chars[i:i+a]); c=C[j]; R.append([chars[i][3],cs,int(c[0])+X0,int(c[1])+X0,int(c[2])+Y0,int(c[3])+Y0])
        if all(q in BASE for q in cs): bx.append((c[0]+c[1])/2+X0);by.append(c[3]+Y0)
    if len(bx)<3: return k,[]
    sl=(0,float(np.median(by)))
    if max(bx)-min(bx)>200 and len(bx)>4:
        p=np.polyfit(bx,by,1); r=abs(np.polyval(p,bx)-by); ok=r<1.6
        if ok.sum()>3: sl=np.polyfit(np.array(bx)[ok],np.array(by)[ok],1)
        if abs(sl[0])>.02: return k,[]
    # local ink levels
    return k,[dict(inv=dark,f='title',n=0,text=t,em=float(A),off=float(O+X0),res=res,k=float(sl[0]),b=float(sl[1]),bg=bg,ik=ik,c=R)]
if __name__=='__main__':
    ks=[k for k in json.load(open(D+'order.json')) if k in idx]
    import collections
    cn=collections.Counter(); left={k:set(idx[k]['title']) for k in ks if idx[k]['type']!='Starship'}; o=[]
    while left and len(o)<1400:
        k=max(left,key=lambda k:sum(1/(1+cn[c])**2 for c in left[k])); o.append(k); cn.update(left.pop(k))
    ks=o
    with Pool(2) as p: R=dict(p.imap_unordered(title,ks,8))
    json.dump(R,open(SRC+'-align.json','w'),ensure_ascii=False)
    q=[(k,l) for k,o in R.items() for l in o]; print(SRC,len(q),'of',len(ks))
    for inv in(False,True):
        z=[l for _,l in q if l['inv']==inv]; print(inv,len(z),'em',np.percentile([l['em'] for l in z],[5,25,50,75,95]).round(1),'res',np.percentile([l['res'] for l in z],[50,90]),'x0',np.median([l['c'][0][2] for l in z]),'base',np.median([l['b'] for l in z]))
    print([ (k,idx[k]['title']) for k in ks if not R[k]][:60])
