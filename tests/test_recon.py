"""The facts in docs/re/ hold for the dump: block list, graphics-text survey, scene table, metasprites."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import lzss  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="ROM absent")


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


def word(rom, a):
    return rom[a] | rom[a + 1] << 8


def test_every_named_block_unpacks(rom):
    blocks = {off for off, _, _ in lzss.scan(rom)}
    assert len(blocks) == 227
    assert set(lzss.seeds(rom)) <= blocks


def test_survey_names_real_blocks(rom):
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| ([PBS]\d+) \|(.+)$", text, re.M)
    assert len(rows) == 27
    blocks = {off for off, _, _ in lzss.scan(rom)}
    for rid, row in rows:
        named = {int(x, 16) for x in re.findall(r"\b0[0-9A-F]{5}\b", row)}
        assert named and named <= blocks, rid


def test_every_survey_row_has_a_warp_scene():
    rows = re.findall(r"^\| ([PBS]\d+) \|", (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8"), re.M)
    group, shown = [], set()
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            group = re.findall(r"\b[PBS]\d+\b", line)
        else:
            assert len(line.split("\t")) == 3, line
            shown.update(group)
    assert set(rows) <= shown


def test_state_table(rom):
    handlers = [word(rom, 0x84F5 + i * 4) for i in range(56)]
    assert all(0x8500 <= h < 0x8B00 for h in handlers)
    assert rom[0x85DA:0x85DD] == bytes([0xFC, 0xF5, 0x84])  # JSR ($84F5,x)


def test_metasprite_records_chain(rom):
    ptr = [word(rom, 0x7002 + i * 2) for i in range(1000)]
    assert sum(b == a + 1 + rom[a] * 6 for a, b in zip(ptr, ptr[1:])) > 900
