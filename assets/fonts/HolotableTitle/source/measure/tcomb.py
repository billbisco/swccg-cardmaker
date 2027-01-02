"""the four averages of each title letter in one; digits from the deploy / forfeit boxes. -> tcomb.pkl: 12 px per card px at em 81, baseline row 864"""
import pickle,cv2,numpy as np
G={s:pickle.load(open(s+'.pkl','rb')) for s in('dc-light','dc-dark','pc-light','pc-dark')}; W={'dc-light':1,'dc-dark':1,'pc-light':.5,'pc-dark':.5}
def reg(a,b):   # shift of a onto b (a padded)
    p=18; A=cv2.copyMakeBorder(a,p,p,p,p,cv2.BORDER_REPLICATE); h,w=b.shape; x0=max(0,(w-min(w,a.shape[1]))//2)
    t=b[40:-20,12:-12]; r=cv2.matchTemplate(A,t,cv2.TM_CCOEFF_NORMED); _,m,_,(x,y)=cv2.minMaxLoc(r); return m,x-p-12,y-p-40
O={}
for c in sorted({c for g in G.values() for c in g}):
    L=[(s,g[c]['img'].astype(np.float32),g[c]['n']*W[s]) for s,g in G.items() if c in g]; L.sort(key=lambda x:-x[2]); b=L[0][1]; w=max(x[1].shape[1] for x in L); acc=np.zeros((b.shape[0],w),np.float64); tot=np.zeros_like(acc); dy=0; n=0
    for s,a,k in L:
        d=w-a.shape[1]; a=cv2.copyMakeBorder(a,0,0,d//2,d-d//2,cv2.BORDER_CONSTANT,value=float('nan')); bb=cv2.copyMakeBorder(b,0,0,(w-b.shape[1])//2,w-b.shape[1]-(w-b.shape[1])//2,cv2.BORDER_REPLICATE); a0=np.nan_to_num(a,nan=0)
        m,x,y=reg(a0,bb) if s!=L[0][0] else (1,0,0)
        if m<.8 or abs(x)>12 or abs(y)>12: print('skip',c,s,round(m,2),x,y); continue
        M=np.float32([[1,0,x],[0,1,y]]); ok=cv2.warpAffine((~np.isnan(a)).astype(np.float32),M,(w,b.shape[0]),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP); q=cv2.warpAffine(a0,M,(w,b.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        acc+=q*k*ok; tot+=k*ok; dy+=y*k; n+=k
    I=(acc/np.maximum(tot,1e-6)).astype(np.float32); O[c]=dict(img=cv2.warpAffine(I,np.float32([[.5,0,-.25],[0,.5,-.25]]),(I.shape[1]*2,I.shape[0]*2),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE),n=n)
D=pickle.load(open('digs.pkl','rb'))
for c in '0123456789':
    L=[(v,v['n']*(1 if k[0]=='dc' else .5)) for k,v in D.items() if k[2]==c and k[1]!='destiny' and v['n']>=3]; L.sort(key=lambda x:-x[1]); acc=0;n=0; ref=None
    for v,k in L:
        a=np.clip(v['img'],-.1,1.1); H,Wd=a.shape; b=(a>.5); b[:, :int((Wd/2-(v['w']/2+4)*4))]=0; b[:,int(Wd/2+(v['w']/2+4)*4):]=0; b[:int(H/2-(v['h']/2+4)*4)]=0; b[int(H/2+(v['h']/2+4)*4):]=0
        ys=np.where(b.any(1))[0]; xs=np.where(b.any(0))[0]; h=ys[-1]+1-ys[0]; T=61.9*12 if c in '0368' else 61.4*12 if c in '259' else 60.9*12; s=h/T
        base=864+(6 if c in '035689' else 0); w=400; M=np.float32([[s,0,(xs[0]+xs[-1]+1)/2-w/2*s],[0,s,ys[-1]+1-base*s]]); q=cv2.warpAffine(np.where(cv2.dilate(b.astype(np.uint8),np.ones((9,9)))>0,a,0).astype(np.float32),M,(w,1176),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
        if ref is None: ref=q
        else:
            r=cv2.matchTemplate(cv2.copyMakeBorder(q,12,12,12,12,cv2.BORDER_CONSTANT),ref,cv2.TM_CCOEFF_NORMED); _,m,_,(x,y)=cv2.minMaxLoc(r); q=cv2.warpAffine(q,np.float32([[1,0,x-12],[0,1,y-12]]),(w,1176),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        acc=acc+q*k; n+=k
    O[c]=dict(img=(acc/n).astype(np.float32),n=n)
pickle.dump(O,open('tcomb.pkl','wb')); print(len(O),{c:round(v['n']) for c,v in O.items() if v['n']<8})
