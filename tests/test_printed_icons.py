"""Rev 103: ▲ / ▼ and Immune icons the print has and the card data writes out (gempdata/printed_icons.json).

    python3 -m unittest tests.test_printed_icons
"""
import json, os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, server   # noqa: E402

DATA = json.load(open(ROOT / "gempdata/printed_icons.json", encoding="utf-8"))
F = ("game_text", "game_text_back", "dark_text")
IN_WORDS = {"211_52", "221_60", "1007_L5881"}   # Squadron Assignments, Star Destroyer!, S-foils: the print has the words
SPELLED = re.compile(r"\b(?:take|deploy)\b[^.;:]* from (?:your )?reserve deck", re.I)


def texts(gid):
    c = server.CARDS[gid]
    out = [adapter.gemp_to_spec(c)]
    for v in server.LEGACY_VERSIONS.get(gid, []):
        out.append(adapter.apply_version(adapter.gemp_to_spec(c), v, labels=adapter.pc_labels_for(c)))
    return [s.get(k) or "" for s in out for k in F]


class PrintedIcons(unittest.TestCase):
    def test_every_entry_is_on_its_card(self):
        for gid, pairs in DATA["words"].items():
            t = texts(gid)
            for wrong, right in pairs:
                with self.subTest(gid, right=right[:60]):
                    self.assertTrue(any(right in x for x in t))
                    self.assertFalse(any(wrong in x for x in t) and wrong not in right)

    def test_no_card_spells_the_arrows_out(self):
        for gid, c in server.CARDS.items():
            if gid in IN_WORDS or not (c.get("legacy") or re.match(r"(2\d\d|301)_", gid)):
                continue
            s = adapter.gemp_to_spec(c)
            for k in F:
                with self.subTest(gid, field=k):
                    self.assertIsNone(SPELLED.search(s.get(k) or ""))

    def test_backs(self):
        for gid in ("1007_L5409", "1007_L6063", "1009_L6629", "1009_L5858"):
            s = adapter.gemp_to_spec(server.CARDS[gid])
            self.assertIn("▲", s["game_text_back"])
            self.assertNotIn("eshuffle)", s["game_text_back"])
        self.assertIn("may place X cards from hand on bottom of Force Pile to draw", s["game_text_back"])

    def test_words_the_print_keeps(self):
        self.assertIn("always immune to Alter", adapter.gemp_to_spec(server.CARDS["218_16"])["game_text"])
        self.assertIn("Each time you deploy a Rebel starfighter", adapter.gemp_to_spec(server.CARDS["1007_L5881"])["game_text"])


if __name__ == "__main__":
    unittest.main()
