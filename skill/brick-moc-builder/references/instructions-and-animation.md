# Instructions and assembly animation

## Instructions
```
python scripts/plan_steps.py model.mpd stepped.mpd --per-step 8
python scripts/make_instructions.py stepped.mpd book.pdf --title "..." --credit "Based on ... by ..."
```

**Format.** Give a PDF (A4 landscape, prints and works on a tablet) and the stepped `.mpd`, which Studio and LPub3D can open to make their own version. Rebrickable accepts PDF.

**How the order is found.** The script takes the finished model apart. A part may only leave the way its studs allow, and only with a clear path. Reversed, that is an order that can always be built. It starts from the largest plate at the bottom and avoids leaving parts floating.

### Style
| Item | Choice | Why |
|---|---|---|
| Angle | Mostly 34 degrees down, from the corner where the new parts show best | Reads like official books |
| Turning the model | Keep the last angle unless another is clearly better | Each turn makes the reader reorient |
| From below | Only when everything in the step goes on from below | |
| New parts | Full colour with an orange outline | Works for black on black |
| Old parts | Paled by about 40% | |
| Arrows | Only for sideways and upward moves | Pressing down is the default |
| Projection | Flat (orthographic) | Same part, same size, everywhere |
| Hidden new part | Second small picture, "Other view" | Nothing may be placed unseen |
| Parts box | Every step, quantities, shared scale | A 1 x 4 must look longer than a 1 x 2 |
| Numbers | Restart in each chapter and small build | "Cab door, step 3" is easy to find |
| Small builds | Own pages, coloured bar, "Make 2" | |
| Parts per step | 3 to 8, up to 6 kinds, one direction | |

A book needs: cover with size and piece count, how to read the steps, contents, chapters, parts list, credit and trademark line, and a note if nobody has built it yet.

Automatic order is a good draft. For a book to publish, improve it by hand: put left and right twins in the same step, name chapters for real areas, split any step the script reports as not visible.

### Check before sending
- The script stops if the book and the model have different piece counts.
- Look at pages: cover, one small build, one crowded step, one step from below, the join of sections, the parts list.
- Look for parts floating in the air and boxes too tall for the page.

## Assembly animation
```
python scripts/make_animation.py stepped.mpd out --title "..." --look 1,8,16,23     # look first
python scripts/make_animation.py stepped.mpd out --title "..." --seconds 24
```
- 15 to 30 seconds. Use about 80% for building and hold the finished model for the rest.
- **Start close and pull back as the model grows.** The camera fits whatever is built so far. It never closes in while building, then settles on the finished model.
- Build one section fully, then the next, so there is always one place to look. Building both ends at once splits attention and ruins the zoom.
- Parts fly in from the direction they are really fitted. Small builds arrive whole.
- Put text at the bottom left. The model runs from top left to bottom right, so that corner stays empty.
- Turn the camera slowly, about 30 degrees in total.

**Files.** MP4 for quality, GIF for sites that need it. GIF settings: 720 to 800 px wide, 10 to 12.5 frames a second, one palette, no dithering. Aim for under 10 MB. A camera that never stops makes GIFs large, so reduce width and frame rate before cutting colours.
