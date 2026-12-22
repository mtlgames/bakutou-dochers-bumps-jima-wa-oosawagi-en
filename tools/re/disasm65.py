"""Compact multi-column 65816 listing of the original ROM (wraps the skill's dis65816.py).

python -X utf8 tools/re/disasm65.py ADDR COUNT [--m8] [--x8] [--cols N]
(Never name it dis.py: that shadows the standard library for every script in this folder.)
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

args = sys.argv[1:]
cols = 4
if "--cols" in args:
    i = args.index("--cols")
    cols = int(args[i + 1])
    del args[i:i + 2]
rom = next((ROOT / "rom").glob("*.sfc"))
run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "dis65816.py"), str(rom), *args,
                      "--map", "hirom"], capture_output=True, text=True, encoding="utf-8")
if run.returncode:
    sys.exit(run.stderr)
out = []
for line in run.stdout.splitlines():
    m = re.match(r"\w\w:(\w{4})\s+\w{6}\s+(?:[0-9a-f]{2} )*[0-9a-f]{2}\s\s+(.*)", line)
    out.append(f"{m[1]} {m[2].split(';')[0].strip()}" if m else line.strip())
rows = -(-len(out) // cols)
for i in range(rows):
    print("".join(x.ljust(22) for x in out[i::rows]).rstrip())
