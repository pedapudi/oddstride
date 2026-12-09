# breakout6 (six-outlet breakout, D77): copper, DRC, heat

Board 95.95 x 67.0 mm (outline x 0..95.95, y 1..68), four layers (JLC04161H-7628, 1.6 mm, 1 oz outer, 1 oz inner; 2 oz outer until 2026-12-08, D114), one design fitted twice. Project: tools/out/breakout6. State on 2026-12-06: KiCad DRC with schematic parity reports 0 errors, 0 unconnected items and 0 parity issues.

For a clean build, run `build_copper.py` from tools/ with the tool environment (`.venv/bin/python ../layout/breakout6/build_copper.py`). It takes footprints, nets and the stackup from `ref-before-motif/breakout6.kicad_pcb` and regenerates the outline, placement, pours, planes, tracks, vias and legends from `geometry.py` and `place_breakout.py`. Then run KiCad DRC with schematic parity and `measure.py`.

## Readiness fixes (2026-12-08)

Should-fix items from `reviews/readiness/REPORT.md`, each the smallest change that clears it. Script: `layout/boards_finish.py`; previous boards in `tools/out/breakout6/superseded/before-<edit>/`.

- **XT30(2+2) signal holes.** Pads 3 and 4 of the six outlets (no copper but their own, D74) are drilled 1.0 mm on 1.52 mm pads; they were 0.9 mm on 1.42 mm. Amass's drawing (C19268030 p.3) gives 0.60 x 0.60 mm square signal pins, a 0.85 mm diagonal, and no hole size; a 0.9 mm drill finishes at 0.82 mm at JLC's -0.08 mm plated-hole tolerance, so a pin might not enter. The ring stays 0.26 mm. The footprint file is the one pdn2 uses. Checks: DRC with parity 0/0/0 after refill, the same 12 silk warnings; `check_footprints.py` passes the footprint against the drawing; the exported Excellon file has twelve 1.0 mm holes at the signal positions; JLC's footprint lands on all 44 parts (`check_cpl.py`).
- **Link-post polarity silk (readiness REPORT).** `+ VBUS` above P_IN_PLUS at (12.6, 49.1), `- GND` above P_IN_MINUS at (12.6, 26.1) and below P_IN_MINUS_2 at (12.6, 19.9), 1.2 mm letters, 8.4 mm from each post centre so the text stays 0.3 mm outside the 7.5 mm ring. A reversed lug would put -58.8 V on six motor ports. The band between P_IN_MINUS and P_IN_PLUS holds only `+ VBUS`, beside P_IN_PLUS; both `- GND` labels share the band between the two ground posts. Checks: DRC with parity 0/0/0 after refill, the same 12 warnings (the six plug outlines at the edge); `measure.py` 30 of 30 pass, including the 7.5 mm free ring and text 3.5 mm clear of hardware (3.70 mm); the exported F.Silkscreen Gerber, plotted, shows the three labels beside their posts. `layout/boards_finish.py breakout6-post-silk`; previous board in `tools/out/breakout6/superseded/before-breakout6-post-silk/`.
- **Current check on the current copper (readiness: no `post.py` result for this board).** The board carries 30 A continuous and 50 A for 10 s (D79). `tools/post.py` was run on the board as it stands now (after the two fixes above), for four cases. The new `post-spec-far50.json` puts 25 A on each of outlets 3 and 6; the other three specs are unchanged. Results are in `tools/out/breakout6/post/`. Still air (10 W/m²K), copper resistivity at 100 °C, no part heat: this board has only copper loss.

  | Case | Copper rise | Hottest point | At 40 °C bay air | At 51.4 °C (the pdn ceiling, D92) | Busiest via |
  |---|---|---|---|---|---|
  | even30: 5 A on each of six | 6.8 K | (19.5, 42.0) | 46.8 °C | 58.2 °C | 1.43 A |
  | far30: 15 A on each of two | 10.1 K | (24.0, 45.5) | 50.1 °C | 61.5 °C | 1.82 A |
  | even50: 8.33 A on each of six | 18.8 K | (19.5, 42.0) | 58.8 °C | 70.2 °C | 2.38 A |
  | far50: 25 A on each of two | 28.0 K | (24.0, 45.5) | 68.0 °C | 79.4 °C | 3.04 A |

  - **Margin.** The hottest point is at least 50 K under the 130 °C laminate figure.
  - **The 50 A rows overstate the burst.** They are steady states, and the 50 A load lasts 10 s.
  - **Via limit.** One via in far50 passes post.py's 3.0 A model figure. That figure is a screen, not a rating; the via's heat is in the thermal model.
  - **Board placement.** This board has no D92 ceiling of its own. It is taken to share the core's air (assumption).

- **1 oz outer copper (D114, 2026-12-08).** The same four cases rerun on the routed board with 1 oz outer layers (`tools/out/breakout6/post/`; the 2 oz results above are in git history):

  | Case | 2 oz outer | 1 oz outer | At 51.4 °C air |
  |---|---|---|---|
  | even30 | 6.8 K | 8.8 K | 60.2 °C |
  | far30 | 10.1 K | 12.8 K | 64.2 °C |
  | even50, held | 18.8 K | 24.5 K | 75.9 °C |
  | far50, held | 28.0 K | 35.7 K | 87.1 °C |

  1 oz outer / 0.5 oz inner was also run and rejected: far50 held 62.9 K, far30 22.7 K.
- **Four copper layers declared to the checker.** `tools/out/breakout6/layout.json` now states `"copper_layers": 4`, the JLC04161H-7628 stack this board is built on (top of this file). `tools/check.py` checks the board against that number, not against six. `check.py` passes with 0 failures.

## Rounded outline corners (2026-12-07)

R3 tangent arcs on all four outline corners, for handling and the fit inside the rounded body: `CORNER_R` in `geometry.py`, written to layout.json by `place_breakout.py` and drawn by `build_copper.py`; `layout/round_corners.py` applied it to the committed board with no part, hole, track or via moved and the pours refilled. DRC with parity 0/0/0, 12 warnings as before. The nearest copper (a via 6.4 mm from the south-west corner) and the corner plug courtyards (5.0 mm) allow more (`tools/out/breakout6/corners.json`). Previous board: `tools/out/breakout6/superseded/before-round-corners/`.

## Outlet-cell layout (2026-12-06)

Owner: "can the fuse be located above the xt30 connector with the LED next to the fuse in a way that the fuse holder doesn't block the LED? can you make that a consistent pattern across the whole PCB?" Every outlet is now one cell, and the south cells are the north cell turned 180 degrees about (c, 34.5). In the north frame, with c the plug column:

- The fuse sits at (c, 18.70), directly inboard of its plug and in line with it. The clip courtyards meet the plug courtyard.
- The LED stands at (c+10.85, 24.65). This is beyond the outlet end of the 19.1 mm fuse, so the fuse does not hide it from above or from the plug side. Its pads stay 3 mm from the clip pads.
- C_OUT is at (c+9.30, 29.80), D at (c-7.00, 27.55) and R at (c-8.18, 30.00). All three sit below a 5.15 mm finger lane on the fuse's inboard side.
- The tick boxes and "LIT = FUSE OPEN" sit in that lane. The diode anode joins the outlet pour through a 1.0 mm pour strip, because the outlet class asks 2.9 mm of any track.
- C_BRK_BULK takes the column 2 middle at (79.08, 34.5). C_BRK_BULK_2 takes the column 0 middle at (29.18, 34.5).
- The rating legend stays once, in the column 1 middle.

No parts changed (59 footprints). The previous board is kept in `ref-before-motif/`, with a SHA256 file. Its scripts (`four_layer.py`, `fix_silk.py`, `trunk_section.py`, the old geometry, placement, copper and measure scripts, and ENVELOPE.txt) are in `superseded/pre-motif/`.

The cell cannot fit beside the old holes H5 and H6. Following the owner's decision, the board widened by 4.95 mm, and the hole pattern was redrawn and stays 180-degree symmetric about (47.975, 34.5). See [ENVELOPE.txt](ENVELOPE.txt).

| Hole | New | Old |
|---|---|---|
| H1, H2 | (3.50, 18.0), (3.50, 51.0) | (3.70, 18.0), (3.70, 51.0) |
| H3, H4 | (92.45, 18.0), (92.45, 51.0) | (87.30, 18.0), (87.30, 51.0) |
| H5, H6 | (36.225, 34.5), (59.725, 34.5) | (47.38, 18.0), (43.62, 51.0) |

The east holes set the width: they must clear the column 2 outlet clip courtyard and keep 3.5 mm to the edge. H1 and H2 are now 11.18 mm from the link pad centres. That leaves 0.68 mm past a 3.5 mm washer radius, so the nylon-washer rule at H_BRK_2 is withdrawn.

Soft rules relaxed (owner, 2026-12-06: "don't be so rigid about made-up rules like the 25mm"):
- The worst plug-to-hole distance is 27.7 mm against the 25 mm guide.
- The finger lane is 5.15 mm against the 10 mm guide; a puller needs about 3 mm.
- C_BRK_BULK is about 67 mm from the link pads against the 30 mm guide. It is fed through the full In1/In2 plane pair, about 1 nH.
- C_OUT_4's courtyard reaches x 19.38 inside the link strip. The 7.5 mm keep-free round each link pad still holds.
- The fuses no longer face each other in pairs 15.1 mm apart.

Hard rules hold:
- Clip metal is at least 3.70 mm from other metal.
- Routed copper keeps 4.60 mm from every hole.
- Placed lands keep at least 4.18 mm from hole centres, which is the washer radius plus 0.6 mm or more at 58.8 V.
- Outer spacing is 0.6 mm.
- XT30 pins 3 and 4 have only their pads.
- The blade-tip strips carry only their clip net.

measure.py passes 30 of 30 rows (motif-checks/measure.txt).

The outlet 4 cell closes the link strip's east side on the outer layers. The rail therefore reaches the column 0 middle band through a corridor east of the MINUS land. The corridor keeps 0.6 mm from the land and lies east of the land centre, so the lug and cable, which leave westward, lie over ground.

Heat was modelled with the same post.py and specs as before (motif-checks/), acceptance 20 K:

| Case | Peak rise K | Before | VBUS / GND loss W |
|---|---|---|---|
| even30 | 6.75 at (19.5, 42.0) | 5.98 | 0.427 / 0.231 |
| far30 | 10.06 at (24.0, 45.5) | 11.46 | 0.728 / 0.410 |
| even50 | 18.74 at (19.5, 42.0) | 16.6 | 1.187 / 0.640 |

The even cases run hotter because all rail current now passes the corridor and In2 near P_IN_PLUS. even50 holds 1.3 K of margin as a steady-state model of a 10-second rating. Without the corridor the figures were 8.54 K (even30) and 11.88 K (far30).

The DRC leaves 12 silk warnings, the same as before, all on the six XT30 body rectangles that overhang the edge by design. Renders are in renders/motif-review/: motif-v1 is the first placement, and motif-v4 is the final top, bottom and iso.

The sections below describe the previous 91.0 mm board (2026-12-05) and are kept for its history.

## Four-layer stack (2026-12-05)

| Layer | Copper | Content |
|---|---|---|
| F.Cu | 1 oz (2 oz before D114) | outlet, VBUS_MOTOR and PWR_GND pours, indicator tracks |
| In1.Cu | 1 oz | PWR_GND plane, one piece; its 83 openings are all drill antipads |
| In2.Cu | 1 oz | VBUS_MOTOR plane, with the D88 branches for outlets 1, 2, 3 and 5 and the outlet 3 indicator spur as islands |
| B.Cu | 1 oz (2 oz before D114) | outlet, VBUS_MOTOR and PWR_GND pours |

Dielectrics: 7628 prepreg 0.2104 mm, core 0.95 mm, 7628 prepreg 0.2104 mm (the fabricator confirms the core for 2 oz outer). The board has no CAN net (D74), so no CAN trace crosses a split; In1 has no split. `four_layer.py` drops the In3/In4 planes, moves all D88 branches to In2, and routes the outlet 2 branch from two vias at (65.9, 12.05/13.35) round C_OUT_2's north side, because its old In3 path crossed outlet 1's branch. It also restacks the column-0 indicators so every clip pad keeps 3 mm (see Rules) and removes one VBUS_MOTOR stitching via at (33.0, 28.5) under the new outlet 1 indicator track. Parts are unchanged (59 footprints). The plane resistance rises because there is one plane per net instead of two: heat below.

## D88 distributed bank

The fitted breakout carries 242 µF at the input and 22 µF after each outlet fuse. The 220 µF trunk can retains its anchor. (Six-layer figures in this section.) The north inner branches reach outlets 1 and 2 while preserving the outer fuse-to-connector paths. An inner branch at outlet 3 runs west of H_BRK_3. The 30 A case with 15 A on each far outlet gives 7.36 K board rise. The outlet 3 section improves from 0.4188 to 0.5237 mm² and its drop falls from 8.83 to 7.22 mV. KiCad parity DRC gives 0 errors, 0 opens and 0 parity issues with 16 silk warnings. Placement remains 25 of 27. The fixed 4.02 mm link lands and 2.89 mm outlet 4 clip clearance still miss their targets. [Rebuild](../pdn/NOTES.md#d88-bank-rebuild) · [Thermal result](../../tools/out/breakout6/.work/d88-fit/pcb/far30.json) · [Ripple, part ratings and stock](../pdn/report-4.md#d88-distributed-bank-and-rs02-bench-criterion)

## Outline, holes, plugs and fuses

- The 91.0 × 69.0 mm outline and all six 3.2 mm mounting holes follow [ENVELOPE.txt](ENVELOPE.txt). Every layer has a 4.60 mm keep-out from each hole centre for pours, tracks and vias. The fixed 14 mm link lands reach 4.02 mm from H_BRK_1 and H_BRK_2. See the H_BRK_2 assembly rule under Owner items.
- The six XT30 mating faces sit 0.50 mm inside the board edge. The nearest mounting hole to each plug is 13.6 to 18.7 mm away. The M5 link pads each have twelve 0.60 mm plated barrels in addition to the M5 barrel.
- The indicator groups for outlets 2, 3 and 6 shift by 0.95 mm east, 1.40 mm west and 0.95 mm west, respectively. On four layers the column-0 indicators (outlets 1 and 4) sit in the corridor between the clip pairs, staggered so each pad is clear of the 4.4 mm clip circles; R_FUSE_X30_1 lies horizontal at (33.8, 28.25) and its tick boxes moved 4.9 mm west. The outlet 4 indicator now stays on F.Cu without vias.
- The three fiducial centres are (22.0, 27.0), (85.8, 34.5) and (18.0, 64.0) mm from the northwest corner. Each is a Ø1.0 mm top copper circle with a Ø2.0 mm mask opening. The closest opening edge is 4.0 mm inside the outline. Board graphics keep the fiducials out of the schematic, BOM and placement file because the build contract requires every footprint in the parts list.

## Copper
- F.Cu and B.Cu carry VBUS_MOTOR, PWR_GND and the six outlet pours. PWR_GND fills In1 and VBUS_MOTOR fills In2. Both planes sit 0.50 mm inside the outline.
- The filled VBUS_MOTOR areas are 1424 mm² on F.Cu, 1578 mm² on B.Cu and 4251 mm² on In2. The corresponding PWR_GND areas are 2305, 2373 and 4798 mm² (In1). Figures below this point in this section are six-layer.
- XT30 power pins, fuse clips and C_BRK_BULK use nominal 1.5 mm front-side reliefs where their zones reach them. They join solid on the back and serving inner planes. The link pads use solid connections. See [report-pisi.md](report-pisi.md) for the measured changes.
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

## Rules (measure.py, four-layer-checks/measure.txt)
| Rule | Measured | |
|---|---|---|
| Plug pitch 23.5, mating face 0.5 inside edge | 23.5, 0.5 | pass |
| Hole within 25 mm of every plug | worst 18.7 mm (J1) | pass |
| Clip rows 13.5 mm, fuse lane 10 mm, pair spacing 15.1 | 13.5, 6/6, 15.1 | pass |
| Blade strips: only clip net, no vias | 0 foreign items, 24 strips | pass |
| LED within 10 mm of fuse | 0.83 to 7.26 mm | pass |
| D76 parts on 0.3 mm tracks | widths [0.3] | pass |
| C_BRK_BULK within 30 mm of PLUS / MINUS | 15.84 / 18.89 mm; outside link strip | pass |
| 7.5 mm free round link pads | none inside | pass |
| Hole centre to routed copper, all layers | 4.602 mm minimum at each hole | pass |
| Hole centre to copper lands | 4.02 mm at the fixed H_BRK_1 and H_BRK_2 link lands | owner items |
| Pins 3 and 4 no copper | 24/24 | pass |
| 0.6 mm outer spacing at 58.8 V (extra_rules) | DRC clean | pass |
| Required silk legends, 1.0 mm minimum height and 3.50 mm hole clearance | All present. Text bounds clear hole centres by 3.53 mm or more. | pass |
| Clip metal 3 mm from other metal | 3.04 mm (XF_X30_3_1 to R_FUSE_X30_3.2); was 2.89 mm on six layers | pass |

## DRC with schematic parity

KiCad 9.0.8 with the committed .kicad_pro/.kicad_dru (unchanged; no rule names In3 or In4) reports 0 errors, 0 unconnected and 0 parity, with the same 12 silk warnings as the six-layer board (four-layer-checks/drc.json). The previous additional checks reported 215 screen failures for individual stitching barrels and pour width declarations. The selected far-outlet load uses the combined copper model below.

## Ratings and heat

The model uses 100 °C copper resistivity and 10 W/m²K convection on both faces, 40 °C ambient (post-spec-*.json). Rises are above ambient; acceptance is 20 K. Both boards were run with the same post.py on 2026-12-05 (the six-layer figures replace the older 3.4 / 7.32 / 9.6 K, which came from earlier models).
Owner decision D79: main path 60 A continuous / 100 A for 10 s on the motor board; this board half: 30 A continuous, 50 A for 10 s.
| Case | Copper loss W (VBUS / GND / outlets) | Worst drop mV (VBUS / GND) | Peak rise K, four layers | Six layers |
|---|---|---|---|---|
| (a) even30: 30 A, 5 A on each of six | 0.318 / 0.223 / 0.082 | 14.7 / 10.6 | 5.98 at (23.0, 44.0) | 3.87 |
| (b) far30: 15 A on each of J3 and J6 | 0.707 / 0.398 / 0.166 | 24.4 / 15.0 | 11.46 at (82.5, 18.0) | 7.71 |
| (c) even50: 50 A, 8.33 A on each of six | 0.884 / 0.620 / 0.229 | 24.5 / 17.7 | 16.6 at (23.0, 44.0) | 10.76 |
- At 50 A the rise is +5.8 K, more than the +3 K expected, because each net now has one inner plane instead of two, so VBUS_MOTOR and PWR_GND loss each rise about 60 %. It is still 3.4 K inside the limit. The peak via current is 2.03 A against a 3.0 A model limit (six layers: 1.43 A). The outlet 3 narrowest section is unchanged at 0.5237 mm².
- (Six-layer.) The earlier case (c) gives adiabatic estimates of 2.7 K additional rise in VBUS_MOTOR and 1.5 K in PWR_GND for a 10-second, 50 A burst. The burst estimate is a copper-mass average.
- (Six-layer.) The narrowest main copper per ampere across the six layers is 4.17 mm² for 20 A at x = 42.00 mm on VBUS_MOTOR and 6.61 mm² for 30 A at x = 28.25 mm on PWR_GND. The corresponding 2 oz copper widths are 59.6 and 94.5 mm. The cut currents assume five amperes per outlet.
- [Far-outlet model](post-far30.json), [even 50 A model](post-even50.json).
- Link pads: 12 vias + the M5 hole, per pad, three pads (PLUS, MINUS, MINUS_2); ground splits over two links.

## Owner items
1. Check plastic fuse-puller access at outlets 1 and 4 on the first board. Resolved in layout: the minimum clip-to-other-metal gap is now 3.04 mm (target 3.00 mm).
2. Measure pin and spoke temperatures at 25.7 to 30 A on a first article. The front relief remains part of the current path even with the solid back join. The 15 A model omits heat spreading into the plug and joint.
3. (Withdrawn 2026-12-06: H1/H2 moved, 0.68 mm past the washer.) Assembly rule — nylon washer, or no washer under the screw head at H_BRK_2. The hole and positive link pad centres are 11.02 mm apart. Subtracting the 7.00 mm pad radius and 3.50 mm washer radius leaves 0.52 mm, below the 0.60 mm metal-to-live-pad clearance. The comparable H_BRK_1 link land is grounded.

## Pre-fab audit: silk legends (2026-12-05)

`fix_silk.py` (rerunnable) moves board legends that KiCad flagged; positions and reasons are in its header. KiCad DRC with parity: before 0/0/0 with 24 silk warnings (9 over copper, 8 edge, 7 overlap), after 0/0/0 with 12.

| Fixed | Change |
|---|---|
| Rating legend printed over `D_FUSE_X30_3` pad 2 and body | Three lines (`58 V ONLY.` / `RS02 20 A, RS03 40 A,` / `RS06 40 A, RS04 40 A`) left of the D column; `measure.py` reads line breaks as spaces, so "legend once" still passes |
| Both `POWER PINS ONLY, / NO STOCK 4-WIRE LEADS` pairs ran past the outline; the north pair crossed the XT30_1 body | x 4.0 mm, glyphs 0.37 mm inside the edge |
| LIT/FUSE/OPEN stacks on `C_OUT_3` outline and on each other | Shifted or aligned; the stack beside `H_BRK_3` uses 0.8 mm glyph width to stay 3.53 mm from the hole (3.50 mm washer radius) |
| Two 20/40 tick rows on resistor pads | Moved 0.15 mm right and 0.4 mm left |
| `J_LIMB_XT30_2P2_2` "+" on its own body line | Inside the body beside pad 1 |

Left: 12 warnings, all on the six XT30 body rectangles (library graphics). Each crosses its pads and the board edge because the body overhangs the edge by 0.5 mm by design. `tools/fab.py` exports the legend with `--subtract-soldermask`, so no ink lands on pads; ink past the outline goes with the routed edge.
