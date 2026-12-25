"""Rev 106 (swccg-guild/work#48): starships and vehicles print their own stats and class names.

    python3 -m unittest tests.test_starship_stats -v
"""
import os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, server   # noqa: E402

SHIPS = {g: c for g, c in server.CARDS.items() if (c["front"].get("type") or "").startswith(("Starship", "Vehicle"))}


class StarshipStats(unittest.TestCase):
    def stats(self, gid):
        return [tuple(x) for x in adapter.gemp_to_spec(server.CARDS[gid])["stats"]]

    def test_no_card_lacks_a_stat(self):
        """Every starship and vehicle has power, maneuver or armor, and a speed, each with a value."""
        self.assertGreater(len(SHIPS), 400)
        bad = {}
        for g in SHIPS:
            st = self.stats(g); names = {n for n, _ in st}
            if (len(st) < 3 or "POWER" not in names or not names & {"MANEUVER", "ARMOR"}
                    or not names & {"HYPERSPEED", "LANDSPEED", "NO HYPERDRIVE"}
                    or any(not str(v).strip() for n, v in st if n != "NO HYPERDRIVE")):
                bad[g] = st
        self.assertEqual(bad, {}, "read the value off the card and add it to gempdata/fill.json")

    def test_no_speed_of_zero_is_made_up(self):
        for g, c in SHIPS.items():
            for n, v in self.stats(g):
                if n in ("HYPERSPEED", "LANDSPEED") and v == "0":
                    self.assertEqual(str(c["front"].get(n.lower())), "0", g)

    def test_stats_read_off_the_cards(self):
        self.assertEqual(self.stats("224_12"), [("POWER", "4"), ("MANEUVER", "6"), ("HYPERSPEED", "4")])   # Bo-Katan's Gauntlet Starfighter
        for g in ("7_305", "7_306"):   # OS-72-1 In Obsidian 1, OS-72-2 In Obsidian 2
            self.assertEqual(self.stats(g)[2], ("NO HYPERDRIVE", ""))
        self.assertEqual(self.stats("15_309o")[2], ("LANDSPEED", "2"))   # Star Destroyer Executor, 2001 playtest print
        self.assertEqual(self.stats("15_309")[2], ("HYPERSPEED", "2"))

    def test_class_names_are_italic(self):
        for g in SHIPS:
            ct = adapter.gemp_to_spec(server.CARDS[g]).get("card_type") or ""
            if "-CLASS" in ct and "YV-CLASS" not in ct:
                self.assertRegex(ct, r"_[A-Z\u2019 ]+_-CLASS", g)
        for g, t in {"225_20": "CAPITAL: _MANDATOR IV_-CLASS DREADNAUGHT", "214_5": "CAPITAL: 2 _IMPERIAL_-CLASS STAR DESTROYERS",
                     "224_12": "STARFIGHTER: _KOM\u2019RK_-CLASS FIGHTER/TRANSPORT", "7_144": "CAPITAL: YV-CLASS FREIGHTER"}.items():
            self.assertEqual(adapter.gemp_to_spec(server.CARDS[g])["card_type"], t)


if __name__ == "__main__":
    unittest.main()
