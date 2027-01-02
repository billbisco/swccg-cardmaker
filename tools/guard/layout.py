#!/usr/bin/env python3
"""What every card looks like, in numbers: each picture and mark with its place, each text with its size, words, lines and indent.

    python3 tools/guard/layout.py html REPO OUT.json                 a hash of every card's page (fast, no browser)
    python3 tools/guard/layout.py measure REPO OUT.json KEYS.json    lay the cards in KEYS out in Chromium and measure them

REPO is a checkout of this repository, so the same tool measures the revision before and after. tools/guard/compare.py sorts the
differences by kind. Every card: Decipher's, Virtual Sets, Virtual Blocks with each published version, both faces of an Objective,
the 2002-08 remasters. Art is left out."""
import glob, hashlib, json, os, re, sys, tempfile, time
from pathlib import Path

MEASURE = """() => {
  const R = document.getElementById('card').getBoundingClientRect(), out = {img: [], txt: {}}, r1 = v => Math.round(v * 10) / 10;
  const shown = el => { const c = getComputedStyle(el); return c.visibility !== 'hidden' && c.display !== 'none' && +c.opacity > .02; };
  const piece = el => { const p = el.closest('.piece'); return p ? p.dataset.piece : '-'; };
  const flow = el => { const f = el.closest('.gt, .lore'); return f ? (f.classList.contains('lore') ? 'lore' : 'text') : ''; };
  for (const el of document.querySelectorAll('#card img, #card svg, #card .noicon')) {
    if (!shown(el)) continue; const b = el.getBoundingClientRect(); if (b.width < 2 || b.height < 2) continue;
    const n = el.tagName === 'IMG' ? decodeURIComponent(el.src.split('?')[0]).replace(/^file:\\/\\//, '').slice(0, 300) : el.tagName === 'svg' ? 'mark ' + el.textContent.trim().slice(0, 12) : 'immune ' + el.textContent.trim();
    out.img.push([n, flow(el) || piece(el), r1(b.left - R.left), r1(b.top - R.top), r1(b.width), r1(b.height)]); }
  const w = document.createTreeWalker(document.getElementById('card'), 4), g = document.createRange(); let n;
  while (n = w.nextNode()) {
    const p = n.parentElement; if (!p || p.closest('svg, .noicon, style, script') || !shown(p) || !n.data.trim()) continue;
    const f = p.closest('.fit, .setslip'), key = f ? flow(f) || piece(p) : (p.closest('.title') ? 'title' : p.closest('.ctype') ? 'banner' : p.closest('.destiny') ? 'destiny' : p.closest('.stat') ? 'stats' : piece(p));
    const c = getComputedStyle(p), T = out.txt[key] = out.txt[key] || {w: [], box: null};
    if (f) { const b = f.getBoundingClientRect(); T.box = [r1(b.left - R.left), r1(b.top - R.top), r1(b.width), r1(b.height)]; }
    const st = [c.fontFamily.split(',')[0].replace(/["']/g, ''), +c.fontWeight >= 600 ? 'b' : '', c.fontStyle === 'italic' ? 'i' : '', c.webkitTextStrokeWidth !== '0px' ? 's' + parseFloat(c.webkitTextStrokeWidth).toFixed(1) : '', c.color.replace(/ /g, '')].join('|');
    for (const m of n.data.matchAll(/[^\\s\\u2029]+/g)) { g.setStart(n, m.index); g.setEnd(n, m.index + m[0].length);
      const q = [...g.getClientRects()].filter(b => b.width > .3); if (!q.length) continue; const b = q[0], z = q[q.length - 1];
      T.w.push([m[0], r1(b.left - R.left), r1(b.right - R.left), r1((b.top + b.bottom) / 2 - R.top), r1((b.bottom - b.top)), st, r1(parseFloat(c.fontSize)), q.length > 1 ? r1((z.top + z.bottom) / 2 - R.top) : 0]); } }
  return out; }"""


def setup(repo: str, online: bool = False):
    """The repository at `repo`, its pages pointing at the asset files instead of carrying them."""
    tmp = tempfile.mkdtemp(prefix="guard_")
    os.environ.update(CARDMAKER_OUT=tmp, CARDMAKER_DATA=tmp + "/d", CARDMAKER_NO_CACHE="1")
    repo = str(Path(repo).resolve()); sys.path[:0] = [repo, repo + "/webapp"]; os.chdir(repo)
    import urllib.request

    def offline(*a, **k): raise OSError("offline")
    if not online: urllib.request.urlopen = offline
    from PIL import Image
    save = Image.Image.save

    def quick(im, fp, format=None, **k):   # frames built on the way: no time spent on packing them
        if str(format or fp).lower().endswith("png"): k.pop("optimize", None); k["compress_level"] = 1
        return save(im, fp, format, **k)
    Image.Image.save = quick
    import adapter, build_vs, render, server
    seen = {}

    def uri(p, *a, **k):
        p = Path(p)
        if "g-" in p.name:   # a frame built for one card
            return f"file://{p}?{hashlib.md5(p.read_bytes()).hexdigest()[:8]}"
        if p not in seen: seen[p] = f"file://{p.resolve()}?{hashlib.md5(p.read_bytes()).hexdigest()[:8]}"
        return seen[p]
    render.data_uri = uri
    return adapter, build_vs, render, server, repo, tmp


def cards(adapter, build_vs, server, want=None, art=None):
    """key, era, card for every card and version (era: pc, print, blocks = Virtual Blocks, remaster). `art`(card id, spec, has a back) -> (front, back)
    picture, as the server finds them; without it the windows stay empty."""
    def faces(key, era, c, pics=None):
        c = dict(c); own = c.pop("art", None); b = c.pop("back", None); c["id"] = "g-" + re.sub(r"[^\w-]", "_", key)
        if art and era == "remaster": pics = (own, (b or {}).get("art"))
        pics = pics or (None, None)
        yield key, era, dict(c, art=pics[0]) if pics[0] else c
        if b: yield key + "/back", era, {**c, **{k: v for k, v in b.items() if k not in ("art", "id")}, "id": c["id"] + "b", **({"art": pics[1]} if pics[1] else {})}
    hit = lambda k: want is None or k in want or k + "/back" in want
    for g, c in server.CARDS.items():
        for v in [None] + list(server.LEGACY_VERSIONS.get(g, [])):
            k = g + ("@" + v["id"] if v else "")
            if not hit(k): continue
            try:
                s = adapter.gemp_to_spec(c)
                if v: adapter.apply_version(s, v, labels=adapter.pc_labels_for(c))
                d = adapter.spec_to_card(dict(s, _art=None), build_vs)
                pics = art(g, s, bool(d.get("back"))) if art else None
                if pics and pics[0]: d = adapter.spec_to_card(dict(s, _art=pics[0], _art_kind=(s.get("art") or {}).get("kind")), build_vs)
            except Exception as e:
                yield k, "error", repr(e)[:120]; continue
            yield from faces(k, "print" if d.get("decipher_print") else "blocks" if d.get("pc_type") or c.get("legacy") else "pc", d, pics)
    for p in sorted(glob.glob("cards/vs*/*.json")):
        m = re.match(r"cards/vs(\w+)/(\d+b?)\.json", p)
        if m and hit(f"vs{m[1]}/{m[2]}"):
            yield from faces(f"vs{m[1]}/{m[2]}", "remaster", build_vs.convert(json.load(open(p, encoding="utf-8")), int(m[1]) if m[1].isdigit() else m[1]))


def main(mode, repo, out, keys=None):
    out = str(Path(out).resolve()); want = set(json.load(open(keys))) if keys else None
    adapter, build_vs, render, server, repo, tmp = setup(repo); O = {}; t0 = time.time(); short = lambda s: s.replace(repo + "/assets/", "").replace(tmp, "own")
    if mode == "measure":
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start(); start = lambda: pw.chromium.launch(args=["--disable-dev-shm-usage", "--font-render-hinting=none", "--allow-file-access-from-files"]); br = start(); pg = None

        def look(f):
            """The page's measurements. A browser that dies (no memory) is started again: its crash says nothing about the card."""
            nonlocal br, pg
            for turn in range(4):
                try:
                    if pg is None: pg = br.new_page(viewport={"width": 2220, "height": 2220})
                    pg.goto(f"file://{f}"); pg.wait_for_function("document.body.dataset.ready==='1'"); return pg.evaluate(MEASURE)
                except Exception as e:
                    if turn == 3 or not re.search("crash|closed|disconnected|ERR_ABORTED|detached|Timeout", str(e), re.I): raise
                    print("browser started again:", repr(e)[:80], flush=True); pg = None; time.sleep(5 * turn)
                    try: br.close()
                    except Exception: pass
                    br = start()
    for i, (k, era, c) in enumerate(cards(adapter, build_vs, server, want)):
        if want is not None and k not in want: continue
        if era == "error": O[k] = {"error": c}; continue
        try:
            h = render.build_html(c)
            if mode == "html":
                O[k] = [era, c["template"], re.sub(r"<[^>]+>", "", c.get("title") or ""), hashlib.md5(short(h.replace(c["id"], "id")).encode()).hexdigest()]
            else:
                if i % 60 == 0 and pg: pg.close(); pg = None
                f = Path(tmp) / "page.html"; f.write_text(h, encoding="utf-8"); m = look(f)
                for q in m["img"]: q[0] = re.sub(r"(own/_?\w+?)_g-.*", r"\1", short(q[0]))
                O[k] = dict(era=era, t=c["template"], title=re.sub(r"<[^>]+>", "", c.get("title") or ""), fonts=sorted(set(re.findall(r"file://[^\")']*/(\S+?\.(?:ttf|otf)\?\w+)", h))), **m)
        except Exception as e:
            if type(e).__module__.startswith("playwright") and re.search("crash|closed|disconnected|ERR_ABORTED|detached|Timeout", str(e), re.I): sys.exit(f"the browser keeps dying at {k}: {e!r}"[:300])
            O[k] = {"error": repr(e)[:160]}
        for p in glob.glob(tmp + "/*g-*"): os.path.isfile(p) and os.unlink(p)   # this card's own frame; the shared toned ones stay
        if len(O) % 500 == 0: print(len(O), round(time.time() - t0), flush=True); json.dump(O, open(out + ".part", "w"))
    json.dump(O, open(out, "w"), ensure_ascii=False); Path(out + ".part").unlink(missing_ok=True)
    print("done", len(O), "errors", sum("error" in v for v in O.values() if isinstance(v, dict)), round(time.time() - t0), "s")
    if mode == "measure": br.close(); pw.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
