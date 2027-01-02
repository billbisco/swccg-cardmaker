"""The small print of the Players Committee's systems (47 cards of Virtual Sets 0 to 27, each read and measured on its own 745 x 1039 picture):
name, errata mark and credit under the card, the two halves of the older legal line, the discs in the margin. Light and Dark cards are one
layout turned by 180 degrees; only the discs and square icons stand upright on both. The newer one-piece legal line and the art credit are part
of the picture itself. Places are master px (1632 x 2220) before a Dark card is turned. gempdata/pc_systems.json says what each card carries."""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
SPHERE, EPISODE, BOX = (185, 228), (185, 325), (1445, 1801)   # centres; the square icon (Clone Army, Separatist) stands there on the finished card, Light or Dark
LEFT, RIGHT, MIDDLE = (201, 1895), (1427, 1892), (1427, 1103)   # the halves of the line; the one-piece line (only where the picture is not the PC's own)
MARK = {False: (0, -35), True: (-6, -24)}   # the set mark from the template's slot, Light / Dark
SABER, SABER_K = {"light": (236, 1743), "dark": (1118, 367)}, .99   # the lightsaber windows of the sites (pc_sites), fitted on ten pictures
FOOT_DY = -1504   # Death Star (V) 216_7 prints no Light half: line and name stand at its foot, upright
SQUARES = {"clone-army": "icons/pc-gameaid-named/clone-army.png", "separatist": "icons/pc-gameaid-named/separatist.png"}


def on(card: dict) -> bool:
    return card.get("template") == "loc-system" and isinstance(card.get("pc_system"), dict) and card.get("lang") != "ja"


def own_picture(card: dict) -> bool:
    """The picture is the PC's card itself: it has the one-piece line and the art credit."""
    return bool(card.get("art_scan"))


def _turn(card: dict, html: str, cx: float, cy: float) -> str:
    """Upright on the finished card."""
    return html if card.get("side") != "Dark" else \
        f'<div style="position:absolute;left:0;top:0;width:1632px;height:2220px;transform-origin:{cx:g}px {cy:g}px;transform:rotate(180deg)">{html}</div>'


def discs(card: dict, uri) -> str:
    d, out = card["pc_system"], []
    for f, (cx, cy), size in ((card.get("expansion_icon") if d.get("sphere") else None, SPHERE, 48), (f'icons/pc-rings/{d["episode"]}.png' if d.get("episode") else None, EPISODE, 54)):
        if f:
            out.append(_turn(card, f'<div style="position:absolute;left:{cx - 36}px;top:{cy - 36}px;width:72px;height:72px;border-radius:50%;background:#2a2a2b"></div>'
                             f'<div style="position:absolute;left:{cx - 29}px;top:{cy - 29}px;width:58px;height:58px;border-radius:50%;background:#000"></div>'
                             f'<img src="{uri(ASSETS / f)}" style="position:absolute;left:{cx - size / 2:g}px;top:{cy - size / 2:g}px;width:{size}px;height:{size}px;border-radius:50%">', cx, cy))
    if d.get("square"):
        cx, cy = BOX if card.get("side") != "Dark" else (1632 - BOX[0], 2220 - BOX[1])
        out.append(_turn(card, f'<img src="{uri(ASSETS / SQUARES[d["square"]])}" style="position:absolute;left:{cx - 27}px;top:{cy - 27}px;width:54px;height:54px">', cx, cy))
    return "".join(out)


def line(card: dict, text: str, esc) -> str:
    """The legal line. The data joins the halves of the older one with " / ", Decipher's first on Dark cards."""
    if "DECIPHER" not in text:
        return "" if own_picture(card) else _piece(MIDDLE, -90, esc(text))
    halves = [h.strip() for h in (text.split(" / ") if " / " in text else [text[:text.find("TM, ®")], text[text.find("TM, ®"):]])]
    halves.sort(key=lambda h: "DECIPHER" in h)
    dy = FOOT_DY if card["pc_system"].get("foot") else 0
    return "".join(_piece((x, y + dy), turn, esc(h)) for (x, y), turn, h in zip((LEFT, RIGHT), (90, -90), halves) if h)


def _piece(at: tuple, turn: int, html: str) -> str:
    return (f'<div class="copy" style="position:absolute;left:{at[0] - 30:g}px;top:{at[1] - 600:g}px;width:60px;height:1200px">'
            f'<div class="copyin" style="color:#fff;transform:rotate({turn}deg) scale(.945)">{html}</div></div>')


def label(card: dict, html: str) -> str:
    """Name and marks under the card; on Death Star (V) at the foot of the finished card, upright."""
    return html if not (card.get("side") == "Dark" and card["pc_system"].get("foot")) else \
        f'<div style="position:absolute;left:0;top:0;width:1632px;height:2220px;transform:rotate(180deg)">{html}</div>'


def margins(card: dict, crop, before, bar1: int, bar2: int) -> None:
    """The side margins of the PC's own picture (1343 x 1931 from the card's corner; `before`: untouched; its bars end at row
    bar1 and begin again at bar2): they stay as they are, only what
    we set anew (line, discs, set mark) is covered, with the picture next to it, mirrored."""
    d, dark = card["pc_system"], card.get("side") == "Dark"; split = "DECIPHER" in str(card.get("copyright"))
    top = 235 if not dark else 350 if split and not d.get("foot") else 0
    low = 1530 if d.get("foot") else 1600 if split else 1615 if dark or d.get("square") else 1931
    for x0, x1 in ((0, 98), (1240, 1343)):
        m = before.crop((x0, 0, x1, 1931)); hide = m.crop((66, 0, 82, 1931) if not x0 else (16, 0, 32, 1931)).transpose(0)
        for a, b in ((30, bar1), (bar2, 1910)):   # the picture's own bars are a little wider than ours
            m.paste(hide.crop((0, a, 16, b)), (82 if not x0 else 0, a))
        crop.paste(m, (x0, 0))
        if top: crop.paste(m.crop((0, top, x1 - x0, 2 * top)).transpose(1), (x0, 0))
        y, n, up = low, 200, True
        while y < 1931:   # there and back again over the same 200 rows: no seam, and short of the credit half-way up
            crop.paste((lambda q: q.transpose(1) if up else q)(m.crop((0, low - n, x1 - x0, low))).crop((0, 0, x1 - x0, min(n, 1931 - y))), (x0, y)); y += n; up = not up


def sabers(card: dict, canvas) -> None:
    """The Force icons: coloured lightsabers in the black windows of the bars, under the frame (the same pieces as on the PC's sites)."""
    from PIL import Image
    for half, at in SABER.items():
        if card.get(f"{half}_half_absent"): continue
        n = min(int(card.get(f"{half}_force_count") or 1), 3) if card.get(f"{half}_force", half == "light") else 0
        f = ASSETS / f"loc/pc-saber-{half}-{n}.png"
        p = Image.open(f).convert("RGBA") if n and f.exists() else Image.new("RGBA", (278, 102), (0, 0, 0, 255))
        canvas.alpha_composite(p.resize((round(278 * SABER_K), round(102 * SABER_K)), Image.Resampling.LANCZOS), at)
