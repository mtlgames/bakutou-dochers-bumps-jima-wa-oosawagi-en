# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/Jersey10-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/jersey10 (fetched 2026-12-22) | SIL OFL 1.1, `fonts/Jersey10-OFL.txt` | yes, as rendered glyphs | every page line and sprite label | none; 1 px outline added when drawn |

Why this one (15 open fonts compared at 1x in black outline on green): its strokes are 2 px wide like the original
lettering, and at 56/3 px (`draw.NATIVE`) one font pixel is one screen pixel. Whole multiples stay sharp, other sizes
don't. Average width about 7 px a character. Missing: `・` and `♥` (`draw.ink` raises an error); accented letters are in.
