import json,sys
from cmpc import *
def tink(im,dark,X0=285,X1=1235,Y0=100,Y1=232):
    g=gray(im,dark,0)[Y0:Y1,X0:X1]; d=cv2.GaussianBlur(inkmap(g,dark),(0,0),.8); C=[c for c in comps(d>.5,20) if c[1]>10 and c[3]<Y1-Y0-8 and c[3]-c[1]<80 and c[2]-c[0]<330]
    B=[c for c in C if c[3]-c[1]>37]
    if len(B)<2: return None
    top=np.median([c[3] for c in B])-63;base=np.median([c[3] for c in B]); C=[c for c in C if c[1]>top-14 and c[3]<base+20 and (c[3]-c[1]>6)]
    # drop far specks at either end
    C.sort(); K=[C[0]]
    runs=[[C[0]]]
    for c in C[1:]:
        if c[0]-max(k[2] for k in runs[-1])>60: runs.append([c])
        else: runs[-1].append(c)
    C=max(runs,key=lambda r:sum(c[4] for c in r)); E=[edges(d,*c[:4]) for c in C]; E=[e for e in E if e]
    bb=np.median([e[3] for e in E if e[3]-e[1]>37]); T=[e for e in E if 57<e[3]-e[1]<72 and abs(e[3]-bb)<4]; XH=[e for e in E if 38<e[3]-e[1]<52 and abs(e[3]-bb)<4]
    if not T: return None
    return dict(x0=min(e[0] for e in E)+X0,x1=max(e[2] for e in E)+X0,top=float(np.median([e[1] for e in T]))+Y0,base=float(np.median([e[3] for e in T]))+Y0,xh=float(np.median([e[3]-e[1] for e in XH])) if len(XH)>1 else None,n=len(E),f=(E[0][0]+X0,E[0][3]-E[0][1]),d=d)
def one(src,k,d=RD):
    o=ours(k,d); s=orig(src,k) if o is not None else None
    if s is None: return None
    dark=ID[src][k]['side']=='Dark'; a=tink(s,dark); b=tink(o,dark)
    if not a or not b: return None
    hide=[(int(min(a['x0'],b['x0']))-14,int(min(a['top'],b['top']))-18,int(max(a['x1'],b['x1']))+14,int(max(a['base'],b['base']))+22)]
    p=place(s,o,(90,70,1400,270),hide); q=p['inv']; x0,t=q(a['x0'],a['top']);x1,ba=q(a['x1'],a['base'])
    sp=json.load(open(f'{RD}/{k}.json')); return dict(k=k,src=src,side=ID[src][k]['side'],type=ID[src][k]['type'],title=ID[src][k]['title'],r=p['r'],s=p['s'],print=[x0,t,x1,ba],ours=[b['x0'],b['top'],b['x1'],b['base']],n=(a['n'],b['n']),xh=(b['xh'],a['xh'] and a['xh']/p['s']))
if __name__=='__main__':
    R=[]
    for src in('dc','pc'):
        for k in P[src]:
            if os.path.exists(f'{RD}/{k}.png'):
                try: q=one(src,k)
                except Exception as e: print(k,e); continue
                if q:
                    R.append(q); a,b=q['ours'],q['print']; print(src,k.ljust(7),q['title'][:30].ljust(30),q['side'][:1],q['type'][:6],'r%.2f s%g'%(q['r'],q['s']),'x0 %+.1f x1 %+.1f top %+.1f base %+.1f | w %.0f print %.0f (%.3f) cap %.1f print %.1f'%(a[0]-b[0],a[2]-b[2],a[1]-b[1],a[3]-b[3],a[2]-a[0],b[2]-b[0],(a[2]-a[0])/(b[2]-b[0]),a[3]-a[1],b[3]-b[1]),'xh',q['xh'] and [v and round(v,1) for v in q['xh']],q['n'])
    json.dump(R,open('titles.json','w'),ensure_ascii=False,default=float)
