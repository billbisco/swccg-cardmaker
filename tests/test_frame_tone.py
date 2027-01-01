"""The tone of a slip's frame (STANDARD rev 118)."""
import json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import build_vs, paint_mix  # noqa: E402


def spec(f):
    return json.load(open(REPO / f"cards/vs{f}.json", encoding="utf-8"))


class FrameToneTest(unittest.TestCase):
    def test_dark_characters_of_sets_1_to_12(self):
        n = 0
        for p in (REPO / "cards").glob("vs*/[0-9][0-9]*.json"):
            if p.name.endswith(".card.json"): continue
            c = json.load(open(p, encoding="utf-8")); v = p.parent.name[2:]
            want = v.isdigit() and int(v) <= 12 and c["side"] == "Dark" and c["slip_type"] == "Character"
            self.assertEqual(want, c.get("frame_tone") == "purple-grey", p); n += want
        self.assertEqual(66, n)

    def test_purple_grey(self):
        with tempfile.TemporaryDirectory() as t:
            src = REPO / "assets/frames/ds-character-alien.png"; a = np.asarray(Image.open(src).convert("RGBA")); f = paint_mix.tone(src, "purple-grey", t)
            b = np.asarray(Image.open(f).convert("RGBA")); self.assertTrue((a[..., 3] == b[..., 3]).all())
            self.assertTrue((a[90:130, 90:160] == b[90:130, 90:160]).all())                       # the type disc
            l, r, k = (np.median(paint_mix._lab(x[1500:1900, 1262:1278, :3].astype(float)), (0, 1)) for x in (b, a, a)); self.assertGreater(l[1], 2); self.assertLess(r[1], -2)
            self.assertEqual(f, paint_mix.tone(src, "purple-grey", t)); self.assertEqual(src, paint_mix.tone(src, "", t))

    def test_epic_event_over_a_jedi_test(self):
        self.assertEqual("ls-jeditest-olive", build_vs.template_for(spec("12/13")))
        with tempfile.TemporaryDirectory() as t:
            b = np.asarray(Image.open(paint_mix.tone(REPO / "assets/frames/ls-jeditest-olive.png", "purple-foot", t)).convert("RGB")).astype(int)
            top, foot = np.median(b[900:1100, 1400:1430], (0, 1)), np.median(b[1900:1990, 1400:1430], (0, 1)); self.assertLess(top[2], top[1]); self.assertGreater(foot[2], foot[1])

    def test_no_grabber_on_the_slip(self):
        for f in ("4/09", "4/31"):
            self.assertNotIn("banner_icon", build_vs.convert(spec(f), 4))


if __name__ == "__main__":
    unittest.main()
