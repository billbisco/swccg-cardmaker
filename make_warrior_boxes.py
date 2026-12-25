#!/usr/bin/env python3
"""The PC prints two or more Warrior icons in a row as one tall box (Ahsoka Tano: 2, Alien Mob: 3, General Grievous: 4),
57 master px a rifle (measured on their 745 px pictures: boxes 72 / 100 / 129 px tall). Builds those boxes from our own
single one: assets/icons/col-warrior.png -> col-warrior-x2.png, -x3.png, -x4.png."""
from pathlib import Path
import numpy as np
from PIL import Image

ICONS = Path(__file__).resolve().parent / "assets" / "icons"
STEP, EDGE = 57, 13   # px between two rifles; the silver frame with its soft inner edge


def build(n: int) -> Image.Image:
    src = np.array(Image.open(ICONS / "col-warrior.png").convert("RGBA")).astype(float)
    h, w = src.shape[:2]
    inner = src[EDGE:h - EDGE, EDGE:w - EDGE]
    blue = np.median(inner[:4].reshape(-1, 4), axis=0)
    H = h + STEP * (n - 1)
    out = np.zeros((H, w, 4)); out[:] = blue
    mid = src[h // 2 - 8:h // 2 + 8]   # a run of the frame's sides, repeated down the taller box
    for y in range(EDGE, H - EDGE):
        k = (y - EDGE) % 30; k = k if k < 15 else 29 - k
        out[y, :EDGE], out[y, w - EDGE:] = mid[k, :EDGE], mid[k, w - EDGE:]
    out[:EDGE], out[H - EDGE:] = src[:EDGE], src[h - EDGE:]
    d = np.abs(inner[..., :3] - blue[:3]).sum(-1); d[:2] = d[-3:] = 0   # not the soft edge of the frame
    for i in range(n):   # the rifle alone (what differs from the blue), over the frame-to-frame blue
        y = EDGE + STEP * i
        a = np.clip((d - 24) / 60, 0, 1)[..., None]
        out[y:y + inner.shape[0], EDGE:w - EDGE] = out[y:y + inner.shape[0], EDGE:w - EDGE] * (1 - a) + inner * a
    return Image.fromarray(np.clip(out, 0, 255).round().astype("uint8"), "RGBA")


if __name__ == "__main__":
    for n in (2, 3, 4):
        build(n).save(ICONS / f"col-warrior-x{n}.png", optimize=True)
