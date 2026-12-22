"""The English and marker builds: every string lands in its box, and what the game will read back is what was drawn."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import draw  # noqa: E402
import lzss  # noqa: E402
import pages  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="ROM absent")
BOX = {"w": 100, "x": 20, "align": "mid", "lines": 1}


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module", params=[False, True], ids=["english", "marker"])
def flag(request):
    """False: the English build, True: the marker build."""
    return request.param


@pytest.fixture(scope="module")
def built(rom, flag):
    return draw.edits(rom, flag), build.build(flag)


def drawn(cells):
    return "".join("#" if v else " " for c, _ in cells for v in c)


def test_font_has_every_character_of_a_line():
    for c in map(chr, range(0x21, 0x7F)):
        w, h, px = draw.ink(c)
        assert 1 in px, c
        # The 16-px line holds the whole glyph and its outline ($ and ` lose one outline pixel, at the top).
        assert c in "$`" or 1 not in px[:w] + px[-w:], c
    with pytest.raises(ValueError, match="not in the font"):
        draw.ink("\u30fb")


def test_a_line_wider_than_its_box_is_an_error():
    full = draw.fill("[x]", BOX["w"])
    draw.line_cells(full, BOX, draw.PLAIN)
    with pytest.raises(ValueError, match="box of 100"):
        draw.line_cells(full + "MM", BOX, draw.PLAIN)


def test_highlighted_words_get_their_own_cells():
    cells = draw.line_cells("Hold [h]L[/h] and [h]R[/h]", BOX | {"w": 200}, draw.PLAIN)
    attrs = [a for c, a in cells[:32] if any(c)]
    runs = [a for i, a in enumerate(attrs) if not i or attrs[i - 1] != a]
    assert runs == [draw.PLAIN, draw.HIGH, draw.PLAIN, draw.HIGH]


def test_every_string_has_a_box():
    boxes = draw.boxes()
    groups = {draw.group(e) for e in draw.strings()} - {"keep"}
    assert groups == boxes.keys()


def test_pages_in_the_rom_are_the_drawn_ones(rom, flag, built):
    (blocks, profiles, _, _), out = built
    refs, moved = lzss.refs(rom), {}
    for off in blocks:
        lo, bank = refs[off][0]
        moved[off] = lzss.decompress(out, (out[bank] & 0x3F) << 16 | out[lo] | out[lo + 1] << 8)[0]
    assert moved == blocks
    for sheet, (maps, _) in pages.SHEETS.items():
        for m in maps:
            want = pages.compose(lzss.decompress(rom, sheet)[0], lzss.decompress(rom, m)[0])
            draw.draw_page(rom, m, want, flag)
            if sheet == draw.PROFILES:
                got = [c for n in range(8) for c in pages.compose(profiles[n], moved[m][n * 512:n * 512 + 512])]
            else:
                got = pages.compose(moved[sheet], moved[m])
            assert drawn(got) == drawn(want), hex(m)
            assert len(moved[m]) == len(lzss.decompress(rom, m)[0])


def test_profile_hook_names_one_sheet_per_character(built):
    (_, profiles, _, _), out = built
    for n, sheet in enumerate(profiles):
        at = build.EXTRA + 0x8000 + 0x1000 * n
        assert out[at:at + len(sheet)] == sheet
    assert len(sheet).to_bytes(2, "little") in out[build.EXTRA + 0x40:build.EXTRA + 0x80]  # the size the swap copies


def test_sheets_that_grew_are_loaded_whole(rom, built):
    """No load of an edited block leaves a drawn tile behind (some originals copy a little less or more than the sheet)."""
    (blocks, _, _, _), out = built
    for m in lzss.CALL.finditer(rom[:0x30000]):
        block = (rom[m.start(2)] & 0x3F) << 16 | int.from_bytes(m[1], "little")
        size = build.SIZE.search(out, m.end(), m.end() + 0x40)
        if block in blocks and size:
            left = int.from_bytes(size[1], "little")
            # The win screen takes only the letters of the status bar's font, as in the original; it has no OUT plate.
            assert not any(blocks[block][left:]) or (block, left) == (0x0F201C, 0x900), hex(block)


def test_labels_read_back_from_the_new_metasprites(rom, flag, built):
    (blocks, _, sprites, words), out = built
    copy = out[build.SPRITES:build.SPRITES + 0x10000]
    table = draw.boxes()
    labels = [e for e in pages.script("labels") if e.get("sprites") and draw.group(e) not in ("keep", "S6")]
    art = {s: pages.tiles(blocks[s], 4) for s in {int(e["tiles"], 16) for e in labels}}
    before = {s: pages.tiles(lzss.decompress(rom, s)[0], 4) for s in art}
    for e in labels:
        sheet = int(e["tiles"], 16)
        original = before[sheet]
        for k, (index, base) in enumerate(e["sprites"]):
            left, top, w, h, px = draw.picture(rom, e, k, original, draw.english(e, table[draw.group(e)], flag),
                                               table[draw.group(e)])
            record = bytes.fromhex(base)[::-1] + (int(index, 16) * 2).to_bytes(2, "little")
            at = [a for a in words if rom[a:a + 4] == record]
            if draw.group(e) == "S3 name":
                at = [draw.NAME_BASES + 2 * int(e["id"][-1]) - 2]
            now = int.from_bytes(out[at[0]:at[0] + 2], "little") if at else int(base, 16)
            parts = pages.pieces(copy, int(index, 16))
            got = {}
            for word, x, _, y, _ in parts:
                for q in range(4):
                    cell = art[sheet][(word & 0xFF) + (now & 0x1FF) + q % 2 + q // 2 * 16]
                    got |= {(x + q % 2 * 8 + i % 8, y + q // 2 * 8 + i // 8): v for i, v in enumerate(cell) if v}
            assert got == {(left + i % w, top + i // w): v for i, v in enumerate(px) if v}, e["id"]


def shown(sheet, tilemap):
    art = pages.tiles(sheet, 4)
    words = [int.from_bytes(tilemap[i:i + 2], "little") for i in range(0, len(tilemap), 2)]
    return draw.pixels([pages.flip(art[w & 0x3FF], w) for w in words])


def test_redrawn_bg_art_changes_only_its_own_place(rom):
    """The English art, tiles reused: the picture the map names is the old one plus the drawing, nothing else."""
    area = {"B1-1": (60, 112, 208, 142), "B3-1": (110, 62, 146, 162), "B4-1": (82, 56, 174, 72),
            "B5-1": (103, 118, 152, 141)}
    assert area.keys() == draw.REDRAWN.keys()
    for e in pages.script("labels"):
        if e["id"] not in area:
            continue
        tiles, tilemap = int(e["tiles"], 16), int(e["map"], 16)
        new = draw.redraw(rom, e)
        old = shown(lzss.decompress(rom, tiles)[0], lzss.decompress(rom, tilemap)[0])
        now = shown(new[tiles], new[tilemap])
        assert now == old | draw.REDRAWN[e["id"]](old, e["en"])
        changed = [p for p in old if old[p] != now[p]]
        x0, y0, x1, y1 = area[e["id"]]
        assert changed and all(x0 <= x < x1 and y0 <= y < y1 for x, y in changed), e["id"]


def test_the_out_plate_changes_only_its_tiles(rom):
    """Status bar font: the plate keeps its shape, every other letter and digit of the sheet stays."""
    e = next(e for e in pages.script("labels") if e["id"] == "B6-1")
    art, numbers, old = draw.hud(rom, e)
    now = pages.tiles(draw.hud_edit(rom, e, e["en"])[int(e["tiles"], 16)], 2)
    assert {t for t, cell in enumerate(now) if cell != art[t]} == set(numbers)
    new = draw.out_plate(old, e["en"])
    assert {p for p, v in new.items() if v} == {p for p, v in old.items() if v}
    assert set(new.values()) == {0, 1, 2}  # no grey (3) of the old letters
    with pytest.raises(ValueError, match="box of 30"):
        draw.out_plate(old, "OUTSIDE")


def test_the_ribbon_keeps_no_trace_of_the_old_line(rom):
    """Below its shaded top edge the emptied ribbon is plain yellow, and the logo above it is whole."""
    e = next(e for e in pages.script("labels") if e["id"] == "B1-1")
    old = shown(*(lzss.decompress(rom, int(e[k], 16))[0] for k in ("tiles", "map")))
    now = old | draw.bare_ribbon(old)
    assert {now[x, y] for y in range(119, 133) for x in range(70, 198)} == {8}
    assert {now[x, y] for y in range(121, 133) for x in range(198, 210)} == {8}
    assert {now[x, 120] for x in range(198, 208)} == {8}
    for y, tip in (115, range(104, 110)), (116, range(105, 109)), (117, range(106, 108)), (118, ()):  # the logo's ッ
        assert [x for x in range(100, 112) if now[x, y] in (12, 13)] == list(tip), y


def test_the_glass_keeps_no_trace_of_the_old_letters(rom):
    e = next(e for e in pages.script("labels") if e["id"] == "S6-1")
    art = pages.tiles(lzss.decompress(rom, int(e["tiles"], 16))[0], 4)
    box = draw.boxes()["S6"]
    _, _, w, _, px = draw.picture(rom, e, 0, art, [" ", " "], box)
    assert not {px[y * w + x] for y in range(8, 54) for x in range(11, 172)} & draw.GLASS_TEXT
