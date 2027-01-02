"""Rev 128: titles and numbers as the cards print them (the measures are in STANDARD.md)."""
import glob, json, re, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "webapp")]
import render


class TitleType(unittest.TestCase):
    def test_the_title_font_has_every_character_of_every_title(self):
        from fontTools.ttLib import TTFont
        have = {chr(c) for c in TTFont(REPO / "assets/fonts/HolotableTitle/HolotableTitle-Regular.otf").getBestCmap()}; need = {}
        for s in ("Light", "Dark"):
            for c in json.load(open(REPO / f"gempdata/{s}.json", encoding="utf-8"))["cards"]:
                for f in ("front", "back"):
                    for ch in re.sub(r"<>|_", "", (c.get(f) or {}).get("title") or ""): need.setdefault(ch, c["gempId"])
        for p in glob.glob(str(REPO / "cards/vs*/*.json")):
            for ch in re.sub(r"<[^>]*>|_", "", str(json.load(open(p, encoding="utf-8")).get("title") or "")): need.setdefault(ch, p)
        self.assertEqual({c: k for c, k in need.items() if c not in have}, {})

    def test_sizes_follow_the_printing(self):
        self.assertEqual(render.type_era({"decipher_print": True, "set_mark": ""}), "print")
        self.assertEqual(render.type_era({"set_mark": "pc:12"}), "pc"); self.assertEqual(render.type_era({"set_mark": "vb:3"}), "pc")
        self.assertEqual(render.type_era({"virtual_set": 4}), "print")   # a remaster stands on Decipher's card

    def test_star_and_half(self):
        self.assertIn("<img", render.box_value("*", "#000")); self.assertEqual(render.box_value("12", "#000"), "12")
        half = re.sub(r"<[^>]+>", "", render.box_value("0.5", "#fff")); self.assertEqual(half, "1/2")   # Greedo
        self.assertEqual(re.sub(r"<[^>]+>", "", render.box_value("4½", "#fff")), "41/2")   # BB-9E

    def test_small_or_on_big_one(self):
        self.assertIn('<span style="text-transform:none">or</span>', render.loc_title({"title": "◊Big One: Asteroid Cave Or Space Slug Belly", "side": "Dark"}))

    def test_two_digit_stats_are_as_tall_as_one_digit(self):
        """Rev 127 shrank POWER 12 to 28 px: every number of a stat row has one size, and 12 stays inside its box."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("needs playwright")
        import adapter, build_vs, server
        look = """() => [...document.querySelectorAll('.stat')].filter(s => s.querySelector('.val')).map(s => { const v = s.querySelector('.val'), l = s.querySelector('.lab'), q = s.getBoundingClientRect(),
            r = document.createRange(); r.selectNodeContents(v); const b = r.getBoundingClientRect(), c = l.getBoundingClientRect();
            return [v.textContent, parseFloat(getComputedStyle(v).fontSize), b.height, q.right - b.right, b.left - c.right]; })"""
        with sync_playwright() as p:
            b = p.chromium.launch(args=render.BROWSER_ARGS); g = b.new_page(viewport={"width": 2220, "height": 2220})
            for gid in ("9_65", "203_35", "204_54", "225_27", "214_5", "9_157"):
                with self.subTest(gid):
                    h = render.build_html(adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None), build_vs))
                    g.set_content(h); g.wait_for_function("document.body.dataset.ready==='1'"); rows = g.evaluate(look)
                    self.assertTrue(any(len(r[0]) == 2 for r in rows), rows)
                    self.assertLess(max(r[1] for r in rows) - min(r[1] for r in rows), .1, rows); self.assertLess(max(r[2] for r in rows) - min(r[2] for r in rows), 3, rows)
                    for r in rows: self.assertGreater(r[3], -2, rows); self.assertGreater(r[4], -3, rows)
            b.close()


if __name__ == "__main__":
    unittest.main()
