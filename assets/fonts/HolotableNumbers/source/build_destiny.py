"""HolotableNumbers-Destiny.otf: the destiny digits, drawn after the cards (Destiny.json: outlines, 1000 units to the em, flat digits 676 high).
    pip install fonttools && python3 build_destiny.py ..
Averages of up to 80 discs per digit, Decipher's and the Players Committee's; 9 is the 6 turned round, 8 is Holotable Numbers Extended's (no card of the sample has them)."""
import json, os, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(HERE, "Destiny.json")))
names = {c: "uni%04X" % ord(c) for c in D}; cs = {".notdef": T2CharStringPen(750, None).getCharString()}; hm = {".notdef": (750, 0)}
for c, g in D.items():
    p = T2CharStringPen(0, None); f = lambda s: [(round(s[i] + g["lsb"]), round(s[i + 1])) for i in range(1, len(s), 2)]
    for ct in g["ct"]:
        p.moveTo(f(ct[0])[0])
        for i, s in enumerate(ct):
            if s[0] == "C": p.curveTo(*f(s)[1:])
            elif i < len(ct) - 1: p.lineTo(f(s)[1])
        p.closePath()
    cs[names[c]] = p.getCharString(); hm[names[c]] = (g["adv"], round(g["lsb"]))
fb = FontBuilder(1000, isTTF=False); fb.setupGlyphOrder([".notdef", *names.values()]); fb.setupCharacterMap({ord(c): n for c, n in names.items()})
fb.setupCFF("HolotableNumbers-Destiny", {"FullName": "Holotable Numbers Destiny", "FamilyName": "Holotable Numbers Destiny", "Weight": "Regular"}, cs, {}); fb.setupHorizontalMetrics(hm)
fb.setupHorizontalHeader(ascent=929, descent=-248)   # as Holotable Numbers Extended, whose place it takes
fb.setupNameTable(dict(copyright="Copyright 2027 The swccg-cardmaker contributors.", familyName="Holotable Numbers Destiny", styleName="Regular", uniqueFontIdentifier="HolotableNumbers-Destiny 1.000", fullName="Holotable Numbers Destiny", psName="HolotableNumbers-Destiny", version="Version 1.000",
    description="Destiny digits, drawn after the printed Star Wars CCG cards.", licenseDescription="GUST Font License (LaTeX Project Public License 1.3c); see LICENSE.txt."))
fb.setupOS2(sTypoAscender=929, sTypoDescender=-248, usWinAscent=929, usWinDescent=248, sCapHeight=676); fb.setupPost()
fb.font["head"].created = fb.font["head"].modified = 3850000000; fb.font.recalcTimestamp = False
out = os.path.join(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".."), "HolotableNumbers-Destiny.otf"); fb.save(out); print(out)
