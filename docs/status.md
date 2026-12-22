# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Phase 3 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels. 26 Japanese elements surveyed with their blocks (`docs/re/graphics.md`), all seen in the emulator.
  `tools/debug/warp.lua` reaches 80 named scenes from a cold boot (`tools/debug/scenes.tsv`); that also stands in for a
  string viewer. No saves in this game (passwords only), so no `--sav-cases`.
  `build.py` repacks all 227 blocks byte-identical (`lzss.compress`); `build.rebuild(rom, {block: new data})` moves
  edited blocks to $D0-$DF with their pointers. Checked in the emulator by moving all 117 movable blocks: 80 scenes
  pixel-identical.
- **Next (phase 4):** extract = one record per page line or sprite label (id = block offset + row), Japanese transcribed
  from the composed renders (`tools/re/screens.py`) and checked by a second read; roundtrip test on tiles and maps, not
  characters; dump the page window tables (`docs/re/text.md`, "What this means for later phases").
- **Watch for:** `rebuild` changes a block's pointer only. A tile sheet that grows also needs the DMA size immediate at
  its load site changed (`tools/re/loads.py` lists them), phase 5.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo. The purple title
  (second power-on code) changes nothing else that was found.
- **Waiting on the user:** nothing.
