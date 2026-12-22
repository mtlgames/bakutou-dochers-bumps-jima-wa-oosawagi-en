# Text: there are no strings

**verified**: no text in this game is stored as character codes, so there is no table file, no script pointer table and
no control code. Every sentence is a picture, in one of two forms:

1. **Page**: a deduplicated 2bpp tile sheet plus a BG3 tilemap, both LZSS blocks. How proven: in the attract mode the
   writer of the BG3 map (`$7E:E800`) is a plain block copy (`$82:AF6D` MVN from `$7E:EA80`), and composing sheet + map
   offline (`tools/re/screens.py`) gives the exact in-game page.
2. **Sprite label**: 4bpp tiles in an LZSS block, placed by metasprites (`engine.md` §Sprites).

The full list of both is `graphics.md`.

## Pages

- Map words: tile = low 10 bits, so a sheet may hold up to 1,024 tiles; palette in bits 10-12.
- A page block holds one long map, 32 cells ($40 bytes) a row, 16-px lines (2 rows). Scenes copy a window of it into
  `$7E:E800` ($700 bytes, sent to VRAM each time bit 0 of `$000E` is set).
- Windows: what each scene copies out of its map. An English page must fit these rows, or the table and the copy length
  change with it. **verified** as code reads and against the shots; table values (T: `tests/test_extract.py`).

  | Pages | Window | Source offsets | Lands at |
  |---|---|---|---|
  | P1, P2 | 3 maps of 32 rows; the menu is the first, a warning scrolls to another | - | `$7E:E800`, whole |
  | P3 | 8 rows | `$82:AF88`: 0, $200 ... $E00 | `$7E:EA80` (row 10) |
  | P4 | 8 rows | `$82:B50E`: `$7F:F000` + $200 a character | `$7E:EC40` (row 17) |
  | P5, P6 | 32 rows, the whole map | - | `$7E:E800` |
  | P7 cheer lines | 2 rows (65 words) | `$82:D9A7`: 14 draws, so some lines are in it twice | `$7E:ED80` (row 22) |
  | P8, P9 | 9 rows, ▼ in the 8th | `$82:D9C7`: 0, $240, $480, $6C0 | `$82:D9CF`: row 0 or 16, in turn |
  | P10, P11 | 32 rows, scrolling | `$82:DCE1`: 0, $800 ... $3800 | VRAM, `$82:DCD1`: $7C00 / $7800 in turn |

  `$82:B526` is the profiles' palette table. The prologue ends at page 4 when the scroll reaches $190 (`$82:E4D8`).
- Code writes some tile numbers itself: the CREDITS digits on the continue screen (sheet `0BE21B`, tiles $20-$39). They
  keep their numbers (`pages.SHEETS`).
- `$82:C53C` recolours the picked title menu line: 10 cells from column 11, map offsets in the table `$82:C90F`. So a
  menu line has 80 px (x 88-167); wider needs that table and the count at `$82:C54E` changed.

## What this means for later phases

- Phase 3: rebuild with a recompressor; the identity test is unpack -> repack with no edits.
- Phase 4: `script/pages.json` (id = survey row + first map row in hex; `rows` = top row of each line; `[h]` = drawn in
  the highlight palette) and `script/labels.json` (`sprites` = metasprite index, tile/attribute base). Transcribed by eye
  from the renders (`tools/pages.py render`), checked by a blind second read. The roundtrip test is on tiles and maps.
- Phase 5: draw English offline in a proportional font, one sheet + map per scene, deduplicated by the build. No VWF
  code is needed in the game. The limits are the sheet's VRAM room and the page's line count, not bytes.
  How it is built: `tools/draw.py` (docstrings), boxes in `script/boxes.tsv`, code changes in `engine.md` §English build.
- `jp_left.py` and `textcover.py` cannot see any of this. The gates have to be image-based: every row of `graphics.md`
  English in a cold-boot shot. `tools/textseen.py` does it: it looks for each drawn line, pixel for pixel, in the frames
  of the QA tour, and must find none of them in the original's.

## HUD font

`$CF:201C` (2bpp, also at `$82:DE4F`): ASCII A-Z 0-9 plus ready-made words STAGE, CLEAR, PAUSE, HURRY UP, TIME, in English
already, and the plate アウト (tiles $8E-$95, 4 x 2: survey row B6). `$82:966B` draws a player's frame in the bar from the
health at +$3E of the player's task: from 201 green, 101 yellow, 1 red, below 1 the plate (map words at `$CF:19F8`,
`1A08`, `1A18`, `1A28`). **verified** (poked, warp `battle_out`)
