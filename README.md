# Bakutou Dochers: Bumps-jima wa Oosawagi English translation

Unofficial English fan translation of **Bakutou Dochers: Bumps-jima wa Oosawagi** (Super Famicom, BPS, 1994): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story prologue, rules, character profiles, stage-clear lines, endings | Translated |
| Menus, battle setup, password screens, warnings | Translated |
| Character and stage names, battle status bar, star table, match results, game over (graphics with text) | Translated (redrawn) |
| Credits | Translated; four staff pseudonyms are romanized from kana by ear |
| Title screen | Ribbon and menu translated; the logo lettering 爆投ドッチャーズ, also the dim wallpaper behind the continue and game over screens, is left in Japanese (no official English title was found) |

The game has no save file and no name entry. Passwords are the same as in the Japanese game.

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/bakutou-dochers-bumps-jima-wa-oosawagi-en
cd bakutou-dochers-bumps-jima-wa-oosawagi-en
# copy your dump to: rom/Bakutou Dochers - Bumps-jima wa Oosawagi (Japan).sfc
#   (No-Intro name; 1,048,576 bytes, no copier header, CRC32 94BFCC92, MD5 0af9942d16a95e484c5b689e80ccb6ae,
#   SHA-1 9635b097fbd93f90ce68da9483347002ad2beb02; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/dochers_en.sfc
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is BPS's and is included only so
the translation can be checked against it. Bakutou Dochers is (c) 1994 BPS; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
