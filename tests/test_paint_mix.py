"""The paint of the card underneath mixed into a frame (STANDARD rev 116)."""
import json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "webapp")]
import adapter, build_vs, paint_mix, render  # noqa: E402

MIX = {k: v for k, v in json.load(open(REPO / "gempdata/paint_mix.json", encoding="utf-8")).items() if not k.startswith("_")}


class PaintMixTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.tmp = Path(t.name)

    def zone(self, template, mix, x, y, **k):
        """Mean colour of the frame's paint at x, y of the 745 x 1039 card (a 10 px square)."""
        f, fx, fy = render.TEMPLATES[template]["frame"]; p = render.ASSETS / f
        if k.get("shield"): p = paint_mix.shield(p, k["shield"], self.tmp)
        p = paint_mix.frame(p, fx, fy, template, mix, self.tmp)
        c = Image.new("RGBA", (1632, 2220)); c.alpha_composite(Image.open(p).convert("RGBA"), (fx, fy))
        a = np.asarray(c)[(y + 31) * 2:(y + 41) * 2, (x + 30) * 2:(x + 40) * 2, :3].reshape(-1, 3).astype(float)
        return a[np.argsort(a.max(1) - a.min(1))[-len(a) // 3:]].mean(0)

    def test_elegant_lightsaber_is_red_on_the_right_and_green_on_the_left(self):
        r, g, b = self.zone("ls-weapon", "red:blade", 690, 400); self.assertGreater(r, g + 80)
        r, g, b = self.zone("ls-weapon", "red:blade", 50, 400); self.assertGreater(g, r + 30)
        r, g, b = self.zone("ls-weapon", "red:blade", 690, 900); self.assertGreater(g + 5, r)

    def test_dark_character_red_side(self):
        r, g, b = self.zone("ds-character-imperial", "bright-red:glow", 690, 500); self.assertGreater(r, 200); self.assertLess(g, 70)
        r, g, b = self.zone("ds-character-imperial", "bright-red:glow", 50, 500); self.assertLess(r, 90)

    def test_blue_shield(self):
        r, g, b = self.zone("ls-shield-dc", "", 52, 640, shield="blue"); self.assertGreater(b, g + 40)

    def test_plain_cards_keep_their_frame_file(self):
        f, fx, fy = render.TEMPLATES["ls-weapon"]["frame"]; p = render.ASSETS / f
        for m in (None, "", "green", "purple", "red;x", 5, {"shape": "cut"}):
            self.assertEqual(p, paint_mix.frame(p, fx, fy, "ls-weapon", m, self.tmp))
        self.assertEqual([], list(self.tmp.iterdir()))

    def test_every_choice_resolves(self):
        for side, t in (("Dark", ("ds-weapon", "ds-effect")), ("Light", ("ls-weapon", "ls-effect"))):
            c = paint_mix.choices()[side]
            for p, _ in c["paints"]:
                for s, _ in c["shapes"]:
                    self.assertTrue(any(paint_mix.resolve(f"{p}:{s}", x) == (side, p, s) for x in t), (side, p, s))

    def test_published_cards_pick_theirs(self):
        cards = {}
        for f in ("DarkLegacy", "LightLegacy"):
            d = json.load(open(REPO / f"gempdata/{f}.json", encoding="utf-8"))
            for c in (d["cards"] if isinstance(d, dict) else d): cards[f"{c['set']}_L{c['id']}"] = c
        for g, m in MIX.items():
            c = dict(cards[g], gempId=g); self.assertEqual(m["title"], c["front"]["title"])
            card = adapter.spec_to_card(adapter.gemp_to_spec(c), build_vs)
            self.assertEqual(m["paint_mix"], card["paint_mix"]); self.assertIsNotNone(paint_mix.resolve(card["paint_mix"], card["template"]), (g, card["template"]))
        for f, want in (("vs17/05", "red:blade:interrupt"), ("vs17/15", "red:cut"), ("vs16/46", "bright-red:glow"), ("vs16/37", "bright-red:sweep"), ("vs16/01", None)):
            c = json.load(open(REPO / f"cards/{f}.json", encoding="utf-8"))
            self.assertEqual(want, build_vs.convert(c, int(f[2:4])).get("paint_mix"))


if __name__ == "__main__":
    unittest.main()
