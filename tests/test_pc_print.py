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
                if render.pc_sites.on(c):   # rev 115: sites have places of their own
                    for img, x, y in e.get("low", []):
                        self.assertIn(f"left:{2 * x + 72.5 - 27:g}px;top:{2 * y + 70.5 - 27:g}px", h)
                    continue
                self.assertIsNotNone(render.pc_disc_places(c))
                for img, x, y in e.get("low", []):
                    self.assertTrue((render.ASSETS / img.removeprefix("box:")).exists(), img)
                    self.assertIn(f"left:{2 * x + 71 - (r := 28 if img.startswith('box:') else 40):g}px;top:{2 * y + 73 - r:g}px", h)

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
                if k == "gaps": continue   # rev 113: px after a paragraph, not lines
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
            f = "frames/ls-character-droid-double-print.png" if card(g).get("decipher_print") else render.DOUBLE_DESTINY["frame"][0]   # rev 113
            self.assertIn(render.data_uri(render.ASSETS / f), render.build_html(card(g)), g)

    def test_set_number_in_a_text_is_small(self):
        for w in re.findall(r'class="insm"[^>]*>\s*<svg[^>]*width="(\d+)"', render.build_html(card("217_50"))):
            self.assertLess(int(w), 100)
        self.assertEqual(len(re.findall('class="insm"', render.build_html(card("217_50")).split("</style>")[1])), 2)


class ShieldsObjectives(unittest.TestCase):
    """Rev 113 (#64, #65) and what the live check of #52-#61 found."""
    T = lambda self, kind, t: dict(render.TEMPLATES[t], **render.OWN_PLACES[(kind, t)])

    def test_own_frames(self):
        for k, t, f in (("pc", "ls-shield-dc", "ls-shield-fit"), ("print", "ds-shield-dc", "ds-shield-print"), ("pc", "objective", "objective-fit"), ("print", "objective-ls", "objective-ls-fit")):
            self.assertEqual(self.T(k, t)["frame"][0], f"frames/{f}.png")

    def test_legal_line(self):   # its two ends, not a shift: a shift locks on to the wrong letter
        for t in ("ls-character-rebel", "ls-character-alien", "ds-character-imperial", "ds-character-alien", "ds-character-droid-dc", "objective", "objective-ls"):
            q = self.T("pc", t); self.assertEqual(q["copy_size"], 25.9, t); self.assertTrue(1433 <= q["copyright"][0] + 18 <= 1442, t)

    def test_three_icons_full_size(self):   # Trade Federation Battleship, Home One
        for g in ("12_184", "9_74"):
            t = self.T("print", card(g)["template"]); self.assertEqual(len(t["icon_slots"]), 3, g)

    def test_squadron_row(self):
        for g in ("2_74", "7_150", "9_65"):
            h = render.build_html(card(g)); self.assertIn(render.data_uri(render.ASSETS / "frames/ls-starship-squadron.png"), h, g); self.assertEqual(h.count("width:98px;height:98px"), 3, g)

    def test_ship_titles_lean_as_the_pc_prints_them(self):   # read off all 112 pictures
        for g, t in {"200_129": "•Blockade Support Ship", "206_7^AI": "•Rogue One", "200_135": "•_Hound’s Tooth_", "214_5": "•_Intimidator_ & •_Persecutor_", "214_9": "•_Steadfast_"}.items():
            self.assertEqual(card(g)["title"], t)

    def test_name_under_the_frame(self):
        self.assertIn("font-family:PCCap;font-size:58.0px", render.build_html(card("225_38")))
        self.assertNotIn("font-family:PCCap;font-size:58.0px", render.build_html(card("1002_L5692")))

    def test_ship_banners(self):
        for (k, t) in ((k, f"{s}-{t}") for k in ("pc", "print") for s in ("ls", "ds") for t in ("starship-starfighter", "vehicle")):
            self.assertEqual(self.T(k, t)["ctype_room"], 100, t); self.assertLess(self.T(k, t)["ctype_spacing"], 1)
        self.assertEqual(card("200_59")["card_type"], "CAPITAL: _ACCLAMATOR_-CLASS ASSAULT SHIP"); self.assertEqual(card("206_14")["card_type"], "STARFIGHTER: TIE ADVANCED x1")

    def test_raised_boxes(self):   # one line higher on the PC's own card
        self.assertEqual(card("201_8")["text_grow"], 64); self.assertEqual(card("211_36")["back"]["text_grow"], 64); self.assertNotIn("text_grow", card("208_25")["back"])

    def test_wide_one(self):
        self.assertEqual(render.wide_one('Use 1 <b a="1">Force</b>', .1, .2), 'Use <span style="margin:0 0.2em 0 0.1em">1</span> <b a="1">Force</b>')

        self.assertIn("<text>17</text>", render.wide_one("<svg><text>17</text></svg> 1", .1, .2))   # not in a drawn set number

    def test_virtual_block_objectives_keep_their_frame(self):
        for g, f in (("1002_L5692", "objective-ls"), ("1001_L6396", "objective")):
            self.assertIn(render.data_uri(render.ASSETS / f"frames/{f}.png"), render.build_html(card(g)), g)

    def test_clone_army_icon(self):
        for f in (card("221_67"), {**card("221_67"), **card("221_67")["back"]}): self.assertEqual(f["low_discs"][0][0], "box:icons/col-clone-army.png")



if __name__ == "__main__":
    unittest.main()
