---
name: brick-moc-builder
description: Recreate a LEGO MOC or a real object as a buildable digital brick model from photos or video, then check it, price it, compare it with the photos, and make instructions, renders and an assembly GIF. Use this whenever someone wants a LEGO or brick model of something, shares photos of a MOC to copy or improve, mentions .ldr, .mpd, .io or .lxf files, BrickLink Studio, Rebrickable, Pick a Brick or a parts list, asks how a build is held together, wants overlaps or gaps found, wants cheaper parts, brick instructions, brick renders or display scenes, or asks where to share a MOC, even if they only ask for one of these steps.
---

# Brick MOC builder

Turns pictures into a brick model that a person can actually buy and build. The hard part is rarely the drawing. It is being honest about what the photos show, what holds together, and what has not been tested.

## Start here

1. Set up the tools (once per session): `references/tools.md`. Every script needs `LDRAW_DIR`.
2. Decide which stages the user wants. They can be used alone: someone with a finished `.mpd` may only want prices.
3. Read the reference for a stage before starting it.

| Stage | Read | Run |
|---|---|---|
| Study photos or video, build the model | `references/recreating.md` | your own model script |
| File formats, part library | `references/file-formats.md` | `load_test.py` |
| Does it hold together? | `references/assembly-checks.md` | `check_build.py` |
| Compare with the photos | `references/photo-comparison.md` | `overlay.py` |
| Parts, prices, swaps | `references/parts-and-prices.md` | `price.py` |
| Instructions | `references/instructions-and-animation.md` | `plan_steps.py`, `make_instructions.py` |
| Assembly GIF | `references/instructions-and-animation.md` | `make_animation.py` |
| Catalogue views, lit renders, scenes | `references/renders.md` | `render_views.py`, `photo_render.py` |
| Where to share it | `references/sharing.md` | |

## Order of work

Work in this order, because each stage depends on the one before. A change to the model makes every later output wrong, so regenerate all of them together.

1. **Collect.** Ask for the largest photos available, from every side. Settle early: exact copy or own version, display or running, budget. If the user names several sources, find out which one rules which part. Example: "interior from the video, outside from my photos".
2. **Measure and build.** Count studs in square-on photos first. Build in submodels that match how it is really put together.
3. **Check.** Run `check_build.py` after every change. Overlaps and loose groups must be 0, or explained one by one.
4. **Compare.** Lay the model over the photos. Fix the biggest visible difference, then repeat. Stop when differences are smaller than the measuring error.
5. **Price.** Do this before calling the design done. One rare part can cost more than fifty common ones.
6. **Plan the build.** `plan_steps.py` proves that every part has a way in. A stuck part means changing the design, not the instructions.
7. **Load test.** Open the file in independent software. This finds parts that exist only in your own library.
8. **Instructions, animation, renders.** Look at sample pages and frames before each full run.
9. **Share.** Settle permission and credit first.

## What to tell the user

Say plainly, every time:

- **What was tested and how.** "Checked by computer" and "built with real bricks" are different claims. Say if nobody has built it, and suggest building one section before ordering everything.
- **What still differs from the photos**, with a size in millimetres where you can.
- **What is guessed.** Hidden supports can't be seen in photos, so they are your design.
- **Which prices were seen and which were estimated.**
- **What a strength claim rests on.** Follow the path from a part to the chassis. Two brackets that both end in a single jumper stud are two studs, not four.

## Limits

- Credit the original builder in the model file, the instructions and any post. Recommend asking them before sharing a copy.
- Photos belong to whoever took them. Keep comparison sheets and photo composites private unless the user has permission. Renders made only from the model are safe to share.
- Use generic signs in scenes. Leave out brand logos, transport logos and known characters.
- "LEGO" goes in descriptions, not in the name of the product or site. Add: "LEGO is a trademark of the LEGO Group, which does not sponsor or endorse this."
