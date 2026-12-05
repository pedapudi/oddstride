# Breakout board (board 1, motor plugs and fuses): layout notes

**Superseded by D77 (two six-outlet boards); this 163 x 69 board is kept as a reference. Files left as they are.**

## Link pads (final, as written to LINK.txt at 17:24 and fixed at 17:48)

Origin at the NW board corner, x east, y south (KiCad axes), mm. Board 163 x 69, link edge W, overlap strip x 0 to 23.

| pad | centre | 
|---|---|
| P_IN_PLUS | (11.5, 57.5), S end |
| P_IN_MINUS | (11.5, 34.5) |
| P_IN_MINUS_2 | (11.5, 11.5), N end |

PLUS to MINUS = (0, -23.0), MINUS to MINUS_2 = (0, -23.0). The core uses the same vector, no rotation or flip. Pads 14 mm, 7.5 mm kept free round each.

## Board

- 163 x 69 mm plain rectangle, 6 layers, JLC06161H-7628 (2 oz outer, 1 oz inner), as set by the tools. 97 parts, 26 nets, all parts on the top side.
- KiCad project: `electronics/tools/out/breakout/` (board sha256 ee677b5a242a5a89f0a40753a67d1909c352509c43ad3168ee3820446eb8e3e5).
- Rebuild: `cd electronics/tools`, tool environment, then
  `../layout/breakout/place_breakout.py` (writes out/breakout/positions.csv and layout.json), `gen.py ../pdn/breakout`, `place.py --no-auto ../pdn/breakout`, `../layout/breakout/build_copper.py` (pours, rule areas, tracks, vias, silk, fill), `check.py ../pdn/breakout`, `../layout/breakout/measure.py` (rule table, writes rules.json).
- Keepers here: geometry.py, place_breakout.py, build_copper.py, measure.py, layout.json and positions.csv copies, rules.json, post-spec-*.json and post-*.json, check/ (check.py output, checks.json, checks-drc.json), renders/.

## Placement

- Plug columns at x = 33.58 + 23.5 j (j = 0..5). N plugs (k = 1..6) rot 180 with pins on y 12.23; S plugs (k = 7..12) rot 0 with pins on y 56.77. Mating faces 0.5 mm inside the edge, facing out (the courtyard reaches 0.5 mm past the face and ends on the edge).
- Columns 1 to 5: N fuse rot 0 at y 26.95 (rail clip W, outlet clip E, next to the N plug's + pin), S fuse rot 180 at y 42.05 (point mirror). The two fuses of a column are 15.1 mm apart and share the 10 mm finger lane y 29.5 to 39.5.
- Column 0 (next to the link end): both fuses rot 0, N0 at y 19.15 and S0 at y 34.25 (15.1 mm, lane y 21.7 to 31.7). C_BRK_BULK sits S of them at body centre (29.5, 48.3), 18.0 mm from P_IN_PLUS and 20.8 mm from P_IN_MINUS.
- Blown-fuse parts (D76): in columns 1 to 5 the R, LED and D stand upright side by side in the plug band (N: x c-3.6, c-1.4, c+0.75 at y 20; S: point mirror). Column 0 has no band: its two groups stand in a vertical stack in the 10 mm gap between the column 0 outlet clips and the column 1 rail clips (x 45.33).
- H_BRK holes (9): N band at x c-8.2, y 18 in columns 1, 2, 4, 5; S band at x c+8.2, y 51 in columns 2 to 5, and (43.2, 50.9) for columns 0 and 1. Every plug has a hole within 18.7 mm.
- Silk: legend once in the column 1-2 lane, "XT30" (1.5 mm) beside each plug, tick boxes 20/40 and "LIT = FUSE OPEN" in each band (column 0: in its lane and beside its stacks), the edge warning in the N band of column 3 and the S band of column 1. All text 1.0 mm or taller, stroke 0.16 mm or more.

## Rule-by-rule table (measured on the built board by measure.py)

| rule (placement_notes.md) | measured | result |
|---|---|---|
| XT30 six on N, six on S, 23.5 mm centre to centre, 8 mm between bodies | pitch 23.5 mm all; courtyards abut (gap 0.01 mm), x 21.66 to 163.00 | pass |
| Mating face on the edge, facing out | 0.5 mm inside the N and S edges, all 12 | pass (note: inset keeps the courtyard on the board) |
| H_BRK hole within 25 mm of every plug (verify.py M4 measure: courtyard centre to hole) | worst 18.7 mm (plug 1) | pass |
| Clip hole rows 13.5 mm apart on one line, fuse centred, L left / R right | 13.5 mm, all 12; _1 rail clip = L, _2 outlet clip = R | pass |
| Fuses: pairs facing one 10 mm lane, 15.1 mm step | N/S fuses 15.1 mm apart in every column; 12/12 fuses have a 10 mm lane free of other tubes and tall courtyards (verify.py M4 method) | pass |
| Blade-tip strips (1.5 to 7.9 mm, 1 mm wide): F.Cu only the clip's net, masked, no vias | 24 strips: 0 foreign copper, 0 vias, 0 tracks; own-net pour under mask | pass |
| LED within 10 mm of its fuse outline | 1.26 to 7.06 mm (courtyard to the 19.1 x 5.1 outline) | pass |
| D76 parts joined by 0.3 mm tracks, not the pours, out of the blade strips | 28 tracks, all 0.3 mm, all FLED_X30_k; none in a strip | pass (see routing for the outlet and rail pads) |
| C_BRK_BULK within 30 mm of the link pads, outside the overlap strip | pad 1 to P_IN_PLUS 18.0 mm, to P_IN_MINUS 20.8 mm (MINUS_2 39.9 mm); courtyard from x 23.01 | pass |
| Overlap strip: only the link pads and their pours | no part body in x 0..23 (plug bodies from x 25.61, cap courtyard from 23.01) | pass, with note: the courtyards of plugs 1 and 7 reach x 22.00 / 21.66 because 23 + 6 x 23.5 = 164 mm > 163 mm |
| Link pads on one line, 23.0 mm apart, same vector as the core | (11.5, 57.5), (11.5, 34.5), (11.5, 11.5); vector (0, -23) | pass |
| 7.5 mm free round each link pad | no other courtyard within 7.5 mm; nearest other-net copper on F/B 7.8 mm (MINUS), 10.2 (MINUS_2), 10.8 (PLUS); on the inner planes the antipad edge at 7.5 mm | pass |
| Link pads join the pours solid | footprint zone_connect solid, 12 vias kept | pass |
| H_BRK holes out of the 100 A copper | rule area r 3.5 mm on all six layers; nearest pour 3.50 mm from each hole centre | pass |
| Pins 3 and 4 of every outlet: no copper but their own pads | 24 pads on unconnected nets, no tracks; pours keep 0.6 mm on F/B, 0.2 mm on the inner planes | pass |
| Spokes as the footprints define (plug, clip 1.0 mm / 0.5 mm; C_BRK_BULK 1.5 mm) | footprint values used; C_BRK_BULK pads 1.5 mm spokes, 0.5 mm gap | pass |
| Keep 3 mm from clip metal to other metal | 2.74 mm min; four shortfalls, all at the column 0 indicator stack (R_FUSE_X30_7.1 2.74, R_FUSE_X30_1.1 2.78, LED_FUSE_X30_7.1 2.92, LED_FUSE_X30_1.1 2.99); columns 1 to 5 all 3.0 mm or more | FAIL (column 0 only) |
| Legend "58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A" once beside the fuses | once, 1.2 mm, in the column 1-2 lane | pass |
| Tick boxes 20 / 40 beside each clip pair, no other value | 24 boxes, 12 x "20", 12 x "40" | pass |
| "LIT = FUSE OPEN" beside each LED | 12 | pass |
| Only "XT30" beside each outlet, 1.5 mm letters | 12, 1.5 mm | pass |
| "POWER PINS ONLY, NO STOCK 4-WIRE LEADS" once along each outlet edge | N band column 3, S band column 1 (two lines, 1.0 mm) | pass |
| Hand space: fuse 40 mm above, cable room 15 mm, chassis 20 mm past the edge | not board geometry; nothing tall stands beside the fuses except the plugs and clips | not measurable here |

## Routing

- Routed 100 %: 0 unconnected items in KiCad DRC. route.py was not used; build_copper.py writes all copper.
- Layers: F.Cu and B.Cu hold VBUS_MOTOR, PWR_GND and the twelve outlet pours side by side (same regions on both). In1.Cu and In3.Cu are full PWR_GND planes, In2.Cu and In4.Cu full VBUS_MOTOR planes (0.5 mm inset). So each 100 A net has copper on four layers and every layer carries main current.
- Filled pour areas (mm2): VBUS_MOTOR F 2610, B 2672, In2 9350, In4 9350. PWR_GND F 4244, B 4371, In1 9583, In3 9583. Each VBUS_X30_k about 193 on F and 197 on B (outlet nets are on the outer layers only; they run 15 mm from clip to plug pin).
- Spacing at 58.8 V: 0.6 mm between different nets on F.Cu and B.Cu (IPC-2221 B2, 51 to 100 V), held by KiCad rules in layout.json extra_rules, including pours round the open pins 3 and 4. Inner layers keep the class values (0.2 mm; 0.5 mm for outlet nets; B1 asks 0.1 mm). A 0.5 mm inner rule was tried and dropped: the wider plane antipads raised the 100 A copper loss by about 5 %.
- Indicator parts (D76): 28 tracks of 0.3 mm on F.Cu for the FLED_X30_k nets (R pad 2, LED anode, D cathode). The other pads sit in their own pours: LED cathode and D anode in the outlet pour, R pad 1 in the VBUS_MOTOR pour (the outlet class needs 2.9 mm tracks, so a 0.3 mm outlet track is not allowed). R and D pads use 0.5 mm spokes; the LED pads connect solid, because the R and D beside it leave room for only one spoke.
- Vias: 279 stitching vias 0.8 / 0.4 mm (PWR_GND 181, VBUS_MOTOR 98) on a 4.5 mm grid, 3 mm grid for x < 48 (link end and column 0). No vias on the outlet nets (all their pads are plated through). The 12 vias in each link pad are the footprint's.

## Checks

- KiCad DRC (unfiltered, with schematic parity, via check.py): 0 errors, 0 unconnected, 0 parity issues, 12 warnings. The 12 warnings are "silkscreen clipped by solder mask" on the XT30 footprint's own outline rectangle (frozen lib.pretty), one per plug.
- check.py: FAIL, 347 failures, every one from its current screening:
  - 279 via failures: each via is screened as if it alone carried the net's full 100 A (capacity 0.31 A for a 0.4 mm via). Any via on a 100 A net fails this test.
  - 68 pour failures: each zone on each layer must alone be as wide as the IPC-2221 width for the full net current (100 A: 56.6 mm outer, 294 mm inner; 30 A: 10.7 mm outer), and its KiCad minimum width must be that large. Layer sharing is not counted. This cannot pass on a 69 mm board.
  - Everything else in check.py passes (pad parity, process limits, placement, isolation, pairs). The check was not changed. The parallel-path numbers below are from tools/post.py.

## Heat verdict (tools/post.py on board ee677b5a, copper at 100 C resistivity, still air h 10 W/m2K both faces, no radiation)

**Verdict: the 100 A cases miss the 20 K rise that netclasses.csv (MAIN, GNDMAIN notes) sizes the copper for. The agile 72 A case meets it (19.0 K, 1 K margin).**

| case | board | copper loss W (VBUS / GND / outlets) | peak rise K (where) | mean rise K | worst drop mV (VBUS / GND) | worst via A | copper at 45 C air | at 60 C air |
|---|---|---|---|---|---|---|---|---|
| Agile quadruped (Tinfox), 12 RS02 at 6.1 A steady ceiling, 73.2 A, all outlets | ee677b5a | 1.69 / 1.22 / 0.14 | 19.04 ([22.5, 48.0]) | 13.6 | 32 / 23 | 1.68 | 64 C | 79 C |
| Earlier bound: 30/30/20/20 A on outlets 6/12/5/11 | ee677b5a | 6.58 / 4.70 / 0.74 | 57.79 ([50.5, 28.5]) | 53.4 | 70 / 50 | 4.80 | 103 C | 118 C |
| 100 A split evenly, 8.33 A per outlet | ee677b5a | 3.16 / 2.28 / 0.26 | 35.53 ([22.5, 48.0]) | 25.3 | 43 / 31 | 2.29 | 81 C | 96 C |

Not run (board superseded by D77): load quadruped realistic split at 100 A (RS04 9.95 A on the 8 far outlets, RS03 5.09 A on columns 0-1; by I2 scaling between the even and far cases about 38 K), 25 A x 4 far bound, h 18 and 2 oz inner sensitivity runs.

- Air: 60 C body air (D75) and 45 C (pdn/placement_notes.md line 24) give the copper temperatures in the table.
- Limits: board 105 C used by the project (pdn/CHANGES.md:316); C_BRK_BULK PA series rated at 105 C (pdn/verify.py:287), so at 60 C air the far bound (118 C) and the even split (96 C) leave it at or above rating; polymer life shortens about 10x per 20 K (rule of thumb, not from the sheet). FR4 Tg of JLC06161H-7628, T508 clip, XT30(2+2) and solder mask temperature ratings are not in the repo: not verified.
- Currents: 100 A is the main path's steady design rating (pdn/CHANGES.md D42 table, line 683); motor steady ceilings are agile 72 A, load quadruped 212 A (pdn/CHANGES.md:187-195, "ceilings no robot reaches"); D21 gives 30 A continuous / 60 A for 10 s per pack. All 100 A at the four far outlets needs four RS04 near their 25.7 A hot steady and the rest idle: physically possible, unlikely.
- Conservatism: no radiation (adding it, h about 18, scales rises by about 0.55); no heat into the motor leads (24 conductors of 12/14 AWG, roughly 0.3 W/K as fins against 0.23 W/K for the board faces, less through the plug contacts); the link cable and posts run 32 to 49 K above air themselves (pdn/CHANGES.md:313-314), so they add heat rather than remove it.
- Fix options, predicted by scaling these runs (not applied): forced air h 30 (x 0.33: even 12 K, far 19 K); 2 oz inner copper (inner layers carry about 80 % of the bus loss, total loss x 0.6: even about 21 K, far about 35 K); link pads at the middle of a long side (bus loss about x 0.25 for an even load; changes the core interface); splitting the board in two 50 A halves (D77, now decided: loss per board about x 0.25, even split about 9 K). More stitching vias do not reduce plane loss; the layer split already gives each 100 A net four layers.


## Tool edits (logged in layout/TOOLS-LOG.md)

- gen.py, layout.json key `bom_from_footprint` (default off): a symbol instance gets in_bom no when its library footprint is excluded from the BOM. It removes 9 schematic parity issues (the MountingHole footprints).
- gen.py, layout.json key `extra_rules` (default empty): board KiCad rules appended to the .kicad_dru. Needed because the per-net class rules override a zone's local clearance; used for the 0.6 mm outer spacing rules above.

## Owner items

1. Continuous 100 A heat: 35.5 K (even) to 57.8 K (far bound) against 20 K; 5.7 to 12.0 W of copper loss. See the heat verdict. D77 has since split the board.
2. Outlet pin spokes. D48 sets four 1.0 mm spokes on the XT30 pads; each outlet's 30 A then passes eight 1.0 mm spokes (F and B, 2 oz; the outlet net has no inner copper). post.py gives a narrowest section of 0.38 mm2 at the + pin (about 78 A/mm2 at 30 A). The spokes are 0.5 mm long and the pin carries the current onwards, so the board heat model does not show a hot spot there, but it is the densest copper on the board.
3. Board length. 23 mm overlap strip plus six 23.5 mm plug courtyards needs 164 mm; at 163 mm the column 0 plug courtyards reach 1.0 / 1.3 mm into the strip (plug bodies stay 2.6 mm outside it).

## Weak spots for a reviewer

- Column 0 indicator stack (x 45.33, between the column 0 outlet clips and column 1 rail clips): 2.74 to 2.99 mm from four clip pads (rule 3 mm). The 10 mm clip gap leaves 2.73 mm each side of a 1206 pad; no position in the gap reaches 3 mm. The LEDs are 1.3 mm and 7.1 mm from their fuse outlines.
- Column 0 tick boxes for both fuses sit in the shared lane (upper row N0, lower row S0); the "LIT = FUSE OPEN" texts are beside the stacks.
- Mating faces 0.5 mm inside the edge so that the courtyard stays on the board.
- Outlet pours are on F.Cu and B.Cu only.
- check.py current screening fails by construction (above); the post.py model is the evidence for currents and heat.
