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
- Window tables found: attract `$82:AF88` (word offsets, 8 pages of $200 bytes); profiles `$82:B4FE`, `$82:B50E` (per
  character, source of the $200-byte text window) and `$82:B526` (palette). **verified** as code reads; the values are
  still to be dumped in phase 4.
- Reveal effect: some scenes only change palette bits row by row (`$82:C53C` recolours the picked menu line; its row
  table is `$82:C90F`), so a moved menu line needs that table changed too.

## What this means for later phases

- Phase 3: rebuild with a recompressor; the identity test is unpack -> repack with no edits.
- Phase 4: "extract" = one record per page line or label (id = block offset + row), transcribed by eye from the composed
  renders, then checked by a second read. The roundtrip test is on tiles and maps, not characters.
- Phase 5: draw English offline in a proportional font, one sheet + map per scene, deduplicated by the build. No VWF
  code is needed in the game. The limits are the sheet's VRAM room and the page's line count, not bytes.
- `jp_left.py` and `textcover.py` cannot see any of this. The gates have to be image-based: every row of `graphics.md`
  English in a cold-boot shot.

## HUD font

`$CF:201C` (2bpp, also at `$82:DE4F`): ASCII A-Z 0-9 plus ready-made words STAGE, CLEAR, PAUSE, HURRY UP, TIME. All English
already. **verified** (rendered)
