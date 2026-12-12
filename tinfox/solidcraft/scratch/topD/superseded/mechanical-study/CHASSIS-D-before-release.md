# Chassis D

**Mechanical release is open.** Harness routing passed its relative-motion checks. The body still contacts the front thighs in curb transfer, and the relieved pan and thigh pockets exceed their printed-material stress limits in local screening.

## Parts and budget

| Process | Pieces | CAD mass |
|---|---:|---:|
| CNC 6061 end frames | 2 | 665 g |
| Cut and brake 5052-H32 spine and pack bridge | 3 | 360 g |
| FDM ASA skins and optics carrier, PAHT-CF rack, PETG-CF receiver | 8 | 841 g |
| FDM TPU gland solids | 10 | 72 g |
| Cut stainless gates and pivot pins | 4 | 4 g |
| **Fabricated body** | **27** | **1.942 kg** |

The estimated body cost is **$406 with new frames or $190 with reworked frames** before freight, including common hardware. The body uses **44 ISO 4762 screws**, 26 M3 × 10 and 18 M4 × 16, plus four locating dowels. The CAD mass excludes electronics, packs, motors, limbs, wiring, common fasteners and the production clips. Eight gland halves account for ten CAD solids because each upper rear gland separates into two pieces.

## Assembly

Join and fixture the spine, locate the end frames on dowels, then attach the pack bridge, receiver, rack and optics. Install and connect the boards with the packs detached. Route the harness through the open races and split glands. Fit the crown, side door, bay lid and four-screw pan. Install the leg modules and exterior disconnects, then slide the packs into the verified rail gates.

## Checks

| Check | Result |
|---|---|
| Spine at 33.8 N·m | 0.261° estimated twist, with a continuous shear path |
| 6 g pack case | 23.40 MPa bridge, 15.42 MPa finger and 9.07 MPa receiver. The crown clears the loaded support. |
| Printed skin | Crown 21.81 MPa at 40 N against 27 MPa. Pan 67.27 MPa at 80 N against 27 MPa. |
| Thigh pocket | Front-left free-section estimate 46.1 MPa at operating peak against the 15 MPa print screen. The mounted joint needs load verification. |
| 698-pose leg sweep | 14 poses below 1.199 mm, with up to 353.86 mm³ of native crown/thigh overlap. The same crown cases occur before the harness edits. |

Bench work covers seam slip, rail capture, notch load sharing, pan handling, board-guide support, gland and clip retention, and the 40 A harness check. [Assembly and calculation details](dfma_assembly.md) · [Mechanical report](../delegate/harness-astra/report-6.md)
