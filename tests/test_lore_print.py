"""Rev 99: lore as the card prints it (gempdata/corrections.json, decipher_printed.json).

    python3 -m unittest tests.test_lore_print
"""
import json, os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, server   # noqa: E402


def lore(gid):
    """The lore on the rendered card, without bold / italic marks and with straight quotes."""
    s = adapter.dc_printed_spec(adapter.gemp_to_spec(server.CARDS[gid]))["lore"]
    return re.sub(r"[*_]", "", s).replace("\u2019", "'")


class LorePrint(unittest.TestCase):
    def test_corrections_are_applied(self):
        fixes = json.load(open(ROOT / "gempdata/corrections.json", encoding="utf-8"))
        for gid, fix in fixes.items():
            if gid.startswith("_") or "lore" not in fix:
                continue
            pairs = [fix["lore"]] if isinstance(fix["lore"][0], str) else fix["lore"]
            with self.subTest(gid):
                self.assertIn(pairs[-1][1], server.CARDS[gid]["front"]["lore"])

    def test_words_read_on_the_cards(self):
        for gid, words in {"6_140": "in mid-flight.", "1008_L6445": "in mid-flight.", "2_124": "slicers imbed a", "4_6": "spaceborne",
                           "1_18": "Sets and diffuses", "1_55": "uses holograms of", "1_254": "A dejarik hologram of a", "2_132": "Dejarik hologram of",
                           "8_133": "with hologram games", "3_16": "A Rebel scout such as Vildar", "4_141": "You will be. You will be.",
                           "2_23": "as weapons smuggler", "222_19": "Chifonage", "1006_L6466": "those who risk", "1006_L6341": "et en anpaw"}.items():
            with self.subTest(gid):
                self.assertIn(words, lore(gid))


if __name__ == "__main__":
    unittest.main()
