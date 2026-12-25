"""Decipher errata versions (gempdata/decipher_errata.json): each gives a marked card without a PC errata mark."""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

# this file loads the server first in a full run: give the renders of the other tests a folder that exists
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from webapp import server  # noqa: E402


class DecipherErrata(unittest.TestCase):
    def test_every_entry(self):
        self.assertGreaterEqual(len(server.DC_ERRATA), 106)
        for gid, e in server.DC_ERRATA.items():
            with self.subTest(gid):
                s = server.decipher_errata_spec(gid)
                self.assertTrue(s["maker_mark"] and s["decipher_print"])
                self.assertRegex(e["_image"], r"-Decipher-Errata-(1996|1998|2002)-(glossary|FAQ)\.png$")
                self.assertNotIn("errata_mark", s)

    def test_objective_has_both_sides(self):
        s = server.decipher_errata_spec("7_136")
        self.assertIn("from Reserve Deck face down", s["game_text"])
        self.assertIn("any deploy phase", re.sub(r"\s+", " ", s["game_text_back"]))


if __name__ == "__main__":
    unittest.main()
