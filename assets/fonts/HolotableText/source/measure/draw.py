"""Our own drawing of each letter: a short list of points (source/letters.txt), fitted to the averaged print.
A node is  x,y  (corner)  x,y:h  x,y:v (smooth, horizontal / vertical tangent)  x,y:s (smooth, free tangent). '~' = curve to the next
node, otherwise a straight line. x and y are expressions over the glyph's own variables and the face's constants."""
import re,collections,numpy as np,cv2
from scipy.optimize import least_squares
U=.756   # canonical px per unit (em 63 scan px x 12 / 1000)
def parse(txt):
    """a number is a variable of its own; the same number on the same axis is the same variable. Capitals are the face's constants"""
    G={}
    for l in txt.split('\n'):
        if not l.strip() or l.startswith('##'): continue
        name,rest=l.split(None,1); V={}; C=[]
        def sub(e,ax):
            def r(m):
                n=ax+m[0].replace('-','m'); V[n]=float(m[0]); return n
            e=re.sub(r'(?<=/)2\b','TWO',e); e=re.sub(r'^-?\d+|(?<![\w])\d+',r,e); return e.replace('TWO','2')
        for c in rest.split('|'):
            out=[]
            for t in c.split():
                if t=='~': out.append(t); continue
                xy,q,k=t.partition(':'); x,y=xy.split(','); out.append(sub(x,'x')+','+(y if y in('0',) and False else sub(y,'y'))+q+k)
            C.append(out)
        V.pop('y0',None); C=[[re.sub(r',y0(?!\d)',',0',t) for t in c] for c in C]   # the baseline is fixed
        G[name]=dict(vars=V,contours=C)
    return G
def hl(k,d): return .62*abs(d[0])+1 if k=='h' else .62*abs(d[1])+1 if k=='v' else .42*np.hypot(*d)
class Glyph:
    def __init__(s,g,const):
        s.v0=g['vars']; s.const=const; s.names=list(s.v0); s.C=[]; s.extra=[]   # extra: handle params (kind, init)
        for c in g['contours']:
            nodes=[];cur=[]
            for t in c:
                if t=='~': cur[-1]['curve']=True; continue
                xy,_,k=t.partition(':'); x,y=xy.split(','); cur.append(dict(sx=x,sy=y,k=k or 'c',curve=False))
            s.C.append(cur)
        s.code=compile('['+','.join('['+','.join('('+n['sx']+','+n['sy']+')' for n in c)+']' for c in s.C)+']','n','eval'); s.h=[]
        ev=s.nodes({**const,**s.v0})
        s.hx=[]
        for ci,c in enumerate(s.C):
            for i,n in enumerate(c):
                m=c[(i+1)%len(c)]
                if n['k']=='s':
                    a=ev[ci][(i-1)%len(c)];b=ev[ci][(i+1)%len(c)]; n['ang']=len(s.hx); s.hx.append(np.arctan2(b[1]-a[1],b[0]-a[0]))
                if n['curve']:
                    p,q=ev[ci][i],ev[ci][(i+1)%len(c)]; L=np.hypot(*(q-p))
                    d=q-p
                    for e,nn in((0,n),(1,m)):
                        if nn['k']=='c':
                            # free handle: as an offset vector; starts towards the curve's likely corner
                            oth=m if e==0 else n; o=np.array([d[0]*.15,d[1]*.55]) if oth['k']=='h' else np.array([d[0]*.55,d[1]*.15]) if oth['k']=='v' else d*.35
                            n['f%d'%e]=len(s.hx); s.hx+=[-.27,-.27]   # the handle stays inside the box of the two nodes: no hooks
                        else: n['l%d'%e]=len(s.hx); s.hx.append(0.)   # handle length: log of its share of the way (.62 of the height or width; .36 of the chord at a slanting node)
        s.nv=len(s.names); s.p0=np.r_[[s.v0[n]/100 for n in s.names],s.hx]
    def nodes(s,env):
        env=dict(env)
        return [np.array(c,float) for c in eval(s.code,env)]
    def segs(s,p):
        env={**s.const,**{n:v*100 for n,v in zip(s.names,p)}}; h=p[s.nv:]; N=s.nodes(env); out=[]
        for c,P in zip(s.C,N):
            o=[];k=len(c)
            for i,n in enumerate(c):
                a,b=P[i],P[(i+1)%k]; m=c[(i+1)%k]
                if not n['curve']: o.append(('L',a,b)); continue
                def td(j,q,e):
                    nn=c[j]
                    if nn['k']=='t':
                        v=P[j]-P[j-1] if nn['curve'] else P[(j+1)%k]-P[j]; return v/max(1e-6,np.hypot(*v))
                    if nn['k']=='s': t=h[nn['ang']]; return np.array([np.cos(t),np.sin(t)])
                    nx=P[(j+1)%k] if e==0 else P[j-1]; d=(nx-P[j]) if e==0 else (P[j]-nx)
                    if nn['k']=='h': sg=np.sign(d[0]) or 1; return np.array([sg,0.])
                    sg=np.sign(d[1]) or 1; return np.array([0.,sg])
                if 'f0' in n: c1=a+(b-a)*.95/(1+np.exp(-2*np.array(h[n['f0']:n['f0']+2])))
                else: c1=a+td(i,None,0)*hl(n['k'],b-a)*np.exp(np.clip(h[n['l0']],-1.2,.45))
                if 'f1' in n: c2=b-(b-a)*.95/(1+np.exp(-2*np.array(h[n['f1']:n['f1']+2])))
                else: c2=b-td((i+1)%k,None,1)*hl(m['k'],b-a)*np.exp(np.clip(h[n['l1']],-1.2,.45))
                o.append(('C',a,c1,c2,b))
            out.append(o)
        return out
def bz(s,t):
    _,a,b,c,d=s; t=t[:,None]; return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
def samples(segs,step=9.,skip=16.,ns=None,norm=None):
    """points along the outline and weights; the ink rounds every corner, so the stretch near one counts little"""
    P=[];Wt=[];B=[];q_=0
    for o in segs:
        k=len(o)
        for i,s in enumerate(o):
            pr,nx=o[i-1],o[(i+1)%k]
            def dirn(s,e):
                if s[0]=='L': v=s[2]-s[1]
                else: v=(s[2]-s[1]) if e==0 else (s[4]-s[3])
                return v/max(1e-9,np.hypot(*v))
            c0=np.dot(dirn(pr,1),dirn(s,0))<.94; c1=np.dot(dirn(s,1),dirn(nx,0))<.94
            a,b=s[1],s[-1]; n=max(6,int((np.hypot(*(b-a)))/step)) if s[0]=='L' else max(10,int(np.hypot(*(b-a))*1.2/step)); n=min(n,40)
            if ns is not None:
                if len(ns)>q_: n=ns[q_]
                else: ns.append(n)
                q_+=1
            t=(np.arange(n)+.5)/n; q=a+(b-a)*t[:,None] if s[0]=='L' else bz(s,t)
            w=np.ones(n)
            if c0: w*=np.clip((np.hypot(*(q-a).T)-skip*.5)/skip,.0,1)
            if c1: w*=np.clip((np.hypot(*(q-b).T)-skip*.5)/skip,.0,1)
            P.append(q);Wt.append(w)
            if norm is not None:
                if s[0]=='L': T=np.repeat((b-a)[None],len(q),0)
                else: T=3*((1-t)**2)[:,None]*(s[2]-s[1])+6*((1-t)*t)[:,None]*(s[3]-s[2])+3*(t**2)[:,None]*(s[4]-s[3])
                T=T/np.maximum(1e-6,np.hypot(*T.T))[:,None]; norm.append((np.c_[T[:,1],-T[:,0]],len(norm_o:=segs),[x is o for x in segs].index(True)))
    return np.vstack(P),np.concatenate(Wt)
def sdf(m,sig=2.5,lvl=.5,keep=None,up=2):
    """signed distance (units, + inside) to the edge of the averaged letter"""
    from vec import glyph_contours
    m=cv2.GaussianBlur(np.clip(m.astype(np.float32),-.2,1.2),(0,0),sig); 
    return m
def target(img,w,up=62.24,Uy=.7485,sig=2.5,lvl=.5,keep=None):
    """-> function(points in units) = signed distance in units; x from the left ink edge"""
    m=cv2.GaussianBlur(np.clip(img.astype(np.float32),-.2,1.2),(0,0),sig); H,Wd=m.shape
    b=(m>lvl).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(b)
    ids=[i for i in range(1,n) if st[i][4]>350 and (keep(st[i],Wd,H) if keep else (st[i][0]>4 and st[i][0]+st[i][2]<Wd-4 and 15<st[i][1] and st[i][1]+st[i][3]<H-14))]
    mask=np.isin(lab,ids).astype(np.uint8); near=cv2.dilate(mask,np.ones((9,9),np.uint8)); m2=np.where(near>0,m,0)
    k=3; M=cv2.resize(m2,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); B=(M>lvl).astype(np.uint8)
    d=(cv2.distanceTransform(B,cv2.DIST_L2,5)-cv2.distanceTransform(1-B,cv2.DIST_L2,5))/k/U; d=cv2.GaussianBlur(d,(0,0),2)
    xs=np.where(mask.any(0))[0]; x0=xs[0]; ys=np.where(mask.any(1))[0]
    def f(P):
        mx=((P[:,0]*U+x0+.5)*k-.5).astype(np.float32); my=((up*12-P[:,1]*Uy)*k-.5).astype(np.float32)
        return cv2.remap(d.astype(np.float32),mx[None],my[None],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[0]
    f.x0=x0; f.box=(0,(xs[-1]+1-x0)/U,(up*12-ys[-1]-1)/Uy,(up*12-ys[0])/Uy); f.mask=mask; f.m=m2
    # edge points, for the way back (every stretch of the print must be met by the outline)
    from skimage.measure import find_contours
    E=[c[:,::-1] for c in find_contours(m2,lvl) if len(c)>60]; f.edge=np.vstack([np.c_[(c[:,0]-x0)/U,(up*12-c[:,1]-.5)/Uy][::9] for c in E])
    return f
def start_from(g,const,G0,p0,delta,width,hint=None):
    """first guess from another weight: every edge moved in by delta, then stretched to the printed width"""
    G=Glyph(g,const); s0=G0.segs(p0); T=[]
    from outl import area
    for ct in s0:
        sg=1; k=len(ct)
        def d(s,e):
            v=(s[2]-s[1]) if s[0]=='L' or e==0 else (s[4]-s[3]); v=v if np.hypot(*v)>1e-6 else s[-1]-s[1]; return v/max(1e-9,np.hypot(*v))
        for i,s in enumerate(ct):
            a,b=d(ct[i-1],1),d(s,0); n1=np.array([a[1],-a[0]]); n2=np.array([b[1],-b[0]]); m=(n1+n2)/max(.45,1+n1@n2); T.append((ct,s[1],m))
    # which side is ink: test by area and nesting
    A=[area(c) for c in s0]; out=[]
    from outl import inside
    for ci,ct in enumerate(s0):
        dep=sum(inside(A[ci][1][0]+(.01,.01),A[j][1]) for j in range(len(s0)) if j!=ci); sgn=1 if (A[ci][0]<0)==(dep%2==0) else -1   # clockwise outside: ink to the right
        for c,q,m in T:
            if c is ct: out.append(q+m*np.array(delta)*sgn)
    P=np.array(out); P[:,0]-=P[:,0].min(); P[:,0]*=width/max(1,P[:,0].max())
    def nod(v): return np.vstack(G.nodes({**const,**dict(zip(G.names,v))}))
    v0=np.array([G.v0[n] for n in G.names]); J=[]; b=nod(v0)
    for i in range(len(v0)): w=v0.copy(); w[i]+=1; J.append((nod(w)-b).ravel())
    J=np.array(J).T; v=v0+np.linalg.lstsq(np.vstack([J,1e-3*np.eye(len(v0))]),np.r_[(P-b).ravel(),np.zeros(len(v0))],rcond=None)[0]
    for k_,w_ in (hint or {}).items(): v[G.names.index(k_)]=w_
    h=p0[G0.nv:].copy(); return np.r_[v/100,h]
def fit(g,const,f,verbose=0,p0=None,tight=1.):
    G=Glyph(g,const); nv=G.nv
    if p0 is not None: G.p0=p0
    # start: stretch the drawing's x and y variables to the print's box is left to the optimiser, coarse to fine
    from outl import area,inside
    s0=G.segs(G.p0); A=[area(c) for c in s0]; side=[]
    for i in range(len(s0)):
        dep=sum(inside(A[i][1][0]+(.01,.01),A[j][1]) for j in range(len(s0)) if j!=i); side.append(1 if (A[i][0]<0)==(dep%2==0) else -1)
    H0=np.array(Glyph(g,const).p0[nv:])
    tie=collections.defaultdict(list); free=[]; fset=set()
    for ci,(c,sg) in enumerate(zip(G.C,s0)):
        for i,n in enumerate(c):
            if not n['curve']: continue
            m=c[(i+1)%len(c)]; q=sg[i]; cr=np.sign(np.cross(q[2]-q[1],q[4]-q[3]) if 0 else (q[2]-q[1])[0]*(q[4]-q[3])[1]-(q[2]-q[1])[1]*(q[4]-q[3])[0])*side[ci]
            for e,nn in((0,n),(1,m)):
                if 'f%d'%e in n: free+=[n['f%d'%e],n['f%d'%e]+1]; fset|={n['f%d'%e],n['f%d'%e]+1}
                elif nn['k'] in 'hv' and n['k'] in 'hv' and m['k'] in 'hv': tie[(cr,nn['k'])].append(n['l%d'%e])
                else: free.append(n['l%d'%e])
    tie=[np.array(v) for v in tie.values() if len(v)>1]; fc=np.array([x in fset for x in free]); free=np.array(free,int)
    def res(p,skip,ns):
        s=G.segs(p[:-1]); nr=[]; P,w=samples(s,skip=skip,ns=ns,norm=nr); P=P+[0,p[-1]*100]; n=np.vstack([v*side[i] for v,_,i in nr]); e=.3*const['S']
        r=np.r_[f(P)*w, .5*np.minimum(f(P+e*n),0)*w, .5*np.maximum(f(P-e*n),0)*w]   # ink on the one side, paper on the other
        d=np.sqrt(((f.edge[:,None]-P[None])**2).sum(2).min(1)); back=.8*np.maximum(d-7,0)
        return np.r_[r/3,back/3,.02*tight*(p[:nv]-G.p0[:nv])*10,.15*max(1,tight/4)*(p[nv:-1]-H0),*[3*(p[nv+v]-p[nv+v].mean()) for v in tie],np.where(fc,const.get('FW',.5),1.5)*(p[nv+free]-H0[free]),(p[-1]-d0)*3]
    Y=np.vstack([np.vstack([q[1:] if q[0]=='L' else bz(q,np.linspace(0,1,9)) for q in o]) for o in G.segs(G.p0)])[:,1]; d0=((f.box[2]-Y.min())+(f.box[3]-Y.max()))/200
    if abs(d0)>.25: d0=0.
    p=np.r_[G.p0,d0]
    for skip in(4.,16.,16.):
        ns=[]; samples(G.segs(p[:-1]),ns=ns)
        q=least_squares(res,p,args=(skip,ns),loss='soft_l1',f_scale=1.5,diff_step=2e-4,max_nfev=60); p=q.x
    P,w=samples(G.segs(p[:-1])); r=f(P+[0,p[-1]*100])[w>.6]
    return G,p,(float(np.sqrt(np.mean(r**2))),float(abs(r).max()))
