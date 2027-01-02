"""Bold.json (labels, type lines) and Stat.json (stat values)"""
import json,pickle
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
import outl
from outl import *
from mkjson import kern
def dump(J,f): json.dump(J,open(f,'w'),ensure_ascii=False)
def seg(ct): return [[s[0]]+[round(float(v),1) for q in s[1:] for v in q] for s in ct]
def bold():
    WB=json.load(open('cm/assets/fonts/HolotableText/source/pc_widths.json'))['bold']; R=json.load(open('src/Regular.json')); o=shapes('Bold'); J={}
    o[':']=o['.']+[[(s[0],*[q+[0,358] for q in s[1:]]) for s in ct] for ct in o['.']]; o[';']=o[',']+[[(s[0],*[q+[0,358] for q in s[1:]]) for s in ct] for ct in o['.']]
    top=max(p[1] for ct in o[','] for s in ct for p in s[1:]); w=width(o[','])
    o['’']=[[(s[0],*[q+[0,706-top] for q in s[1:]]) for s in ct] for ct in o[',']]; lo=min(p[1] for ct in o['’'] for s in ct for p in s[1:])
    o['‘']=[[(s[0],*[np.array([w,706+lo])-q for q in s[1:]]) for s in ct] for ct in o['’']]
    for c,cs in o.items():
        w=width(cs); r=R[c]; rw=max(v for ct in r['ct'] for s in ct for v in s[1::2]); A=WB.get(c,r['adv']*1.09); A=max(A,w+2*min(r['lsb'],r['adv']-rw-r['lsb'])*.5); q=r['lsb']/(r['adv']-rw) if r['adv']-rw>12 else .5
        J[c]=dict(adv=round(A),lsb=round((A-w)*q,1),ct=[seg(ct) for ct in cs])
    J['_kern']=kern(); J['_space']=WB[' ']; dump(J,'src/Bold.json'); return J
def stat():
    f=TTFont('cm/assets/fonts/HolotableNumbers/HolotableNumbers-Extended.otf'); gs=f.getGlyphSet(); cm=f.getBestCmap()
    cf=json.load(open('faces.json'))['Extended']; G=parse(open('src/letters_ext.txt').read()); F=pickle.load(open('fit_Extended.pkl','rb')); J={}
    kx,ky=40.15/706/(63*1.15)*1000,40.15/706/63*1000
    for c in G:
        g=Glyph(G[c],cf['const']); p=F[c][0][:-1] if c in F else g.p0; cs=orient(g.segs(p)); m=min(area(x)[1][:,0].min() for x in cs); M=max(area(x)[1][:,0].max() for x in cs); b=BoundsPen(gs); gs[cm[ord(c)]].draw(b); mid=(b.bounds[0]+b.bounds[2])/2
        J[c]=dict(adv=750,lsb=round(mid-(M-m)*kx/2,1),ct=[seg([(s[0],*[(q-[m,0])*[kx,ky] for q in s[1:]]) for s in ct]) for ct in cs])
    for s in J['2']['ct'][0]:   # the eye of the 2: the fit ran both handles into the corner; the print is rounder and 4 units wider there
        if s[0]=='C' and abs(s[1]-358.5)<.2 and s[7]<262: s[1]=362.5; s[3]=362.5; s[4]=round(s[2]+.74*(s[8]-s[2]),1); s[5]=round(s[7]+.74*(362.5-s[7]),1); hit=1
        elif s[0]=='C' and abs(s[7]-358.5)<.2: s[7]=362.5; s[5]=362.5
    assert hit
    dump(J,'src/Stat.json')
if __name__=='__main__':
    import sys
    stat()
    if 'stat' in sys.argv: raise SystemExit
    J=bold(); print({c:(j['adv'],j['lsb'],round(max(v for ct in j['ct'] for s in ct for v in s[1::2]))) for c,j in J.items() if c[0]!='_'})
