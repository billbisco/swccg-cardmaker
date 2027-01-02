"""our glyph against the average print: registered, sub-pixel outline distance in card px"""
import pickle,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from tavg import reg,sh
from scipy.ndimage import distance_transform_edt as edt
A='cm/assets/fonts/'; TT=A+'HolotableTitle/HolotableTitle-Regular.otf'; NX=A+'HolotableNumbers/HolotableNumbers-Extended.otf'
BL=.74
def raster(ch,font,px,shape,z,sig,sy=1.,sx=1.):
    S=3; f=ImageFont.truetype(font,int(round(px*z*S))); H,W=shape; im=Image.new('L',(W*S,H*S),0); d=ImageDraw.Draw(im); b=f.getbbox(ch,anchor='ls'); d.text(((W*S-(b[0]+b[2]))/2,H*S*BL),ch,font=f,fill=255,anchor='ls'); g=np.array(im.resize((W,H),Image.BOX),np.float32)/255
    if sx!=1 or sy!=1: g=cv2.warpAffine(g,np.float32([[sx,0,W/2*(1-sx)],[0,sy,H*BL*(1-sy)]]),(W,H),flags=cv2.INTER_AREA)
    return cv2.GaussianBlur(g,(0,0),sig*z)
def box(m):
    b=m>.5; 
    if not b.any(): return (0,0,0,0)
    x=np.where(b.any(0))[0];y=np.where(b.any(1))[0]; return x[0],y[0],x[-1]+1,y[-1]+1
def clean(m):
    n,l,st,_=cv2.connectedComponentsWithStats((m>.5).astype(np.uint8)); H,W=m.shape; c=W/2; keep=np.zeros_like(m,bool)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if x>1 and x+w<W-1 and a>30: keep|=l==i
    return keep
def cmp(p,ch,font,px,z,sig,sy=1.,sx=1.):
    o=raster(ch,font,px,p.shape,z,sig,sy,sx); pad=5*z; ob=box(o); t=o[max(0,ob[1]-2*z):ob[3]+2*z,max(0,ob[0]-z):ob[2]+z]
    P=cv2.copyMakeBorder(p.astype(np.float32),pad,pad,pad,pad,cv2.BORDER_REPLICATE); O=cv2.copyMakeBorder(o,pad,pad,pad,pad,cv2.BORDER_CONSTANT)
    r=cv2.matchTemplate(P,t,cv2.TM_CCOEFF_NORMED); _,mx,_,(x,y)=cv2.minMaxLoc(r); dx=x-(max(0,ob[0]-z)+pad); dy=y-(max(0,ob[1]-2*z)+pad)
    O=cv2.warpAffine(O,np.float32([[1,0,dx],[0,1,dy]]),O.shape[::-1]); a=clean(P); b=O>.5
    if not a.any() or not b.any(): return None
    ea=a&~cv2.erode(a.astype(np.uint8),np.ones((3,3))).astype(bool); eb=b&~cv2.erode(b.astype(np.uint8),np.ones((3,3))).astype(bool)
    d=np.r_[edt(~ea)[eb],edt(~eb)[ea]]/z; ba,bb=box(a.astype(float)),box(b.astype(float))
    return dict(ncc=float(mx),p95=float(np.percentile(d,95)),mx=float(d.max()),w=(bb[2]-bb[0])/z-(ba[2]-ba[0])/z,h=(bb[3]-bb[1])/z-(ba[3]-ba[1])/z,area=float(b.sum()/a.sum()),P=P,O=O,a=a,b=b)
def tile(q,lab,S=150):
    P=np.clip(q['P'],0,1);O=np.clip(q['O'],0,1); R=np.dstack([np.where(q['b'],60,255),np.where(q['a']&q['b'],60,np.where(q['a']^q['b'],120,255)),np.where(q['a'],60,255)]).astype(np.uint8)
    # blue-ish = only print, red-ish = only ours
    R[:]=255; R[q['a']&q['b']]=(70,70,70); R[q['a']&~q['b']]=(230,120,0); R[q['b']&~q['a']]=(0,0,230)
    T=[cv2.cvtColor(np.uint8(255-255*P),cv2.COLOR_GRAY2BGR),cv2.cvtColor(np.uint8(255-255*O),cv2.COLOR_GRAY2BGR),R]; k=S/P.shape[0]; T=[cv2.resize(t,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) for t in T]; t=np.hstack(T)
    W=max(190,t.shape[1]+6); c=np.full((S+24,W,3),255,np.uint8); c[24:,:t.shape[1]]=t; cv2.putText(c,lab,(2,15),0,.42,(0,0,0),1,cv2.LINE_AA); return c
def sheet(tiles,fn,W=1700):
    rows=[];r=[];w=0
    for t in tiles:
        if w+t.shape[1]>W: rows.append(r);r=[];w=0
        r.append(t);w+=t.shape[1]
    rows.append(r); cv2.imwrite(fn,np.vstack([cv2.copyMakeBorder(np.hstack(r),0,4,0,W-sum(t.shape[1] for t in r),cv2.BORDER_CONSTANT,value=(255,255,255)) for r in rows]))
if __name__=='__main__':
    import sys
    G={s:pickle.load(open(s+'.pkl','rb')) for s in('dc-light','dc-dark','pc-light','pc-dark')}; M={}
    for s,g in G.items():
        for c,v in g.items(): M[(s,c)]=dict(cmp(v['img'].astype(np.float32),c,TT,81.,6,.9 if s[:2]=='dc' else 1.1) or {},n=v['n'])
    for s in G:
        q=[m for (a,c),m in M.items() if a==s and 'ncc' in m and m['n']>5]; print(s,len(q),'ncc %.3f p95 %.2f w %+.2f h %+.2f area %.3f'%tuple(np.median([m[k] for m in q]) for k in('ncc','p95','w','h','area')))
    cs=sorted({c for _,c in M}); T=[]; out=[]
    for c in cs:
        l=[(s,M[(s,c)]) for s in G if (s,c) in M and 'ncc' in M[(s,c)]]
        if not l: continue
        w=np.array([m['n'] for _,m in l]); f=lambda k: float(np.average([m[k] for _,m in l],weights=w)); out.append((f('p95'),c,w.sum(),f('mx'),f('w'),f('h'),f('area')))
        b=max(l,key=lambda x:(x[1]['n'] if x[0][:2]=='dc' else x[1]['n']*.4)); T.append((f('p95'),tile(b[1],f"{c if ord(c)<128 else hex(ord(c))} {b[0]} n{b[1]['n']} p95 {b[1]['p95']:.1f}")))
    out.sort(reverse=True); print('char n p95 max dw dh area'); print('\n'.join('%s %d %.2f %.2f %+.1f %+.1f %.2f'%(c,n,p,mx,w,h,a) for p,c,n,mx,w,h,a in out)); sheet([t for _,t in sorted(T,key=lambda x:-x[0])],'title-glyphs.png')
