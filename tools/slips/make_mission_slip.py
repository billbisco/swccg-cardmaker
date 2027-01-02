"""Light Mission panel of the slips of Virtual Block 7 -> assets/frames/ls-mission-slip.png (STANDARD rev 122)
    python3 tools/slips/make_mission_slip.py VB7-02-Rebel_Aces-full-slip.png        (the wiki's 600 dpi slip, 1485 px wide)"""
import sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFilter
F=Path(__file__).resolve().parents[2]/'assets/frames'
S=cv2.imread(sys.argv[1])[:,:,::-1].astype(np.float32); H,W=S.shape[:2]
old=np.asarray(Image.open(F/'ls-mission.png').convert('RGBA')).astype(np.float32)
def noise(shape,ref):
    rng=np.random.default_rng(7); hp=ref-cv2.GaussianBlur(ref,(0,0),6); return hp
# 1 banner: letters and icon away: rows are nearly even along x, so clean columns (left part) are carried on, mirrored
y0,y1=1122,1214; x0,x1=176,1316; clean=S[y0:y1,190:590].copy(); tile=np.concatenate([clean,clean[:,::-1],clean,clean[:,::-1]],1)
lo=cv2.GaussianBlur(tile,(0,0),30); 
new=tile[:,:1290-560]; w=np.clip((np.arange(560,1290)-560)/26,0,1)[None,:,None]
S[y0:y1,560:1290]=S[y0:y1,560:1290]*(1-w)+new*w
# icon stood over the banner's lower and upper rim too (x 1198 to 1292)
for a,b in ((1108,1122),(1214,1232)):
    S[a:b,1190:1296]=S[a:b,1080:1186]
# 2 text box: ours, in the slip's tone
bx0,by0,bx1,by1=196,1246,1298,1856
i=old[1262:1962,318:1318,:3]; i=cv2.resize(i,(bx1-bx0,by1-by0),interpolation=cv2.INTER_AREA)
patch=S[1850-60:1850-8,760:1200].reshape(-1,3); med=np.median(S[1800:1850,300:1100].reshape(-1,3),0); i=i-np.median(i.reshape(-1,3),0)+med
m=Image.new('L',(W,H),0); ImageDraw.Draw(m).rectangle((bx0+6,by0+6,bx1-6,by1-6),fill=255); m=np.asarray(m.filter(ImageFilter.GaussianBlur(4))).astype(np.float32)/255
full=S.copy(); full[by0:by1,bx0:bx1]=i; S=S*(1-m[...,None])+full*m[...,None]
# 3 disc at the left (128,1275) and the mark (1367,1884): the paint beside them
tan=np.median(S[1300:1400,1330:1400].reshape(-1,3),0)
def patchc(cx,cy,r,sx,sy):
    yy,xx=np.ogrid[:H,:W]; al=np.clip(r-np.hypot(xx-cx,yy-cy),0,3)/3; T=np.roll(S,(cy-sy,cx-sx),(0,1)); return S*(1-al[...,None])+T*al[...,None]
S=patchc(128,1276,44,128,1510); 
pts=np.array([(1315,1888),(1367,1848),(1418,1888),(1367,1926)]); mk=np.zeros((H,W),np.uint8); cv2.fillPoly(mk,[pts],255); mk=cv2.GaussianBlur(cv2.dilate(mk,np.ones((9,9))),(0,0),2)/255.
S=S*(1-mk[...,None])+np.roll(S,90,0)*mk[...,None]
# panel, cut to its outline: rounded at the top
m=Image.new('L',(W*2,H*2),0); d=ImageDraw.Draw(m); d.rounded_rectangle((70*2,1064*2,1422*2,1945*2+300),150,fill=255); d.rectangle((0,1945*2,W*2,H*2),fill=0); m=m.resize((W,H),Image.LANCZOS)
out=np.zeros((2220,1632,4),np.float32); out[:1062]=old[:1062]; k=1343/1352.; DY=2075-1945
p=Image.fromarray(np.dstack([S,np.asarray(m)]).clip(0,255).astype(np.uint8),'RGBA'); base=Image.fromarray(out.astype(np.uint8),'RGBA')
base.alpha_composite(p,(144-70,DY)); 
base.save(F/'ls-mission-slip.png',optimize=True)
