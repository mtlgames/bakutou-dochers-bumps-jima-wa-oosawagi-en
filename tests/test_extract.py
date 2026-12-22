"""script/ covers every text page and label, and pages survive picture -> sheet + map -> picture."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import lzss  # noqa: E402
import pages  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="ROM absent")
W = pages.WIDTH


@pytest.fixture(scope="module")
def block():
    rom = build.SRC.read_bytes()
    return lambda off: lzss.decompress(rom, off)[0]


@pytest.fixture(scope="module")
def cells(block):
    return {m: pages.compose(block(s), block(m)) for s, (maps, _) in pages.SHEETS.items() for m in maps}


@pytest.fixture(scope="module")
def lines():
    """{map: [(top row, text line, entry)]}; a line is 2 rows high."""
    found = {}
    for e in pages.script("pages"):
        text = e["jp"].split("\n")
        if e["id"] == "P10-6D":  # one line of 32-px letters
            text *= 2
        assert len(text) == len(e["rows"]), e["id"]
        found.setdefault(int(e["map"], 16), []).extend(zip(e["rows"], text, [e] * len(text)))
    return found


def test_tile_codec_roundtrips(block):
    sheets = {(s, 2) for s in pages.SHEETS} | {(int(e["tiles"], 16), 2 if "hud" in e else 4)
                                                 for e in pages.script("labels")}
    for off, bpp in sheets:
        assert pages.untiles(pages.tiles(block(off), bpp), bpp) == block(off), hex(off)


def test_pages_survive_repacking(block, cells):
    for off, (maps, keep) in pages.SHEETS.items():
        fixed = pages.kept(off, block(off))
        sheet, packed = pages.pack([cells[m] for m in maps], fixed)
        assert [pages.compose(sheet, p) for p in packed] == [cells[m] for m in maps], hex(off)
        assert pages.kept(off, sheet) == fixed
        assert len(sheet) <= len(block(off))


def test_every_drawn_row_is_in_one_entry(cells, lines):
    assert lines.keys() == cells.keys()
    for m, page in cells.items():
        drawn = {r for r in range(len(page) // W) if any(any(c) for c, _ in page[r * W:r * W + W])}
        listed = [r + k for row, _, _ in lines[m] for r, k in ((row, 0), (row, 1))]
        assert len(listed) == len(set(listed)), hex(m)
        assert drawn == set(listed), hex(m)


def test_highlights_match_the_palettes(cells, lines):
    for m in (0x016EE3, 0x017238, 0x0BF455):
        for row, text, e in lines[m]:
            if e["id"] == "P10-6D":
                continue
            drawn = [a >> 10 & 7 for c, a in cells[m][row * W + W:row * W + 2 * W] if any(c)]
            runs = [p for i, p in enumerate(drawn) if not i or drawn[i - 1] != p]
            marked = [int(s.startswith("[h]")) for s in re.findall(r"\[h\].*?\[/h\]|[^\[]+", text)]
            assert runs == marked, (e["id"], text)


def test_one_glyph_is_one_character(cells, lines):
    """The 16-px font reuses its glyphs, so a picture read as two different characters is a transcription error."""
    read = {}
    for m in (0x0C1B47, 0x0B72F4, 0x0BFB31, 0x016EE3, 0x017238, 0x0C7789):
        for row, text, e in lines[m]:
            text = re.sub(r"\[/?h\]", "", text)
            half = [[c for c, _ in cells[m][r * W:r * W + W]] + [bytes(64)] for r in (row, row + 1)]
            ink = [c for c in range(W) if any(half[0][c]) or any(half[1][c])]
            # the first glyph may leave its left cell empty
            left = next(x for x in (ink[0], ink[0] - 1) if (ink[-1] - x) // 2 + 1 == len(text))
            for k, ch in enumerate(text):
                glyph = tuple(h[left + 2 * k + c] for h in half for c in (0, 1))
                assert read.setdefault(glyph, ch) == ch, (e["id"], ch, read[glyph])
    assert len(read) > 200


def test_window_tables(lines):
    """The windows in docs/re/text.md: table values, and no line crosses a window's edge."""
    rom = build.SRC.read_bytes()

    def table(at, n):
        return [rom[a] | rom[a + 1] << 8 for a in range(at, at + n * 2, 2)]
    assert table(0x2AF88, 8) == [n * 0x200 for n in range(8)]
    assert table(0x2B50E, 8) == [0xF000 + n * 0x200 for n in range(8)]
    assert table(0x2D9C7, 4) == [n * 0x240 for n in range(4)]
    assert table(0x2DCE1, 8) == [n * 0x800 for n in range(8)]
    assert {a // 64 for a in table(0x2D9A7, 14)} == {row for row, *_ in lines[0x0BFB31] if row >= 12}
    for m, height in ((0x0C1B47, 8), (0x0B72F4, 8), (0x016EE3, 9), (0x0BF455, 32), (0x0C7789, 32)):
        for row, _, e in lines[m]:
            assert row // height == (row + 1) // height == e["rows"][0] // height, e["id"]


def test_labels_draw_from_their_sheet(block):
    rom = build.SRC.read_bytes()
    for e in pages.script("labels"):
        art = pages.tiles(block(int(e["tiles"], 16)), 4)
        assert len({"sprites", "map", "hud"} & e.keys()) == 1, e["id"]
        for index, base in e.get("sprites", []):
            assert any(pages.label(rom, art, int(index, 16), int(base, 16))[2]), e["id"]


def test_script_matches_the_survey():
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    rows = {r: line for r, line in re.findall(r"^\| ([PBS]\d+) \|(.+)$", survey, re.M) if "English already" not in line}
    entries = pages.script("pages") + pages.script("labels")
    assert len({e["id"] for e in entries}) == len(entries)
    assert {e["id"].split("-")[0] for e in entries} == set(rows)
    for e in entries:
        for block in (e.get("map"), e.get("tiles")):
            assert not block or block in rows[e["id"].split("-")[0]], e["id"]
