"""Draws assets/icons/disc-new-republic.png: the New Republic type disc of the 2009-14 Virtual Block characters (Anakin
Solo, General Bel Iblis, Jaina Solo) and the icon in We'll Handle This (V)'s errata text. Traced by hand from the three
release-sheet slips (the disc is 69 px wide there): black disc, thin olive-gold rim, 15 white stars, red starbird.
Usage: python3 tools/make_new_republic_disc.py [out.png]"""
import math
import pathlib
import sys
import tempfile

from playwright.sync_api import sync_playwright

SIZE = 144
STARS = "".join(f'<circle cx="{113.5 * math.sin(math.radians(24 * i)):.1f}" cy="{113.5 * math.cos(math.radians(24 * i)):.1f}" r="9.2" fill="url(#s)"/>'
                for i in range(15))
BIRD = ("M 60 -72 C 96 -44 104 10 74 50 C 40 96 -40 96 -74 50 C -104 10 -98 -44 -66 -70 "      # outer edge, right tip to left tip
        "C -70 -52 -76 -34 -72 -16 C -68 6 -54 16 -40 16 C -20 16 -9 -4 -9 -28 "              # left opening
        "C -9 -42 -18 -54 -34 -60 C -22 -62 -16 -66 -15 -73 C -14 -82 -8 -90 0 -97 "            # finial, left half
        "C 8 -90 14 -82 15 -73 C 16 -66 22 -62 34 -60 C 18 -54 9 -42 9 -28 "                    # finial, right half
        "C 9 -4 20 16 40 16 C 54 16 68 6 72 -16 C 76 -34 70 -56 60 -72 Z")                      # right opening
SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="-141 -141 282 282">
<defs><radialGradient id="s"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#eee"/><stop offset="1" stop-color="#999"/></radialGradient>
<linearGradient id="r" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#c03038"/><stop offset=".5" stop-color="#cf2a2c"/>
<stop offset=".62" stop-color="#a23a36"/><stop offset=".74" stop-color="#cf2a2c"/><stop offset="1" stop-color="#d8262a"/></linearGradient></defs>
<circle r="137.5" fill="#000" stroke="#6f6a24" stroke-width="6"/>{STARS}<path d="{BIRD}" fill="url(#r)"/></svg>'''


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parents[1] / "assets/icons/disc-new-republic.png")
    with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
        page = pathlib.Path(d) / "d.html"
        page.write_text(f'<body style="margin:0;background:transparent">{SVG}', encoding="utf-8")
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": SIZE, "height": SIZE})
        pg.goto(page.as_uri())
        pg.screenshot(path=out, omit_background=True)
        b.close()


if __name__ == "__main__":
    main()
