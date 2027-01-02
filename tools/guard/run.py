#!/usr/bin/env python3
"""The check before a Rev goes out: every card before and after, the changes sorted by kind, samples of every kind to look at.

    python3 tools/guard/run.py BEFORE_CHECKOUT AFTER_CHECKOUT OUTDIR [--n 4] [--one]

BEFORE_CHECKOUT: `git worktree add /tmp/before origin/main`. Writes OUTDIR/table.md (goes into the pull request), kinds.json and
sheets/<kind>.webp: before | after | the real card, for some cards of each kind. Announced kinds: tests/guard/expected.json of the
revision after. --one: one process at a time (little memory).
Exit code 1 when a kind of change was not announced. About 25 minutes for 8,700 pages on two cores."""
import hashlib, json, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def listing(repo, out, n):
    """The file with the hashes of `repo`'s pages; one per clean commit, so the same revision is not built twice."""
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout.strip()
    return out / (f"html_{n}.json" if git("status", "--porcelain", "-uno") else f"html_{git('rev-parse', '--short=12', 'HEAD')}.json")


ONE = "--one" in sys.argv


def go(*a):
    p = subprocess.Popen([sys.executable, *map(str, a)])
    if ONE: p.wait()
    return p


def both(mode, before, after, out, *keys):
    if mode == "html":
        F = [listing(before, out, "a"), listing(after, out, "b")]
        P = [go(HERE / "layout.py", mode, r, f) for r, f in zip((before, after), F) if not f.exists() or re.search("_[ab]$", f.stem)]
        if any([p.wait() for p in P]): sys.exit("html failed")
        return [json.load(open(f, encoding="utf-8")) for f in F]
    P = [go(HERE / "layout.py", mode, r, out / f"{mode}_{n}.json", *keys) for r, n in ((before, "a"), (after, "b"))]
    if any([p.wait() for p in P]): sys.exit(f"{mode} failed")
    return [json.load(open(out / f"{mode}_{n}.json", encoding="utf-8")) for n in "ab"]


def pictures(repo, keys, folder):
    """Screenshots (without art) of `keys` as `repo` draws them."""
    code = f"""
import sys, json; sys.path.insert(0, {str(HERE)!r}); import layout
from pathlib import Path
a, v, r, s, repo, tmp = layout.setup({str(repo)!r}); want = set(json.loads({json.dumps(json.dumps(sorted(keys)))})); out = Path({str(folder)!r}); out.mkdir(parents=True, exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=["--disable-dev-shm-usage", "--font-render-hinting=none", "--allow-file-access-from-files"]); g = b.new_page(viewport=dict(width=2220, height=2220))
    for k, e, c in layout.cards(a, v, s, want):
        if k not in want or e == "error": continue
        f = Path(tmp) / "page.html"; f.write_text(r.build_html(c), encoding="utf-8"); g.goto(f"file://{{f}}"); g.wait_for_function("document.body.dataset.ready==='1'")
        g.locator("#card").screenshot(path=str(out / (k.replace("/", "_") + ".png")))
"""
    subprocess.run([sys.executable, "-c", code], check=True)


def real(repo, key):
    """The picture of the real card (the Players Committee's server), or None."""
    import io, urllib.request
    from PIL import Image
    g, back = key.split("@")[0].split("/")[0], key.endswith("/back"); lab = json.load(open(Path(repo) / "gempdata/card_labels.json", encoding="utf-8"))["cards"].get(g, {})
    for f in ("Light", "Dark"):
        for c in json.load(open(Path(repo) / f"gempdata/{f}.json", encoding="utf-8"))["cards"]:
            if c["gempId"] == g:
                u = (c.get("back") or {}).get("imageUrl") if back else lab.get("image") or c["front"].get("imageUrl")
                for v in ((u or "").replace("/large/", "/hires/").replace(".gif", ".png"), u):
                    try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(v, headers={"User-Agent": "cardmaker-guard"}), timeout=40).read())).convert("RGB")
                    except Exception: pass
    return None


def sheets(before, after, out, n):
    """Samples of every kind in OUT/kinds.json: before | after | the real card."""
    K = json.load(open(out / "kinds.json", encoding="utf-8")); random.seed(1); pick = {}
    M = json.load(open(out / "measure_b.json", encoding="utf-8"))
    for k, C in K.items():   # some cards of every kind, from as many card types as there are
        T = {}
        for c in C: T.setdefault((M.get(c) or {}).get("t"), []).append(c)
        L = [random.choice(x) for x in T.values()]; random.shuffle(L); pick[k] = (L + random.sample(sorted(set(C) - set(L)), min(n, len(set(C) - set(L)))))[:n]
    want = {c for L in pick.values() for c in L}
    for r, f in ((before, "a"), (after, "b")): pictures(r, want, out / f)
    from PIL import Image, ImageDraw
    ref = {c: real(after, c) for c in want}; (out / "sheets").mkdir(exist_ok=True)
    for k, L in pick.items():
        W = Image.new("RGB", (3 * 460 * min(2, len(L)), 640 * -(-len(L) // 2)), "white"); d = ImageDraw.Draw(W)
        for i, c in enumerate(L):
            x0, y0 = (i % 2) * 1380, (i // 2) * 640
            for j, im in enumerate([Image.open(p).convert("RGB") if (p := out / f / (c.replace("/", "_") + ".png")).exists() else None for f in "ab"] + [ref[c]]):
                if im: im.thumbnail((450, 612)); W.paste(im, (x0 + j * 460, y0 + 24))
            d.text((x0 + 4, y0 + 4), f"{c}  {(M.get(c) or {}).get('title', '')}  |  {k}: {K[k][c]}"[:200], fill="black")
        W.save(out / "sheets" / (re.sub(r"\W+", "-", k).strip("-") + ".webp"), quality=80)


def main():
    v = sys.argv[1:]; n = int(v.pop(v.index("--n") + 1)) if "--n" in v else 4; v = [x for x in v if x not in ("--n", "--one")]
    before, after, out = Path(v[0]).resolve(), Path(v[1]).resolve(), Path(v[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
    A, B = both("html", before, after, out); D = sorted(k for k in set(A) | set(B) if A.get(k) != B.get(k)); (out / "keys.json").write_text(json.dumps(D))
    print(len(B), "pages,", len(D), "differ")
    both("measure", before, after, out, out / "keys.json")
    E = after / "tests/guard/expected.json"; old = before / "tests/guard/expected.json"
    if old.exists() and E.exists() and old.read_bytes() == E.read_bytes():   # the last Rev's list excuses nothing now
        E = out / "nothing-announced.json"; E.write_text("{}")
    code = subprocess.run([sys.executable, str(HERE / "compare.py"), str(out / "measure_a.json"), str(out / "measure_b.json"), str(E),
                           "--md", str(out / "table.md"), "--json", str(out / "kinds.json")]).returncode
    sheets(before, after, out, n)
    sys.exit(code)


if __name__ == "__main__":
    main()
