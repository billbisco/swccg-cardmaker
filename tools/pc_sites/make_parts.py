"""Rev 115 (#66): the coloured lightsaber windows and the disc rings of the Players Committee's sites: medians of its own pictures.
usage: make_parts.py REPO FOLDER_OF_PICTURES sites.json     sites.json: id -> side, force counts, ring_icons, expansion (from adapter.gemp_to_spec)"""
import json, sys
import numpy as np
from PIL import Image
repo, pics, src = sys.argv[1:4]; sys.path.insert(0, repo); import pc_sites   # noqa: E402
I = json.load(open(src))


def pic(g):
    a = Image.open(f"{pics}/{g}.webp").convert("RGB")
    return a.rotate(180) if I[g]["side"] == "Dark" else a


med = lambda L, box: Image.fromarray(np.median(np.stack([np.asarray(pic(g).crop(box), float) for g in L]), 0).round().astype(np.uint8))
grey = lambda g: np.ptp(np.asarray(pic(g), int)[260:300, 994:999].reshape(-1, 3).mean(0)) < 25
n_of = lambda g, k: int(I[g].get(k + "_force_count") or 1) if I[g].get(k + "_force") else 0
one = lambda g: not np.median(np.asarray(pic(g).convert("L"))[57:60, 97:110]) < 30    # the Dark box in its ordinary height
for half, K in (("light", "L"), ("dark", "D")):
    x, y, w, h = pc_sites.SLOT[K]; b = [(x - 72.5) / 2, (y - 70.5) / 2, (x + w - 72.5) / 2, (y + h - 70.5) / 2]
    b = [int(np.floor(b[0])), int(np.floor(b[1])), int(np.ceil(b[2])), int(np.ceil(b[3]))]
    for n in (1, 2, 3):
        L = [g for g in I if I[g]["side"] == "Light" and n_of(g, half) == n and (one(g) or n == 3)]; print(half, n, len(L))
        if L:
            m = med(L, b); m = m.resize((m.width * 2, m.height * 2), Image.LANCZOS)
            m.transform((w, h), Image.AFFINE, (1, 0, x - (2 * b[0] + 72.5), 0, 1, y - (2 * b[1] + 70.5)), Image.BICUBIC).save(f"{repo}/assets/loc/pc-saber-{half}-{n}.png")
cx, cy = (pc_sites.DISCS[0][0] - 72.5) / 2, (pc_sites.DISCS[0][1] - 70.5) / 2
ep = [g for g in I if {"episode1", "episode7"} & set(I[g].get("ring_icons") or []) and not I[g].get("expansion") and grey(g)]
sp = [g for g in I if I[g].get("expansion") and grey(g)]
for n, L in (("ep", ep), ("sphere", sp)):
    m = med(L, (int(cx) - 22, int(cy) - 22, int(cx) + 22, int(cy) + 22)); print(n, len(L))
    big = np.asarray(m.resize((88, 88), Image.LANCZOS)).astype(float); yy, xx = np.mgrid[:88, :88]
    al = np.clip((38 - np.hypot(xx - 43.5, yy - 43.5)) / 5, 0, 1) * 255
    Image.fromarray(np.dstack([big, al]).round().astype(np.uint8)).crop((4, 4, 84, 84)).save(f"{repo}/assets/icons/pc-rings/site-{n}.png")
