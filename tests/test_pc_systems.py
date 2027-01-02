"""The margins of the Players Committee's systems (pc_systems.py, gempdata/pc_systems.json)."""
import json, re, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "webapp")]
import adapter, build_vs, pc_systems, render, server

DATA = {k: v for k, v in json.loads((REPO / "gempdata/pc_systems.json").read_text(encoding="utf-8")).items() if k[0] != "_"}


def card(gid, **more):
    return dict(adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None), build_vs), **more)


class PcSystems(unittest.TestCase):
    def test_every_system_of_the_virtual_sets_is_recorded(self):
        have = {k for k, c in server.CARDS.items() if re.match(r"2\d\d_", k) and (c["front"].get("subType") or "") == "System"}
        self.assertEqual(have, set(DATA))

    def test_name_and_marks(self):
        for gid, v in DATA.items():
            c = card(gid); got = {l["preset"]: l["text"] for l in c.get("labels") or []}
            self.assertEqual((got.get("bottom-left"), got.get("ai"), c.get("errata_mark")), (v["name"], v.get("ai_mark"), v.get("errata_mark")), gid)

    def test_the_line_once(self):
        h = render.build_html(card("203_31", art_scan=True))   # Coruscant (V), Dark: Lucasfilm left, Decipher right in the Dark seat, no slash between
        self.assertEqual((h.count("LUCASFILM LTD"), h.count("DECIPHER INC")), (1, 1)); self.assertNotIn("INC. / ", h)
        self.assertLess(h.index("2001 LUCASFILM"), h.index("2001 DECIPHER"))
        mustafar = render.build_html(card("210_39", art_scan=True))   # the picture itself has line and credit
        self.assertNotIn("ARTWORK NEITHER", mustafar); self.assertNotIn("Image courtesy", mustafar)
        self.assertIn("ARTWORK NEITHER", render.build_html(card("210_39")))   # another picture: we set them

    def test_discs_only_where_printed(self):
        uri = lambda p: Path(p).name
        self.assertEqual(pc_systems.discs(card("203_31"), uri), "")   # no Coruscant sphere on it
        self.assertIn("ep1.png", pc_systems.discs(card("210_39"), uri)); self.assertIn("set-se-pc", pc_systems.discs(card("223_8"), uri))
        self.assertIn("separatist", pc_systems.discs(card("227_9"), uri))

    def test_coloured_lightsabers(self):
        from PIL import Image
        im = Image.new("RGBA", (1632, 2220), (0, 0, 0, 0)); pc_systems.sabers(card("203_31"), im)   # Dark 2, Light none
        r, g, b, a = im.crop((1130, 380, 1390, 460)).resize((1, 1)).getpixel((0, 0)); self.assertGreater(r, g + 30)
        self.assertEqual(im.crop((250, 1752, 500, 1830)).getextrema()[:3], ((0, 0),) * 3)

    def test_dark_admirals_orders_have_their_own_header(self):
        self.assertNotEqual(render.TEMPLATES["ds-admirals-order"]["frame"], render.TEMPLATES["ls-admirals-order"]["frame"])
        self.assertEqual(render.TEMPLATES["ls-mission"]["destiny"], (1330, 204, 111, 110))


if __name__ == "__main__":
    unittest.main()
