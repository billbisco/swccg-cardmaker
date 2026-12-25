"""Rev 107: the order of a virtual site's icon boxes, from the outside in, as its picture prints them.

    python3 -m unittest tests.test_site_icons
"""
import os, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, server   # noqa: E402


def icons(gid):
    return adapter.gemp_to_spec(server.CARDS[gid])["light_icons"]


class SiteIcons(unittest.TestCase):
    def test_rule(self):
        for gid, c in server.CARDS.items():
            if (c.get("front") or {}).get("type") != "Location" or gid in adapter.SITE_ICONS:
                continue
            li = icons(gid)
            for outer, inner in (("exterior", "interior"), ("mobile", "starship")):
                if outer in li and inner in li:
                    self.assertLess(li.index(outer), li.index(inner), gid)

    def test_printed(self):
        for gid, want in (("211_21", "scomp mobile starship exterior interior"), ("208_52", "scomp planet exterior interior"),
                          ("211_46", "planet exterior interior"), ("1003_L6272", "planet exterior interior"),
                          ("1003_L5512", "planet interior exterior"), ("208_23", "planet exterior interior"),
                          ("1005_L5385", "scomp starship mobile interior"), ("1009_L6531", "planet exterior"),
                          ("207_16", "scomp planet exterior"), ("1_291", "scomp planet exterior interior")):
            self.assertEqual(" ".join(icons(gid)), want, gid)

    def test_exceptions_are_cards(self):
        self.assertEqual([g for g in adapter.SITE_ICONS if g not in server.CARDS], [])


if __name__ == "__main__":
    unittest.main()
