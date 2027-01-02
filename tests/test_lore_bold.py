"""Rev 110: the words a lore sets bold, the small discs, and the frames of weapons, devices, starships and vehicles.

    python3 -m unittest tests.test_lore_bold -v
"""
import json, os, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CARDMAKER_OUT", tempfile.mkdtemp()); os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
sys.path[:0] = [str(ROOT), str(ROOT / "webapp")]
import adapter, build_vs, render, server   # noqa: E402


def card(gid):
    return adapter.spec_to_card(dict(adapter.gemp_to_spec(server.CARDS[gid]), _art=None), build_vs)


def bold(gid):
    return re.findall(r"\*([^*]+)\*", card(gid)["lore"])


class LoreBold(unittest.TestCase):
    def test_players_committee(self):
        for g, want in {"205_13": ["gangster", "leader", "pirate"], "215_23": ["Enclosed"], "200_42": ["Dejarik"], "207_12": ["hologram"], "211_60": [],
                        "202_1": ["spy", "leader"], "210_13": ["leader"], "224_16": ["Smuggler", "gambler"], "222_15": ["Thieves", "Spies"], "222_19": []}.items():
            with self.subTest(g): self.assertEqual(bold(g), want)

    def test_decipher(self):
        for g, want in {"10_41": [], "7_195": ["Smugglers", "scouts"], "1_8": [], "1_53": ["Dejarik"], "9_49": ["Hologram"], "3_67": ["Enclosed"], "2_95": [],
                        "6_43": ["spy"], "9_12": ["leaders"], "1_12": [], "12_107": ["Information broker"]}.items():
            with self.subTest(g): self.assertEqual(bold(g), want)

    def test_remasters_keep_their_own(self):
        c = build_vs.convert({"title": "X", "side": "Dark", "slip_type": "Character", "affiliation": "Alien", "lore": "Noghri assassin.", "game_text": "X", "number": "1"}, 1)
        self.assertEqual(c["lore"], "Noghri *assassin*."); self.assertNotIn("LoreBold", render.build_html(c).split("<script")[0])

    def test_lists_name_real_cards(self):
        for f in ("lore_bold", "pc_discs"):
            for g, e in json.loads((ROOT / f"gempdata/{f}.json").read_text(encoding="utf-8")).items():
                if g == "_doc": continue
                self.assertIn(g, server.CARDS)
                for w in e.get("more", []) + e.get("less", []): self.assertIn(w, card(g)["lore"], g)


class Discs(unittest.TestCase):
    def test_as_printed(self):
        self.assertEqual(card("216_31")["ring_icons"], ["episode1"])                       # Jedi Holocron
        self.assertTrue(card("200_92")["expansion_icon"]); self.assertFalse(card("223_2")["expansion_icon"])   # Ysanne Isard, Wuher
        self.assertFalse(card("210_3").get("ring_icons"))                                   # Anakin's Lightsaber


class LowFrames(unittest.TestCase):
    KINDS = [f"{s}-{k}" for s in ("ls", "ds") for k in ("weapon", "device", "vehicle", "starship-starfighter")]

    def test_own_frames(self):
        for k in self.KINDS:
            for w in ("pc", "print"):
                self.assertTrue((render.ASSETS / render.OWN_PLACES[(w, k)]["frame"][0]).exists(), k)

    def test_second_number_follows_its_word(self):
        armor, man = render.build_html(card("203_20")), render.build_html(card("204_34"))
        a = render.OWN_PLACES[("pc", "ls-starship-starfighter")]["stat_adj"]
        move = render.STAT_MOVE[(False, "ls", "starship")][3]
        for h, k in ((armor, "v2:ARMOR"), (man, "v2")):
            self.assertIn('data-va="%g 1 ' % (a[k][0] + move), h)

    def test_light_prints_indent_the_lore(self):
        # rev 108 had taken the indent from every Light card whose template says "lore_indent": 0; only a two-disc character has none
        self.assertIn("text-indent:0.00px", render.build_html(card("9_109")))
        for g in ("1_146", "3_67", "1_152", "4_14", "7_104", "3_39", "13_3"):
            m = re.search(r'class="lore[^>]*text-indent:([\d.]+)px', render.build_html(card(g)))
            self.assertGreater(float(m.group(1)), 60, g)


if __name__ == "__main__":
    unittest.main()
