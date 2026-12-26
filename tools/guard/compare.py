#!/usr/bin/env python3
"""Sorts what changed on the cards by kind, and stops at a kind nobody announced.

    python3 tools/guard/compare.py BEFORE.json AFTER.json [EXPECTED.json] [--md TABLE.md] [--json KINDS.json]

BEFORE / AFTER: tools/guard/layout.py measure, the same cards. EXPECTED: {"<kind>": {"why": "...", "max": cards}} - a kind may end in
"*". Exit code 1 when a kind is not in it, or has more cards than "max". Lengths in px of the 1632 x 2220 card."""
import collections, difflib, fnmatch, json, re, sys

NEAR, MOVE, GROW = 60, 3.0, .025   # the same icon within 60 px; a shift under 3 px and a size within 2.5 % is not reported
name = lambda s: re.sub(r"-[0-9a-f]{12}$", "", re.sub(r"\?.*", "", s).split("/")[-1].rsplit(".", 1)[0])


def lines(t):
    """[[text, left, right, middle], ...] of a text's words."""
    L = []
    for w in t["w"]:
        l = next((l for l in reversed(L[-3:]) if abs(l[3] - w[3]) < 22), None)
        if l: l[0] += " " + w[0]; l[1] = min(l[1], w[1]); l[2] = max(l[2], w[2])
        else: L.append([w[0], w[1], w[2], w[3]])
    return L


def meaning(n):
    """What an icon says, whatever file draws it."""
    n = name(n); m = re.search(r"(?:episode|ep)[-_]?(1|7|i{1,3}\b|vii\b)", n)
    if n.startswith(("mark", "immune")): return n
    if m or n in ("episode-i-prequel-era", "episode-vii-sequel-era"): return "Episode " + ("VII" if "7" in n or "vii" in n else "I")
    m = re.match(r"set-(\w+?)-(?:pc|decipher|grainy)", n)
    return "set " + m[1] if m else n


def icons(c):
    return [(meaning(i[0]), i[1], *i[2:], name(i[0])) for i in c["img"] if not re.search(r"frames/|own/_?frame|pc-rings/\w+-\w+-(sphere|ep)\.", i[0])]


def frame(c):
    return sorted(i[0] for i in c["img"] if re.search(r"frames/|own/_?frame", i[0]))


def kinds(a, b):
    """{kind: detail} between two layouts of one card."""
    if a == b: return {}
    K = {}; put = lambda k, d: K.setdefault(k, d)
    if "error" in a or "error" in b:
        return {} if a == b else {"card now fails" if "error" in b else "card no longer fails": b.get("error") or a.get("error")}
    # icons and marks
    A, B = icons(a), icons(b); pairs = []
    for i in sorted(A, key=lambda i: min((abs(i[2] + i[4] / 2 - j[2] - j[4] / 2) + abs(i[3] + i[5] / 2 - j[3] - j[5] / 2) for j in B if j[0] == i[0]), default=9e9)):
        d = lambda j: abs(i[2] + i[4] / 2 - j[2] - j[4] / 2) + abs(i[3] + i[5] / 2 - j[3] - j[5] / 2)
        j = min((j for j in B if j[0] == i[0]), key=d, default=None)
        if j is None: pairs.append((i, None))
        else: B.remove(j); pairs.append((i, j))
    lost = [i for i, j in pairs if j is None]
    for i in lost[:]:   # another icon in its place
        d = lambda j: abs(i[2] + i[4] / 2 - j[2] - j[4] / 2) + abs(i[3] + i[5] / 2 - j[3] - j[5] / 2)
        j = min((j for j in B if (i[1] in ("text", "lore")) == (j[1] in ("text", "lore"))), key=d, default=None)
        if j and d(j) < NEAR: B.remove(j); lost.remove(i); put(f"icon replaced: {i[1]}", f"{i[0]} -> {j[0]}")
    for i in lost: put("icon LOST" + (" in the text" if i[1] in ("text", "lore") else ""), i[0])
    for j in B: put("icon gained" + (" in the text" if j[1] in ("text", "lore") else ""), j[0])
    for i, j in pairs:
        if j is None: continue
        inl = i[1] in ("text", "lore"); g = max(j[4] / i[4], j[5] / i[5]) - 1; s = 1 - min(j[4] / i[4], j[5] / i[5]); w = "in the text" if inl else i[1]
        if max(g, s) > GROW: put(f"icon {'larger' if g > s else 'smaller'}: {w}", f"{i[0]} {max(i[4:6]):g} -> {max(j[4:6]):g}")
        elif i[6] != j[6]: put(f"icon redrawn: {w}", f"{i[6]} -> {j[6]}")
        dx, dy = j[2] + j[4] / 2 - i[2] - i[4] / 2, j[3] + j[5] / 2 - i[3] - i[5] / 2
        if not inl and max(abs(dx), abs(dy)) >= MOVE: put(f"icon moved: {i[1]}", f"{i[0]} {dx:+.0f}/{dy:+.0f}")
    if [name(f) for f in frame(a)] != [name(f) for f in frame(b)]: put("frame: another one", f"{list(map(name, frame(a)))} -> {list(map(name, frame(b)))}")
    elif frame(a) != frame(b): put("frame: repainted", name(frame(b)[0]))
    files = lambda c: {i[0] for i in c["img"]}
    # texts
    for p in sorted(set(a["txt"]) | set(b["txt"])):
        s, t = a["txt"].get(p), b["txt"].get(p); lab = re.sub(r"\d+$", "", p)
        if not s or not t: put(f"text {'gained' if t else 'LOST'}: {lab}", " ".join(w[0] for w in (s or t)["w"])[:60]); continue
        W = lambda q: re.sub(r"[‘’“”\"']", "'", re.sub(r"\s", "", "".join(w[0] for w in q["w"])))
        big = lambda q: collections.Counter(w[6] for w in q["w"] for _ in w[0]).most_common(1)[0][0]
        h = big(t) / big(s) - 1
        if abs(h) > GROW: put(f"text {'larger' if h > 0 else 'smaller'}: {lab}", f"{big(s):g} -> {big(t):g} px")
        if W(s) != W(t):
            x, y = " ".join(w[0] for w in s["w"]).split(), " ".join(w[0] for w in t["w"]).split()
            put(f"words: {lab}", "; ".join(f"{' '.join(x[i:j])} -> {' '.join(y[k:l])}" for o, i, j, k, l in difflib.SequenceMatcher(None, x, y, False).get_opcodes() if o != "equal")[:160])
        L, M = lines(s), lines(t)
        if lab in ("lore", "text"):
            if len(L) != len(M): put(f"line count: {lab}", f"{len(L)} -> {len(M)}")
            elif W(s) == W(t) and [l[0].replace(" ", "") for l in L] != [l[0].replace(" ", "") for l in M]: put(f"line breaks: {lab}", next(f"…{x[0][-18:]} -> …{y[0][-18:]}" for x, y in zip(L, M) if x[0].replace(" ", "") != y[0].replace(" ", "")))
            ind = lambda q: q[0][1] - min(l[1] for l in q[1:]) if len(q) > 1 else None
            if ind(L) is not None and ind(M) is not None and abs(ind(L) - ind(M)) > 6: put(f"indent: {lab}", f"{ind(L):.0f} -> {ind(M):.0f}")
        st = lambda q, i: collections.Counter(w[5].split("|")[i] for w in q["w"]) if i != 1 else {re.sub(r"\W", "", w[0]).lower() for w in q["w"] if re.search(r"Bold|\|b\|", w[5])}
        if lab in ("lore", "text"):
            g, l = st(t, 1) - st(s, 1), st(s, 1) - st(t, 1); has = lambda q: {re.sub(r"\W", "", w[0]).lower() for w in q["w"]}
            if g & has(s): put(f"bold gained: {lab}", " ".join(sorted(g & has(s)))[:60])
            if l & has(t): put(f"bold lost: {lab}", " ".join(sorted(l & has(t)))[:60])
        for i, n in ((0, "typeface"), (2, "italic"), (3, "stroke"), (4, "colour")):
            x, y = set(st(s, i)), set(st(t, i))
            if x != y and not (i == 0 and lab in ("lore", "text") and x ^ y <= {"AGBoldCnA", "LoreBold", "AGCn", "PCItalic"} and any(k.startswith("bold") and k.endswith(lab) for k in K)): put(f"{n}: {lab}", f"{sorted(x - y)} -> {sorted(y - x)}")
        turned = lab in ("copyright", "art_credit", "margin")
        e = lambda q, m: (min(w[1] for w in q["w"] if abs(w[3] - m) < 22), m) if not turned else (q["w"][0][1], m)
        (x0, y0), (x1, y1) = e(s, s["w"][0][3]), e(t, t["w"][0][3])
        dx, dy = x1 - x0, y1 - y0
        if not any(k.startswith(("indent", "words")) and k.endswith(lab) for k in K) and abs(dx) >= MOVE or abs(dy) >= MOVE: put(f"text moved: {lab}", f"{dx:+.0f}/{dy:+.0f}")
        if lab in ("title", "banner", "destiny", "stats", "deploy", "forfeit") and W(s) == W(t):
            wd = lambda q: max(w[2] for w in q["w"]) - min(w[1] for w in q["w"])
            if abs(wd(t) / max(wd(s), 1) - 1) > GROW and abs(wd(t) - wd(s)) > 3: put(f"text {'wider' if wd(t) > wd(s) else 'narrower'}: {lab}", f"{wd(s):.0f} -> {wd(t):.0f}")
    for f in faults(b):
        if f not in faults(a): put(f"FAULT {f}", "")
    fa, fb = (dict(f.split("?") for f in c.get("fonts", [])) for c in (a, b))   # letters redrawn in place: only the font file tells
    for f in sorted(fb):
        if fa and fa.get(f) != fb[f] and not any(k.startswith(("typeface", "bold gained")) for k in K): put(f"letters from another font file: {f.rsplit('.', 1)[0]}", "")
    if not K:
        d = sorted(re.sub(r"\?.*", "", x) for x in files(b) - files(a)); put("picture file repainted: " + name(d[0]) if d else "nothing to see (under 3 px and 2.5 %)", "")
    return K


def faults(c):
    """What is wrong on any card: a text line outside its box, or under an icon."""
    F = set()
    if "error" in c: return F
    for p in ("text", "lore"):
        t = c["txt"].get(p)
        if not t or not t["box"]: continue
        x, y, w, h = t["box"]
        for l in lines(t):
            if l[2] > x + w + 4: F.add(f"{p}: a line past the right edge of its box")
            if l[3] + 14 > y + h + 6: F.add(f"{p}: a line below its box")
            for i in icons(c):
                if i[1] not in ("text", "lore", "art", "-") and i[4] < 200 and l[2] > i[2] + 12 and l[1] < i[2] + i[4] - 12 and abs(l[3] - i[3] - i[5] / 2) < i[5] / 2 + 6: F.add(f"{p}: a line runs into {i[1]}")
    return F


def expected(path):
    """The announced kinds: {"<kind>": {"why": "...", "max": cards}}; keys that begin with "_" are notes."""
    try: E = json.load(open(path, encoding="utf-8"))
    except FileNotFoundError: return {}
    return {k: v for k, v in E.items() if not k.startswith("_")}


def table(A, B, E):
    """(table, kinds nobody announced, {kind: {card: detail}}) between two sets of layouts."""
    K = collections.defaultdict(dict)
    for c in sorted(set(A) | set(B)):
        if c not in A or c not in B: K["card " + ("new" if c in B else "gone")][c] = ""; continue
        for k, d in kinds(A[c], B[c]).items(): K[k][c] = d
    rule = lambda k: next((E[e] for e in sorted(E, key=len, reverse=True) if fnmatch.fnmatchcase(k, e.replace("[", "[[]"))), None); bad = []
    T = ["| Kind of change | Cards | PC / printed / Virtual Blocks / remasters | Example | Meant? |", "|---|---|---|---|---|"]
    for k, C in sorted(K.items(), key=lambda q: (not re.search("LOST|FAULT|fails|gone", q[0]), -len(q[1]))):
        e = collections.Counter((B.get(c) or A[c]).get("era") for c in C); r = rule(k); over = r and len(C) > r.get("max", 9e9)
        if r is None or over: bad.append(k)
        x = next(iter(C)); meant = "**NO**" if r is None else f"**more than {r['max']}**" if over else r["why"]
        T.append(f"| {k} | {len(C)} | {e['pc']} / {e['print']} / {e['blocks']} / {e['remaster']} | {x} {(B.get(x) or A[x]).get('title', '')}: {str(C[x]).replace('|', '/')[:90]} | {meant} |")
    return "\n".join(T), bad, K


def main():
    v = sys.argv[1:]; opt = {k: v.pop(v.index(k) + 1) for k in ("--md", "--json") if k in v}; v = [x for x in v if not x.startswith("--")]
    A, B = [json.load(open(f, encoding="utf-8")) for f in v[:2]]
    T, bad, K = table(A, B, expected(v[2]) if len(v) > 2 else {}); end = f"{len(set(A) | set(B))} pages laid out, {len(K)} kinds of change, {len(bad)} not announced" + (": " + "; ".join(bad) if bad else "")
    print(T + "\n\n" + end)
    if "--md" in opt: open(opt["--md"], "w", encoding="utf-8").write(T + "\n\n" + end + "\n")
    if "--json" in opt: json.dump(K, open(opt["--json"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
