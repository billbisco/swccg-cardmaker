"""The first slips of the Original Virtual Sets (2002 to 2005), STANDARD rev 122.

**Frame.** The first slips of Virtual Sets 5 to 11, Light side (May 2003 to December 2005), were drawn on frames of their own: one flat, deep
paint (red for Effects and Interrupts, dark green for weapons and devices, blue for ships, teal for shields, white with grey-green scratches for
characters), neutral grey boxes, and coarser scratches than Decipher's. The slips of 2006 have the printed frames again. A card asks for it with
`slip_frame`: "first". Below the picture the scratches are those of the slips (`assets/frames/first-*.png`, cut from the slips of Virtual Sets 9
to 11, which survive at card size; the shield's from Weapons Display); above it, where a half slip shows nothing, the printed scratches stay
and take the same colours, so that the card is one piece. Boxes, rims and discs keep their places.

**Cards.** `gempdata/first_slips.json` has the first printings themselves: what differs from the later card of the same set in `cards/vsN`
(words, printed line breaks, numbers, number on the slip). Their ids are GEMP's, "1105_6o" (o = original, o1 = the slip corrected once).
"""
from __future__ import annotations
import base64, copy, hashlib, json, re
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import paint_mix

HERE = Path(__file__).resolve().parent
PAINT = {"red": (165, 27, 20), "green": (43, 99, 34), "blue": (1, 103, 161), "teal": (1, 135, 155), "white": (255, 255, 255)}   # median of the slips
PLATE = {"red": "red", "green": "green", "blue": "ship", "teal": "teal", "white": "char"}
# our boxes on the 1632 x 2220 canvas: x0, y0, x1, y1 (outer edge); what lies outside them is paint. First number: where the foot begins.
BOXES = {"red": (1424, (239, 1475, 1391, 1595), (239, 1633, 1391, 2026)), "green": (1424, (241, 1475, 1393, 1599), (241, 1633, 1393, 2027)),
         "teal": (1424, (239, 1475, 1391, 1595), (239, 1633, 1391, 2026)),
         "blue": (1546, (200, 1400, 1440, 1543), (270, 1575, 1390, 1675), (297, 1704, 1347, 2030), (195, 1826, 268, 2022)),
         "white": (1440, (286, 1490, 1370, 1586), (290, 1636, 1348, 2028), (190, 1818, 258, 2022))}


def family(template: str) -> str:
    """Light frames the first slips have: "" for every other."""
    return paint_mix.family(template) if template.startswith("ls-") and "podracer" not in template else ""


def _own(rgb: np.ndarray, own: str) -> np.ndarray:
    """Share of the frame's own paint, 0..1."""
    lum = rgb @ np.array([.299, .587, .114]); sat = rgb.max(2) - rgb.min(2)
    if own == "white":
        return np.clip((lum - 208) / 22, 0, 1) * np.clip((46 - sat) / 16, 0, 1)
    return np.clip((sat - 34) / 34, 0, 1)


@lru_cache(maxsize=8)
def _plate(name: str) -> np.ndarray:
    """The slips' scratches on the canvas, RGBA with colour times alpha."""
    a = np.asarray(Image.open(HERE / f"assets/frames/first-{name}.png").convert("RGBA")).astype(np.float32); a[..., :3] *= a[..., 3:] / 255
    im = [np.asarray(Image.fromarray(a[..., i]).resize((1490, 844), Image.BICUBIC)) for i in range(4)]
    out = np.zeros((2220, 1632, 4), np.float32); y = 617 * 2 + 71; out[y:y + 844, 71:71 + 1490] = np.stack(im, 2); return np.clip(out, 0, 255)


def _foot(own: str, grow: int) -> np.ndarray:
    """1 where the foot shows nothing but paint and scratches (canvas)."""
    y0, *boxes = BOXES[own]; m = Image.new("L", (1632, 2220), 0); d = ImageDraw.Draw(m)
    d.rectangle((160, y0 - grow, 1464, 2058), fill=255)
    for i, (x0, a, x1, b) in enumerate(boxes):
        side = x1 < 300                                                         # deploy and forfeit stay
        d.rounded_rectangle((x0, a - (0 if side else grow), x1, b - (grow if not side and b < 1700 else 0)), 16, fill=0)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255


def frame(src, fx: int, fy: int, template: str, out_dir, grow: int = 0) -> Path:
    """`src` (drawn at fx, fy of the 1632 x 2220 canvas) as the first slips have it; `src` itself for frames they do not have."""
    own = family(template); src = Path(src)
    if own not in PAINT:
        return src
    raw = src.read_bytes(); P = HERE / f"assets/frames/first-{PLATE[own]}.png"
    dst = Path(out_dir) / f"_frame_first-{hashlib.sha1(raw + P.read_bytes() + repr((fx, fy, own, grow, PAINT[own], BOXES[own], 2)).encode()).hexdigest()[:16]}.png"
    if dst.exists():
        return dst
    a = np.asarray(Image.open(src).convert("RGBA")).astype(np.float32); H, W = a.shape[:2]; rgb = a[..., :3]
    yy, xx = np.mgrid[0:H, 0:W]; yy += fy; xx += fx
    lum = rgb @ np.array([.299, .587, .114], np.float32); p = _own(rgb, own)
    sil = lum[..., None] + .22 * (rgb - lum[..., None]); paint = np.array(PAINT[own], np.float32)
    if own == "white":
        flat = np.broadcast_to(paint, rgb.shape)
    else:
        ref = np.median(lum[p > .9]) if (p > .9).any() else 150.
        flat = paint * np.clip(lum / ref, .7, 1.15)[..., None]
    w = p[..., None]; new = sil * (1 - w) + flat * w
    disc = np.clip((np.hypot(xx - 270, yy - 263) - 122) / 6, 0, 1)[..., None]    # the type disc keeps its colours
    new = rgb * (1 - disc) + new * disc
    ys, xs = np.clip(yy[:, 0], 0, 2219), np.clip(xx[0], 0, 1631)
    f = _foot(own, grow)[np.ix_(ys, xs)][..., None]; s = _plate(PLATE[own])
    if grow:   # a taller text box: what lies above it has gone up with it
        up = np.roll(s, -grow, 0); row = BOXES[own][3 if own == "blue" else 2][1] - grow; s = np.concatenate([up[:row], s[row:]])
    s = s[np.ix_(ys, xs)]
    new = new * (1 - f) + (paint * (1 - s[..., 3:] / 255) + s[..., :3]) * f
    return paint_mix._store(a.astype(np.uint8), new, dst)


# what a card of cards/vsN keeps of its later slip only
LATER = ("game_text", "game_text_lines", "text_slip", "mark_at", "text_grow", "slip_frame", "caption_color", "credit_size", "credit_color", "lore_slip", "expansion_style", "errata_mark", "frame_tone", "frame_wear")


def cards(ovs: dict) -> dict:
    """GEMP id ("1105_6o") -> the first printing, built on the later card of the same set; `ovs`: those cards by GEMP id."""
    out = {}
    for g, d in json.loads((HERE / "gempdata/first_slips.json").read_text(encoding="utf-8")).items():
        if g.startswith("_"):
            continue
        vs, n = d["card"].split("/"); base = f"{1100 + int(vs)}_{n.lstrip('0')}"
        c = {k: v for k, v in copy.deepcopy(ovs[base]).items() if k not in LATER}
        if d.get("face") == "back":
            c.update(title=c.pop("title_back"), destiny=c.pop("destiny_back", None) or "7", caption=c.pop("caption_back", None) or "", art=c.pop("art_back"), **{k: None for k in ("game_text_back", "game_text_back_lines")})
        c.update({k: v for k, v in d.items() if k not in ("card", "face", "picture")}); out[g] = dict(c, gempId=g, first_of=base)
    return out


def number_html(s: str, n: str, color: str, esc) -> str:
    """The number of the first slips: the set in a small disc, a dot, the card's number."""
    fs = 31 if len(s) > 1 else 36
    return (f'<span style="display:inline-block;position:relative;width:44px;height:44px;vertical-align:-7px;margin-right:3px">'
            f'<svg width="44" height="44" viewBox="0 0 44 44" style="position:absolute;left:0;top:0"><circle cx="22" cy="22" r="21.5" fill="{color}"/>'
            f'<text x="22" y="{22 + fs * .355:.1f}" text-anchor="middle" font-family="AGMedExt" font-size="{fs}" textLength="{25 if len(s) > 1 else 21}" lengthAdjust="spacingAndGlyphs" fill="#000">{esc(s)}</text></svg></span>•{esc(n)}')


def pilot_disc() -> str:
    return ('<svg class="gt-icon" viewBox="0 0 60 60" style="height:62px;width:62px"><circle cx="30" cy="30" r="27.5" fill="#fff200" stroke="#231f20" stroke-width="2.6"/>'
            '<text x="31" y="48" text-anchor="middle" font-family="AGCn" font-size="52" fill="#231f20" stroke="#231f20" stroke-width="1">P</text></svg>')


# The Dark Defensive Shields of the Master List of 27 April 2013: the red of the Effect runs into the blue over a longer way and the blue is
# lighter: paint of the left margin by height (y of the 745 x 1039 card), median of six slips
FADE_2013 = ((640, (187, 27, 60)), (690, (170, 22, 67)), (715, (158, 26, 73)), (740, (133, 44, 90)), (765, (108, 73, 110)), (790, (86, 101, 131)), (815, (68, 127, 158)),
             (840, (62, 145, 178)), (865, (61, 155, 187)), (890, (61, 158, 187)), (915, (61, 158, 185)), (965, (60, 157, 178)), (1000, (60, 157, 176)))


def shield_2013(src, fx: int, fy: int, out_dir) -> Path:
    """The Dark shield frame ("ds-shield-fade") with the fade of the slips of 2013."""
    src = Path(src); raw = src.read_bytes(); dst = Path(out_dir) / f"_frame_shield13-{hashlib.sha1(raw + repr(FADE_2013).encode() + b'2').hexdigest()[:16]}.png"
    if dst.exists():
        return dst
    a = np.asarray(Image.open(src).convert("RGBA")).astype(np.float32); rgb = a[..., :3]; H, W = a.shape[:2]
    y = (np.arange(H) + fy) / 2 - 35.5; want = np.stack([np.interp(y, [k for k, _ in FADE_2013], [c[j] for _, c in FADE_2013]) for j in range(3)], 1)
    have = np.median(rgb[:, 181 - fx:215 - fx], 1); have = np.stack([np.convolve(np.pad(have[:, j], 6, "edge"), np.ones(13) / 13, "valid") for j in range(3)], 1)
    d = (want - have) * np.clip((y - 640) / 50, 0, 1)[:, None]
    m = Image.new("L", (W, H), 255); dr = ImageDraw.Draw(m)
    for x0, y0, x1, y1 in ((262, 1484, 1376, 1588), (268, 1640, 1368, 2012)):   # banner and text box
        dr.rectangle((x0 - fx, y0 - fy, x1 - fx, y1 - fy), fill=0)
    w = np.asarray(m.filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255 * np.clip((rgb.max(2) - 30) / 60, 0, 1) * (a[..., 3] > 0)
    out = rgb + d[:, None, :] * w[..., None]
    x0, y0, x1, y1 = 262 - fx, 1484 - fy, 1376 - fx, 1588 - fy; b = np.median(rgb[y0 + 30:y1 - 30, x0 + 40:x1 - 40].reshape(-1, 3), 0)   # the banner, paler than its frame's blue
    out[y0:y1, x0:x1] += (np.array((60, 159, 183), np.float32) - b) * np.clip((out[y0:y1, x0:x1].max(2) - 60) / 60, 0, 1)[..., None]
    return paint_mix._store(a.astype(np.uint8), out, dst)


@lru_cache(maxsize=1)
def shields() -> dict:
    """The Defensive Shields of the Master List of 27 April 2013, GEMP id -> spec (gempdata/shields_2013.json)."""
    D = {g: d for g, d in json.loads((HERE / "gempdata/shields_2013.json").read_text(encoding="utf-8")).items() if not g.startswith("_")}
    for d in D.values():
        if d.get("grabber_at"):   # beside the banner, as on the slip
            x, y, w = d.pop("grabber_at")
            d["extras"] = [{"id": "grabber", "kind": "image", "x": x, "y": y, "w": w, "h": w,
                            "data": "data:image/png;base64," + base64.b64encode((HERE / "assets/icons/grabber-fist.png").read_bytes()).decode()}]
    return D
