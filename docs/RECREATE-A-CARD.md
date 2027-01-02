# How to recreate a published card version

The card maker can rebuild any printed Star Wars CCG card — Decipher (1995–2001), Reflections Gold, the Players
Committee's Original Virtual Sets (2002–2008), the Virtual Legacy blocks (2009–2014, "Virtual Block 1–9" and the
Virtual Block shields) and the modern Virtual Sets 0–27 — and then show it with any published text. Everything but
what you change stays as printed: frame, art, title, lore, icons, set mark, slip number, copyright line and the
Players Committee's labels (original-title strip, errata mark, AI stamp, "Original concept by …").

Editor: <https://swccg.com/cardmaker/> · API: `https://swccg.com/cardmaker/api` (no key needed).

## In the browser

1. **Find the card.** Type part of its title in *Start from an existing card*, or use **Browse** (set → side → type).
   Each printing is its own entry: the Decipher card, the Original Virtual Set card (`11NN_…`, "Virtual Set N
   (Original)") and the Virtual Legacy card (`10NN_L…`, "Virtual Block N"). Pick the printing you want to recreate.
   You can also open a card by its GEMP id in the address bar: `https://swccg.com/cardmaker/#card=1210_124`
   (Virtual Legacy cards also open by their 22xx version-card id or `pc-legacy:<PC id>`).
2. **Pick the version (Virtual Legacy).** Under the search box, *Published version* lists every recorded text of the
   card in order (Original, then PC-E1, PC-E2 … as the wiki and GEMP number them, card-list rewordings included), with
   its date and the GEMP card that carries it (the current 12xx card for the latest; 22xx version cards such as
   `2261_10` for an original and `2261_1010` for a middle version). Choosing one puts that text on the card. Texts that
   differ only in capitals or punctuation are not listed (Bill has not ruled on them); the note under the picker names them. A version marked "icons to add" was read from the printed sheet without
   its inline icons: put them back in the game text (see the token table under the form).
3. **Change what differs.** Game text, title, lore, destiny, stats, card number, errata mark and copyright line are all
   form fields. Icons are typed as codes (`{alter}`, `{set:hoth}`, `▼`, `{pilot:2}`, `*bold*`, `_italic_`), never as words.
4. **Check against the printed card** (the PC image or the release-sheet slip): everything except the text you changed
   should match. Lore and game text are re-typeset, so line breaks may differ; words may not.
5. **Download** the PNG (745 × 1039, the Holotable / GEMP size, or print size) and **Export JSON** to keep the exact
   recipe.

## For scripts and AIs (API)

```
GET  /api/search?q=faithful service              -> the printings and their ids
GET  /api/card/1001_L5521                        -> editable spec + "versions" (Virtual Legacy) + art source
GET  /api/card/1210_124?version=PC-E1            -> the same card with that version's text (id, code, "original" or GEMP id)
GET  /api/card/2261_1010                         -> a 22xx version card opens with its own version's text
POST /api/render {"spec": {...}, "size": "holotable", "format": "png"}   -> the image
```

Change any field of `spec` before rendering (`game_text`, `title`, `lore`, `destiny`, `stats`, `number`,
`labels` …). A `warning` in the card response means the version text lost its icons: fix `game_text` first.
Opened by the GEMP id alone (no `?version`), such a version keeps the card's own text and says so in `note`; its
recorded stats still apply. A version can change only stats (`stats`, e.g. Jedi Survivor (V) PC-E1: destiny 1 → 3);
the API puts them on the card (rev 73).
`version_notes` lists held texts (capitals / punctuation only, waiting on Bill): shown, not selectable. In version
texts the record's `[S]` / `[T]` are the slips' ▲ / ▼ (take into hand / deploy from Reserve Deck); Immune to Sense is
always written out there.
The helper `legacy_version_image.py` in billbisco/ai-team-skills (`shared/swccg-cardmaker/`) does the whole round trip
and checks the art against the printed card:

```
python3 legacy_version_image.py --card 1210_124 --version PC-E1 --out VB1-123-Faithful_Service-PC-E1-cardmaker.png
```

## Frames with another paint mixed in

A green weapon with red down its right side is not a fault of the print. Where a Players Committee slip turned a card into another type, its
frame runs into the paint of the card underneath (Elegant Lightsaber lies on a red Interrupt). Published cards open with it. For a card of your own:

- **Editor:** *Paint mixed in from another card* (which paint) and *Where* (which shape), below the card type. Light Defensive Shields also have
  *Shield paint*: teal, or the blue of Virtual Sets 13 to 16.
- **API:** `"paint_mix": "red:blade"` in the spec (paint, colon, shape; the shape may be left out; a third word, `"red:blade:interrupt"`, gives the margin the scratches of the card underneath), `"shield_paint": "blue"`.
  `GET /api/options` lists every paint and shape of each side under `paint_mix`.
- **Scratches:** some slips of Virtual Sets 14 to 17 have the scratches of a sister frame, an Effect those of the Interrupt for example. Editor: *Scratches
  of the frame* (Light cards); API: `"frame_wear": "interrupt"`, or `"interrupt:foot"` for the lower half only.
- **Tone of the frame:** the Dark characters of Virtual Sets 1 to 12 are purple-grey on their slips. Editor: *Tone of the frame* (Dark characters);
  API: `"frame_tone": "purple-grey"`. An Epic Event printed over a Jedi Test is olive, purple below: `"frame_tone": "purple-foot"` (Light Epic Events).
- **Yellow margin line** of the first slips of Virtual Set 11: *Strip colour*, or `"caption_color": "#f5d04a"`.
- **First slips, 2002 to 2005:** the Light slips of Virtual Sets 5 to 11 have a deep red, dark green, blue or grey-green scratched frame. Editor: *Frame of the slip*; API:
  `"slip_frame": "first"`. The first printings themselves open by their GEMP id: `GET /api/card/1105_6o` (o = original, o1 = corrected once). `"number_set": "5"` prints the
  set in a disc before the number, `{pdisc:3}` in the text is the round yellow P of those slips.
- **Mission panel of Virtual Block 7:** *Frame of the slip* on a Light Mission; API: `"slip_frame": "mission"`.
- **Dark shields of April 2013:** *Shield frame*, "Virtual fade of 2013"; API: `"shield_style": "fade-2013"`. The twelve shields open as `1200_19` to `1200_30`.
- To find the variation of a slip: which paint stands at the right edge beside the picture, and how far does it reach? `paint_mix.py` names a slip for
  every shape. Add a card's choice to `gempdata/paint_mix.json` (Virtual Blocks) or `cards/vsN/NN.json` (Original Virtual Sets).

## Decipher's text-only errata (Decipher Errata versions)

Decipher published some errata only as text (Glossary Version 2.0, November 1998; Glossary Supplement, 29 January
2002). For those cards the API builds the black-bordered card with Decipher's words, marked "swccg.com 2026" at the end
of the legal line (Bill 2026-11-22, swccg-guild/work#1306):

```
GET /api/card/2_136?version=decipher-errata      -> Ng'ok with Decipher's 1998 errata ("DE" also works)
POST /api/render {"spec": <that spec>, "size": "holotable", "format": "png"}
```

The words are in `gempdata/decipher_errata.json` (one entry per card, with the wiki page and Glossary entry it was
checked against). The card's `versions` lists the version when the card has one.

## Where the pieces come from (Virtual Legacy)

- **Art:** the Decipher card the slip was printed on, from the art library (`gempdata/legacy_art.json`, found by
  template-matching every library crop into the PC's card image). Cards with new art (AI printings, Clone Wars cards)
  use their own PC image, mapped by the frame.
- **Copyright line:** that Decipher card's line (its year), or the PC's "Artwork not affiliated…" disclaimer where the
  card prints it.
- **Slip number, original-title strip, errata mark, credits:** `gempdata/card_labels.json` (read off the PC images).
- **Versions:** `gempdata/legacy_versions.json`, built from the version record (legacy-versions-v4.json) and the
  22xx version classes in billbisco/swccg-gemp by `tools/legacy/build_versions.py` (rerun it when either changes).

Rules behind all of this: `STANDARD.md` (rev 71-72 for Virtual Legacy).

## Japanese printings (Takara 1997–98)

STANDARD rev 77 (`lang_ja.py`, swccg-guild/work#283). Open the English card (e.g. Darth Vader, `1_168`), then:

1. **Printing language → Japanese.** The frame, art, destiny, icons and deploy / forfeit stay; the title takes `＊` for
   `•`, the stats print as one strip (戦闘力６　能力値６　ダーク・ジェダイ — English labels are translated where Takara's
   word is known, or type the Japanese label), banners and the copyright line (© 1997 / 1998) change.
2. **Type the Japanese title, lore and game text** as printed (the wiki's Japanese card pages carry most of them, e.g.
   [Darth Vader (Japanese)](https://wiki.swccg.com/wiki/Darth_Vader_(Japanese))). `{u:語}` underlines a term.
3. **Line breaks as printed** (optional): tick it and type each printed line on its own line in lore and game text.
   Takara broke lines by hand and varied the leading; with the printed breaks every line is justified as on the card
   and a line-end 。 hangs past the measure as printed.
4. Compare with the Japanese scan. For scripts: `tools/japanese/compare_ja.py` renders the samples in
   `tools/japanese/samples/` beside their wiki scans.

API: the same spec with `"language": "ja"`, optional `"lore_lines": [...]`, `"text_breaks": [...]`,
`"printed_breaks": true`. Not yet: Takara's art shows ~4 % more picture than the English crop (upload the Japanese scan
as art if it matters); types other than characters use the same text layer but are not measured yet.

