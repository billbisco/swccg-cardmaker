import sys,pickle,json; sys.path[:0]=['/home/claude/text-font']; 
import draw; from draw import *; from outl import orient,area
A,_=pickle.load(open('dout.pkl','rb')); G=parse(open('src/letters_destiny.txt').read()); U_=652/676; draw.U=U_; const=dict(X=500,C=676,S=190,K=190,O=14,FW=2.0); J={}
import cv2
for c in sys.argv[1]:
    m=A[c]['img']; ys=np.where((m>.5).any(1))[0]; up=(ys[-1]+1-(0 if c in '147' or c=='2' else 14*U_))/12
    f=target(m,0,up=up,Uy=U_,sig=3); best=None
    for t in(1.,):
        r=fit(G[c],const,f,tight=t)
        if best is None or r[2][0]<best[2][0]: best=r
    g,p,e=best; print(c,'rms %.1f max %.1f units'%e,flush=True); J[c]=[[(s[0],*[q+[0,p[-1]*100] for q in s[1:]]) for s in ct] for ct in g.segs(p[:-1])]
pickle.dump(J,open('dfit_%s.pkl'%sys.argv[1],'wb'))
T=[]
for c in J:
    m=A[c]['img']; im=cv2.cvtColor(np.uint8(255-np.clip(m,0,1)*130),cv2.COLOR_GRAY2BGR); ys,xs=np.where(m>.5); up=(ys.max()+1-(0 if c in '1472' else 14*U_))
    for ct in J[c]:
        P=np.vstack([np.vstack(s[1:]) if s[0]=='L' else bz(s,np.linspace(0,1,24)) for s in ct]); Q=np.c_[P[:,0]*U_+xs.min(),up-P[:,1]*U_]; cv2.polylines(im,[np.int32(Q*16)],True,(0,0,230),3,cv2.LINE_AA,4)
    T.append(cv2.resize(im[100:-100,180:-180],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))

