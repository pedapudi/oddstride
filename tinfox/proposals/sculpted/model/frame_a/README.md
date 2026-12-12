# Tinfox body frame A, version 3

Frame A is a proposal for the Tinfox body frame. It uses flat laser-cut aluminium, bent where needed, sized for
SendCutSend. It takes the place of frame B's two machined end frames, deck and floor, and keeps frame B's deck and
floor planes and outlines, so the shells, rails, packs and doors meet the same interfaces. The owner does no
tapping or drilling: SendCutSend taps the 6061 parts and installs the four PEM nuts. The design review, checks,
hand calculations, cost estimate and handover notes are in
[`../fusion_native/audits/frameA-review.md`](../fusion_native/audits/frameA-review.md). Version 2 is kept in `v2/`.

`frame_a.py` builds every part from one set of flat panel outlines and bend definitions, and writes both the 3D
STEP solids and the DXF flat patterns from them. The DXF files contain true arcs and circles. Run it with:

    /home/sunil/git/oddstride/tinfox/.venv/bin/python -I frame_a.py

Outputs: `step/` (one STEP per part, plus `frame_a_v3_assembly.step` with the hardware placed), `dxf/` (flat
patterns), `mesh/` (STL files used for the clearance checks) and `frame_a_parts.json` (flat sizes, bends, masses
and hardware counts). Coordinates are the Tinfox assembly frame in mm: X forward, Y left, Z up.

## Parts to order

| Part | Qty | Material | Flat size (mm) | Bends | Factory work |
|---|---|---|---|---|---|
| `floor` | 1 | 5052-H32 aluminium, 0.125 in | 488.8 × 200.0 | 4 × 90°, inside radius 1t | 4 × PEM S-M4-0 (cradle root; the two rear ones are optional) |
| `deck` | 1 | 6061-T6 aluminium, 0.125 in | 293.0 × 197.0 | none | 2 × M4 tapped (rail ties at Y +91) |
| `hip_post` | 2 (one DXF) | 6061-T6 aluminium, 0.375 in | 50.0 × 123.0 | none | 6 × M4 tapped each |
| `bump_stop` | 2 (front, rear mirror) | PETG, printed on the fin side | about 101 × 31 × 27.5 | — | — |

Three laser-cut designs (four aluminium pieces), four bends, four PEM nuts and 14 tapped holes. The aluminium
weighs about 1.15 kg. Bends assume K = 0.42 and an inside radius equal to the thickness (bend allowance
7.082 mm); confirm both in the SendCutSend bending calculator before ordering.

## Purchased hardware

| Item | Qty | Use | Source |
|---|---|---|---|
| ISO 4762 M4 × 40 socket-head cap screw, class 10.9 or 12.9 steel | 10 | 8 hip bolts, 2 stop retainers | owner stock / Amazon.com |
| ISO 4762 M4 × 8 socket-head cap screw | 2 | deck retainers in the post top tabs | owner stock / Amazon.com |
| Washer, 15 mm OD × 4.3 mm ID × 1.2 mm, steel | 8 | under the hip bolt heads | Amazon.com |
| 6063-T6 aluminium tube, 8 mm OD × 5 mm ID, cut to 19.28 mm | 8 | hip sleeves (FUSION-9 sleeve, shorter) | McMaster-Carr (verify temper) |

The four rail-tie M4 × 8 screws and the two cradle-root screws belong to the rails and cradle, as in frame B.

## Assembly order

1. Drop each `hip_post` into the floor from above: its bottom tab passes through the slot in the floor bridge and
   its shoulders rest on the bridge strips. Its outer face lies against the floor hip flange.
2. Lower the deck so the post top tabs pass through the deck slots. Drive one M4 × 8 into each tab from the inner
   (body) side; its head holds the deck down. With the shoulder enclosure fitted, this screw is a service step:
   lift the enclosure to reach it.
3. Slide each `bump_stop` up over its post tab under the floor and drive the M4 × 40 retainer along X through the
   bore in the fin into the tab, snug only (about 0.5 N·m).
4. Fit the rails, enclosure and sensor cradle as for frame B.
5. Fit each leg: push its sleeves through the floor hip flange until they seat on the post, then fit the washers
   and the M4 × 40 hip bolts (1.5 N·m, medium-strength threadlocker).

To swap a leg with the body fully assembled: remove its two hip bolts, pull the leg 4 mm along X to free the
sleeves from the floor flange, then move it outward along Y while descending 0.35 mm per mm of Y. Refit in reverse.
