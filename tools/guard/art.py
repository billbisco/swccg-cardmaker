#!/usr/bin/env python3
"""The picture on every card: does the cut end inside the art window? A cut taken for another window brings the source card's
own frame, banner or text box along (a combo card without a lore box has a raised banner, so its window ends higher).

    python3 tools/guard/art.py REPO OUT.json [KEYS.json] [--sheet SHEET.webp]

Builds every card with the picture the server would take, and looks at the part that shows through the frame. A straight edge
across nearly the whole window is no picture but a frame: it is reported with its place. Cards whose picture really has such an
edge (a horizon, a wall) are in tests/guard/art_known.json with the edge's place and what it is. Exit code 1 for any other. Needs the network; pictures are
fetched, looked at and dropped again."""
import json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ACROSS, STEP, EDGE = .82, 16, 9   # share of the window's width, grey levels, px (1632 x 2220) next to the frame that may be its bevel


def edges(im, seen, *_):
    """[(share of the way down or across, "row" | "column")] of straight edges across the visible part of a picture.
    im: H x W x 3 array, seen: H x W mask of what the frame lets through."""
    import numpy as np
    g = im.astype(np.float32).mean(-1); out = []
    for name, G, S in (("row", g, seen), ("column", g.T, seen.T)):
        n = S.sum(1); full = np.nonzero(n > .6 * n.max())[0]
        if len(full) < 80: continue
        a, b = full[0] + EDGE, full[-1] - EDGE
        d = np.zeros_like(G); d[3:-3] = G[6:] - G[:-6]
        k = np.ones(5)
        up = ((d > STEP) & S).sum(1) / np.maximum(n, 1); dn = ((d < -STEP) & S).sum(1) / np.maximum(n, 1)
        hit = np.nonzero((np.maximum(up, dn) > ACROSS) & (np.arange(len(n)) > a) & (np.arange(len(n)) < b))[0]
        last = -99
        for y in hit:
            if y - last > 8: out.append((round(float(y - full[0]) / (full[-1] - full[0]), 3), name))
            last = y
    return out


def picture(html, W=1632, H=2220):
    """(array, mask) of the window as a page shows it: the cut picture where the frame is open; None without a picture."""
    import numpy as np
    from PIL import Image
    body = html.split("</style>")[-1]
    px = lambda st, k: float((re.search(rf"(?<![\w-]){k}:(-?[\d.]+)px", st) or [0, 0])[1])
    can = Image.new("RGB", (W, H)); hole = np.zeros((H, W), bool); any_ = False
    for m in re.finditer(r'(<div style="([^"]*overflow:hidden)">)?<img src="file://([^"?]*?_art_[^"?]*)\?[^"]*" style="([^"]*)"', body):
        o, st = m[2] or "", m[4]; x, y, w, h = (px(st, k) for k in ("left", "top", "width", "height"))
        im = Image.open(m[3]).convert("RGB").resize((round(w), round(h))); box = (x, y, x + w, y + h)
        if o:
            ox, oy, ow, oh = (px(o, k) for k in ("left", "top", "width", "height"))
            im = im.crop((0, round(-y), round(ow), round(-y + oh))) if y < 0 or oh < h else im; box = (ox, oy + max(0, y), ox + im.width, oy + max(0, y) + min(im.height, oh))
        X, Y = round(box[0]), round(box[1]); can.paste(im, (X, Y)); hole[max(0, Y):round(box[3]), max(0, X):round(box[2])] = True; any_ = True
    if not any_: return None
    drawn = hole.copy(); open_ = np.ones((H, W), bool); framed = False
    for m in re.finditer(r'<img src="file://([^"?]*(?:/frames/|_frame_)[^"?]*)\?[^"]*" style="([^"]*)"', body):
        f = Image.open(m[1]).convert("RGBA"); x, y = round(px(m[2], "left")), round(px(m[2], "top")); A = Image.new("L", (W, H)); A.paste(f.getchannel("A"), (x, y))
        hole &= np.asarray(A) < 40; open_ &= np.asarray(A) < 40; framed = True
    return np.asarray(can), hole, gaps(drawn, open_) if framed else []


def gaps(drawn, open_):
    """[(side, px)] where the frame's opening runs on past the picture (black shows): looked for on five lines each way."""
    import numpy as np
    ys, xs = np.nonzero(drawn.any(1))[0], np.nonzero(drawn.any(0))[0]; y0, y1, x0, x1 = ys[0], ys[-1], xs[0], xs[-1]; out = []
    for side, n in (("top", y0), ("foot", drawn.shape[0] - 1 - y1), ("left", x0), ("right", drawn.shape[1] - 1 - x1)):
        L = []
        for f in (.3, .4, .5, .6, .7):
            x, y = round(x0 + f * (x1 - x0)), round(y0 + f * (y1 - y0)); k = 0
            at = lambda k: open_[(y0 - k, x) if side == "top" else (y1 + k, x) if side == "foot" else (y, x0 - k) if side == "left" else (y, x1 + k)]
            if at(0):
                while k < min(n, 200) and at(k + 1): k += 1
            L.append(k)
        k = sorted(L)[2]
        if 2 < k < 120: out.append((k, f"{side}: opening runs past the picture"))   # 120 and more: no opening of ours (a card drawn as one picture)
    return out


def server_art(server, tmp):
    import glob
    seen = [None]

    def art(g, s, back):
        if g != seen[0]:   # the pictures of the card before are not needed any more
            for p in glob.glob(tmp + "/d/cache/*"): os.path.isfile(p) and os.unlink(p)
            seen[0] = g
        f = server.resolve_art(s); b = None
        if back:
            try: b = server.resolve_art(s, "back")
            except Exception: b = None
        return f, b
    return art


def known():
    try: K = json.load(open(HERE.parents[1] / "tests/guard/art_known.json", encoding="utf-8"))
    except FileNotFoundError: return {}
    return {k: v for k, v in K.items() if not k.startswith("_")}


def fresh(known, found):
    """Is there an edge that the list does not have at that place? A listed card is only excused for what was looked at."""
    if not known: return True
    return any(not any(d == kd and abs(x - kx) <= (2 if "opening" in d else .03) for kx, kd in known["at"]) for x, d in found)


def main():
    v = sys.argv[1:]; sheet = v.pop(v.index("--sheet") + 1) if "--sheet" in v else None; v = [x for x in v if x != "--sheet"]
    out = Path(v[1]).resolve(); want = set(json.load(open(v[2]))) if len(v) > 2 else None; sheet = sheet and Path(sheet).resolve()
    import layout, glob
    import numpy as np
    from PIL import Image
    a, b, r, s, repo, tmp = layout.setup(v[0], online=True); O = {}; bad = []; t0 = time.time(); K = known(); n = none = 0; done = {}; last = None; g = lambda k: k.split("@")[0].split("/")[0]
    for k, era, c in layout.cards(a, b, s, want, server_art(s, tmp)):
        if want is not None and k not in want: continue
        try:
            if era == "error": raise RuntimeError(c)
            n += 1
            if not c.get("art"): none += 1; O[k] = "no picture"; continue
            same = json.dumps([g(k), k.endswith("/back"), c["template"], era, *(c.get(x) for x in ("no_lore_box", "text_grow", "art", "side", "layout", "disc2")), len(str(c.get("game_text") or "")) if c.get("pc_type") or c.get("text_grow") else 0], default=str)
            if same in done: O[k] = done[same]; continue   # another version of the card with the same window and picture
            wide = r.is_wide(r.TEMPLATES[c["template"]]) if hasattr(r, "is_wide") else False
            p = picture(r.build_html(c), *((2220, 1632) if wide else (1632, 2220)))
            if p is None: O[k] = "not drawn"; continue
            e = edges(*p[:2]) + p[2]; done.clear() if last != g(k) else None; last = g(k); done[same] = O[k] = "good" if not e else "see the version before"
            if e:
                O[k] = [era, c["template"], c.get("title"), e]
                if fresh(K.get(k), e): bad.append(k)
                if sheet and fresh(K.get(k), e) and len(bad) <= 400:
                    im = Image.fromarray((p[0] * p[1][..., None]).astype("uint8")); im = im.crop(im.getbbox() or (0, 0, 10, 10)); im.thumbnail((220, 220)); (out.parent / "art").mkdir(exist_ok=True); im.save(out.parent / "art" / (re.sub(r"\W", "_", k) + ".png"))
        except Exception as x:
            O[k] = "error " + repr(x)[:120]
        for p in glob.glob(tmp + "/*g-*"): os.path.isfile(p) and os.unlink(p)
        if n % 500 == 0: print(n, len(bad), round(time.time() - t0), flush=True); json.dump(O, open(str(out) + ".part", "w"), ensure_ascii=False)
    json.dump(O, open(out, "w"), ensure_ascii=False, indent=1); Path(str(out) + ".part").unlink(missing_ok=True)
    er = [k for k, x in O.items() if isinstance(x, str) and x.startswith("error")]
    print(f"{n} faces, {none} without a picture, {len(er)} errors {er[:5]}, {len(bad)} with a frame edge inside the window: {bad[:40]}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
