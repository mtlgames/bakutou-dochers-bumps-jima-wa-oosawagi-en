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
- pipeline.md §Identity: LZSS with a 4 KB ring starting at $FEE is Okumura's LZSS.C; a faithful port of its binary-tree encoder (not plain longest-nearest) matched all 227 blocks on the first try. Then move every block, zero the originals and diff all warp shots: proves the pointer list in one run.
