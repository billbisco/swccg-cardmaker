"""stat labels, type lines and stat values: words read by OCR, letters taken apart where the count agrees"""
import json,cv2,numpy as np,pytesseract,sys,os,re
from multiprocessing import Pool
from align import clusters,rd,DS
os.environ['OMP_THREAD_LIMIT']='1'
idx=json.load(open(DS+'idx.json')); C={}
for s in('Light','Dark'):
    for c in json.load(open(f'cm/gempdata/{s}.json'))['cards']: C.setdefault(c['gempId'],c)
LAB={'POWER':'power','ABILITY':'ability','MANEUVER':'maneuver','ARMOR':'armor','HYPERSPEED':'hyperspeed','LANDSPEED':'landspeed','FEROCITY':'ferocity'}
def ink(g,x0,x1,y0,y1):
    s=g[y0:y1,x0:x1].astype(np.float32); bg=np.median(s); lo,hi=np.percentile(s,1),np.percentile(s,99); inv=hi-bg>bg-lo
    if inv: s=255-s; bg=255-bg; ik=255-hi
    else: ik=lo
    if bg-ik<60: return None
    b=(cv2.GaussianBlur((bg-s)/(bg-ik),(0,0),1.)>.55).astype(np.uint8); return inv,bg,ik,clusters(b,40)
def one(k):
    im=rd(DS+'scans/'+idx[k]['scan']); out=[]
    if im is None or im.shape[0]<im.shape[1]: return k,out
    H,W=im.shape[:2]; src=im.max(axis=2); a,b=int(H*.63),int(H*.80); seen=set()
    z=cv2.GaussianBlur(src[a:b],(0,0),2.)
    for img in(z,255-z):
        d=pytesseract.image_to_data(img,config='--psm 11 --dpi 600',output_type=pytesseract.Output.DICT)
        for i,t in enumerate(d['text']):
            t=t.strip('.:,|[]()')
            if not re.fullmatch('[A-Z]{3,}',t) or float(d['conf'][i])<80: continue
            x0,y0,w,h=d['left'][i],d['top'][i]+a,d['width'][i],d['height'][i]
            if not 28<h<58 or (t,x0//40) in seen: continue
            seen.add((t,x0//40)); X0=max(0,x0-12); Y0=max(0,y0-14); r=ink(src,X0,min(W,x0+w+12),Y0,min(H,y0+h+14))
            if not r: continue
            inv,bg,ik,cl=r; cl=[c for c in cl if c[3]-c[2]>h*.6]
            if len(cl)!=len(t): continue
            fx=[((c[0]+c[1])/2+X0,c[3]+Y0,c[2]+Y0) for c,ch in zip(cl,t) if ch in 'AEFHIKLMNPRTXZ']
            if len(fx)<2: continue
            sl=np.polyfit([f[0] for f in fx],[f[1] for f in fx],1) if fx[-1][0]-fx[0][0]>60 else (0,np.mean([f[1] for f in fx]))
            if abs(sl[0])>.03: sl=(0,np.mean([f[1] for f in fx]))
            cap=float(np.median([sl[0]*f[0]+sl[1]-f[2] for f in fx])); lab=t in LAB
            e=dict(f='label' if lab else 'type',n=len(out),text=t,em=cap/.706,res=0.,k=float(sl[0]),b=float(sl[1]),bg=float(bg),ik=float(ik),inv=bool(inv),c=[[j,ch,int(c[0]+X0),int(c[1]+X0),int(c[2]+Y0),int(c[3]+Y0)] for j,(c,ch) in enumerate(zip(cl,t))])
            out.append(e)
            v=str((C.get(k,{}).get('front') or {}).get(LAB.get(t,''),'')) if lab else ''
            if re.fullmatch(r'\d',v):
                xr=x0+w+6; r=ink(src,xr,min(W,xr+150),Y0,min(H,y0+h+14))
                if r:
                    cc=[c for c in r[3] if cap*.8<c[3]-c[2]<cap*1.25 and 10<c[1]-c[0] and c[1]<146]
                    if cc: c=cc[0]; out.append(dict(f='num',n=len(out),text=v,em=cap/.706,res=0.,k=e['k'],b=e['b'],bg=float(r[1]),ik=float(r[2]),inv=bool(r[0]),c=[[0,v,int(c[0]+xr),int(c[1]+xr),int(c[2]+Y0),int(c[3]+Y0)]]))
    return k,out
if __name__=='__main__':
    ks=json.load(open(DS+'order.json'))
    with Pool(2) as p: R=dict(p.imap_unordered(one,ks))
    json.dump(R,open(DS+'bold.json','w'))
    import collections
    for f in('label','type','num'):
        q=[l for o in R.values() for l in o if l['f']==f]; print(f,len(q),'cap',np.percentile([l['em']*.706 for l in q],[5,50,95]).round(1) if q else '',collections.Counter(x[1] for l in q for x in l['c']))
