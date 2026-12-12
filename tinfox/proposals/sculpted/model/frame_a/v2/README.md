# Tinfox body frame A, version 2

Frame A is a proposal for the Tinfox body frame. It uses flat laser-cut sheet, bent where needed, and is sized
for SendCutSend. The vendor supplies every thread as a factory-installed PEM self-clinching nut. The owner does no
tapping or drilling, and the frame uses no loose nuts. The design review, checks and hand calculations are in
[`../fusion_native/audits/frameA-review.md`](../fusion_native/audits/frameA-review.md).

`frame_a.py` builds every part from the same flat panel outlines and bend definitions. It writes the 3D STEP
solids and the DXF flat patterns from those outlines, so the two cannot drift apart. The DXF files contain
true arcs and circles. Run it with:

    /home/sunil/git/oddstride/tinfox/.venv/bin/python -I frame_a.py

Outputs:

- `step/`: one STEP file per part, plus `frame_a_v2_assembly.step` with the hardware placed;
- `dxf/`: flat patterns for the laser-cut parts;
- `mesh/`: STL files used for the clearance checks;
- `frame_a_parts.json`: flat sizes, bend counts and masses.

Coordinates are the Tinfox assembly frame in mm: X forward, Y left, Z up.

## Parts to order

| Part | Qty | Material | Flat size (mm) | Bends | Factory hardware | Taps |
|---|---|---|---|---|---|---|
| `floor` | 1 | 5052-H32 aluminium, 0.125 in | 479.8 × 283.6 | 5 × 90°, inside radius 1t | 18 × PEM S-M4-0 (8 hip, 2 post clamp, 4 cradle root, 4 contact carrier) | none |
| `deck` | 1 | 5052-H32 aluminium, 0.125 in | 376.6 × 237.4 | 3 × 90°, inside radius 1t | 10 × PEM S-M4-0 (4 post clamp, 3 wall, 3 inner wall top) | none |
| `inner_wall` | 1 | 5052-H32 aluminium, 0.125 in | 112.0 × 132.4 | 2 × 90°, inside radius 1t | 3 × PEM S-M4-0 | none |
| `hip_post` | 2 (one DXF) | 6061-T6 aluminium, 0.250 in | 50.0 × 92.0 | none | 1 × PEM S-M4-0 each (stop retainer) | none |
| `bump_stop` | 2 (front, rear mirror) | PETG, printed on its flat underside | about 97 × 36 × 22.5 | — | — | — |

The order totals four laser-cut parts (five pieces), ten bends and 33 PEM S-M4-0 nuts. The
aluminium weighs about 1.18 kg.

Bends assume K = 0.42 and an inside radius equal to the thickness, which gives a 90° bend allowance of
7.082 mm. Check the K-factor and the minimum flange length for 0.125 in 5052 in the SendCutSend bending
calculator before ordering.

## Purchased hardware

| Item | Qty | Use | Source |
|---|---|---|---|
| ISO 4762 M4 × 30 socket-head cap screw, class 10.9 or 12.9 steel | 8 | hip bolts | Amazon.com |
| ISO 4762 M4 × 16 socket-head cap screw, class 10.9 or 12.9 steel | 8 | 6 post clamps, 2 stop retainers | Amazon.com |
| ISO 4762 M4 × 10 socket-head cap screw, class 10.9 or 12.9 steel | 9 | torsion-cell seams | Amazon.com |
| Washer, 15 mm OD × 4.3 mm ID × 1.2 mm, steel | 8 | under the hip bolt heads | Amazon.com |
| 6063-T6 aluminium tube, 8 mm OD × 5 mm ID, cut to 22.45 mm | 8 | hip sleeves | McMaster-Carr (verify temper) |

The design uses three screw lengths and one thread size. Use steel screws rather than stainless steel. The
proof margin is set for class 8.8 or better.

## Assembly order

1. Fit the `inner_wall` bottom flange onto the floor. Its PEM nuts face up inside the cell. Drive the three
   M4 × 10 screws upward from the belly.
2. Set the deck on the floor. The deck's −Y down-flange slides inside the floor wall, and its two hip flanges
   lap inside the floor hip flanges with a 0.2 mm gap that the post clamp screws close.
3. Drive the three M4 × 10 wall screws along +Y through the floor wall into the deck flange nuts. Reach them
   through the open −Y side door, at Z 10.
4. Drive the three inner-wall top screws upward from the empty pack bay into the deck nuts.
5. Place each `hip_post` against its floor hip flange. Drive the three M4 × 16 clamp screws at Y 0 and
   Z +26, +2 and −27.
6. Slide each `bump_stop` up over its post tab. Drive the M4 × 16 retainer through the bore in the fin into
   the tab nut, snug only (about 0.5 N·m).
7. Fit each leg. Press its sleeves through the post holes until they seat on the floor flange. Then add the
   washers and M4 × 30 bolts, tightened to 1.5 N·m with medium-strength threadlocker.

To remove a leg, take off the shoulder enclosure first. Roll the leg about +30° by hand, remove its two hip
bolts, pull it 7 mm along X to free the sleeves, then lift it straight outward along Y. The packs stay in place.
