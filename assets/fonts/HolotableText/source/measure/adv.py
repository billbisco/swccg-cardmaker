"""advance widths and kerning from the registered positions: for each neighbouring pair (no blank between) distance of the glyph image centres"""
import pickle,json,sys,collections,numpy as np
def pairs(pk,al,field,inv,EM):
    R=pickle.load(open(pk,'rb')); A=json.load(open(al)); pos=collections.defaultdict(dict)
    for c,r in R.items():
        if len(c)==1:
            for k,n,i,x,q in r['pos']: pos[(k,n)][i]=(c,x,q)
    T={(k,l['n']):l['text'] for k,o in A.items() for l in o if l['f']==field and l['inv']==inv}
    D=collections.defaultdict(list)
    for key,d in pos.items():
        t=T.get(key)
        for i in d:
            for gap in(1,2):
                if i+gap in d and (gap==1 or t[i+1]==' '): D[(d[i][0],gap-1,d[i+gap][0])].append((d[i+gap][1]-d[i][1])*d[i][2])
    return {k:(float(np.median(v)),len(v)) for k,v in D.items()}
def solve(D,prior=None):
    """centre-to-centre distance = R[a] + L[b] (+ blank); R,L = half advances on either side of the image centre. Robust IRLS"""
    ch=sorted({k[0] for k in D}|{k[2] for k in D}); ix={c:i for i,c in enumerate(ch)}; n=len(ch)
    rows=[];y=[];w=[]
    for (a,sp,b),(v,m) in D.items():
        r=np.zeros(2*n+1); r[ix[a]]=1; r[n+ix[b]]=1; r[2*n]=sp; rows.append(r); y.append(v); w.append(min(m,20)**.5)
    X=np.array(rows);y=np.array(y);w=np.array(w); reg=np.zeros((1,2*n+1)); reg[0,ix['n']]=1; reg[0,n+ix['n']]=-1  # n is symmetric: free constant
    W=w.copy()
    for it in range(15):
        S=np.vstack([X*W[:,None],reg*100,1e-3*np.eye(2*n+1)]); s=np.linalg.lstsq(S,np.r_[y*W,0,np.zeros(2*n+1)],rcond=None)[0]; e=y-X@s; W=w/np.maximum(1,abs(e)/.25)
    return {c:(s[ix[c]],s[n+ix[c]]) for c in ch},s[2*n],{k:(float(v-(s[ix[k[0]]]+s[n+ix[k[2]]]+k[1]*s[2*n])),m) for (k,(v,m)) in D.items()}
if __name__=='__main__':
    pk,al,f,inv,em=sys.argv[1:6]; em=float(em); D=pairs(pk,al,f,inv=='1',em); s,sp,E=solve(D)
    W=json.load(open('cm/assets/fonts/HolotableText/source/pc_widths.json')); BE=W['regular']; K=W['kern_regular']
    print('space',round(sp/em*1000)); print(' '.join(f"{c}:{(a+b)/em*1000:.0f}/{BE.get(c,0):.0f}" for c,(a,b) in s.items()))
    r=[(a+b)/em*1000/BE[c] for c,(a,b) in s.items() if BE.get(c) and c.islower()]; print('ratio',np.median(r))
    print('kern', ' '.join(f"{a}{b}:{v/em*1000:.0f}({m}){round(K.get(a+b,0))}" for (a,g,b),(v,m) in sorted(E.items(),key=lambda x:-abs(x[1][0])) if m>=3 and not g and abs(v/em*1000)>9))
