"""Virtual Block cards as on their slips (STANDARD rev 121)."""
import json, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "webapp"))
import adapter, build_vs, render  # noqa: E402

D = lambda n: json.load(open(REPO / "gempdata" / n, encoding="utf-8"))


class BlockSlipTest(unittest.TestCase):
    def test_slip_lines_apply_to_their_own_words_only(self):
        n = 0
        for g, e in D("slip_lines.json").items():
            if not isinstance(e, dict): continue
            for part in ("text", "lore"):
                for l in e.get(part) or []:
                    n += 1; self.assertEqual(adapter._letters(adapter.slip_lines(g, part, " ".join(l))), adapter._letters(l), g)
                    self.assertIsNone(adapter.slip_lines(g, part, " ".join(l) + " And more."), g)
        self.assertGreater(n, 80)

    def test_printed_lore_lines_keep_the_words(self):
        l = next(v["lore"] for v in json.load(open(REPO / "gempdata/decipher_lines.json", encoding="utf-8")).values() if isinstance(v, dict) and len(v.get("lore") or []) > 2)
        self.assertEqual(adapter._letters(adapter.printed_lore_lines(" ".join(l))), adapter._letters(l))
        self.assertIsNone(adapter.printed_lore_lines("No card has this lore."))

    def test_wear_names_real_frames(self):
        for g, w in D("block_wear.json").items():
            if g.startswith("_"): continue
            self.assertTrue(any(f"{s}-{w.partition(':')[0]}" in render.TEMPLATES for s in ("ls", "ds")), (g, w))

    def test_a_break_that_does_not_fit_leaves_the_words_alone(self):
        t = "Deploy on table. Once per turn, may take a non-unique starship into hand."
        self.assertEqual(render.pc_hint_breaks(t, ["Deploy on table. Once per turn, may take a non-", "unique vehicle into hand."]), t)
        self.assertIn("non-\u2029unique", render.pc_hint_breaks(t, ["Deploy on table. Once per turn, may take a non-", "unique starship into hand."]))

    def test_printed_lore_has_its_traits_bold(self):
        lore = "Senior Jedi Council member who maintains rigorous adherence to the Code. Sent Qui-Gon to Naboo to accompany the Queen and learn more about the mysterious “dark warrior.”"
        s = {"side": "Light", "title": "•Mace Windu", "slip_type": "Character", "affiliation": "Jedi Master", "set_mark": "vb:5", "game_text": "A.", "lore": lore, "bold_lore": False,
             "stats": [["POWER", "6"]], "gempId": "1005_L5726", "art": {"gempId": "12_19"}}
        self.assertIn("*Jedi Council member*", adapter.spec_to_card(s, build_vs)["lore"])

    def test_mark_credit_and_discs(self):
        for n in "12345678": self.assertIn(render.VB_DIGITS[n], render.set_mark_html(f"vb:{n}", 0, 0, 76))
        self.assertIn("<text", render.set_mark_html("vb:V", 0, 0, 40, slot=False))
        d = D("block_disc.json"); self.assertEqual(d["1005_L6508"]["foot"], "episode1"); self.assertIn("sidious", d["1005_L6564"]["drop"])
        c = adapter.spec_to_card({"side": "Dark", "title": "X", "card_type": "EFFECT", "slip_type": "Effect", "set_mark": "vb:5", "game_text": "A.", "lore": "", "foot_disc": "episode1", "gempId": "1005_L6508"}, build_vs)
        self.assertEqual(c["foot_disc"], "episode1")


if __name__ == "__main__":
    unittest.main()
