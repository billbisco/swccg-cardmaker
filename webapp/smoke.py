"""Is this card maker fit to go live? Card data and real renders over the API; exit 1 with the reason if not.

    python3 webapp/smoke.py [--api http://127.0.0.1:8790/api] [--commit <sha>] [--save DIR]
"""
import argparse, io, json, sys, time, urllib.error, urllib.request
from pathlib import Path
from PIL import Image

# one card per kind of layout: character, droid, starship, site, system, Objective, Epic Event, wide Interrupt, combo card,
# Reflections Gold playtest text, Virtual Legacy version, modern Virtual, Original Virtual Set
CARDS = ["1_19", "15_166", "9_61", "1_290", "1_127", "7_297", "2_42", "15_201", "15_60", "15_2o", "1210_124?version=PC-E1", "225_53", "1112_11"]

ap = argparse.ArgumentParser(); ap.add_argument("--api", default="http://127.0.0.1:8790/api"); ap.add_argument("--commit"); ap.add_argument("--save"); ap.add_argument("--wait", type=int, default=120)
a = ap.parse_args()


def get(path, body=None):
    req = urllib.request.Request(a.api + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=180).read()


end = time.time() + a.wait
while True:
    try: health = json.loads(get("/health")); break
    except (urllib.error.URLError, OSError) as e:
        if time.time() > end: sys.exit(f"SMOKE FAILED: no answer after {a.wait} s ({e})")
        time.sleep(1)
if not health.get("ok") or health.get("cards", 0) < 5000: sys.exit(f"SMOKE FAILED: health {health}")
if a.commit and health.get("commit") != a.commit: sys.exit(f"SMOKE FAILED: running commit {health.get('commit')}, expected {a.commit}")
bad = []
for c in CARDS:
    t = time.time()
    try:
        spec = json.loads(get("/card/" + c))["spec"]
        im = Image.open(io.BytesIO(get("/render", {"spec": spec, "size": "holotable", "format": "png"}))).convert("RGB")
        colours = len(im.resize((60, 60)).getcolors(3600))
        if sorted(im.size) != [745, 1039]: bad.append(f"{c}: size {im.size}")
        elif colours < 200: bad.append(f"{c}: nearly blank ({colours} colours)")
        if a.save: Path(a.save).mkdir(parents=True, exist_ok=True); im.save(Path(a.save) / (c.split("?")[0] + ".png"))
        print(f"  {c}: {spec.get('title')} {im.size[0]}x{im.size[1]} {time.time() - t:.1f} s", flush=True)
    except Exception as e:
        bad.append(f"{c}: {type(e).__name__} {e}")
if bad: sys.exit("SMOKE FAILED: " + "; ".join(bad))
print(f"smoke ok: {len(CARDS)} cards, commit {health.get('commit')}")
