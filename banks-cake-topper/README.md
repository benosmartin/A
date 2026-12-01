# BANKS TURNS 4 – green fist cake topper (laser cut)

![preview](output/preview.png)

## Files (`output/`)
| File | Cut from | Contents |
|---|---|---|
| `banks_topper_BLACK_backing.eps` | 3 mm black acrylic | Fist backing + text backing, stakes included |
| `banks_topper_GREEN_top.eps` | 3 mm green acrylic (or 2 mm) | Fist pieces (12) + letters (6) |
| `*.svg` | – | Same cut paths as SVG, real-world mm size |
| `preview.png` | – | Assembled look |

All paths are red (RGB 255,0,0) hairline vector cuts at 1:1 scale. No engraving.

## Sizes
- Fist: 120 × 203 mm (4.7 × 8.0 in) including two 6 mm stakes
- Text: 137 × 191 mm (5.4 × 7.5 in) including two 6 mm stakes

## Assembly
The green layer comes out as separate pieces: the black detail lines are 1.8 mm gaps
between them. Glue each green piece onto its black backing using the preview as a
guide (acrylic cement, or clear epoxy / super glue), keeping the 4.5 mm black border even.

## Rebuilding
`python3 build_topper.py` (needs `shapely` and `fonttools`) regenerates everything.
Change the text in `build_text()`. The font is Luckiest Guy (Apache 2.0 licence).
