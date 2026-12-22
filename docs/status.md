# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started; most of it exists). Phase 1 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels. 26 Japanese elements surveyed with their blocks (`docs/re/graphics.md`). Main-state variable `$7E0001` warps
  to any scene (`docs/re/engine.md`), proven with `tools/debug/state.lua` from a title savestate.
- **Next (phase 2):** turn `state.lua` into `tools/debug/warp.lua` + `scenes.tsv` for a cold boot, one scene per row of
  `graphics.md` (each character's profile, each stage clear line, special endings P8/P9, title warnings P2, multitap
  warning S4, スペース stage, PLAYER 1-4/COM). Poke the guessed variables in `engine.md` to reach them. The "string viewer"
  equals stepping each scene's page index. There are no saves (passwords only), so no `--sav-cases`.
- **Check while there:** dark kana tiles in S3, the flag letters in S10, exact wording of S2 and S4.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo.
- **Waiting on the user:** nothing.
