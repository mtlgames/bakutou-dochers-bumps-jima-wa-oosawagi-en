"""Draw the English into the game's text pictures: pages (2bpp sheet + map), sprite labels (4bpp sheet + metasprites) and
BG art. Boxes (x, width, alignment, lines) come from script/boxes.tsv; a line that doesn't fit its box is an error.

    python -X utf8 tools/draw.py text OUT.tsv     id, group, jp, en of every drawn string (input of the skill's boxes.py)

build.py calls edits(). In marker mode every string is replaced by its id and filler up to the full width of its box.
"""
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import lzss  # noqa: E402
import pages  # noqa: E402

FONT = ROOT / "fonts" / "Jersey10-Regular.ttf"
DISPLAY = ROOT / "fonts" / "TitanOne-Regular.ttf"  # big letters and the redrawn BG art, smoothed with the art's colours
NATIVE = 56 / 3  # px size at which one font pixel is one screen pixel; only whole multiples stay sharp
BASELINE = 12  # row of a 16-px line: capitals take rows 2-11, descenders 12-13, the outline 1 more each way
PLAIN, HIGH = 0x2000, 0x2400  # map attributes: priority + palette 0 or 1
PROFILES = 0x0B614D  # the characters' profiles: one sheet per character in the English build
FILLER = "The quick brown fox jumps over the lazy dog. 0123456789 PACK MY BOX, WITH FIVE DOZEN JUGS! "

# Tiles a sheet may hold: up to the next thing in VRAM (docs/re/engine.md, VRAM room)
PAGE_ROOM = {0x03F54A: 512, 0x0B8BB6: 512, 0x0BE21B: 512}
LABEL_ROOM = {0x026E71: 256}
# Label group -> (body, outline) colour indices of its sheet's palette
COLOURS = {"S1": (15, 13), "S2 title": (1, 8), "S2 stage": (1, 8), "S3 name": (4, 2), "S3 prompt": (4, 2), "S4": (6, 8),
           "S5": (4, 6), "S6": (9, 12)}
GOLD = {"levels": [(235, 8), (185, 7), (135, 6), (85, 9)], "extrude": [(1, 1, 10), (2, 2, 10)], "edges": [11]}
GLASS_TEXT = {9, 10, 11, 12, 13}  # the colours of the Japanese on the continue box; the glass behind it has none of them
TORTURE = "P11-20"  # in the marker build this page shows every character of the font instead
BIG = ("S3 reach", "S7", "S8", "S9")  # big letters: two lines, one sprite each, or left and right of the winner
NAME_BASES =0x2A550  # the 8 character names' tile bases, in character order (S3-1 to S3-8)
# The names wait off-screen to the right and jump back when a character is chosen ($82:A33C, SBC #$00C8). They are
# wider now, so they wait 24 px farther out: the distance, and the x of the 4 records.
NAME_PARK = {0x2A33D: 0xC8, 0x2A530: 0x110, 0x2A538: 0x180, 0x2A540: 0x110, 0x2A548: 0x180}
RECORDS = range(0x2A000, 0x2F000)  # object records in the scene code: x, y, tile base, metasprite index * 2
# BG art in the marker build (the English: REDRAWN): id -> (rectangle to repaint, background, body, outline).
# `None` = no marker.
BG_ART = {"B1-1": ((63, 118, 140, 16), 8, 13, 2), "B2-1": None, "B3-1": ((114, 66, 28, 92), 5, 11, 1),
          "B4-1": ((82, 57, 92, 14), 9, 12, 10), "B5-1": ((102, 114, 52, 28), 14, 9, 10)}


# ---- text -> pixels

@lru_cache(maxsize=None)
def font(scale):
    return ImageFont.truetype(str(FONT), NATIVE * scale)


def width(text, scale=1):
    """Pixels from the left outline to the right one."""
    return int(font(scale).getlength(text)) + 2


@lru_cache(maxsize=None)
def in_font(char):
    return char == " " or bytes(font(1).getmask(char)) != bytes(font(1).getmask("\uffff"))


def ink(text, scale=1):
    """(width, height, pixels) of one line: 1 = body, 2 = outline, 0 = clear."""
    if lost := [c for c in text if not in_font(c)]:
        raise ValueError(f"not in the font: {lost}")
    w, h = width(text, scale), 16 * scale
    im = Image.new("1", (w, h))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((1, BASELINE * scale), text, font=font(scale), fill=1, anchor="ls")
    body = [bool(v) for v in im.getdata()]

    def on(x, y):
        return 0 <= x < w and 0 <= y < h and body[y * w + x]
    return w, h, bytes(1 if body[y * w + x] else 2 if on(x - 1, y) or on(x + 1, y) or on(x, y - 1) or on(x, y + 1) else 0
                       for y in range(h) for x in range(w))


def lettering(text, w, h):
    """(width, {(x, y): coverage 1-255}) of a line in the display font: its ink h px tall and at most w px wide."""
    face = ImageFont.truetype(str(DISPLAY), 400)
    left, top, right, bottom = face.getbbox(text)
    im = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(im).text((-left, -top), text, font=face, fill=255)
    w = min(w, round(im.width * h / im.height))
    return w, {(i % w, i // w): v for i, v in enumerate(im.resize((w, h), Image.Resampling.BOX).getdata()) if v}


def shaded(coverage, levels, extrude=(), edges=()):
    """{(x, y): colour}: the first level (least coverage, colour) a pixel reaches, then copies of the body behind it at
    (dx, dy, colour), then one outline pixel per colour in `edges`, from the inside out."""
    out = {p: next(c for least, c in levels if v >= least) for p, v in coverage.items() if v >= levels[-1][0]}
    body = list(out)
    for dx, dy, colour in extrude:
        for x, y in body:
            out.setdefault((x + dx, y + dy), colour)
    for colour in edges:
        for x, y in list(out):
            for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                out.setdefault(p, colour)
    return out


@lru_cache(maxsize=None)
def fill(text, room):
    """The id, then as much filler as the box takes."""
    line = text
    for c in " " + FILLER * 3:
        if width(line + c) > room:
            break
        line += c
    return line.rstrip()


# ---- boxes and strings

def boxes():
    """group -> {w, shot, x, align, lines}"""
    out = {}
    for line in (ROOT / "script/boxes.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            group, _, w, shot, _, x, align, lines = line.split("\t")
            out[group] = {"w": int(w), "shot": shot, "x": int(x), "align": align, "lines": int(lines)}
    return out


def group(e):
    """The box a string is drawn in. "keep" = already English, its art stays."""
    return e.get("box") or e["id"].split("-")[0]


def strings():
    return [e for name in ("pages", "labels") for e in script(name)]


@lru_cache(maxsize=None)
def script(name):
    return pages.script(name)


def english(e, box, marker):
    """The lines to draw, or None to leave the original art."""
    if group(e) == "keep":
        return None
    if marker:
        if group(e) in BIG or "hud" in e:  # the id alone just fits
            return [e["id"]]
        if e["id"] == TORTURE:
            return [f"[{TORTURE}]", *("".join(map(chr, range(a, min(a + 24, 127)))).strip() for a in range(32, 127, 24)),
                    "Two  spaces,   three; 'q' \"dq\"", "Illicit, jiggly: gypsy (fjord)?"]
        return [fill(f"[{e['id']}]", box["w"] // (2 if group(e) == "P10 end" else 1))] * box["lines"]
    return e["en"].split("\n") if e["en"] else None


# ---- pages

def runs(line):
    """[(text, highlighted)] of a line with [h]...[/h] marks."""
    out, high = [], False
    for part in re.split(r"(\[/?h\])", line):
        if part in ("[h]", "[/h]"):
            high = part == "[h]"
        elif part:
            out.append((part, high))
    return out


def line_cells(line, box, attr, scale=1):
    """The 32 x 2*scale map cells of one line. Runs in another palette start on a new cell."""
    parts, x, before = [], 0, ""
    for text, high in runs(line):
        if parts:
            x = -(-(x + 3 * (before[-1] == " " or text[0] == " ")) // 8) * 8
        w, h, px = ink(text.strip(), scale)
        parts.append((x, w, px, HIGH if high else attr))
        x, before = x + w, text
    total = parts[-1][0] + parts[-1][1]
    if total > box["w"]:
        raise ValueError(f"{total} px in a box of {box['w']}: {line!r}")
    left = box["x"] + {"left": 0, "mid": (box["w"] - total) // 2, "right": box["w"] - total}[box["align"]]
    if len(parts) > 1:
        left = max(-(-box["x"] // 8), left // 8) * 8
    rows = 16 * scale
    canvas, attrs = bytearray(256 * rows), [0] * 32
    for x, w, px, a in parts:
        for y in range(rows):
            canvas[y * 256 + left + x:y * 256 + left + x + w] = px[y * w:y * w + w].replace(b"\2", b"\3")
        for c in range((left + x) // 8, (left + x + w - 1) // 8 + 1):
            attrs[c] = a
    cells = []
    for r in range(rows // 8):
        for c in range(32):
            cell = b"".join(bytes(canvas[(r * 8 + y) * 256 + c * 8:][:8]) for y in range(8))
            cells.append((cell, attrs[c] if any(cell) else 0))
    return cells


def line_rows(e, n):
    """Map rows for n lines: the original ones, else from the first one down; the rules are centred in their 8 rows, the
    special ending ends above the arrow in the 8th of 9; the title warnings, wider now, go below the ribbon's tails."""
    rows, g = e["rows"], group(e)
    if g == "P2":
        return [rows[0] + 2]
    if n == len(rows) or g == "P10 end":
        return rows[:n]
    start = {"P3": rows[0] // 8 * 8 + 4 - n, "P8": rows[0] // 9 * 9 + 6 - 2 * n}.get(g, rows[0])
    return [start + 2 * i for i in range(n)]


def draw_page(rom, map_block, cells, marker):
    """Replace the drawn lines of one map in place. Returns True if anything changed."""
    table, blank, changed = boxes(), (bytes(64), 0), False
    for e in script("pages"):
        if int(e["map"], 16) != map_block:
            continue
        box = table.get(group(e))
        lines = english(e, box, marker)
        if lines is None:
            continue
        if len(lines) > box["lines"]:
            raise ValueError(f"{e['id']}: {len(lines)} lines in a box of {box['lines']}")
        first = e["rows"][0] * 32
        attr = PLAIN if "[h]" in e["jp"] else next(a for c, a in cells[first:first + 64] if any(c))
        for row in e["rows"]:
            cells[row * 32:(row + 2) * 32] = [blank] * 64
        scale = 2 if group(e) == "P10 end" else 1
        for line, row in zip(lines, line_rows(e, len(lines)), strict=True):
            try:
                new = line_cells(line, box, attr, scale)
            except ValueError as err:
                raise ValueError(f"{e['id']}: {err}") from None
            if any(any(c) for c, _ in cells[row * 32:row * 32 + len(new)]):
                raise ValueError(f"{e['id']}: row {row} already holds text")
            cells[row * 32:row * 32 + len(new)] = new
        changed = True
    return changed


def page_edits(rom, marker):
    """({block: data}, the 8 profile sheets or None)"""
    out, profiles = {}, None
    for sheet_block, (maps, _) in pages.SHEETS.items():
        sheet = lzss.decompress(rom, sheet_block)[0]
        screens = [pages.compose(sheet, lzss.decompress(rom, m)[0]) for m in maps]
        if not any([draw_page(rom, m, cells, marker) for m, cells in zip(maps, screens)]):
            continue
        keep = pages.kept(sheet_block, sheet)
        try:
            if sheet_block == PROFILES:
                packed = [pages.pack([screens[0][i:i + 256]], keep) for i in range(0, 2048, 256)]
                size = max(len(s) for s, _ in packed)
                profiles = [s.ljust(size, b"\0") for s, _ in packed]
                out[maps[0]] = b"".join(m[0] for _, m in packed)
                out[sheet_block] = profiles[0]
            else:
                out[sheet_block], packed = pages.pack(screens, keep, PAGE_ROOM.get(sheet_block, 1024))
                out |= dict(zip(maps, packed))
        except ValueError as err:
            raise ValueError(f"sheet {sheet_block:06X}: {err}") from None
    return out, profiles


# ---- sprite labels

def metasprite(parts):
    """[(tile number relative to the base, x, y)] of 16x16 pieces -> its bytes in the ROM."""
    out = bytearray([len(parts)])
    for rel, x, y in parts:
        if not 0 <= rel < 256:
            raise ValueError(f"tile {rel} is out of the base's reach")
        out += (0x100 | rel).to_bytes(2, "little") + bytes(v & 0xFF for v in (x, -x - 16, y, -y - 16))
    return bytes(out)


def picture(rom, e, k, art, lines, box):
    """(left, top, width, height, pixels) of the English label, in the metasprite's own coordinates."""
    index, base = (int(v, 16) for v in e["sprites"][k])
    parts = pages.pieces(rom, index)
    left, top = min(p[1] for p in parts), min(p[3] for p in parts)
    w0, h0, original, _ = pages.label(rom, art, index, base)
    g = group(e)
    if g in BIG:  # big letters: one a picture, or half the word left and half right of the winner
        w, h = -(-w0 // 16) * 16, h0
        px, half = bytearray(w * h), len(lines[0]) // 2
        if g == "S3 reach":  # red letters, a white edge and a dark one, as in the original
            for n, text in enumerate(lines):
                tw, cover = lettering(text, w - 4, 12)
                for (i, j), v in shaded(cover, [(110, 4)], edges=[1, 3]).items():
                    px[((h - 16 * len(lines)) // 2 + 16 * n + 2 + j) * w + (w - tw) // 2 + i] = v
            return left, top, w, h, bytes(px)
        words = [(lines[0][:half], 0, 64), (lines[0][half:], 160, 64)] if g == "S8" else [(lines[0][k:k + 1], 0, w0)]
        for text, x, room in words:
            if g == "S8":  # bands of four colours, as in the original
                tw, cover = lettering(text, room - 6, 38)
                art = {(i, j): (3, 4, 5, 6)[(2 * i + j) // 12 % 4] if v == 3 else v
                       for (i, j), v in shaded(cover, [(110, 3)], edges=[2, 1]).items()}
            else:
                tw, cover = lettering(text, room - 8, 48)
                art = shaded(cover, **GOLD)
            y0 = (h - (38 if g == "S8" else 50)) // 2
            for (i, j), v in art.items():
                px[(y0 + j) * w + x + (room - tw) // 2 + i] = v
        return left, top, w, h, bytes(px)
    body, edge = COLOURS[g]
    if g == "S6":  # the text sits on glass with stripes at 45 degrees: they go on across the old letters and their glow
        w, h, px = w0, h0, bytearray(original)
        glass = [(x, y) for y in range(8, 54) for x in range(11, 172)]
        letters = {p for p in glass if original[p[1] * w + p[0]] in GLASS_TEXT}
        letters |= {(x + i, y + j) for x, y in letters for i in range(-3, 4) for j in range(-3, 4)}
        stripes = {}
        for x, y in glass:
            if (x, y) not in letters:
                stripes.setdefault(x + y, Counter())[original[y * w + x]] += 1
        for x, y in letters.intersection(glass):
            px[y * w + x] = stripes[x + y].most_common(1)[0][0]
        x0, tops = box["x"], [16, 33]
    elif g == "S1":  # a wooden sign: its two ends, 8 px each, round a plain board
        w, h, px = box["w"] + 16, h0, bytearray()
        for y in range(h):
            row = original[y * w0:(y + 1) * w0].strip(b"\0")
            px += row[:8] + bytes([4 if y in (0, 15) else 6]) * (w - 16) + row[-8:]
        x0, tops, left = 8, [0], -w // 2
    else:
        w = -(-max(width(line) for line in lines) // 16) * 16
        w = max(w, box["w"]) if len(e["sprites"]) == 1 and g in ("S2 stage", "S3 name") else w
        h, px = h0, bytearray(w * h0)
        x0, tops, middle = 0, [0], left + w0 // 2
        if g == "S5":  # these sprites have blank tiles at one end: the middle is that of the letters
            xs = [left + i % w0 for i, v in enumerate(original) if v]
            middle = (min(xs) + max(xs) + 1) // 2
        left = middle - w // 2
    room = {"S6": box["w"], "S1": w - 16}.get(g, w)
    for text, y0 in zip(lines, tops, strict=True):
        tw, _, bits = ink(text)
        if tw > min(room, box["w"]):
            raise ValueError(f"{e['id']}: {tw} px in a box of {min(room, box['w'])}: {text!r}")
        x = x0 + (0 if box["align"] == "left" else (room - tw) // 2)
        for i, v in enumerate(bits):
            y = y0 + i // tw
            if v and y < h:
                px[y * w + x + i % tw] = body if v == 1 else edge
    return left, top, w, h, bytes(px)


def in_place(rom, e, art, px, w):
    """Write a repainted label back into the tiles it is made of."""
    index, base = (int(v, 16) for v in e["sprites"][0])
    parts = pages.pieces(rom, index)
    left, top = min(p[1] for p in parts), min(p[3] for p in parts)
    done = {}
    for word, x, _, y, _ in parts:
        for k in range(4):
            t = (word & 0xFF) + (base & 0x1FF) + k % 2 + k // 2 * 16
            at = (y - top + k // 2 * 8) * w + x - left + k % 2 * 8
            cell = b"".join(px[at + r * w:at + r * w + 8] for r in range(8))
            if done.setdefault(t, cell) != cell:
                raise ValueError(f"{e['id']}: tile {t:03X} shows twice with different pixels")
            art[t] = cell


def label_edits(rom, marker):
    """({sheet block: data}, {metasprite index: bytes}, {ROM offset: new tile base word})"""
    table, sheets, sprites, words = boxes(), {}, {}, {}
    todo = {}
    for e in script("labels"):
        if e.get("sprites") and (lines := english(e, table.get(group(e)), marker)) is not None:
            todo.setdefault(int(e["tiles"], 16), []).append((e, lines))
    for sheet_block, labels in todo.items():
        art = dict(enumerate(pages.tiles(lzss.decompress(rom, sheet_block)[0], 4)))
        original, count = list(art.values()), len(art)

        def used(entries):
            return {t for e in entries for i, b in e["sprites"] for t in pages.label(rom, original, int(i, 16), int(b, 16))[3]}
        same = [e for e in script("labels") if e.get("sprites") and int(e["tiles"], 16) == sheet_block]
        old = used(e for e, _ in labels) - used(e for e in same if e not in [x for x, _ in labels])
        pictures = []
        for e, lines in labels:
            for k in range(len(e["sprites"])):
                pic = picture(rom, e, k, original, lines, table[group(e)])
                if group(e) == "S6":
                    in_place(rom, e, art, pic[4], pic[2])
                    old = set()
                else:
                    pictures.append((e, k, pic))
        for t in old:
            art[t] = bytes(64)
        room = LABEL_ROOM.get(sheet_block, 512)
        # Free 16x16 blocks, by row of 8: past the end of the sheet first, then where the Japanese was.
        free = [[t for t in range(row, row + 16, 2)
                 if all(q in old or q >= count for q in (t, t + 1, t + 16, t + 17))] for row in range(0, room, 32)]
        free = [r for r in free if r and r[0] >= count] + [r for r in free if r and r[0] < count]

        def take(n):
            """n blocks side by side in one row."""
            for row in free:
                for i in range(len(row) - n + 1):
                    if row[i + n - 1] - row[i] == 2 * (n - 1):
                        got = row[i:i + n]
                        del row[i:i + n]
                        return got
            raise ValueError(f"sheet {sheet_block:06X}: no {n} free blocks left")

        # Widest first: all pieces of one label must lie within 256 tiles.
        for e, k, (left, top, w, h, px) in sorted(pictures, key=lambda p: -p[2][2]):
            blocks = [(x, y) for y in range(0, h, 16) for x in range(0, w, 16)
                      if any(any(px[(y + r) * w + x:(y + r) * w + x + 16]) for r in range(16))
                      or group(e) in ("S2 stage", "S3 name")]  # these share one metasprite, so all have every piece
            got = [t for i in range(0, len(blocks), 8) for t in take(len(blocks[i:i + 8]))] if h == 16 else \
                [take(1)[0] for _ in blocks]
            for (x, y), t in zip(blocks, got, strict=True):
                for q in range(4):
                    at = (y + q // 2 * 8) * w + x + q % 2 * 8
                    art[t + q % 2 + q // 2 * 16] = b"".join(px[at + r * w:at + r * w + 8] for r in range(8))
            index, base = (int(v, 16) for v in e["sprites"][k])
            tile = base & 0x1FF
            if group(e) in ("S2 stage", "S3 name") or not all(0 <= t - tile < 256 for t in got):
                tile = min(got)
                word = (base & 0xFE00 | tile).to_bytes(2, "little")
                old_record = base.to_bytes(2, "little") + (index * 2).to_bytes(2, "little")
                sites = [a for a in RECORDS if rom[a:a + 4] == old_record]
                if group(e) == "S3 name":
                    sites.append(NAME_BASES + 2 * (int(e["id"].split("-")[1]) - 1))
                    for a, x in NAME_PARK.items():
                        if rom[a:a + 2] != x.to_bytes(2, "little"):
                            raise ValueError(f"{a:06X} is not the names' x")
                        words[a] = (x + 24).to_bytes(2, "little")
                if not sites:
                    raise ValueError(f"{e['id']}: no record to move its tiles")
                words |= dict.fromkeys(sites, word)
            new = metasprite([(t - tile, left + x, top + y) for (x, y), t in zip(blocks, got)])
            if sprites.setdefault(index, new) != new:
                raise ValueError(f"{e['id']}: another shape than the labels that share metasprite {index:03X}")
        sheets[sheet_block] = pages.untiles([art.get(t, bytes(64)) for t in range(max(art) + 1)], 4)
    return sheets, sprites, words


# ---- BG art

def around(x, y, eight=False):
    return [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (eight or not (i and j))]


def patches(points):
    """Groups of touching pixels, corners included."""
    left = set(points)
    while left:
        todo, found = [left.pop()], set()
        while todo:
            p = todo.pop()
            found.add(p)
            todo += (near := left.intersection(around(*p, eight=True)))
            left -= near
        yield found


def bare_ribbon(old):
    """B1: what changes when the black letters and their soft edges leave the yellow ribbon. The logo that hangs over
    it stays (down to row 117; only the top of one letter, at x 116-134, starts above that)."""
    area = [(x, y) for y in range(112, 137) for x in range(60, 208)]
    new = {(x, y): 8 for x, y in area if old[x, y] in (12, 13) and (y > 117 or y > 115 and 116 <= x <= 134)}
    # Two bits are no patch of their own below: the soft edge of ぎ's last dot touches the ribbon's edge, and the ring
    # of プ touches the tip of the logo's ッ (x 105-108 in row 116, 106-107 in row 117).
    new |= {(x, y): 8 for y in range(120, 126) for x in range(200, 207)}
    new |= dict.fromkeys([(103, 116), (104, 116), (102, 117), (103, 117), (104, 117), (105, 117)], 8)
    now = old | new
    for patch in patches(p for p in area if now[p] != 8):
        if len(patch) < 30:
            new |= dict.fromkeys(patch, 8)
    return new


def ribbon(old, text):
    """B1: the new line follows the curve of the emptied ribbon."""
    new = bare_ribbon(old)
    w, cover = lettering(text, boxes()["B1"]["w"], 15)
    for (x, y), v in shaded(cover, [(140, 13), (90, 5), (45, 6)]).items():
        x += 133 - w // 2
        new[x, y + 116 + round(5.5 * ((x - 132) / 72) ** 2)] = v
    return new


def star_heading(old, text):
    """B3: letters from top to bottom between the portraits. The two portrait columns are the same picture 112 px apart,
    so what the old heading hid on the right of one column still shows on the right of the other."""
    new = {(x, y): old[x + (112 if x < 128 else -112), y] for y in range(62, 162) for x in range(110, 146)}
    for n, letter in enumerate(text):
        w, cover = lettering(letter, 26, 19)
        art = shaded(cover, [(110, 11)], extrude=[(0, 1, 12), (0, 2, 3)], edges=[5])
        new |= {(128 - w // 2 + x, 67 + 23 * n + y): v for (x, y), v in art.items()}
    return new


def plate(old, text):
    """B4: the flat plate over the password."""
    w, _, bits = ink(text)
    new = {(x, y): 9 for y in range(57, 71) for x in range(82, 174)}
    return new | {(128 - w // 2 + i % w, 56 + i // w): 12 if v == 1 else 10 for i, v in enumerate(bits) if v}


def podium(old, text):
    """B5: gold letters on the red cloth."""
    new = {(x, y): 14 for y in range(118, 141) for x in range(103, 152)}
    w, _, bits = ink(text)
    tall = {(i % w, 2 * (i // w) + k): 255 for i, v in enumerate(bits) if v == 1 for k in (0, 1)}
    art = shaded(tall, [(255, 9)], extrude=[(0, 1, 10)])
    return new | {(128 - w // 2 + x, 116 + y): v for (x, y), v in art.items()}


def out_plate(old, text):
    """B6: {(x, y): colour} of the 32x16 plate in the status bar, near-white (2; 3 is grey) on blue; the original's shape."""
    w, _, bits = ink(text)
    if w > boxes()["B6"]["w"]:
        raise ValueError(f"B6-1: {w} px in a box of {boxes()['B6']['w']}: {text!r}")
    new = {p: min(v, 1) for p, v in old.items()}
    return new | {(16 - w // 2 + i % w, 1 + i // w): 2 for i, v in enumerate(bits) if v == 1}


def hud(rom, e):
    """(tiles of the status bar's 2bpp font, numbers of the plate's 4 x 2 tiles, its pixels)"""
    art = pages.tiles(lzss.decompress(rom, int(e["tiles"], 16))[0], 2)
    numbers = range(int(e["hud"], 16), int(e["hud"], 16) + 8)
    return art, numbers, {(c % 4 * 8 + i % 8, c // 4 * 8 + i // 8): v for c, t in enumerate(numbers)
                          for i, v in enumerate(art[t])}


def hud_edit(rom, e, text):
    art, numbers, old = hud(rom, e)
    new = out_plate(old, text)
    for c, t in enumerate(numbers):
        art[t] = bytes(new[c % 4 * 8 + i % 8, c // 4 * 8 + i // 8] for i in range(64))
    return {int(e["tiles"], 16): pages.untiles(art, 2)}


REDRAWN = {"B1-1": ribbon, "B3-1": star_heading, "B4-1": plate, "B5-1": podium}


def pixels(cells):
    """{(x, y): colour} of a 32-cell-wide picture."""
    return {(c % 32 * 8 + i % 8, c // 32 * 8 + i // 8): v for c, cell in enumerate(cells) for i, v in enumerate(cell)}


def redraw(rom, e):
    """{block: data} of one BG picture in English. New tiles take the numbers the old ones no longer need."""
    tiles_at, map_at = int(e["tiles"], 16), int(e["map"], 16)
    art, tilemap = pages.tiles(lzss.decompress(rom, tiles_at)[0], 4), bytearray(lzss.decompress(rom, map_at)[0])
    words = [int.from_bytes(tilemap[i:i + 2], "little") for i in range(0, len(tilemap), 2)]
    cells = [bytearray(pages.flip(art[w & 0x3FF], w)) for w in words]
    old, touched = pixels(cells), set()
    for (x, y), v in REDRAWN[e["id"]](old, e["en"]).items():
        if old[x, y] != v:
            c = y // 8 * 32 + x // 8
            cells[c][y % 8 * 8 + x % 8] = v
            touched.add(c)
    stay = {w & 0x3FF for c, w in enumerate(words) if c not in touched}
    free = sorted({words[c] & 0x3FF for c in touched} - stay)
    known = {}
    for c in sorted(touched):
        cell = bytes(cells[c])
        if cell not in known:
            if free:
                art[number := free.pop(0)] = cell
            else:
                number = len(art)
                art.append(cell)
            known[cell] = number
        tilemap[c * 2:c * 2 + 2] = (words[c] & 0x3C00 | known[cell]).to_bytes(2, "little")
    return {tiles_at: pages.untiles(art, 4), map_at: bytes(tilemap)}


def art_edits(rom, marker):
    out, table = {}, boxes()
    for e in script("labels"):
        if not marker and e["en"] and e["id"] in REDRAWN:
            out |= redraw(rom, e)
        if "hud" in e and (lines := english(e, table[group(e)], marker)):
            out |= hud_edit(rom, e, lines[0])
        spec = BG_ART.get(e["id"])
        if not spec or not marker:
            continue
        (x0, y0, w, h), back, body, edge = spec
        box, tiles_at, map_at = table[group(e)], int(e["tiles"], 16), int(e["map"], 16)
        art, tilemap = pages.tiles(lzss.decompress(rom, tiles_at)[0], 4), bytearray(lzss.decompress(rom, map_at)[0])
        px = {(x, y): back for y in range(y0, y0 + h) for x in range(x0, x0 + w)}
        text = f"[{e['id']}]" if box["w"] < 100 else fill(f"[{e['id']}]", box["w"])
        lines = list(e["id"]) if e["id"] == "B3-1" else [text]
        for n, line in enumerate(lines):
            tw, _, bits = ink(line)
            for i, v in enumerate(bits):
                at = (x0 + (w - tw) // 2 + i % tw, y0 + (h - 16 * len(lines)) // 2 + n * 16 + i // tw)
                if v and at in px:
                    px[at] = body if v == 1 else edge
        for r in range(y0 // 8, (y0 + h - 1) // 8 + 1):
            for c in range(x0 // 8, (x0 + w - 1) // 8 + 1):
                at = (r * 32 + c) * 2
                word = tilemap[at] | tilemap[at + 1] << 8
                old = pages.flip(art[word & 0x3FF], word)
                art.append(bytes(px.get((c * 8 + i % 8, r * 8 + i // 8), old[i]) for i in range(64)))
                tilemap[at:at + 2] = (word & 0x3C00 | len(art) - 1).to_bytes(2, "little")
        out |= {tiles_at: pages.untiles(art, 4), map_at: bytes(tilemap)}
    return out


@lru_cache(maxsize=None)  # the tests ask twice; nobody changes the result
def edits(rom, marker=False):
    """Everything build.py writes: blocks, profile sheets, metasprites, tile base words."""
    blocks, profiles = page_edits(rom, marker)
    sheets, sprites, words = label_edits(rom, marker)
    art = art_edits(rom, marker)
    if twice := [f"{b:06X}" for b, n in Counter([*blocks, *sheets, *art]).items() if n > 1]:
        raise ValueError(f"blocks edited twice: {twice}")
    return blocks | sheets | art, profiles, sprites, words


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "text":
        sys.exit(__doc__)
    rows = ["\t".join([e["id"], group(e), *(e[k].replace("[h]", "").replace("[/h]", "").replace("\n", "\\n")
                                            for k in ("jp", "en"))]) for e in strings() if group(e) != "keep"]
    Path(sys.argv[2]).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} strings")


if __name__ == "__main__":
    main()
