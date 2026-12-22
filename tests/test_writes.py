"""What the two builds change in the ROM: only the places listed here, each byte by one write, and no reader left behind."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import draw  # noqa: E402
import lzss  # noqa: E402
import romdiff  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="ROM absent")
CHECKSUM = range(0xFFDC, 0xFFE0)
ALLOWED = [
    range(0xFFD7, 0xFFD8), CHECKSUM,  # header: ROM size, checksum
    range(0x284AE, 0x284B7),          # battle load: pointer to the status bar's font (OUT)
    range(0x28A39, 0x28A86),          # bank bytes in the metasprite reader
    range(0x29DB4, 0x2EE86),          # scene code: block pointers and sizes, label records, two hooks
    range(0x100000, 0x200000),        # the new megabyte
]
HOOK = range(0x2B37C, 0x2B381)  # LDA #$0078 : STA $08 became one JSL : NOP


@pytest.fixture(scope="module")
def rom():
    return build.SRC.read_bytes()


@pytest.fixture(scope="module", params=[False, True], ids=["english", "marker"])
def built(rom, request):
    out = build.build(request.param)
    return out, list(build.WRITES), draw.edits(rom, request.param)[0]


def test_nothing_changes_outside_the_allowed_ranges(rom, built):
    assert romdiff.check(rom, built[0], ALLOWED, [])[0] == []


def test_every_changed_byte_has_one_write_that_survived(rom, built):
    out, writes, _ = built
    log = [(at, rom[at:at + len(new)].ljust(len(new), b"\xff"), new, by) for at, new, by in writes]
    assert romdiff.check(rom, out, [CHECKSUM], log)[0] == []


def test_every_pointer_lands_on_its_block(rom, built):
    out, _, edits = built
    for off, sites in lzss.refs(rom).items():
        want = edits[off] if off in edits else lzss.decompress(rom, off)[0]
        for lo, bank in sites:
            at = ((off >> 16 if bank is None else out[bank] & 0x3F) << 16) | out[lo] | out[lo + 1] << 8
            assert (at >= 0x100000) == (off in edits)
            assert lzss.decompress(out, at)[0] == want, f"{lo:06X} -> block {off:06X}"


def test_no_other_code_names_a_moved_block(rom, built):
    """In the code ($82:8000-FFFF): the address as LDA/LDX/LDY #word or as a 24-bit pointer, at a place lzss.refs() does not
    know. LDA #$0000 is everywhere, so a block at $0000 counts only when the next thing is STA $E0, the unpacker's source."""
    known = {lo for sites in lzss.refs(rom).values() for lo, _ in sites}
    code = rom[0x28000:0x30000]
    for off in built[2]:
        word, bank = re.escape((off & 0xFFFF).to_bytes(2, "little")), re.escape(bytes([0xC0 | off >> 16]))
        load = rb"(?<=[\xa9\xa2\xa0])" + word + (b"" if off & 0xFFFF else rb"(?=\x8d\xe0\x00|\x85\xe0)")
        pointer = word + bank if off & 0xFFFF else rb"(?!)"
        found = {0x28000 + m.start() for m in re.finditer(load + b"|" + pointer, code, re.S)}
        assert {f"{a:06X}" for a in found - known} == set(), f"block {off:06X}"


def test_nothing_jumps_into_the_hook(rom):
    """Byte by byte, so data that looks like a branch counts too: none may land behind the hook's first byte."""
    found = []
    for a in range(len(rom) - 3):
        op, word, near = rom[a], rom[a + 1] | rom[a + 2] << 8, a >> 16 == 2
        if op in (0x5C, 0x22) and rom[a + 3] & 0x3F == 2 or near and op in (0x4C, 0x20):  # JML JSL, JMP JSR
            to = 0x20000 | word
        elif near and op in (0x82, 0x62) and rom[a - 3] != 0x22:  # BRL PER ($82 is also the bank byte of most JSLs)
            to = a + 3 + (word ^ 0x8000) - 0x8000
        elif near and op in (0x10, 0x30, 0x50, 0x70, 0x80, 0x90, 0xB0, 0xD0, 0xF0):
            to = a + 2 + (rom[a + 1] ^ 0x80) - 0x80
        else:
            continue
        if to in HOOK[1:] and a not in HOOK:
            found.append(f"{a:06X}")
    assert found == []
