"""Unpack -> repack with no edits gives the original ROM; an edited block moves and every pointer follows it."""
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


def test_every_block_repacks_identical(rom):
    blocks = lzss.scan(rom)
    assert len(blocks) == 227
    assert [hex(off) for off, end, data in blocks if lzss.compress(data) != rom[off:end]] == []


def test_build_without_edits_is_the_original(rom):
    out = bytearray(rom)
    for off, _, data in lzss.scan(rom):
        packed = lzss.compress(data)
        out[off:off + len(packed)] = packed
    assert out == rom
    assert build.rebuild(rom, {}) == rom


def test_edited_block_moves_with_its_pointers(rom):
    sites = lzss.refs(rom)
    off = next(o for o in sorted(sites) if len(sites[o]) > 1 and sites[o][0][1])  # named in more than one place
    new = bytes(range(256)) * 9 + b"end"
    out = build.rebuild(rom, {off: new})
    assert len(out) == 0x200000
    assert lzss.decompress(out, 0x100000)[0] == new
    moved = lzss.refs(out)
    assert moved.pop(0x100000) == sites.pop(off)
    assert moved == sites
    written = {a for lo, bank in lzss.refs(rom)[off] for a in (lo, lo + 1, bank)} | {0xFFD7, *range(0xFFDC, 0xFFE0)}
    assert {i for i in range(len(rom)) if out[i] != rom[i]} <= written


def test_stage_block_refuses_to_move(rom):
    with pytest.raises(ValueError):
        build.rebuild(rom, {lzss.SINGLE[3] << 16 | 0x7B2B: b"x" * 40})


@pytest.mark.parametrize("data", [b"a", b"ab" * 5000, bytes(64), bytes(i * i & 255 for i in range(5000))])
def test_new_data_roundtrips(data):
    packed = lzss.compress(data)
    assert lzss.decompress(packed, 0) == (data, len(packed))
