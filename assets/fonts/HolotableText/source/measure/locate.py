"""find each known printed line of a card in its scan: (field, line no, text, box)"""
import json,cv2,numpy as np,pytesseract,difflib,sys,os
from multiprocessing import Pool
os.environ['OMP_THREAD_LIMIT']='1'
import os
DS=os.environ.get('DS','')
def rd(p):
    im=cv2.imread(p)
    return cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC) if im is not None and im.shape[1]<1200 and im.shape[0]<1200 else im
idx=json.load(open(DS+'idx.json'))
def norm(s): return ''.join(c.lower() for c in s if c.isalnum())
def one(k):
    v=idx[k]; im=rd(DS+'scans/'+v['scan'])
    if im is None: return k,None
    g=im.max(axis=2); H,W=g.shape
    b=cv2.GaussianBlur(g,(0,0),2.2)
    top=int(H*(.1 if 'slip' not in DS else 0)); d=pytesseract.image_to_data(b[top:],config='--psm 11 --dpi 600',output_type=pytesseract.Output.DICT)
    L={}
    for i,t in enumerate(d['text']):
        if t.strip(): L.setdefault((d['block_num'][i],d['par_num'][i],d['line_num'][i]),[]).append((t,d['left'][i],d['top'][i]+top,d['width'][i],d['height'][i]))
    O=[(norm(''.join(w[0] for w in ws)),min(w[1] for w in ws),min(w[2] for w in ws),max(w[1]+w[3] for w in ws),max(w[2]+w[4] for w in ws)) for ws in L.values()]
    out=[]
    for f in('lore','game_text'):
        for n,l in enumerate(v.get(f,[])):
            t=norm(l)
            if len(t)<4: continue
            best=max(O,key=lambda o:difflib.SequenceMatcher(None,t,o[0],autojunk=False).ratio(),default=None)
            if best:
                r=difflib.SequenceMatcher(None,t,best[0],autojunk=False).ratio()
                if r>.75: out.append((f,n,l,best[1:],round(r,3)))
    return k,out
if __name__=='__main__':
    ks=json.load(open(DS+'order.json')); ks=ks[:int(sys.argv[1])] if len(sys.argv)>1 else ks
    R={}
    with Pool(2) as p:
        for k,o in p.imap_unordered(one,ks): R[k]=o
    json.dump(R,open(DS+'lines.json','w'),ensure_ascii=False)
    a=sum(len(o or []) for o in R.values()); b=sum(len(idx[k].get(f,[])) for k in R for f in('lore','game_text')); print(len(R),a,b)
