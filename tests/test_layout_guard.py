"""Rev 112: no icon disappears, no text changes its size, no paragraph loses its indent without being announced.

A sample of every template in every era against the stored layout (tests/guard/baseline.json.gz). When this fails: either the change
broke something, or it is meant - then list the kind with its reason in tests/guard/expected.json, run tools/guard/run.py over all
cards, look at its sheets, and store the new layout with `python3 tools/guard/baseline.py --accept`."""
import copy, re, sys, unittest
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
        # a mixed or toned frame is named by the bytes of the frame it is made from, and those differ between two versions of Pillow with the same
        # picture; that the paint itself changed is seen by the guard over all cards, which draws before and after on one machine
        for c in [*old.values(), *now.values()]:
            for m in c.get("img", []): m[0] = re.sub(r"_frame_(mix|tone)-\w+", r"_frame_\1", m[0])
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


class PictureInItsWindow(unittest.TestCase):
    """Rev 113: the cut ends inside the art window (tools/guard/art.py runs this over all cards, with the network)."""

    def test_a_banner_in_the_window_is_seen(self):
        import numpy as np, art
        rng = np.random.default_rng(1); im = rng.integers(0, 90, (760, 1140, 3)).astype(np.uint8); seen = np.ones((760, 1140), bool)
        self.assertEqual(art.edges(im, seen), [])
        im[480:560, 20:1120] = 200   # the source card's banner
        self.assertEqual([k for _, k in art.edges(im, seen)], ["row", "row"])

    def test_an_opening_past_the_picture_is_seen(self):
        import numpy as np, art
        drawn, hole = np.zeros((2220, 1632), bool), np.zeros((2220, 1632), bool); drawn[380:1100, 250:1380] = True; hole[380:1124, 250:1380] = True
        self.assertEqual(art.gaps(drawn, hole), [(24, "foot: opening runs past the picture")]); hole[1100:] = False
        self.assertEqual(art.gaps(drawn, hole), [])

    def test_a_listed_card_is_only_excused_for_its_own_edge(self):
        import art
        k = art.known()["1_244"]; self.assertFalse(art.fresh(k, k["at"])); self.assertTrue(art.fresh(k, k["at"] + [[.63, "row"]])); self.assertTrue(art.fresh(None, [[.63, "row"]]))

    def test_combo_cards_cut_the_raised_window(self):
        """A card without a lore box, drawn from a picture of itself: the picture's own banner must not come along."""
        import tempfile
        import numpy as np, art
        from PIL import Image
        sys.path[:0] = [str(REPO), str(REPO / "webapp")]; import adapter, build_vs, render, server
        out, render.OUT = render.OUT, Path(tempfile.mkdtemp()); self.addCleanup(setattr, render, "OUT", out)
        for g in ("223_7", "223_49", "200_122", "200_16", "205_14"):
            q = dict(adapter.gemp_to_spec(server.CARDS[g])); src = Path(tempfile.mkdtemp()) / "scan.png"
            a = np.random.default_rng(2).integers(0, 90, (1039, 745, 3)).astype(np.uint8); a[36:145] = 190
            grow = adapter.spec_to_card(dict(q, _art=None), build_vs)["text_grow"]; foot = round((render.TEMPLATES[adapter.spec_to_card(dict(q, _art=None), build_vs)["template"]]["art"][1] + 770 - grow - 72.5) / 2) + 6
            a[foot:foot + 40] = 200; Image.fromarray(a).save(src)
            c = adapter.spec_to_card(dict(q, _art={"src": str(src)}), build_vs); c["id"] = "t-" + g; old = render.data_uri
            render.data_uri = lambda p, *a, **k: f"file://{Path(p).resolve()}?x"
            try: p = art.picture(render.build_html(c))
            finally: render.data_uri = old
            self.assertEqual([e for e in art.edges(*p[:2]) if e[1] == "row"] + p[2], [], g)


if __name__ == "__main__":
    unittest.main()
