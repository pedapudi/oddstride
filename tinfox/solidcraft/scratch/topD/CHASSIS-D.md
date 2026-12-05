# Chassis D mechanical release candidate

The stock thighs are restored. The knee connectors use the existing openings and the front cables bend tangentially outside the rim. Both front crown wings clear the grown leg envelope. The revised lower door screw pad carries its load above the trim.

## Parts and budget

| Process | Pieces | CAD mass |
|---|---:|---:|
| CNC 6061 end frames | 2 | 665 g |
| Cut and brake 5052-H32 spine and pack bridge | 3 | 360 g |
| FDM ASA skins, optics carrier and integrated retainers, PAHT-CF rack, PETG-CF receiver | 8 | 899 g |
| Cut stainless gates and pivot pins | 4 | 4 g |
| **Fabricated body** | **17** | **1.928 kg** |

The pan, crown, and access door incorporate the ten former gland solids. The pan combs open toward the fixed leads. The body retains **44 ISO 4762 screws**, 26 M3 × 10 and 18 M4 × 16, and four locating dowels. The previous budget assumptions give **$406 with new frames or $190 with reworked frames**, including common hardware and excluding freight, electronics, packs, limbs and wiring.

## Assembly

Join and fixture the spine, locate the end frames on dowels, and fit the bridge, receiver, rack and optics. Install the boards with packs detached. Lay the fixed leads in the open races, then fit the crown, side door, bay lid and pan. Install the leg modules, mate their exterior disconnects, and slide in the packs after checking capture. Four captive M3 screws release the pan.

## Checks

| Check | Result |
|---|---|
| 698-pose leg sweep | Zero overlaps, 1.345 mm minimum at the front-right thigh and roll housing. Minimum crown gap 4.376 mm. |
| Harness | Standing, both tucks and 698 sweep poses meet the relative-motion rules. Radii, D86 lengths and standing withdrawals pass. |
| Pan at 80 N | 9.09 MPa against 27 MPa through-layer. At each matched race section, modulus is at least 1.134× original and bending stiffness 1.062×. The standing pan drop clears the leads in the sampled 55 mm stroke. |
| Crown and pack supports | Crown 21.81 MPa at 40 N. At 6 g, bridge 23.40 MPa, fingers 15.42 MPa, receiver 9.07 MPa. Spine twist estimates 0.261° at 33.8 N·m. |

Bench checks cover mounted stock-thigh load sharing, clip retention and seal wear, the seam and pack latches, physical withdrawal tolerances, and the 40 A electrical check. [Mechanical report](../delegate/harness-astra/report-7.md) · [Private assembly](port_harness/ReleaseInstalled.sc)
