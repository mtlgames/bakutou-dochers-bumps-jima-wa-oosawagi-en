"""Text pages as pictures: tile codec, sheet + map -> cells -> sheet + map, and the script's page and label records.

    python -X utf8 tools/pages.py render OUT     one PNG per script/pages.json entry and script/labels.json sprite label

A cell is (64 pixel values, attributes); attributes = the map word's palette and priority bits.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import lzss  # noqa: E402

FLIP_X, FLIP_Y, ATTR = 0x4000, 0x8000, 0x3C00
WIDTH = 32
# 2bpp sheet block -> (map blocks that use it, tiles that must keep their number: 0 is the blank one, and code writes
# the CREDITS digits' tile numbers itself)
SHEETS = {
    0x03F54A: ([0x09EA12], {0}),
    0x0C0C0D: ([0x0C1B47], {0}),
    0x0B614D: ([0x0B72F4], {0}),
    0x0B8BB6: ([0x0B8FCC], {0}),
    0x0BE21B: ([0x0BE422], {0, *range(0x20, 0x3A)}),
    0x08ED4B: ([0x0BFB31, 0x016EE3, 0x017238], {0}),
    0x05EA15: ([0x0BF455], {0}),
    0x0D5CA8: ([0x0C7789], {0}),
}
METASPRITES = 0x7002  # pointer table, bank $C0


def script(name):
    return json.loads((ROOT / "script" / f"{name}.json").read_text(encoding="utf-8"))


def tiles(data, bpp):
    """Planar SNES tiles -> list of 64-pixel bytes."""
    size = bpp * 8
    if len(data) % size:
        raise ValueError(f"{len(data)} bytes is not a whole number of {bpp}bpp tiles")
    return [bytes(sum((data[t + y * 2 + p % 2 + p // 2 * 16] >> 7 - x & 1) << p for p in range(bpp))
                  for y in range(8) for x in range(8)) for t in range(0, len(data), size)]


def untiles(cells, bpp):
    out = bytearray()
    for cell in cells:
        if max(cell) >> bpp:
            raise ValueError(f"colour {max(cell)} does not fit {bpp}bpp")
        t = bytearray(bpp * 8)
        for i, v in enumerate(cell):
            for p in range(bpp):
                t[i // 8 * 2 + p % 2 + p // 2 * 16] |= (v >> p & 1) << 7 - i % 8
        out += t
    return bytes(out)


def flip(cell, bits):
    if bits & FLIP_X:
        cell = b"".join(cell[y:y + 8][::-1] for y in range(0, 64, 8))
    if bits & FLIP_Y:
        cell = b"".join(cell[y:y + 8] for y in range(56, -8, -8))
    return cell


def compose(sheet, tilemap):
    """Every cell of a page as the screen shows it."""
    art = tiles(sheet, 2)
    words = (tilemap[i] | tilemap[i + 1] << 8 for i in range(0, len(tilemap), 2))
    return [(flip(art[w & 0x3FF], w), w & ATTR) for w in words]


def pack(pages, keep, room=1024):
    """Cells of every page that shares a sheet -> (sheet, [maps]), each tile stored once. keep = {number: cell}.
    room = tiles the sheet may hold; a map can't name more than 1,024."""
    art, known = dict(keep), {}
    for n, cell in sorted(keep.items(), reverse=True):  # a repeated tile gets its lowest number
        for bits in (FLIP_X | FLIP_Y, FLIP_Y, FLIP_X, 0):
            known[flip(cell, bits)] = n | bits
    free, maps = 0, []
    for page in pages:
        out = bytearray()
        for cell, attr in page:
            if cell not in known:
                while free in art:
                    free += 1
                if free >= room:
                    raise ValueError(f"more than {room} different tiles")
                art[free] = cell
                for bits in (FLIP_X | FLIP_Y, FLIP_Y, FLIP_X, 0):
                    known.setdefault(flip(cell, bits), free | bits)
            out += (known[cell] | attr).to_bytes(2, "little")
        maps.append(bytes(out))
    return untiles([art.get(n, bytes(64)) for n in range(max(art) + 1)], 2), maps


def kept(sheet_block, sheet):
    art = tiles(sheet, 2)
    return {n: art[n] for n in SHEETS[sheet_block][1]}


def pieces(rom, index):
    """[(tile/attribute word, x, x when flipped, y, y when flipped)] of one metasprite; bit 8 = a 16x16 piece."""
    at = rom[METASPRITES + index * 2] | rom[METASPRITES + index * 2 + 1] << 8
    return [(rom[a] | rom[a + 1] << 8, *(b - 256 if b > 127 else b for b in rom[a + 2:a + 6]))
            for a in range(at + 1, at + 1 + rom[at] * 6, 6)]


def label(rom, art, index, base):
    """(width, height, pixels, tile numbers used) of a sprite label drawn from its own 4bpp sheet; 0 = clear."""
    parts, used = [], set()
    for word, x, _, y, _ in pieces(rom, index):
        n = 2 if word & 0x100 else 1
        parts.append(((word & 0xFF) + (base & 0x1FF), word, x, y, n))
    left, top = min(p[2] for p in parts), min(p[3] for p in parts)
    w, h = max(p[2] + p[4] * 8 for p in parts) - left, max(p[3] + p[4] * 8 for p in parts) - top
    px = bytearray(w * h)
    for tile, word, x, y, n in reversed(parts):  # the first piece is in front
        for k in range(n * n):
            cx, cy = k % n, k // n
            t = tile + (n - 1 - cx if word & FLIP_X else cx) + 16 * (n - 1 - cy if word & FLIP_Y else cy)
            used.add(t)
            for i, v in enumerate(flip(art[t], word)):
                if v:
                    px[(y - top + cy * 8 + i // 8) * w + x - left + cx * 8 + i % 8] = v
    return w, h, bytes(px), used


def render(out):
    from PIL import Image

    rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    pages = {m: compose(lzss.decompress(rom, s)[0], lzss.decompress(rom, m)[0]) for s, (maps, _) in SHEETS.items()
             for m in maps}
    for e in script("pages"):
        im = Image.new("L", (WIDTH * 8, len(e["rows"]) * 16))
        for i, row in enumerate(e["rows"]):
            for c, (cell, _) in enumerate(pages[int(e["map"], 16)][row * WIDTH:(row + 2) * WIDTH]):
                im.paste(Image.frombytes("L", (8, 8), bytes(v * 85 for v in cell)), (c % WIDTH * 8, i * 16 + c // WIDTH * 8))
        im.resize((im.width * 3, im.height * 3), 0).save(out / f"{e['id']}.png")
    for e in script("labels"):
        for k, (index, base) in enumerate(e.get("sprites", [])):
            art = tiles(lzss.decompress(rom, int(e["tiles"], 16))[0], 4)
            w, h, px, _ = label(rom, art, int(index, 16), int(base, 16))
            im = Image.frombytes("L", (w, h), bytes(v * 17 for v in px))
            im.resize((w * 3, h * 3), 0).save(out / f"{e['id']}{'_' + str(k + 1) if len(e['sprites']) > 1 else ''}.png")


if __name__ == "__main__":
    if sys.argv[1:2] != ["render"] or len(sys.argv) != 3:
        sys.exit(__doc__)
    render(Path(sys.argv[2]))
