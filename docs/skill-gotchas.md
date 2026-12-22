# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- setup.md: `emu.py --selfcheck` fails at its default frame 900 when the title comes up later (here: about frame 900-1000); shoot a cold boot first, then pass `--frames`.
- setup.md: the template's `.gitignore` ignores `tools/emu-config/` although setup tells you to commit it; add `!tools/emu-config/`.
- pipeline.md §Recon: a game can have no strings at all (every page is a deduplicated tile sheet + map). Tell: the BG3 map writer is a plain MVN. Then compose each screen offline from the loader call sites: it shows all text at once, before any warp exists.
- pipeline.md §Recon: a brute-force LZSS scan of 1 MiB in Python ran past 2 minutes, 0.5 s when seeded from the decompressor's call sites and chained; check that every call site's source is resolved (one was a shared `STA $E0` fed by three branches, 80+ blocks).
- graphics.md §Survey: look for a main-state byte + dispatch table in phase 1; poking it from a title savestate shot all 18 scenes in 25 s.
- setup.md: the template's `.gitignore` line `tools/*/` also hides new helper folders such as `tools/re/`; add a `!` line for each.
- emulator-qa.md §Debug tool: "title state reached" is not a safe point: warps during the title's load and fade gave blank or half-loaded scenes with the right state byte (so SCENE_OK passed). Hook the title's "waiting for a button" handler instead, and look at the proof shots.
- emulator-qa.md §Debug tool: a state byte alone proves too little; `warp.lua` here also checks a page variable or an exec address (`mark`) before SCENE_OK. Worth adding to `warp.lua.template`.
- emulator-qa.md §Debug tool: a scroller that loads pages into alternating tilemap halves can only be started at an even page; reach odd pages by running longer.
- setup.md: `assets/skill.py` can't run a skill script, so `status.json` checks for cmd.exe need the extra `skill.py SCRIPT ARGS` branch (copied here from asameshimae-nyanko-en).
- setup.md: the "never name a helper after a stdlib module" rule bites late: `tools/re/dis.py` was harmless until a second script in that folder imported `pool.py` (`concurrent.futures` -> `inspect` -> `dis`). Worth a check in `doctor.py`.
- graphics.md §Find the source: sprite labels: hook the display-list reader, log (metasprite index, tile base) per scene savestate for 150 frames, render each from ROM + VRAM dump. 19 scenes took 20 s and named every label's pieces; it also showed a survey misread (a flag's "1位" was the company logo).
- translation.md §Review: `review_agent.py --image` also does a blind transcription check of pictures (numbered crops, no expected text in the prompt), then diff. It caught バンジー read as パンジー twice before it. When the page font reuses glyphs, also map each glyph picture to its character and fail on one picture with two characters (`tests/test_extract.py`): it finds every slip of that kind at no cost.
- pipeline.md §Identity: LZSS with a 4 KB ring starting at $FEE is Okumura's LZSS.C; a faithful port of its binary-tree encoder (not plain longest-nearest) matched all 227 blocks on the first try. Then move every block, zero the originals and diff all warp shots: proves the pointer list in one run.
- emulator-qa.md §Debug tool: a warp restarts the scene, so it hides anything loaded once and reused: 8 profile pages looked right by warp, garbage from the 2nd on in the unwarped attract loop. After an engine change, also run the game's own flow (attract mode idle, story with auto-win).
- pipeline.md §Marker: when the text is tile pages, identical filler lines dedupe to almost nothing, so a full-width marker build says nothing about tile room; pack a rough English draft and count the tiles too.
- platform-snes.md: metasprite readers with long addressing (`LDA $C0xxxx,x`) need no free space in their bank: copy the bank to the expanded ROM and patch the bank bytes.
- translation.md §Batch design: `batches.py` assumes JP/EN hold no raw newline (batch TSVs break) and rewrites JSON with `indent=1`; for a one-line-per-entry JSON adapt `docs()` (escape on load) and `write_doc` (replace only `en`).
- translation.md §Review: `batches.py pairs` shows `work/tl/bNNN.out.tsv` over the script's English, so after `fix` the reviewer reads the old lines; update the out file or drop it first.
- graphics.md §Lettering: old text drawn on a diagonal-striped plate: repaint each pixel with the commonest colour of its diagonal, with the letters grown by 3 px (artists add glows). Symmetric screens: copy what the text hid from the mirror column.
- emulator-qa.md §Debug tool: blinking text changes phase between builds, so a scene's proof frame can miss it in the English build although the scene is fine; shoot several frames before calling it a bug.
- graphics.md §Edit: widening a sprite label can make it peek in at the screen edge where the game parks it off-screen; check the scene before it appears.
- pipeline.md §Checks: fill the expanded part of the ROM with $FF, not $00: `romdiff.py` counts bytes past the original's end as $FF, so zero filler shows up as hundreds of thousands of unlogged changes.
- pipeline.md §Checks: read-back tests that build only the marker ROM skip whatever the marker leaves out (here the redrawn BG art and title); run the same tests on the English build too.
- pipeline.md §Checks: scan for stray readers of a moved block with every known pointer site excluded, not only that block's own (two banks share a 16-bit address), and skip blocks at $0000 unless the source register is written next.
- graphics.md §Lettering: erasing by connected patches misses marks that touch the art around them (a dakuten's soft edge on a border, a handakuten ring on a logo's tip); test that the emptied area is one flat colour, before the English goes on.
