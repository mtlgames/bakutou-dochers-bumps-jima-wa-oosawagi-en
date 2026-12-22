"""The dump is the supported one and has the header the notes describe."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="ROM absent")


def test_dump_is_headerless_hirom():
    build.check()  # exits on a wrong hash
    rom = build.SRC.read_bytes()
    assert len(rom) == 0x100000
    assert rom[0xFFC0:0xFFD5] == b"BAKUTO! DOCHERS      "
    assert rom[0xFFD5] == 0x31
