"""ours against the printed card, every region laid over on its own frame marks; all numbers in card px (card = 1490 x 2078)"""
import json,cv2,numpy as np,sys,os,re
TF='/home/claude/text-font/'; P=json.load(open('pick.json')); ID={'dc':json.load(open(TF+'idx.json')),'pc':json.load(open(TF+'pc/idx.json'))}
W,H=1490,2078; RD=os.environ.get('RD','q')
def orig(src,k):
    v=ID[src][k]; im=cv2.imread((TF+'pc/' if src=='pc' else TF)+'scans/'+v['scan']); land=im.shape[1]>im.shape[0]
    return cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA if im.shape[1]>W else cv2.INTER_CUBIC) if not land else None
def ours(k,d=RD):
    im=cv2.imread(f'{d}/{k}.png')
    if im is None or im.shape[1]>im.shape[0]: return None
    im=im[:,:,:3]
    return im[71:2149,71:1561]
def grad(g):
    g=cv2.GaussianBlur(g.astype(np.float32),(0,0),1.6); return np.minimum(cv2.magnitude(cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)),220)
def gray(im,dark,inv): return (im.min(axis=2) if dark else im.max(axis=2)).astype(np.float32)
def place(S,O,box,hide,m=14,scales=(.994,.997,1,1.003,1.006)):
    """affine-free placing of our region on the scan: returns scale and offset so that scan(x,y)=c+(ours-c)*s+d"""
    x0,y0,x1,y1=box; go=grad(cv2.cvtColor(O[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)); ms=np.ones(go.shape,np.float32)
    for a,b,c,d in ((int(v) for v in h_) for h_ in hide): ms[max(0,b-y0):max(0,d-y0),max(0,a-x0):max(0,c-x0)]=0
    Y0=max(0,y0-m);X0=max(0,x0-m); gs=grad(cv2.cvtColor(S[Y0:y1+m,X0:x1+m],cv2.COLOR_BGR2GRAY)); best=None; h,w=go.shape
    for s in scales:
        M=np.float32([[s,0,w/2*(1-s)],[0,s,h/2*(1-s)]]); t=cv2.warpAffine(go,M,(w,h)); q=(cv2.warpAffine(ms,M,(w,h))>.9).astype(np.float32); q[:2]=0;q[-2:]=0;q[:,:2]=0;q[:,-2:]=0
        # zero-mean weighted correlation
        t0=(t-(t*q).sum()/q.sum())*q; I=gs; n=q.sum()
        num=cv2.matchTemplate(I,t0,cv2.TM_CCORR); s1=cv2.matchTemplate(I,q,cv2.TM_CCORR); s2=cv2.matchTemplate(I*I,q,cv2.TM_CCORR); r=num/np.sqrt(np.maximum(s2-s1*s1/n,1)*(t0*t0).sum())
        _,mx,_,(px,py)=cv2.minMaxLoc(r)
        if best is None or mx>best[0]:
            f=lambda v,i: i+(v[i-1]-v[i+1])/(2*(v[i-1]-2*v[i]+v[i+1])) if 0<i<len(v)-1 else i
            best=(mx,s,f(r[py],px)+X0-x0,f(r[:,px],py)+Y0-y0)
    mx,s,dx,dy=best; cx,cy=(x0+x1)/2,(y0+y1)/2
    return dict(r=float(mx),s=s,inv=lambda x,y:((x-dx-cx)/s+cx,(y-dy-cy)/s+cy),M=np.float32([[s,0,cx*(1-s)+dx],[0,s,cy*(1-s)+dy]]),dx=dx,dy=dy)
def inkmap(g,dark,bgk=101):
    s=255-g if dark else g
    bg=cv2.medianBlur(np.clip(s,0,255).astype(np.uint8),bgk).astype(np.float32) if bgk else np.full_like(s,np.median(s)); ik=np.percentile(s,1.); return (bg-s)/np.maximum(bg-ik,40)
def comps(b,minarea=40):
    n,l,st,_=cv2.connectedComponentsWithStats(b.astype(np.uint8),connectivity=4); C=[[int(a) for a in (x,y,x+w,y+h,ar)] for x,y,w,h,ar in st[1:] if ar>=minarea]; return sorted(C)
def edges(d,x0,y0,x1,y1,l=.5):
    """sub-pixel ink box of one cluster in ink map d"""
    s=d[max(0,y0-4):y1+4,max(0,x0-4):x1+4]; c=s.max(0); r=s.max(1)
    def e(v,o):
        k=np.where(v>l)[0]
        if not len(k): return None
        a,b=k[0],k[-1]; p=a-(v[a]-l)/(v[a]-v[a-1]) if a else a; q=b+(v[b]-l)/(v[b]-v[b+1]) if b<len(v)-1 else b
        return o+p+.5,o+q+.5
    X=e(c,max(0,x0-4));Y=e(r,max(0,y0-4)); return X and Y and (X[0],Y[0],X[1],Y[1])
