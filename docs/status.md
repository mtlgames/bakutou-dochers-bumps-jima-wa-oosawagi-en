# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: `release/Bakutou_Dochers_EN_v1.0.zip` (patch + README), built and verified 2026-12-22, published
  as GitHub release v1.0 on 2026-12-24 (D10). All phases pass.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels (`docs/re/graphics.md`, 27 rows).
  `tools/debug/warp.lua` reaches 82 named scenes from a cold boot (`tools/debug/scenes.tsv`); that also stands in for a
  string viewer. No saves in this game (passwords only), so no `--sav-cases` and no stress saves: `stars_full` (every
  counter at its most) and the credits counted down in the lose flow stand in.
  Font Jersey 10 (`docs/fonts.md`), drawing in `tools/draw.py`, boxes in `script/boxes.tsv`. All strings are English,
  drawn by `build.py`. Kept Japanese: the logo lettering and its wallpaper (D9, `script/keep_jp.txt`).
  Phase 7: the build logs every write; `tests/test_writes.py` checks both builds with `tools/romdiff.py`.
  Phase 8: `tools/tour.py` shoots all scenes and 8 unwarped flows (attract, story and second quest to the credits, lost
  battles to game over, versus, password, stage 6 with both special endings) on both ROMs. `tools/textseen.py` finds all
  186 drawn lines and labels whole in the frames, and none in the original's.
  Phase 9: 4 agent playtesters (`docs/bugs.md`) found アウト in the battle's status bar, missed by the survey (row B6, now
  "OUT"), and one clipped line (P7-14); both fixed after the playtest. Then six battles, one a stage, ran by themselves to
  the end: no other Japanese. New verdict round with `--passes 2`: 159 sheets, 20 flags cleared at full size by the
  controller (`work/qa/verdicts/recheck_*.tsv`).
  The user's own QA session (2026-12-24, `humanqa.py serve --orca`): no reports, "all good".
- **Next:** nothing planned; player bug reports come in as GitHub issues. `tools/clean.py` ran after the release, so first
  redo the "Fresh clone" steps in `AGENTS.md` and build.
  A later version: change, build, `qa_gate.py scope`, re-tour what it names, verdicts, `tools/release.py --version X.Y`.
- **QA commands** (paths as below, or scoping stops working):
  - tour (detached, 5-10 min for all): `tools/tour.py en`, or only the scenes that `qa_gate.py scope work/qa/manifest.tsv`
    names after a rebuild. `tools/tour.py jp NAME` only for a new or changed scene. Then `tools/textseen.py`.
  - `tools/skill.py qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*.png" --build build/dochers_en.sfc
    --text-src "script/**" --export build/text.tsv --cover work/qa/cover --strings build/strings.tsv
    --ignore "docs/**" "work/**" "tests/**" "*.md" ".*/**" tools/release.py`
  - `... qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks` (empty the folder first), then
    `... vqa.py SPEC work/qa/chunks/chunk_*.txt --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary
    glossary.md --jp work/qa/tour_jp`, SPEC = the review agent.
  - playtest: `docs/playtester-brief.md`, on a copy of the build in `work/playtest/`.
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
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus); scripted input
  works. Real hardware and other emulators. Matches with 2 to 4 human players (scripts drive one pad), a round that runs out
  of time (its words are in the status bar's font, in English). Special moves only for Bungee (B) and Konta (X). The
  playtesters played the build before the two fixes; the fixed one had the full tour. Four ROM gaps assumed to be sound data
  and the boot logo. The purple title (second power-on code) changes nothing else that was found. Credits aliases read from
  kana alone: Fukafuka (ふか々), Suishitai Noguchi, Genki na Ko, Beat Maniac.
- **Checked in phase 9:** the dump is No-Intro's (CRC32, MD5, SHA-1 in the libretro database). The space stage's button
  code works with scripted presses. A password from the English game continues in the Japanese one.
- **Waiting on the user:** nothing.
