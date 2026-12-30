# File formats and the part library

## Which format
| Format | What it is | Use it for |
|---|---|---|
| `.mpd` | LDraw text file holding many submodels | **Main file.** Keeps sections, small builds and steps |
| `.ldr` | One flat LDraw model | Simple programs, quick viewing |
| `.io` | BrickLink Studio's own file (a zip around an LDraw model) | Only Studio should write it. Give people the `.mpd` and let them save as `.io` |
| `.lxf` | LEGO Digital Designer | LEGO has retired the program. Studio can import old files. Don't make new ones |
| Parts `.csv` | Part, colour, quantity | Rebrickable import |
| BrickLink XML | Wanted list | Buying from BrickLink |

Why LDraw: it is plain text, every serious brick program reads it, it can be written and checked by a script, and it is not tied to one company.

## The part library
Any copy with `parts/`, `p/` and `LDConfig.ldr` works:
- Official: https://library.ldraw.org/updates (`complete.zip`)
- Without web access but with GitHub: `git clone --depth 1 https://github.com/gkjohnson/ldraw-parts-library`, then `LDRAW_DIR=.../ldraw-parts-library/complete/ldraw`. This copy is from 2023, so newer parts are missing.

**New parts are missing from the library.** Draw a simple shape, and embed it in the `.mpd` as `0 FILE 5091.dat ... 0 NOFILE`. Otherwise it only exists on your machine, and other programs drop it or refuse the whole file. The scripts here read embedded shapes and write them back. Say which parts are simple shapes.

## Line format
`1 <colour> x y z a b c d e f g h i <part>.dat`. Y points down. The 3 x 3 matrix must have determinant +1. `0 STEP` ends a step. `0 FILE name.ldr` starts a submodel.

Name submodels in plain words ("Cab door left.ldr"), because the names become headings in the instructions. Put credit in `0 Author:`.

## Load test
```
git clone --depth 1 https://github.com/mrdoob/three.js
python scripts/load_test.py model.mpd --three three.js
```
It loads the file in three.js, which shares no code with this skill, and compares every position. Wheels and other assemblies may be split into sub-parts there, which is fine.

It is not a test in BrickLink Studio. If the user has Studio, open the file there too: check for missing parts, run its stability and collision checks, and say what they reported. If it isn't installed, say that it wasn't tested there.
