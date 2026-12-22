# Engine: ROM map, scenes, compression, sprites

Addresses: CPU `$bb:aaaa`; file offset = address & $3FFFFF (HiROM, FastROM). `tests/test_recon.py` guards the facts
marked (T).

## Header and free space

- HiROM + FastROM (`$FFD5`=$31), size byte `$FFD7`=$0A (1 MiB), no SRAM, no region check seen. **verified** (T)
- Code: `$80:8000-CFFF` (main, objects), `$82:8000-F000` (scenes), `$8C:8000` (sound driver upload). **verified** (traced)
- Free space: none proven inside the ROM. Zero runs at bank ends (`$C0:D704-FFB0`, `$CC:D956`, `$CD:7B3A`,
  `$CE:7EA4`, `$CF:F444`...) are candidates only. `build.rebuild(rom, edits)` expands to 2 MiB (`$FFD7`=$0B) and puts
  every edited block in banks `$D0-$DF`, updating each pointer from `lzss.refs`. **verified** 2026-12-22: all 117
  blocks with 24-bit pointers moved there and their originals zeroed; the 80 warp scenes were pixel-identical.
- Stage data (108 blocks, no text) has 16-bit pointers and can't move: `rebuild` raises an error. (T)
- No earlier English or foreign patch found (web search 2026-12-22). A Japanese manual site and LaunchBox have no
  character names.

## Main loop and scenes: the warp lever

- `$7E0001` (16-bit) is the main state. The loop at `$80:85D7` dispatches through a table at `$80:84F5`: 56 entries
  ($00-$37) of 4 bytes, handler in the first word (bank $80). **verified** (T, and by poking it)
- Writing a state number to `$7E0001` on the title screen goes to that scene. `tools/debug/state.lua` does it raw, from
  a savestate; `tools/debug/warp.lua` does it by scene name.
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
| $0D | battle, STAGE n-n; in battle mode it stops at state $31, the arena picker (up/down) | `$82:8250` |

- **Warp by name from a cold boot:** `tools/debug/warp.lua` (scene list and proofs: `tools/debug/scenes.tsv`). Poke only
  once the title menu waits for a button (`$82:C3EE` runs); earlier, the next scene comes up with half its tiles.
- Scene variables, 16-bit, all **verified** by poking them (names as in `warp.lua`):
  - `$7E3800` stage 0-5, `$7E3850` round 0-3, `$7EA004` title choice (0 story, 1 password, 2 battle), `$7EA002` human
    players, `$7EA012` wins needed, `$7EA014` continues (BCD), `$7E3852` winner 0-3, `$7EA016`+2n stars of player n.
  - `$7E3802`+2n character of player n: 0 クック, 1 バンジー, 2 コンタ, 3 モギィ, 4 ルーサー, 5 カケル, 6 キョウコ, 7 ベイブ.
  - `$0014` flags: 1 space stage open (button sequence `$82:C72B` on the title: R L Up Down X Y B A, checked at
    `$82:C6C6`; at most 5 frames between presses, the first right after the fade; entered with scripted buttons, 2-3 frames each: flag set), 4 second quest (L+R held on pad 1 at
    power-on: red title, stage records from +$1B0, "true champion" ending), 8 purple title (pad 1 = $C440, pad 2 =
    $3030 held at power-on; no other effect found, not traced further).
  - `$000E` bit $40: the password is typed in, else shown; bit $80: characters can be chosen.
- Page index inside a scene, in the scene task's direct page: rules `+$16`, profiles `+$10`, special ending `+$24`,
  credits and prologue `+$12` (next page to load; even and odd pages go to the two halves of the BG3 map). **verified**
- Stage-clear cheer line: drawn at random (`$82:D7FE`), offsets into the page at `$82:D9A7`; `$82:D82D` and `$82:D87A`
  reject some per character and stage (nothing about a next stage after stages 5 and 6). **verified**
- After a clear (`$82:D418`): stage 5 goes to the podium and the credits, stage 6 (space) to the special endings and then
  the title, any other to the password. The story mode never went from 5 to 6, even with flag 1. **verified** (played)
- Letting player 1 win: write 0 to `$7E3852` and state $0F during a battle (`WIN=1`). The whole story ran this way from
  the prologue to おしまい. **verified**
- `$01D8` = byte offset of the stage record at `$CE:0000` during a battle load; elsewhere it is scratch.
- `$82:8D74` loads a scene's object list (Y = list in bank $80, 16-byte records from `$80:8B8B` on). Objects are $30-byte
  tasks from `$0500`: +0 active flag ($80), +1 handler (24-bit). **verified** (read, consistent with every scene)

## Compression (LZSS)

- `$82:8F26` unpacks `[$E0]` to `$7F:0000`. Header: u16 unpacked size, u16 packed size; flags LSB first, 1 = literal;
  reference = 12-bit ring position + 4-bit length-3; 4 KB ring at `$7E:F000`, zeroed, starting at $FEE. **verified** (T)
- The packer was Okumura's LZSS.C with a zeroed ring: `lzss.compress` is a port and repacks all 227 blocks
  byte-identical. **verified** (T)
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
- Object records in the scene code: x, y, tile/attribute base, metasprite index * 2 (8 bytes). The 8 names share
  metasprite $3F8 and take their base from the table `$82:A550` (character order); the 6 stage names share $3F7, one
  record each at `$82:AA89`. **verified** (T: labels read back through the new ones)
- On the character select the names wait 200 px to the right and jump back when chosen (`$82:A33C`, SBC #$00C8).
- Star table, after the winner's star is added: more stars than `$7EA012` wins the match (`$82:CB14`); as many as that
  shows リーチ on that player (`$82:CCB9`, records at `$CF:7DDF`), so it means one win to go. **verified**
- Animal sprites are raw 4bpp in `$C3-$CA` (no text in them: all four sheets viewed).
- Every metasprite from $3C0 up that the original draws in the 81 warp scenes, or that has an object record, was rendered
  and viewed in phase 8: no other lettering. $40F is a logo of an earlier title, 爆投ヒーローズ ("Heroes"), in the
  title's own tiles; only `$82:C595` draws it, and nothing calls that. **verified** (static search, title boot log)

## English build: code and layout changes (`build.py`)

All **verified** in the marker build (every scene of `scenes.tsv`, the attract loop unwarped, tests in `test_draw.py`).

- `$D0-$DD` edited blocks; `$DE` two hooks and the 8 profile sheets, unpacked, at `$DE:8000` + $1000 n; `$DF` a copy of
  `$C0:0000-7FFF` with new metasprites from `$DF:8000`. The reader's 5 `LDA $C0xxxx,x` (`build.SPRITE_READS`) read `$DF`.
- Profiles: one tile sheet per character (number in `$10` of the scene task); one for all 8 would pass 1,024 tiles in
  proportional English. The scene loads its sheet once and then runs all characters, so there are two hooks: the load
  (`$82:B0F0` -> `$DE:0000`) and the 120 black frames before the next character (`$82:B37C` -> `$DE:0040`).
- One copy to VRAM in the next vblank, any scene (`$80:D131`): `$7E2870` VRAM address, `$7E2873` source (24-bit),
  `$7E2876` size, then bit 2 of `$0010`.
- Rules: BG3 tiles moved from VRAM $3000 to $5000 (`$82:AC1B` $210C value, `$82:AD56`).
- Sizes at the load sites follow the new sheet lengths (`build.set_sizes`).
- Every change goes through `build.put()`, which logs it. `tests/test_writes.py` holds the list of ROM ranges that may change
  and fails on any other; unused bytes of `$D0-$DF` are $FF. A write in a new place: add its range and the reason there.

VRAM room, from dumps of 34 scenes: 1,024 tiles for the rules, profiles, stage clear + special endings, credits and
prologue sheets; 512 for title, battle setup and continue; 512 for sprite sheets, 256 for match won (`draw.PAGE_ROOM`,
`draw.LABEL_ROOM`; the build stops when a sheet passes them). A rough English draft took 348 (rules), 521 (stage clear +
endings), 485 (credits) and 520 (prologue) tiles.
