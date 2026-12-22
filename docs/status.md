# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (not started). Phase 7 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels (`docs/re/graphics.md`, 26 rows).
  `tools/debug/warp.lua` reaches 80 named scenes from a cold boot (`tools/debug/scenes.tsv`); that also stands in for a
  string viewer. No saves in this game (passwords only), so no `--sav-cases`.
  Engine and marker build: font Jersey 10 (`docs/fonts.md`), drawing in `tools/draw.py`, boxes in `script/boxes.tsv`.
  Phase 6: all 115 strings are English in `script/pages.json` and `script/labels.json`, already drawn by `build.py`.
  Big letters, title ribbon, star table heading, password plate, podium cloth and the continue box's glass are redrawn
  (`draw.REDRAWN`, `draw.picture`). Kept Japanese: the logo lettering and its wallpaper (D9, `script/keep_jp.txt`).
  Reviewed by antigravity:gemini-4-neon-high: batch review, story pass, art and page sheets; every finding fixed or
  checked against the original's own layout. The phase review's findings are fixed too (2026-12-22): no trace of the
  old line on the title ribbon (tested), the title warnings below the ribbon's tails, a fresh story verdict.
  Phase 7: the build logs every write; `tests/test_writes.py` checks the English and marker builds with
  `tools/romdiff.py` (nothing outside the allowed ranges, no unlogged or doubled write, every pointer on its block, no
  other code naming a moved block, nothing jumping into the hook). `tests/test_draw.py` now reads back both builds too.
- **Next (phase 8):** write `docs/polish.md`'s open line (`P7-0E`) into the script or waive it first: a text change needs a
  new story review. Then: all 80 scenes of the English build were shot and looked at in phase 6 (`work/qa/en/`; originals in
  `work/qa/jp/`), and the unwarped attract loop; the formal gate (manifest, chunks, verdicts) is not set up. The story
  mode has not been played through on the English build.
- **Text edits:** `tools/batches.py fix FILE` (id<TAB>English, `\n` as two characters), then `lint` and `build.py`; a
  changed string needs a new story review (`chapters`, `qa_gate.py init`, `review_agent.py` on the prompt built like
  `work/review/story3.prompt.md`, then `qa_gate.py verdict REPORT.md work/qa/story/verdicts/01_whole_game.tsv
  --polish docs/polish.md`; never write the verdict by hand).
  Highlighted words start on an 8-px cell, so keep punctuation inside `[h]...[/h]`.
- **Watch for:** password messages (S5) and the marked stage on the map blink, so a shot may miss them. The phase 2 check
  overwrites `work/states/` with shots of the English build.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo. The purple title
  (second power-on code) changes nothing else that was found. Credits aliases read from kana alone: Fukafuka (ふか々),
  Suishitai Noguchi, Genki na Ko, Beat Maniac.
- **Waiting on the user:** nothing.
