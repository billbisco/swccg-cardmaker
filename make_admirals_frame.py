#!/usr/bin/env python3
"""Rev 130: Decipher's Dark Admiral's Orders have a header of their own, blue-grey with pointed sockets (all eight scans). From Bardez's
"DS - Admiral's Order.xcf" (wiki.swccg.com/preserved/bardez/), header layer, on our Light frame (border, text box, icon).
python3 make_admirals_frame.py "DS - Admiral's Order.xcf"     (needs gimpformats)
Place: both headers fitted on eight scans each; the Light frame is known to sit right, so the Dark one goes where it has the same rest."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from gimpformats.gimpXcfDocument import GimpDocument

F = Path(__file__).resolve().parent / "assets/frames"
AT, ICON_L, ICON_D, R = (147, 148), (262, 259), (267, 261), 73

light = Image.open(F / "ls-admirals-order.png").convert("RGBA")
head = GimpDocument(sys.argv[1]).raw_layers[8].image.convert("RGBA")
out = light.copy(); out.paste((0, 0, 0, 0), (140, 139, 1500, 500))
disc = light.crop((ICON_L[0] - R, ICON_L[1] - R, ICON_L[0] + R, ICON_L[1] + R))
for c in (ICON_D, (1374, 259)): ImageDraw.Draw(out).ellipse((c[0] - R, c[1] - R, c[0] + R, c[1] + R), fill=(0, 0, 0, 255))
m = Image.new("L", disc.size, 0); ImageDraw.Draw(m).ellipse((1, 1, 2 * R - 2, 2 * R - 2), fill=255)
out.paste(disc, (ICON_D[0] - R, ICON_D[1] - R), m)
out.alpha_composite(head, AT)
# the black border of the Light frame over it, with its round corners
lum = light.convert("RGB").convert("L").point(lambda v: 255 if v < 40 else 0); a = light.getchannel("A").point(lambda v: 255 if v > 200 else 0)
edge = Image.composite(lum, Image.new("L", light.size, 0), a); ImageDraw.floodfill(edge, (5, 5), 128); edge = edge.point(lambda v: 255 if v == 128 else 0)
border = Image.new("RGBA", light.size, (0, 0, 0, 0)); border.paste(light, (0, 0), edge); border.paste((0, 0, 0, 0), (0, 500, 1632, 2220))
out.alpha_composite(border)
out.save(F / "ds-admirals-order.png", optimize=True); print("ok", out.size)
