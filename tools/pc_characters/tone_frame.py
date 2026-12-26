#!/usr/bin/env python3
"""Rev 113 (#64, #65): give a refitted frame the colour of the Players Committee's cards (medians over 22 shields and 27 Objectives with their
backs): bare metal times a factor, painted areas plus an offset. Scratches and bevels stay ours; black text wells stay black.
    tone_frame.py FRAME.png MR,MG,MB PR,PG,PB [contrast of the text box: x0,y0,x1,y1,k in frame px]"""
import sys
import cv2
import numpy as np
from PIL import Image

if __name__ == "__main__":
    f = sys.argv[1]; m, p = (np.float32([float(v) for v in a.split(",")]) for a in sys.argv[2:4]); A = np.array(Image.open(f).convert("RGBA")).astype(np.float32); C = A[..., :3]
    if len(sys.argv) > 4:   # our Objective's box has white clouds the PC's plain metal does not have
        x0, y0, x1, y1 = map(int, sys.argv[4].split(",")[:4]); k = float(sys.argv[4].split(",")[4]); B = C[y0:y1, x0:x1]
        lo = cv2.GaussianBlur(B, (0, 0), 14, borderType=cv2.BORDER_REFLECT); mid = np.median(B.reshape(-1, 3), 0)
        yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]; soft = np.clip(np.minimum.reduce([yy, xx, y1 - y0 - 1 - yy, x1 - x0 - 1 - xx]) / 24, 0, 1)[..., None]   # no seam at its edge
        C[y0:y1, x0:x1] = B + (mid + (lo - mid) * k - lo) * soft
    metal = np.clip(1 - (C.max(-1) - C.min(-1) - 25) / 35, 0, 1)[..., None]; keep = np.clip(C.max(-1, keepdims=True) / 60, 0, 1)
    A[..., :3] = (C * m * metal + (C + p * keep) * (1 - metal)).clip(0, 255)
    Image.fromarray(A.round().astype(np.uint8), "RGBA").save(f, optimize=True)
# rev 113: objective-ls-fit .848,.845,.872 3,12,-9 316,1366,1408,2004,.35 | objective-fit 1,1,1 -16,4,-13 | ds-shield-fit 1,1,1 22,13,14
# Decipher's own Defensive Shields are teal, not the PC's cyan (12 scans, judged by how twelve other frames look in the same scans):
# ds-shield-print = ds-shield-fit 1,1,1 -28,10,-28 | ls-shield-print = ls-shield-fit 1,1,1 -10,6,-28
