#!/usr/bin/env python3
"""The PC's italic game text is narrower than its upright one; the browser's slanted upright face is not. Cuts an italic from our
own OFL face: 90.5 % wide (31 lines that are italic throughout, rev 127), 13 degrees (measured on the italic lines of Darth Plagueis, Wookiee Roar, Puck, Yarua, TD-4445).
assets/fonts/HolotableText/HolotableText-Regular.ttf -> HolotableText-PCItalic.ttf"""
import math
import sys
from pathlib import Path
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "assets" / "fonts" / "HolotableText"
K, S = 0.905, math.tan(math.radians(13))
f = TTFont(D / "HolotableText-Regular.ttf"); gs = f.getGlyphSet(); new = {}
mid = f["OS/2"].sCapHeight * .3
for n in f.getGlyphOrder():
    rec = DecomposingRecordingPen(gs); gs[n].draw(rec); p = TTGlyphPen(None)
    rec.replay(TransformPen(p, (K, 0, S, 1, -S * mid, 0))); new[n] = p.glyph()
for n, g in new.items():
    f["glyf"][n] = g; a, _ = f["hmtx"][n]; f["hmtx"][n] = (round(a * K), 0)
    g.recalcBounds(f["glyf"]); f["hmtx"][n] = (round(a * K), getattr(g, "xMin", 0) or 0)
for t in ("GPOS", "kern", "fpgm", "prep", "cvt ", "gasp"):   # kerning was made for the upright widths; hints for its outlines
    if t in f: del f[t]
for r in f["name"].names:
    if r.nameID in (1, 3, 4, 6, 16): r.string = str(r).replace("Regular", "PCItalic") if "Regular" in str(r) else str(r) + ("-PCItalic" if r.nameID == 6 else " PC Italic")
f['head'].modified = f['head'].created; f.recalcTimestamp = False
f.save(D / "HolotableText-PCItalic.ttf"); print("ok", len(new))
