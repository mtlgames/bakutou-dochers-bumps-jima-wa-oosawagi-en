# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Phase 4 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels (`docs/re/graphics.md`, 26 rows).
  `tools/debug/warp.lua` reaches 80 named scenes from a cold boot (`tools/debug/scenes.tsv`); that also stands in for a
  string viewer. No saves in this game (passwords only), so no `--sav-cases`.
  `build.py` repacks all 227 blocks byte-identical; `build.rebuild(rom, {block: new data})` moves edited blocks to
  $D0-$DF with their pointers.
  `script/pages.json` (BG pages, by map row) and `script/labels.json` (sprite labels by metasprite, BG art) hold every
  Japanese line; tests prove that no drawn page row is missing. `tools/pages.py`: `compose` (sheet + map -> cells) and
  `pack` (cells of all pages on a sheet -> sheet + maps, reserved tiles kept).
- **Next (phase 5):** pick the font (open licence, with outline, in the page art's 3 colours; `docs/fonts.md`), draw page
  lines offline into cells, `pages.pack` them, pass them to `build.rebuild`; marker build with every id; then
  `docs/boxes.tsv`: lines per window from the table in `docs/re/text.md`, widths measured in shots.
- **Watch for:** `rebuild` changes a block's pointer only. A tile sheet that grows also needs the DMA size immediate at
  its load site changed (`tools/re/loads.py` lists them), and must not reach the next thing in VRAM. English sprite
  labels need new metasprites in bank $C0 (`docs/re/engine.md` §Sprites). The names S3-1 to S3-8 share one metasprite
  (3F8), the stages S2-3 to S2-8 another (3F7): only the tile base differs, so each has 4 x 2 tiles.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo. The purple title
  (second power-on code) changes nothing else that was found.
- **Waiting on the user:** nothing.
