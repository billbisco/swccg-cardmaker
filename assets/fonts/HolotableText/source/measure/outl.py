"""fitted letters -> outlines json (units 1000/em, baseline 0, x from the origin), side bearings from the printed spacing"""
import pickle,json,numpy as np,sys
from draw import *
from sb import sb
def area(ct):
    P=np.array([p for s in ct for p in ([s[1]] if s[0]=='L' else list(bz(s,np.linspace(0,1,12,endpoint=False))))]); x,y=P.T; return .5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y),P
def rev(ct): return [('L',s[2],s[1]) if s[0]=='L' else ('C',s[4],s[3],s[2],s[1]) for s in ct[::-1]]
def inside(p,P):
    x,y=p; r=False; n=len(P)
    for i in range(n):
        a,b=P[i],P[(i+1)%n]
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]: r=not r
    return r
def orient(cs):
    A=[area(c) for c in cs]; o=[]
    for i,c in enumerate(cs):
        d=sum(inside(A[i][1][0]+(0.01,0.01),A[j][1]) for j in range(len(cs)) if j!=i); want=-1 if d%2==0 else 1   # outer clockwise (TrueType)
        o.append(c if np.sign(A[i][0])==want else rev(c))
    return o
def shapes(st,xs=1.0):
    G=parse(open('src/letters.txt').read()); cf=json.load(open('faces.json'))[st]; F=pickle.load(open(f'fit_{st}.pkl','rb')); o={}
    for c in [g for g in G if '@' not in g]:
        g=Glyph(G.get(c+'@'+st,G[c]),cf['const']); p=F[c][0][:-1] if c in F else start_from(G[c],cf['const'],g,g.p0,{'Regular':[11,8],'Light':[30,24],'Bold':[-11,-4]}[st],width(g.segs(g.p0))) if c=='&' else start_from(G[c],cf['const'],g,g.p0,{'Light':[15,13],'Bold':[-20,-12]}[st],width(g.segs(g.p0))) if c=='#' and st!='Regular' else g.p0; cs=orient(g.segs(p)); m=min(area(x)[1][:,0].min() for x in cs)
        o[c]=[[(s[0],*[(q-[m,0])*[xs,1] for q in s[1:]]) for s in ct] for ct in cs]
    return o
def width(cs): return max(area(x)[1][:,0].max() for x in cs)
def bearings(o,sets,adv,over={}):
    B={}
    for c,cs in o.items():
        w=width(cs); A=adv.get(c); l=[(s[c][0],s[c][3][0]) for s in sets if c in s and s[c][3][0]>=4]; r=[(s[c][1],s[c][3][1]) for s in sets if c in s and s[c][3][1]>=4]
        f=lambda v:sum(a*min(n,30) for a,n in v)/sum(min(n,30) for a,n in v) if v else None
        L,Rr=f(l),f(r)
        if c in over: L=over[c]; A=A or 2*L+w
        elif A is None: A=(L+w+Rr) if L is not None and Rr is not None else None
        elif L is not None and Rr is not None: L+=(A-w-L-Rr)/2
        elif L is None and Rr is not None: L=A-w-Rr
        elif L is None: L=(A-w)/2
        B[c]=(L,A); 
    return B
if __name__=='__main__':
    F=json.load(open('faces.json'))['Regular']; W=json.load(open('cm/assets/fonts/HolotableText/source/pc_widths.json'))['regular']
    S=[sb('pc_reg.pkl','pc/align.json','game_text',False,60.8,dict(up=62.2,Uy=.747,lvl=.5))[0],sb('reg.pkl','align.json','game_text',False,63.0,F)[0],sb('reg_inv.pkl','align.json','game_text',True,63.0,{**F,**F['altcfg']})[0]]
    pickle.dump(S,open('sb_Regular.pkl','wb'))
    over={**{c:42 for c in 'bhiklmnpru'},**{c:35 for c in 'cdegoqé'},**{c:51 for c in 'BDEFHIKLMNPR'},'C':46,'G':45,'O':43.5,'Q':43.5,'U':49,'T':9.5,'V':3,'A':4,'Y':2,'0':27.5,'5':28,'7':22,'4':20,'‘':39,'’':39,'‘':39,'v':4,'w':5,'x':7,'y':8,'/':7,'+':31,'!':60,':':82,';':81,'X':8,'W':0}
    o=shapes('Regular'); B=bearings(o,S,W,over); J={}
    for c,cs in o.items():
        J[c]=dict(adv=round(W.get(c,B[c][1])),lsb=round(B[c][0],1),ct=[[[s[0]]+[round(float(v),1) for q in s[1:] for v in q] for s in ct] for ct in cs]); print(c,J[c]['adv'],J[c]['lsb'],end=' | ')
    json.dump(J,open('src/Regular.json','w'),ensure_ascii=False)
