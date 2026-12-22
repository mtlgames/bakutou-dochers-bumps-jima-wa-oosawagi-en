"""Text coverage without strings: find the picture of every English line and label in the tour's frames.

    python -X utf8 tools/textseen.py             reads work/qa/run/en, writes work/qa/cover/<scene or flow>/log.txt,
                                                 build/strings.tsv and build/text.tsv in the skill's textcover.py and
                                                 qa_gate.py formats; exit 1 with the list if a line is in no frame
    python -X utf8 tools/textseen.py --selftest  looks for the same English in the original's tour: must find none

A line counts as shown when some frame holds every pixel of it: each colour number of the drawn picture is one colour on
screen, and different numbers are different colours. That proves the line whole and unbroken, not that it looks good.
"""
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import draw  # noqa: E402
import lzss  # noqa: E402
import pages  # noqa: E402

RUN, COVER = ROOT / "work/qa/run", ROOT / "work/qa/cover"
SAMPLES = 40  # pixels tried at every place before the whole picture is compared


def pictures():
    """[(id, group, jp, en, x or None, {(x, y): colour})]: one per drawn line of a page, one per sprite of a label.
    x is None when the scene code decides where the picture goes."""
    rom, table, out = build.SRC.read_bytes(), draw.boxes(), []
    for e in draw.strings():
        g = draw.group(e)
        if g == "keep" or not e["en"]:
            continue
        jp, lines = e["jp"].replace("\n", "\\n"), e["en"].split("\n")
        if "rows" in e:
            for n, line in enumerate(lines):
                cells = draw.line_cells(line, table[g], draw.PLAIN, 2 if g == "P10 end" else 1)
                px = {(c % 32 * 8 + i % 8, c // 32 * 8 + i // 8): v + (4 if a == draw.HIGH else 0)
                      for c, (cell, a) in enumerate(cells) for i, v in enumerate(cell) if v}
                out.append((f"{e['id']}#{n + 1}", g, jp, line, 0, px))
        elif e["id"] in draw.REDRAWN:
            old = draw.pixels([pages.flip(art[w & 0x3FF], w) for art, words in [bg(rom, e)] for w in words])
            new = draw.REDRAWN[e["id"]](old, e["en"])
            # On both ROMs the crowd stands in front of the podium from row 133 down.
            out.append((e["id"], g, jp, e["en"], 0, {p: v for p, v in new.items() if v and (g != "B5" or p[1] < 133)}))
        elif "hud" in e:
            px = {p: v for p, v in draw.out_plate(draw.hud(rom, e)[2], e["en"]).items() if v}
            out.append((e["id"], g, jp, e["en"], None, px))
        else:
            art = pages.tiles(lzss.decompress(rom, int(e["tiles"], 16))[0], 4)
            for k in range(len(e["sprites"])):
                _, _, w, _, px = draw.picture(rom, e, k, art, lines, table[g])
                px = {(i % w, i // w): v for i, v in enumerate(px) if v}
                if g == "S6":  # the glass is see-through; only the letters are one colour each
                    px = {p: v for p, v in px.items() if v in draw.COLOURS[g]}
                out.append((f"{e['id']}#{k + 1}", g, jp, e["en"].replace("\n", "\\n"), None, px))
    return out


def bg(rom, e):
    data = lzss.decompress(rom, int(e["map"], 16))[0]
    return (pages.tiles(lzss.decompress(rom, int(e["tiles"], 16))[0], 4),
            [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)])


def template(x, px):
    """(x, width, height, [(ys, xs) per colour, most used first])"""
    left, top = 0 if x is not None else min(p[0] for p in px), min(p[1] for p in px)
    by = {}
    for (i, j), v in px.items():
        by.setdefault(v, []).append((j - top, i - left))
    parts = [tuple(np.array(c) for c in zip(*sorted(v))) for v in sorted(by.values(), key=len, reverse=True)]
    return (x, max(int(p[1].max()) for p in parts) + 1, max(int(p[0].max()) for p in parts) + 1, parts)


def holds(shot, t):
    """Is the picture somewhere in the frame, whole?"""
    x, w, h, parts = t
    if w > shot.shape[1] or h > shot.shape[0]:
        return False
    y0, x0 = np.mgrid[0:shot.shape[0] - h + 1, 0:1 if x is not None else shot.shape[1] - w + 1].reshape(2, -1)
    (ya, xa), (yb, xb) = parts[:2]  # every picture has letters and an outline
    ok = shot[y0 + ya[0], x0 + xa[0]] != shot[y0 + yb[0], x0 + xb[0]]  # flat background, most of a frame, goes at once
    y0, x0 = y0[ok], x0[ok]
    for ys, xs in parts[:2]:
        for k in np.linspace(len(ys) - 1, 0, min(SAMPLES, len(ys))).astype(int):
            ok = shot[y0 + ys[k], x0 + xs[k]] == shot[y0 + ys[0], x0 + xs[0]]
            y0, x0 = y0[ok], x0[ok]
    for a, b in zip(y0, x0):
        colours = [np.unique(shot[a + ys, b + xs]) for ys, xs in parts]
        if all(len(c) == 1 for c in colours) and len({int(c[0]) for c in colours}) > 1:
            return True
    return False


def frames(rom):
    """{scene or flow: [png]}"""
    run = RUN / rom
    out = {p.stem: [p] for p in sorted((run / "scenes").glob("*.png"))}
    for d in sorted(run.iterdir()):
        if d.is_dir() and d.name != "scenes":
            out[d.name] = sorted(d.glob("s*_*_*.png"))
    return out


def seen(paths, ts):
    """Numbers of the pictures some frame of one scene or flow holds."""
    found = set()
    for p in paths:
        im = np.asarray(Image.open(p).convert("RGB")).astype(np.int32)
        shot = im[..., 0] << 16 | im[..., 1] << 8 | im[..., 2]
        found |= {n for n, t in enumerate(ts) if n not in found and holds(shot, t)}
    return found


def main():
    if sys.argv[1:] not in ([], ["--selftest"]):
        sys.exit(__doc__)
    test = bool(sys.argv[1:])
    pics = pictures()
    ts, runs = [template(x, px) for *_, x, px in pics], frames("jp" if test else "en")
    with ProcessPoolExecutor() as pool:
        found = dict(zip(runs, pool.map(seen, runs.values(), [ts] * len(runs))))
    total = set().union(*found.values())
    if test:
        for s, ns in found.items():
            for n in ns:
                print(f"found in the original's {s}: {pics[n][0]} {pics[n][3]!r}")
        print(f"{len(total)} of {len(pics)} English pictures found in {len(runs)} runs of the original")
        return bool(total)
    if COVER.exists():
        shutil.rmtree(COVER)
    for s, ns in found.items():
        (COVER / s).mkdir(parents=True)
        (COVER / s / "log.txt").write_text("".join(f"TEXT {n + 1:X}\n" for n in sorted(ns)), encoding="utf-8")
    (ROOT / "build/strings.tsv").write_text("".join(f"{p[0]}\t{n + 1:X}\n" for n, p in enumerate(pics)), encoding="utf-8")
    (ROOT / "build/text.tsv").write_text("id\tgroup\tjp\ten\n" + "".join("\t".join(p[:4]) + "\n" for p in pics),
                                         encoding="utf-8")
    for n, p in enumerate(pics):
        if n not in total:
            print(f"in no frame: {p[0]} {p[3]!r}")
    print(f"{len(total)} of {len(pics)} lines and labels shown whole, in {len(runs)} scenes and flows")
    return len(total) < len(pics)


if __name__ == "__main__":
    sys.exit(main())
