"""HolotableTitle-Regular.otf from our own drawings: outlines.json (one list of contours per character, 1000 units to the em, capitals 752,
base line 0, x from the ink's left edge) and spacing.json (side bearings, kerning, word space), both measured on the printed titles (measure/).
    pip install fonttools && python3 build.py ../HolotableTitle-Regular.otf
Characters that no title prints are put together here from drawn parts. The build is reproducible."""
import json, os, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "outlines.json"), encoding="utf-8")); S = json.load(open(os.path.join(HERE, "spacing.json"), encoding="utf-8"))
L, R = S["L"], S["R"]


def draw(pen, cts, dx=0, dy=0, turn=None):
    f = (lambda x, y: (turn[0] - x + dx, turn[1] - y + dy)) if turn else (lambda x, y: (x + dx, y + dy))
    for ct in cts:
        pen.moveTo(f(*ct[0][1:3]))
        for i, s in enumerate(ct):
            if s[0] == "C": pen.curveTo(f(*s[3:5]), f(*s[5:7]), f(*s[7:9]))
            elif i < len(ct) - 1: pen.lineTo(f(*s[3:5]))
        pen.closePath()


def box(cts):
    b = BoundsPen(None); draw(b, cts); return b.bounds


def poly(*P): return [["L", *P[i], *P[(i + 1) % len(P)]] for i in range(len(P))]
def rect(x0, y0, x1, y1): return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))
def shift(cts, dx, dy=0, turn=None):
    f = (lambda v, i: (turn[i % 2] - v) + (dx, dy)[i % 2]) if turn else (lambda v, i: v + (dx, dy)[i % 2])
    return [[[s[0]] + [f(v, i) for i, v in enumerate(s[1:])] for s in ct] for ct in cts]


w = lambda c: box(D[c])[2]
def put(c, cts, like, right=None):
    x0 = box(cts)[0]; D[c] = shift(cts, -x0); L[c] = L[like] + x0; R[c] = R[right or like]


hy, dot = box(D["-"]), box(D["."]); xh = 537
up = xh - dot[3]
put(":", D["."] + shift(D["."], 0, up), "."); put(";", D[","] + shift(D["."], w(",") - w("."), up), ",")
put("–", [rect(0, hy[1], 300, hy[3])], "-"); put("—", [rect(0, hy[1], 600, hy[3])], "-")
q = D["’"]; qb = box(q); t = shift(q, 0, 0, turn=(qb[2], qb[1] + qb[3])); gap = qb[2] + 26
put("‘", t, "’"); put("“", t + shift(t, gap), "’"); put("”", q + shift(q, gap), "’")
c = (752, 752 - (qb[3] - qb[1])); put("'", [poly((0, c[0]), (92, c[0]), (78, c[1]), (14, c[1]))], "’")
put("/", [poly((0, -60), (98, -60), (380, 790), (282, 790))], "V")
st = 84; put("#", [poly((95, 0), (95 + st, 0), (160 + st, 752), (160, 752)), poly((300, 0), (300 + st, 0), (365 + st, 752), (365, 752)), rect(20, 205, 470, 280), rect(20, 470, 470, 545)], "H")
ac = lambda m, y: [poly((m - 62, y), (m + 20, y), (m + 92, y + 130), (m - 18, y + 130))]
gr = lambda m, y: [poly((m - 20, y), (m + 62, y), (m + 18, y + 130), (m - 92, y + 130))]
um = lambda m, y: [rect(m - 84, y + 10, m - 14, y + 100), rect(m + 14, y + 10, m + 84, y + 100)]
base_i = [ct for ct in D["i"] if box([ct])[1] < 100]
for ch, b, f in (("é", "e", ac), ("è", "e", gr), ("á", "a", ac), ("à", "a", gr), ("ó", "o", ac), ("ú", "u", ac), ("í", None, ac), ("É", "E", ac), ("ä", "a", um), ("ë", "e", um), ("ö", "o", um), ("ü", "u", um), ("ï", None, um)):
    g = D[b] if b else base_i; top = 572 if ch != "É" else 790; x0, _, x1, _ = box(g); like = b or "i"
    cts = g + f((x0 + x1) / 2, top); l = L[like]; r = R[like]; D[ch] = cts; L[ch] = l; R[ch] = r
order = [".notdef", "space"] + ["uni%04X" % ord(c) for c in sorted(D)]; cm = {32: "space", 0xA0: "space", **{ord(c): "uni%04X" % ord(c) for c in D}}
cs, hm = {}, {}
p = T2CharStringPen(0, None); draw(p, [rect(54, 0, 483, 752), poly((108, 54), (430, 54), (430, 698), (108, 698))]); cs[".notdef"] = p.getCharString(); hm[".notdef"] = (537, 54)
cs["space"] = T2CharStringPen(0, None).getCharString(); hm["space"] = (round(S["space"]), 0)
for c in sorted(D):
    b = box(D[c]); l = round(L[c]); adv = round(L[c] + (b[2] if c not in "íï" else box(base_i)[2]) + R[c]); p = T2CharStringPen(0, None)
    draw(p, [[[s[0]] + [round(v) for v in s[1:]] for s in ct] for ct in D[c]], l); n = "uni%04X" % ord(c); cs[n] = p.getCharString(); hm[n] = (adv, l + round(b[0]))
fb = FontBuilder(1000, isTTF=False); fb.setupGlyphOrder(order); fb.setupCharacterMap(cm); fam = "Holotable Title"
fb.setupCFF("HolotableTitle-Regular", {"FullName": fam, "FamilyName": fam, "Weight": "Regular"}, cs, {}); fb.setupHorizontalMetrics(hm)
fb.setupHorizontalHeader(ascent=752, descent=-224, lineGap=73)   # as in version 1: the same base line in CardMaker's fixed line boxes
fb.setupNameTable({"familyName": fam, "styleName": "Regular", "uniqueFontIdentifier": "HolotableTitle-Regular 2.000", "fullName": fam + " Regular", "psName": "HolotableTitle-Regular", "version": "Version 2.000",
                   "copyright": "Copyright 2026, 2027 The swccg-cardmaker contributors (github.com/billbisco/swccg-cardmaker)",
                   "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.", "licenseInfoURL": "https://openfontlicense.org",
                   "description": "Drawn after the titles printed on Star Wars CCG cards. Not affiliated with any commercial typeface."})
fb.setupOS2(sTypoAscender=752, sTypoDescender=-224, sTypoLineGap=73, usWinAscent=930, usWinDescent=226, sxHeight=537, sCapHeight=752, achVendID="HOLO", fsType=0); fb.setupPost()
fea = "feature kern {\n" + "".join(f"  pos uni{ord(k[0]):04X} uni{ord(k[1]):04X} {v};\n" for k, v in sorted(S["kern"].items())) + "} kern;\n"
addOpenTypeFeaturesFromString(fb.font, fea); fb.font["head"].created = fb.font["head"].modified = 3850000000; fb.font.recalcTimestamp = False
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "HolotableTitle-Regular.otf"); fb.save(out); print(out, len(order), "glyphs")
