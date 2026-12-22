# Engine: ROM map, scenes, compression, sprites

Addresses: CPU `$bb:aaaa`; file offset = address & $3FFFFF (HiROM, FastROM). `tests/test_recon.py` guards the facts
marked (T).

## Header and free space

- HiROM + FastROM (`$FFD5`=$31), size byte `$FFD7`=$0A (1 MiB), no SRAM, no region check seen. **verified** (T)
- Code: `$80:8000-CFFF` (main, objects), `$82:8000-F000` (scenes), `$8C:8000` (sound driver upload). **verified** (traced)
- Free space: none proven inside the ROM. Zero runs at bank ends (`$C0:D704-FFB0`, `$CC:D956`, `$CD:7B3A`,
  `$CE:7EA4`, `$CF:F444`...) are candidates only. **Plan:** expand to 2 MiB (`$FFD7`=$0B) and put every new block in
  banks `$D0-$DF`; the loader takes any 24-bit source, so a moved block needs only its pointer changed.
- No earlier English or foreign patch found (web search 2026-12-22). A Japanese manual site and LaunchBox have no
  character names.

## Main loop and scenes: the warp lever

- `$7E0001` (16-bit) is the main state. The loop at `$80:85D7` dispatches through a table at `$80:84F5`: 56 entries
  ($00-$37) of 4 bytes, handler in the first word (bank $80). **verified** (T, and by poking it)
- Writing a state number to `$7E0001` on the title screen goes to that scene. Tool: `tools/debug/state.lua`.
  Each state below was poked and shot in the emulator (**verified**). The loader raises the state by one to an idle
  state while the scene's objects run, so poke the loader ($23), never the idle state ($24).

| Loader | Scene | Init code |
|---|---|---|
| $01 | leaves the title for the attract mode | |
| $0B | attract: island, then rule pages in the frame | `$82:ABCD` |
| $0E | after a battle: draw, then the next round | |
| $11 | continue prompt, はい/いいえ, CREDITS | `$82:CD17` |
| $15 | leftover hardware TEST SCREEN, in English; no code found that enters it | `$82:9B47` |
| $17 | character select | `$82:9D4F` |
| $19 | stage select / "battle here" map | `$82:A562` |
| $1B | character profile (portrait + text), one per character | `$82:AF98` |
| $1D | battle setup: players and rounds | `$82:B57B` |
| $1F | password entry / password shown (メモってね!) | `$82:BCD9` |
| $21 | star table (星取表) | `$82:C925` |
| $23 | draw (ひきわけ) | `$82:D112` |
| $25 | stage clear, walking character; the 2 special-ending pages are loaded here too | `$82:D37C` |
| $27 | credits, ends in おしまい | `$82:D9DF` |
| $2A | leftover, empty purple screen; no code found that enters it | `$82:DCF1` |
| $2C | match won (勝ち, PLAYER n / COM) | `$82:DE85` |
| $2E | story prologue, scrolling | `$82:E445` |
| $33 | game over (おわり) | `$82:E6CF` |
| $35 | podium (優勝) | `$82:E8F6` |
| $37 | battle, STAGE n-n | `$82:8250` |

- Poked from the title, some scenes use default data (all players クック, stage 1). Known variables:
  `$7E3800` stage (0-5), `$7E3850` round (0-3), `$01D8` byte offset of the stage record at `$CE:0000`, `$7E2022` and
  `$7E2024` character numbers. **guess** (read from the code, not poked yet): test in phase 2.
- `$82:8D74` loads a scene's object list (Y = list in bank $80, 16-byte records from `$80:8B8B` on). Objects are $30-byte
  tasks from `$0500`: +0 active flag ($80), +1 handler (24-bit). **verified** (read, consistent with every scene)

## Compression (LZSS)

- `$82:8F26` unpacks `[$E0]` to `$7F:0000`. Header: u16 unpacked size, u16 packed size; flags LSB first, 1 = literal;
  reference = 12-bit ring position + 4-bit length-3; 4 KB ring at `$7E:F000`, zeroed, starting at $FEE. **verified** (T)
- `tools/lzss.py scan` lists all 227 blocks; packed data is back to back. Its result is the full set the code names:
  immediates before each call plus the pointer tables in `lzss.TABLES`, `STAGES` and `SINGLE`. All 108 callers are in
  bank $82 and each one's source is resolved.
- Stage data (no text, viewed): 48 records of 18 bytes at `$CE:0000`. Words +0 tiles ($C1), +2 floor tiles ($CE),
  +4 floor map ($CE), +8 arena layout ($CF, $DD bytes), +$E sprites ($CE), +$10 block table ($C1). Battle mode uses
  the layouts at `$CE:0360` (6 stages x 4).
- Unpacked data is at most $8040 bytes, and `$82:803C` then DMAs it: `$7E2850` = VRAM word address, `$2854/56` =
  source, `$2858` = size. All 108 load sites: `python tools/re/loads.py`.
- **A bigger tile sheet needs both the block and the size immediate at its load site changed.**
- `$CB:BC03` + `$CB:CAFB` (a 4bpp sheet and map) have no loader: leftover, nothing to translate. **guess** (no pointer
  found by searching immediates and tables)

## Sprites (all sprite-drawn text)

- `$80:D38A` queues an object into the display list at `$7E:E000`: x, y, tile/attribute base, metasprite index.
- `$82:8A10` turns the list into OAM. Metasprite table at `$C0:7002`: 16-bit pointers into bank $C0. Each metasprite: a
  count byte, then 6 bytes a piece: u16 tile/attributes, x, x flipped, y, y flipped (signed bytes). **verified** (T:
  over 900 consecutive entries chain exactly)
- English labels wider than the Japanese need new metasprites; the pointers are 16-bit, so new ones must fit bank $C0
  or the reader (`$82:8A36`-`$82:8A95`) must be hooked.
- Animal sprites are raw 4bpp in `$C3-$CA` (no text in them: all four sheets viewed).
