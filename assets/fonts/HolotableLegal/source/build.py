#!/usr/bin/env python3
"""Holotable Legal (the vertical copyright line of Decipher's cards) and Holotable Set Mark (the number of the Players Committee's
set mark) from free fonts. python3 assets/fonts/HolotableLegal/source/build.py

Legal: Jost (SIL OFL 1.1, no reserved name), weight WG, pressed to WX of its width; the signs (c) and (R) keep nearly their round
form (SIGN), as on the cards. Set Mark: the digits of Liberation Sans (SIL OFL 1.1), the 1 redrawn by us without a foot."""
import copy
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.subset import Subsetter, Options
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

D = Path(__file__).resolve().parents[1]
WG, WX, SIGN = 500, .600, .94
PC_WX, PC_SIGN = .895, 755
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,&-/'’·:()©®™"


def names(f, family, lic):
    f["name"].names = []
    for i, s in {0: lic, 1: family, 2: "Regular", 3: family + " 1.0", 4: family, 5: "Version 1.000", 6: family.replace(" ", "") + "-Regular",
                 13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.", 14: "https://openfontlicense.org"}.items():
        f["name"].setName(s, i, 3, 1, 0x409)
    f["head"].created = f["head"].modified = 3881779200; f.recalcTimestamp = False


def cut(f, chars):
    o = Options(); o.layout_features = []; o.hinting = False; o.notdef_outline = True; o.name_IDs = [1]
    s = Subsetter(o); s.populate(unicodes=[ord(c) for c in chars]); s.subset(f)
    for t in ("GPOS", "GSUB", "GDEF", "DSIG", "STAT", "fpgm", "prep", "cvt ", "gasp"):
        if t in f: del f[t]


def legal():
    f = instantiateVariableFont(TTFont(D / "source/Jost-wght.ttf"), {"wght": WG}); cut(f, CHARS)
    gs = f.getGlyphSet(); cm = f.getBestCmap(); wide = {cm[ord(c)] for c in "©®"}; new = {}
    for n in f.getGlyphOrder():
        k = SIGN if n in wide else WX; r = DecomposingRecordingPen(gs); gs[n].draw(r); p = TTGlyphPen(None)
        r.replay(TransformPen(p, (k, 0, 0, 1, 0, 0))); new[n] = (p.glyph(), round(f["hmtx"][n][0] * k))
    for n, (g, a) in new.items():
        f["glyf"][n] = g; g.recalcBounds(f["glyf"]); f["hmtx"][n] = (a, getattr(g, "xMin", 0) or 0)
    names(f, "Holotable Legal", "Copyright 2020 The Jost Project Authors; modified 2027 for swccg-cardmaker (Holotable Legal)")
    f.save(D / "HolotableLegal-Regular.ttf")


def pc_legal():
    """The Players Committee's line: our Holotable Text Bold, narrower, and an (R) as large as the (c)."""
    f = TTFont(D.parent / "HolotableText/HolotableText-Bold.ttf"); cut(f, CHARS); gs = f.getGlyphSet(); cm = f.getBestCmap(); new = {}
    c, r_ = (f["glyf"][cm[ord(x)]] for x in "©®"); K = {cm[ord(x)]: PC_SIGN / (g.yMax - g.yMin) for x, g in (("©", c), ("®", r_))}
    for n in f.getGlyphOrder():
        k = K.get(n, 1); g = f["glyf"][n]; dy = 353 - (g.yMax + g.yMin) / 2 * k if n in K else 0; r = DecomposingRecordingPen(gs); gs[n].draw(r); p = TTGlyphPen(None)
        r.replay(TransformPen(p, (PC_WX * k, 0, 0, k, 0, dy)))
        new[n] = (p.glyph(), round(f["hmtx"][n][0] * PC_WX * k))
    for n, (g, a) in new.items():
        f["glyf"][n] = g; g.recalcBounds(f["glyf"]); f["hmtx"][n] = (a, getattr(g, "xMin", 0) or 0)
    names(f, "Holotable Legal PC", "Copyright 2027 The Holotable Text Authors (swccg-cardmaker)")
    f.save(D / "HolotableLegalPC-Regular.ttf")


def lozenge():
    """The sign of a location that is not unique in the PC's game text (The Hidden Path): drawn by us, 27 x 44 px at 60.8 px."""
    f = TTFont(D / "source/LiberationSans-Digits.ttf"); cm = f.getBestCmap(); n = cm[ord("0")]; u = f["head"].unitsPerEm / 1000
    p = TTGlyphPen(None); cx, cy, w, h, t = 262, 343, 220, 365, 84   # middle, half width, half height, stroke
    import math
    k = t / 2 * math.hypot(w, h)
    for W, H, turn in ((w, h, 1), (w - 2 * k / h, h - 2 * k / w, -1)):
        P = [(cx, cy + H), (cx + W, cy), (cx, cy - H), (cx - W, cy)][::turn]
        p.moveTo(tuple(round(v * u) for v in P[0])); [p.lineTo(tuple(round(v * u) for v in q)) for q in P[1:]]; p.closePath()
    cut(f, "0"); f["glyf"][n] = p.glyph(); f["hmtx"][n] = (round(524 * u), round((cx - w) * u))
    for t_ in f["cmap"].tables: t_.cmap = {0x25CA: n} if t_.isUnicode() else {}
    names(f, "Holotable Lozenge", "Copyright 2027 The Holotable Text Authors (swccg-cardmaker)")
    f.save(D / "HolotableLozenge-Regular.ttf")


def set_mark():
    f = TTFont(D / "source/LiberationSans-Digits.ttf"); cm = f.getBestCmap(); n = cm[ord("1")]
    p = TTGlyphPen(None); P = [(515, 0), (515, 1237), (197, 1010), (197, 1180), (530, 1409), (696, 1409), (696, 0)]
    p.moveTo(P[0]); [p.lineTo(q) for q in P[1:]]; p.closePath(); f["glyf"][n] = p.glyph(); f["hmtx"][n] = (1070, 197)
    for t in ("fpgm", "prep", "cvt ", "gasp", "hdmx", "VDMX", "LTSH", "kern", "DSIG"):
        if t in f: del f[t]
    names(f, "Holotable Set Mark", "Digitized data copyright (c) 2010 Google Corporation; Copyright (c) 2012 Red Hat, Inc.; modified 2027 for swccg-cardmaker (Holotable Set Mark)")
    f.save(D / "HolotableSetMark-Regular.ttf")


legal(); pc_legal(); set_mark(); lozenge(); print("ok")
