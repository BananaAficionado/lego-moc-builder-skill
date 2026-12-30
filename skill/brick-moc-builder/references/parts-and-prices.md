# Parts, prices and swaps

## Where to look
| Need | Source |
|---|---|
| Does this part exist in this colour? In how many sets? | Rebrickable part page. Whole database: rebrickable.com/downloads (`elements.csv`, `inventory_parts.csv`, `colors.csv`) |
| No web access | Copies of those tables on GitHub, for example `kiliantscherny/Fun-With-LEGO-data`. Check the date, new parts will be missing |
| LEGO's own price | lego.com Pick a Brick, searching by **element ID** (part and colour together): `.../pick-and-build/pick-a-brick?query=<element>` |
| Second-hand and shop prices | BrickLink item pages, BrickOwl |
| Parts list from the model | `price.py model.mpd out` |

Respect each site's rules. BrickLink blocks automated reading of its price guide pages, so use the normal item page or ask the user. Look at prices from the user's own country, in their currency. Note the date.

Don't assume "in the database" means "in stock".

## Exact part or cheaper part?
| Situation | Choose |
|---|---|
| Hidden from every side | Cheapest colour, always. `price.py` finds these by looking from 14 sides |
| Visible, exact part costs about the same | Exact |
| Visible, exact part is dear, swap leaves an extra seam | Ask the user, with a picture and the saving |
| Defines the look (curved windscreen, nose slope) | Exact, even if dear |
| Carries load | The stronger one, even if dearer |
| Last few pieces that need another seller | Swap. Postage usually costs more than the parts |

Common swaps, visible change in brackets:
- Two short plates or tiles for one long one (a seam, and weaker).
- 1 x 2 plus 1 x 2 for a rare 1 x 4 in a new colour (a seam).
- Older mould for a newer one, such as 4865a or 4865b (tiny edge change).
- Ordinary plate for a jumper plate (moves half a stud, so usually not possible).
- Trans-Black for Trans-Brown (slightly cooler tint; don't mix them in one window).
- A sticker or printed part for a brick-built pattern (only if the user agrees).

Rerun `check_build.py` after every swap.

## Outliers
`price.py --prices prices.csv` flags a lot when:
- it costs over 3 times what the same part costs in other colours
- one piece costs over 12 times the typical piece in the model, and over 1.00
- it came in fewer than 4 sets in that colour
- no seller has enough
- nobody sells it

Real example: the tram's door windows use 140 transparent brown 1 x 2 plates. Listings ran from A$0.25 to A$0.91 each, against about A$0.06 in grey. They are all visible, so colour can't change freely. The useful question for the user is whether one-piece panels or Trans-Black plates would do instead.

For each flag, tell the user: the part, how many, the cost, why it is there, and a swap with what it changes. Never swap a visible part without saying so.

## Comparing sellers
- Use the price at the quantity needed. The cheapest listing often has two pieces.
- Take a typical price (about the 5th to 10th cheapest with enough stock), not the lowest.
- LEGO sells most common parts but not all colours or older parts. BrickLink has nearly everything, over several shops.
- Usual best plan: common parts from LEGO, the rest from one or two BrickLink shops. In the tram, small parts on BrickLink cost about 0.63 of LEGO's price before postage.
- Mark every price as **seen** or **estimated**. State what is left out: postage, minimum orders, minifigures, track, motor.

## Files to give the user
- Rebrickable import: `Part,Color,Quantity` with Rebrickable colour numbers.
- LEGO order: `elementId,quantity`.
- BrickLink wanted list: XML with `ITEMTYPE`, `ITEMID`, `COLOR` (BrickLink colour numbers) and `MINQTY`.
- A readable list with names and colours in words.

Names differ. LDraw often stores one real part as two (hinge halves 2429 and 2430 are sold as one), or uses another number. Put these in `aliases.json`. Check that totals in the parts list, instructions and price list are equal.
