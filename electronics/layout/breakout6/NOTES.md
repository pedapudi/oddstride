# breakout6 (six-outlet breakout, D77): copper, DRC, heat

Board 91.0 x 69.0 mm, six layers (JLC06161H-7628, 2 oz outer, 1 oz inner), one design fitted twice. Project: tools/out/breakout6. Scripts here: place_breakout.py, build_copper.py, measure.py, make_specs.py, trunk_section.py; results in check/, post-*.json, rules.json, renders/.
Flow: place_breakout.py, gen.py, place.py --no-auto, build_copper.py, check.py, measure.py. No router was used; all copper is written from the current path.

## Outline, holes, plugs, fuses (positions: ENVELOPE.txt, unchanged)
- Outline 91.0 x 69.0. Holes H1 (3.7,18) H2 (3.7,51) H3 (87.3,18) H4 (87.3,51) H5 (47.38,18) H6 (43.62,51), 3.2 mm, copper keep-out r 3.5 on all layers. Nearest hole to each plug 13.6 to 18.7 mm (rule 25).
- Plugs J1..J3 N, J4..J6 S at x 32.08, 55.58, 79.08; fuses F1..F6 per ENVELOPE.txt; link pads x 12.6, y 11.5 (MINUS_2), 34.5 (MINUS), 57.5 (PLUS), 14 mm, 12 vias each plus the M5 hole (13 plated pads per link, 0.6 mm drills).

## Copper
- F.Cu and B.Cu: VBUS_MOTOR, PWR_GND and six outlet pours (VBUS_X30_1..6, 183 / 188 mm2 each on F / B) side by side, same regions both sides. In1 and In3: PWR_GND planes. In2 and In4: VBUS_MOTOR planes (0.5 mm inset).
- Filled areas mm2: VBUS_MOTOR F 1503, B 1547, In2 5040, In4 5040. PWR_GND F 2511, B 2562, In1 5248, In3 5248.
- Plug, clip, capacitor pads on the footprint spokes (1.0 mm, 0.5 mm gap; C_BRK_BULK 1.5 mm); link pads solid.
- Stitching vias 0.8/0.4: PWR_GND 111, VBUS_MOTOR 60 (plus 12 in each link pad). Tracks: 16 x 0.3 mm (FLED nets).
- Pins 3 and 4: pads only. Blade strips: own clip net on F.Cu, masked, no vias or tracks.

## Rules (measure.py, rules.json)
| Rule | Measured | |
|---|---|---|
| Plug pitch 23.5, mating face 0.5 inside edge | 23.5, 0.5 | pass |
| Hole within 25 mm of every plug | worst 18.7 mm (J1) | pass |
| Clip rows 13.5 mm, fuse lane 10 mm, pair spacing 15.1 | 13.5, 6/6, 15.1 | pass |
| Blade strips: only clip net, no vias | 0 foreign items, 24 strips | pass |
| LED within 10 mm of fuse | 1.26 to 7.06 mm | pass |
| D76 parts on 0.3 mm tracks | widths [0.3] | pass |
| C_BRK_BULK within 30 mm of PLUS / MINUS | 15.84 / 18.89 mm; outside link strip | pass |
| 7.5 mm free round link pads | none inside | pass |
| Holes out of main copper | 3.50 mm | pass |
| Pins 3 and 4 no copper | 24/24 | pass |
| 0.6 mm outer spacing at 58.8 V (extra_rules) | DRC clean | pass |
| Silk: legend, XT30 names, 20/40 boxes, LIT = FUSE OPEN, 4-WIRE warning (once per outlet edge), 1.0 mm min | all present | pass |
| Clip metal 3 mm from other metal | 2.89 mm (XF_X30_4_2 to R_FUSE_X30_4.1) | FAIL |

## DRC (check.py, KiCad 9.0.8, with parity)
0 errors, 0 unconnected, 0 parity; 9 warnings (8 silk over copper/mask, 1 silk overlap: two "FUSE OPEN" texts, S bands of columns 1 and 2; the E-edge text over hole H3/H4 area). check.py also lists 215 screen failures, unedited: 171 via barrel screening (0.31 A per via vs 50 A, counts each stitching via alone, not the parallel array), 22 "pour minimum width 0.25 mm" and 22 "empty or too narrow filled pour" (declared zone minimum width against a width the screen derives for each net on F, B and inner layers). post.py finds 0 vias over limit (max 1.34 A per via, 0.8 A (a)).

## Ratings and heat (post.py, copper at 100 C, h 10 W/m2K both faces, no radiation, ambient excluded; post-*.json)
Owner decision D79: main path 60 A continuous / 100 A for 10 s on the motor board; this board half: 30 A continuous, 50 A for 10 s.
| Case | Copper loss W (VBUS / GND / outlets) | Worst drop mV (VBUS / GND) | Peak rise K |
|---|---|---|---|
| (a) 30 A, 5 A on each of six outlets | 0.189 / 0.134 / 0.057 (total 0.379) | 8.1 / 6.1 | 3.4 (acceptance 20) |
| (b) 30 A on J3 and J6 (15 A each, farthest) | 0.363 / 0.254 / 0.189 (total 0.806) | 12.7 / 9.2 | 7.3 at (83.5, 17.5) (acceptance 20) |
| (c) 50 A, 8.33 A on each of six | 0.524 / 0.372 / 0.158 (total 1.054) | 13.6 / 10.2 | 9.6 |
- Burst 50 A for 10 s, adiabatic, from the (c) loss and copper mass (385 J/kgK, 8960 kg/m3): VBUS_MOTOR copper 566 mm3 = 5.07 g, 0.524 W x 10 s -> +2.7 K; PWR_GND 722 mm3 = 6.47 g, 0.372 W x 10 s -> +1.5 K. From the (b) steady 7.3 K the worst is about 10 K. This is a board average; local hot spots (plane peak 66 A/mm2 at the S plug ground) are higher but the planes spread heat in a few seconds.
- Narrowest main copper: summed across the six layers at each x cut, per ampere that still crosses it (trunk_section.py): VBUS_MOTOR 4.18 mm2 for 20 A at x 37.75 (209 mm2/kA), 2 oz-equivalent width 59.8 mm; PWR_GND 6.61 mm2 for 30 A at x 28.25 (220 mm2/kA), 2 oz-equivalent width 94.5 mm. That is 6.3 mm2 / 6.6 mm2 at 30 A (4.8 / 4.5 A/mm2). Per-path narrowest in post.py: VBUS 1.88 mm2 (the first clip, the pad spokes), GND 0.83 mm2 (plug ground pin spokes).
- Link pads: 12 vias + the M5 hole, per pad, three pads (PLUS, MINUS, MINUS_2); ground splits over two links.

## Owner items
1. Clip-to-part 3 mm (rule not met, 2.89 mm worst; moving the clusters out of the gap was tried and is not possible with this geometry). Library clip courtyards are 9.7 x 12.0 mm (pad edge + 1.65 mm). Column-0 N: free ground between the F1 and F4 clip courtyards is y 26.7 to 29.8 (3.1 mm). A part there keeps 3 mm from the F4 clip pads only if its pads stay in y <= 28.15 and its courtyard in y >= 26.7: needs courtyard half-height + pad half-height <= 1.45 mm, but 1206 R is 2.0, 0805 LED 1.65, SOD-123 D 1.59 (R + LED + D also need 11.1 mm of x; the clip-free window is 8.9 mm at best). Column-0 S fits south of y 41.8, but the N cluster has no room within 10 mm of F1 (north: 1.6 mm between plug body y 13.08 and clip courtyard y 14.71; west: 2.2 mm; the gap between columns: 1.2 mm of pad width at 3 mm each side). Kept: the stacks in the 7.2 mm gap, R_FUSE_X30_1 and _4 0.15 mm east (R pads 1.75 mm wide; 2.89 mm), LED_FUSE_X30_4 2.92 mm, LED_FUSE_X30_1 2.99 mm, D_FUSE 3.00 mm. Options: relax the rule to 2.8 mm for the D76 parts, or free the F1/F4 pitch (15.1 mm; 17 mm gives a 5 mm slab), or a smaller R (0805, 1.25 x 1.2 pads) as the owner exception already made for the LED.
2. Outlet pad spokes (frozen footprint, D48 hand-solder choice: four 1.0 mm spokes per XT30 pad, F and B): narrowest section 0.38 to 0.43 mm2 per outlet, so 30 A means about 75 A/mm2 (0.40 mm2). Local rise at the spokes, scaled from post.py runs (outlet 3, 0.4016 mm2: 5 A 0.64 / 2.46 K, 15 A 7.8 / 20.1 K, IPC-2221 / 2152 fit; exponents 2.27 / 1.91): 15 A 7.8 / 20 K, 25.7 A (one RS04 steady) 26 / 56 K, 30 A 38 / 76 K. These are extrapolations of a 2-D model; the spokes are only 0.5 mm long and the pin and pour carry heat away, so the real rise is lower, but the 30 A class is not shown to meet 20 K at the spokes. Fix would be a different footprint (wider or more spokes, or solid pads), which D48 excludes.
3. Silk warnings above (9) cosmetic.
