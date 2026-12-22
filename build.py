"""Build build/dochers_en.sfc from the clean dump: unpack every LZSS block, repack it, write it and its pointers back.
No edits yet, so the output is the original ROM (tests/test_identity.py).

    python -X utf8 build.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import lzss  # noqa: E402
from bps import snes_checksum  # noqa: E402
from check_rom import check  # noqa: E402

SRC = ROOT / "rom" / "Bakutou Dochers - Bumps-jima wa Oosawagi (Japan).sfc"
OUT = ROOT / "build" / "dochers_en.sfc"


def rebuild(rom: bytes, edits: dict[int, bytes]) -> bytes:
    """Repack every block. A block in `edits` (block offset -> new unpacked data) goes to the new banks $D0-$DF."""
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
            if free > len(out):
                raise ValueError("banks $D0-$DF are full")
        out[at:at + len(packed)] = packed
        for lo, bank in sites.get(off, []):
            out[lo:lo + 2] = (at & 0xFFFF).to_bytes(2, "little")
            if bank is not None:
                out[bank] = 0xC0 | at >> 16
    return snes_checksum(out)[0]


def build() -> bytes:
    check()
    return rebuild(SRC.read_bytes(), {})


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(build())
    print(f"built {OUT.relative_to(ROOT)}")
