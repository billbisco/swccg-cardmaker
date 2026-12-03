"""Cut the grey Virtual card icon of the VS4 slips ("one [Virtual] Probe Droid") from the PC's 4 Dec 2006
VirtualCards4.pdf and make assets/icons/ovs-virtual-card.png (156 px, transparent outside the disc). swccg-guild/work#1412.

The sheet embeds the icon as a ~16 px raster in the slip pictures. Its three printings on page 4 (Stalker, and Imperial
Occupation's "a [Virtual] AT-AT, or a [Virtual] Epic Event") are rendered at 1200 DPI, found as the largest near-square
blob in each crop, scaled to a common size and averaged (less JPEG noise), softened, then masked to a disc.

    W=1200; c() { pdftoppm -f 4 -l 4 -r $W -x $(python3 -c "print(int($1*$W/72))") -y $(python3 -c "print(int($2*$W/72))") \
        -W 200 -H 200 -png VirtualCards4.pdf $3; }
    c 506.6 594.3 i1; c 458.5 262.5 i2; c 494.4 262.5 i3     # PDF points: the icons beside "▼one" / "AT-AT" / "Epic"
    python3 tools/inline_icons/make_ovs_virtual_card.py i1-4.png i2-4.png i3-4.png assets/icons/ovs-virtual-card.png
"""
import sys, numpy as np
from PIL import Image, ImageFilter, ImageDraw
srcs, out = sys.argv[1:-1], sys.argv[-1]
crops = []
for f in srcs:
    a = np.asarray(Image.open(f).convert("RGB")).astype(float)
    m = a.mean(axis=2) > 45
    # the icon = the largest near-square blob (letters beside it are thin or cut by the window edge)
    from scipy import ndimage
    lab, n = ndimage.label(ndimage.binary_closing(m, iterations=3))
    best = None
    for sl in ndimage.find_objects(lab):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if 0.85 < w / h < 1.15 and h > 80 and (best is None or h > best[0]):
            best = (h, sl)
    y0, y1, x0, x1 = best[1][0].start, best[1][0].stop - 1, best[1][1].start, best[1][1].stop - 1
    print(f, x0, y0, x1, y1, x1 - x0 + 1, y1 - y0 + 1)
    crops.append(Image.fromarray(a[y0:y1 + 1, x0:x1 + 1].astype(np.uint8)).resize((240, 240), Image.LANCZOS))
avg = np.mean([np.asarray(c).astype(float) for c in crops], axis=0).astype(np.uint8)
im = Image.fromarray(avg).filter(ImageFilter.GaussianBlur(6)).resize((156, 156), Image.LANCZOS)
mask = Image.new("L", (624, 624), 0); ImageDraw.Draw(mask).ellipse((4, 4, 619, 619), fill=255)
mask = mask.resize((156, 156), Image.LANCZOS)
im = im.convert("RGBA"); im.putalpha(mask); im.save(out)
