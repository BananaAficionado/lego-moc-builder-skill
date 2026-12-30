# Recreating a model from pictures

## Contents
1. What to collect
2. MOC photo or real object: two different jobs
3. Measuring
4. Colours and printed patterns
5. Reading a build video
6. Building the model
7. Mistakes that cost time

## 1. What to collect
- Square-on side, front, back and roof, plus three-quarter views from both ends.
- The original files. Chat apps shrink photos, and stud lines vanish first. In the tram project the nose had to be redone once the full-size photos arrived.
- Close-ups of corners, noses, joints and anything curved.
- Any video of the build or of the inside.

Read every photo at full size, crop by crop. Write down what each one proves. Where two photos disagree, look for a mirrored side or a changed version of the MOC before assuming an error.

## 2. MOC photo or real object: two different jobs
**A MOC.** Every visible edge is a real part edge, so the target is exact. Find the part that makes each seam. If your part gives a seam where the photo has none, it is the wrong part.

**A real object.** There is no right answer, only a scale and a budget.
- Pick the scale from the part you can't cheat: wheel size, track gauge (8 studs between outer sleepers, 5 between rails), a door as wide as a figure, or one curved windscreen part.
- Keep the features people recognise: outline, window rhythm, colour bands, nose shape. Drop the rest.
- Decide what to exaggerate. At small scale, thin lines need a full plate (3.2 mm) or a colour change.

If the user supplies both, ask which rules. Copying the MOC gives the builder's choices, the real object gives accuracy.

## 3. Measuring
Units: stud 8 mm = 20 LDU, plate 3.2 mm = 8 LDU, brick 9.6 mm = 24 LDU. A side stud sits 1.6 mm (half a plate) off the grid, which explains many "impossible" gaps.

1. Find a known part (a 1 x 4 tile, a door). Use it as the ruler in that plane only.
2. Count studs along the bottom edge and roof. Count plates up a corner.
3. Write a grid: which part starts at which stud and which plate.
4. Check the total length two ways before building anything.
5. For angles, measure two edges of the same panel. Hinge plates allow any angle, wedge plates only fixed ones (a 1 x 2 cut tile is 45 degrees).

## 4. Colours and printed patterns
- Judge colours next to each other in one photo, never from a hex value. Daylight, flash and white balance move them more than the difference between two greens.
- Check that the part was really made in that colour (`parts-and-prices.md`). A colour that only exists on four parts limits the design.
- Names differ between systems. LDraw Trans_Black (40) is sold as Trans-Brown on BrickLink for older parts and as Trans-Black for newer ones. Keep a table and check each lot.
- Real black plastic photographs as dark grey. Windows and black frames merge in photos, so brighten a crop before deciding.
- For patterns, build the shape with plates and cut tiles on their sides, plate by plate. Trace the photo as a grid of 1-plate rows. Don't invent a "similar" pattern.

## 5. Reading a build video
Note the time of every useful frame. Look for: the bare chassis, how the roof lifts off, side studs, hinge joins, and the order the maker uses. One frame of the inside explains more than ten of the outside. Take only what the user asked for from it, and say which ideas came from it.

## 6. Building the model
Write the model as a script that places parts by stud, plate height and depth, with helpers for "row of plates", "side stud wall" and "mirror". A script can be rerun after every correction.
- Work in local coordinates per section and mirror by reflecting positions, then swap left and right parts (43722/43723, 5091/5092). Never mirror a rotation matrix: a negative determinant makes parts that don't exist.
- Make a submodel for anything a person would build on its own: door, seat, bumper, bogie, pantograph.
- Give each part a group name (floor, wall, roof). The instructions and cutaway renders need it.
- For turned parts, set the "up" and "front" directions explicitly.
- For moving models, test the joint angle in code: the tightest standard LEGO curve has a 40-stud radius (R40).

## 7. Mistakes that cost time
- Trusting a small photo. The first nose was built from shrunken chat photos and had the wrong corners.
- Fixing details before the total length and door positions were right.
- Mixing up which source rules the outside. Repeat it back to the user.
- A cut tile turned the wrong way so its stud was under the cut corner. It looked right and would have fallen off.
- Calling a mismatch fixed without laying the model over the photo again.
