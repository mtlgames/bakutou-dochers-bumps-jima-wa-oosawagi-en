"""Log and render the metasprites each scene draws, from the savestates in work/states (made by the phase 2 check).

python -X utf8 tools/re/sprites.py run SCENE..     emulator: log the objects of each scene into work/sprites/SCENE/
python -X utf8 tools/re/sprites.py sheet OUT.png SCENE..   contact sheet: every logged object, labelled "index base"
Needs Pillow.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from pages import FLIP_X, FLIP_Y, flip, pieces, tiles  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))


def render(rom, index, base, art, pal):
    """RGBA picture of a metasprite as the game draws it (base = the object's tile and attributes), or None."""
    parts, attr = [], base & 0xFE00
    for word, x, xf, y, yf in pieces(rom, index):
        parts.append(((word & 0xFF) + (base & 0x1FF), attr ^ word & 0xFE00, xf if attr & FLIP_X else x,
                      yf if attr & FLIP_Y else y, 2 if word & 0x100 else 1))
    if not parts:
        return None
    left, top = min(p[2] for p in parts), min(p[3] for p in parts)
    im = Image.new("RGBA", (max(p[2] + p[4] * 8 for p in parts) - left, max(p[3] + p[4] * 8 for p in parts) - top))
    for tile, a, x, y, n in reversed(parts):  # the first piece is in front
        colours = [0]
        for v in range(1, 16):
            c = 256 + (a >> 9 & 7) * 32 + v * 2
            c = pal[c] | pal[c + 1] << 8
            r, g, b = ((c >> s & 31) * 255 // 31 for s in (0, 5, 10))
            colours.append(r | g << 8 | b << 16 | 0xFF << 24)
        for k in range(n * n):
            cx, cy = k % n, k // n
            t = tile + (n - 1 - cx if a & FLIP_X else cx) + 16 * (n - 1 - cy if a & FLIP_Y else cy)
            cell = flip(art[t & 0x1FF], a)
            part = Image.frombytes("RGBA", (8, 8), b"".join(colours[v].to_bytes(4, "little") for v in cell))
            im.paste(part, (x - left + cx * 8, y - top + cy * 8), part)
    return im


def logged(scene):
    """[(index, base, x, y)] from the scene's log."""
    log = (ROOT / "work/sprites" / scene / "log.txt").read_text(encoding="utf-8", errors="replace")
    return [(int(m[1], 16), int(m[2], 16), int(m[3]), int(m[4]))
            for m in re.finditer(r"SPRITE (\w+) (\w+) (-?\d+) (-?\d+)", log)]


def run(scenes):
    from pool import run_cmd, run_pool

    def job(scene):
        out = ROOT / "work/sprites" / scene
        out.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(ROOT / "build/dochers_en.sfc"),
               "--state-in", str(ROOT / f"work/states/{scene}.mss"), "--out", str(out), "--frames", "150",
               "--script", str(ROOT / "tools/debug/sprites.lua")]
        return run_cmd(cmd, out / "cmd.log", 60)
    return run_pool(scenes, job)


def sheet(path, scenes, zoom=2):
    rom = next((ROOT / "rom").glob("*.sfc")).read_bytes()
    cells = []
    for scene in scenes:
        d = ROOT / "work/sprites" / scene
        art = tiles((d / "sprites.vram.bin").read_bytes()[0x8000:0xC000], 4)  # sprite tiles: VRAM word $4000
        pal = (d / "sprites.pal.bin").read_bytes()
        for index, base, _, _ in logged(scene):
            if im := render(rom, index, base, art, pal):
                cells.append((f"{scene} {index:03X} {base:04X}", im.resize((im.width * zoom, im.height * zoom), 0)))
    w = max(max(im.width for _, im in cells), 130) + 6
    cols = max(1, 1500 // w)
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    heights = [max(im.height for _, im in r) + 16 for r in rows]
    out = Image.new("RGB", (cols * w, sum(heights)), (70, 70, 90))
    d, y = ImageDraw.Draw(out), 0
    for r, h in zip(rows, heights):
        for c, (label, im) in enumerate(r):
            d.text((c * w, y), label, fill=(255, 255, 0))
            out.paste(im, (c * w, y + 13), im)
        y += h
    out.save(path)
    print(len(cells), "objects", out.size)


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"]:
        print(run(sys.argv[2:]))
    elif sys.argv[1:2] == ["sheet"]:
        sheet(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(__doc__)
