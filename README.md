# LEGO MOC builder: a Claude skill

**Give Claude photos of a brick build or a real object. Get back a model you can order and build, with a parts list, prices, step-by-step instructions, renders and an assembly animation.**

https://github.com/user-attachments/assets/ea66f8a2-ea13-479a-a747-8bc4c1fda583

*The 1,688-piece display version building itself, step by step. Video not showing? See the [GIF](images/assembly.gif) or the [MP4](images/assembly.mp4).*

The example is a Melbourne G Class tram, rebuilt from photos in two versions: one that runs on LEGO train track (1,652 pieces) and one for the shelf with a full interior (1,688 pieces). Every file is in [`example/`](example).

## What it does

| Stage | You get |
|---|---|
| Rebuild from photos or video | An LDraw model (`.ldr`, `.mpd`) that opens in BrickLink Studio, LeoCAD and LDView |
| Check the build | A list of overlaps, loose parts and weak connections |
| Match the photos | The model laid over each photo from the same camera angle |
| Price it | Every part and colour, LEGO against BrickLink, with cheaper swaps |
| Write instructions | A PDF book with parts boxes, small side builds and arrows |
| Show it off | Clean renders, night scenes, and a GIF or MP4 of the build |

You can ask for one stage alone, such as "price this .mpd file".

## Install

- **Claude app:** download [`brick-moc-builder.skill`](skill/brick-moc-builder.skill) and add it where you manage your skills.
- **Claude Code:** copy the folder [`skill/brick-moc-builder`](skill/brick-moc-builder) into `~/.claude/skills/`.

The scripts need Python, a C compiler, ffmpeg and a copy of the [LDraw parts library](https://www.ldraw.org/). [`tools.md`](skill/brick-moc-builder/references/tools.md) lists the rest.

Then ask in your own words:

> Here are 8 photos of a brick tram. Make a model I can open in Studio, and tell me what the bricks would cost in Australia.

> Make building instructions and a 20-second assembly GIF for this .mpd file.

## Instructions it made

Six pages from the 98-page book for the running version.

| | |
|---|---|
| ![Cover page](images/instructions_1_cover.png) | ![Steps 4 and 5, the first bricks on the base](images/instructions_2_early_steps.png) |
| ![Side build for a bogie](images/instructions_3_bogie.png) | ![Steps 41 and 42, the joint column and roof](images/instructions_4_joint_and_roof.png) |
| ![Joining the three sections](images/instructions_5_joining_the_sections.png) | ![Parts list page](images/instructions_6_parts_list.png) |

Full books: [running version](example/instructions/Tram_Running_instructions.pdf), [display version](example/instructions/Tram_Display_with_Interior_instructions.pdf).

## Renders

| | |
|---|---|
| ![Running version on track](images/render_running.jpg) | ![Bent for a curve](images/render_curve.jpg) |
| Running version on LEGO track | Bent for a standard curve |
| ![Bogies from below](images/render_bogies.jpg) | ![Seats and driver's cab with the roof off](images/render_interior.jpg) |
| Bogies from below | Display version, roof off |

![Side view](images/render_side.jpg)

These pictures are 3D renders of the brick model. No image generator was used.

## Parts and price

![Price estimate: 1,652 pieces, about A$296](images/price_estimate.png)

| | Pieces | Part and colour pairs | BrickLink | LEGO Pick a Brick |
|---|--:|--:|--:|--:|
| Running | 1,652 | 191 | A$296.23 | A$329.50, 56 pieces not sold there |
| Display | 1,688 | 187 | A$272.13 | A$302.19, 58 pieces not sold there |

The 15 lines that cost most in the running version (A$167.43 of A$296.23):

| Part | Description | Colour | Qty | Each A$ | Total A$ |
|---|---|---|--:|--:|--:|
| `3023` | Plate 1 x 2 | Trans-Brown | 140 | 0.28 | 39.20 |
| `4079` | Seat / Chair 2 x 2 | Green | 12 | 2.59 | 31.08 |
| `57999` | Train Wheel Spoked with Technic Axle Hole and Rubber Friction Band | Black | 8 | 3.75 | 30.00 |
| `2878c01` | Wheel Holder, Train with Wheels | Black | 2 | 4.95 | 9.90 |
| `41539` | Plate 8 x 8 | Black | 5 | 1.54 | 7.70 |
| `14226c11` | String with End Studs 11L Overall | Black | 2 | 3.21 | 6.42 |
| `3005` | Brick 1 x 1 | Trans-Brown | 20 | 0.31 | 6.20 |
| `87087` | Brick Special 1 x 1 with Stud on 1 Side | Black | 32 | 0.19 | 6.08 |
| `3024` | Plate 1 x 1 | Black | 86 | 0.07 | 6.02 |
| `4041` | Panel 4 x 4 x 3 Quarter Cylinder | Trans-Black | 2 | 2.65 | 5.30 |
| `99207` | Bracket 1 x 2 - 2 x 2 Inverted | White | 44 | 0.12 | 5.28 |
| `3069b` | Tile 1 x 2 with Groove | Dark Bluish Gray | 33 | 0.13 | 4.29 |
| `3024` | Plate 1 x 1 | Trans-Brown | 36 | 0.10 | 3.60 |
| `11477` | Slope Curved 2 x 1 No Studs | Bright Green | 12 | 0.27 | 3.24 |
| `60581` | Panel 1 x 4 x 3 | Trans-Brown | 12 | 0.26 | 3.12 |

Prices are from 30 December 2026 and leave out postage and track. 890 of the 1,652 pieces use prices seen in BrickLink listings; most others are estimated from similar parts, so expect the real total to move. All 191 lines are in [`Tram_Running_prices.csv`](example/parts/Tram_Running_prices.csv). To order from LEGO, upload [`Tram_Running_LEGO_order.csv`](example/parts/Tram_Running_LEGO_order.csv) to Pick a Brick.

## How it works

1. **Collect** photos from every side, and agree which source rules which part.
2. **Measure and build** by counting studs in square-on photos.
3. **Check** for overlaps and loose parts after every change.
4. **Compare** with the photos, fix the biggest difference, repeat.
5. **Price** before calling the design done. One rare part can cost more than fifty common ones.
6. **Plan the build** so that every part has a way in.
7. **Load test** the file in separate software.
8. **Make** the instructions, animation and renders.
9. **Share**, after settling permission and credit.

## Known limits of the example

- Nobody has built the tram with real bricks yet. Build one end section before ordering everything.
- It passed the skill's own checks and loaded with every part in a second program (three.js). It has not been opened in BrickLink Studio.
- The running version bends 24° at each joint, just enough for the tightest standard LEGO curve (R40). It touches at about 24.5°, so try one joint on real track first.
- Each curved corner of the front bumper is held by one stud.
- Two black cut tiles on the cab roof rest on their cut corner and probably won't grip.
- Hidden supports can't be seen in photos, so they are new designs.

## Credits

- The tram follows the brick-built G Class tram by **MaxProduction16**, whose video guided the interior. This is a separate digital rebuild, and its internal structure differs.
- Part shapes come from the [LDraw parts library](https://www.ldraw.org/) (CC BY). The library is not included here.
- Part, colour and element data come from [Rebrickable](https://rebrickable.com/).

LEGO is a trademark of the LEGO Group, which does not sponsor or endorse this project. It is also not connected with Yarra Trams, BrickLink or Rebrickable.
