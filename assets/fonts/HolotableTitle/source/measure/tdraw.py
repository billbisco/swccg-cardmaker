"""averaged letter -> clean outline: long straight runs are lines, short gaps between two lines are square corners, the rest smooth cubics"""
import sys,pickle,cv2,numpy as np; sys.path.insert(0,'/home/claude/text-font')
import vec
from skimage.measure import find_contours
O=pickle.load(open('tcomb.pkl','rb')); BASE=864
def unit(v): return v/max(1e-9,np.hypot(*v))
def line(Q):
    c=Q.mean(0); d=np.linalg.svd(Q-c,full_matrices=False)[2][0]; d=d if d@(Q[-1]-Q[0])>0 else -d; return c,d,abs((Q-c)@np.array([-d[1],d[0]])).max()
def runs(P,tol,Lm):
    n=len(P); PP=np.vstack([P,P,P]); used=np.zeros(n,bool); R=[]; cand=[]
    for i in range(0,n,3):
        lo,hi=Lm,min(n-4,1400)
        if line(PP[i:i+Lm])[2]>tol: continue
        while hi-lo>3:
            m=(lo+hi)//2
            if line(PP[i:i+m])[2]<=tol: lo=m
            else: hi=m
        cand.append((lo,i))
    for L,i in sorted(cand,reverse=True):
        idx=np.arange(i,i+L)%n; f=~used[idx]
        # longest free stretch of it
        b=0;best=(0,0);s=None
        for k,v in enumerate(np.r_[f,False]):
            if v and s is None: s=k
            if not v and s is not None:
                if k-s>best[1]-best[0]: best=(s,k)
                s=None
        a,b=best
        if b-a<Lm: continue
        R.append((i+a,i+b)); used[(np.arange(i+a-8,i+b+8))%n]=True
    return sorted((a%n,a%n+b-a) for a,b in R)
def outline(P,tol,Lm,cgap=62,levels=(),step=False,cusp=False):
    n=len(P); PP=np.vstack([P,P,P]); R=runs(P,tol,Lm)
    L=[]
    for a,b in R:
        t=min(10,(b-a)//6); c,d,_=line(PP[a+t:b-t]); d=vec.snap(d,2.6); d=np.array([np.sign(d[0]),0.]) if abs(d[1])<.07 and b-a<170 else d
        if abs(d[1])<1e-6:
            for lv in levels:
                if abs(c[1]-lv)<9: c=np.array([c[0],lv])
        L.append([a,b,c,d])
    # neighbours on one line become one
    i=0
    while len(L)>2 and i<len(L):
        A,B=L[i],L[(i+1)%len(L)]; g=(B[0]-A[1])%n
        if g<70 and A[3]@B[3]>.9990 and abs((B[2]-A[2])@np.array([-A[3][1],A[3][0]]))<4 and abs((PP[A[1]%n:A[1]%n+g+1]-A[2])@np.array([-A[3][1],A[3][0]])).max()<5:
            b=A[1]+g+(B[1]-B[0]); c,d,_=line(PP[A[0]+5:b-5]); d=vec.snap(d,2.6)
            if abs(d[1])<1e-6:
                for lv in levels:
                    if abs(c[1]-lv)<9: c=np.array([c[0],lv])
            L[i]=[A[0],b,c,d]; L.pop((i+1)%len(L)); i=max(0,i-1)
        else: i+=1
    k=len(L); seg=[]; end=[None]*k; start=[None]*k; mid=[None]*k
    for i in range(k):
        A,B=L[i],L[(i+1)%k]; a1=A[1]; g=(B[0]-A[1])%n; cr=A[3][0]*B[3][1]-A[3][1]*B[3][0]; X=None
        if abs(cr)>.1:
            t=((B[2]-A[2])[0]*B[3][1]-(B[2]-A[2])[1]*B[3][0])/cr; X=A[2]+t*A[3]; arc=PP[a1%n:a1%n+g+1]; dist=np.hypot(*(arc-X).T).min()
            fac=1/max(.02,np.cos(np.arccos(np.clip(A[3]@B[3],-1,1))/2))-1   # a rounding of radius r keeps this x r away from the corner
            if not(g<cgap and (dist<8 if fac<.2 else dist<min(120,42*fac))): X=None
        if X is None and cusp and abs(cr)>.1 and g<200: X=A[2]+t*A[3]
        if X is not None: end[i]=X; start[(i+1)%k]=X; continue
        ax=0 if abs(A[3][0])<1e-6 else 1
        if step and A[3]@B[3]>.999 and g<130 and min(abs(A[3]))<1e-6 and abs((B[2]-A[2])[ax])>14:   # the arm of a cross bar: a square step
            arc=PP[a1%n:a1%n+g+1]; h=5; T=arc[2*h:]-arc[:-2*h]; q=np.argmin(abs(T[:,1-ax])); y=arc[q+h][1-ax]; p1,p2=A[2].copy(),B[2].copy(); p1[1-ax]=p2[1-ax]=y; end[i]=p1; start[(i+1)%k]=p2; mid[i]=[['L',p1,p2]]; continue
        pa=A[2]+A[3]*((PP[a1%n]-A[2])@A[3]); b0=B[0]%n; pb=B[2]+B[3]*((P[b0]-B[2])@B[3]); end[i]=pa; start[(i+1)%k]=pb
        Q=PP[a1%n:a1%n+g+1]; mid[i]=smooth(Q,pa,pb,A[3],B[3])
    for i in range(k):
        if np.hypot(*(end[i]-start[i]))>.5: seg.append(['L',start[i],end[i]])
        if mid[i]: seg+=mid[i]
    return seg,L
def smooth(Q,p0,p3,d0,d1,depth=0):
    if len(Q)<5: return [['L',p0,p3]] if np.hypot(*(p3-p0))>.5 else []
    # split where the curve is level or upright
    h=min(9,len(Q)//4); T=np.array([Q[min(len(Q)-1,i+h)]-Q[max(0,i-h)] for i in range(len(Q))]); th=np.unwrap(np.arctan2(T[:,1],T[:,0])); m=len(Q)
    cand=[]
    for ax in(0,1):
        f=T[:,1] if ax==0 else T[:,0]; z=np.where(np.sign(f[:-1])*np.sign(f[1:])<0)[0]
        for q in z:
            if 14<q<m-14: cand.append((abs(q-m/2),int(q),np.array([np.sign(T[q,0]),0.]) if ax==0 else np.array([0.,np.sign(T[q,1])])))
    b,e=vec.fitcub(Q,d0,-d1,p0,p3)
    if cand and depth<4 and (e>2.2 or abs(th[-1]-th[0])>1.9):
        _,q,d=min(cand,key=lambda c:c[0]); return smooth(Q[:q+1],p0,Q[q],d0,d,depth+1)+smooth(Q[q:],Q[q],p3,d,d1,depth+1)
    if e>3.2 and depth<4 and m>60:
        q=m//2; d=unit(Q[q+8]-Q[q-8]); return smooth(Q[:q+1],p0,Q[q],d0,d,depth+1)+smooth(Q[q:],Q[q],p3,d,d1,depth+1)
    return [['C',*b]]
CAP=BASE-.752*972; XH=None
def glyph(c,tol=None,Lm=None,sig=None,cgap=62,lvl=.5,step=False,cusp=False):
    v=O[c]; few=v['n']<9; sig=sig or (7 if few else 4); tol=tol or (3.2 if few else 1.9); Lm=Lm or 64; m=cv2.GaussianBlur(np.clip(v['img'],-.2,1.2),(0,0),sig); H,W=m.shape
    b=(m>lvl).astype(np.uint8); nn,lab,st,_=cv2.connectedComponentsWithStats(b); small=c in '.-,’i!?j'
    ids=[i for i in range(1,nn) if st[i][4]>(700 if small else 3500) and st[i][0]>3 and st[i][0]+st[i][2]<W-3 and abs(st[i][0]+st[i][2]/2-W/2)<W*.33]
    near=cv2.dilate(np.isin(lab,ids).astype(np.uint8),np.ones((9,9)))>0; m=np.where(near,m,0); S=[]; rl=[]
    for q in find_contours(m,lvl):
        a=.5*np.sum(q[:-1,1]*q[1:,0]-q[1:,1]*q[:-1,0])
        if abs(a)<400: continue
        P=vec.resample(q[:-1,::-1],1.); k=int(sig*1.2); s,L=outline(P,tol,Lm,cgap,LEV,step,cusp); S.append(s); rl+=L
    return S,rl
LEV=[]
OWN={**{c:dict(Lm=42,tol=1.5) for c in 'zT1Gg'},**{c:dict(Lm=34,tol=1.5,step=True) for c in '4tf'},**{c:dict(Lm=32,tol=2.2) for c in ',’'},'!':dict(Lm=26,tol=2.6),'Z':dict(tol=7,Lm=60,sig=9),'◊':dict(tol=5,Lm=120)}
def levels():
    """cap line, x line, base line from the letters that have them"""
    global LEV; LEV=[]; Y=[]
    for c in 'HITEFKLMNnmrhklvwxzuRPBD':
        for a,b,cc,d in glyph(c)[1]:
            if abs(d[1])<1e-6 and b-a>40: Y.append((round(float(cc[1]),1),c))
    f=lambda lo,hi: float(np.median([y for y,_ in Y if lo<y<hi])); LEV=[f(840,885),f(120,150),f(330,370)]; return LEV
def pts(seg):
    o=[]
    for s in seg: o+=[s[1],s[2]] if s[0]=='L' else list(vec.bez(*s[1:],np.linspace(0,1,24)))
    return np.array(o)
def show(R,fn,f=.32,W=1900):
    T=[]
    for c in sorted(R):
        im=cv2.cvtColor(np.uint8(255-np.clip(O[c]['img'],0,1)*130),cv2.COLOR_GRAY2BGR)
        for seg in R[c]:
            cv2.polylines(im,[np.int32(pts(seg)*16)],True,(0,0,230),3,cv2.LINE_AA,4)
            for s in seg: cv2.circle(im,tuple(np.int32(s[1])),6,(200,0,0),-1)
        T.append(cv2.resize(im[80:1130],None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
    rows=[];r=[];w=0
    for t in T:
        if w+t.shape[1]>W: rows.append(r);r=[];w=0
        r.append(t);w+=t.shape[1]
    rows.append(r); cv2.imwrite(fn,np.vstack([cv2.copyMakeBorder(np.hstack(r),0,4,0,W-sum(t.shape[1] for t in r),cv2.BORDER_CONSTANT,value=(255,255,255)) for r in rows]))
if __name__=='__main__':
    print('levels',levels()); R={}
    for c in O:
        if c=='•': continue
        try: R[c]=glyph(c,**OWN.get(c,{}))[0]
        except Exception as e: print('fail',c,repr(e)[:100])
    print({c:[len(s) for s in R[c]] for c in R}); pickle.dump(R,open('tout.pkl','wb')); show(R,'tout.png')
