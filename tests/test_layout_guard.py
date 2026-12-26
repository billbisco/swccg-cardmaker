"""Rev 112: no icon disappears, no text changes its size, no paragraph loses its indent without being announced.

A sample of every template in every era against the stored layout (tests/guard/baseline.json.gz). When this fails: either the change
broke something, or it is meant - then list the kind with its reason in tests/guard/expected.json, run tools/guard/run.py over all
cards, look at its sheets, and store the new layout with `python3 tools/guard/baseline.py --accept`."""
import copy, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools/guard"))
import baseline, compare


class LayoutGuard(unittest.TestCase):
    def test_sample_unchanged(self):
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("needs playwright")
        old = baseline.stored(); now = baseline.measure(sorted(old))
        table, bad, _ = compare.table(old, now, {"nothing to see*": {"why": "below what the eye sees"}})
        self.assertFalse(bad, "\nthe layout of these cards changed:\n" + table)

    def test_guard_sees_the_old_mistakes(self):
        """The three mistakes of Rev 108-110, made on a stored layout: each must be named."""
        c = next(c for c in baseline.stored().values() if len(compare.icons(c)) > 3 and len(compare.lines(c["txt"].get("lore") or {"w": []})) > 2)
        a = copy.deepcopy(c); first = compare.lines(a["txt"]["lore"])[0]
        a["txt"]["lore"]["w"] = [[w[0], w[1] + 60 * (abs(w[3] - first[3]) < 22), w[2] + 60 * (abs(w[3] - first[3]) < 22), *w[3:]] for w in a["txt"]["lore"]["w"]]
        self.assertIn("indent: lore", compare.kinds(a, c))
        b = copy.deepcopy(c); k = next(i for i, m in enumerate(b["img"]) if "frames/" not in m[0] and "own/" not in m[0]); del b["img"][k]
        self.assertTrue(any(x.startswith("icon LOST") for x in compare.kinds(c, b)))
        b = copy.deepcopy(c)
        for w in b["txt"]["lore"]["w"]: w[6] *= 1.05
        self.assertIn("text larger: lore", compare.kinds(c, b))


if __name__ == "__main__":
    unittest.main()
