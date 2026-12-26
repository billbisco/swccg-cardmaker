"""Rev 111: a Players Committee card has the PC's discs, words and line breaks.

    python3 -m unittest tests.test_pc_print -v
"""
import json, os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, render, server   # noqa: E402


def data(name):
    return {k: v for k, v in json.loads((ROOT / f"gempdata/{name}.json").read_text(encoding="utf-8")).items() if k != "_doc"}


def spec(gid):
    """A card's spec; "..._BACK": that of the whole card on its other side."""
    return adapter.gemp_to_spec(server.CARDS[gid[:-5]])["back_card"] if gid.endswith("_BACK") else adapter.gemp_to_spec(server.CARDS[gid])


def card(gid):
    if gid.endswith("_BACK"):
        return adapter.spec_to_card(dict(spec(gid), _art=None), build_vs)
    return adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None), build_vs)


class PcPrint(unittest.TestCase):
    def test_every_disc_is_drawn(self):
        for g, e in data("pc_discs").items():
            with self.subTest(g):
                c = card(g); h = render.build_html(c)
                self.assertIsNotNone(render.pc_disc_places(c))
                for img, x, y in e.get("low", []):
                    self.assertTrue((render.ASSETS / img).exists(), img)
                    self.assertIn(f"left:{2 * x + 71 - 40:g}px;top:{2 * y + 73 - 40:g}px", h)

    def test_added_icons_stand_low(self):
        for g, s in {"223_2": "jabbaspalace", "224_16": "anh", "220_7": "anh"}.items():   # Wuher, Han Solo, Millennium Falcon
            c = card(g); self.assertFalse(c["expansion_icon"]); self.assertIn(s, c["low_discs"][0][0])
        for g in ("200_69", "210_2", "210_3", "211_33", "215_16", "216_45", "216_47", "219_27"):
            self.assertIn("ep1", card(g)["low_discs"][0][0], g)

    def test_rings_only_on_the_pcs_cards(self):
        for g in ("1_146", "9_109", "1007_L5580"):
            self.assertIsNone(render.pc_disc_places(card(g)), g)
        self.assertNotIn("Brackets", render.build_html(card("1007_L5580")).split("<script")[0])

    def test_words_are_on_the_card(self):
        for g, e in data("pc_printed").items():
            s = spec(g)
            for k, v in e.items():
                for r in [v] if isinstance(v, str) else [b for _, b in v]:
                    with self.subTest(g): self.assertIn(r[:60], s[k])

    def test_lines_fit_the_words(self):
        bad = []
        for g, e in data("pc_lines").items():
            c = card(g)
            for k in e:
                if not render.pc_line_hint((c["back"]["game_text"] if k == "game_text_back" else c.get(k)) or "", c["pc_lines"].get(k))[1]: bad.append((g, k))
        self.assertEqual(bad, [])

    def test_other_sides(self):
        w = {g: adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[g]), _art=None), build_vs)["back"] for g in ("205_14", "200_16", "204_35", "204_35^AI", "227_23", "226_12", "211_36", "208_26")}
        self.assertEqual({g: b["template"] for g, b in w.items() if "template" in b}, {"205_14": "ls-character-rebel", "200_16": "ls-character-alien", "204_35": "ls-vehicle", "204_35^AI": "ls-vehicle", "227_23": "ls-effect"})
        self.assertTrue(w["205_14"]["game_text"].startswith("*Immediately* ‘thaw’ Luke")); self.assertFalse(w["205_14"]["no_lore_box"])
        self.assertIn("Alter may not be played", w["226_12"]["game_text"]); self.assertNotIn("Sense", w["226_12"]["game_text"])
        self.assertEqual((w["211_36"]["labels"][0]["text"], w["211_36"]["errata_mark"]), ("Save You It Can", "E1"))
        self.assertEqual(w["208_26"]["labels"][0]["text"], "All Wings Report In"); self.assertIn("Unsalvageable", w["204_35^AI"]["game_text"])

    def test_raised_letters(self):
        self.assertIn("1{sup:ST} Marker", card("222_27")["game_text"]); self.assertNotIn("^", card("223_10")["game_text"])
        self.assertIn(">ST</span>", render.build_html(card("222_27")))

    def test_double_destiny_has_its_frame(self):
        for g in ("201_6", "219_28", "204_1", "2_14", "6_3"):
            self.assertIn(render.data_uri(render.ASSETS / render.DOUBLE_DESTINY["frame"][0]), render.build_html(card(g)), g)

    def test_set_number_in_a_text_is_small(self):
        for w in re.findall(r'class="insm"[^>]*>\s*<svg[^>]*width="(\d+)"', render.build_html(card("217_50"))):
            self.assertLess(int(w), 100)
        self.assertEqual(len(re.findall('class="insm"', render.build_html(card("217_50")).split("</style>")[1])), 2)


if __name__ == "__main__":
    unittest.main()
