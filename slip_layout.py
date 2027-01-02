"""Where the Virtual Block slips put what ours had elsewhere (STANDARD rev 122; gempdata/slip_layout.json, by legacy id).

`column`: the icons of the right margin one by one, [icon, x, y, size] = middle and width on the 745 x 1039 card, as on the slip: three
boxes keep their size and the column grows upwards (ours shrank them), a sphere stands free, a small grabber beside the text box.
`mark`: middle and width of the set mark. `slip_frame`: "mission" = the Mission panel of the slips of Virtual Block 7 (600 dpi slip of Rebel Aces):
deep tan with coarse scratches and round corners, its text box as tall as its lines need.
`plain_spheres`: the spheres inside the text without the black ring.
"""
from __future__ import annotations
import functools, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MM = lambda v: 2 * v + 71                      # noqa: E731   745 px card -> 1632 px master
FREE = {"ds2": "icons/set-ds2-slip.png", "episode1": "icons/ep1-disc.png", "grabber": "icons/grabber-fist.png"}


@functools.lru_cache(maxsize=1)
def data() -> dict:
    return json.loads((HERE / "gempdata/slip_layout.json").read_text(encoding="utf-8"))


def of(gid: str) -> dict:
    return {k: v for k, v in data().get(gid or "", {}).items() if k not in ("title", "slip", "spec")}


def spec_of(gid: str) -> dict:
    """rev 125: what the card's data lacks and its slip shows (Light icons, the picture), for the spec that /api/card gives."""
    return json.loads(json.dumps(data().get(gid or "", {}).get("spec") or {}))


def column(card: dict) -> tuple | None:
    """Free pieces (file, x, y, w, h), box icons, their places, scale, set mark (x, y, size)."""
    c = card.get("slip_column")
    if not c:
        return None
    free = [(FREE[n], MM(x) - s, MM(y) - s, 2 * s, 2 * s) for n, x, y, s in c if n in FREE]
    box = [(n, round(MM(x) - s), round(MM(y) - s), s / 44.5) for n, x, y, s in c if n not in FREE]
    return free, [b[0] for b in box], [b[1:3] for b in box], [b[3] for b in box]


# ---------- the Mission panel ----------
M_TOP, M_BOX, M_CUT = 1190, (1369, 1992), 1560   # panel top, text box top and foot; where a taller box is let in
M_X, M_W, M_SIZE, M_PITCH = 284, 1068, 62.4, 62.6


def wrap(text: str, width: float) -> list:
    from PIL import ImageFont
    f = ImageFont.truetype(str(HERE / "assets/fonts/HolotableText/HolotableText-Regular.ttf"), 1000); out, cur = [], ""
    size = lambda s: f.getlength(re.sub(r"\{[^}]*\}", "MM", re.sub(r"[*_]", "", s)).replace("▼", "M ").replace("▲", "M ")) * M_SIZE / 1000   # noqa: E731
    for w in text.split(" "):
        if cur and size(cur + " " + w) > width:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + [cur]


def mission(card: dict, t: dict, out_dir) -> tuple:
    """-> card, template, frame of a Light Mission as the slip has it."""
    import numpy as np
    from PIL import Image
    L = card["game_text"].split("\n") if "\n" in card["game_text"] else wrap(card["game_text"], M_W)
    g = int(max(0, round((len(L) * M_PITCH + 32) - (M_BOX[1] - M_BOX[0]))))
    src = HERE / "assets/frames/ls-mission-slip.png"; dst = Path(out_dir) / f"_frame_mission-slip-{g}.png"
    if not dst.exists():
        a = np.asarray(Image.open(src).convert("RGBA")).copy()
        if g:
            b = a.copy(); b[M_TOP - g - 4:M_CUT - g] = a[M_TOP - 4:M_CUT]
            tile = a[M_CUT - 110:M_CUT + 110]; gap = np.concatenate([tile[::-1], tile] * (g // 440 + 1))[:g] if g <= 440 else np.resize(tile, (g, *tile.shape[1:]))
            n = 24; gap = gap.astype(float); w = np.linspace(0, 1, n)[:, None, None]; gap[:n] = a[M_CUT - 1 - np.arange(n)] * (1 - w) + gap[:n] * w; gap[-n:] = gap[-n:] * (1 - w) + a[M_CUT + n - 1 - np.arange(n)] * w
            b[M_CUT - g:M_CUT] = gap.astype(np.uint8); a = b
        tmp = dst.with_suffix(f".{id(a)}.tmp"); Image.fromarray(a, "RGBA").save(tmp, "PNG"); tmp.replace(dst)
    x, y, w, h = t["art"]
    t = dict(t, frame=(str(dst), 0, 0), art=(x, y, w, M_TOP - g + 60 - y), card_type=(t["card_type"][0], 1264 - g, 1095, 61), banner_icon=(1272, 1243 - g), game_text=(M_X, M_BOX[0] - g + 24, M_W + 20, M_BOX[1] - M_BOX[0] + g - 40),
             mission_disc=(202, 1406 - g), fill_boxes=[])
    return dict(card, game_text="\n".join(L), text_lines=True, dc_lines_slip=True), t, dst


def text(card: dict, t: dict) -> tuple:
    """x, top of the capitals, size, pitch (master px) for a Mission's text."""
    return M_X, t["game_text"][1] + 11, M_SIZE, M_PITCH
