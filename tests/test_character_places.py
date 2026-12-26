"""Rev 108, 109 (swccg-guild/work#52-#56): the character frames print each kind of card where its own cards have it.

    python3 -m unittest tests.test_character_places -v
"""
import json, os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, render, server   # noqa: E402


def card(gid):
    return adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None), build_vs)


def box(html, cls):
    m = re.search(rf'class="{cls}"[^>]*style="position:absolute;left:(\d+)px;top:(\d+)px', html)
    return tuple(int(v) for v in m.groups())


class CharacterPlaces(unittest.TestCase):
    def test_pc_and_print_differ(self):
        pc, pr = render.build_html(card("226_24")), render.build_html(card("7_42"))   # Obi-Wan Kenobi, Jedi In Exile; Sergeant Hollis
        self.assertEqual(box(pc, "title")[0] - box(pr, "title")[0], 8)
        self.assertIn('data-la="-8 1.064 -2 1"', pc); self.assertIn('data-la="1 1.075 -1 1"', pr)

    def test_remasters_and_legacy_slips_keep_theirs(self):
        n = 0
        for p in sorted((ROOT / "cards").glob("vs[1-9]/*.json")):
            c = build_vs.convert(json.loads(p.read_text()), int(p.parent.name[2:]))
            if c["template"] in ("ls-character-rebel", "ds-character-imperial"):
                c.pop("back", None); c.pop("art", None); n += 1
                self.assertNotIn("data-la=", render.build_html(c).split("<script")[0], p.name)
            if n > 12: break
        self.assertGreater(n, 5)
        vl = next(g for g, c in server.CARDS.items() if c.get("legacy") and card(g)["template"] == "ls-character-rebel" and card(g).get("pc_type"))
        self.assertNotIn("data-la=", render.build_html(card(vl)).split("<script")[0])

    def test_warriors_share_a_box(self):
        for g, want in (("211_59", ["pilot", "warrior-x2"]), ("203_27", ["warrior-x4", "separatist"]), ("216_2", ["warrior-x3"])):
            c = card(g); s = render.TEMPLATES[c["template"]]["icon_slots"]
            self.assertEqual([x[0] for x in render.pc_icon_column(c["icons"], s, c["title"])[0]], want)
        c = card("222_15")   # Tonnika Sisters: two people, two boxes
        self.assertIsNone(render.pc_icon_column(c["icons"], render.TEMPLATES[c["template"]]["icon_slots"], c["title"]))
        for g in ("301_1", "301_3", "203_27"):   # never past the foot of the column
            c = card(g); col, down = render.pc_icon_column(c["icons"], render.TEMPLATES[c["template"]]["icon_slots"], c["title"])
            self.assertTrue(down); self.assertLessEqual(col[-1][2] + 90 * col[-1][3], render.PC_COL_FOOT + 1)

    def test_read_off_the_pictures(self):
        self.assertEqual(card("200_76")["icons"][:2], ["pilot", "warrior"])          # Count Dooku
        self.assertEqual(card("224_3")["icons"], ["warrior", "warrior", "presence"])   # BT-1 & Triple Zero
        self.assertEqual([tuple(s) for s in card("227_5")["stats"]][2], ("ROAR", "4"))   # Chewbacca Of Kashyyyk
        self.assertEqual(card("225_22").get("disc3"), "republic")                     # Master Sidious

    def test_two_discs_have_their_own_frame(self):
        for g, f in (("9_109", "ds-character-imperial"), ("222_12", "ds-character-imperial"), ("204_2", "ls-character-rebel")):
            w = render.data_uri(render.ASSETS / f"frames/{f}-2disc.png")
            self.assertIn(w, render.build_html(card(g)), g)
        self.assertNotIn(render.data_uri(render.ASSETS / "frames/ds-character-imperial-2disc.png"), render.build_html(card("1_179")))

    def test_aliens_and_droids_share_the_places(self):
        """Rev 109 (#53, #54, #56): same plate and places as the faction characters; a second disc brings the two-disc frame."""
        for g, f in (("225_10", "ls-character-alien-fit"), ("205_13", "ds-character-alien-fit"), ("217_45", "ls-character-droid-dc-fit"), ("217_2", "ds-character-droid-dc-fit"),
                     ("211_1", "ds-character-imperial-2disc"), ("204_4", "ls-character-rebel-2disc"), ("222_25", "ls-character-rebel-2disc"), ("2_3", "ls-character-rebel-2disc")):
            self.assertIn(render.data_uri(render.ASSETS / f"frames/{f}.png"), render.build_html(card(g)), g)
        self.assertEqual(box(render.build_html(card("225_10")), "title"), box(render.build_html(card("226_24")), "title"))

    def test_italic_sentences(self):
        self.assertTrue(card("224_4")["game_text"].startswith("_Once per game, if drawn for destiny,"))
        self.assertIn("{pilot:2}. _If drawn for destiny,", card("200_21")["game_text"])
        d = json.loads((ROOT / "gempdata/pc_italics.json").read_text())
        for g in d:
            if g[0] != "_":
                c = card(g.removesuffix("_BACK")); c = c["back"] if g.endswith("_BACK") else c
                self.assertRegex(c["game_text"].replace("\n", " "), "_" + re.escape(d[g][0]), g)

    def test_gold_ring_leans_the_other_way(self):
        self.assertIn("rotate(33)", render.set_mark_html("pc:0", 0, 0, 76)); self.assertIn("rotate(-34)", render.set_mark_html("pc:12", 0, 0, 76))


if __name__ == "__main__":
    unittest.main()
