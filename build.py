"""Build build/dochers_en.sfc from the clean dump: unpack every LZSS block, draw the English in, repack, write the blocks
and their pointers back, then add the few code changes the English needs. With no English in script/ the output is the
original ROM.

    python -X utf8 build.py             the English build
    python -X utf8 build.py --marker    build/dochers_marker.sfc: every string shows its id at the full width of its box
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import draw  # noqa: E402
import lzss  # noqa: E402
from bps import snes_checksum  # noqa: E402
from check_rom import check  # noqa: E402

SRC = ROOT / "rom" / "Bakutou Dochers - Bumps-jima wa Oosawagi (Japan).sfc"
OUT = ROOT / "build" / "dochers_en.sfc"
MARKER = ROOT / "build" / "dochers_marker.sfc"

SIZE = re.compile(rb"\xa9(..)\x8f\x58\x28\x7e", re.S)  # LDA #bytes : STA $7E2858, after a block is unpacked
EXTRA, SPRITES = 0x1E0000, 0x1F0000  # bank $DE: profile sheets and their hook; bank $DF: copy of bank $C0 + metasprites
SPRITE_READS = (0x28A39, 0x28A3E, 0x28A49, 0x28A6B, 0x28A85)  # bank bytes of the metasprite reader's LDA $C0xxxx,x
RULES = 0x0C0C0D  # its tiles move from VRAM $3000 to $5000, where there is room for 1,024


def rebuild(rom: bytes, edits: dict[int, bytes]) -> bytes:
    """Repack every block. A block in `edits` (block offset -> new unpacked data) goes to the new banks $D0-$DD."""
    out, sites = bytearray(rom), lzss.refs(rom)
    blocks = {off: data for off, _, data in lzss.scan(rom)}
    if edits.keys() - blocks.keys():
        raise ValueError(f"not a block: {[hex(o) for o in edits.keys() - blocks.keys()]}")
    if edits:
        out += bytes(0x100000)
        out[0xFFD7] = 0x0B  # 2 MiB
    free = 0x100000
    for off, data in blocks.items():
        packed, at = lzss.compress(edits.get(off, data)), off
        if off in edits:
            if any(bank is None for _, bank in sites.get(off, [(0, None)])):
                raise ValueError(f"block {off:06X} has no 24-bit pointer, it can't move")
            at, free = free, free + len(packed)
            if free > EXTRA:
                raise ValueError("banks $D0-$DD are full")
        out[at:at + len(packed)] = packed
        for lo, bank in sites.get(off, []):
            out[lo:lo + 2] = (at & 0xFFFF).to_bytes(2, "little")
            if bank is not None:
                out[bank] = 0xC0 | at >> 16
    return snes_checksum(out)[0]


def patch(out, at, old, new):
    """Overwrite code, but only if the bytes there are the ones expected."""
    if out[at:at + len(old)] != old or len(old) != len(new):
        raise ValueError(f"{at:06X}: {out[at:at + len(old)].hex()} is not {old.hex()}")
    out[at:at + len(new)] = new


def set_sizes(rom, out, edits):
    """A tile sheet that grew needs a longer copy to VRAM at every place that loads it. Maps keep their size."""
    calls = [m for m in lzss.CALL.finditer(rom[:0x30000])]
    for m, after in zip(calls, [*calls[1:], None]):
        block = (rom[m.start(2)] & 0x3F) << 16 | int.from_bytes(m[1], "little")
        size = SIZE.search(rom, m.end(), min(m.end() + 0x40, after.start() if after else len(rom)))
        if size and block in edits and len(edits[block]) != len(lzss.decompress(rom, block)[0]):
            out[size.start(1):size.end(1)] = len(edits[block]).to_bytes(2, "little")


def add_profiles(out, sheets):
    """One tile sheet per character, unpacked, at $DE:8000 + $1000 * n. The original has one sheet for all and loads it
    once, so there are two hooks: the load itself, and the black pause before the next character."""
    size = len(sheets[0])
    if size > 0x1000:
        raise ValueError("a profile sheet passes 256 tiles")
    for n, sheet in enumerate(sheets):
        at = EXTRA + 0x8000 + n * 0x1000
        out[at:at + size] = sheet
    source = ["C230",                 # REP #$30
              "A510 EB 0A0A0A0A",     # LDA $10 : XBA : ASL A x4    the character's number * $1000
              "090080"]               # ORA #$8000
    load = [*source,                  # instead of unpacking the one sheet to $7F:0000
            "AA A00000 A9FF0F",       # TAX : LDY #$0000 : LDA #$0FFF
            "8B 547FDE AB 6B"]        # PHB : MVN $DE,$7F : PLB : RTL
    swap = ["08", *source,            # PHP; ask the vblank code ($80:D131) for one copy to VRAM
            "8F73287E",               # STA $7E2873               source
            "A90040 8F70287E",        # LDA #$4000 : STA $7E2870  VRAM address
            "A9" + size.to_bytes(2, "little").hex(), "8F76287E",  # LDA #size : STA $7E2876
            "E220 A9DE 8F75287E",     # SEP #$20 : LDA #$DE : STA $7E2875
            "C220 A90400 0C1000",     # REP #$20 : LDA #$0004 : TSB $0010
            "A97800 8508",            # LDA #$0078 : STA $08      the replaced code: frames to wait
            "28 6B"]                  # PLP : RTL
    for at, code in ((0, load), (0x40, swap)):
        code = bytes.fromhex("".join(code))
        out[EXTRA + at:EXTRA + at + len(code)] = code
    patch(out, 0x2B0F0, bytes.fromhex("22268F82"), bytes.fromhex("220000DE"))
    patch(out, 0x2B37C, bytes.fromhex("A978008508"), bytes.fromhex("224000DEEA"))


def add_sprites(rom, out, sprites):
    """The metasprite reader gets its own copy of bank $C0, with the new metasprites in the code's place."""
    out[SPRITES:SPRITES + 0x8000] = rom[:0x8000]
    at = SPRITES + 0x8000
    for index, data in sprites.items():
        entry = SPRITES + draw.pages.METASPRITES + index * 2
        out[entry:entry + 2] = (at & 0xFFFF).to_bytes(2, "little")
        out[at:at + len(data)] = data
        at += len(data)
    for bank in SPRITE_READS:
        patch(out, bank, b"\xC0", b"\xDF")


def build(marker=False) -> bytes:
    check()
    rom = SRC.read_bytes()
    edits, profiles, sprites, words = draw.edits(rom, marker)
    out = bytearray(rebuild(rom, edits))
    if not edits:
        return bytes(out)
    set_sizes(rom, out, edits)
    if RULES in edits:
        patch(out, 0x2AC1B, bytes.fromhex("A9038D0C21"), bytes.fromhex("A9058D0C21"))  # BG3 tiles at $5000
        patch(out, 0x2AD56, bytes.fromhex("A90030"), bytes.fromhex("A90050"))
    if profiles:
        add_profiles(out, profiles)
    if sprites:
        add_sprites(rom, out, sprites)
    for at, word in words.items():
        out[at:at + 2] = word
    return snes_checksum(out)[0]


if __name__ == "__main__":
    marked = sys.argv[1:] == ["--marker"]
    if sys.argv[1:] and not marked:
        sys.exit(__doc__)
    target = MARKER if marked else OUT
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(build(marked))
    print(f"built {target.relative_to(ROOT)}")
