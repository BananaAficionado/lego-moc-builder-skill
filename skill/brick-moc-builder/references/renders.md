# Pictures of the model

## Catalogue views
`python scripts/render_views.py model.mpd out/` gives both quarter views, both sides, both ends, top, bottom and underneath, plus one sheet.
- Interior: `--hide` the roof submodel or parts.
- Moving models: add one picture from below for wheels and one bent to a curve.
- Use flat projection for sides, top and ends. A distant perspective camera lets hidden edges show through.

## Lit renders
`python scripts/photo_render.py model.mpd out.jpg --light studio --az -40 --el 14`
Test at `--size 640x360 --spp 12`, then render at full size with 48 to 128 samples.

| Use | Angle | Light |
|---|---|---|
| Main picture | Quarter view, 10 to 18 degrees up, long lens (fov 20 to 30) | `studio` |
| Looks full size | Eye height of a figure, 2 to 5 degrees, wider lens (fov 40 to 55) | `day` or `sun` |
| Shows the roof | 35 to 45 degrees up | `studio` |
| Mood | Low angle, one strong lamp from behind | `night`, `sodium` |

What makes plastic look real:
- Black as dark grey (about 2% reflecting), never pure black.
- Tiny rounded edges and hair-thin seams between parts.
- A soft highlight. That needs something bright to reflect, so an empty grey world looks dead. Add a large bright panel or a real sky.
- Contact shadow under the model.
- See-through parts need something behind them.

## Putting the model into a real photo
Only with a photo the user may use, and keep the result private unless they have permission.
1. Find the camera from the original object (`overlay.py`), then place the model on the same ground line, heading the same way and bent the same way.
2. Remove the original object completely, with its shadow and reflections. Anything standing in it goes too. **If a person is part of it, remove them cleanly.** Don't change, redraw or turn a real person into a figure.
3. Bring back anything that was in front: poles, wires, fences.
4. Match, in this order: light direction, exposure, colour cast, contrast, sharpness, grain.
5. Glass and shiny plastic must reflect that scene. Flat black windows give a composite away first.
6. Ground: contact shadow, and at night light from headlamps on the road.

Compare the brightest white and darkest black on the model with nearby things in the photo. A model that is cleaner and brighter than its street looks pasted on.

## Whole scenes in brick
Import `Scene` from `photo_render.py` and build from real parts or studded boxes.
- Follow the reference photo's layout: horizon height, vanishing point, main masses, then details. Near things need real parts. Far things can be boxes with window rows.
- **Night scenes are lit by things in the scene.** Give each street lamp, window, sign and headlamp its own light, then lower the sky to almost nothing. The model and the street then agree by themselves.

| Light | Colour (red, green, blue) |
|---|---|
| Sodium street lamp | 1.0, 0.42, 0.08 |
| Warm window | 1.0, 0.75, 0.45 |
| White LED headlamp | 0.85, 0.93, 1.0 |
| Overcast sky | 0.85, 0.92, 1.0 |

- Slightly shiny dark roads catch coloured light and do most of the work at night.
- Add glow around lamps at the end, gently.
- Signs stay generic: no brands, logos or known characters.

## Check at full size
Wheels touching the ground, roof edge, ends, windows, noise in dark areas, leftover pieces of the original object. Say what is still wrong.
