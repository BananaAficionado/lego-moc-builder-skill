# Laying the model over a photo

`python scripts/overlay.py model.mpd photo.jpg points.json out/side`

## Steps
1. Pick 8 to 12 points you can name in both the photo and the model: door frame corners, window corners, plate edges at each end. Spread them over the whole object and at different depths.
2. **Leave out the area you want to judge.** If the nose is in question, don't use nose points, or the fit will bend to hide the error.
3. Zoom in to read pixel positions from the full-size photo. One wrong point spoils the whole fit.
4. Run it. Look at the error on the model in millimetres. Smaller differences than that are not real findings.
5. Fix the model, run again with the same camera points, and keep both sheets.

If one point has a much larger error than the rest, it is a misread point, or the model really is wrong there. Check the photo before moving it. If the errors grow towards the edges, the lens is bent. The solver allows for this once it has at least 10 points.

A model that bends (joints, hinged panels) must be bent the same way as in the photo first.

## What each picture is for
| Picture | Shows |
|---|---|
| Photo, plain | The truth. Always include it |
| Model at 50% | Colour bands and heights that don't line up show as double edges |
| Model at 100% | Outline: anything sticking out of or missing from the shape |
| Outlines only | Exact part edges against the photo. Best for corners and seams |

Put them side by side with the same crop. For an interactive page, use a slider from 0 to 100% on the model layer.

## Reporting
Give each difference a place, a size and a cause: "Headlights: 1.6 mm too high, because they sit on a bracket". List what is still wrong as well as what was fixed. Don't say "matches" without a sheet from after the last change.

The sheets contain someone else's photo, so keep them private.
