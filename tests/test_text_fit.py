"""Rev 90 (swccg-guild/work#49): game text and lore fit on every frame family.

    python3 -m unittest tests.test_text_fit -v        (Pillow, numpy, playwright + Chromium, as render.py)

Lays the cards out without their art and reads the fitted boxes from the page: nothing leaves its box or reaches the set
mark, the type starts at the Players Committee's size, and first lines sit where the PC's own faces have them.
"""
import os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, render, server   # noqa: E402

READ = """() => [...document.querySelectorAll('.fit')].map(el => {
  const cs = getComputedStyle(el), L = [], tw = document.createTreeWalker(el, 4), g = document.createRange(); let n;
  while (n = tw.nextNode()) { g.selectNodeContents(n);
    for (const q of g.getClientRects()) { if (q.width < 2) continue; const m = (q.top + q.bottom) / 2, h = L.find(a => Math.abs(a.mid - m) < 20);
      if (h) { h.left = Math.min(h.left, q.left); h.right = Math.max(h.right, q.right); } else L.push({mid: m, left: q.left, right: q.right}); } }
  const b = el.getBoundingClientRect();
  return {lore: el.classList.contains('lore'), size: parseFloat(cs.fontSize), pitch: parseFloat(cs.lineHeight), lines: L.sort((a, b) => a.mid - b.mid),
          top: b.top, right: b.right, bottom: b.bottom, over: el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1}; })"""

# family -> shortest, typical and longest game text (GEMP id, "b" = the back face)
FAMILIES = {
    "Jedi Test": ["225_48", "4_76", "9_55"], "tall Dark Effect": ["15_199", "217_3", "15_206"],
    "Dark Objective": ["213_31b", "211_26", "213_32"], "Light Objective": ["208_26", "204_32", "225_53"],
    "Dark Epic Event": ["222_13", "225_34", "215_25"], "Light Epic Event": ["225_47", "215_2", "216_24"],
    "Decipher Epic Event": ["11_25", "9_135", "2_42"],
    "RG wide Interrupt": ["15_300", "15_281", "15_296o", "15_87", "15_148o", "15_123"],
    "RG wide Effect": ["15_181", "15_202o", "15_205o", "15_55", "15_27o", "15_43o"],
    "PC landscape Effect": ["204_47^ALT", "200_41^ALT"],
}


class TextFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.pw = sync_playwright().start(); cls.browser = cls.pw.chromium.launch(args=["--disable-dev-shm-usage", "--font-render-hinting=none"])
        cls.page, cls.used = None, 0

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop()

    def fit(self, gid, want_lore=False, **spec):
        back = gid.endswith("b"); gid = gid.rstrip("b")
        s = dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None, **spec)
        card = adapter.spec_to_card(s, build_vs); card.pop("art", None)
        if back:
            card = {**card, **card["back"]}; card.pop("back"); card.pop("art", None)
        cls = type(self)
        if cls.used % 15 == 0:   # a fresh page now and then: Chromium keeps the embedded fonts and frames of old ones
            if cls.page: cls.page.close()
            cls.page = cls.browser.new_page(viewport={"width": 2220, "height": 2220})
        cls.used += 1
        self.page.set_content(render.build_html(card)); self.page.wait_for_function("document.body.dataset.ready==='1'")
        self.boxes = self.page.evaluate("JSON.parse(document.body.dataset.boxes)")
        return next(f for f in self.page.evaluate(READ) if f["lore"] == want_lore)

    def check_inside(self, f, gid):
        self.assertFalse(f["over"], gid)
        self.assertLessEqual(max(l["right"] for l in f["lines"]), f["right"] + 2, gid)
        self.assertLess(f["lines"][-1]["mid"] + 0.3 * f["size"], f["bottom"] + 4, gid)

    def test_families_stay_in_their_box_and_clear_of_the_marks(self):
        for fam, gids in FAMILIES.items():
            for gid in gids:
                with self.subTest(fam, card=gid):
                    f = self.fit(gid); self.check_inside(f, gid)
                    self.assertGreaterEqual(f["size"], 53, "legible")
                    for name in ("set_mark", "expansion", "banner", "icons"):
                        if name not in self.boxes:
                            continue
                        x, y, w, h = self.boxes[name]
                        for l in f["lines"]:
                            hit = l["right"] > x + 20 and l["left"] < x + w and l["mid"] + 20 > y and l["mid"] - 20 < y + h
                            self.assertFalse(hit, f"{gid}: line {l} runs into {name} {self.boxes[name]}")

    def test_pc_size_and_pitch(self):
        for gid in ("211_26", "213_31b", "208_26", "204_32b", "225_34", "225_47", "215_2", "217_3", "204_47^ALT", "200_41^ALT"):
            with self.subTest(gid):
                f = self.fit(gid)
                self.assertEqual((f["size"], f["pitch"]), (60.8, 64))
                steps = [b["mid"] - a["mid"] for a, b in zip(f["lines"], f["lines"][1:])]
                self.assertLess(max(abs(d - 64) for d in steps), 5 if "ALT" not in gid else 12)   # an icon never pushes its line down

    def test_epic_events_rise_one_line_for_each_over_ten(self):
        # lines each PC face prints over ten (Virtual Sets 8-26)
        for gid, over in {"208_17": 0, "217_29": 0, "217_50": 0, "225_47": 0, "215_2": 1, "221_66": 1, "225_57": 1, "226_14": 1,
                          "216_24": 2, "225_34": 0, "211_11": 0, "209_45": 1, "11_24": 0}.items():
            with self.subTest(gid):
                t = "ls-epic-event" if server.CARDS[gid]["side"] == "Light" else "epic-event"   # rev 114: PC and Decipher each have places of their own
                top = render.OWN_PLACES[("pc", t)]["fit"]["box"][1] if gid[0] == "2" else render.OWN_PLACES[("print", t)]["game_text"][1] + 1
                self.assertEqual(top - round(self.fit(gid)["top"]), 64 * over)

    def test_three_line_lore_keeps_the_pitch(self):
        # Light and Dark characters, starship, vehicle, Interrupt, Device, Weapon, Shield
        for gid in ("200_13", "201_3", "203_11", "200_73", "200_83", "200_136", "200_67", "202_15", "201_20", "200_49", "205_4", "200_141", "203_13"):
            with self.subTest(gid):
                f = self.fit(gid, want_lore=True); self.check_inside(f, gid)
                self.assertEqual((f["size"], f["pitch"], len(f["lines"])), (58, 60, 3))

    def test_long_lore_shrinks_to_fit(self):
        f = self.fit("200_13", want_lore=True, lore="A scout of the Rebel fleet who has flown with every squadron. " * 6)
        self.check_inside(f, "long lore"); self.assertLess(f["size"], 58); self.assertGreater(f["size"], 30)

    def test_rg_lost_runs_on_only_when_it_must(self):
        self.assertGreaterEqual(self.fit("15_146o")["size"], 65)
        self.assertEqual(len(self.fit("15_253")["lines"]), 2)   # Imperial Supply: USED and LOST on a line each

    def test_rg_text_starts_where_the_proofs_print_it(self):
        # rev 103: Decipher's 2001 proofs: first letter at master x 346-356, 66 px pitch
        for gid in ("15_146o", "15_271o", "15_20o", "15_170o"):
            with self.subTest(gid):
                f = self.fit(gid); self.check_inside(f, gid)
                self.assertAlmostEqual(f["lines"][0]["left"], 347, delta=3); self.assertAlmostEqual(f["pitch"], f["size"], delta=1)

    def test_dark_legacy_combos_keep_text_under_the_banner(self):
        # rev 97: Dark Effect combos of the Virtual Blocks: the text box was raised twice, over the EFFECT banner
        for gid in ("1004_L6697", "1006_L6149", "1006_L6218", "1008_L6244", "1009_L6118"):
            with self.subTest(gid):
                f = self.fit(gid); self.check_inside(f, gid)
                x, y, w, h = self.boxes["banner"]
                self.assertGreater(f["lines"][0]["mid"] - 0.5 * f["size"], y + h)

    def test_legacy_virtual_icon_is_the_blocks_diamond(self):
        s = adapter.gemp_to_spec(server.CARDS["1006_L6676"])   # Tarkin's Bounty: "[Virtual] Astromech Shortage"
        self.assertIn("{ga:virtual}", s["game_text"])
        html = render.build_html(adapter.spec_to_card(dict(s, _art=None), build_vs))
        self.assertIn('>V</text></svg>', html); self.assertNotIn("[virtual]", html)

    def test_remaster_art_fills_the_window(self):
        # rev 98: no black strip between picture and frame on the 2002-08 remasters
        import json
        c = json.load(open(ROOT / "cards/vs12/14.json", encoding="utf-8"))
        self.assertTrue(build_vs.convert(c, 12).get("art_cover_hole"))

    def test_remaster_keeps_the_printed_top_half(self):
        # rev 100: sphere in its hole, copyright line and creature title as Decipher printed them; whole art; two discs
        import json
        def html(k, vs):
            card = build_vs.convert(json.load(open(ROOT / f"cards/vs{vs}/{k}.json", encoding="utf-8")), vs); card.pop("art", None)
            return card, render.build_html(card)
        self.assertIn("dccopy", html("14", 12)[1])
        card, h = html("42", 4); self.assertTrue(card["dc_top"]); self.assertIn("font-size:81.4px;color:#000", h)   # One-Arm
        self.assertEqual(html("38", 15)[0].get("disc2"), "ds-imperial-ring")   # Arica
        self.assertEqual(html("12", 15)[0].get("copyright_ink"), "#fff")   # Hidden Base

    def test_no_card_prints_a_bracketed_word_for_an_icon(self):
        # rev 105: every card and every Virtual Legacy version; the Navigation Charts' [0]-[13] are printed so
        bad = []
        for g, c in server.CARDS.items():
            specs = [adapter.gemp_to_spec(c)]
            for v in server.LEGACY_VERSIONS.get(g, []):
                specs.append(adapter.gemp_to_spec(c)); adapter.apply_version(specs[-1], v, labels=adapter.pc_labels_for(c))
            for s in specs:
                for k in ("game_text", "dark_text", "game_text_back"):
                    bad += [(g, m) for m in re.findall(r"\[[^\]\n]+\]", s.get(k) or "") if not m[1:-1].isdigit()]
        self.assertEqual(bad, [])

    def test_manual_adjustment(self):
        for gid in ("225_48", "217_3", "211_26", "208_26", "225_47", "225_34", "15_300", "15_181"):
            with self.subTest(gid):
                self.assertAlmostEqual(self.fit(gid, text_adjust=-6)["size"], self.fit(gid)["size"] - 6, delta=0.6)
        self.assertAlmostEqual(self.fit("200_13", want_lore=True, lore_adjust=-5)["size"], 53, delta=0.6)

    def test_text_never_leaves_the_card(self):
        for gid in ("1004_L6345", "1001_L5370"):   # Virtual Legacy texts longer than the PC's own size range holds
            with self.subTest(gid):
                self.check_inside(self.fit(gid), gid)

    # rev 95: the nine Virtual Legacy texts that had shrunk to 36-45 px; lines as on the published card (None: our text's
    # wording differs from it)
    LONG = {"1006_L5620": None, "1009_L5436": 5, "1002_L6667": 5, "1004_L5505": None, "1004_L6345": 10, "1008_L5896": 9,
            "1005_L6228": 5, "1008_L6230": 10, "1006_L6563": 5}

    def test_long_legacy_texts_keep_their_sisters_size(self):
        for gid, n in self.LONG.items():
            with self.subTest(gid):
                f = self.fit(gid); self.check_inside(f, gid)
                self.assertGreaterEqual(f["size"], 59)   # the PC's own cards: 59.6-61.7
                if n: self.assertEqual(len(f["lines"]), n)

    def test_recorded_break_keeps_icons_on_the_printed_line(self):
        for gid, starts in {"1009_L5436": {1: "{icon:republic}"}, "1002_L6667": {3: "weapons", 4: "{permanent-weapon}"},
                            "1005_L6228": {1: "<", 2: "Admiral"}, "1006_L6563": {3: "Grotto"}}.items():
            p = adapter.legacy_typeset(gid, *{"1009": ("ls-character-rebel", "Light"), "1002": ("ds-effect", "Dark"), "1005": ("ds-character-imperial", "Dark"),
                                              "1006": ("ds-interrupt", "Dark")}[gid[:4]])["gt"]
            L = render.pc_hint_breaks(adapter.gemp_to_spec(server.CARDS[gid])["game_text"], p["lines"], p).split("\u2029")
            self.assertEqual(len(L), len(p["lines"]), gid)
            for i, w in starts.items():
                self.assertTrue(L[i].startswith(w), (gid, L))

    def test_abbreviations(self):
        for a, b in {"Deploy on table; take into hand from Reserve Deck and stack a weapon here; reshuffle. If": "Deploy on table; ▲ and stack a weapon here. If",
                     "OR take into hand Alter from Reserve Deck; reshuffle.": "OR ▲ Alter.", "may deploy from Reserve Deck a site; reshuffle.": "may ▼ a site.",
                     "Adds 2 to power of anything he pilots, 3 to power of any combat vehicle. Once": "{pilot:2}, 3: any combat vehicle. Once",
                     "During your deploy phase, may use 1 Force.": "During your deploy phase, may use 1 Force."}.items():
            self.assertEqual(render.pc_abbreviate(a), b)

    def test_recorded_lore_line_stays_out_of_the_corner(self):
        rest = ["Alliance from a black market dealer on Ord Mantell.", "Carried by Luke as backup for his father's lightsaber."]
        f = self.fit("1002_L5707", want_lore=True, lore_lines=["Merr-Sonn Model 57. Part of an arms lot purchased for the"] + rest)
        self.assertLess(f["lines"][0]["right"], 1290)
        f = self.fit("1002_L5707", want_lore=True, lore_lines=["Merr-Sonn Model 57. Part of an arms lot purchased", "for the " + rest[0], rest[1]])
        self.assertLess(f["lines"][0]["right"], 1235)   # a break that fits is kept

    def test_wrong_recorded_breaks_are_rewrapped(self):
        self.assertGreaterEqual(self.fit("12_89b")["size"], 61)


if __name__ == "__main__":
    unittest.main()
