#!/usr/bin/env python3
"""Rev 111: how the Players Committee sets its small discs (expansion sphere, Episode I / VII) into the frame.

  python3 tools/pc_discs/make_pc_discs.py episodes            the Episode discs, drawn (black, no edge): icons/pc-rings/ep{1,7}.png
  python3 tools/pc_discs/make_pc_discs.py rings STACKS.npz    the rings, from averaged PC pictures: icons/pc-rings/<tint>-{sphere,ep}.png

STACKS.npz: per "<tint>|<slot>" the median 745 px picture round the slot and the disc's centre in it (cx, cy). The ring is read
in polar form (radius 13-19.5 px), so that noise and the paint behind it go, and drawn at eight times the size."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[2] / "assets"
OUT = R / "icons/pc-rings"
HALF = 20      # px (745) from the centre to the edge of a ring picture
K = 8          # drawing scale; saved at half of it


def episode(n):
    S = 40; W = 2 * HALF * S; im = Image.new("L", (W, W), 0); d = ImageDraw.Draw(im); c = W / 2
    p = lambda x, y: (c + x * S, c + y * S)
    f = ImageFont.truetype(str(R / "fonts/HolotableNumbers/HolotableNumbers-Extended.otf"), 400)
    word = Image.new("L", (3200, 600), 0); wd = ImageDraw.Draw(word); x = 40
    for ch in "EPISODE":
        wd.text((x, 40), ch, font=f, fill=255, stroke_width=6, stroke_fill=255); x += wd.textlength(ch, font=f) + 26
    word = word.crop(word.getbbox()).resize((int(24.6 * S), int(4.9 * S)), Image.LANCZOS)
    im.paste(228, (int(c - 12.2 * S), int(c - 2.45 * S)), word)
    def stem(x, w, sw, top, bot, h):   # a Roman numeral's stroke with hollowed serifs
        q = [(-sw, top), (sw, top), (sw, top + h)]; r_ = sw - w
        cv = [(sw - r_ * (1 - (1 - t) ** 2) ** .5, top + h + t * r_ * .75) for t in np.linspace(0, 1, 9)]
        q += cv; q += [(a, top + bot - b) for a, b in reversed(q)]; q += [(-a, b) for a, b in reversed(q)]
        return [(x + a, b) for a, b in q]
    vee = [(-7.8, -9.1), (-3.5, -9.1), (-3.5, -8.5), (-4.6, -8.0), (-2.75, 4.6), (-1.75, -8.0), (-2.7, -8.5), (-2.7, -9.1), (.1, -9.1), (.1, -8.5), (-.75, -8.0), (-2.5, 9.1),
           (-4.5, 9.1), (-6.9, -8.0), (-7.8, -8.5)]
    shapes = [stem(0, 1.6, 3.6, -10.6, 10.8, .9)] if n == 1 else [vee, stem(1.75, 1.15, 1.95, -9.1, 9.1, .65), stem(5.85, 1.15, 1.95, -9.1, 9.1, .65)]
    for q in shapes:   # a thin black edge keeps the numeral clear of the word and its strokes apart
        d.line([p(*a) for a in q + q[:2]], fill=0, width=int(.9 * S), joint="curve")
    for q in shapes: d.polygon([p(*a) for a in q], fill=246)
    a = Image.new("L", (W, W), 0); ImageDraw.Draw(a).ellipse([c - 13.6 * S, c - 13.6 * S, c + 13.6 * S, c + 13.6 * S], fill=255)
    q = Image.merge("RGBA", (im, im, im, a)).crop([int(c - 14 * S), int(c - 14 * S), int(c + 14 * S), int(c + 14 * S)])
    q.resize((224, 224), Image.LANCZOS).save(OUT / f"ep{n}.png", optimize=True)


def ring(m, cx, cy):
    import cv2
    ang = np.arange(0, 360, 6.); rad = np.arange(12.5, 17.76, .25); m = m.astype(np.float32)
    P = np.stack([cv2.remap(m, np.float32(cx + rad * np.cos(np.deg2rad(a)))[None], np.float32(cy + rad * np.sin(np.deg2rad(a)))[None], cv2.INTER_CUBIC)[0] for a in ang])
    E = np.concatenate([P[-3:], P, P[:3]]); w = [.06, .24, .4, .24, .06]
    P = sum(w[i] * E[1 + i:1 + i + len(ang)] for i in range(5)); P = np.concatenate([P, P[:1]])
    n = 2 * HALF * K; yy, xx = np.mgrid[0:n, 0:n]; dx, dy = (xx + .5) / K - HALF, (yy + .5) / K - HALF; r = np.hypot(dx, dy); a = np.rad2deg(np.arctan2(dy, dx)) % 360
    im = cv2.remap(P, np.float32(np.clip((r - 12.5) / .25, 0, len(rad) - 1)), np.float32(a / 6), cv2.INTER_LINEAR).clip(0, 255)
    im *= np.clip((r - 13.1) / .5, 0, 1)[..., None]   # the hole
    al = np.interp(r, [16.9, 18, 19, 19.9], [1, .66, .16, 0]) * 255   # how it fades into the frame, the same on every tint
    return Image.fromarray(np.dstack([im[..., ::-1], al]).round().astype(np.uint8), "RGBA").resize((n // 2, n // 2), Image.BOX)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1] == "episodes":
        episode(1); episode(7)
    else:
        z = np.load(sys.argv[2])
        for k in z.files:
            if k.endswith("|c"): continue
            ring(z[k], *z[k + "|c"]).save(OUT / (k.replace("|", "-") + ".png"), optimize=True); print(k)
