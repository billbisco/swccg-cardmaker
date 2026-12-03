"""Light Defensive Shield frame as the VS16 full-card slip prints it (swccg-guild/work#1412, Simple Tricks And
Nonsense (V)): Decipher's cyan shield frame (frames/ls-shield.png, the one the PC's own Simple Tricks face prints)
with the slip's red sweeps at the upper right (beside the lore box, under the art window's top corner) and the lower
right (beside the banner and text box). Writes assets/frames/ls-shield-slip.png.

Only the frame's cyan paint is tinted; the silver boxes, bevels and scuffs stay as they are. The red weight is read off
the wiki's slip VS16O-37-Simple_Tricks_And_Nonsense.png (755 x 1099), registered onto the 745 px Holotable render by
edge correlation (scale 1/1.005, offset 0, -53: the slip's frame boxes fall on the template's within ~2 px).

    python3 make_shield_slip.py path/to/VS16O-37-Simple_Tricks_And_Nonsense.png
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
F = ROOT / "assets/frames"
FRAME, OFF = "ls-shield.png", (148, 142)   # TEMPLATES["ls-shield-dc"]["frame"]
K, DX, DY = 1.005, 0, -53                  # slip -> 745 px card: card(x, y) = slip_scaled(x - DX, y - DY)


def main(slip_path: str):
    fr = Image.open(F / FRAME).convert("RGBA")
    a = np.asarray(fr).astype(float)
    s = Image.open(slip_path).convert("RGB")
    s = s.resize((round(s.width / K), round(s.height / K)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
    sa = np.asarray(s).astype(float)
    H, W = a.shape[:2]
    # frame pixel -> master (x + 148, y + 142) -> 745 card (x / 2 - 35, y / 2 - 36) -> registered slip
    yy, xx = np.mgrid[0:H, 0:W]
    cx = (xx + OFF[0]) / 2 - 35 - DX
    cy = (yy + OFF[1]) / 2 - 36 - DY
    ix = np.clip(np.round(cx).astype(int), 0, sa.shape[1] - 1)
    iy = np.clip(np.round(cy).astype(int), 0, sa.shape[0] - 1)
    sc = sa[iy, ix]
    red = np.clip((sc[..., 0] - np.maximum(sc[..., 1], sc[..., 2]) - 30) / 120, 0, 1)
    red = np.asarray(Image.fromarray((red * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))).astype(float) / 255
    paint = np.clip(((a[..., 2] - a[..., 0]) - 40) / 50, 0, 1) * (a[..., 3] > 0)   # the frame's cyan paint, not silver
    w = (red * paint)[..., None]
    lum = a[..., :3].mean(axis=2, keepdims=True)
    target = np.array([226.0, 38, 40]) * np.clip(lum / 150, 0.55, 1.25)   # the slip's red, shaded with the frame's texture
    out = a.copy()
    out[..., :3] = a[..., :3] * (1 - w) + target * w
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(F / "ls-shield-slip.png", optimize=True)
    print("ls-shield-slip.png", f"{(w[..., 0] > 0.5).mean() * 100:.1f}% tinted")


if __name__ == "__main__":
    main(sys.argv[1])
