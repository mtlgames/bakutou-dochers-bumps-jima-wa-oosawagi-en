# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- setup.md: `emu.py --selfcheck` fails at its default frame 900 when the title comes up later (here: about frame 900-1000); shoot a cold boot first, then pass `--frames`.
- setup.md: the template's `.gitignore` ignores `tools/emu-config/` although setup tells you to commit it; add `!tools/emu-config/`.
- setup.md: `assets/skill.py` can't run a skill script, so `status.json` checks for cmd.exe need the extra `skill.py SCRIPT ARGS` branch (copied here from asameshimae-nyanko-en).
