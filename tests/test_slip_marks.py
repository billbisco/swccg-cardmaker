"""Marks, discs and scratches of the remasters as on their slips (STANDARD rev 117)."""
import json, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import build_vs, render  # noqa: E402


def card(f):
    return build_vs.convert(json.load(open(REPO / f"cards/vs{f}.json", encoding="utf-8")), int(f.split("/")[0]))


class SlipMarksTest(unittest.TestCase):
    def col(self, f):
        c = card(f); return render.slip_icon_column(c["icons"], c["template"])

    def test_disc_above_or_below_full_size_boxes(self):
        d, own, at, mark = self.col("15/02")
        self.assertEqual(["republic", "permanent-pilot", "nav"], own); self.assertLess(d[0][2] + d[0][4], at[0][1]); self.assertLess(at[2][1] + 90, mark[1] + 10)
        d, own, at, mark = self.col("16/13")
        self.assertEqual(["pilot", "warrior"], own); self.assertGreater(d[0][2], at[1][1] + 90); self.assertLess(d[0][2] + d[0][4], mark[1])

    def test_episode_disc_on_cards_without_boxes(self):
        for f in ("16/06", "16/12", "16/19", "16/20", "16/44", "16/49", "16/57"):
            self.assertEqual(1, len(self.col(f)[0]), f)

    def test_ordinary_columns_stay(self):
        for icons, t in ((["pilot", "warrior"], "ls-character-rebel"), (["pilot", "warrior", "permanent-weapon"], "ds-character-alien"), (["nav"], "ls-starship-starfighter")):
            self.assertIsNone(render.slip_icon_column(icons, t))

    def test_sites_and_systems(self):
        self.assertEqual("left", card("16/07")["slip_marks"]); self.assertEqual("right", card("4/10")["slip_marks"]); self.assertEqual("system", card("16/27")["slip_marks"])

    def test_wear_names_a_frame(self):
        n = 0
        for p in (REPO / "cards").glob("vs*/[0-9][0-9]*.json"):
            if p.name.endswith(".card.json"): continue
            c = json.load(open(p, encoding="utf-8"))
            if c.get("frame_wear"):
                n += 1; self.assertIn(build_vs.template_for(c)[:3] + c["frame_wear"].split(":")[0], render.TEMPLATES)
        self.assertEqual(15, n)


if __name__ == "__main__":
    unittest.main()
