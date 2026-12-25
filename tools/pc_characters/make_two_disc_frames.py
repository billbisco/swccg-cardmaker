#!/usr/bin/env python3
"""Decipher printed a character with two affiliation discs (Emperor Palpatine, The Emperor) on a frame of its own: the title
bar ends in a straight edge and the lore box is a plain rectangle, 15 px (745) lower. The PC prints its two- and three-disc
characters on the same frame. Builds it from our own frame: only what differs (the bar's lower edge, the plate between, the
lore box's rim) is taken from the PC's pictures (median of 4-5 cards at 745 px, 2x), all the rest stays ours.
    make_two_disc_frames.py REFDIR   (<gemp id>/pc.png) -> assets/frames/{ls-character-rebel,ds-character-imperial}-2disc.png"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

FR = Path(__file__).resolve().parents[2] / "assets" / "frames"
JOBS = {"ls-character-rebel": (133, 139, ("204_2", "204_10", "215_4", "226_18")),
        "ds-character-imperial": (142, 143, ("209_39", "214_8", "205_12", "219_19", "222_12"))}
BAND = (302, 622)            # master rows that may change
KEEP = ((255, 262, 84), (1363, 258, 82))   # first disc and destiny circle: ours (centre x, y, radius)
BOX = {"ls-character-rebel": (276, 403, 1354, 600), "ds-character-imperial": (281, 406, 1349, 599)}   # lore box inside x0, y0, x1, y1


def build(name: str, ref: Path) -> Image.Image:
    fx, fy, cards = JOBS[name]; light = name.startswith("ls")
    src = Image.open(FR / f"{name}.png").convert("RGBA")
    can = Image.new("RGBA", (1632, 2220)); can.paste(src, (fx, fy)); A = np.array(can).astype(np.float32); F = A[..., :3]
    m = np.median([np.array(Image.open(ref / g / "pc.png").convert("RGB")).astype(np.float32) for g in cards], 0).astype(np.float32)
    M = cv2.warpAffine(m, np.float32([[2, 0, 70.5], [0, 2, 72.5]]), (1632, 2220), flags=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:2220, 0:1632]
    x0, y0, x1, y1 = BOX[name]; inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    M = cv2.GaussianBlur(M, (0, 0), 1.1)   # the GIF grain
    M += np.median((F - M)[(yy > BAND[0]) & (yy < BAND[1]) & (xx > 180) & (xx < 250)], 0)   # the PC's plate to our shade
    if light:   # the box's own metal, ours; the corners our frame cuts off from the picture, the lore words painted out
        S = np.roll(F, 30, axis=0)   # our box metal 30 px lower; its cut corners filled from the metal beside them
        for pts, dx in (([(270, 390), (412, 390), (412, 424), (300, 486), (270, 486)], -140), ([(1360, 390), (1212, 390), (1212, 424), (1330, 486), (1360, 486)], 140)):
            sel = cv2.fillPoly(np.zeros(F.shape[:2], np.float32), [np.int32(pts)], 1); sel = cv2.GaussianBlur(sel, (0, 0), 5)[..., None]
            P = np.roll(S, dx, axis=1); P += cv2.GaussianBlur(np.float32(M - P), (0, 0), 28)
            S = S * (1 - sel) + P * sel
        k = cv2.GaussianBlur((inside & (yy > 408) & (xx > x0 + 2) & (xx < x1 - 2)).astype(np.float32), (0, 0), 3)[..., None]; k[~inside] = 0
        M = M * (1 - k) + S * k
    else:
        M[inside] = 0
    d = cv2.GaussianBlur(np.abs(M - F).max(2), (0, 0), 3)
    w = cv2.dilate((d > (17 if light else 9)).astype(np.uint8), np.ones((15, 15)))
    w = cv2.morphologyEx(w, cv2.MORPH_CLOSE, np.ones((31, 31))).astype(np.float32)
    w[(yy < BAND[0]) | (yy > BAND[1]) | (xx > 1364) & (yy > 398) | (xx < 172) | (xx > 1452)] = 0
    if light:   # the four scratches of the bar's edge move down with it
        w[286:345, 880:1140] = 1
    for cx, cy, r in KEEP:
        w[np.hypot(xx - cx, yy - cy) < r] = 0
    w[inside] = 1
    w = cv2.GaussianBlur(w, (0, 0), 2.5)[..., None]
    A[..., :3] = F * (1 - w) + M * w
    dx, dy, cx, cy = (-6, -6, 249, 256) if light else (3, 1, 256, 261)   # the first disc stands a little further left (Light) / right (Dark)
    ring = np.hypot(xx - cx, yy - cy) < 84
    plate = (np.hypot(xx - (cx - dx), yy - (cy - dy)) < 90) & ~ring; A[plate, :3] = M[plate]
    k = cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 1.2)[..., None]
    A = A * (1 - k) + np.roll(np.dstack([F, A[..., 3]]), (dy, dx), axis=(0, 1)) * k
    if light:   # the destiny circle stands 8 px further right and down
        plate = (np.hypot(xx - 1363, yy - 258) < 90) & (np.hypot(xx - 1371, yy - 266) >= 83); A[plate, :3] = M[plate]
        k = cv2.GaussianBlur((np.hypot(xx - 1371, yy - 266) < 83).astype(np.float32), (0, 0), 1.5)[..., None]
        A = A * (1 - k) + np.roll(np.roll(np.dstack([F, A[..., 3]]), 8, axis=0), 8, axis=1) * k
    A[366:610, 250:1400, 3] = 255   # the Dark frame leaves its lore window open
    return Image.fromarray(A.clip(0, 255).round().astype(np.uint8), "RGBA").crop((fx, fy, fx + src.width, fy + src.height))


if __name__ == "__main__":
    for n in JOBS:
        im = build(n, Path(sys.argv[1])); im.save(FR / f"{n}-2disc.png", optimize=True); print(n, im.size)
