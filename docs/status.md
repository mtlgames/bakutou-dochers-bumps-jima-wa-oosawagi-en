# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (not started). Phase 8 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels (`docs/re/graphics.md`, 26 rows).
  `tools/debug/warp.lua` reaches 81 named scenes from a cold boot (`tools/debug/scenes.tsv`); that also stands in for a
  string viewer. No saves in this game (passwords only), so no `--sav-cases` and no stress saves: `stars_full` (every
  counter at its most) and the credits counted down in the lose flow stand in.
  Font Jersey 10 (`docs/fonts.md`), drawing in `tools/draw.py`, boxes in `script/boxes.tsv`. All 116 strings are English,
  drawn by `build.py`. Kept Japanese: the logo lettering and its wallpaper (D9, `script/keep_jp.txt`).
  Phase 7: the build logs every write; `tests/test_writes.py` checks both builds with `tools/romdiff.py`.
  Phase 8: `tools/tour.py` shoots all scenes and 8 unwarped flows (attract, story and second quest to the credits, lost
  battles to game over, versus, password, stage 6 with both special endings) on both ROMs. `tools/textseen.py` finds all
  185 drawn lines and labels whole in the frames, and none in the original's. 158 sheets reviewed as EN|JP pairs by
  claude:claude-opus-5-6:high: 145 passed by the reviewer, 13 flagged and then cleared at full size by the controller
  (`work/qa/verdicts/recheck_1.tsv` says how). Fixed: リーチ on the star table was missed by the survey (now "MATCH
  POINT"; the survey was then checked by metasprite, nothing else), password messages off-centre, the continue question
  on the edge of its glass, five lines reworded.
- **Next (phase 9):** copy `assets/release.py` to `tools/` and fit it: `jp_left.py` and `textcover.py` can't see pictures,
  so `tools/textseen.py` (and its `--selftest`) takes their place. Playtest by agents on the release candidate, the
  README, `qa_gate.py scope` empty, a verdict round with `--passes 2`. Set the version in the phase 9 check.
- **QA commands** (paths as below, or scoping stops working):
  - tour (detached, 5-10 min for all): `tools/tour.py en`, or only the scenes that `qa_gate.py scope work/qa/manifest.tsv`
    names after a rebuild. `tools/tour.py jp NAME` only for a new or changed scene. Then `tools/textseen.py`.
  - `tools/skill.py qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*.png" --build build/dochers_en.sfc
    --text-src "script/**" --export build/text.tsv --cover work/qa/cover --strings build/strings.tsv`
  - `... qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks` (empty the folder first), then
    `... vqa.py SPEC work/qa/chunks/chunk_*.txt --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary
    glossary.md --jp work/qa/tour_jp`, SPEC = the review agent.
- **Text edits:** `tools/batches.py fix FILE` (id<TAB>English, `\n` as two characters), then `lint` and `build.py`; a
  changed string needs a new story review: `batches.py chapters`, `tools/story_prompt.py`, `review_agent.py` on that prompt,
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then `qa_gate.py verdict REPORT.md
  work/qa/story/verdicts/01_whole_game.tsv --polish docs/polish.md`; never write that verdict by hand. Every review finds
  one or two new Minor lines: waive them unless they are clearly better.
  Highlighted words start on an 8-px cell, so keep punctuation inside `[h]...[/h]`.
- **Watch for:** password messages (S5), MATCH POINT (S3-10) and the marked stage on the map blink, so a shot may miss
  them. The phase 2 check overwrites `work/states/` with shots of the English build. Other projects' sessions share the
  emulator slots and once stopped a tour here: a tour is done only when its last line says so.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo. The purple title
  (second power-on code) changes nothing else that was found. The space stage's button sequence was read in the code, not
  played (the flows set its flag). Battles in the flows are won or lost by a poke after 3 seconds, not fought. Credits
  aliases read from kana alone: Fukafuka (ふか々), Suishitai Noguchi, Genki na Ko, Beat Maniac.
- **Waiting on the user:** nothing.
