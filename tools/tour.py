"""QA tour: every warp scene and every unwarped flow of one ROM, as pictures the visual-QA reviewers read.

    python -X utf8 tools/tour.py en|jp [NAME ..]     (about 4 minutes; NAME = scenes or flows, for a scoped re-tour)

en: build/dochers_en.sfc -> work/qa/tour/, jp: the original -> work/qa/tour_jp/ (same names, so they pair up).
Scenes (tools/debug/scenes.tsv) are one full frame each. Flows (a folder of sheets each, flow_NAME/01.png) start at the cold boot and play on, which shows what a
warp hides: screens between scenes and art left over from the screen before. Raw frames and logs: work/qa/run/<rom>/.
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

ROMS = {"en": "build/dochers_en.sfc", "jp": "rom/Bakutou Dochers - Bumps-jima wa Oosawagi (Japan).sfc"}
MENU = "1000 -;"
DOWN = "6 down;40 -;"# name: emu.py arguments. The runs end where the flow does (EXPLORE's log shows the states).
FLOWS = {
    "attract": ["--frames", "12000"],
    # SPACE=1: the map also shows the space stage
    "story": ["--var", "WIN=1", "--var", "SPACE=1", "--route-str", MENU, "--mash", "30", "--frames", "22000"],
    # The space stage, won, then the secret-command pages and what follows; in the second quest, the true champion page
    "space": ["--var", "WIN=1", "--var", "SCENE='battle_6'", "--route-str", MENU, "--mash", "200", "--frames", "4000"],
    "champion": ["--var", "WIN=1", "--var", "SCENE='battle_6'", "--route-str", "700 l+r;300 -", "--mash", "200",
                 "--frames", "4000"],
    # L+R held at power-on: the second quest and the red title
    "hard": ["--var", "WIN=1", "--var", "SPACE=1", "--route-str", "700 l+r;300 -", "--mash", "30", "--frames", "22000"],
    "lose": ["--var", "WIN=2", "--route-str", MENU, "--mash", "30", "--frames", "5200"],
    "versus": ["--var", "WIN=1", "--route-str", MENU + DOWN * 2, "--mash", "30", "--frames", "3000"],
    "password": ["--route-str", MENU + DOWN, "--mash", "30", "--frames", "3000"],
}
SEEN = {"30", "02", "0E"}  # logo, title, battle: twice a flow is enough


def emu(script, *args, log):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as f:
        return subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / script), *map(str, args)], cwd=ROOT,
                              stdout=f, stderr=subprocess.STDOUT).returncode


def flow(rom, name, run, out):
    here = run / f"flow_{name}"
    shutil.rmtree(here, ignore_errors=True)
    if emu("emu.py", ROMS[rom], "--out", here, "--script", "tools/debug/warp.lua", "--var", "EXPLORE=1", "--var", "FLOW=1",
           *FLOWS[name], log=run / f"{name}.txt"):
        return f"flow {name}: emulator failed, see {run / name}.txt"
    return sheets(name, run, out)


def sheets(name, run, out):
    """Four frames a sheet: beside the original's, six were too small to read."""
    here, there = run / f"flow_{name}", out / f"flow_{name}"
    shots, count = [], {}
    for p in sorted(here.glob("s*_*_*.png")):
        state = p.stem.split("_")[1]
        count[state] = count.get(state, 0) + 1
        if state not in SEEN or count[state] <= 2:
            shots.append(p)
    if not shots:
        return f"flow {name}: no screens"
    shutil.rmtree(there, ignore_errors=True)
    there.mkdir()
    for i in range(0, len(shots), 4):
        if emu("sheet.py", *shots[i:i + 4], "--cols", 2, "--div", 1, "--out", there / f"{i // 4 + 1:02}.png",
               log=run / f"{name}_sheet.txt"):
            return f"flow {name}: sheet failed, see {run / name}_sheet.txt"


def scenes(rom, names, run, out):
    rows = [r for r in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
            if r and not r.startswith("#") and (not names or r.split("\t")[0] in names)]
    if not rows:
        return None
    todo = run / "scenes.tsv"
    todo.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    failed = emu("scene_states.py", "regen", todo, "--rom", ROMS[rom], "--warp", "tools/debug/warp.lua", "--out",
                 run / "scenes", "--jobs", 12, log=run / "scenes.txt")
    for r in rows:
        name = r.split("\t")[0]
        shutil.copyfile(run / "scenes" / f"{name}.png", out / f"{name}.png")
    return f"scenes: a warp failed, see {run / 'scenes.txt'}" if failed else None


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ROMS:
        sys.exit(__doc__)
    rom, names = sys.argv[1], sys.argv[2:]
    known = {r.split("\t")[0] for r in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()}
    if unknown := set(names) - known - FLOWS.keys():
        sys.exit(f"no scene or flow named {', '.join(sorted(unknown))}")
    run, out = ROOT / "work/qa/run" / rom, ROOT / "work/qa" / ("tour" if rom == "en" else "tour_jp")
    run.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        jobs = [pool.submit(flow, rom, f, run, out) for f in FLOWS if not names or f in names]
        jobs.append(pool.submit(scenes, rom, names, run, out))
        bad = [m for m in (j.result() for j in jobs) if m]
    print("\n".join(bad) or f"{len(list(out.rglob('*.png')))} sheets in {out.relative_to(ROOT)}, from {ROMS[rom]}")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
