"""Rev 115 (#66): the smooth blue of the Players Committee's Dark starship sites, the median of its eleven pictures, laid on our frame file
(2073 x 1497, half size). usage: make_blue.py REPO FOLDER_OF_PICTURES"""
import sys
import numpy as np
from PIL import Image
repo, pics = sys.argv[1:3]; sys.path.insert(0, repo); import pc_sites   # noqa: E402
IDS = "211_20 211_21 211_22 211_27 213_24 213_25 213_26 213_27 225_28 225_29 227_3".split()
m = np.median(np.stack([np.asarray(Image.open(f"{pics}/{g}.webp").convert("RGB").rotate(180), float) for g in IDS]), 0)
m[186:606, 957:1001] = m[606:640, 957:1001].mean(0)[None]   # the legal line and the disc
m[186:566, 44:88] = np.median(m[566:640, 44:88], 0)[None]   # credits
m[58:112, 950:1003] = m[118:172, 950:1003]                  # the set mark
a, b, c, d = pc_sites.AFFINE["Dark"]; fx, fy = 74, 76
# half-size frame pixel (u, v) -> master (2u + fx, 2v + fy) -> moved -> picture
A = (2 * a / 2, 0, (a * fx + b - 72.5) / 2, 0, 2 * c / 2, (c * fy + d - 70.5) / 2)
Image.fromarray(m.round().astype(np.uint8)).transform((1037, 749), Image.AFFINE, A, Image.BICUBIC).save(f"{repo}/assets/frames/site-blue-dark-pc.webp", quality=92)
