"""average every character over its printed samples. canonical scale Z px per scan px; cap ~ 43.5*Z"""
import json,cv2,numpy as np,sys,collections,pickle,random
import os
DS=os.environ.get('DS','')
def rd(p):
    im=cv2.imread(p)
    return cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC) if im is not None and im.shape[1]<1200 and im.shape[0]<1200 else im
idx=json.load(open(DS+'idx.json')); R=json.load(open(DS+os.environ.get('AL','align.json')))
Z=12; z=4
def run(field,inv,EM,out,maxn=260,rows=(62,26),types=None):
    """EM: nominal em in scan px to which every card is scaled"""
    S=collections.defaultdict(list)
    for k,o in R.items():
        ls=[l for l in o if l['f']==field and l['inv']==inv and (types is None or idx[k]['type'] in types)]
        if not ls: continue
        em=float(np.median([l['em'] for l in ls]))
        if abs(em/EM-1)>.04: continue
        for li,l in enumerate(ls):
            if abs(l['em']/em-1)>.02 or l['res']>1.6: continue
            for i,cs,x0,x1,t,b in l['c']:
                if len(cs)==1 or (len(cs)==2 and cs[0] in '_*') or cs in('tt','ff','rf','ft','rv','ffi','fi','rt','fl','tf'): S[cs].append((k,em,l,x0,x1,i))
    bycard=collections.defaultdict(list); random.seed(1)
    for c,v in S.items():
        random.shuffle(v)
        for s in v[:maxn]: bycard[s[0]].append((c,s))
    W={c:int(np.median([ (s[4]-s[3])*EM/s[1] for s in v]))+12 for c,v in S.items()}
    T=collections.defaultdict(list)
    up,dn=rows
    for k,v in bycard.items():
        im=rd(DS+'scans/'+idx[k]['scan']); g=im.max(axis=2).astype(np.float32)
        if inv: g=255-g
        for c,(_,em,l,x0,x1,i) in v:
            q=EM/em; cx=(x0+x1)/2; by=l['k']*cx+l['b']; w=W[c]
            # output px (u,v) at z -> scan: x=cx+(u/z-w/2)/q , y=by+(v/z-up)/q + k*(dx)
            M=np.array([[1/(z*q),0,cx-w/2/q+ (0.5/z/q-.5)],[l['k']/(z*q),1/(z*q),by-up/q-l['k']*w/2/q+(0.5/z/q-.5)]],np.float64)
            d=cv2.warpAffine(g,M,(w*z,(up+dn)*z),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
            bg=l['bg']; ik=l['ik']; T[c].append((((bg-d)/(bg-ik)).astype(np.float16),(k,l['n'],i,cx,by,q,l['k'])))
    res={}
    for c,v in T.items():
        A=np.stack([cv2.GaussianBlur(a.astype(np.float32),(0,0),z*.7) for a,_ in v]).astype(np.float32); n=len(A); sh=np.zeros((n,2)); m=np.median(A,0); p=3*z
        okk=np.ones(n,bool)
        for it in range(4):
            tpl=m[p:-p,p:-p]; sc=np.zeros(n); D=[]
            for a in range(n):
                r=cv2.matchTemplate(A[a],tpl,cv2.TM_CCOEFF_NORMED); _,mx,_,(px,py)=cv2.minMaxLoc(r); sc[a]=mx
                def sub(f,i): 
                    if 0<i<len(f)-1:
                        d_=f[i-1]-2*f[i]+f[i+1]; return i+(f[i-1]-f[i+1])/(2*d_) if d_ else i
                    return i
                sh[a]=(sub(r[py],px)-p,sub(r[:,px],py)-p)
            okk=(sc>np.median(sc)-3*max(.01,np.median(abs(sc-np.median(sc)))*1.48))&(sc>.7)
            if okk.sum()<1: okk[np.argmax(sc)]=True
            acc=[cv2.warpAffine(A[a],np.float32([[1,0,sh[a][0]],[0,1,sh[a][1]]]),A[a].shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE) for a in np.where(okk)[0]]
            m=np.mean(acc,0)
        # mean vertical shift is kept out: baseline = the samples' own fit
        v0=np.median(sh[okk],0)
        h,w=m.shape
        raw=[cv2.warpAffine(v[a][0].astype(np.float32),np.float32([[z/Z,0,sh[a][0]-v0[0]+(z/Z-1)/2],[0,z/Z,sh[a][1]-v0[1]+(z/Z-1)/2]]),(w*Z//z,h*Z//z),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE) for a in np.where(okk)[0]]
        M=np.mean(raw,0)
        pos=[(*v[a][1][:3], v[a][1][3]+((sh[a][0]-v0[0])/z)/v[a][1][5], v[a][1][5]) for a in np.where(okk)[0]]
        res[c]=dict(img=M.astype(np.float16),n=int(okk.sum()),of=n,w=W[c],up=up,pos=pos,score=float(np.median(sc)))
    pickle.dump(res,open(out,'wb')); print(out,len(res),{c:r['n'] for c,r in res.items() if r['n']<12})
if __name__=='__main__':
    f,inv,em,out=sys.argv[1:5]; run(f,inv=='1',float(em),out)
