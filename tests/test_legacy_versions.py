"""Rev 91: Virtual Legacy version data and line breaks.

    python3 -m unittest tests.test_legacy_versions -v
"""
import json, os, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, render, server   # noqa: E402

VERSIONS = {v["id"]: (g, v) for g, vs in server.LEGACY_VERSIONS.items() for v in vs}
FIXES = json.load(open(ROOT / "tools/legacy/version_fixes.json", encoding="utf-8"))
TYPESET = json.load(open(ROOT / "gempdata/legacy_typeset.json", encoding="utf-8"))["cards"]


def spec(vid):
    g, v = VERSIONS[vid]
    return adapter.apply_version(adapter.gemp_to_spec(server.CARDS[g]), v, labels=adapter.pc_labels_for(server.CARDS[g]))


class LegacyVersions(unittest.TestCase):
    def test_fixes_are_in_the_data(self):
        self.assertEqual([], [i for i, t in FIXES["texts"].items() if VERSIONS[i][1]["text"] != t["text"]])
        self.assertEqual([], [i for i, p in FIXES["print"].items() if VERSIONS[i][1].get("print") != p])
        self.assertEqual([], [i for i, (_, v) in VERSIONS.items() if v["icons_missing"]])

    def test_icons_become_tokens(self):
        left = [i for i in FIXES["texts"] for t in [spec(i)["game_text"] + (spec(i).get("game_text_back") or "")] if "[" in t]
        self.assertEqual([], left)
        self.assertIn("{set:hoth}, {set:endor}, and {set:ds2} non-pilot", spec("1210_124@printed-2009-12-07")["game_text"])

    def test_one_versions_own_print(self):
        self.assertEqual("OUT OF PLAY INTERRUPT", spec("1220_160@printed-2009-12-07")["card_type"])
        self.assertEqual("LOST INTERRUPT", spec("1220_160@rev1-2013-04-27")["card_type"])
        self.assertIn(["MANEUVER", "4"], spec("1210_80@printed-2009-12-07")["stats"])
        self.assertEqual("all", spec("1220_156@printed-2009-12-07")["invert_text"])

    def test_slip_numbers(self):
        errata = lambda s: [x["text"] for x in s.get("labels") or [] if x.get("preset") == "errata"]
        for vid, num in {"1210_38@printed-2009-12-07": "39", "1220_139@printed-2009-12-07": "139E", "1230_55@printed-2009-12-07": "55E"}.items():
            self.assertEqual((num, []), (spec(vid)["number"], errata(spec(vid))))
        self.assertEqual(["E"], errata(spec("1210_38@rev1-2012-08-27")))   # the later printing keeps its mark

    def test_card_list_notes_are_not_game_text(self):
        for vid in VERSIONS:
            self.assertNotRegex(spec(vid)["game_text"], r"\((Errata Text|Original concept)", vid)
        t = spec("1220_138@cardlist-strict-2012-07-21")["game_text"]
        self.assertIn("Choose one:\n*Jedi:* Deploy on table.", t); self.assertIn("\n*Agent of Evil:* ▲ Luke", t); self.assertTrue(t.endswith("is +2."))

    def test_objective_sides(self):
        s = spec("1220_163@printed-2009-12-07")
        self.assertNotIn("//", s["game_text"]); self.assertTrue(s["game_text_back"].startswith("*While* this side up, Wedge"))

    def test_a_mark_never_stands_on_its_own_line(self):
        for g, c in TYPESET.items():
            p = dict({"size": 7.25, "pitch": 7.5, "w": 118, "track": 5}, **(c.get("gt") or {}))
            for v in server.LEGACY_VERSIONS.get(g, []) if p.get("lines") else []:
                t = render.pc_hint_breaks(spec(v["id"])["game_text"], p["lines"], p)
                self.assertLessEqual(t.count("\u2029"), len(p["lines"]) - 1, v["id"])
        t = render.pc_hint_breaks("if opponent just ▲ or ▼ a card", ["if opponent just", "▲ or ▼ a card"])
        self.assertEqual("if opponent just\u2029▲ or ▼ a card", t)
        self.assertEqual("may ▼\u2029a card", render.pc_hint_breaks("may ▼ a card", ["may ▼", "a card"]))

    def test_creature_text_frame(self):
        g, _ = VERSIONS["1220_20@printed-2009-12-07"]
        self.assertAlmostEqual(197.1, adapter.legacy_typeset(g, "creature-dc-pc", "Dark")["gt"]["y"])


if __name__ == "__main__":
    unittest.main()
