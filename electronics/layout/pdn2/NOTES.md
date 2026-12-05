# Board 2, computer power (pdn2): layout notes, 76 x 142 mm

State on 2026-12-04. The routed board has two-ended e-fuse copper, six new ground vias at each USB-C regulator stage and revised assembly markings. The L4 USB4105 trim closes the locating-hole clearance item. KiCad DRC with schematic parity reports **zero errors, unconnected items and parity issues**, with 11 footprint silk warnings. The cooling design remains an owner item.

Pipeline runs used: 3 custom-router copper passes (copper_pdn2.py + repair_pdn2.py on the last one), because the owner's one-run limit arrived after the third; then one Freerouting trial (below). Logs: `copper-run1..3.log`, `repair-run3.log`, `check.txt`, `pours.txt`, `rules.json`. The finishing pass is hand-scripted (finish_pdn2.py), not a router run.

## Outline, layers, strip
- 76 x 142 mm plain rectangle (smallest length that fits is 142, not 140: see "Length"). Six layers, JLC06161H-7628, 2 oz outer, 1 oz inner. All parts on top.
- Layer plan, as applied: F = parts, hot loops, short power; In1 and In4 = ground planes only (PWR_GND x < 34.1, LOGIC_GND x > 37.8), unbroken; In2 = signals only (no pour); In3 = power pours (+12V_SUP, +12V_LOGIC, +12V_USBC, VBAT_AUX, ISO_VINN); B = power pours plus the +12V_USBC CC pull-up run.
- Isolation strip: one straight N-S strip over the full 76 mm on every layer, x 34.25 to 37.65 (3.4 mm) for y 8.4 to 76, narrowed to x 34.65 to 37.25 (2.6 mm) for y 0 to 8.4 where the isolator pads sit 3.0 mm apart. Only U_PDN_I2C_ISO (x 35.95, y 3.4) and U_ISO_12V cross it. Brick input pins are at x 32.25 (W), output pins at x 83.05 (E). DRC: 0 isolation errors.
- Length: the brick (x 27.6 to 87.7) and the stage 2 inductor (courtyard from x 88.3 at y 29 to 45) overlap in y 36.5 to 45, so the stages need x of L - 53.7 or more. With the 0.6 mm margin that gives L = 142. The 5.3 mm between J_LINK and the brick comes from putting C_ISO12_IN and Q_BRICK side by side below J_LINK (27 mm of width, 10 mm hand-space gap to J_LINK).

## Plugs and holes (x east, y south, origin NW)
| Plug | Position (footprint origin) | Edge |
|---|---|---|
| J_LINK | (14.44, 40.7), courtyard y 8.1 to 44.0 | W, face inset 0.54 mm |
| J_PDN_USBC_PD_1 / _2 | (137.82, 14.0) / (137.82, 32.0), 18.00 mm apart | E, face inset 0.53 mm |
| J_UMBILICAL_PDN_XT60 | (126.15, 63.6), courtyard y 51.8 to 75.4, 10.8 mm below USB-C 2 | E, face inset 0.50 mm |
| Fan 1 / fan 2 headers | (41.8, 3.79) / (60.5, 3.79), upright, N edge | N |
| Qwiic | (50.95, 21.5) upright | inside |

Holes (unplated M3, 3.00 mm copper clearance on every layer, measured): H1 (4, 4) NW, H2 (4, 72) SW, H3 (80, 3.5) N mid-length-ish, H4 (115, 72.5) S, H5 (110, 4) just inboard of USB-C 1, H6 (138, 46.8) in the gap between USB-C 2 and the XT60.
Nearest screw (centre of courtyard): XT60 17.6 mm (H6, rule 25); USB-C 1 29.0 (H5, rule 30); USB-C 2 14.8 (H6, 30); fan 1 34.4 (H3, 40); fan 2 15.7 (H3, 40); Qwiic 34.2 (H3, 40); J_LINK 23.1 (H1, 40).
Deviations: no screw at S mid-length (x 70): the brick body fills y 36 to 75 there, so H4 sits at x 115 beside the capacitors; the NE corner is not used (stage 1 copper and USB-C 1 leave 2.5 mm), so H5 is at (110, 4).

## Placement and rule table (rules_pdn2.py, 8 FAIL of 56)
Local clusters (each MPQ4242B stage with its CC FETs and sense row, the fan chip cluster, both e-fuse clusters, the isolator/buffer/Qwiic block, the XT60 group) are rigid translations of the old placement; nothing inside a cluster was rearranged. Stage rows: both stages shifted (+27, -2.5) from the old board (pitch 19.3 mm between chips, sockets 18.0 mm apart). Layout of the other blocks: brick at (57.65, 55.7); logic e-fuse group at the XT60 (118.5, 59.65); C_ISO12_OUT_B/C at y 69, D at (97, 51.3); USB aux (IOX/CC-off) group under the Qwiic block; the CUT group at x 73 to 89, y 27 to 36.

| Rule | Measured | Result |
|---|---|---|
| D40 hand space (verify.py service_errors) | 0 errors | pass |
| Screw distances (list above) | all within rule | pass |
| USB-C centre to centre >= 18 mm; XT60 gap >= 8 mm | 18.00 mm; 10.76 mm | pass |
| Edge-facing mating faces | 0.50 to 0.54 mm inset at the F.Fab body face | pass |
| H_MOUNT 1..6 copper clearance (all layers) | 3.00 mm each | pass |
| C_PD*_HF, C_PD*_O3 to chip pins | 0.99 mm | pass |
| C_PD*_IN1, C_PD*_O2 to chip pins | 2.98 mm | pass |
| **C_PD*_IN2** to pin 1 (3 mm) | **5.34 mm, both stages** | **FAIL, not re-arranged** |
| **C_PD*_OB** to pin 3 (3 mm) | **8.19 mm, both stages** (body 9.4 x 11.3) | **FAIL, not re-arranged** |
| Q_PD*_CC* to socket (courtyard) | 4.2 / 8.4 mm (centres 12.5 to 16.8) | pass on edge measure |
| R_PD*_CS with U_PD*_AMP | 4.4 mm | pass |
| Switch nodes short, on F.Cu pours | SW1 and SW2 7.3 mm, 0 tracks | pass |
| C_EMC2302_DEC to fan chip pin 21 | 2.22 mm | pass |
| Fan chip pads 7, 8, 9, 11, 13, 15 joined to the middle pad | 6 of 6 | pass |
| **C_ISO12_IN beside J_LINK and brick input** (rules_pdn2 limits 15 / 20 mm) | **18.9 mm to J_LINK pin 1, 27.2 mm to brick pin 1** | **FAIL** |
| **Q_BRICK next to brick input pins** (6 mm) | **8.9 mm** (drain pad to pin 2) | **FAIL** |
| **U_LOGIC_EFUSE at the brick output** (20 mm) | **32.5 mm** to pin 8; 3.2 mm to XT60 | **FAIL** (kept at the XT60 so the 17.5 A path is short; the 26 A +12V_SUP band covers the 32 mm) |
| C_ISO12_OUT_B / D / **C** to brick output pins | 16.0 / 11.6 / **23.7 mm** | C fails the 20 mm screen |
| Fan e-fuses near headers; USBC e-fuse near stage 2 | 5.9 / 6.4 / 11.8 mm | pass |
| U_I2C_BUF, U_USB_IOX near Qwiic | 10.7 / 13.3, 6.7 mm | pass |
| LOOP pins 8 and 16 joined, motor side | 1 track, 5.5 mm, F.Cu | pass |

The three motor-side distances above are screens inherited from the 115 x 90 run (rules_pdn2.py); the new floorplan keeps the parts on the motor side but with 10 mm of hand space below J_LINK, so they are longer. Not measured separately: Kelvin sense from shunt pads 3 and 4 is by net (SP, SN), routed first by the router, not scripted.

## Copper: pours and vias per net (pours.txt; widths are the narrowest filled section across the run)
Needed 2 oz width for 20 K from netclasses.csv notes; inner 1 oz counts half.
| Net (class current) | Needed | Achieved | Vias |
|---|---|---|---|
| VBAT_AUX (30 A class, load 11.6 A) | 10.7 mm | F 5.5 + B 5.5 + In3 5.7/2 = 13.9 mm equivalent | 21, plus 7 through-hole pins |
| ISO_VINN | 10.7 mm | F 11.4, B 11.4, In3 11.4/2 = 28.5 mm equivalent | 24 |
| +12V_SUP (26 A) | 8.8 mm | F 4.0 + B 4.0 + In3 4.0/2 = 10.0 mm at the logic e-fuse neck | 56 |
| +12V_LOGIC (17.5 A) | 5.1 mm | F 3.0 + B 4.7 + In3 4.7/2 = 9.7 mm | 12 |
| +12V_USBC (6 A) | 1.2 mm | F 2.3 + In3 3.6/2 | 12 |
| PD VBUS (3 A) | 0.7 mm | F 2.5 + B 11.7 | 6 each |
| FAN 12 V | 0.7 mm | F 1.8 | 2 per fan |
| PWR_GND | planes In1 and In4, 44 mm | | 15 |
| LOGIC_GND | planes In1 and In4, 50.6 mm | | 130 |
The counts come from the finished board. The width figures refer to the trunk pours. At the three revised e-fuses, separate north and south connections feed both ends of the input and output lands.
The +12V_SUP trunk to the fan e-fuses is a 3 mm In3 strip (86,56) to (86,12) to (73,12) to (73,6.9) to the two e-fuse drops; 3.9 A each needs 0.7 mm. VBAT_AUX has no through-via stitching beyond the 21 vias and the pins.

## Scripted escapes (copper_pdn2.py)
Fan chip (0.4 mm pitch) escape plan, applied before routing: 3V3 pins 1-3 and 25-27 on a pad-end ring with a via at the ring root; pin 5 its own stub and via (the old pin 5 fault); pin 21 over the top to C_EMC2302_DEC; SDA and SCL pins N/W to vias; east pins 17 to 20 on F.Cu bus stubs. The MPQ4242B stages kept their fixed ISN stubs, CC gate/M pairs and EN escape. CC lines run in pairs on In2 (not In3). FAN_EN and LOGIC_IMON have In2 lanes (FAN_EN: x 115.2 to y 67.0, W to x 40.45, N to R_FAN_EN_T; LOGIC_IMON: x 111.7 N to y 53.8 between brick pins 7 and 6, W to x 86.4, N to y 38). The 3V3 net is routed first (priority -1). Not done: dog-bone fans for the MPQ4242B signal pins (kept the old stage geometry), a scripted Kelvin pair, and re-arranging C_IN2 / C_OB.

## Rebuild order
`tools/gen.py pdn2` -> `place_pdn2.py` -> `copper_pdn2.py` -> `repair_pdn2.py` -> **`finish_pdn2.py` (last step)** -> KiCad DRC with parity -> `rules_pdn2.py`.
`finish_pdn2.py` edits the existing routed board in `tools/out/pdn2`. It matches tracks and vias by net, layer and coordinates. It reapplies four previously documented passive offsets and writes those coordinates to both placement files. The review fixes retain the existing component positions. The script refills copper and reports new items with less than 0.20 mm clearance to other nets. The current report has zero such items.

## Finishing pass (finish_pdn2.py): the former open items
| Open item | Cause | Fix |
|---|---|---|
| PDN_PD2_PS (2 connections) | Pins 18 to 22 (0.5 mm pitch) fanned out south with the VCC via, an ICOMP dogleg via and the ISN via in pin 20's path; on In2 the stage 2 pocket is closed by the EN, VCC and CC lines, on B.Cu by USB_CCG and the +12V_USBC run. | Both stages now use one staggered fan-out: pin 17 SW into C_PDk_VCC pad 2; pin 18 S down a lane at x 105.65 to C_PDk_VCC pad 1 and R_PDk_PS pad 1; ICOMP via 1.075 mm below the pin row (second via row: ISN); pin 20 jogs E and drops into R_PDk_PS pad 2 (via-in-pad). C_PD1_VCC and C_PD2_VCC moved 0.3 mm W to open the VCC lane. Stage 2 VCC now reaches the lane on In2 through a via at (105.65, 43.1) (stage 1 keeps its under-chip B.Cu via); stage 2 ISP via moved 0.3 mm SW to (108.2, 43.42). Trunk to U_PDN_PD_1 pin 8 on In2 (about 75 mm): out of the pocket at y 42.75, E along y 42.0, around the E end of the stage 2 CC lines at x 129.3, W along y 29.1 between the stages, N at x 110.95, under stage 1 at y 17.30, to a via at (106.0, 14.55) N of pin 8. Stage 1 VCC on B.Cu moved from x 106.1 to x 107.75 to make room for that via. Stage 1's PD1_PS link now leaves R_PD1_PS pad 2 on B.Cu (old via W of the pad removed). |
| LOGIC_IMON | Pad 9 boxed between the ILM and RTRY escapes; the 0603 rows below gave a 0.55 mm lane, and the R_LED_12V +12V_SUP feed crossed it. | C_LOGIC_RTRY and R_LED_12V moved 0.1 mm E (0.65 mm lane). Pad 9 runs S at x 118.15 between the rows to a via at (118.15, 66.2) below them, then B.Cu to the existing IMON via (113.48, 65.81). The +12V_SUP feed of R_LED_12V now runs S between the R_LOGIC_ILM_B and R_IMON2 pads and enters R_LED_12V pad 1 from the S. The ground via (118.0, 66.0) in the way was removed. |
| PDN_ISOB_I2C_SDA | Q_PD2_SDA pad 3 is enclosed by its own VCC and PD1_PS tracks (not the SW1 pour); on In2 the SDA trunk lies N of the ISOB SCL trunk and its 103.4 drop, so SDA must cross SCL once. | Via-in-pad in Q_PD2_SDA pad 3 (no part moved, no pour cut); In2 W along y 31.1 / 28.3 (between the stage inductors) to x 90.5, N to a via at (90.5, 14.95), a 1.4 mm B.Cu hop across the SCL trunk to a via on the SDA trunk at (90.5, 13.55). |
| 5 LOGIC_GND F.Cu islands (U_PDN_PD_1/2 pin 17, R_LOGIC_ILM_B.2, C_EMC2302_DEC.2, D_LOGIC_OUT.2) | Each pad sat in a fill piece with no via. | Pin 17 of both stages is now tracked to C_PDk_VCC pad 2, which has a via-in-pad; the other three pads have via-in-pad. Island check after refill: 0. |

## Finished copper and assembly markings

- Each MPQ4242B stage has six new Ø0.30 mm ground drills with Ø0.60 mm lands. Two sit in the 2.10 × 0.40 mm PGND land at 1.00 mm pitch. One extends that row to the east, one is beside the AGND escape, one is in HF pad 2 and one is 0.775 mm from O3 pad 2. All six join both the In1 and In4 ground planes. The In2 power-share trace runs at y = 17.30 mm under stage 1 to clear the PGND row.
- Input pad 5 and output pad 6 of the USB-C e-fuse and both fan e-fuses each connect from both ends. The added front tracks are 0.30 mm wide. The modeled effective USB-C input cross-section increases from 0.0210 to 0.0390 mm². The USB-C output now reaches a minimum of 0.0327 mm².
- Each of the five 220 µF capacitors has a plus sign beside pad 1. On C_ISO12_OUT_B/C/D that pad is +12V_SUP, and on C_PD1_OB and C_PD2_OB it is the respective stage VOUT. Pad 2 is LOGIC_GND on all five. The netlist identifies the electrical polarity. The MA-series datasheet shows the package outline and marked can but leaves both terminals unlabelled. Confirm the supplier's rotation in the assembly preview. [MA-series datasheet](https://atta.szlcsc.com/upload/public/pdf/source/20251226/15EAAD6C341CF8894D736D2728173DB8.pdf)
- Each MPQ4242B has a dot beside pin 1, the +12V_USBC input per the netlist. The datasheet top view identifies pin 1 as VIN, beside PGND pin 2. [MPQ4242B datasheet](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MPQ4242BGVE-AEC1/document_id/11112#page=4)
- Plug labels use 1.5 mm letters and the 12 V indicator has a label. The three top fiducials are centred at (12.0, 5.0), (95.0, 5.0) and (120.5, 70.1) mm. They use Ø1.0 mm copper and Ø2.0 mm mask graphics because the build contract requires every footprint in the parts list. The nearest mask opening edge lies 4.0 mm inside the outline.

## USB4105 locating-hole clearance

L4 replaces the hole-side corner of each affected land with a shallow, two-segment custom pad cut. The cut reaches 0.025 mm into the land and removes 0.0027745 mm², or 0.402%, per physical land. The land centres, pitch and 0.60 × 1.15 mm overall dimensions follow the GCT B4 drawing. The maximum edge retreat falls within its ±0.05 mm PCB layout tolerance. The cut lies outside the nominal solder-tail outline, so nominal lead coverage is preserved. [GCT USB4105 drawing, B4](https://gct.co/files/drawings/usb4105.pdf)

| Receptacle | Locating hole | Pad | Drill-to-copper (mm) |
|---|---|---|---:|
| J_PDN_USBC_PD_1 | NP1 | A1 | 0.200095 |
| J_PDN_USBC_PD_1 | NP1 | B12 | 0.200095 |
| J_PDN_USBC_PD_1 | NP2 | A12 | 0.200095 |
| J_PDN_USBC_PD_1 | NP2 | B1 | 0.200095 |
| J_PDN_USBC_PD_2 | NP1 | A1 | 0.200095 |
| J_PDN_USBC_PD_2 | NP1 | B12 | 0.200095 |
| J_PDN_USBC_PD_2 | NP2 | A12 | 0.200095 |
| J_PDN_USBC_PD_2 | NP2 | B1 | 0.200095 |

The routed board previously measured 0.175100 mm at each of these edges. After refill, the closest copper on any other layer is 0.300500 mm from the locating holes. All component and hole locations, tracks, vias and zone outlines match the pre-trim board. Refilling decreased the F.Cu VBAT_AUX area and increased the B.Cu ISO_VINN area by 0.034 mm² each.

## Via-in-pad list for the fab notes

**All vias in SMD pads are IPC-4761 Type VII (filled and capped, plated over).** The 43 vias comprise 28 with Ø0.40 mm drills and 15 with Ø0.30 mm drills. Each via matches its pad net. The table lists every drill that intersects an SMD land. Regenerate [via-in-pad.csv](via-in-pad.csv) from `tools/` with `.venv/bin/python ../layout/pdn2/via_in_pad.py` after copper changes.

| x mm | y mm | drill mm | via pad mm | SMD pad | net |
|---|---|---|---|---|---|
| 13.8 | 67.9 | 0.4 | 0.8 | Q_BRICK.2 | PWR_GND |
| 13.8 | 69.5 | 0.4 | 0.8 | Q_BRICK.2 | PWR_GND |
| 13.8 | 71.1 | 0.4 | 0.8 | Q_BRICK.2 | PWR_GND |
| 13.8 | 72.7 | 0.4 | 0.8 | Q_BRICK.2 | PWR_GND |
| 23.4 | 66.4 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 23.4 | 68.0 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 23.4 | 69.6 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 23.4 | 71.2 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 23.4 | 72.8 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 23.4 | 74.0 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 24.8 | 66.4 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 24.8 | 68.0 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 24.8 | 69.6 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 24.8 | 71.2 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 24.8 | 72.8 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 24.8 | 74.0 | 0.4 | 0.8 | Q_BRICK.3 | ISO_VINN |
| 58.85 | 17.4 | 0.4 | 0.8 | U_PDN_FAN_CTRL.29 | LOGIC_GND |
| 58.85 | 18.6 | 0.4 | 0.8 | U_PDN_FAN_CTRL.29 | LOGIC_GND |
| 60.05 | 17.4 | 0.4 | 0.8 | U_PDN_FAN_CTRL.29 | LOGIC_GND |
| 60.05 | 18.6 | 0.4 | 0.8 | U_PDN_FAN_CTRL.29 | LOGIC_GND |
| 62.875 | 16.0 | 0.3 | 0.6 | C_EMC2302_DEC.2 | LOGIC_GND |
| 95.5 | 64.0 | 0.4 | 0.8 | C_ISO12_OUT_B.1 | +12V_SUP |
| 96.6 | 55.0 | 0.4 | 0.8 | C_ISO12_OUT_D.1 | +12V_SUP |
| 97.5 | 64.0 | 0.4 | 0.8 | C_ISO12_OUT_B.1 | +12V_SUP |
| 104.74 | 23.075 | 0.3 | 0.6 | C_PD1_VCC.2 | LOGIC_GND |
| 104.74 | 42.375 | 0.3 | 0.6 | C_PD2_VCC.2 | LOGIC_GND |
| 104.9 | 64.0 | 0.4 | 0.8 | C_ISO12_OUT_C.1 | +12V_SUP |
| 105.45 | 32.1 | 0.3 | 0.6 | Q_PD2_SDA.3 | PDN_ISOB_I2C_SDA |
| 106.5 | 23.025 | 0.3 | 0.6 | R_PD1_PS.2 | PDN_PD1_PS |
| 106.5 | 42.325 | 0.3 | 0.6 | R_PD2_PS.2 | PDN_PD2_PS |
| 106.9 | 64.0 | 0.4 | 0.8 | C_ISO12_OUT_C.1 | +12V_SUP |
| 107.25 | 18.0 | 0.3 | 0.6 | U_PDN_PD_1.2 | LOGIC_GND |
| 107.25 | 37.3 | 0.3 | 0.6 | U_PDN_PD_2.2 | LOGIC_GND |
| 108.25 | 18.0 | 0.3 | 0.6 | U_PDN_PD_1.2 | LOGIC_GND |
| 108.25 | 37.3 | 0.3 | 0.6 | U_PDN_PD_2.2 | LOGIC_GND |
| 110.05 | 18.825 | 0.3 | 0.6 | C_PD1_HF.2 | LOGIC_GND |
| 110.05 | 38.125 | 0.3 | 0.6 | C_PD2_HF.2 | LOGIC_GND |
| 117.425 | 63.4 | 0.3 | 0.6 | R_LOGIC_ILM_B.2 | LOGIC_GND |
| 117.65 | 60.57 | 0.4 | 0.8 | U_LOGIC_EFUSE.26 | LOGIC_GND |
| 118.5 | 60.57 | 0.4 | 0.8 | U_LOGIC_EFUSE.26 | LOGIC_GND |
| 119.35 | 60.57 | 0.4 | 0.8 | U_LOGIC_EFUSE.26 | LOGIC_GND |
| 120.45 | 54.65 | 0.3 | 0.6 | D_LOGIC_OUT.2 | LOGIC_GND |
| 121.55 | 54.65 | 0.3 | 0.6 | D_LOGIC_OUT.2 | LOGIC_GND |

## Checks
- KiCad DRC with schematic parity reports zero errors, unconnected items and parity issues, with 11 inherited footprint silk-over-mask warnings. The AUX_EN, FAN2_DRV and USB_CCG dangling tracks are gone. [DRC report](../../tools/out/pdn2/checks-drc.json)
- Eight of the 56 placement rules still fail. [Rule results](rules.json)
- The pre-L4 post-layout model gives a 137.75 °C board peak at (107.15, 18.15) mm when the brick's 21 W heat source is omitted, compared with 137.82 °C on the review board. The peak with the brick heating the board is 342.93 °C. The model assigns one temperature through the board thickness and leaves airflow and component-body heat spreading outside the calculation. [Pre-L4 post-layout results](../../tools/out/pdn2/post.json)
- Peak modeled via current before L4 is 2.272 A at the fan 1 north input via at (43.40, 7.25) mm. No via exceeds its modeled limit. [Pre-L4 post-layout results](../../tools/out/pdn2/post.json)
- Freerouting v2.6.0 finisher trial (owner's request, before the finishing pass): jar from the official GitHub release; on a copy with all 1315 tracks and vias exported fixed, isolation keepouts in the DSN, wire keepouts on In1, In3, In4; telemetry and GUI disabled. 20 passes, 1 min 44 s wall. None of the 4 signal opens closed. Not adopted; logged in TOOLS-LOG.md.

## Rule-table misses left from the placement (reviewed, not changed)
- C_ISO12_IN (18.9 mm to J_LINK pin 1, 27.2 mm to brick pin 1): real against "beside J_LINK and the supply input pins". No spot is beside both: the D40 10 mm hand space under J_LINK (y 44 to 54), the brick body from x 27.6, Q_BRICK (x 13.7 to 27.4, y 64.7 to 75.3) and the H2 keep-out fill the corner. Smallest fix is an owner choice: give up part of the J_LINK hand space for a cap at about (21, 50), or accept the cap as bulk storage on the VBAT_AUX pours (13.9 mm-equivalent copper).
- Q_BRICK (8.9 mm drain pad to brick pin 2, screen 6 mm): real against "next to the supply's input pins" but not material: its 11.6 A path runs on ISO_VINN pours 11.4 mm wide on F, B and In3 (28.5 mm equivalent; 10.7 mm needed). Smallest fix: shift Q_BRICK about 3 mm N toward pin 3 (63.3), if R_BRICK_PD (y 60.8 to 63.8) moves with it.
- U_LOGIC_EFUSE (32.5 mm to brick pin 8, 3.2 mm to XT60 pin 1): not a real miss. "Next to the supply output and the 12 V plug" cannot hold for both: the output pins (x 83) and the XT60 (x 126) are 43 mm apart. At the plug the 17.5 A output loop is shortest and the 32 mm of +12V_SUP runs in the 26 A band (10.0 mm equivalent at the neck; 8.8 mm needed). Fix: none; the screen should measure the +12V_SUP band instead of the distance.
- C_ISO12_OUT_C (23.7 mm to brick output pins): real against "close to the supply's output pins 4 and 8". The brick end has room for two of the three 9 x 11 mm caps (B at 16.0 mm, D at 11.6 mm); C is third in the row. Smallest fix: none without a smaller part (a lower-profile cap that fits at x 88 to 92 beside C_ISO12_OUT_1/2); otherwise accept, since it is bulk storage on the 26 A band.
- Screws (the missing S mid-length screw): every plug is within its screw distance. Nearest screw by courtyard centre: XT60 17.6 mm (H6; rule 25), USB-C 1 29.0 mm (H5; rule 30, the tightest), USB-C 2 14.8 mm (H6; 30), fan 1 34.4 mm (H3; 40), fan 2 15.7 mm (H3; 40), Qwiic 34.1 mm (H3; 40), J_LINK 23.1 mm (H1; 40). No plug sits on the S edge, so the S mid-length screw is not needed for any plug distance; the S edge is unsupported over 111 mm between H2 (4, 72) and H4 (115, 72.5), which is a mechanical (flex) question for the deck mounting, not a placement rule miss.

## Owner items

- **Owner decisions 2026-12-04 (pdn2/DECISIONS.md L1, L2):** via-in-pad with filled and capped vias (POFV) is approved and goes in the fab notes; it closes the LOGIC_GND islands. C_PD*_IN2 at 5.34 mm and C_PD*_OB at 8.19 mm are accepted (the fast loop is carried by C_PD*_HF / IN1 and O3 / O2, all within 3 mm); bench check: ripple and ringing at the USB-C outputs and the switch node.
1. C_PD*_IN2 (5.34 mm) and C_PD*_OB (8.19 mm) miss the 3 mm rule in this layout as in the old one; meeting them needs a re-arranged stage (the old study: a rot-0 bulk cap reaches 5.2 mm and collides with R_CS and U_AMP).
2. Length 142 mm instead of 140: stage 2's inductor and the brick overlap in y; or the brick can move 1.5 mm W if J_LINK, C_ISO12_IN and Q_BRICK are re-packed.
3. check.py via/pour screens cannot pass on a real board (see the old notes); LGND 0.24 mm track minimum vs the 0.2 mm fan-chip pads; PTH rings of the USB-C shell and XT60 tabs in lib.pretty (unchanged).
4. LOGIC_GND F.Cu fill islands: via-in-pad was approved (L1) and is applied; list above.
5. L4 closes the USB4105 locating-hole land clearance item. Confirm the remaining fine-pitch and annular-ring details for the 2 oz build with the fabricator.
6. The brick cold plate and stage airflow still need design and bench validation. Keep full-load operation on hold until cooling is qualified.

## Tool edits
None to tools/. New files here: finish_pdn2.py (finishing pass, last step of the rebuild), place_pdn2.py (76 x 142), copper_pdn2.py (new layer plan, `at(dx,dy)` rigid-cluster shim, scripted escapes), repair_pdn2.py (hand escapes removed, signal mask F/In2/B), rules_pdn2.py (new outline), pours_pdn2.py. The Freerouting jar is in tools/.cache/freerouting (git-ignored).

## Post-layout reference results before the review fixes

The routed board was refilled in memory. The six copper layers are 70, 35, 35, 35, 35 and 70 µm thick. The DC model uses 100 °C copper resistivity, 18 µm barrel plating and a 0.10 mm grid.

The tables below describe the prior board with SHA-256 `3a36cd95c913020e2787f8e723c23f48f61954e0e2fb07553181cdc7c0acd541`. The earlier [single-via board](ref-before-via-fix/pdn2.kicad_pcb) has SHA-256 `9ae2929dbb1844d6bd945740f5237667556a5b2332c918615ef5b89837541b40`. The [post-check inputs](post-spec.json) are identical for both reference boards and the finished board.

### Via transitions, converter copper, and DRC

Each branch uses three 0.80 mm lands with 0.40 mm drills. The class currents are 6 A for USB-C and 4 A for each fan. Dividing the branch class by the 3 A barrel limit, rounding up and adding one gives three barrels per transition. Two added vias join each original barrel. The fan banks land on widened toes of the existing In3.Cu supply fingers. The USB-C bank lands in the existing In3.Cu and B.Cu supply pours. All three have common F.Cu copper from e-fuse input pad 5.

| E-fuse input | Added via centres (mm) | Via count | Equal-share prediction (A), 26 / 31.5 A | Solved peak before (A), 26 / 31.5 A | Solved peak after (A), 26 / 31.5 A | 3 A limit at stress |
|---|---|---:|---:|---:|---|---|
| USB-C | (113.3, 49.25), (112.75, 50.2) | 1 → 3 | 1.651 / 2.000 | 4.952 / 6.000 | 1.704 / 2.065 at (112.2, 49.25) | Pass |
| Fan 1 | (42.5, 11.55), (44.3, 11.3) | 1 → 3 | 1.101 / 1.333 | 3.302 / 4.000 | 1.195 / 1.447 at (43.4, 11.5) | Pass |
| Fan 2 | (62.5, 11.55), (64.3, 11.3) | 1 → 3 | 1.101 / 1.333 | 3.302 / 4.000 | 1.195 / 1.447 at (63.4, 11.5) | Pass |

The 0.0117 mm² cuts were on the top-layer load paths at VIN pin 1 and OUT pin 3 of both MPQ4242B stages. The offset copper steps met across 0.05 mm of outline overlap. Each new 0.40 mm-wide copper bridge joins both sides of the step. The filled copper contains a continuous 0.30 mm-wide strip at each repair, which meets the netclass width. The minimum on the +12V_USBC paths now sits at the 0.30 mm-wide output pad of U_USBC_EFUSE.

| Location | Net | Effective minimum before (mm², position in mm) | Effective minimum after (mm², position in mm) | Filled width at repair |
|---|---|---|---|---|
| Stage 1 OUT | `PDN_PD1_VOUT` | 0.0117 at (109.27, 16.32) | 0.0327 at (109.18, 16.39) | 0.30 mm continuous, pass |
| Stage 1 VIN | `+12V_USBC` | 0.0117 at (109.27, 19.68) | 0.0210 at (113.25, 45.9) | 0.30 mm continuous, pass |
| Stage 2 OUT | `PDN_PD2_VOUT` | 0.0117 at (109.27, 35.62) | 0.0327 at (109.18, 35.69) | 0.30 mm continuous, pass |
| Stage 2 VIN | `+12V_USBC` | 0.0117 at (109.27, 38.98) | 0.0210 at (113.25, 45.9) | 0.30 mm continuous, pass |

KiCad DRC with schematic parity on that reference board reported zero errors, unconnected items and parity issues. The 20 warnings comprised 13 silk-over-copper, four silk overlaps and three dangling tracks.

### DC copper paths

The 26 A supply and return cases distribute current in proportion to the 17.5 A logic, 6 A USB-C and two 4 A fan classes. The resulting currents are 14.444 A, 4.952 A and 3.302 A per fan. The USB-C return share divides equally between the two receptacles. The 31.5 A stress case applies all four branch class currents concurrently. The 6 A USB-C feed divides equally between the two stages. Each switch node is screened as a 6 A steady-current copper path to the inductor.

Drop, loss, current density and cross-section have no separate acceptance limits. Via current is rated at 2 A for a 0.30 mm drill and 3 A for a 0.40 mm drill. Currents in plated component terminals are included in the solve and the cross-section, and excluded from the via pass/fail column.

| Net | Current (A) | Worst combined drop (mV) | Copper loss (W) | Peak density (A/mm²) and location (mm) | Minimum section (mm²) and location (mm) | Peak via (A) / limit (A) and location (mm) | Via result |
|---|---:|---:|---:|---|---|---|---|
| `VBAT_AUX` | 30.000 | 8.303 | 0.2484 | 89.60 F.Cu (21.95, 45.25) | 1.0150 at (26.3, 48.06) | 0.000 / 3 at (27, 49.5) | Pass |
| `ISO_VINN` | 30.000 | 2.593 | 0.0772 | 56.35 F.Cu (27.95, 65.85) | 1.5472 at (26.47, 67.76) | 1.239 / 3 at (27.5, 66) | Pass |
| `PWR_GND` | 15.000 | 7.041 | 0.1054 | 37.41 F.Cu (12.75, 65.85) | 0.9761 at (13.66, 69.74) | 2.015 / 3 at (13.8, 67.9) | Pass |
| `+12V_SUP` | 26.000 | 114.485 | 1.1072 | 239.53 F.Cu (112.65, 48.55) | 0.0210 at (112.75, 48.3) | 1.704 / 3 at (112.2, 49.25) | Pass |
| `+12V_LOGIC` | 17.500 | 4.383 | 0.0759 | 92.78 F.Cu (119.85, 57.35) | 0.3820 at (119.21, 57.69) | 1.566 / 3 at (119.8, 56.5) | Pass |
| `+12V_USBC` | 6.000 | 15.697 | 0.0725 | 300.71 F.Cu (113.15, 45.85) | 0.0210 at (113.25, 45.9) | 1.176 / 3 at (111.8, 23) | Pass |
| `LOGIC_GND` | 26.000 | 6.200 | 0.1305 | 32.85 F.Cu (116.35, 67.25) | 0.2074 at (134.18, 13.93) | 0.844 / 3 at (90.75, 59) | Pass |
| `PDN_PD1_VOUT` | 4.000 | 11.496 | 0.0459 | 184.95 F.Cu (109.25, 16.45) | 0.0327 at (109.18, 16.39) | None | N/A |
| `PDN_PD1_VBUS` | 4.000 | 4.894 | 0.0132 | 79.38 F.Cu (133.35, 16.65) | 0.0823 at (132.37, 11.44) | 1.119 / 3 at (130.9, 11.3) | Pass |
| `FAN1_12V` | 4.000 | 4.060 | 0.0162 | 201.92 F.Cu (44.05, 8.15) | 0.0214 at (43.9, 8.2) | None | N/A |
| `PDN_PD1_SW1` | 6.000 | 12.958 | 0.0776 | 235.04 F.Cu (103.85, 18.85) | 0.0280 at (104.1, 18.7) | None | N/A |
| `PDN_PD1_SW2` | 6.000 | 12.955 | 0.0776 | 232.58 F.Cu (101.85, 17.05) | 0.0280 at (103.9, 17.29) | None | N/A |
| `PDN_PD2_VOUT` | 4.000 | 11.496 | 0.0459 | 184.95 F.Cu (109.25, 35.75) | 0.0327 at (109.18, 35.69) | None | N/A |
| `PDN_PD2_VBUS` | 4.000 | 4.962 | 0.0134 | 79.38 F.Cu (133.35, 34.65) | 0.0811 at (130.43, 29.37) | 1.118 / 3 at (130.9, 29.3) | Pass |
| `FAN2_12V` | 4.000 | 4.824 | 0.0192 | 185.52 F.Cu (63.75, 8.15) | 0.0214 at (63.9, 8.2) | None | N/A |
| `PDN_PD2_SW1` | 6.000 | 12.958 | 0.0776 | 235.04 F.Cu (103.85, 38.15) | 0.0280 at (104.1, 38) | None | N/A |
| `PDN_PD2_SW2` | 6.000 | 12.955 | 0.0776 | 232.58 F.Cu (101.85, 36.35) | 0.0280 at (103.9, 36.59) | None | N/A |

| Net | Branch | Current (A) | Combined drop (mV) | Branch-only drop (mV) | Branch-only loss (W) | Minimum section (mm²) and location (mm) |
|---|---|---:|---:|---:|---:|---|
| `+12V_SUP` | supply-to-logic-fuse | 14.444 | 20.379 | 16.447 | 0.2355 | 0.1342 at (116.33, 58.76) |
| `+12V_SUP` | supply-to-usb-fuse | 4.952 | 22.549 | 11.099 | 0.0547 | 0.0210 at (112.75, 48.3) |
| `+12V_SUP` | supply-to-fan1-fuse | 3.302 | 114.485 | 70.111 | 0.2313 | 0.0280 at (43.4, 10.2) |
| `+12V_SUP` | supply-to-fan2-fuse | 3.302 | 98.890 | 54.516 | 0.1798 | 0.0280 at (63.4, 10.1) |
| `+12V_USBC` | usb-fuse-to-stage1 | 3.000 | 15.697 | 13.566 | 0.0406 | 0.0210 at (113.25, 45.9) |
| `+12V_USBC` | usb-fuse-to-stage2 | 3.000 | 8.564 | 6.434 | 0.0192 | 0.0210 at (113.25, 45.9) |
| `LOGIC_GND` | xt60-return | 14.444 | 6.200 | 5.267 | 0.0760 | 1.9572 at (119.58, 60.95) |
| `LOGIC_GND` | usb1-return | 2.476 | 3.961 | 1.009 | 0.0025 | 0.2074 at (134.18, 13.93) |
| `LOGIC_GND` | usb2-return | 2.476 | 4.008 | 0.979 | 0.0024 | 0.2137 at (134.16, 31.23) |
| `LOGIC_GND` | fan1-return | 3.302 | 3.355 | 1.379 | 0.0045 | 1.3353 at (43.77, 6.91) |
| `LOGIC_GND` | fan2-return | 3.302 | 3.119 | 1.039 | 0.0034 | 2.3356 at (60.34, 4.01) |

On +12V_SUP at 26 A the worst branch drop changes from 117.669 to 114.485 mV and copper loss changes from 1.1522 to 1.1072 W. The 11.6 A primary case and the 31.5 A simultaneous class case scale the same solved current fields. Drop, current density and via current scale with current. Copper loss and copper-only rise scale with its square. The 31.5 A drops follow the branch order in the preceding table.

| Net | Current (A) | Combined drops (mV) | Copper loss (W) | Peak density (A/mm²) and location (mm) | Minimum section (mm²) and location (mm) | Peak via (A) / limit (A) | Via result | Isolated copper rise (K), ≤ 20 K |
|---|---:|---|---:|---|---|---|---|---|
| `VBAT_AUX` | 11.6 | 3.210 | 0.0371 | 34.65 F.Cu (21.95, 45.25) | 1.0150 at (26.3, 48.06) | 0.000 / 3 at (27, 49.5) | Pass | 0.75 Pass |
| `ISO_VINN` | 11.6 | 1.003 | 0.0115 | 21.79 F.Cu (27.95, 65.85) | 1.5472 at (26.47, 67.76) | 0.479 / 3 at (27.5, 66) | Pass | 0.29 Pass |
| `+12V_SUP` | 31.5 | 24.690, 27.319, 138.703, 119.809 | 1.6252 | 290.20 F.Cu (112.65, 48.55) | 0.0210 at (112.75, 48.3) | 2.065 / 3 at (112.2, 49.25) | Pass | 12.21 Pass |
| `LOGIC_GND` | 31.5 | 7.512, 4.799, 4.856, 4.065, 3.779 | 0.1916 | 39.80 F.Cu (116.35, 67.25) | 0.2074 at (134.18, 13.93) | 1.023 / 3 at (90.75, 59) | Pass | 1.67 Pass |

Every PCB via passes its drill-dependent current limit in the checked load cases.

The DC model represents each layer as a two-dimensional copper sheet with cell-averaged coverage and equipotential terminal pads and via rings. Peak current density excludes cells under the terminal pads and depends on grid size at corners. Fine and diagonal copper is approximate. Non-terminal plated holes use bare plating. The effective cross-section is the smallest sum of copper and barrel areas crossing 241 isopotential levels between 2% and 98% of each isolated path’s voltage span. The grid overestimates resistance for a 45° trace by about 7% at five cells across and 20% at 2.5 cells across. The local IPC trace-rise estimates in the JSON assume an extended trace at the bottleneck section. The board thermal calculation spreads heat away from that bottleneck, so its 20 K acceptance applies to the board model.

### Series drop to the outlet pins

The primary loop uses 11.6 A through VBAT_AUX, ISO_VINN, PWR_GND and the 1.5 mΩ Q_BRICK channel. The secondary terms use the combined 26 A feed drops and the listed local branch currents. Each USB-C path includes its 10 mΩ shunt at 4 A. The e-fuse channels and converter internals have no series resistance specified in the board sources. The total sums local drops across conversion domains. Conversion gain, regulation and the secondary return are outside this positive-pin sum. The four VBUS contacts per port carry equal modeled currents.

| Endpoint | Primary loop (mV) | Secondary positive path (mV) | Total before (mV) | Total after (mV) | Limit | Result |
|---|---:|---:|---:|---:|---|---|
| J_LINK to XT60.1 | 27.058 | 24.762 | 51.822 | 51.820 | None stated | Unrated |
| J_LINK to USB-C 1 A4 | 27.058 | 94.636 | 128.995 | 121.694 | None stated | Unrated |
| J_LINK to USB-C 1 A9 | 27.058 | 91.519 | 125.878 | 118.577 | None stated | Unrated |
| J_LINK to USB-C 1 B4 | 27.058 | 91.519 | 125.878 | 118.577 | None stated | Unrated |
| J_LINK to USB-C 1 B9 | 27.058 | 94.636 | 128.995 | 121.694 | None stated | Unrated |
| J_LINK to USB-C 2 A4 | 27.058 | 87.571 | 121.931 | 114.629 | None stated | Unrated |
| J_LINK to USB-C 2 A9 | 27.058 | 84.433 | 118.793 | 111.491 | None stated | Unrated |
| J_LINK to USB-C 2 B4 | 27.058 | 84.433 | 118.793 | 111.491 | None stated | Unrated |
| J_LINK to USB-C 2 B9 | 27.058 | 87.571 | 121.931 | 114.629 | None stated | Unrated |

### Copper and component temperature rise

The steady-state model uses 0.50 mm cells, 40 °C ambient and 10 W/m²K convection on each face. Lateral conductivity is 385 W/mK for copper and 0.3 W/mK for FR-4. Each cell has one temperature through the thickness. The model holds resistivity fixed and omits radiation, forced airflow, enclosure and component-body heat spreading.

The full component case puts 21 W from the brick, 4 W from each USB-C stage and 0.8 W from the logic e-fuse into the board through the pads. The plate case assigns all 21 W from the brick to its plate and applies the other 8.8 W to the board. Both cases use the same solved copper losses. The plate case models heat removal at the source and gives no estimate of plate or brick temperature.

The isolated column uses only the named net’s copper loss. The combined column is the hottest occupied cell on that net when all class-case copper losses act together. Both use the full board copper for lateral heat spreading.

| Net | Isolated peak (K), ≤ 20 K | Combined peak on net (K), ≤ 20 K |
|---|---|---|
| `VBAT_AUX` | 5.02 Pass at (26.15, 48.15) | 9.57 Pass |
| `ISO_VINN` | 1.92 Pass at (31.15, 66.15) | 9.40 Pass |
| `PWR_GND` | 2.04 Pass at (7.15, 63.15) | 9.57 Pass |
| `+12V_SUP` | 8.32 Pass at (72.15, 8.15) | 12.82 Pass |
| `+12V_LOGIC` | 1.06 Pass at (121.65, 56.65) | 12.52 Pass |
| `+12V_USBC` | 0.80 Pass at (113.15, 45.65) | 13.11 Pass |
| `LOGIC_GND` | 1.14 Pass at (116.65, 67.65) | 13.12 Pass |
| `PDN_PD1_VOUT` | 0.59 Pass at (109.15, 16.15) | 12.46 Pass |
| `PDN_PD1_VBUS` | 0.24 Pass at (131.15, 11.15) | 11.25 Pass |
| `FAN1_12V` | 0.34 Pass at (44.15, 8.15) | 11.48 Pass |
| `PDN_PD1_SW1` | 1.11 Pass at (103.65, 18.65) | 12.98 Pass |
| `PDN_PD1_SW2` | 1.12 Pass at (103.15, 17.15) | 12.96 Pass |
| `PDN_PD2_VOUT` | 0.54 Pass at (109.15, 35.65) | 12.66 Pass |
| `PDN_PD2_VBUS` | 0.21 Pass at (131.15, 29.15) | 11.50 Pass |
| `FAN2_12V` | 0.33 Pass at (63.65, 7.65) | 12.60 Pass |
| `PDN_PD2_SW1` | 1.06 Pass at (103.15, 38.15) | 13.11 Pass |
| `PDN_PD2_SW2` | 1.06 Pass at (103.65, 36.65) | 13.12 Pass |

| Heat case | Peak rise before (K) | Heat after (W) | Peak rise after (K) and location (mm) | Peak after (°C) | Limit | Result |
|---|---:|---:|---|---:|---|---|
| Copper only, class case | 13.53 | 2.2814 | 13.12 at (103.15, 36.65) | 53.12 | ≤ 20 K | Pass |
| Copper only, VBAT_AUX and ISO_VINN at 11.6 A | 13.35 | 2.0045 | 12.94 at (103.15, 36.65) | 52.94 | ≤ 20 K | Pass |
| Copper only, supply and logic return at 31.5 A | 17.46 | 2.8605 | 16.92 at (73.15, 8.65) | 56.92 | ≤ 20 K | Pass |
| Copper and components, brick heat into board | 303.37 | 32.0814 | 303.04 at (83.15, 63.15) | 343.04 | None stated | Unrated |
| Copper and other components, brick heat to plate | — | 11.0814 | 97.82 at (106.65, 18.15) | 137.82 | None stated | Unrated |

The still-air model reaches 343.04 °C with the brick heating the board and 137.82 °C when its heat goes to the plate. The fixed 100 °C copper-resistivity assumption is exceeded in both cases. The brick must have its metal plate on the four M3 holes or about 300 LFM of airflow. The cooling design remains open.

### Copper isolation and motor-side spacing

The distance is the straight-line separation of filled zones, tracks, pads, via rings and plated barrels. Across layers it combines the lateral gap and the dielectric gap between copper faces. The model uses polygonal copper geometry with approximately 0.002 mm approximation. It does not compute surface creepage.

| Layer or rule | Minimum (mm) | Limit (mm) | Result | Nearest points (mm) |
|---|---:|---|---|---|
| F.Cu | 3.0000 | ≥ 2.5 | Pass | `PWR_GND U_PDN_I2C_ISO.5` (34.45, 1.659) to `LOGIC_GND U_PDN_I2C_ISO.4` (37.45, 1.659) |
| In1.Cu | 3.7000 | ≥ 2.5 | Pass | `PWR_GND zone PWR_GND In1.Cu` (34.1, 45.999) to `LOGIC_GND zone LOGIC_GND In1.Cu` (37.8, 45.999) |
| In2.Cu | 6.5000 | ≥ 2.5 | Pass | `VBAT_AUX U_ISO_12V.1` (33.85, 46.48) to `FAN_EN track` (40.35, 46.48) |
| In3.Cu | 7.0321 | ≥ 2.5 | Pass | `PWR_GND via@32.00,1.25` (32.4, 1.289) to `LOGIC_GND via@39.80,2.00` (39.4, 1.961) |
| In4.Cu | 3.7000 | ≥ 2.5 | Pass | `PWR_GND zone PWR_GND In4.Cu` (34.1, 45.999) to `LOGIC_GND zone LOGIC_GND In4.Cu` (37.8, 45.999) |
| B.Cu | 3.7000 | ≥ 2.5 | Pass | `PWR_GND zone PWR_GND B.Cu` (34.1, 44.508) to `LOGIC_GND zone LOGIC_GND B.Cu` (37.8, 44.508) |
| F.Cu to In1.Cu (closest across layers) | 3.3548 | ≥ 2.5 | Pass | `PWR_GND U_PDN_I2C_ISO.5` (34.45, 1.6592) to `LOGIC_GND zone LOGIC_GND In1.Cu` (37.8, 1.6592) |

KiCad DRC passes each listed motor-side location on the pre-fix and refilled boards. The 58.8 V outer-layer rule applies when either conductor is VBAT_AUX or ISO_VINN. The +5V_LINK to PWR_GND pair, including J_LINK.5, uses the 0.2 mm rule. The shortfalls below 0.002 mm are polygon-approximation artefacts. For passing pairs, KiCad reports the result against the rule minimum.

| Outer-layer pair | Polygon before (mm) | Polygon after (mm) | KiCad rule (mm) | Polygon screen | KiCad DRC | Nearest points after (mm) |
|---|---:|---:|---:|---|---|---|
| F.Cu, `ISO_VINN` | 0.598337 | 0.598337 | ≥ 0.6 | Below limit | Pass | `ISO_VINN Q_BRICK.3` (19.1986, 74.8514) to `PWR_GND zone PWR_GND F.Cu` (18.7239, 75.2157) |
| F.Cu, `VBAT_AUX` | 0.599052 | 0.599052 | ≥ 0.6 | Below limit | Pass | `VBAT_AUX zone VBAT_AUX F.Cu` (17.5091, 32.5765) to `PWR_GND J_LINK.11` (18.103, 32.4983) |
| F.Cu, `+5V_LINK` | 0.198558 | 0.198558 | ≥ 0.2 | Below limit | Pass | `+5V_LINK C_PDN_ISO_VDD1.1` (29.6395, 3.7895) to `PWR_GND zone PWR_GND F.Cu` (29.4991, 3.6491) |
| B.Cu, `ISO_VINN` | 0.600000 | 0.600320 | ≥ 0.6 | Pass | Pass | `ISO_VINN zone ISO_VINN B.Cu` (22.699, 74.6) to `PWR_GND zone PWR_GND B.Cu` (22.6206, 75.1952) |
| B.Cu, `VBAT_AUX` | 0.599052 | 0.599052 | ≥ 0.6 | Below limit | Pass | `VBAT_AUX zone VBAT_AUX B.Cu` (17.5091, 32.5765) to `PWR_GND J_LINK.11` (18.103, 32.4983) |
| B.Cu, `+5V_LINK` | 0.198936 | 0.198936 | ≥ 0.2 | Below limit | Pass | `+5V_LINK J_LINK.5` (13.1348, 24.9856) to `PWR_GND zone PWR_GND B.Cu` (13.0179, 25.1466) |

Motor-side layers are the rows below. Logic-side layers are the columns. All entries use the 2.5 mm minimum.

| Motor layer | F.Cu | In1.Cu | In2.Cu | In3.Cu | In4.Cu | B.Cu |
|---|---:|---:|---:|---:|---:|---:|
| F.Cu | 3.0000 | 3.3548 | 4.0470 | 4.0773 | 3.5669 | 3.6464 |
| In1.Cu | 3.3548 | 3.7000 | 4.0200 | 4.0411 | 3.8354 | 3.8975 |
| In2.Cu | 3.9976 | 3.9702 | 6.5000 | 7.0335 | 3.9916 | 4.0282 |
| In3.Cu | 3.8812 | 3.8433 | 6.3515 | 7.0321 | 3.8210 | 3.8494 |
| In4.Cu | 3.5669 | 3.8354 | 4.0411 | 4.0200 | 3.7000 | 3.7044 |
| B.Cu | 3.6464 | 3.8975 | 4.0773 | 4.0470 | 3.7044 | 3.7000 |

### Top-layer switching loops

The input loop uses the nearest input capacitor, VIN, SW1 and PGND. The output loop uses the nearest output capacitor, OUT, SW2 and PGND. The inductor current spans the switch commutation interval, so the external inductor branch lies outside these high-frequency loops. Area is the projected polygon of the pad centres and shortest shared-net copper paths on the copper grid. Internal package routes are straight chords. Inductance uses an equal-area circle with 0.30 mm effective width from the switch pads and no plane image currents.

| Loop | Pads in loop order | Shared-net copper | Area before → after (mm²) | Estimated L before → after (nH) | Limit | Result |
|---|---|---|---:|---:|---|---|
| MPQ4242B stage 1 input | `C_PD1_HF.1` → `U_PDN_PD_1.1` → `U_PDN_PD_1.14` → `U_PDN_PD_1.2` → `C_PD1_HF.2` | F.Cu | 4.735 → 4.775 | 4.284 → 4.309 | None stated | Unrated |
| MPQ4242B stage 1 output | `C_PD1_O3.1` → `U_PDN_PD_1.3` → `U_PDN_PD_1.12` → `U_PDN_PD_1.2` → `C_PD1_O3.2` | F.Cu | 4.698 → 4.658 | 4.261 → 4.237 | None stated | Unrated |
| MPQ4242B stage 2 input | `C_PD2_HF.1` → `U_PDN_PD_2.1` → `U_PDN_PD_2.14` → `U_PDN_PD_2.2` → `C_PD2_HF.2` | F.Cu | 4.735 → 4.775 | 4.284 → 4.309 | None stated | Unrated |
| MPQ4242B stage 2 output | `C_PD2_O3.1` → `U_PDN_PD_2.3` → `U_PDN_PD_2.12` → `U_PDN_PD_2.2` → `C_PD2_O3.2` | F.Cu | 4.697 → 4.657 | 4.261 → 4.237 | None stated | Unrated |

### Supply impedance

The 1 kHz to 100 MHz sweep uses parallel capacitor RLC branches with nominal capacitance, 10 mΩ ESR per capacitor and package-based ESL. Spreading inductance uses the distance to the nearest reference plane and a 1 mm via return distance. The model omits regulator source impedance, capacitor bias derating, mutual coupling and plane resonances. The board sources give no target impedance.

| Rail | Capacitors modeled | Peak impedance before → after (Ω) | Frequency after (Hz) | Limit | Result |
|---|---|---:|---:|---|---|
| 12 V at brick output | `C_ISO12_OUT_1` (22 µF), `C_ISO12_OUT_2` (22 µF), `C_ISO12_OUT_B` (220 µF), `C_ISO12_OUT_C` (220 µF), `C_ISO12_OUT_D` (220 µF) | 0.26313 → 0.26313 | 100000000 | None stated | Unrated |
| USB-C stage 1 output before the shunt | `C_PD1_O2` (10 µF), `C_PD1_O3` (0.1 µF), `C_PD1_OB` (220 µF) | 0.69172 → 0.69173 | 1000 | None stated | Unrated |
| USB-C stage 2 output before the shunt | `C_PD2_O2` (10 µF), `C_PD2_O3` (0.1 µF), `C_PD2_OB` (220 µF) | 0.69172 → 0.69173 | 1000 | None stated | Unrated |

The main run records the DC solutions, series chains, component-heated summary, isolation groups, loops and impedance sweeps. Copper-only peaks use the same solved loss grids with the component sources removed. The plate case removes only the brick heat source and reuses the same loss grid. Outer clearances use the same copper polygons, restricted to each outer layer and the stated net pairs.

Run the main checks from the electronics workspace with the following command.

```bash
cd /home/sunil/git/oddstride/electronics/tools
export TMPDIR="$PWD/.work" XDG_CONFIG_HOME="$PWD/.work/config" XDG_CACHE_HOME="$PWD/.cache" XDG_DATA_HOME="$PWD/.work/data" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 MKL_NUM_THREADS=3
taskset -c 0-2 .venv/bin/python post.py ../pdn2 --spec ../layout/pdn2/post-spec.json --no-map
```
