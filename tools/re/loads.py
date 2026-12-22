"""List every graphics load in bank $82: call site, block source, VRAM word address, byte count, routine start.

python -X utf8 tools/re/loads.py
Direct loads name the block as an immediate; table loads print the table operand instead of a source.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
IMM = re.compile(rb"\xa9(..)\x8f(.)\x28\x7e", re.S)  # LDA #imm : STA $7E28xx
i = 0x20000
while (i := rom.find(b"\x22\x26\x8f\x82", i + 1)) >= 0:
    if i >= 0x30000:
        break
    pre, post = rom[i - 0x30:i], rom[i + 4:i + 0x40]
    a = pre.rfind(b"\x8d\xe0\x00")
    b = pre.rfind(b"\x8d\xe2\x00")
    src = "?"
    if a >= 3 and pre[a - 3] == 0xA9:
        src = f"{pre[a - 1]:02X}{pre[a - 2]:02X}"
    elif a >= 4 and pre[a - 4] == 0xBF:
        src = f"[{pre[a - 1]:02X}{pre[a - 2]:02X}{pre[a - 3]:02X},x]"
    bank = f"{pre[b - 1]:02X}" if b >= 2 and pre[b - 2] == 0xA9 else "tb"
    end = post.find(b"\x22")
    regs = {m[2][0]: int.from_bytes(m[1], "little") for m in IMM.finditer(post[:end if end > 0 else 60])}
    print(f"{0x820000 + (i & 0xFFFF):06X} {bank}:{src:12} vram={regs.get(0x50, -1):04X} n={regs.get(0x58, -1):04X}"
          f" from={regs.get(0x54, -1):04X}")
