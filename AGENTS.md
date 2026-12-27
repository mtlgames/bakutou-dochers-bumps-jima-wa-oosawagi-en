# Bakutou Dochers: Bumps-jima wa Oosawagi (SNES) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `"$(python tools/skill.py)/SKILL.md"`, the skill folder that command prints). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Fresh clone: `git config core.hooksPath tools/hooks`; `python -X utf8 tools/skill.py fetch_emu.py mesen --version qa-3`; same with `asar`; copy `tools/emu-config/mesen-settings.json` to `tools/mesen/settings.json`
- Build:    `python -X utf8 build.py`        -> build/dochers_en.sfc (checks the dump against `rom.sha1` first)
- Marker:   `python -X utf8 build.py --marker` -> build/dochers_marker.sfc (every string shows its id at full box width)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/dochers_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 tools/skill.py emu.py build/dochers_en.sfc --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='NAME'" --frames N` (scenes and their N: `tools/debug/scenes.tsv`, the warp itself happens at frame 959; `--var WIN=1` wins battles; never ask the user to play to a scene)
- Scenes:   the phase 2 check in `docs/status.json` shoots all 82 into `work/states/NAME.png` + `.mss` (110 s). A few scenes: pass a TSV with only their lines. After a break: add `--resume`
- QA tour:  `python -X utf8 tools/tour.py en [NAME ..]` (all scenes + 8 unwarped flows, EN; `jp` = the original, done once; 5-10 min, so start it detached), then `python -X utf8 tools/textseen.py` (every English picture found whole in some frame; 35 s)
- QA gate:  `python -X utf8 tools/skill.py qa_gate.py scope|init|todo|check work/qa/manifest.tsv ...`, verdicts by `vqa.py` (full lines in `docs/status.md`)
- Story:    `tools/batches.py chapters`, `tools/story_prompt.py > work/review/P.md`, `review_agent.py` on it, `qa_gate.py verdict` (after every text change)
- Release:  `python -X utf8 tools/release.py --version X.Y` (every gate, then patch, verify and zip in `release/`; `--force` overwrites that version; never publish without the user). The zip's README: `docs/zip/README.md`
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Bakutou Dochers - Bumps-jima wa Oosawagi (Japan).sfc` (1 MiB HiROM/FastROM, no SRAM, no copier header; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/mesen/` (MesenCE qa-3), assembler `tools/asar/` (v1.91); both gitignored, version and URL in their `SOURCE.txt`; settings in `tools/emu-config/`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text (all of it pictures): `script/pages.json` (BG pages), `script/labels.json` (sprite and BG-art labels), `script/boxes.tsv` (box widths); English goes in `en`, `tools/draw.py` draws it; format in `docs/re/text.md`, codec and `render OUT` in `tools/pages.py`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The harness runs `docs/status.json` checks in cmd.exe, which leaves `$(...)` and single quotes as-is: write them as `python -X utf8 tools/skill.py SCRIPT.py ARGS`, double quotes only.
- Title screen is up from about frame 900 of a cold boot; Start does nothing before that.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
