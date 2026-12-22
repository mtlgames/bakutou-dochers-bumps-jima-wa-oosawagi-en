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
           "S5": (4, 6), "S6": (9, 12), "S7": (8, 10), "S8": (3, 8), "S9": (8, 10)}
TORTURE = "P11-20"  # in the marker build this page shows every character of the font instead
BIG = ("S7", "S8", "S9")  # big letters: one sprite each, or left and right of the winner
NAME_BASES =0x2A550  # the 8 character names' tile bases, in character order (S3-1 to S3-8)
# The names wait off-screen to the right and jump back when a character is chosen ($82:A33C, SBC #$00C8). They are
# wider now, so they wait 24 px farther out: the distance, and the x of the 4 records.
NAME_PARK = {0x2A33D: 0xC8, 0x2A530: 0x110, 0x2A538: 0x180, 0x2A540: 0x110, 0x2A548: 0x180}
RECORDS = range(0x2A000, 0x2F000)  # object records in the scene code: x, y, tile base, metasprite index * 2
# BG art: id -> (rectangle to repaint, background, body, outline). `None` = no marker, needs a redraw by hand.
BG_ART = {"B1-1": ((64, 118, 128, 16), 8, 13, 2), "B2-1": None, "B3-1": ((114, 66, 28, 92), 5, 11, 1),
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
        if group(e) in BIG:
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
    special ending ends above the arrow in the 8th of 9."""
    rows, g = e["rows"], group(e)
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
    g, (body, edge) = group(e), COLOURS[group(e)]
    if g == "S6":  # the text sits on the box's glass, which phase 6 repaints by hand
        w, h, px = w0, h0, bytearray(original)
        for y in range(16, 50):
            px[y * w + box["x"]:y * w + box["x"] + box["w"]] = bytes([8]) * box["w"]
        x0, tops = box["x"], [16, 33]
        big = 1
    elif g == "S1":  # a wooden sign: its two ends, 8 px each, round a plain board
        w, h, px = box["w"] + 16, h0, bytearray()
        for y in range(h):
            row = original[y * w0:(y + 1) * w0].strip(b"\0")
            px += row[:8] + bytes([4 if y in (0, 15) else 6]) * (w - 16) + row[-8:]
        x0, tops, big, left = 8, [0], 1, -w // 2
    elif g in BIG:  # big letters, one picture per object, or left and right of the winner
        w, h, px, big = -(-w0 // 16) * 16, h0, None, 3
        px = bytearray(w * h)
        x0, tops = 0, [(h - 48) // 2]
    else:
        w = -(-max(width(line) for line in lines) // 16) * 16
        w = max(w, box["w"]) if len(e["sprites"]) == 1 and g in ("S2 stage", "S3 name") else w
        h, px, big = h0, bytearray(w * h0), 1
        x0, tops, left = 0, [0], left + (w0 - w) // 2
    if g in ("S7", "S9"):
        texts = [(lines[0][k:k + 1], 0, w)]
    elif g == "S8":
        texts = [(lines[0][:2], 0, 64), (lines[0][2:4], 152, 64)]
    else:
        room = {"S6": box["w"], "S1": w - 16}.get(g, w)
        texts = [(line, x0, room) for line in lines]
    for n, (text, x, room) in enumerate(texts):
        tw, th, bits = ink(text, big)
        if tw > room or (g not in BIG and tw > box["w"]):
            raise ValueError(f"{e['id']}: {tw} px in a box of {min(room, box['w'])}: {text!r}")
        x += 0 if box["align"] == "left" else (room - tw) // 2
        y0 = tops[n if g == "S6" else 0]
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

def art_edits(rom, marker):
    out, table = {}, boxes()
    for e in script("labels"):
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
