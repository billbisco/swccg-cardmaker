"""crops of the deploy / forfeit / destiny digits from every picture -> averages"""
import json,cv2,numpy as np,re,collections,pickle,sys
from multiprocessing import Pool
from nums import dig,REG
TF='/home/claude/text-font/'; C={}
for s in('Light','Dark'):
    for c in json.load(open(f'cm/gempdata/{s}.json'))['cards']: C.setdefault(c['gempId'],c['front'])
def one(a):
    src,k,scan=a; im=cv2.imread((TF+'pc/' if src=='pc' else TF)+'scans/'+scan)
    if im is None or im.shape[1]>im.shape[0]: return []
    im=cv2.resize(im,(1490,2078),interpolation=cv2.INTER_AREA if im.shape[1]>1490 else cv2.INTER_CUBIC); o=[]
    for f,(_,box,w) in REG.items():
        v=str(C.get(k,{}).get(f,''))
        if re.fullmatch(r'\d(\.0)?',v):
            q=dig(im,box,w)
            if q and q[4]==1:
                cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2; W=48 if f=='destiny' else 26; H=40
                g=(im.min(axis=2) if w else im.max(axis=2)).astype(np.float32); p=cv2.warpAffine(g,np.float32([[.25,0,cx-W-.375],[0,.25,cy-H-.375]]),(W*8,H*8),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
                o.append((src,f,v[0],q[2]-q[0],q[3]-q[1],np.clip(p,0,255).astype(np.uint8),k))
    return o
if __name__=='__main__':
    I=json.load(open(TF+'idx.json')); J=json.load(open(TF+'pc/idx.json')); O=json.load(open(TF+'order.json')); import random; random.seed(3)
    L=[('dc',k,I[k]['scan']) for k in O if 1400<I[k]['w']<1600]+[('pc',k,v['scan']) for k,v in J.items()]; random.shuffle(L); D=collections.defaultdict(list)
    with Pool(2) as p:
        for o in p.imap_unordered(one,L[:1300],8):
            for s,f,v,w,h,im,k in o:
                if len(D[(s,f,v)])<80: D[(s,f,v)].append((w,h,im))
    R={}
    for key,l in D.items():
        w=np.median([x[0] for x in l]);h=np.median([x[1] for x in l]); l=[x for x in l if abs(x[0]-w)<4 and abs(x[1]-h)<4]
        if not l: continue
        A=[]
        for _,_,im in l:
            g=im.astype(np.float32); g=255-g if REG[key[1]][2] else g; c=g[40:-40,30:-30]; bg=np.percentile(c,90);ik=np.percentile(c,4); A.append((bg-g)/max(bg-ik,30))
        m=np.median(A[:40],0).astype(np.float32); q=12
        for _ in range(2):
            acc=np.zeros_like(m,np.float64)
            for a in A:
                r=cv2.matchTemplate(cv2.GaussianBlur(a,(0,0),2),m[q:-q,q:-q],cv2.TM_CCOEFF_NORMED); _,_,_,(px,py)=cv2.minMaxLoc(r); acc+=cv2.warpAffine(a,np.float32([[1,0,px-q],[0,1,py-q]]),a.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
            m=(acc/len(A)).astype(np.float32)
        R[key]=dict(img=m,n=len(A),w=float(w),h=float(h))
    pickle.dump(R,open('digs.pkl','wb')); print({k:(r['n'],round(r['w'],1),round(r['h'],1)) for k,r in sorted(R.items())})
