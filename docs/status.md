# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). Phase 5 done 2026-12-22.
- **Done:** recon in `docs/re/`. The game has **no text strings**: everything is LZSS tile sheets + tilemaps, or sprite
  labels (`docs/re/graphics.md`, 26 rows).
  `tools/debug/warp.lua` reaches 80 named scenes from a cold boot (`tools/debug/scenes.tsv`); that also stands in for a
  string viewer. No saves in this game (passwords only), so no `--sav-cases`.
  Engine and marker build: `build.py --marker` shows every id at full box width. Font Jersey 10 (`docs/fonts.md`),
  drawing in `tools/draw.py`, measured boxes in `script/boxes.tsv`, code changes in `docs/re/engine.md` §English build.
- **Next (phase 6):** fill the glossary (names, ドッチー, ドッチャー, stage names), then `en` in `script/pages.json` and
  `script/labels.json`: `\n` = line break, `[h]...[/h]` = highlight; empty = the Japanese art stays. The build stops on a
  line that is too wide, too many lines, a character the font lacks, or a full tile sheet. The script is about 110 short
  strings: one batch. `tools/batches.py` is not set up yet (`status.json` phase 6 check needs it or its equivalent).
- **By hand in phase 6 (graphics):** `draw.art_edits` draws BG art only in the marker build, so B3 (star table heading),
  B4 (password heading) and B5 (podium banner) need their English drawn; B1/B2 (logo) per D5. S6 (continue box): the
  text area is a flat blue patch now, repaint the glass stripes. S7, S8, S9 (draw, match won, game over): `picture` puts
  one plain 3x letter in each sprite (S8: 2 letters each side); the originals are shaded, and S9 has 3 sprites.
- **Watch for:** widths are about 7 px a character: 240 px = 32 characters, profile lines (200 px) 27, rules (144 px) 19,
  title menu 80 px, battle setup headings 116 px (about 15 characters). A label marked `"box": "keep"` is English
  already. Password messages (S5) blink, so a shot may miss them.
- **Open bugs:** none.
- **Not verified:** keyboard input in the Mesen window (the desktop was in use, and the test needs focus). Scripted input
  works. ROM hash not compared with No-Intro. Four ROM gaps assumed to be sound data and the boot logo. The purple title
  (second power-on code) changes nothing else that was found.
- **Waiting on the user:** nothing.
