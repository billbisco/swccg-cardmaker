"""Rev 109 (swccg-guild/work#281): a Decipher card prints the words of the printed card.

    python3 -m unittest tests.test_printed_text -v
"""
import json, os, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, render, server   # noqa: E402


def card(gid):
    return adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None), build_vs)


class PrintedText(unittest.TestCase):
    def test_words_of_the_print(self):
        self.assertTrue(card("9_28")["game_text"].endswith("When with General Calrissian, adds one battle destiny."))   # Nien Nunb
        self.assertIn("Trooper Devin Cant", card("1_170")["lore"])
        self.assertTrue(card("7_119")["light_text"].startswith("May not deploy to Bespin") if card("7_119").get("light_text") else True)

    def test_printed_lines_fit_the_text(self):
        """Every recorded set of printed lines still has the words of the card's text."""
        d = json.loads((ROOT / "gempdata/decipher_lines.json").read_text()); n = 0; bad = []
        for g, e in d.items():
            if g[0] == "_" or g not in server.CARDS:
                continue
            c = card(g)
            if not c.get("decipher_print"):
                continue
            for k in ("lore", "game_text"):
                if e.get(k) and len(e[k]) > 1 and c.get(k):
                    n += 1
                    if not render.dc_hint(c[k], {"dc_lines": e}, k)[1]:
                        bad.append((g, k))
        self.assertGreater(n, 1200); self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
