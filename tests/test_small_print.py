"""Rev 128 (swccg-guild/work#2049): credits, copyright line, set mark and strip in the letters of the real cards."""
import json, re, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "webapp")]
import adapter, build_vs, render, server

FONTS = REPO / "assets/fonts/HolotableLegal"


def html(gid, **more):
    return render.build_html(adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None, **more), build_vs))


class SmallPrint(unittest.TestCase):
    def test_the_copyright_line_has_its_own_face(self):
        pr, pc = html("3_98"), html("206_14")   # Breached Defenses; Vader's Custom TIE (V)
        self.assertIn('font-family:"DCLegal"', pr); self.assertNotIn('font-family:"PCLegal"', pr)
        self.assertIn('font-family:"PCLegal"', pc); self.assertNotIn('font-family:"DCLegal"', pc)
        self.assertIn("LTD. &amp; TM.\u00a0 TM,", html("202_2"))   # two blanks on the PC's cards

    def test_credits_in_a_ring(self):
        h = html("210_9")   # Clone Trooper: art credit
        self.assertEqual(len(re.findall(r'class="copyin artcredit"[^>]*text-shadow:(?:[^;]*0 #000,){31}', h)), 1)
        h = html("202_2"); self.assertRegex(h, r'text-shadow:(?:[^;]*0 #000000,){31}[^>]*>Original concept by Brian Fred')
        self.assertRegex(html("209_47"), r"letter-spacing:-\d[^>]*>Original concept by Jan W")   # closed up, not over the set mark
        self.assertNotRegex(html("202_2"), r"letter-spacing:-\d[^>]*>Original concept")

    def test_art_credit_by_frame(self):
        self.assertEqual(render.art_credit_at({"template": "objective-ls", "set_mark": "pc:9"}), render.ART_CREDIT_AT["objective-ls"])
        self.assertEqual(render.art_credit_at({"template": "ds-character-alien", "set_mark": "pc:9"}), render.ART_CREDIT_AT["ds-character"])
        self.assertIsNone(render.art_credit_at({"template": "ds-character-alien", "set_mark": "vb:2"}))

    def test_words_of_the_slip(self):
        own = {k: v for k, v in json.load(open(REPO / "gempdata/slip_credits.json", encoding="utf-8")).items() if k[0] != "_"}
        for k, v in own.items():
            self.assertEqual(adapter.PC_LABELS[k]["concept_credit"], v["concept_credit"])

    def test_the_fonts(self):
        from fontTools.ttLib import TTFont
        from fontTools.pens.boundsPen import BoundsPen
        def box(f, ch):
            gs = f.getGlyphSet(); b = BoundsPen(gs); gs[f.getBestCmap()[ord(ch)]].draw(b); return b.bounds
        for n in ("Legal", "LegalPC", "SetMark", "Lozenge"):
            f = TTFont(FONTS / f"Holotable{n}-Regular.ttf"); self.assertIn("Open Font License", f["name"].getDebugName(13))
            self.assertNotRegex(f["name"].getDebugName(1), "Liberation|Jost")
        f = TTFont(FONTS / "HolotableSetMark-Regular.ttf"); g = f["glyf"][f.getBestCmap()[ord("1")]]
        foot = [x for (x, y) in g.coordinates if y < 50]; self.assertLess(max(foot) - min(foot), 200)   # only the stem stands on the line
        f = TTFont(FONTS / "HolotableLegalPC-Regular.ttf"); c, r = box(f, "©"), box(f, "®"); self.assertAlmostEqual(c[3] - c[1], r[3] - r[1], delta=6)
        self.assertTrue((FONTS / "OFL.txt").exists() and (FONTS / "FONTLOG.txt").exists())

    def test_strip_of_the_virtual_blocks(self):
        h = html("1210_113"); self.assertIn('data-capsx="0.976"', h)   # Theron Nett (V)
        self.assertIn('data-capsx="0.906"', render.build_html(build_vs.convert(json.load(open(REPO / "cards/vs2/38.json", encoding="utf-8")), 2)))


if __name__ == "__main__":
    unittest.main()
