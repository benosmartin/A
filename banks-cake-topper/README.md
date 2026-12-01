# BANKS TURNS 4 – green fist cake topper (laser cut)

![all options](output/overview.png)

## Options (`output/<option>/`)
| Option | Pieces | Fist piece (with stakes) | Wording piece (with stakes) |
|---|---|---|---|
| `small_4in` | fist + wording | 2.0 × 4.0 in (51 × 102 mm) | 2.6 × 4.1 in (67 × 103 mm) |
| `standard_6in` | fist + wording | 3.0 × 6.0 in (76 × 152 mm) | 3.9 × 6.0 in (99 × 154 mm) |
| `large_8in` | fist + wording | 4.3 × 8.0 in (110 × 203 mm) | 5.5 × 8.0 in (140 × 202 mm) |
| `combined` | one piece | 8.7 × 8.0 in (220 × 202 mm), fist and wording on one backing | |

The fist is traced from the original artwork in `source/fist_artwork.png` (`trace_fist.py`):
the black backing follows the artwork's outline and border, and the green layer follows its
green areas, so the drawn lines become gaps that show the black through.

Each folder has:
- `banks_<option>_BLACK_backing.eps`: cut from 3 mm black acrylic (includes stakes)
- `banks_<option>_GREEN_top.eps`: cut from 2–3 mm green acrylic
- SVG copies of both (real-world mm size) and `preview.png` (assembled look)

All paths are red (RGB 255,0,0) hairline vector cuts at 1:1 scale. No engraving.
On the small and standard sizes the fist's lines are widened slightly (0.15 / 0.05 mm per side) so they stay cuttable.

## Assembly
The green fist is two pieces: the main hand and one small enclosed piece. Each letter and
the 4 are separate. Glue the green onto its black backing using `preview.png` as a guide
(acrylic cement, or clear epoxy / super glue).

## Rebuilding
`python3 build_topper.py` (needs `shapely`, `fonttools`, `opencv-python-headless`, `pillow`) regenerates everything.
Sizes are in `SEPARATE` / `COMBINED`; the wording is in `text_letters()`.
The font is Luckiest Guy (Apache 2.0 licence).
