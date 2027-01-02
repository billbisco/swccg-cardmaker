"""pool the averages of a rare character over the four sets of pictures, brought to one size and one edge level"""
import pickle,cv2,numpy as np,sys
def mix(sets,base,chars,out,rot=(),pre=''):
    """sets: (file, em, up, Uy, lvl); base em, up, Uy"""
    EM,UP,UY=base; A=[(pickle.load(open(f,'rb')),e,u,y,l) for f,e,u,y,l in sets]; O={}
    for c in chars:
        T=[]
        src=[(c,0)]+([(rot[c],1)] if c in rot else [])
        for ch,ro in src:
            for R,e,u,y,l in A:
                q=pre+ch
                if q not in R: continue
                m=R[q]['img'].astype(np.float32); n=R[q]['n']; w=R[q]['w']; W=int(w*12*EM/e); H=88*12
                b=(m>.3).astype(np.uint8); nn,lab,st,_=cv2.connectedComponentsWithStats(b); ma=np.zeros(b.shape,np.uint8)
                for i in range(1,nn):
                    if (st[i][0]<5 or st[i][0]+st[i][2]>b.shape[1]-5) and st[i][4]>60: ma|=(lab==i).astype(np.uint8)
                m=np.where(cv2.dilate(ma,np.ones((25,25),np.uint8))>0,0,m).astype(np.float32); sx=EM/e; sy=UY/y     # output px per input px
                M=np.float32([[sx,0,0],[0,sy,(UP-u*sy)*12]])
                m=cv2.warpAffine(m,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=0)
                if ro:
                    # turn about the middle of the capitals' height
                    m=m[::-1,::-1]; yc=UP*12-353*UY; sh=2*yc-H+1; m=cv2.warpAffine(m,np.float32([[1,0,0],[0,1,sh]]),(W,H),borderValue=0)
                m=np.clip((m-l)/(2*min(l,1-l))+.5,-.3,1.3); T.append((m,n,W))
        if not T: continue
        W=max(t[2] for t in T); ref=None; acc=0;N=0
        for m,n,w in sorted(T,key=lambda t:-t[1]):
            m=cv2.copyMakeBorder(m,0,0,40+(W-w)//2,40+W-w-(W-w)//2,cv2.BORDER_CONSTANT,value=0)
            if ref is None: ref=m.copy()
            else:
                r=cv2.matchTemplate(cv2.copyMakeBorder(m,30,30,30,30,cv2.BORDER_CONSTANT,value=0),ref,cv2.TM_CCORR_NORMED); _,mx,_,(dx,dy)=cv2.minMaxLoc(r)
                if mx<(.93 if len(src)>1 else .84): continue
                m=cv2.warpAffine(m,np.float32([[1,0,30-dx],[0,1,30-dy]]),(m.shape[1],m.shape[0]))
            acc=acc+m*min(n,40); N+=n; ND=(acc if 0 else 0)
            wt=min(n,40); O.setdefault(c,[0]); O[c][0]+=wt
            if len(O[c])==1: O[c].append(m*wt)
            else: O[c][1]=O[c][1]+m*wt
        im=O[c][1]/O[c][0]; O[c]=dict(img=im.astype(np.float16),n=N,w=im.shape[1]/12,up=UP)
    pickle.dump(O,open(out,'wb')); print({c:v['n'] for c,v in O.items()}); return O
if __name__=='__main__':
    O=mix([('reg.pkl',63.,62.24,.7485,.53),('reg_inv.pkl',63.,62.45,.751,.45),('pc_reg.pkl',60.8,62.2,.737,.5),('pc_reg_inv.pkl',60.8,62.2,.737,.5)],(63.,62.24,.7485),list('0123456789QZzK/!?“”‘•XJN&#°;V'),'mix_reg.pkl',rot={'9':'6','6':'9'})
    mix([('lore.pkl',52.5,62.545,.6976,.5),('lore_inv.pkl',52.5,62.87,.7015,.42),('pc_lore.pkl',51.1,62.6,.705,.48)],(52.5,62.545,.6976),list('0123456789QZzK/!?“”‘XJNVUWGYA,.:;-q'),'mix_lore.pkl',rot={'9':'6','6':'9'})
