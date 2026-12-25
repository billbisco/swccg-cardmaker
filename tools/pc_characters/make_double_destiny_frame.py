#!/usr/bin/env python3
"""Rev 111: a droid with two destiny numbers (R2-D2 "2 or 5", Artoo "1 or 6", BB-8) is printed on the straight frame of the two-disc
characters, with an oval destiny hole. Takes our droid frame, and from the PC's three pictures only what differs: the bar's lower
edge, the plate between, the lore box's rim and the oval's bevel (make_two_disc_frames.py does the same for two discs).
    make_double_destiny_frame.py REFDIR -> assets/frames/ls-character-droid-double.png, at the place of -fit.png"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_two_disc_frames import FR

FX, FY = 145, 138; CARDS = ("201_6", "219_28", "204_1"); BAND = (296, 622); BOX = (270, 392, 1350, 598)
PILL = (1147, 202, 1425, 316)   # the black oval: x0, y0, x1, y1

if __name__ == "__main__":
    ref = Path(sys.argv[1]); src = Image.open(FR / "ls-character-droid-dc-fit.png").convert("RGBA")
    can = Image.new("RGBA", (1632, 2220)); can.paste(src, (FX, FY)); A = np.array(can).astype(np.float32); F = A[..., :3].copy()
    m = np.median([np.array(Image.open(ref / g / "pc.png").convert("RGB")).astype(np.float32) for g in CARDS], 0).astype(np.float32)
    M = cv2.warpAffine(m, np.float32([[2, 0, 70.5], [0, 2, 72.5]]), (1632, 2220), flags=cv2.INTER_CUBIC); yy, xx = np.mgrid[0:2220, 0:1632]
    M = cv2.GaussianBlur(M, (0, 0), 1.1); M += np.median((F - M)[(yy > BAND[0]) & (yy < BAND[1]) & (xx > 180) & (xx < 250)], 0)
    x0, y0, x1, y1 = BOX; inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    S = np.roll(F, 30, axis=0)   # the box's own metal; its cut corners from the metal beside them
    for pts, dx in (([(255, 380), (420, 380), (420, 424), (300, 490), (255, 490)], -150), ([(1366, 380), (1205, 380), (1205, 424), (1330, 490), (1366, 490)], 150)):
        sel = cv2.GaussianBlur(cv2.fillPoly(np.zeros(F.shape[:2], np.float32), [np.int32(pts)], 1), (0, 0), 5)[..., None]
        P = np.roll(S, dx, axis=1); P += cv2.GaussianBlur(np.float32(M - P), (0, 0), 28); S = S * (1 - sel) + P * sel
    k = cv2.GaussianBlur((inside & (yy > y0 + 8) & (yy < y1 - 8) & (xx > x0 + 8) & (xx < x1 - 8)).astype(np.float32), (0, 0), 3)[..., None]; k[~inside] = 0
    M = M * (1 - k) + S * k
    w = np.zeros(F.shape[:2], np.float32); w[BAND[0]:398, 170:1440] = 1; w[398:BAND[1], 170:1362] = 1; w[150:360, 1075:1452] = 1
    w[np.hypot(xx - 255, yy - 262) < 86] = 0   # our first disc
    w = cv2.GaussianBlur(w, (0, 0), 4)[..., None]; A[..., :3] = F * (1 - w) + M * w
    ring = np.hypot(xx - 249, yy - 256) < 84; plate = (np.hypot(xx - 255, yy - 262) < 90) & ~ring; A[plate, :3] = M[plate]   # it stands 3 px (745) further left and up
    k = cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 1.2)[..., None]; A[..., :3] = A[..., :3] * (1 - k) + np.roll(F, (-6, -6), axis=(0, 1)) * k
    a, b, c, d = PILL; r = (d - b) / 2; q = np.hypot(np.maximum(np.maximum(a + r - xx, xx - (c - r)), 0), yy - (b + d) / 2)
    e = np.clip(r + .5 - q, 0, 1)[..., None]; A[..., :3] = A[..., :3] * (1 - e)   # the hole, without the PC's numbers
    A[366:610, 250:1400, 3] = 255
    Image.fromarray(A.clip(0, 255).round().astype(np.uint8), "RGBA").crop((FX, FY, FX + src.width, FY + src.height)).save(FR / "ls-character-droid-double.png", optimize=True)
