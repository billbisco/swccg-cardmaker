"""Rev 114 (#68): Epic Events stand on the Objectives' fitted plate; only the disc at the top left is their own. Ours (Bardez) had a brown hub,
an orange and a turquoise sector and, on Light cards, a purple gap round it; the Players Committee's 16 cards and ten printed scans agree on a
dark red hub, a crimson and a green sector and one dark ring to the plate. Our sharp disc is laid where theirs is, in their colours; the ring is the
median of their pictures.   usage: make_epic_frames.py FOLDER_OF_PC_PICTURES (<id>.webp, 745 x 1039)"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

F = Path(__file__).resolve().parents[2] / "assets/frames"
SIDES = {"ds": ("epic-event", "objective-fit", (62, 64), ("209_45", "211_11", "215_25", "217_20", "222_13", "225_34", "225_36")),
         "ls": ("ls-epic-event", "objective-ls-fit", (-13, -8), ("208_17", "215_2", "216_24", "217_29", "217_50", "221_66", "225_47", "225_57", "226_14"))}
Z = 2   # master px per px of the 745 picture


def main(pics: str) -> None:
    for side, (old, plate, off, ids) in SIDES.items():
        med = np.median([np.asarray(Image.open(f"{pics}/{k}.webp").convert("RGB").resize((745, 1039)), float) for k in ids], 0).astype(np.float32)
        pc = cv2.warpAffine(med, np.float32([[Z, 0, 70.5], [0, Z, 72.5]]), (400, 400), flags=cv2.INTER_CUBIC)   # their corner, on our master
        our = np.asarray(Image.open(F / f"{old}.png").convert("RGB")).astype(np.float32)[:400, :400]
        cx, cy = {"ds": (252, 246), "ls": (252, 246)}[side]
        yy, xx = np.mgrid[:400, :400].astype(np.float32)
        g = lambda a, s: cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), (0, 0), s)
        # our disc's place and size on theirs: the best of a grid, by the face alone
        face = (np.hypot(xx - cx, yy - cy) < 60).astype(np.float32); best = (-1,)
        a0, b = g(our, 1.8), g(pc, .8)
        for s in np.arange(.94, 1.07, .01):
            for dx in np.arange(-16, 17, 1.):
                for dy in np.arange(-16, 17, 1.):
                    M = np.float32([[s, 0, cx + dx - s * cx], [0, s, cy + dy - s * cy]])
                    sub = slice(170, 330)
                    N = M.copy(); N[:, 2] -= 170
                    w = cv2.warpAffine(a0, N, (160, 160)); m = cv2.warpAffine(face, N, (160, 160)) > .5
                    u, v = w[m] - w[m].mean(), b[sub, sub][m] - b[sub, sub][m].mean()
                    r = float((u * v).sum() / np.sqrt((u * u).sum() * (v * v).sum()))
                    if r > best[0]:
                        best = (r, s, dx, dy, M)
        r, s, dx, dy, M = best
        w = cv2.warpAffine(our, M, (400, 400), flags=cv2.INTER_LANCZOS4).clip(0, 255); c = (cx + dx, cy + dy); d = np.hypot(xx - c[0], yy - c[1])
        print(side, "match %.3f size %.2f moved %+.0f %+.0f centre %s" % (r, s, dx, dy, c))
        # colours: each of our five inks -> the PC's, softly by nearness
        ink = np.float32([(140, 65, 10), (255, 65, 10), (20, 205, 160), (245, 245, 245), (40, 30, 90)]); inside = d < 56 * s
        k = np.exp(-((w[:, :, None] - ink[None, None]) ** 2).sum(-1) / (2 * 45 ** 2)) + 1e-9; k /= k.sum(-1, keepdims=True)
        out = np.zeros_like(w)
        for i in range(5):
            hard = cv2.erode(((k[..., i] > .9) & inside).astype(np.uint8), np.ones((5, 5))) > 0
            a, t = np.median(w[hard], 0), np.median(pc[hard], 0); print("   ink", ink[i].astype(int), hard.sum(), a.round(), "->", t.round())
            out += k[..., i:i + 1] * (w - a + t)
        ring = cv2.GaussianBlur(pc, (0, 0), 1.0)
        f = np.clip((58 * s - d) / 2 + .5, 0, 1)[..., None]; disc = (out * f + ring * (1 - f)).clip(0, 255)
        al = np.clip((76 - d) / 5 + .5, 0, 1)
        im = np.asarray(Image.open(F / f"{plate}.png").convert("RGBA")).astype(np.float32).copy()
        x0, y0 = int(c[0]) - 90 - off[0], int(c[1]) - 90 - off[1]; X, Y = int(c[0]) - 90, int(c[1]) - 90
        t = im[y0:y0 + 180, x0:x0 + 180]; al = al[Y:Y + 180, X:X + 180, None]
        t[..., :3] = t[..., :3] * (1 - al) + disc[Y:Y + 180, X:X + 180] * al; t[..., 3:] = np.maximum(t[..., 3:], al * 255)
        Image.fromarray(im.round().astype(np.uint8)).save(F / f"{old}-fit.png", optimize=True)


main(sys.argv[1])
