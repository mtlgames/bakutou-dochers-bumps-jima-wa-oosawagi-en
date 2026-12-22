# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `text.md` | No strings: text is tile sheets + maps, or sprites; page windows; what that changes in phases 3-8 | verified |
| `engine.md` | ROM map, free space, main states (warp), LZSS, loaders, metasprites | verified, guesses marked |
| `graphics.md` | Survey of all 26 Japanese elements with their blocks | verified, some rows static only |

Tools: `tools/lzss.py scan --out work/blocks`; `tools/re/loads.py > work/loads.txt`, then `tools/re/screens.py work/screens`
composes every screen offline; `tools/re/disasm65.py ADDR COUNT`; `tools/re/sprites.py` logs and renders the metasprites
of a scene; `tools/debug/state.lua` jumps to a main state.
