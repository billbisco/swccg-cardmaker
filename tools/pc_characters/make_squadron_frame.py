#!/usr/bin/env python3
"""Rev 113: Y-wing, X-wing and B-wing Assault Squadron print nine icons in a row between the stat boxes and a lower text box.
Our Light starship frame with the box's top edge 84 px lower; the strip above it takes its scratches from the three scans.
    make_squadron_frame.py SCAN.png ... (registered to the 1632 x 2220 card) -> assets/frames/ls-starship-squadron.png"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

FR = Path(__file__).resolve().parents[2] / "assets/frames"
DOWN, TOP, SEAM = 84, 1684, 1842   # the box's top edge moves from about 1702; below SEAM the box is as it was
ICONS = [(297 + 110 * i, 1680, 98, 98) for i in range(3)] + [(x + 97 * i, 1683, 88, 90) for x in (690, 1057) for i in range(3)]


def make(fx, fy, scans):
    src = Image.open(FR / "ls-starship-starfighter-fit.png").convert("RGBA"); can = Image.new("RGBA", (1632, 2220)); can.paste(src, (fx, fy))
    A = np.array(can).astype(np.float32); O = A.copy(); yy, xx = np.mgrid[0:2220, 0:1632]
    S = cv2.GaussianBlur(np.median([np.array(Image.open(p).convert("RGB")).astype(np.float32) for p in scans], 0).astype(np.float32), (0, 0), 3)
    # blue or bare metal: how far the scan's red comes up to its blue
    d = S[..., 0] - S[..., 2]; m = np.clip((d + 38) / 26, 0, 1)
    for x, y, w, h in ICONS: m[y - 8:y + h + 8, x - 8:x + w + 8] = 0
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[..., None]
    area = (slice(1690, 1980), slice(1375, 1440)); px = O[area][..., :3].reshape(-1, 3); r = px[:, 0] - px[:, 2]
    blue, metal = np.median(px[r < -90], 0), np.median(px[r > -45], 0)
    g = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (2220, 1632)).astype(np.float32), (0, 0), 1.5)[..., None] * 9
    fill = blue * (1 - m) + metal * m + g
    X0, X1 = 280, 1352
    B = O.copy(); B[TOP + DOWN:SEAM + DOWN, X0:X1] = O[TOP:SEAM, X0:X1]
    w = np.zeros((2220, 1632), np.float32); w[TOP + 4:TOP + DOWN + 12, X0:X1] = 1; w = cv2.GaussianBlur(w, (0, 0), 2)[..., None]
    k = np.zeros((2220, 1632), np.float32); k[TOP:SEAM + DOWN - 12, X0:X1] = 1; k = cv2.GaussianBlur(k, (0, 0), 4)[..., None]
    A[..., :3] = O[..., :3] * (1 - k) + B[..., :3] * k; A[..., :3] = A[..., :3] * (1 - w) + fill * w
    Image.fromarray(A.clip(0, 255).round().astype(np.uint8), "RGBA").crop((fx, fy, fx + src.width, fy + src.height)).save(FR / "ls-starship-squadron.png", optimize=True)


if __name__ == "__main__":
    make(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:])
