# Holotable Text: sources

    pip install fonttools
    python3 build.py           # writes every font file of this folder's parent (byte-identical rebuild)

| File | What it is |
|---|---|
| `letters.txt`, `letters_ext.txt` | our drawing of every character as a short list of points: corners, curves with level or upright ends; the numbers are first guesses |
| `Regular.json`, `Light.json`, `Bold.json`, `Stat.json` | the same drawings fitted to the print: outlines (cubic curves, 1000 units to the em), widths, side bearings, kerning |
| `build.py` | puts them into the fonts, sets the accents, fills characters that the cards never use from Barlow Condensed |
| `from-barlow.json` | written by `build.py`: the characters of each face that are still Barlow's |
| `build_stat.py` | the digits of the stat boxes |
| `build_pc.py`, `pc_widths.json` | Holotable Text PC: the same outlines on the Players Committee's width table, used for Virtual Legacy |
| `targets.json`, `classes.json`, `barlow.py` | line metrics; version 1's narrowing of Barlow Condensed, which the rest characters keep |
| `BarlowCondensed-*.ttf`, `Barlow-OFL.txt` | Barlow Condensed (SIL OFL 1.1, The Barlow Project Authors) |
| `measure/` | how the print was measured: find the known lines in the scans (`locate.py`), take them apart into letters (`align.py`, `bold.py`), average (`avg.py`, `mix.py`), fit the drawings (`draw.py`, `fitall_n.py`), spacing (`adv.py`, `sb.py`, `outl*.py`), stem widths (`stems.py`) |

The scans themselves are on the wiki (files ending in `-hires`) and not in this repository. See `../FONTLOG.txt` for the method and the numbers.
