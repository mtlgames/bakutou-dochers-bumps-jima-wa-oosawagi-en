"""The game's LZSS codec ($82:8F26) and a scan for every block in the ROM.

Block: u16 decompressed size, u16 compressed size, then flag bytes (LSB first; 1 = literal byte, 0 = two-byte
reference: 12-bit ring position, 4-bit length - 3). The 4 KB ring starts zeroed with the write position at $FEE.

python -X utf8 tools/lzss.py scan [--out work/blocks]   list every block, optionally write each one decompressed
"""
import re
import sys
from functools import lru_cache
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
SINGLE = (0x2878B, 2, 1, 0x0F)  # LDA #$7B2B at $82:878A, before a shared STA $E0

RING, MAX_LEN, START = 4096, 18, 0xFEE


@lru_cache(maxsize=None)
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


@lru_cache(maxsize=None)
def compress(data):
    """Pack bytes into a block. Port of the encoder in Okumura's LZSS.C (one binary search tree per first byte), the
    one the game was built with: every original block comes out byte-identical."""
    # Ring with its first 17 bytes mirrored at the end, so an 18-byte slice never wraps.
    buf = bytearray(RING + MAX_LEN - 1)
    # Node = ring position; RING = none; RING + 1 + byte = tree root (its tree hangs on the right).
    lson, rson, dad = [RING] * (RING + 1), [RING] * (RING + 257), [RING] * (RING + 1)

    def replace_child(old, new):
        """Hang `new` where `old` hangs now."""
        up = dad[new] = dad[old]
        if rson[up] == old:
            rson[up] = new
        else:
            lson[up] = new

    def insert(r):
        """Add the string at r to its tree; return the longest match seen on the way (length, position)."""
        key = bytes(buf[r:r + MAX_LEN])
        p, right, best, at = RING + 1 + key[0], True, 0, 0
        rson[r] = lson[r] = RING
        while True:
            child = rson if right else lson
            if child[p] == RING:
                child[p], dad[r] = r, p
                return best, at
            p = child[p]
            other = buf[p:p + MAX_LEN]
            right = key >= other
            if key[:best + 1] == other[:best + 1]:
                best, at = best + 1, p
                while best < MAX_LEN and key[best] == other[best]:
                    best += 1
                if best == MAX_LEN:
                    break
        # Same 18 bytes: the newer position takes the old one's place.
        lson[r], rson[r] = lson[p], rson[p]
        dad[lson[p]] = dad[rson[p]] = r
        replace_child(p, r)
        dad[p] = RING
        return best, at

    def delete(p):
        if dad[p] == RING:
            return
        if rson[p] == RING:
            q = lson[p]
        elif lson[p] == RING:
            q = rson[p]
        else:
            q = lson[p]
            if rson[q] != RING:
                while rson[q] != RING:
                    q = rson[q]
                rson[dad[q]] = lson[q]
                dad[lson[q]] = dad[q]
                lson[q] = lson[p]
                dad[lson[p]] = q
            rson[q] = rson[p]
            dad[rson[p]] = q
        replace_child(p, q)
        dad[p] = RING

    out, group, flags, count = bytearray(), bytearray(), 0, 0
    r, src = START, min(MAX_LEN, len(data))
    left = src  # bytes read into the ring but not coded yet
    buf[r:r + left] = data[:left]
    for i in range(1, MAX_LEN + 1):
        insert(r - i)
    best, at = insert(r)
    while left:
        best = min(best, left)
        if best < 3:
            best = 1
            flags |= 1 << count
            group.append(buf[r])
        else:
            group += bytes([at & 0xFF, at >> 4 & 0xF0 | best - 3])
        count += 1
        if count == 8:
            out += bytes([flags]) + group
            group, flags, count = bytearray(), 0, 0
        for _ in range(best):
            s = (r + MAX_LEN) % RING
            delete(s)
            if src < len(data):
                buf[s] = data[src]
                if s < MAX_LEN - 1:
                    buf[s + RING] = data[src]
                src += 1
            else:
                left -= 1
            r = (r + 1) % RING
            if left:
                best, at = insert(r)
    if count:
        out += bytes([flags]) + group
    return len(data).to_bytes(2, "little") + len(out).to_bytes(2, "little") + bytes(out)


def refs(rom):
    """Every place the code names a block: {block offset: [(file offset of the 16-bit address, of the bank byte)]}.
    The bank offset is None for stage data, whose bank is fixed in the code."""
    sites = [(m.start(1), m.start(2)) for m in CALL.finditer(rom[:0x30000])]
    sites += [(a, a + 2) for table, count in TABLES.items() for a in range(table, table + count * 4, 4)]
    found = {}
    for lo, bank in sites:
        found.setdefault((rom[bank] & 0x3F) << 16 | rom[lo] | rom[lo + 1] << 8, []).append((lo, bank))
    for table, stride, count, bank in [*STAGES, SINGLE]:
        for a in range(table, table + stride * count, stride):
            found.setdefault(bank << 16 | rom[a] | rom[a + 1] << 8, []).append((a, None))
    return found


def seeds(rom):
    """Block offsets named by the code."""
    return sorted(refs(rom))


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
