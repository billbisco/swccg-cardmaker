#!/usr/bin/env python3
"""The layout of a fixed sample of cards (every template in every era), kept in tests/guard/baseline.json.gz.

    python3 tools/guard/baseline.py            compare the sample with the stored layout; exit 1 at a kind of change that
                                               tests/guard/expected.json does not list
    python3 tools/guard/baseline.py --accept   the same, then store today's layout: only after run.py's sheets were looked at
    python3 tools/guard/baseline.py --accept --sample HTML.json   also pick the sample anew from a `layout.py html` list

tests/test_layout_guard.py compares the sample too, and allows nothing: no icon disappears, no text changes its size, no lore loses its indent unless the
change was meant and stored."""
import collections, gzip, json, random, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]; STORE = REPO / "tests/guard/baseline.json.gz"; EXPECTED = REPO / "tests/guard/expected.json"
sys.path.insert(0, str(HERE))
# cards on which a Rev once broke something: lore indent (108), set numbers (109), dropped icons (110), letters into icons
ALWAYS = ["204_11", "204_32", "209_29", "201_17", "213_23", "209_41", "200_146", "200_1", "200_50", "227_23", "227_23/back", "205_14/back", "204_35", "204_35/back",
          "226_12/back", "227_9", "227_9/back", "13_2", "102_2", "10_31", "2_143", "9_61", "224_3", "200_83"]


def sample(listing, n=3):
    H = {k: v for k, v in json.load(open(listing, encoding="utf-8")).items() if isinstance(v, list)}; G = collections.defaultdict(list); R = random.Random(48)
    for k in sorted(H): G[H[k][0], H[k][1]].append(k)
    return sorted({k for L in G.values() for k in R.sample(L, min(n, len(L)))} | {k for k in ALWAYS if k in H})


def measure(keys):
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "keys.json").write_text(json.dumps(keys))
        subprocess.run([sys.executable, str(HERE / "layout.py"), "measure", str(REPO), t + "/now.json", t + "/keys.json"], check=True, capture_output=True)
        return json.load(open(t + "/now.json", encoding="utf-8"))


def stored():
    with gzip.open(STORE, "rt", encoding="utf-8") as f: return json.load(f)


def main():
    import compare
    v = sys.argv[1:]; old = stored() if STORE.exists() else {}
    now = measure(sample(v[v.index("--sample") + 1]) if "--sample" in v else sorted(old))
    both = {k for k in now if k in old}
    table, bad, _ = compare.table({k: old[k] for k in both}, {k: now[k] for k in both}, compare.expected(EXPECTED)); print(table)
    if "--accept" in v:
        STORE.parent.mkdir(parents=True, exist_ok=True)
        with open(STORE, "wb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as z: z.write(json.dumps(now, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
        print("stored", len(now), "cards"); return
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
