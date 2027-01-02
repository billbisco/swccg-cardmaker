"""HolotableText-Stat.ttf: the ten digits of the stat boxes (and . * + - / X Y), drawn after the cards (Stat.json). Cap height and advance are
those of Holotable Numbers Extended, whose place they take, so CardMaker's places carry over."""
import json,os,sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from build import contours
HERE=os.path.dirname(os.path.abspath(__file__))
def build(out):
    J=json.load(open(os.path.join(HERE,'Stat.json'),encoding='utf-8')); names={c:'uni%04X'%ord(c) for c in J}; order=['.notdef']+list(names.values())
    fb=FontBuilder(1000,isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap({ord(c):n for c,n in names.items()}); G={'.notdef':TTGlyphPen(None).glyph()}; M={'.notdef':(750,0)}
    for c,n in names.items():
        p=TTGlyphPen(None); contours(Cu2QuPen(p,.35),J[c]['ct'],J[c]['lsb']); g=p.glyph(); G[n]=g; M[n]=(J[c]['adv'],0)
    fb.setupGlyf(G); gl=fb.font['glyf']
    for n in order: gl[n].recalcBounds(gl); M[n]=(M[n][0],getattr(gl[n],'xMin',0) or 0)
    fb.setupHorizontalMetrics(M); fb.setupHorizontalHeader(ascent=929,descent=-248)
    fb.setupNameTable(dict(copyright='Copyright 2027 The swccg-cardmaker contributors.',familyName='Holotable Text Stat',styleName='Regular',uniqueFontIdentifier='HolotableText-Stat 1.000',fullName='Holotable Text Stat',psName='HolotableText-Stat',version='Version 1.000',
        description='Digits of the stat boxes, drawn after the printed Star Wars CCG cards.',licenseDescription='This Font Software is licensed under the SIL Open Font License, Version 1.1.',licenseInfoURL='https://openfontlicense.org'))
    fb.setupOS2(sTypoAscender=929,sTypoDescender=-248,usWinAscent=929,usWinDescent=248,sCapHeight=650); fb.setupPost()
    f=fb.font; f['head'].created=f['head'].modified=3850000000; f.recalcTimestamp=False; p=os.path.join(out,'HolotableText-Stat.ttf'); f.save(p); print(p)

if __name__=='__main__': build(sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'..'))
