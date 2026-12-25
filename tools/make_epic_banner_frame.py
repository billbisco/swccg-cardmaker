#!/usr/bin/env python3
"""Rev 92: assets/frames/ls-epic-event-banner.png, the Light Epic Event frame the Players Committee drew with an EPIC EVENT
banner between art and text box (Strong Is Vader, It Is The Future You See (V); Virtual Blocks 2 and 6). Our own Light
Epic Event frame with the art window 170 px shorter, its margin texture carried on, our Light Effect frame's banner and the
text box 46 px taller. Rows measured on the PC card images (card body scaled to ours): window foot 1118, banner 1165-1262,
text box 1287."""
from pathlib import Path
import numpy as np
from PIL import Image

F = Path(__file__).resolve().parents[1] / "assets/frames"
E = np.array(Image.open(F / "ls-epic-event.png").convert("RGBA"))
B = np.array(Image.open(F / "ls-effect.png").convert("RGBA"))
CUT, UP = 170, 46                            # window shorter by CUT rows, text box raised by UP
FOOT, BOX = 1290, 1329                       # below the window's lower bevel; just above the text box's outer top


def squeeze(a, h):                           # stretch or shrink straight sides / plain box to h rows
    return np.array(Image.fromarray(a, "RGBA").resize((a.shape[1], h), Image.LANCZOS))


gap = E[FOOT:BOX]                            # the margin between them, with the side borders
need = CUT - UP + (BOX - FOOT)
rows = []
while sum(map(len, rows)) < need:
    rows.append(gap[::-1] if len(rows) % 2 else gap)
fill = np.concatenate(rows)[:need]
G = np.concatenate([E[:500], squeeze(E[500:1160], 660 - CUT), E[1160:FOOT], fill, E[BOX:1400], squeeze(E[1400:1940], 540 + UP), E[1940:]])
assert G.shape == E.shape
bar = B[1336:1455, 86:1252].astype(float)    # banner with its bevel
red = bar[..., 0] - bar[..., 1] > 40         # the Effect frame's margin at the rounded corners
bar[..., 3] = np.where(red, 0, 255)
im = Image.fromarray(bar.astype(np.uint8), "RGBA").resize((1163, 98), Image.LANCZOS)
out = Image.fromarray(G, "RGBA")
out.alpha_composite(im, (235, 1165))
out.save(F / "ls-epic-event-banner.png", optimize=True)
