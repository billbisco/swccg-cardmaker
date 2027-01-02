"""destiny, deploy and forfeit digits: box of the ink, ours against the print"""
import sys; from cmpc import *; import collections
REG={'destiny':((1215,95,1380,265),(1250,135,1345,225),True),'deploy':((95,1735,260,1860),(134,1756,206,1842),False),'forfeit':((95,1840,260,1965),(134,1864,206,1950),True)}
def dig(im,box,white):
    x0,y0,x1,y1=box; g=(im.min(axis=2) if white else im.max(axis=2))[y0:y1,x0:x1].astype(np.float32); s=255-g if white else g
    bg=np.percentile(s,80);ik=np.percentile(s,3)
    if bg-ik<60: return None
    d=cv2.GaussianBlur((bg-s)/(bg-ik),(0,0),.8); C=[c for c in comps(d>.5,120) if c[0]>1 and c[1]>1 and c[2]<x1-x0-1 and c[3]<y1-y0-1 and c[3]-c[1]>30]
    if not C: return None
    E=[edges(d,*c[:4]) for c in C]; return min(e[0] for e in E)+x0,min(e[1] for e in E)+y0,max(e[2] for e in E)+x0,max(e[3] for e in E)+y0,len(C)
if __name__=='__main__':
    D=collections.defaultdict(list)
    for src in('dc','pc'):
        for k in P[src]:
            o=ours(k); s=orig(src,k) if o is not None else None
            if s is None: continue
            sp=json.load(open(f'{RD}/{k}.json')); v=ID[src][k]
            for f,(reg,box,w) in REG.items():
                val=str(sp.get(f) or '') 
                if not re.fullmatch(r'\d',val): continue
                a=dig(s,box,w); b=dig(o,box,w)
                if not a or not b or a[4]!=b[4]: continue
                p=place(s,o,reg,[(min(a[0],b[0])-7,min(a[1],b[1])-7,max(a[2],b[2])+7,max(a[3],b[3])+7)]); x0,y0=p['inv'](a[0],a[1]); x1,y1=p['inv'](a[2],a[3])
                if p['r']<.45: continue
                D[(f,src,v['side'])].append((k,val,b[0]-x0,b[2]-x1,b[1]-y0,b[3]-y1,b[2]-b[0],x1-x0,b[3]-b[1],y1-y0,v['type'],p['r']))
    json.dump([(k,v) for k,v in D.items()],open('nums.json','w'),default=float)
    for k,v in sorted(D.items()):
        m=np.array([x[2:10] for x in v]); q=np.median(m,0); print(*k,len(v),'x0 %+.1f x1 %+.1f top %+.1f base %+.1f  w %.1f/%.1f h %.1f/%.1f'%tuple(q),'centre dx %+.1f (sd %.1f) dy %+.1f (sd %.1f)'%(np.median((m[:,0]+m[:,1])/2),np.std((m[:,0]+m[:,1])/2),np.median((m[:,2]+m[:,3])/2),np.std((m[:,2]+m[:,3])/2)),'w ratio %.3f'%np.median(m[:,4]/m[:,5]))
        by=collections.defaultdict(list)
        for x in v: by[x[1]].append(x)
        print('   ',' '.join(f"{d}:{np.median([x[6] for x in l]):.0f}/{np.median([x[7] for x in l]):.0f}({len(l)})" for d,l in sorted(by.items())))
        bt=collections.defaultdict(list)
        for x in v: bt[x[10]].append(((x[2]+x[3])/2,(x[4]+x[5])/2))
        print('   ',' '.join(f"{t}:{np.median([a for a,_ in l]):+.1f},{np.median([a for _,a in l]):+.1f}({len(l)})" for t,l in bt.items()))
