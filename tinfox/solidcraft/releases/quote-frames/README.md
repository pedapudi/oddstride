# Tinfox frame quote sheet (first drop, current deck)

**DXF UNITS: MILLIMETRES (1:1, $INSUNITS 4).** If the form wants inches, choose "millimeters" or convert on upload; do not scale.
Details: NOTES.txt (bend model, every hole). Summary row per part: TABLE.txt. Re-import check: scratch/quote/check.txt.
Each DXF has a marked PNG of the same base name. PNG key: red = tapped hole (M3 or M4, size in legend), blue = PEM nut hole, green = plain M4 clearance (4.5 mm), orange = hip sleeve socket 8.06 mm (reamed, not tapped). Black = cut outline, blue/magenta lines = bend lines (layers BEND_UP / BEND_DOWN; they are not to be cut).
Deck hole pattern (A deck, B deck) may still change after the body gate; the deck and tray (floor) will follow as a second drop.

Qty per robot / for 2 robots. "Bend lines" = present on their own layer in the DXF. Countersinks: none are modelled or recorded for any part. Deburr: YES for all (recommendation, not a model record: cut edges and drilled/tapped holes in hand-assembled aluminium).

## Frame A (bent sheet floor and deck, flat plate walls)

| file | service | material, thickness (as recorded) | qty 1 / 2 robots | bends | hardware insertion | tapping | notes |
|---|---|---|---|---|---|---|---|
| A/a_floor.dxf (.png) | laser cut + bending (+ PEM) | 5052-H32 aluminum, 0.125 in (3.175 mm) | 1 / 2 | 4, 90 deg, inside R 3.175 mm; bend lines in DXF | 4 x PEM S-M4-2 self-clinching nut (generator process note; the model's hardware table lists it as an M4 nut, hole 5.4 mm); press from the viewed face | none (do not tap the PEM holes) | 8 sleeve sockets 8.06 mm: ream if over 8.12; 8 plain 4.5 mm |
| A/a_deck.dxf (.png) | laser cut + bending + tapping | 5052-H32 aluminum, 0.125 in (3.175 mm) | 1 / 2 | 2, up, 90 deg, R 3.175 mm; bend lines in DXF | none | 29: 25 x M3 x 0.5 (hole 2.5 mm) + 4 x M4 x 0.7 (hole 3.3 mm) | 14 plain 4.5 mm, 4 slots 14 x 18 R4 |
| A/a_end_wall_front.dxf (.png) | laser or waterjet cut + tapping | 6061-T6 aluminum plate, 0.375 in (9.525 mm) | 1 / 2 | 0 | none | 10 x M4 x 0.7 through (hole 3.4 mm) | request drill-and-tap for the holes |
| A/a_end_wall_rear.dxf (.png) | laser or waterjet cut + tapping | 6061-T6 aluminum plate, 0.375 in (9.525 mm) | 1 / 2 | 0 | none | 10 x M4 x 0.7 through (hole 3.4 mm) | differs from front only in the deck holes |
| A/a_rear_block.step | CNC machining (saw, drill, tap) | 6061-T6 aluminum bar, 1/2 x 5/8 in, cut to 66 mm | 1 / 2 | 0 | none | 4 x M4 x 0.7 (hole 3.3 mm) | 2 x 4.5 mm through with 8 mm x 7 mm counterbore |
| A/a_stop_block.step | CNC machining (option; PETG-CF print is the recorded alternative) | 6061-T6 aluminum, from 31.5 x 50 x 57 mm stock | 2 / 4 | 0 | none | none | 2 x 4.5 mm clearance through the foot |

Alloy note: the A floor and deck are recorded as 5052-H32 because they bend (the generator states B's flat deck is 6061-T6 but A bends, so 5052). 5052-H32 is the usual bending alloy; whether the vendor lists 0.125 in in that alloy is unverified. The model material is not changed.

Frame A purchased or printed, not made by the vendor (recorded in part notes): M4 ISO 4762 screws (hip M4 x 30 x 4 per end; floor flange M4 x 12 x 2 per end; stop block M4 x 16 x 2 per end; front deck tabs M4 x 12 x 2; rear bar M4 x 16 x 2 and deck M4 x 12 x 4), the shared 8 x 17.15 hip sleeves (same part as frame B), PEM nuts if the vendor does not insert them, and the stop blocks if printed (PETG-CF, M4 washers).

## Frame B (flat plate floor and deck, CNC end frames)

| file | service | material, thickness (as recorded) | qty 1 / 2 robots | bends | hardware insertion | tapping | notes |
|---|---|---|---|---|---|---|---|
| B/b_floor.dxf (.png) | laser or waterjet cut | 6061-T6 aluminum sheet, 0.125 in (3.175 mm) | 1 / 2 | 0 | none | none | 8 plain 4.5 mm; doubles as the pack tray |
| B/b_deck.dxf (.png) | laser or waterjet cut + tapping | 6061-T6 aluminum sheet, 0.125 in (3.175 mm) | 1 / 2 | 0 | none | 29: 25 x M3 x 0.5 (hole 2.5 mm) + 4 x M4 x 0.7 (hole 3.3 mm) | 20 plain 4.5 mm, 4 slots 14 x 18 R4 |
| B/end_frame.step | CNC machining (3-axis, 4 setups) | 6061-T6 aluminum plate, from 2.75 in (about 70 mm) stock, about 194 x 95.25 mm | 2 / 4 (rear is the front turned 180 deg) | 0 | none | 16 x M4 x 0.7 (hole 3.3 mm): 4 hip, 2 cradle root, 6 deck, 4 floor | 4 counterbores 8.06 x 1.15 mm; one sharp inside corner each side of the roll-stop web (see NOTES.txt) |

Frame B purchased or printed (recorded): the shared 8 x 17.15 hip sleeves; M4 screws for hip, deck, floor and cradle root (lengths and counts for B are not recorded in the files read here: unrecorded). No printed parts recorded for B.

## Not recorded anywhere I read
Surface finish or anodize, tolerances, cut-edge quality, sheet stock sizes beyond thickness, a CLS-type PEM part number (only "S-M4-2" is recorded), vendor availability of any listed alloy and thickness, stock or delivery.
