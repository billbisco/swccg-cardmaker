"""Rev 114: how far our legal line stands from the Players Committee's, per template and wording: rows of the whole line laid over theirs.
usage: legal_line.py DIR card_labels.json     DIR: <id>.png (our card, 1632 x 2220) and <id>.json {"t": template, "pc": path of the PC's 745 px
picture, "boxes": the server's LAST_BOXES}. Prints samples, length ratio, px (master) our line has to go down, sideways, match."""
import sys;D=sys.argv[1]
import json,cv2,numpy as np,glob,os,collections,statistics as S
L=json.load(open(sys.argv[2]))["cards"];T=collections.defaultdict(list)
for f in sorted(glob.glob(D+"/*.json")):
    g=os.path.basename(f)[:-5];m=json.load(open(f));b=m["boxes"]["pieces"].get("copyright")
    if not m.get("pc") or not b: continue
    a=cv2.imread(f"{D}/{g}.png");s=cv2.warpAffine(cv2.imread(m["pc"]),np.float32([[2,0,70.5],[0,2,72.5]]),(1632,2220),flags=cv2.INTER_CUBIC)
    x,y,w,h=[int(v) for v in b];y0,y1=y-60,y+h+60
    if min(w,h)<20 or a.shape[0]!=2220: print("skip",g,b,a.shape); continue
    def prof(i,dx=0):   # rows of the line: how the letters alternate, seen in four thin columns so that worn paint counts less
        z=cv2.GaussianBlur(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY),(0,0),1.6)[y0:y1,x+dx:x+w+dx].astype(np.float32);n=z.shape[1]//4
        P=np.stack([z[:,k*n:(k+1)*n].mean(1) for k in range(4)]);return P-np.stack([np.convolve(p,np.ones(41)/41,"same") for p in P])
    A=prof(a);best=(-9,)
    for dx in(-4,-2,0,2,4):
        Q=prof(s,dx)
        for k in np.arange(.94,1.065,.005):
            c=(h/2+60);yy=np.arange(60,60+h)
            for d in range(-26,27):
                src=c+(yy-c)*k+d;R=np.stack([np.interp(src,np.arange(Q.shape[1]),q) for q in Q]);W=A[:,60:60+h];r=float((R*W).sum()/np.sqrt((R**2).sum()*(W**2).sum()+1e-9))
                if r>best[0]: best=(r,round(float(k),3),d,dx)
    K=(*best,g); c_=L.get(g,{}).get("copyright") or "";T[m["t"]+("|combo" if "lore" not in m["boxes"]["pieces"] else ""),"ARTWORK" if c_.startswith("ART") else "TM & (c) y" if c_.startswith("TM") else "(c) y" if c_[2:3].isdigit() else "(c) LUCASFILM"].append((*best,g))
O=[]
for (t,c),v in sorted(T.items()):
    v=[q for q in v if q[0]>.45] or v;O.append((t,c[:70],len(v),S.median(q[1] for q in v),S.median(q[2] for q in v),S.median(q[3] for q in v),round(S.median(q[0] for q in v),2),[(q[2],q[4]) for q in v][:5]))
for o in O: print(*o)

