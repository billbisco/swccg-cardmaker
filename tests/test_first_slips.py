"""The first slips of 2002 to 2005, the shields of 2013 and the block slips' columns (STANDARD rev 122)."""
import json, re, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "webapp")]
import adapter, build_vs, first_slips, render, server, slip_layout  # noqa: E402

FIRST = {g: d for g, d in json.loads((REPO / "gempdata/first_slips.json").read_text(encoding="utf-8")).items() if g != "_"}


def card(g):
    return adapter.spec_to_card(dict({k: v for k, v in server.OVS[g].items() if k not in ("art", "art_back", "notes", "id")}, _art=None), build_vs)


class FirstSlips(unittest.TestCase):
    def test_every_entry_is_a_card(self):
        self.assertEqual(183, len(FIRST)); self.assertEqual(len(FIRST), len({d["picture"] for d in FIRST.values()}))
        for g, d in FIRST.items():
            c = card(g); self.assertIn(c["template"], render.TEMPLATES, g); self.assertEqual(d.get("number_set"), c.get("number_set")); self.assertTrue(c["title"], g)
            if d.get("game_text_lines"):
                plain = lambda t: re.sub(r"[\s_]", "", t)   # noqa: E731
                self.assertIn(plain(d["game_text"]), (plain(d["game_text_lines"]), plain(d["game_text_lines"].replace("-\n", ""))), g)

    def test_frame_only_where_the_slips_have_it(self):
        for g, d in FIRST.items():
            f = first_slips.family(card(g)["template"])
            if d.get("slip_frame"): self.assertTrue(f, g); self.assertTrue(5 <= int(d["card"].split("/")[0]) <= 11, g)
        for g, d in server.OVS.items():
            if not d.get("first_of"): self.assertNotIn("slip_frame", d); self.assertNotIn("number_set", d)

    def test_paint_and_boxes(self):
        with tempfile.TemporaryDirectory() as t:
            for template, own in (("ls-effect", "red"), ("ls-weapon", "green"), ("ls-character-rebel", "white"), ("ls-starship-starfighter", "blue")):
                f, x, y = render.TEMPLATES[template]["frame"]; src = REPO / "assets" / f
                b = np.asarray(Image.open(first_slips.frame(src, x, y, template, t)).convert("RGB")).astype(int)
                foot = b[1700 - y:1760 - y, 1352 - x:1460 - x].reshape(-1, 3); near = np.abs(foot - np.array(first_slips.PAINT[own])).max(1) < 12
                self.assertGreater(near.mean(), .35, template)
            p = REPO / "assets/frames/ds-effect.png"; self.assertEqual(p, first_slips.frame(p, 0, 0, "ds-effect", t))

    def test_shields_of_2013(self):
        S = first_slips.shields(); self.assertEqual(12, len(S))
        c = adapter.spec_to_card(dict(S["1200_20"], _art=None), build_vs); self.assertEqual(("ds-shield-fade", "2013"), (c["template"], c["shield_fade"]))
        self.assertEqual("fade", S["1200_27"]["shield_style"])


class SlipLayout(unittest.TestCase):
    def test_columns_stand_on_the_card(self):
        for g, d in slip_layout.data().items():
            if g.startswith("_"): continue
            self.assertIn(g, server.CARDS, g)
            for n, x, y, s in d.get("slip_column") or []:
                self.assertTrue(n in slip_layout.FREE or n in render.ICON_FILES, n); self.assertTrue(640 < x < 705 and 780 < y < 990, g)

    def test_the_lines_are_in_the_data(self):   # rev 125: none left to the browser
        for g in FIRST:
            c = card(g); self.assertTrue(not c.get("lore") or c.get("lore_lines"), g)
        for g, d in first_slips.shields().items():
            if int(g.split("_")[1]) < 26: self.assertTrue(d.get("lore_lines") and d.get("game_text_lines"), g)
        l = adapter.slip_lines("1008_L6440", "lore", "Trade Federation *assassin* and *scout*."); self.assertEqual(1, len(l))
        self.assertEqual("13 or more cards in hand, opponent may not place", adapter.slip_lines("1001_L5819", "text", "".join(json.loads((REPO / "gempdata/slip_lines.json").read_text(encoding="utf-8"))["1001_L5819"]["text"][0]))[3])

    def test_what_the_data_lacks(self):   # rev 125
        self.assertEqual({"7"}, {str(server.OVS[g]["destiny"]) for g, d in FIRST.items() if d.get("face") == "back"})   # the 7 side of an Objective
        self.assertEqual(2, slip_layout.spec_of("1007_L5872")["light_force_count"]); self.assertNotIn("spec", slip_layout.of("1007_L5872")); self.assertEqual({}, slip_layout.spec_of("x"))

    def test_systems_without_margin_lettering(self):   # rev 126
        for g, (x0, y0, x1, y1) in server.SCAN_STRIP.items():
            self.assertEqual("System", server.CARDS[g]["front"]["subType"], g); self.assertTrue(0 < x0 < 40 and 90 < y0 < y1 < 400 and 300 < x1 < 350, g)
        for g in ("1008_L5751", "1008_L6120"): self.assertTrue(slip_layout.spec_of(g)["margin_left"].startswith("Original concept by "))

    def test_mission_grows_with_its_lines(self):
        t = render.TEMPLATES["ls-mission"]
        with tempfile.TemporaryDirectory() as o:
            short, long_ = ({"game_text": "\n".join(["x"] * n)} for n in (9, 12)); a, b = slip_layout.mission(short, t, o)[1], slip_layout.mission(long_, t, o)[1]
            self.assertEqual(1369 + 24, a["game_text"][1]); self.assertLess(b["game_text"][1], a["game_text"][1] - 120)


if __name__ == "__main__":
    unittest.main()
