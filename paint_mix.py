"""Frames with the paint of another kind of card mixed in (STANDARD rev 116).

Where a Players Committee slip turns a card into another type (a red Interrupt into a green Character Weapon), the right
margin of the card underneath stays visible beside the picture, so the PC let the slip's frame run into that card's
paint: Elegant Lightsaber is a green card with red down its right side. 72 published slips of 2008 to 2013 do so.

A card asks for it with `paint_mix`: "red", "bright-red", "green", "blue", "teal", "grey" (Dark) or "white" (Light),
with a shape behind a colon: "red:cut". Without a shape the usual one for that side and card is taken. A third word names
the type of the card underneath when its scratches show in the red, as on most Light slips: "red:blade:interrupt". The shapes are
measured on slips (745 x 1039 card: y, x where the other paint begins, x where it is full, how strong it gets there).
The silver, the boxes and the scuffs of the frame stay as they are; only its paint changes colour. The published cards
name theirs in their data: cards/vsN/NN.json and gempdata/paint_mix.json (Virtual Blocks).

`frame_tone`: "purple-grey" is the grey of the Dark character slips of Virtual Sets 1 to 12, where the printed cards are
blue-grey. The whole frame takes it, so the card stays one piece. "purple-foot" is the Jedi Test frame of It Is The Future
You See (V), Virtual Set 12, an Epic Event printed over a Jedi Test: olive, purple below.

`shield_paint`: "blue" is the Light Defensive Shield of Virtual Sets 13 to 16, blue where the others are teal.
"""
from __future__ import annotations
import hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

SHAPES = {
    # Dark frames
    "side": ((36, 440, 720, .5), (130, 370, 700, .85), (258, 270, 530, 1), (278, 255, 520, 1), (690, 250, 540, 1), (706, 260, 560, 1),
             (760, 300, 700, 1), (810, 400, 715, .85), (850, 450, 720, .72), (930, 500, 720, .42), (985, 520, 720, .3)),            # 24 slips, Ket Maliss, Shadow Killer
    "slab": ((90, 600, 760, .4), (130, 500, 760, .6), (258, 360, 590, 1), (278, 350, 570, 1), (690, 355, 590, 1), (706, 365, 610, 1),
             (770, 420, 740, .75), (810, 480, 740, .42), (850, 560, 740, .24), (890, 640, 740, .06), (930, 650, 740, 0)),             # Marquand In Blizzard 6, Black 5
    "edge": ((38, 380, 740, .6), (130, 320, 640, .8), (258, 230, 600, 1), (278, 240, 620, .97), (690, 300, 600, .88), (760, 300, 620, .86),
             (850, 400, 700, .68), (930, 500, 720, .35), (985, 640, 740, .15)),                                                        # Carnor Jax, Royal Guard
    "slant": ((80, 640, 700, .05), (130, 570, 760, .95), (170, 520, 640, .97), (258, 355, 430, 1), (278, 340, 420, 1), (690, 300, 370, 1),
              (706, 320, 390, 1), (758, 365, 450, .97), (860, 560, 640, .9), (890, 640, 720, .5), (905, 700, 760, 0)),                  # You'll Be Dead!
    "glow": ((128, 610, 760, .3), (170, 560, 740, .6), (210, 520, 700, .95), (258, 410, 640, 1), (278, 370, 610, 1), (690, 230, 550, 1),
             (706, 260, 570, 1), (756, 390, 720, 1), (790, 470, 780, .85), (830, 560, 780, .25), (870, 600, 760, 0)),                    # Lord Sidious (V), Virtual Set 16
    "cut": ((150, 640, 720, .3), (210, 590, 680, 1), (258, 520, 600, 1), (278, 470, 540, 1), (690, 455, 580, 1), (706, 490, 600, 1),
            (756, 610, 690, 1), (772, 640, 720, .9), (800, 700, 760, 0)),                                                                # Galen's Lightsaber (V), Virtual Set 17
    # Light frames
    "corner": ((150, 600, 740, .1), (170, 560, 720, .5), (210, 500, 660, 1), (256, 390, 570, 1), (278, 360, 560, 1), (690, 250, 560, 1),
               (704, 300, 560, 1), (760, 430, 700, .9), (810, 560, 740, .42), (850, 620, 740, .16), (890, 660, 740, 0)),                 # 21 characters, Master Kenobi
    "corner-wide": ((130, 600, 700, 0), (170, 560, 700, .77), (210, 500, 600, 1), (256, 440, 560, 1), (278, 420, 500, 1), (690, 370, 440, 1),
                    (704, 410, 480, 1), (760, 470, 560, 1), (800, 520, 640, .9), (850, 600, 720, 0)),                                     # Captain Yutani With Blaster Cannon
    "blade": ((130, 640, 740, 0), (170, 590, 720, .5), (210, 540, 660, 1), (256, 480, 570, 1), (278, 450, 530, 1), (690, 490, 590, .95),
              (704, 500, 610, .9), (756, 650, 710, .7), (775, 680, 740, .15), (800, 700, 740, 0)),                                       # Elegant Lightsaber, Guardian's Lightsaber
    "half": ((36, 640, 700, 0), (100, 520, 700, .5), (130, 440, 640, .85), (256, 390, 520, 1), (278, 380, 510, 1), (690, 290, 450, 1),
             (706, 330, 480, 1), (760, 420, 560, .97), (810, 480, 660, .8), (850, 520, 680, .7), (900, 560, 700, .5), (950, 600, 740, .25),
             (985, 640, 740, .12)),                                                                                                      # There Is Another, Snowspeeder Garrison
    "half-sharp": ((110, 640, 700, .3), (130, 580, 640, 1), (256, 330, 390, 1), (278, 305, 360, 1), (690, 260, 330, 1), (758, 270, 360, 1),
                   (860, 450, 560, 1), (890, 560, 680, .76), (920, 640, 720, 0)),                                                        # Rogue Squadron X-wing
    "sweep": ((130, 640, 740, .08), (170, 600, 740, .2), (210, 520, 740, .75), (256, 360, 650, 1), (278, 330, 590, 1), (690, 510, 670, 1),
              (704, 520, 690, 1), (760, 590, 740, .8), (810, 640, 760, .4), (850, 660, 760, .12), (880, 680, 760, 0)),                    # Simple Tricks And Nonsense (V), Virtual Set 16
    "bare": ((120, 640, 700, .3), (170, 560, 680, .9), (256, 440, 540, 1), (278, 430, 520, 1), (690, 440, 520, 1), (760, 480, 580, 1),
             (850, 560, 680, 1), (900, 620, 720, .8), (940, 680, 740, 0)),                                                               # Yub Yub, Commander; Begun, The Clone War Has
}
# the paint as the slips print it: Dark by height (the frames grow lighter towards the foot), Light flat
PAINT = {
    "Dark": {"red": ((36, (160, 30, 44)), (250, (162, 33, 48)), (700, (190, 36, 56)), (985, (206, 58, 72))), "bright-red": ((36, (236, 28, 36)),),
             "green": ((36, (22, 98, 70)), (250, (28, 106, 76)), (700, (28, 124, 90)), (985, (34, 138, 104))),
             "blue": ((36, (20, 76, 118)), (250, (24, 84, 130)), (700, (34, 104, 160)), (985, (52, 112, 166))),
             "teal": ((36, (0, 108, 142)), (250, (0, 117, 151)), (700, (6, 138, 174)), (985, (30, 152, 186))),
             "grey": ((36, (44, 54, 60)), (250, (46, 57, 64)), (700, (54, 80, 96)), (985, (66, 90, 106)))},
    "Light": {"red": ((36, (209, 64, 68)),), "bright-red": ((36, (233, 39, 42)),), "green": ((36, (78, 150, 92)),), "blue": ((36, (5, 112, 176)),),
              "teal": ((36, (4, 159, 184)),), "white": ((36, (246, 244, 237)),)},
}
PAINT_NAMES = {"red": "Red (over an Effect or Interrupt)", "bright-red": "Bright red (over an Effect or Interrupt)", "green": "Green (over a weapon or device)",
               "blue": "Blue (over a starship or vehicle)", "teal": "Teal (over a Defensive Shield)", "grey": "Grey (over a character)", "white": "White (over a character)"}
SHAPE_NAMES = {"side": "whole right side", "slab": "right side, over a ship", "edge": "right side, faint", "slant": "slanted edge", "glow": "soft glow", "cut": "sharp slash",
               "corner": "beside the picture", "corner-wide": "beside the picture, wide", "blade": "beside the picture, narrow", "half": "right half", "half-sharp": "right half, sharp edge",
               "sweep": "two sweeps", "bare": "beside the picture, down to the text"}
DARK_SHAPES, LIGHT_SHAPES = ("side", "slab", "edge", "slant", "glow", "cut"), ("corner", "corner-wide", "blade", "half", "half-sharp", "sweep", "bare")


def choices() -> dict:
    """For the editor: the paints and shapes of each side."""
    return {s: {"paints": [[p, PAINT_NAMES[p]] for p in PAINT[s]], "shapes": [[k, SHAPE_NAMES[k]] for k in ks]}
            for s, ks in (("Dark", DARK_SHAPES), ("Light", LIGHT_SHAPES))}


def family(template: str) -> str:
    """The paint a template's own frame has."""
    for k, v in (("character", "character"), ("weapon", "green"), ("device", "green"), ("starship", "blue"), ("vehicle", "blue"), ("shield", "teal"),
                 ("effect", "red"), ("interrupt", "red")):
        if k in template:
            return v if v != "character" else ("white" if template.startswith("ls") else "grey")
    return ""


def resolve(mix, template: str) -> tuple | None:
    """`paint_mix` of a card -> (side, paint, shape), or None when the frame has no such variation."""
    if isinstance(mix, str):
        mix = dict(zip(("paint", "shape", "under"), mix.split(":")))
    side = "Light" if template.startswith("ls-") else "Dark" if template.startswith("ds-") else ""
    own = family(template)
    if not mix or not side or not own:
        return None
    m = mix if isinstance(mix, dict) else {}
    paint, shape = m.get("paint"), m.get("shape")
    if paint not in PAINT[side] or paint == own:
        return None
    if shape not in (DARK_SHAPES if side == "Dark" else LIGHT_SHAPES):
        shape = ("slant" if own == "red" and paint == "grey" else "side") if side == "Dark" else \
            {"white": "corner", "green": "blade", "red": "bare", "blue": "half", "teal": "half"}[own]
    return side, paint, shape


@lru_cache(maxsize=32)
def mask(shape: str) -> np.ndarray:
    """Share of the other paint, 0..1, on the 1632 x 2220 canvas."""
    R = np.array(SHAPES[shape], float); y = np.arange(0, 1110) - 36.0
    x0, x1, h = (np.interp(y, R[:, 0], R[:, j]) for j in (1, 2, 3))
    h = np.where((y < R[0, 0]) & (R[0, 0] > 60) | (y > R[-1, 0]) & (R[-1, 3] < .05), 0, h)
    t = np.clip((np.arange(816)[None] - 35.0 - x0[:, None]) / (x1 - x0)[:, None], 0, 1)
    m = (t * .6 + t * t * (3 - 2 * t) * .4) * h[:, None]
    return np.asarray(Image.fromarray((m * 65535).astype(np.uint16).astype(np.int32), "I").resize((1632, 2220), Image.BILINEAR), float) / 65535


def _ramp(side: str, paint: str) -> np.ndarray:
    k = PAINT[side][paint]; y = np.arange(2220) / 2 - 36
    return np.stack([np.interp(y, [a for a, _ in k], [c[j] for _, c in k]) for j in range(3)], 1)


@lru_cache(maxsize=1)
def _margin() -> np.ndarray:
    """Where a Light frame has only paint, whatever the card type: the right margin and the strips above and below the picture."""
    m = np.zeros((1110, 816), np.uint8)
    for x0, y0, x1, y1 in ((652, 150, 703, 984), (70, 258, 703, 278), (70, 606, 703, 617)):
        m[y0 + 36:y1 + 36, x0 + 35:x1 + 35] = 255
    return np.asarray(Image.fromarray(m).filter(ImageFilter.GaussianBlur(1.5)).resize((1632, 2220), Image.BILINEAR), float) / 255


def repaint(rgb, side: str, own: str, paint: str, ys, fx: int, fy: int) -> tuple:
    """How much of each pixel is the frame's own paint (0..1), and that pixel in the other paint: shading and scratches keep their lightness."""
    H = len(rgb); lum = rgb @ np.array([.299, .587, .114]); sat = rgb.max(2) - rgb.min(2)
    T = _ramp(side, paint)[ys][:, None, :]; tl = (T @ np.array([.299, .587, .114]))
    if side == "Light":
        d = np.sqrt(((rgb - _ramp(side, own)[ys][:, None, :]) ** 2).sum(2))
        if own == "white":
            p = np.clip((lum - 208) / 22, 0, 1) * np.clip((46 - sat) / 16, 0, 1)
            p[(282 + 36) * 2 - fy:(598 + 36) * 2 - fy, (50 + 35) * 2 - fx:(651 + 35) * 2 - fx] = 0   # not the bright rim of the picture
        else:
            p = np.clip((sat - 34) / 34, 0, 1) * np.clip((230 - d) / 60, 0, 1)
        if own == "blue":
            p *= np.clip((rgb[..., 2] - rgb[..., 0] - 30) / 40, 0, 1)
        elif own in ("red", "green", "teal"):   # not the other colours a frame has: the yellow primer, the type disc
            c = {"red": rgb[..., 0] - np.maximum(rgb[..., 1], rgb[..., 2]), "green": rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2]),
                 "teal": np.minimum(rgb[..., 1], rgb[..., 2]) - rgb[..., 0]}[own]
            p *= np.clip((c - 14) / 30, 0, 1)
        ref = np.median(lum[p > .9]) if (p > .9).any() else 150.
        k = np.clip(lum / ref, .45, 1.35)[..., None]
    else:
        edge = slice(int(1385 - fx), int(1440 - fx))   # the plain margin beside the picture
        ref = np.array([np.median(lum[max(0, y - 40):y + 40, edge]) for y in range(0, H, 40)])
        ref = np.interp(np.arange(H), np.arange(0, H, 40), np.maximum(ref, 20))
        ref[:max(0, 190 - fy)] = ref[max(0, 190 - fy)]; ref[1960 - fy:] = ref[min(H - 1, 1950 - fy)]
        p = np.clip((lum - 14) / 14, 0, 1)
        k = np.clip(lum / ref[:, None], 0, 3)[..., None]
    return p, np.where(k <= 1, T * k, T + (255 - T) * np.clip((k - 1) * (tl[..., None] / (255 - tl[..., None] + 1)), 0, 1))


def frame(src, fx: int, fy: int, template: str, mix, out_dir, own: str = "", templates: dict | None = None, assets=None) -> Path:
    """`src` (drawn at fx, fy of the 1632 x 2220 canvas) with the other paint mixed in; `src` itself when there is none."""
    r = resolve(mix, template)
    if not r:
        return Path(src)
    side, paint, shape = r; own = own or family(template); src = Path(src); raw = src.read_bytes()
    u = (mix.split(":") + ["", ""])[2] if isinstance(mix, str) else str(mix.get("under") or ""); under = None
    o = (templates or {}).get(f"{template[:2]}-{u}") if u and side == "Light" else None
    if o and "starship" not in template and "vehicle" not in template:   # a ship's picture is shorter: its own plate, repainted
        under = (family(f"ls-{u}"), (Path(assets) / o["frame"][0], *o["frame"][1:])); raw += under[1][0].read_bytes()
    dst = Path(out_dir) / f"_frame_mix-{hashlib.sha1(raw + repr((fx, fy, r, u if under else "", own, SHAPES[shape], PAINT[side][paint])).encode()).hexdigest()[:16]}.png"
    if dst.exists():
        return dst
    a = np.asarray(Image.open(src).convert("RGBA")).astype(float); H, W = a.shape[:2]
    ys, xs = np.clip(np.arange(H) + fy, 0, 2219), np.clip(np.arange(W) + fx, 0, 1631)
    w = mask(shape)[np.ix_(ys, xs)]; out = a.copy()
    p, c = repaint(a[..., :3], side, own, paint, ys, fx, fy); w_ = (w * p)[..., None]
    out[..., :3] = a[..., :3] * (1 - w_) + c * w_
    if under:   # the other card's own margin, in the places where both plates have nothing but paint
        b = Image.new("RGBA", (1632, 2220)); f, x_, y_ = under[1]; b.alpha_composite(Image.open(f).convert("RGBA"), (x_, y_))
        b = np.asarray(b).astype(float)[np.ix_(ys, xs)]; q, d = repaint(b[..., :3], side, under[0], paint, ys, fx, fy); q = q[..., None]
        b_ = b[..., :3] * (1 - q) + d * q; v = (w * _margin()[np.ix_(ys, xs)] * (b[..., 3] > 250))[..., None]
        out[..., :3] = out[..., :3] * (1 - v) + (a[..., :3] * (1 - w[..., None]) + b_ * w[..., None]) * v
    Path(out_dir).mkdir(parents=True, exist_ok=True); tmp = dst.with_suffix(f".{id(a)}.tmp")
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(tmp, "PNG"); tmp.replace(dst)
    return dst


SHIELD_BLUE = (74, 146, 216)


def shield(src, paint: str, out_dir) -> Path:
    """A Light Defensive Shield frame with its teal paint in the blue of Virtual Sets 13 to 16."""
    src = Path(src)
    if paint != "blue":
        return src
    raw = src.read_bytes(); dst = Path(out_dir) / f"_frame_shield-{hashlib.sha1(raw + repr(SHIELD_BLUE).encode()).hexdigest()[:16]}.png"
    if dst.exists():
        return dst
    a = np.asarray(Image.open(src).convert("RGBA")).astype(float); rgb = a[..., :3]
    c = np.minimum(rgb[..., 1], rgb[..., 2]) - rgb[..., 0]; p = np.clip((c - 12) / 60, 0, 1); p[:330, :250] = 0   # not the shield disc
    lum = rgb @ np.array([.299, .587, .114]); k = np.clip(lum / np.median(lum[p > .95]), .5, 1.35)[..., None]
    out = a.copy(); out[..., :3] = rgb * (1 - p[..., None]) + np.array(SHIELD_BLUE, float) * k * p[..., None]
    Path(out_dir).mkdir(parents=True, exist_ok=True); tmp = dst.with_suffix(f".{id(a)}.tmp")
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(tmp, "PNG"); tmp.replace(dst)
    return dst


# Dark character frames in the purple-grey of the slips of Virtual Sets 1 to 12: Lab of the frame (left) -> of the slip,
# fitted over the median of the 66 slips below the picture (residual 0.6 in a*, 1.4 in b*; median per lightness 27 to 53)
TONE_L, TONE_A, TONE_B = (.91, -3.0), 3.3, (-1.6, .30)   # L * .91, the blue sweep darker; a* flat; part of the sweep's b* kept
TONE_DISC = (124, 108, 72)                               # the type disc in the frame picture: centre, radius
_M = np.array(((.4124564, .3575761, .1804375), (.2126729, .7151522, .0721750), (.0193339, .1191920, .9503041)))
_W = _M.sum(1)


def _lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    f = c @ _M.T / _W; f = np.where(f > .008856, np.cbrt(f), 7.787 * f + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _rgb(lab: np.ndarray) -> np.ndarray:
    y = (lab[..., 0] + 16) / 116; f = np.stack([y + lab[..., 1] / 500, y, y - lab[..., 2] / 200], -1)
    c = np.clip(np.where(f > .206893, f ** 3, (f - 16 / 116) / 7.787) * _W @ np.linalg.inv(_M).T, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255


FOOT = ((1440, (64, 52, 52)), (1620, (66, 46, 64)), (1740, (70, 42, 80)), (1850, (76, 40, 94)), (2040, (84, 35, 114)))   # y of the plate, paint on the slip


def _store(a: np.ndarray, rgb: np.ndarray, dst: Path) -> Path:
    out = a.copy(); out[..., :3] = np.clip(rgb + .5, 0, 255).astype(np.uint8)
    dst.parent.mkdir(parents=True, exist_ok=True); tmp = dst.with_suffix(f".{id(a)}.tmp")
    Image.fromarray(out, "RGBA").save(tmp, "PNG"); tmp.replace(dst)
    return dst


def tone(src, name: str, out_dir) -> Path:
    """A Dark character frame in another grey: shading, rims and scratches keep their drawing, the type disc its colours."""
    src = Path(src)
    if name not in ("purple-grey", "purple-foot"):
        return src
    raw = src.read_bytes(); dst = Path(out_dir) / f"_frame_tone-{hashlib.sha1(raw + repr((name, TONE_L, TONE_A, TONE_B, FOOT)).encode()).hexdigest()[:16]}.png"
    if dst.exists():
        return dst
    a = np.asarray(Image.open(src).convert("RGBA"))
    if name == "purple-foot":
        rgb = a[..., :3].astype(float); y = np.arange(len(a))
        olive = np.clip((np.minimum(rgb[..., 0], rgb[..., 1]) - rgb[..., 2] - 12) / 20, 0, 1); olive[:420] = 0
        t = np.stack([np.interp(y, [k for k, _ in FOOT], [c[j] for _, c in FOOT]) for j in range(3)], 1)[:, None, :]
        lum = rgb @ np.array([.299, .587, .114]); k = np.clip(lum / max(np.median(lum[olive > .9]), 1), .6, 1.4)[..., None]
        w = (olive * np.clip((y - FOOT[0][0]) / (FOOT[1][0] - FOOT[0][0]), 0, 1)[:, None])[..., None]
        return _store(a, rgb * (1 - w) + t * k * w, dst)
    lab = _lab(a[..., :3].astype(float)); L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    sweep = np.clip(-B - 7, 0, 12)                                    # the blue sweep of the printed frame is darker on the slips
    n = np.stack([L * TONE_L[0] + sweep * TONE_L[1] / 12, np.full_like(A, TONE_A), TONE_B[0] + TONE_B[1] * B], 2)
    n[..., 1] *= np.clip((96 - L) / 40, 0, 1); n[..., 2] *= np.clip((96 - L) / 40, 0, 1)      # the highlights stay white
    w = np.clip((L - 6) / 10, 0, 1) * np.clip((22 - np.hypot(A, B)) / 5, 0, 1)                # not the black boxes, not the colours of the disc
    h, wd = w.shape; yy, xx = np.ogrid[:h, :wd]
    w = np.where((xx - TONE_DISC[0]) ** 2 + (yy - TONE_DISC[1]) ** 2 < TONE_DISC[2] ** 2, 0, w)[..., None]
    return _store(a, _rgb(lab * (1 - w) + n * w), dst)
