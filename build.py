"""Build build/dochers_en.sfc from the clean dump. No patches yet: the output is the original ROM.

    python -X utf8 build.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
from check_rom import check  # noqa: E402

SRC = ROOT / "rom" / "Bakutou Dochers - Bumps-jima wa Oosawagi (Japan).sfc"
OUT = ROOT / "build" / "dochers_en.sfc"


def build() -> bytes:
    check()
    return SRC.read_bytes()


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(build())
    print(f"built {OUT.relative_to(ROOT)}")
