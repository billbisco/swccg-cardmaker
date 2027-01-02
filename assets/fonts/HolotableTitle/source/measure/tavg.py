"""average of every title letter over its printings + our glyph through the same blur, registered"""
import json,cv2,numpy as np,sys,collections,pickle,random
from PIL import Image,ImageDraw,ImageFont
TF='/home/claude/text-font/'
def rd(p):
    im=cv2.imread(p)
    return cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC) if im is not None and im.shape[1]<1200 and im.shape[0]<1200 else im
Z=6;EM=81.;UP,DN=72,26
def sub(f,i):
    if 0<i<len(f)-1:
        d=f[i-1]-2*f[i]+f[i+1]; return i+(f[i-1]-f[i+1])/(2*d) if d else i
    return i
def reg(a,tpl,p):
    r=cv2.matchTemplate(a,tpl,cv2.TM_CCOEFF_NORMED); _,mx,_,(px,py)=cv2.minMaxLoc(r); return mx,sub(r[py],px)-p,sub(r[:,px],py)-p
def sh(a,dx,dy): return cv2.warpAffine(a,np.float32([[1,0,dx],[0,1,dy]]),a.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
def run(SRC,inv,maxn=150):
    D=TF+('pc/' if SRC=='pc' else ''); idx=json.load(open(D+'idx.json')); R=json.load(open(SRC+'-align.json')); S=collections.defaultdict(list); random.seed(1)
    for k,o in R.items():
        for l in o:
            if l['inv']!=inv or l['res']>1.6 or not 76<l['em']<88: continue
            if idx[k]['type'] in('Starship',): continue   # italics
            for i,cs,x0,x1,t,b in l['c']:
                if len(cs)==1: S[cs].append((k,l,x0,x1))
    by=collections.defaultdict(list)
    for c,v in S.items():
        random.shuffle(v)
        for s in v[:maxn]: by[s[0]].append((c,s))
    W={c:int(np.median([(s[3]-s[2])*EM/s[1]['em'] for s in v]))+14 for c,v in S.items()}; T=collections.defaultdict(list)
    for k,v in by.items():
        im=rd(D+'scans/'+idx[k]['scan']); g=(im.min(axis=2) if inv else im.max(axis=2)).astype(np.float32)
        if inv: g=255-g
        for c,(_,l,x0,x1) in v:
            q=EM/l['em']; cx=(x0+x1)/2; b=l['k']*cx+l['b']; w=W[c]; s=1/(Z*q)
            M=np.array([[s,0,cx-w/2/q+.5*s-.5],[l['k']*s,s,b-UP/q-l['k']*w/2/q+.5*s-.5]])
            xa,ya=int(cx-w/2/q)-6,int(b-UP/q)-6; cr=g[max(0,ya):ya+int((UP+DN)/q)+14,max(0,xa):xa+int(w/q)+14].astype(np.uint8).copy(); M[0,2]-=max(0,xa); M[1,2]-=max(0,ya)
            T[c].append((cr,M,w,l['ik'],k))
    out={}
    for c,v in T.items():
        raw=[]
        for cr,M,w,ik0,k in v:
            d=cv2.warpAffine(cr.astype(np.float32),M,(w*Z,(UP+DN)*Z),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
            bg=np.percentile(d,85); ik=np.percentile(d,2) if c not in '.,-•’!' else ik0; raw.append(np.float16((bg-d)/max(bg-ik,30)))
        A=[cv2.GaussianBlur(a.astype(np.float32),(0,0),3) for a in raw]; m=np.median(A[:60],0); p=3*Z
        for it in range(3):
            q=[reg(a,m[p:-p,p:-p],p) for a in A]; s=np.array([x[0] for x in q]); ok=s>max(.75,np.median(s)-3*1.48*np.median(abs(s-np.median(s)))-.01)
            if not ok.any(): ok[np.argmax(s)]=True
            acc=np.zeros_like(m,np.float64)
            for a,x,o in zip(A,q,ok):
                if o: acc+=sh(a,x[1],x[2])
            m=(acc/ok.sum()).astype(np.float32)
        v0=np.median([x[1:] for x,o in zip(q,ok) if o],0); acc=np.zeros_like(m,np.float64)
        for a,x,o in zip(raw,q,ok):
            if o: acc+=sh(a.astype(np.float32),x[1]-v0[0],x[2]-v0[1])
        out[c]=dict(img=(acc/ok.sum()).astype(np.float16),n=int(ok.sum()),of=len(v)); del raw,A
    pickle.dump(out,open(f'{SRC}-{"dark" if inv else "light"}.pkl','wb')); print(SRC,inv,len(out),{c:r['n'] for c,r in sorted(out.items())})
if __name__=='__main__':
    for inv in(False,True): run(sys.argv[1],inv)
