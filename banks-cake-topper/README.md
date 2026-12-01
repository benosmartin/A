# BANKS TURNS 4 – green fist cake topper (laser cut)

![all options](output/overview.png)

## Options (`output/<option>/`)
| Option | Pieces | Fist piece (with stakes) | Wording piece (with stakes) | Detail lines | Border |
|---|---|---|---|---|---|
| `small_4in` | fist + wording | 2.1 × 4.0 in (54 × 102 mm) | 2.4 × 3.8 in (61 × 97 mm) | 1.3 mm | 3.0 mm |
| `standard_6in` | fist + wording | 3.1 × 6.0 in (80 × 152 mm) | 3.6 × 5.7 in (91 × 146 mm) | 1.6 mm | 4.0 mm |
| `large_8in` | fist + wording | 4.5 × 8.0 in (115 × 203 mm) | 5.2 × 7.6 in (131 × 193 mm) | 1.8 mm | 4.5 mm |
| `combined` | one piece | 8.4 × 7.4 in (212 × 189 mm), fist and wording on one backing | | 1.8 mm | 4.5 mm |

Each folder has:
- `banks_<option>_BLACK_backing.eps`: cut from 3 mm black acrylic (includes stakes)
- `banks_<option>_GREEN_top.eps`: cut from 2–3 mm green acrylic
- SVG copies of both (real-world mm size) and `preview.png` (assembled look)

All paths are red (RGB 255,0,0) hairline vector cuts at 1:1 scale. No engraving.
Detail-line widths and borders are set in mm per size, so the small version stays cuttable.

## Assembly
The green layer comes out as separate pieces: the black detail lines are gaps between
them. Glue each green piece onto its black backing using `preview.png` as a guide
(acrylic cement, or clear epoxy / super glue), keeping the black border even.

## Rebuilding
`python3 build_topper.py` (needs `shapely` and `fonttools`) regenerates everything.
Sizes are in `SEPARATE` / `COMBINED`; the wording is in `text_letters()`.
The font is Luckiest Guy (Apache 2.0 licence).
