# Tools

## Setup
```
export LDRAW_DIR=/path/to/ldraw          # holds parts/, p/ and LDConfig.ldr
python -c "import numpy, scipy, PIL, cv2" && gcc --version && ffmpeg -version | head -1
```
| Needed for | Package |
|---|---|
| Everything | Python 3, numpy, Pillow, gcc |
| Overlays | scipy |
| Lit renders | g++ with OpenMP, opencv (cv2) |
| Instructions as PDF, load test | playwright with Chrome or Chromium |
| Animation | ffmpeg |

The C and C++ files compile themselves on first use. Nothing is downloaded by the scripts.

## What was used to make the tram
| Job | Tool |
|---|---|
| Model | Python script writing LDraw files |
| Part shapes | LDraw library copy on GitHub (gkjohnson) |
| Parts, colours, element IDs | Rebrickable tables from a GitHub copy |
| Prices | LEGO Pick a Brick and BrickLink pages in a browser |
| Video study | The browser, stopping on single frames |
| Checks, step order | `check_build.py`, `plan_steps.py` |
| Flat renders | `raster.c`, a small C drawing routine |
| Lit renders | `pathtrace.cpp`, a small light simulator |
| Camera fitting | scipy least squares |
| Independent test | three.js LDrawLoader in headless Chrome |
| Instructions | HTML and CSS printed to PDF by Chrome |
| Animation | ffmpeg |
| Comparison page | Single web page with a slider |

## What can be used instead
| Job | Alternatives | When better |
|---|---|---|
| Model by hand | **BrickLink Studio** (free, Windows and Mac), LeoCAD (open source, also Linux), Mecabricks (browser) | The user wants to edit it, or build with the mouse |
| Collisions, stability | Studio's own checks | Always worth a second opinion |
| Instructions | Studio's Instruction Maker, LPub3D (open source) | Fine control over every page |
| Renders | Studio's built-in renderer, Blender with an LDraw importer, POV-Ray through LDView | Best quality, many scenes, a graphics card |
| View or convert files | LDView (export to STL, POV-Ray) | |
| Parts and prices | Rebrickable build planner, BrickLink wanted lists with "Buy all", Brickstock | Real shopping |
| Removing objects from photos | Photoshop, GIMP with a healing tool | Busy backgrounds |
| GIF size | gifsicle, gifski | Smaller or smoother files |
| 3D viewer on a web page | three.js LDrawLoader | |

Prefer the user's own software if they have it. Ask before installing anything on their computer.

## Running long jobs
- Test small first: one step, one frame, 640 pixels.
- Split renders by core. Write to a temporary name and rename when finished, so a stopped job never leaves a half file that looks done.
- Keep every script in the project folder. A model that can't be rebuilt can't be corrected.
