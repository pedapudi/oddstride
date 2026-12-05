# breakout6 (six-outlet breakout, D77): copper, DRC, heat

Board 91.0 x 69.0 mm, six layers (JLC06161H-7628, 2 oz outer, 1 oz inner), one design fitted twice. Project: tools/out/breakout6. Scripts here: place_breakout.py, build_copper.py, measure.py, make_specs.py, trunk_section.py; results in check/, post-*.json, rules.json, renders/.
State on 2026-12-04. The board has six expanded mounting-hole keep-outs, revised legends and three top fiducials. KiCad DRC with schematic parity reports zero errors, unconnected items and parity issues.

For a clean build, run `place_breakout.py`, `gen.py`, `place.py --no-auto` and `build_copper.py`. Run KiCad DRC with schematic parity and `measure.py` on the filled board. The copper script places all tracks and pours directly.

## Outline, holes, plugs and fuses

- The 91.0 × 69.0 mm outline and all six 3.2 mm mounting holes follow [ENVELOPE.txt](ENVELOPE.txt). Every layer has a 4.60 mm keep-out from each hole centre for pours, tracks and vias. The fixed 14 mm link lands reach 4.02 mm from H_BRK_1 and H_BRK_2. See the H_BRK_2 assembly rule under Owner items.
- The six XT30 mating faces sit 0.50 mm inside the board edge. The nearest mounting hole to each plug is 13.6 to 18.7 mm away. The M5 link pads each have twelve 0.60 mm plated barrels in addition to the M5 barrel.
- The indicator groups for outlets 2, 3 and 6 shift by 0.95 mm east, 1.40 mm west and 0.95 mm west, respectively. The outlet 4 LED shifts 2.95 mm west. Its signal crosses the outlet on B.Cu between two off-pad vias, which preserves continuity of the front pour.
- The three fiducial centres are (22.0, 27.0), (85.8, 34.5) and (18.0, 64.0) mm from the northwest corner. Each is a Ø1.0 mm top copper circle with a Ø2.0 mm mask opening. The closest opening edge is 4.0 mm inside the outline. Board graphics keep the fiducials out of the schematic, BOM and placement file because the build contract requires every footprint in the parts list.

## Copper
- F.Cu and B.Cu carry VBUS_MOTOR, PWR_GND and the six outlet pours. PWR_GND also fills In1 and In3. VBUS_MOTOR fills In2 and In4. Both plane pairs sit 0.50 mm inside the outline.
- The filled VBUS_MOTOR areas are 1452 mm² on F.Cu, 1512 mm² on B.Cu and 4900 mm² on each inner plane. The corresponding PWR_GND areas are 2459, 2507 and 5107 mm².
- Each positive XT30 pad joins three nominal 1.0 mm spokes on each outer layer. The clearance to the ground pad removes the fourth spoke. C_BRK_BULK pad 2 joins PWR_GND through its In1 and In3 spokes. The link pads use solid connections.
- The board has 107 ground and 57 supply stitching vias with Ø0.80 mm lands and Ø0.40 mm drills. The 18 indicator tracks are 0.30 mm wide.
- XT30 pins 3 and 4 have only their pads. Blade tip strips contain only their clip net on F.Cu, with solder mask outside the clip lands.

| Outlet net | F.Cu fill (mm²) | B.Cu fill (mm²) |
|---|---:|---:|
| VBUS_X30_1 | 112 | 122 |
| VBUS_X30_2 | 193 | 197 |
| VBUS_X30_3 | 148 | 150 |
| VBUS_X30_4 | 252 | 250 |
| VBUS_X30_5 | 152 | 155 |
| VBUS_X30_6 | 193 | 197 |

The outlet 3 pour passes west of H_BRK_3 with at least 2.96 mm of filled width on each outer layer across the hole's constriction. The outlet netclass requires 2.90 mm.

## Rules (measure.py, rules.json)
| Rule | Measured | |
|---|---|---|
| Plug pitch 23.5, mating face 0.5 inside edge | 23.5, 0.5 | pass |
| Hole within 25 mm of every plug | worst 18.7 mm (J1) | pass |
| Clip rows 13.5 mm, fuse lane 10 mm, pair spacing 15.1 | 13.5, 6/6, 15.1 | pass |
| Blade strips: only clip net, no vias | 0 foreign items, 24 strips | pass |
| LED within 10 mm of fuse | 1.26 to 6.94 mm | pass |
| D76 parts on 0.3 mm tracks | widths [0.3] | pass |
| C_BRK_BULK within 30 mm of PLUS / MINUS | 15.84 / 18.89 mm; outside link strip | pass |
| 7.5 mm free round link pads | none inside | pass |
| Hole centre to routed copper, all layers | 4.602 mm minimum at each hole | pass |
| Hole centre to copper lands | 4.02 mm at the fixed H_BRK_1 and H_BRK_2 link lands | owner items |
| Pins 3 and 4 no copper | 24/24 | pass |
| 0.6 mm outer spacing at 58.8 V (extra_rules) | DRC clean | pass |
| Required silk legends, 1.0 mm minimum height and 3.50 mm hole clearance | All present. Text bounds clear hole centres by 3.53 mm or more. | pass |
| Clip metal 3 mm from other metal | 2.89 mm (XF_X30_4_2 to R_FUSE_X30_4.1) | FAIL |

## DRC with schematic parity

KiCad 9.0.8 reported zero errors, unconnected items and parity issues. Six warnings remain where XT30 footprint outline lines cross solder-mask openings. The previous additional checks reported 215 screen failures for individual stitching barrels and pour width declarations. The selected far-outlet load uses the combined copper model below.

## Ratings and heat

The model uses 100 °C copper resistivity and 10 W/m²K convection on both faces. The temperature figures are rise above ambient. Cases (a) and (c) retain the earlier copper model. Case (b) uses the revised board.
Owner decision D79: main path 60 A continuous / 100 A for 10 s on the motor board; this board half: 30 A continuous, 50 A for 10 s.
| Case | Copper loss W (VBUS / GND / outlets) | Worst drop mV (VBUS / GND) | Peak rise K |
|---|---|---|---|
| (a) 30 A, 5 A on each of six outlets | 0.189 / 0.134 / 0.057 (total 0.379) | 8.1 / 6.1 | 3.4 (acceptance 20) |
| (b) 30 A on J3 and J6 (15 A each, farthest) | 0.376 / 0.262 / 0.216 (total 0.854) | 13.2 / 9.5 | 8.01 at (83.5, 15.5), up from 7.34 K and below the 20 K limit |
| (c) 50 A, 8.33 A on each of six | 0.524 / 0.372 / 0.158 (total 1.054) | 13.6 / 10.2 | 9.6 |
- The earlier case (c) gives adiabatic estimates of 2.7 K additional rise in VBUS_MOTOR and 1.5 K in PWR_GND for a 10-second, 50 A burst. The burst estimate is a copper-mass average.
- The narrowest main copper per ampere across the six layers is 4.17 mm² for 20 A at x = 42.00 mm on VBUS_MOTOR and 6.61 mm² for 30 A at x = 28.25 mm on PWR_GND. The corresponding 2 oz copper widths are 59.6 and 94.5 mm. The cut currents assume five amperes per outlet.
- Case (b) gives a peak via current of 1.047 A. No via exceeds its model limit. The narrowest effective section on outlet 3 is 0.2768 mm² at the XT30 positive pad relief. [Far-outlet model](post-far30.json).
- Link pads: 12 vias + the M5 hole, per pad, three pads (PLUS, MINUS, MINUS_2); ground splits over two links.

## Owner items
1. Check plastic fuse-puller access at outlets 1 and 4 on the first board. The minimum pad-to-pad clearance is 2.89 mm between XF_X30_4_2 and R_FUSE_X30_4 pad 1. The mechanical target is 3.00 mm.
2. Measure pin and spoke temperatures at 25.7 to 30 A on a first article. Each positive XT30 land uses three nominal 1.0 mm spokes per outer layer. Previous estimates from the IPC-2221 and 2152 fits gave 26 and 56 K at 25.7 A, and 38 and 76 K at 30 A. The estimates omit heat spreading into the plug and joint.
3. Assembly rule — **nylon washer, or no washer under the screw head at H_BRK_2**. The hole and positive link pad centres are 11.02 mm apart. Subtracting the 7.00 mm pad radius and 3.50 mm washer radius leaves 0.52 mm, below the 0.60 mm metal-to-live-pad clearance. The comparable H_BRK_1 link land is grounded.
