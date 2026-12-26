"""Rev 114: how large the Players Committee sets the art credit up the left margin ("Image courtesy of ..."), measured by laying our lettering over
their 745 x 1039 pictures. Most are 51 px (master); long ones were made smaller by hand.   usage: credit_line.py REPO FOLDER_OF_PICTURES OUT.json"""
import json, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

repo, pics, out = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
sys.path[:0] = [repo, repo + "/webapp"]
import adapter, server   # noqa: E402

FONT = repo + "/assets/fonts/HolotableText/HolotableText-Regular.ttf"
R = {}
for gid, c in server.CARDS.items():
    p = f"{pics}/{gid}.webp"
    if not os.path.exists(p) or not gid[:3].isdigit():
        continue
    txt = adapter.gemp_to_spec(c).get("art_credit")
    if not txt:
        continue
    im = cv2.cvtColor(np.asarray(Image.open(p).convert("RGB").resize((745, 1039))), cv2.COLOR_RGB2GRAY).astype(np.float32)
    if im.shape != (1039, 745):
        continue
    strip = np.rot90(im[95:760, 40:86], -1).copy()   # reads left to right now
    best = (-1,)
    for s in np.arange(.60, 1.09, .01):
        f = ImageFont.truetype(FONT, 25.5 * s * 4); w = int(f.getlength(txt) / 4) + 6
        if w > strip.shape[1]:
            continue
        t = Image.new("L", (w * 4, 30 * 4), 128); d = ImageDraw.Draw(t)
        d.text((12, 60), txt, font=f, fill=255, anchor="lm", stroke_width=10, stroke_fill=0); d.text((12, 60), txt, font=f, fill=255, anchor="lm", stroke_width=2, stroke_fill=255)
        q = np.asarray(t.resize((w, 30), Image.BOX)).astype(np.float32)
        r = cv2.matchTemplate(strip, q, cv2.TM_CCOEFF_NORMED); _, v, _, at = cv2.minMaxLoc(r)
        if v > best[0]:
            x0 = at[0] + 3; best = (round(float(v), 3), round(float(s), 2), 760 - (x0 + (w - 6) / 2), 40 + at[1] + 15)
    R[gid] = dict(match=best[0], size=best[1], y=best[2] if len(best) > 2 else None, x=best[3] if len(best) > 3 else None, text=txt)
json.dump(R, open(out, "w"), indent=0, ensure_ascii=False)
