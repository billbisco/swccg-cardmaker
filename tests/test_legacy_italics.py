"""Rev 101: italics of Virtual Block game text (gempdata/legacy_italics.json) and Objective versions.

    python3 -m unittest tests.test_legacy_italics
"""
import json, os, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, server   # noqa: E402

DATA = json.load(open(ROOT / "gempdata/legacy_italics.json", encoding="utf-8"))
VERSIONS = {v["id"]: (g, v) for g, vs in server.LEGACY_VERSIONS.items() for v in vs}


def version(vid):
    g, v = VERSIONS[vid]
    return adapter.apply_version(adapter.gemp_to_spec(server.CARDS[g]), v, labels=adapter.pc_labels_for(server.CARDS[g]))


class LegacyItalics(unittest.TestCase):
    def test_every_entry_is_on_its_card(self):
        for gid, pairs in DATA.items():
            if gid.startswith("_"):
                continue
            texts = [adapter.gemp_to_spec(server.CARDS[gid])["game_text"]] + [version(v["id"])["game_text"] for v in server.LEGACY_VERSIONS.get(gid, [])]
            for wrong, right in pairs:
                with self.subTest(gid, right=right[:50]):
                    self.assertTrue(any(right in t for t in texts))
                    self.assertFalse(any(wrong in t and right not in t for t in texts))

    def test_all_versions_of_a_dark_time(self):
        for vid in (v for v in VERSIONS if v.startswith("1273_14@")):
            self.assertTrue(version(vid)["game_text"].startswith("_If opponent went first this game"), vid)

    def test_objective_versions(self):
        for vid in VERSIONS:
            s = version(vid)
            if s.get("slip_type") == "Objective":
                self.assertTrue(s["game_text"].startswith("_"), vid)
        s = version("1291_69@v4gaps-masterlist-2014-02-03")
        self.assertTrue(s["game_text"].startswith("_Deploy Forward Command Center"))
        self.assertTrue(s["game_text_back"].startswith("*Immediately*, may place X cards"))
        self.assertNotIn("Aggressive Negotiations", s["game_text"])

    def test_a_title_is_not_a_ship(self):
        self.assertNotIn("_Vengeance_", adapter.gemp_to_spec(server.CARDS["1002_L5919"])["game_text"])


if __name__ == "__main__":
    unittest.main()
