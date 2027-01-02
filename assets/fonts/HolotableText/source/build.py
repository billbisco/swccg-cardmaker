"""Holotable Text 2: builds the fonts from our own drawings (Light.json, Regular.json, Bold.json) and fills the rest from Barlow Condensed.

    pip install fonttools && python3 build.py [outdir]

A letter of the cards is drawn by us (outlines in *.json: cubic curves, 1000 units to the em, baseline 0). Letters with accents are our
letter with an accent. Characters that no card text needed (the list is printed, and written to from-barlow.txt) are Barlow
Condensed's, narrowed as in version 1 (OFL, Barlow-OFL.txt)."""
import sys,os,json,unicodedata
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
HERE=os.path.dirname(os.path.abspath(__file__))
LINE=json.load(open(os.path.join(HERE,'targets.json')))
DESC={'̧','̨','̣','̦'}   # marks below
def contours(pen,cts,dx=0,dy=0,sx=1,sy=1):
    f=lambda x,y:(x*sx+dx,y*sy+dy)
    for ct in cts:
        pen.moveTo(f(*ct[0][1:3]))
        for i,s in enumerate(ct):
            if s[0]=='L':
                if i<len(ct)-1: pen.lineTo(f(*s[3:5]))
            else: pen.curveTo(f(*s[3:5]),f(*s[5:7]),f(*s[7:9]))
        pen.closePath()
def rect(x0,y0,x1,y1): P=[(x0,y0),(x0,y1),(x1,y1),(x1,y0)]; return [['L',*P[i],*P[(i+1)%4]] for i in range(4)]
def poly(*P): return [['L',*P[i],*P[(i+1)%len(P)]] for i in range(len(P))]
def shift(cts,dx,dy=0): return [[[s[0]]+[v+(dx if i%2==0 else dy) for i,v in enumerate(s[1:])] for s in ct] for ct in cts]
def xbounds(cts):
    bp=BoundsPen(None); contours(bp,cts); return bp.bounds
def extra(D):
    """characters made of our own parts"""
    g=lambda c:(D[c]['ct'],D[c]['adv'],D[c]['lsb']); put=lambda c,ct,adv,lsb:D.setdefault(c,dict(ct=ct,adv=round(adv),lsb=lsb))
    b=xbounds(D['.']['ct']); dot=b[2]-b[0]; hy=xbounds(D['-']['ct']); S=dot
    gap=D.get('_quotegap',0)
    for a,q in(('“','‘'),('”','’')):
        ct,adv,l=g(q); w=xbounds(ct)[2]; put(a,ct+shift(ct,adv-21),2*adv-21,l)
    ct,adv,l=g(','); put('‚',ct,adv,l); put('„',ct+shift(ct,adv-21),2*adv-21,l)
    ct,adv,l=g('.'); put('…',ct+shift(ct,adv)+shift(ct,2*adv),3*adv,l)
    dy=(D['x']['top']/2)-(b[1]+b[3])/2; put('·',shift(ct,0,dy),adv,l)
    for c,w in(('–',D['0']['adv']),('—',2*D['0']['adv'])): put(c,[rect(0,hy[1],w,hy[3])],w,0)
    for c in '‐‑\u00ad': put(c,*g('-'))
    put('−',[rect(0,(xbounds(D['+']['ct'])[1]+xbounds(D['+']['ct'])[3]-(hy[3]-hy[1]))/2,xbounds(D['+']['ct'])[2],(xbounds(D['+']['ct'])[1]+xbounds(D['+']['ct'])[3]+(hy[3]-hy[1]))/2)],D['+']['adv'],D['+']['lsb'])
    C=D['H']['top']; q=poly((0,C),(S,C),(S*.86,C-245),(S*.14,C-245)); put("'",[q],D['’']['adv'],D['’']['lsb'])
    put('"',[q]+shift([q],D['’']['adv']-21),2*D['’']['adv']-21,D['’']['lsb'])
    h=xbounds(D['(']['ct']); put('_',[rect(0,-165,D['+']['adv'],-165+hy[3]-hy[1])],D['+']['adv'],0)
    for c,src in(('\u00a0',' '),): D[c]=dict(D[src])
    t=D['!']['ct']; top=D['x']['top']; put('¡',[[[s[0]]+[(xbounds(t)[2]-v) if i%2==0 else (top-v) for i,v in enumerate(s[1:])] for s in ct] for ct in t],D['!']['adv'],D['!']['lsb'])
    t=D['?']['ct']; put('¿',[[[s[0]]+[(xbounds(t)[2]-v) if i%2==0 else (top-v) for i,v in enumerate(s[1:])] for s in ct] for ct in t],D['?']['adv'],D['?']['adv']-D['?']['lsb']-xbounds(t)[2])
def build(style,base,out,version='2.000'):
    f=TTFont(base); upm=f['head'].unitsPerEm; assert upm==1000
    src=TTFont(base); gs=src.getGlyphSet(); cm=src.getBestCmap(); glyf=f['glyf']; hm=f['hmtx'].metrics; rev={g:c for c,g in cm.items()}
    J=json.load(open(os.path.join(HERE,style+'.json'),encoding='utf-8')); K=J.pop('_kern'); space=J.pop('_space'); D=J
    for c in D: b=xbounds(D[c]['ct']); D[c]['top']=b[3]
    D[' ']=dict(ct=[],adv=space,lsb=0,top=0); extra(D)
    def put(g,cts,adv,lsb,more=()):
        tp=TTGlyphPen(None); pen=Cu2QuPen(tp,.35,reverse_direction=False); contours(pen,cts,lsb)
        for rec,t in more: rec.replay(TransformPen(tp,t))
        gl=tp.glyph(); gl.recalcBounds(glyf); glyf[g]=gl; hm[g]=(round(adv),gl.xMin if gl.numberOfContours else 0)
    for c,d in D.items():
        g=cm.get(ord(c))
        if g: put(g,d['ct'],d['adv'],d['lsb'])
        else: print('  not in the base font:',c)
    ours=set(D); acc=D.pop('´',None); made=[]
    dotless={'i':[D['i']['ct'][0]] if xbounds([D['i']['ct'][0]])[1]<5 else [D['i']['ct'][1]],'j':[D['j']['ct'][0]] if xbounds([D['j']['ct'][0]])[1]<5 else [D['j']['ct'][1]]}
    BT={c:BoundsPen(gs) for c in 'xH'}; [gs[cm[ord(c)]].draw(BT[c]) for c in BT]
    for cp,g in sorted(cm.items()):
        ch=chr(cp); n=unicodedata.normalize('NFD',ch)
        if ch in ours or len(n)<2 or n[0] not in ours: continue
        comp=src['glyf'][g]
        b=D[n[0]]; cts=b['ct']
        if not comp.isComposite():      # Barlow joins these to the letter (cedilla, ogonek, n with tilde): set the mark itself
            mg=[cm.get(ord(m)) for m in n[1:]]
            if len(mg)!=1 or not mg[0]: continue
            r=DecomposingRecordingPen(gs); gs[mg[0]].draw(r); mb=BoundsPen(gs); gs[mg[0]].draw(mb); ob=xbounds(cts); low=n[1] in DESC; B0=mb.bounds
            x=b['lsb']+(ob[0]+ob[2])/2-(B0[0]+B0[2])/2
            if n[1]=='\u0328': x=b['lsb']+ob[2]-(B0[0]+B0[2])/2-25
            top=b['top'] if n[0].isupper() or n[0] in 'dlhkb' else D['x']['top']; y=0 if low else top-(BT['H'] if top>600 else BT['x']).bounds[3]+((BT['H'].bounds[3]-BT['x'].bounds[3]) if top>600 and B0[1]<600 else 0)
            put(g,cts,b['adv'],b['lsb'],[(r,(1,0,0,1,x,y))]); made.append(ch); continue
        marks=[c for c in comp.components if src['glyf'][c.glyphName].numberOfContours and c.glyphName!=cm[ord(n[0])] and not (c.glyphName in('dotlessi','idotless','uni0237','dotlessj'))]
        if not marks: continue
        up=any(m not in DESC for m in n[1:])
        if n[0] in dotless and up: cts=dotless[n[0]]
        bb=BoundsPen(gs); gs[cm[ord(n[0])]].draw(bb); ob=xbounds(cts); dx=b['lsb']+(ob[0]+ob[2])/2-(bb.bounds[0]+bb.bounds[2])/2
        cap=b['top']>600 and n[0].isupper(); dy=(D['H']['top']-BT['H'].bounds[3]) if cap else (D['x']['top']-BT['x'].bounds[3]) if b['top']<600 or n[0] in 'ij' else b['top']-bb.bounds[3]
        more=[]
        for m in marks:
            r=DecomposingRecordingPen(gs); gs[m.glyphName].draw(r); mb=BoundsPen(gs); gs[m.glyphName].draw(mb); below=mb.bounds and mb.bounds[3]+m.y<120
            more.append((r,(1,0,0,1,m.x+dx,m.y+(0 if below else dy))))
        put(g,cts,b['adv'],b['lsb'],more); made.append(ch)
    barlow=[chr(c) for c,g in sorted(cm.items()) if chr(c) not in ours and chr(c) not in made]
    # only our own spacing pairs; Barlow's kerning and its alternates were made for its own letters
    for t in('GPOS','GSUB','GDEF','kern','fpgm','prep','cvt ','gasp','DSIG'):
        if t in f: del f[t]
    eq={}
    for cp,g in cm.items():
        n=unicodedata.normalize('NFD',chr(cp)); eq.setdefault(n[0],set()).add(g)
    rules=[]
    for p,v in sorted(K.items()):
        A,B=sorted(eq.get(p[0],())),sorted(eq.get(p[1],()))
        if A and B and round(v): rules.append(f"pos [{' '.join(A)}] [{' '.join(B)}] {round(v)};")
    addOpenTypeFeaturesFromString(f,'feature kern {\n'+'\n'.join(rules)+'\n} kern;\n')
    for a,v in LINE[style].items():
        if a=='cap': continue
        t,at=a.split('.'); setattr(f[t],at,round(v*upm))
    f['OS/2'].sxHeight=round(D['x']['top']); f['OS/2'].sCapHeight=round(D['H']['top'])
    nm=f['name']; ps='HolotableText-'+style; fam='Holotable Text'
    for r in list(nm.names):
        if r.nameID in(0,3,5,7,8,9,10,11,12): nm.removeNames(nameID=r.nameID)
    for i,v in((0,'Copyright 2026-2027 The swccg-cardmaker contributors. Some characters: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow).'),(3,f'{ps} {version}'),(5,f'Version {version}'),
               (10,'Drawn after the letters printed on the Star Wars CCG cards (averages of up to 250 printings of each letter from 600 dpi scans). Characters that the cards do not use come from Barlow Condensed.')): nm.setName(v,i,3,1,0x409)
    f['head'].fontRevision=float(version); f['head'].created=f['head'].modified=3850000000; f.recalcTimestamp=False
    for g in f.getGlyphOrder(): glyf[g].recalcBounds(glyf)
    p=os.path.join(out,ps+'.ttf'); f.save(p); print(ps,'own',len(ours),'with accent',len(made),'Barlow',len(barlow)); return barlow

if __name__=='__main__':
    import tempfile,barlow
    out=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'..'); tmp=tempfile.mkdtemp(); rest={}
    T=json.load(open(os.path.join(HERE,'targets.json'))); CL=json.load(open(os.path.join(HERE,'classes.json')))
    for src,style,w,sx in (('BarlowCondensed-Light.ttf','Light',300,.799),('BarlowCondensed-Medium.ttf','Regular',400,.869),('BarlowCondensed-SemiBold.ttf','Bold',700,.959)):
        base=os.path.join(tmp,style+'.ttf'); t=T[style]
        barlow.derive(os.path.join(HERE,src),base,sx,t['cap'],'Holotable Text',style,w,{k:v for k,v in t.items() if k!='cap'},CL[style])
        if os.path.exists(os.path.join(HERE,style+'.json')): rest[style]=build(style,base,out)
    json.dump({k:''.join(v) for k,v in rest.items()},open(os.path.join(HERE,'from-barlow.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    import build_stat,build_pc,subprocess
    build_stat.build(out); build_pc.main(out)
    for t in ('make_pc_italic','make_lore_bold'): subprocess.run([sys.executable,os.path.join(HERE,'../../../../tools',t+'.py'),out],check=True)
