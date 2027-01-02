# Sources of Holotable Title 2
- `outlines.json`, `spacing.json`, `build.py`: the drawings, side bearings and kerning, and the script that makes the font (`python3 build.py ../HolotableTitle-Regular.otf`, needs fonttools).
- `measure/`: how the drawings were made, in this order. They read pictures of printed cards from a working folder (paths inside the scripts) and are kept as a record.
  `talign.py` finds every letter of the printed titles; `tavg.py` averages each character over its printings; `digs.py` the same for the digits of the deploy, forfeit
  and destiny places; `tcomb.py` joins the averages; `tdraw.py` turns them into clean outlines; `tspace.py` fits the spacing. `titles.py`, `nums.py` (with `cmpc.py`, `glyph.py`) lay our pictures over the printed ones.
