"""the destiny digits, from the averages of the discs; 12 px per card px"""
import tdraw; from tdraw import *
D=pickle.load(open('digs.pkl','rb')); A={}
for c in '0123456789':
    L=[(v,v['n']*(1 if k[0]=='dc' else .6)) for k,v in D.items() if k[1]=='destiny' and k[2]==c and v['n']>=2]
    if not L: print('none',c); continue
    L.sort(key=lambda x:-x[1]); acc=0;n=0;ref=None
    for v,k in L:
        a=np.clip(v['img'],-.1,1.1); H,Wd=a.shape; yy,xx=np.mgrid[:H,:Wd]; a=np.where((abs(xx-Wd/2)<(v['w']/2+3)*4)&(abs(yy-H/2)<(v['h']/2+3)*4),a,0).astype(np.float32); s=4/12/ (1 if ref is None else 1)
        q=cv2.warpAffine(a,np.float32([[s,0,-.5+s/2],[0,s,-.5+s/2]]),(Wd*3,H*3),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
        if ref is None: ref=q
        else:
            r=cv2.matchTemplate(cv2.copyMakeBorder(q,18,18,18,18,cv2.BORDER_CONSTANT),ref,cv2.TM_CCOEFF_NORMED); _,m,_,(x,y)=cv2.minMaxLoc(r); q=cv2.warpAffine(q,np.float32([[1,0,x-18],[0,1,y-18]]),ref.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); print(c,round(m,3),end=' ')
        acc=acc+q*k;n+=k
    A[c]=dict(img=acc/n,n=n)
tdraw.O=A; tdraw.LEV=[]; R={}
for c in A: R[c]=glyph(c,Lm=90 if c in '235689' else 70,tol=1.3 if c in '0235689' else 1.8)[0]
pickle.dump((A,R),open('dout.pkl','wb')); print({c:([len(s) for s in R[c]],A[c]['n']) for c in R})
T=[]
def show2():
    T=[]
    for c in sorted(R):
        im=cv2.cvtColor(np.uint8(255-np.clip(A[c]['img'],0,1)*130),cv2.COLOR_GRAY2BGR)
        for seg in R[c]:
            cv2.polylines(im,[np.int32(pts(seg)*16)],True,(0,0,230),3,cv2.LINE_AA,4)
            for s in seg: cv2.circle(im,tuple(np.int32(s[1])),7,(200,0,0),-1)
        T.append(cv2.resize(im[100:-100,180:-180],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
    cv2.imwrite('v1.png',np.vstack([np.hstack(T[i:i+4]+[np.full_like(T[0],255)]*(4-len(T[i:i+4]))) for i in(0,4,8)]))
show2()
