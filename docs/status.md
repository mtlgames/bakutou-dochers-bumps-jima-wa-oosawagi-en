# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (not started). Phase 2 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels. 26 Japanese elements surveyed with their blocks (`docs/re/graphics.md`), all now seen in the emulator.
  `tools/debug/warp.lua` reaches 80 named scenes from a cold boot (`tools/debug/scenes.tsv`), every page, line and label
  of the survey among them; that also stands in for a string viewer. `WIN=1` played the whole story to おしまい. No
  saves in this game (passwords only), so no `--sav-cases`.
- **Next (phase 3):** an LZSS packer for `tools/lzss.py`. Rebuilt ROM must equal the original with no edits: keep a
  block's original bytes when its unpacked data is unchanged, and test pack -> unpack on all 227 blocks. New or grown
  blocks go to banks $D0-$DF (plan in `engine.md`, "Header and free space").
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo. The purple title
  (second power-on code) changes nothing else that was found.
- **Waiting on the user:** nothing.
