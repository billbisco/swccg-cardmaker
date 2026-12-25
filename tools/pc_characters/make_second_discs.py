#!/usr/bin/env python3
"""The PC sets a character's second (and third) affiliation disc in its own silver ring, overlapping the first one's ring.
Cuts them, ring included, from the PC's 745 px pictures (median of the cards that carry the same disc, which takes the GIF
grain out) at 2x with a soft round edge: assets/icons/disc-pc-*.png.  Usage: make_second_discs.py REFDIR  (<gemp id>/pc.png)"""
import sys
from pathlib import Path
import cv2
import numpy as np

OUT = Path(__file__).resolve().parents[2] / "assets" / "icons"
R = 41.5   # px at 745: outer edge of the ring
DISCS = {   # name: (cards, circle centre at 745)
    "disc-pc-republic-light": (("204_2", "204_10", "226_18", "215_4"), (172.6, 88.2)),
    "disc-pc-rebel-light": (("213_36", "219_35", "222_25", "225_49", "227_26"), (172.6, 88.2)),
    "disc-pc-resistance-light": (("204_4", "204_11"), (172.6, 88.2)),
    "disc-pc-first-order": (("209_39", "209_39^Holo AI", "214_8"), (176.6, 90.4)),
    "disc-pc-republic-dark": (("225_22",), (255.0, 89.8)),
}
if __name__ == "__main__":
    ref = Path(sys.argv[1]); n = 176
    for name, (cards, (cx, cy)) in DISCS.items():
        a = np.median([cv2.imread(str(ref / g / "pc.png")).astype(np.float32) for g in cards], axis=0).astype(np.float32)
        M = np.float32([[2, 0, n / 2 - 2 * cx], [0, 2, n / 2 - 2 * cy]])
        c = cv2.warpAffine(a, M, (n, n), flags=cv2.INTER_CUBIC)
        if name == "disc-pc-republic-dark":   # one card only: the crest itself from the four Light ones, the ring its own
            crest = cv2.imread(str(OUT / "disc-pc-republic-light.png")).astype(np.float32)
            yy, xx = np.mgrid[0:n, 0:n]; k = np.clip((69 - np.hypot(xx - n / 2, yy - n / 2)) / 3, 0, 1)[..., None]
            c = c * (1 - k) + crest * k
        yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - n / 2, yy - n / 2)
        al = np.clip((2 * R - r) / 4, 0, 1) * 255
        cv2.imwrite(str(OUT / f"{name}.png"), np.dstack([np.clip(c, 0, 255), al]).round().astype(np.uint8))
        print(name, "left/top in the 1632 x 2220 master:", round(2 * cx + 71 - n / 2), round(2 * cy + 73 - n / 2))
