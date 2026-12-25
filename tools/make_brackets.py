#!/usr/bin/env python3
"""Rev 111: Decipher and the Players Committee set round brackets lighter than the words between them; our Regular's are twice as
heavy. Draws "(" and ")" of our own in the same place and width: stroke 86 units in the middle, 60 at the ends.
-> assets/fonts/HolotableText/HolotableText-Brackets.ttf"""
from pathlib import Path
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

D = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "HolotableText"
MID, END = 86, 60
f = TTFont(D / "HolotableText-Regular.ttf"); cm = f.getBestCmap()
for c in "()":
    n = cm[ord(c)]; g = f["glyf"][n]; x0, x1, y0, y1 = g.xMin + 14, g.xMax - 14, g.yMin, g.yMax; m, h = (y0 + y1) / 2, (y1 - y0) / 2
    q = [("m", (x1, y1)), ("q", (x0 + MID, m + .55 * h), (x0 + MID, m)), ("q", (x0 + MID, m - .55 * h), (x1, y0)), ("l", (x1 - END, y0)), ("q", (x0, m - .55 * h), (x0, m)),
         ("q", (x0, m + .55 * h), (x1 - END, y1))]
    p = TTGlyphPen(None); X = lambda a: (round(a[0] if c == "(" else x0 + x1 - a[0]), round(a[1]))
    for k, *a in q: {"m": p.moveTo, "l": p.lineTo, "q": p.qCurveTo}[k](*map(X, a))
    p.closePath(); adv = f["hmtx"][n][0]; f["glyf"][n] = p.glyph(); f["glyf"][n].recalcBounds(f["glyf"]); f["hmtx"][n] = (adv, f["glyf"][n].xMin)
o = subset.Options(); o.layout_features = []; o.hinting = False; o.name_IDs = ["*"]; s = subset.Subsetter(o); s.populate(text="()"); s.subset(f)
for r in f["name"].names:
    if r.nameID in (1, 3, 4, 6, 16): r.string = str(r).replace("Regular", "Brackets") if "Regular" in str(r) else str(r) + ("-Brackets" if r.nameID == 6 else " Brackets")
f.save(D / "HolotableText-Brackets.ttf"); print("ok", (D / "HolotableText-Brackets.ttf").stat().st_size)
