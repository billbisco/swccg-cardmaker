"""The Players Committee's sites (rev 119): places, two-line plate, words, and what must not change."""
import os, re, sys, tempfile, unittest
from pathlib import Path

os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "webapp"))
import adapter, build_vs, pc_sites, render, server   # noqa: E402


render.OUT.mkdir(exist_ok=True)


def card(g): return adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[g]), _art=None), build_vs)


class PcSites(unittest.TestCase):
    def test_only_the_pcs_own_sites(self):
        self.assertTrue(pc_sites.on(card("204_27")))
        for g in ("7_119", "1_126", "1003_L5512", "203_31"):   # Decipher's, a Virtual Block's, a system
            self.assertFalse(pc_sites.on(card(g)), g)

    def test_printed_breaks_match_the_words(self):
        n = 0
        for g, e in adapter._gempdata("pc_lines.json").items():
            if g[0] == "_" or server.CARDS.get(g, {}).get("front", {}).get("subType") != "Site": continue
            c = card(g); n += 1
            for k, L in e.items():
                self.assertEqual(render.pc_line_hint(c[k], L)[0].count("\u2029"), 1, g)
        self.assertEqual(n, 18)

    def test_two_lines_give_both_halves_the_second_plate(self):
        self.assertTrue(pc_sites.two(card("217_34"))); self.assertFalse(pc_sites.two(card("204_27")))

    def test_legal_line_hangs_below_the_discs(self):
        for g, n in {"213_23": 0, "204_27": 1, "201_17": 2}.items():
            self.assertIn(f"top:{pc_sites.LEGAL_END[n]}px;width:36px;height:0", render.build_html(card(g)), g)

    def test_marker_and_ships(self):
        self.assertIn("data-mark", render.build_html(card("222_9")))
        self.assertEqual(pc_sites.title("•EXECUTOR: BAR"), "•_EXECUTOR:_ BAR".replace(":_", "_:"))

    def test_special_edition_sites_have_two_lines(self):
        c = card("7_126"); self.assertTrue(c["dc_two_lines"]); self.assertEqual(c["game_text"].count("\n"), 1)
        self.assertFalse(card("1_126").get("dc_two_lines"))

    def test_defensive_shields_sheet_is_served(self):
        self.assertEqual(18, sum(g.startswith("1100_") for g in server.OVS))
        d = server.OVS["1100_13"]; c = adapter.spec_to_card(dict({k: v for k, v in d.items() if k != "art"}, _art=None), build_vs)
        self.assertEqual("DS", c["virtual_set"])


if __name__ == "__main__":
    unittest.main()
