"""Compose every screen offline: load its blocks into a fake VRAM, render each tilemap (and WRAM text page) as PNG.

python -X utf8 tools/re/screens.py OUT   (reads work/loads.txt from loads.py; greyscale)
Names: <first load site>_<block>_<bg layer or page>.png. A table load renders every entry of its table; the tiles of
its first entry stay in VRAM. Needs Pillow.
"""
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from lzss import TABLES, decompress  # noqa: E402

rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def sources(bank, src):
    if re.fullmatch(r"\w{4}", src):
        return [(int(bank, 16) & 0x3F) << 16 | int(src, 16)]
    m = re.fullmatch(r"\[82(\w{4}),x\]", src)
    if m and 0x20000 + int(m[1], 16) in TABLES:
        t = 0x20000 + int(m[1], 16)
        return [int.from_bytes(rom[t + i * 4:t + i * 4 + 3], "little") & 0x3FFFFF for i in range(TABLES[t])]
    if m := re.fullmatch(r"\[CE(\w{4}),x\]", src):  # stage records, 18 bytes each
        col = int(m[1], 16)
        recs = [int.from_bytes(rom[0xE0000 + r * 18 + col:][:2], "little") for r in range(48)]
        return sorted({(int(bank, 16) & 0x3F) << 16 | v for v in recs if v})
    return []


groups, prev = [], 0
inits = [m.start() for m in re.finditer(rb"\x8d\x05\x21", rom[:0x30000]) if m.start() >= 0x20000]
for line in (ROOT / "work/loads.txt").read_text().splitlines():
    m = re.match(r"(\w+) (\w\w):(\S+)\s+vram=(\S+) n=(\S+)", line)
    site = 0x20000 + (int(m[1], 16) & 0xFFFF)
    if not groups or site - prev > 0x200 or any(prev < i < site for i in inits):
        groups.append([])
    prev = site
    groups[-1].append((site, sources(m[2], m[3]), int(m[4], 16), int(m[5], 16)))


def png(vram, data, tile_at, bpp, name):
    cells = [data[i] | data[i + 1] << 8 for i in range(0, len(data) - 1, 2)]
    size = bpp * 8
    w, h = 256, len(cells) // 32 * 8
    shade = 255 // ((1 << bpp) - 1)
    px = bytearray(w * h)
    for n, c in enumerate(cells[: w * h // 64]):
        t = tile_at + (c & 0x3FF) * size
        cell = vram[t:t + size].ljust(size, b"\0")
        for y in range(8):
            sy = 7 - y if c & 0x8000 else y
            planes = [cell[sy * 2 + p % 2 + p // 2 * 16] for p in range(bpp)]
            for x in range(8):
                bit = x if c & 0x4000 else 7 - x
                v = sum((pl >> bit & 1) << p for p, pl in enumerate(planes))
                px[(n // 32 * 8 + y) * w + n % 32 * 8 + x] = v * shade
    if any(px):
        Image.frombytes("L", (w, h), bytes(px)).save(out / name)


for g in groups:
    first = g[0][0]
    start = max([i for i in inits if i < first], default=first)
    code = rom[start - 8:first]

    def reg(r):
        hits = re.findall(rb"\xa9(.)\x8d" + bytes([r]) + rb"\x21", code, re.S)
        return hits[0][0] if hits else 0
    sc = [(reg(r) & 0xFC) << 8 for r in (7, 8, 9)]
    bases = [(reg(0x0B) & 15) * 0x2000, (reg(0x0B) >> 4) * 0x2000, (reg(0x0C) & 15) * 0x2000]
    vram, maps = bytearray(0x10000), []
    for site, offs, dest, n in g:
        for k, off in enumerate(offs):
            try:
                data, _ = decompress(rom, off)
            except (ValueError, IndexError) as e:
                print(f"{site:06X} {off:06X}: {e}")
                continue
            if dest >= 0:
                data = data[:n] if n > 0 else data
                if k == 0:
                    vram[dest * 2:dest * 2 + len(data)] = data
            maps.append((off, dest, data))
    del vram[0x10000:]
    print(f"{first:06X} mode={reg(5):02X} sc={[hex(s) for s in sc]} bases={[hex(b) for b in bases]}",
          " ".join(f"{o:06X}@{d:04X}" for o, d, _ in maps))
    for off, dest, data in maps:
        if dest < 0:
            png(vram, data, bases[2], 2, f"{first:06X}_{off:06X}_page.png")
            if len(data) % 0x800 == 0:
                png(vram, data, bases[0], 4, f"{first:06X}_{off:06X}_page4.png")
            continue
        for bg in range(3):
            if sc[bg] and sc[bg] <= dest < sc[bg] + 0x800 and dest >= 0x5800:
                png(vram, data, bases[bg], 2 if bg == 2 else 4, f"{first:06X}_{off:06X}_bg{bg + 1}.png")
