"""One-command check (pre-commit hook): every test in tests/, and batches check (or lint once phase 6 passes). The test
files run side by side."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
phases = json.loads((ROOT / "docs" / "status.json").read_text(encoding="utf-8"))["phases"]
p6 = any(p["phase"] == 6 and p["passes"] for p in phases)
steps = [[*PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(t.relative_to(ROOT))]
         for t in sorted((ROOT / "tests").glob("test_*.py"))]
steps.append([*PY, "tools/batches.py", "lint" if p6 else "check"])
runs = [subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for cmd in steps]
failed = []
for cmd, run in zip(steps, runs):
    sys.stdout.buffer.write(run.communicate()[0])
    sys.stdout.flush()
    if run.returncode:
        failed.append(" ".join(cmd[3:]))
if failed:
    sys.exit(f"check failed: {'; '.join(failed)}")
print("check ok")
