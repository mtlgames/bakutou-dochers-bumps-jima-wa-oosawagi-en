"""The game's LZSS codec ($82:8F26) and a scan for every block in the ROM.

Block: u16 decompressed size, u16 compressed size, then flag bytes (LSB first; 1 = literal byte, 0 = two-byte
reference: 12-bit ring position, 4-bit length - 3). The 4 KB ring starts zeroed with the write position at $FEE.

python -X utf8 tools/lzss.py scan [--out work/blocks]   list every block, optionally write each one decompressed
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# LDA #src : STA $00E0 : SEP #$20 : LDA #bank : STA $00E2
CALL = re.compile(rb"\xa9(..)\x8d\xe0\x00\xe2\x20\xa9(.)\x8d\xe2\x00", re.S)

# Tables of 4-byte block pointers: file offset -> entry count
TABLES = {0x2D90F: 12, 0x2D93F: 8, 0x2D95F: 12, 0x2EEEB: 8, 0x2EF0B: 8}
# Tables of 16-bit block pointers: (file offset, stride, entry count, bank). 48 stage records of 18 bytes at $CE:0000,
# then the battle-mode arena layouts (6 stages x 4 rounds) and one single layout.
STAGES = [(0xE0000, 18, 48, 0x01), (0xE0002, 18, 48, 0x0E), (0xE0004, 18, 48, 0x0E), (0xE0008, 18, 48, 0x0F),
          (0xE000E, 18, 48, 0x0E), (0xE0010, 18, 48, 0x01), (0xE0360, 2, 24, 0x0F)]
SINGLE = [0xF7B2B]  # LDA #$7B2B at $82:878A, before a shared STA $E0


def decompress(rom, off):
    """Return (data, end offset); raises ValueError when the bytes are not a block."""
    size = rom[off] | rom[off + 1] << 8
    left = rom[off + 2] | rom[off + 3] << 8
    pos, end = off + 4, off + 4 + left
    if not size or not left or end > len(rom):
        raise ValueError("bad header")
    ring, w, out = bytearray(4096), 0xFEE, bytearray()
    while pos < end:
        flags = rom[pos]
        pos += 1
        for bit in range(8):
            if pos >= end:
                break
            if flags >> bit & 1:
                chunk = 1
                src = None
            else:
                if pos + 1 >= end:
                    raise ValueError("cut reference")
                src = rom[pos] | (rom[pos + 1] & 0xF0) << 4
                chunk = (rom[pos + 1] & 0x0F) + 3
            for i in range(chunk):
                b = rom[pos] if src is None else ring[(src + i) & 0xFFF]
                out.append(b)
                ring[w] = b
                w = (w + 1) & 0xFFF
            pos += 1 if src is None else 2
        if len(out) > size:
            raise ValueError("too long")
    if len(out) != size:
        raise ValueError("size mismatch")
    return bytes(out), end


def seeds(rom):
    """Block offsets loaded as immediates by the code."""
    hits = {(m[2][0] & 0x3F) << 16 | int.from_bytes(m[1], "little") for m in CALL.finditer(rom[:0x30000])}
    for table, count in TABLES.items():
        hits |= {int.from_bytes(rom[table + i * 4:table + i * 4 + 3], "little") & 0x3FFFFF for i in range(count)}
    for table, stride, count, bank in STAGES:
        for a in range(table, table + stride * count, stride):
            hits.add(bank << 16 | rom[a] | rom[a + 1] << 8)
    return sorted(hits.union(SINGLE))


def scan(rom, slack=16):
    """Blocks named by the code plus every block that starts within `slack` bytes of another one's end."""
    found, todo = {}, seeds(rom)
    while todo:
        off = todo.pop()
        for o in range(off, min(off + slack, len(rom) - 4)):
            if o in found:
                break
            try:
                data, end = decompress(rom, o)
            except (ValueError, IndexError):
                continue
            if len(data) >= 32:
                found[o] = (end, data)
                todo.append(end)
                break
    return [(o, *found[o]) for o in sorted(found)]


if __name__ == "__main__":
    if sys.argv[1:2] != ["scan"]:
        sys.exit(__doc__)
    rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    print("seeds", " ".join(f"{s:06X}" for s in seeds(rom)))
    prev = 0
    for off, end, data in scan(rom):
        print(f"{off:06X}-{end:06X} gap={off - prev:X} packed={end - off:X} size={len(data):X}")
        prev = end
        if out:
            (out / f"{off:06X}.bin").write_bytes(data)
