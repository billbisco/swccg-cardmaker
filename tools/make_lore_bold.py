#!/usr/bin/env python3
"""Rev 110 (width again in rev 127): the bold words in a lore ("Enclosed", "leader") are as narrow as the light text around them, on Decipher's cards and
on the PC's; our bold face is a third wider. Cuts one from our own OFL Bold: 76.8 % wide (measured on Blizzard 2, Hondo Ohnaka,
Ketwol, Grotto Werribee).
assets/fonts/HolotableText/HolotableText-Bold.ttf -> HolotableText-LoreBold.ttf"""
import sys
from pathlib import Path
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "assets" / "fonts" / "HolotableText"
K = 0.768
f = TTFont(D / "HolotableText-Bold.ttf"); gs = f.getGlyphSet(); new = {}
for n in f.getGlyphOrder():
    rec = DecomposingRecordingPen(gs); gs[n].draw(rec); p = TTGlyphPen(None)
    rec.replay(TransformPen(p, (K, 0, 0, 1, 0, 0))); new[n] = p.glyph()
for n, g in new.items():
    f["glyf"][n] = g; a, _ = f["hmtx"][n]; g.recalcBounds(f["glyf"]); f["hmtx"][n] = (round(a * K), getattr(g, "xMin", 0) or 0)
for t in ("GPOS", "kern", "fpgm", "prep", "cvt ", "gasp"):   # kerning was made for the full widths; hints for its outlines
    if t in f: del f[t]
L = TTFont(D / "HolotableText-Light.ttf")   # the light face's line metrics, so that a line with a bold word keeps its place
f["hhea"].ascent, f["hhea"].descent = L["hhea"].ascent, L["hhea"].descent
f["OS/2"].usWinAscent, f["OS/2"].usWinDescent = L["OS/2"].usWinAscent, L["OS/2"].usWinDescent
for r in f["name"].names:
    if r.nameID in (1, 3, 4, 6, 16): r.string = str(r).replace("Bold", "LoreBold") if "Bold" in str(r) else str(r) + ("-LoreBold" if r.nameID == 6 else " Lore Bold")
f['head'].modified = f['head'].created; f.recalcTimestamp = False
f.save(D / "HolotableText-LoreBold.ttf"); print("ok", len(new))
