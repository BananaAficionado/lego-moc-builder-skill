# Will it hold together?

`python scripts/check_build.py model.mpd --gaps`

## Reading the report
| Section | Meaning | What to do |
|---|---|---|
| Overlaps | Two parts in the same space | Must be 0. Fix the design, not the tolerance |
| Overlaps with a clip, pin, hinge or wheel | The simple solid test can't judge these | Look at each one. A pin inside its hole is fine |
| Studs hitting a side wall | A stud points at a wall | Fine only for a real hole: Technic brick, back of a headlight brick |
| Loose groups | Not joined to the rest | Must be 0 once the real holes are confirmed |
| Held by one stud | Everything beyond this join relies on one stud, with no second route | Worst first. See below |
| Joins assumed from contact | Clip, pin or hinge parts that touch | Not proven. Confirm each kind once |
| Slots | Flat faces 0.2 to 2 mm apart | Compare with the photo. 1.6 mm usually means a missing half-plate offset |

Confirmed joins go in a JSON list of number pairs, passed with `--joins`.

## One stud: when it matters
| Case | Verdict |
|---|---|
| 1 x 1 tile or plate on one stud | Normal |
| Longer part on one stud, boxed in by neighbours | It can't turn, but it can be pulled off. Acceptable for display |
| Longer part on one stud, free to turn | Fix it |
| Bumper, door, handle, anything touched | At least two studs, spread apart |
| Anything holding the weight of a section | At least four studs over two rows, or a plate across the join |
| Vertical (side-stud) panel | One bracket per 4 studs of length, at both ends |

**Trace the whole path.** Strength is set by the weakest link between the part and the chassis. In the tram, the bumper had two brackets with three side studs, but one bracket ended in a one-stud jumper plate. The honest count was two separate studs.

## Fixes that don't show
- A second hidden bracket below or beside the first (99780, 99207, 36841, 36840).
- Swap a 1-wide support for a longer plate that bridges two parts.
- Two jumper plates side by side instead of one, to move half a stud and keep two studs.
- A brick with studs on two adjacent sides (26604) replaces a bracket on a corner and moves the outer part back by half a plate.
- A pin or axle through a joint that carries load.
- Overlap the seams of stacked plates. A joint running through every layer is where a long model snaps.

## Comparing how two builds are assembled
Use the same table for the original and yours:

| Area | How the original does it (photo or video time) | How mine does it | Studs to chassis | Visible difference | Better? |
|---|---|---|---|---|---|

Mark anything you can't see as "not visible, my design". Don't present a guess as the original builder's method. The original may be weaker than yours, and saying so helps, but judge it only on what is visible.

## Overlaps and gaps in turned panels
- Panels on hinges meet square panels along a line, so either a small gap or a small overlap appears. Aim for a gap under 0.5 mm. Never accept an overlap: real plastic will push the hinge open.
- A side-stud bracket adds half a plate (1.6 mm). If a sloped corner sticks out by about that much, a bracket should have been a brick with side studs.

## Limits of the check
It compares solid shapes on a 0.8 mm grid. It does not know friction, weight, bent parts, or whether a hinge is stiff enough. Overlaps under about 1 mm on turned parts can be missed. For moving parts, test the angles too. Only a real build proves it.
