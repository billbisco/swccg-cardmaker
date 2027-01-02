#!/usr/bin/env python3
"""The layout guard in parts, for .github/workflows/card-checks.yml.

    python3 tools/guard/shards.py keys HTML_A.json HTML_B.json KEYS.json PART PARTS    the pages that differ, one part of them
    python3 tools/guard/shards.py join BEFORE AFTER PARTSDIR OUTDIR                    all parts together: table, kinds, sheets

Exit code 1 when a kind of change was not announced (as run.py)."""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def keys(a, b, out, part, parts):
    A, B = (json.load(open(f, encoding="utf-8")) for f in (a, b)); D = sorted(k for k in set(A) | set(B) if A.get(k) != B.get(k))
    K = D[int(part)::int(parts)]; json.dump(K, open(out, "w")); print(len(B), "pages,", len(D), "differ,", len(K), "in this part")


def join(before, after, parts, out):
    import run
    before, after, out = Path(before).resolve(), Path(after).resolve(), Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    for n in "ab":
        M = {}
        for f in sorted(Path(parts).glob(f"{n}_*.json")): M.update(json.load(open(f, encoding="utf-8")))
        json.dump(M, open(out / f"measure_{n}.json", "w"), ensure_ascii=False); print(n, len(M), "pages")
    E, old = (r / "tests/guard/expected.json" for r in (after, before))
    if old.exists() and E.exists() and old.read_bytes() == E.read_bytes():   # the last Rev's list excuses nothing now
        E = out / "nothing-announced.json"; E.write_text("{}")
    code = subprocess.run([sys.executable, str(HERE / "compare.py"), str(out / "measure_a.json"), str(out / "measure_b.json"), str(E),
                           "--md", str(out / "table.md"), "--json", str(out / "kinds.json")]).returncode
    try: run.sheets(before, after, out, 4)
    except Exception as e: print("no sheets:", repr(e)[:300])
    sys.exit(code)


if __name__ == "__main__":
    {"keys": keys, "join": join}[sys.argv[1]](*sys.argv[2:])
