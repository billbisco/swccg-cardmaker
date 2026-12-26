"""Rev 115 (#66): the Players Committee's sites. Its plate is ours (Bardez's), 0.4 % larger; all else is measured on 138 of its pictures
(745 x 1039, turned): the text always at the ordinary size, closed up or set in two lines when long, never smaller; coloured lightsabers; the
expansion and Episode discs on the rim with the legal line hanging below them; name, errata mark and credits up the side, because the PC sets
the card as a portrait card and turns it a quarter. Places are master px (2220 x 1632) before a Dark card is turned."""
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
AFFINE = {"Light": (1.0039, 2.39, 1.0040, -2.20), "Dark": (1.0037, -0.94, 1.0032, -0.57)}   # x' = a x + b, y' = c y + d
CX = 1113.5                      # titles and texts stand on the card's middle, whatever the icons leave free
# a card with two lines on either half has a second plate: both boxes 28 px taller, the bars nearer the picture, the icons 5 px further in
DARK_TWO, LIGHT_TWO, ICONS_IN = (10, 18), (10, 16), 5
DISCS = ((2028.5, 474.5), (2028.5, 564.5))
LEGAL_END = (467, 527, 633)      # where the legal line ends (it reads upward), with no, one and two discs
COPY_X = 2020
LOW = {"skywalker": (2028.5, 1258.5)}
SHIPS = ("PROFUNDITY", "INVISIBLE HAND", "EXECUTOR", "FIRST LIGHT", "SUPREMACY")
LABELS = {"art_credit": {"italic": False, "size": 50.4, "y": -194}, "concept": {"size": 56.7, "y": -183}}
SLOT = {"L": (240, 1216, 278, 102), "D": (1709, 304, 278, 102)}   # the lightsaber windows, laid under the frame


def on(card: dict) -> bool:
    return card.get("template") == "loc-site" and str(card.get("set_mark") or "").startswith("pc:") and not card.get("pc_type") \
        and not card.get("dc_top") and not card.get("decipher_print") and card.get("lang") != "ja"


def two(card: dict) -> bool:
    L = card.get("pc_lines") or {}
    return any(len(L.get(k) or ()) == 2 for k in ("game_text", "dark_text"))


def places(card: dict, t: dict) -> dict:
    a, b, c, d = AFFINE["Dark" if card.get("side") == "Dark" else "Light"]
    r = lambda q: (round(q[0] * a + b, 1), round(q[1] * c + d, 1), round(q[2] * a, 1), round(q[3] * c, 1))
    ax, ay, aw, ah = t["art"][0] - 4, t["art"][1] - 4, t["art"][2] + 8, t["art"][3] + 8   # under the rim on every side
    if absent(card):   # the full-art (AI) and (ALT) ones: the picture is the whole card, only the card's own bar and box lie on it
        ax, ay, aw, ah = 140, 140, 1940, 1352; r = lambda q: q
    t = dict(t, art=tuple(int(round(v)) for v in r((ax, ay, aw, ah))), pc_two=two(card), title_cx=CX, set_icon_abs=(1981, 218) if card.get("side") == "Dark" else (1999, 1343) if absent(card) else (1999, 198))
    if max(len(card.get("light_icons") or ()), len(card.get("dark_icons") or ())) > 2:
        t["slot_pitch"] = 109
    return dict(t, ls_slot0=t["ls_slot0"] - ICONS_IN, ds_slot0=t["ds_slot0"] + ICONS_IN) if t["pc_two"] else t


def absent(card: dict) -> bool:
    return bool(card.get("light_half_absent") or card.get("dark_half_absent"))


def frame_moved(frame, card: dict):
    """The assembled frame (2220 x 1632) in the PC's size, its lightsabers under it."""
    from PIL import Image
    a, b, c, d = AFFINE["Dark" if card.get("side") == "Dark" else "Light"]
    im = frame.transform(frame.size, Image.Transform.AFFINE, (1 / a, 0, -b / a, 0, 1 / c, -d / c), Image.Resampling.BICUBIC)
    base = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    dl, dd = (-LIGHT_TWO[0], DARK_TWO[1]) if two(card) else (0, 0)
    for k, half in (("L", "light"), ("D", "dark")):
        if card.get(f"{half}_half_absent"):
            continue
        n = min(int(card.get(f"{half}_force_count") or 1), 3) if card.get(f"{half}_force", half == "light") else 0
        x, y, w, h = SLOT[k]
        p = Image.open(ASSETS / f"loc/pc-saber-{half}-{n}.png").convert("RGBA") if n else Image.new("RGBA", (w, h), (0, 0, 0, 255))
        base.alpha_composite(p, (x, y + (dd if k == "D" else dl)))
    base.alpha_composite(im)
    if absent(card):
        import numpy as np
        if card.get("side") == "Dark":   # behind the clear box of the frame
            black = Image.new("RGBA", base.size, (0, 0, 0, 0)); black.paste((0, 0, 0, 255), (262, 186, 1960, 320)); black.alpha_composite(base); base = black
        a_ = np.array(base); y0, y1 = (1202, 1464) if card.get("side") != "Dark" else (174, 432); a_[:y0, :, 3] = a_[y1:, :, 3] = 0; a_[:, :244, 3] = a_[:, 1984:, 3] = 0
        base = Image.fromarray(a_)
    return base


def second_plate(fa):
    """The rows of the assembled frame (before it is moved) for texts of two lines."""
    old = fa.copy(); up, down = DARK_TWO
    fa[160 + down:345 + down] = old[160:345]; fa[100 - up:160 - up] = old[100:160]; fa[160 - up:160 + down] = old[122:123]
    up, down = LIGHT_TWO
    fa[1126 - up:1300 - up] = old[1126:1300]; fa[1345 + down:1384 + down] = old[1345:1384]
    n = up + down + 45; k = (n - 45) // 2   # the metal of the box, its middle rows once more
    fa[1300 - up:1345 + down] = __import__("numpy").concatenate([old[1300:1322 + k], old[1322 - (n - 22 - k) + 23:1345]])[:n]
    return fa


def text_div(light: bool, body: str, n: int, plate2: bool, css: str = "") -> str:
    """One half's text: lines split by <br class="pb">; the script below sets each on the middle and closes it up."""
    cy = (1394 if plate2 else 1390) if light else (250 if plate2 else 242)
    turn = "" if light else "transform:rotate(180deg);"
    lines = "".join(f'<div class="pln"><span>{x}</span></div>' for x in body.split('<br class="pb">'))
    return (f'<div class="{"ltext" if light else "dtext"} gt pcloc" data-lines="{n}" style="position:absolute;left:{CX - 848:g}px;top:{cy - 62}px;width:1696px;height:124px;'
            f'padding:0;display:flex;flex-direction:column;justify-content:center;align-items:center;{"font-size:58px;" if plate2 else ""}{turn}{css}">{lines}</div>')


CSS = """
    .pcloc .gt-icon{transform:scale(.93)} .ltext .nol{color:#111}
    .pcloc{font-size:62px;line-height:61px;letter-spacing:-.25px} .pcloc .pln{white-space:nowrap;text-align:center}
    .ltitle,.dtitle{font-size:52.9px;letter-spacing:3.73px;padding-top:0;line-height:1} .ltitle,.dtitle{-webkit-text-stroke:.6px currentColor} .ltitle{color:#111;transform:scaleY(1.125)} .dtitle{transform:rotate(180deg) scaleY(1.125)}
    .ltitle .dot,.dtitle .dot{font-size:.8em;margin-right:-6px;margin-left:-4px;vertical-align:.02em} .pcdia{margin-right:0!important}"""

# a line too long for the box is closed up; a card of nobody's own (no printed breaks) goes to two lines first, and only then gets smaller
JS = """
      document.querySelectorAll('[data-bar]').forEach(function (d) {   // a title: the card's middle; if it is too long for that, its bar's
        const [c, h, own] = d.dataset.bar.split(' ').map(Number), sp = d.querySelector('span.lt'), R = document.getElementById('card').getBoundingClientRect();
        if (!sp) return; let r = sp.getBoundingClientRect(), w = r.width;
        if (w > 2 * h - 24) { sp.style.transform = 'scaleX(' + ((2 * h - 24) / w) + ')'; r = sp.getBoundingClientRect(); w = r.width; }
        const to = own || Math.abs(1113.5 - c) + w / 2 > h - 20 ? c : 1113.5;
        sp.style.position = 'relative'; sp.style.left = (d.classList.contains('dtitle') ? -1 : 1) * (to - (r.left + r.right) / 2 + R.left) + 'px';
      });
      document.querySelectorAll('.pcloc').forEach(function (d) {
        const wide = 1678, spans = () => [...d.querySelectorAll('.pln > span')];
        spans().forEach(s => { s.style.display = 'inline-block'; });
        if (spans().length === 1 && spans()[0].offsetWidth * .855 > wide) {
          const s = spans()[0]; d.dataset.lines = 2; s.style.whiteSpace = 'normal'; s.style.textWrap = 'balance'; s.style.maxWidth = wide + 'px';
          for (let f = parseFloat(getComputedStyle(d).fontSize); f > 30 && s.offsetHeight > 126; f -= 1) { d.style.fontSize = f + 'px'; d.style.lineHeight = Math.min(61, f) + 'px'; }
          return;
        }
        spans().forEach(s => { const w = s.offsetWidth, n = s.textContent.length + s.querySelectorAll('img').length;
          if (w > wide) { s.style.letterSpacing = (-.25 - (w - wide) / n) + 'px'; } });
      });
"""


def side_layer(html: str) -> str:
    """Marks of the portrait card (1632 x 2220), turned a quarter: its foot is the site's left edge."""
    return f'<div style="position:absolute;left:0;top:0;width:1632px;height:2220px;transform-origin:0 0;transform:translate(2220px,0) rotate(90deg)">{html}</div>'


def disc(card: dict, html: str, cx: float, cy: float) -> str:
    """A disc stands upright on the finished card: turned on a Dark card, which is turned as a whole."""
    return html if card.get("side") != "Dark" else f'<div style="position:absolute;left:0;top:0;width:2220px;height:1632px;transform-origin:{cx:g}px {cy:g}px;transform:rotate(180deg)">{html}</div>'


def title(t: str) -> str:
    """As the PC letters it: curly apostrophes, the names of ships in italics (PROFUNDITY: DOCKING BAY)."""
    return re.sub(r"^([•◊◇]*)(%s)(?=:)" % "|".join(SHIPS), r"\1_\2_", t.replace("'", "’"))


def bar(icons: int, light: bool, marker: bool = False) -> str:
    """Where a title may stand: the middle of its bar and half the bar's length (master px), for the script."""
    right = 2 * (739 + 55 * (4 - icons)) + 72.5 - (364 if marker else 0); left = 2 * 228 + 72.5
    c, h = (left + right) / 2, (right - left) / 2
    return f' data-bar="{c if light else 2 * CX - c:g} {h:g} {int(marker)}"'


def art_rect(side: str, full: bool = False) -> tuple:
    """The picture in the PC's own scan (1039 x 745, as printed), 2 px more on every side, to match places()."""
    if full:
        return (33.75, 34.75, 1003.75, 710.75) if side != "Dark" else (34.75, 33.75, 1004.75, 709.75)
    return (94.5, 191.6, 949.3, 553.5) if side != "Dark" else (89.8, 191.2, 944.4, 552.8)


def marker(text: str, light: bool, plate2: bool) -> str:
    """Hoth's "1ST MARKER": the PC divides the bar and letters it like the name (six cards)."""
    from base64 import b64encode
    x, y, w, h, c = (1404.5, 1214.5, 30, 110, 1594.5) if light else (812.5, 302.5, 24, 106, 646.5)
    dy = 0 if not plate2 else -LIGHT_TWO[0] if light else DARK_TWO[1]
    src = b64encode((ASSETS / f"loc/pc-marker-{'light' if light else 'dark'}.png").read_bytes()).decode()
    return (f'<img src="data:image/png;base64,{src}" style="position:absolute;left:{x}px;top:{y + dy}px;width:{w}px;height:{h}px">'
            f'<div class="title {"ltitle" if light else "dtitle"}" data-mark="{c}" style="position:absolute;left:{c - 200}px;top:{(1224 if light else 318) + dy}px;width:400px;height:80px"><span class="lt">{text}</span></div>')


def legal_ink(card: dict) -> str:
    if card.get("frame_style") == "ds-starship" or absent(card):
        return "#fff"
    return "#111"


def border_credit(text: str, right: bool) -> str:
    """Credits of a full-art site: in the black border under the picture."""
    at = "right:160px;font-style:italic" if right else "left:152px"
    return (f'<div class="artcredit" style="position:absolute;{at};top:1494px;height:60px;line-height:60px;white-space:nowrap;font-family:AGCn;font-size:51.3px;color:#fff;-webkit-text-stroke:.8px #fff">{text}</div>')


def in_picture(card: dict) -> bool:
    """A full-art site drawn on the PC's own scan: discs and legal line are in the picture already."""
    return absent(card) and bool((card.get("art") or {}).get("rect"))
