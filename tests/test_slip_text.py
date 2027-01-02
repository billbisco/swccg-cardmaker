"""Boxes, marks, text and lore of the remasters as on their slips (STANDARD rev 120)."""
import json, re, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "webapp"))
import build_vs, render  # noqa: E402


def raw():
    for p in sorted((REPO / "cards").glob("vs*/[0-9][0-9]*.json")):
        if re.fullmatch(r"\d\d[a-z]?", p.stem):
            v = p.parent.name[2:]; yield f"{v}/{p.stem}", json.load(open(p, encoding="utf-8")), int(v) if v.isdigit() else v


class SlipTextTest(unittest.TestCase):
    def test_every_remaster_has_its_place(self):
        for k, c, v in raw():
            d = build_vs.convert(c, v); t = d["template"]
            if t.startswith("loc-") or t.startswith(("objective", "epic", "ls-epic", "ls-jedi")): continue
            self.assertIsNotNone(render.slip_mark(d), k)
            if k not in ("9/16",): self.assertIsNotNone(render.slip_text(d), k)

    def test_lore_lines_hold_the_words_of_the_lore(self):
        n = 0; w = lambda s: re.sub(r"\W", "", s.replace("_", ""))
        for k, c, v in raw():
            if c.get("lore_lines"):
                n += 1; self.assertEqual(w(c["lore"]), w("".join(c["lore_lines"])), k)
        self.assertGreaterEqual(n, 290)

    def test_tall_boxes_follow_the_slip(self):
        D = {k: c for k, c, _ in raw()}
        for k in ("17/02", "17/11", "17/16", "16/40", "16/44", "8/32", "8/21"): self.assertGreater(D[k]["text_grow"], 60, k)
        for k in ("12/13", "9/16"): self.assertLess(D[k]["text_grow"], 0, k)

    def test_long_lore_line_is_closed_up(self):
        h = render.lore_close_lines('a<br class="pb">b', "short\u2029" + "moon will not survive. There is no escape, my young apprentice." * 2, 900, 90, 0.0)
        self.assertRegex(h, r'^a<br class="pb"><span style="white-space:nowrap;letter-spacing:-\d')

    def test_the_four_shields(self):
        import server
        for i, p in ((7401, None), (7402, "red:side"), (7403, None), (7404, "red:half:effect")):
            s = server.CARDS[f"1000d_L{i}"]; self.assertEqual("Defensive Shield", s["front"]["type"])


if __name__ == "__main__":
    unittest.main()
