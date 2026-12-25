"""Rev 102: the New Republic disc and icon, and the base card named on an Objective's back.

    python3 -m unittest tests.test_new_republic
"""
import os, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, server   # noqa: E402


def spec(gid):
    return adapter.gemp_to_spec(server.CARDS[gid])


def card(gid):
    return adapter.spec_to_card(dict(spec(gid), _art=None), build_vs)


class NewRepublic(unittest.TestCase):
    def test_disc(self):
        self.assertTrue((ROOT / "assets/icons/disc-new-republic.png").exists())
        for gid in ("1008_L5341", "1009_L5536", "1009_L5622"):
            self.assertEqual(card(gid).get("disc"), "new-republic", gid)

    def test_inline_icon(self):
        v = next(v for v in server.LEGACY_VERSIONS["1005_L6015"] if v.get("code") == "PC-E1")
        t = adapter.apply_version(spec("1005_L6015"), v)["game_text"]
        self.assertIn("{ga:disc-new-republic} characters", t)
        self.assertNotIn("[New Republic]", t)

    def test_back_caption(self):
        for gid, front, back in (("1009_L5858", "•We Didn’t Hit It (V)", "•Thrown Back (V)"), ("1008_L6765", "Binders (V)", "•Death Star II (V)"),
                                 ("1007_L5409", "Dantooine Base Operations (V)", "More Dangerous Than You Realize (V)"),
                                 ("1005_L6015", "We’ll Handle This (V)", "Duel Of The Fates (V)")):
            c = card(gid)
            self.assertEqual((c["caption"], c["back"]["caption"]), (front, back))

    def test_no_episode_1_disc_on_republic_at_war(self):
        self.assertNotIn("episode1", spec("1009_L5858").get("ring_icons") or [])


if __name__ == "__main__":
    unittest.main()
