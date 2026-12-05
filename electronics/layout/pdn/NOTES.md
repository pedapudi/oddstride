# Board 1 MOTOR CORE (pdn) layout notes

**Status.** The routed baseline is restored byte for byte at `tools/out/pdn/pdn.kicad_pcb`. It has 25 open connections, zero other DRC errors, zero parity issues and a 4.0 mm VBAT_AUX neck. The archived closing trial has 14 opens and passes the two AUX branch width targets. Its main VBAT_RAW and ground return necks narrowed, so it did not replace the baseline.

## S-band placement plan

| Cluster | Parts | Position (mm from NW) | Nets leaving it |
|---|---|---|---|
| Battery ID and E-stop | J_BAT_MID, J_ESTOP_SCREW, SW_ONBOARD_ARM, R_ID_*, D_IDZ, C_ID, R_LOOP_*, D_LOOP, R_ARM_PD | W and SW, x 13–34, y 92–113 | BAT_MID_IN, ID_OPEN, LOOP_SENSE, ARM_LOOP_B, ESTOP_LOOP_A/L, VBAT_PROT |
| Midpoint window | U_CMP_MID, C_CMP_MID, Q_MID_OFF, R_MID_*, R_MIDOK_PU, R_VW_*, C_VW | x 35–56, y 104–110, with a VBAT_PROT divider feed from the north | MID_OK, BAT_MID_IN, ID_OPEN, VBAT_PROT |
| Chopper, reference and overvoltage | U_REF, R_REF, U_CHOP_REF, U_CHOP_COMP, R_CHOP_HYS, R_CHOP_PULLUP, C_CHOP_REF, C_CHOP_REFIN, R_CR_*, C_CR, R_CB_*, C_CB, U_CMP_C, R_OV_*, C_OV, Q_OV_14S, R_M14_PU, TP_MODE14 | x 30–52, y 92–106, south of the FETs and outside the brake loop | REF25, MODE14, MID_OK, FAULT_N, DONE, VCHOP, CHOP_N, CHOP_DRV_OUT, VBAT_RAW, VBAT_PROT, VBUS_MOTOR |
| UV, arm timing and fault | U_CMP_A, C_CMP_A, Q_UV_14S*, R_UV_*, Q_ARM, R_CW_*, C_WIN, R_FAULT_PU, R_WIN_PU, R_RUNB_PU | x 48–65, y 91–104. UV links face the overvoltage cluster, and WIN/RUN_B face the latch | MODE14, REF25, LOOP_SENSE, ARM_LOOP_B, HS_UVLO_NODE, FAULT_N, RUN_B |
| Precharge latch and 5 V interlock | U_CMP_B, R_VP_*, C_VP, R_VB_*, C_VB, Q_V5_OK, Q_V5_KILL, R_V5_KILL, R_DONE, R_LATCH, D_SET, D_CLR, TP_DONE | x 62–78, y 91–105, with divider taps toward the north and DONE leaving toward the expander | REF25, RUN_B, FAULT_N, LOOP_SENSE, DONE, MASTER_SRC, VBAT_PROT, VBUS_MOTOR |
| I/O, battery monitor and link | U_PDN_IO_EXP, C_IOX, Q_DONE_SNS, R_DONE_T, R_DONE_PU, U_BAT_MON, C_BATMON, Q_PCOFF, I²C pull-ups | x 77–89, y 85–97, with Q_PCOFF and the pull-ups south of the AUX approach | DONE, MODE14, FAULT_N, CHOP_LED_SINK, PC_OFF, PC_OFF_G, AUX_EN, I²C, VBAT_PROT |
| Buck VCC | U_BUCK_5V and its local bypass C_B5_VCC | Beside the regulator pin 6, with the bypass return alongside the regulator ground | +5V_PRI, VBAT_AUX |

Keep divider outputs and comparator inputs within their clusters. Carry REF25, MODE14, FAULT_N and DONE east along the comparator row, with branches at each consumer. Keep the external chopper lines in the west column and give ESTOP_LOOP_A a separate eastbound run to J_LINK. Use local top-layer connections and drops to ground and +5V_PRI before routing other signals. Keep F, In3 and B available to the AUX power corridor, with the link signals crossing on In2 or In4.

## Board and rebuild

The board measures 130 × 116 mm and has 2 oz outer and 1 oz inner copper on six layers. All 242 parts mount on the top side. The frozen schematic has 106 nets.

Restore the baseline from the electronics directory.

```bash
cp -p layout/pdn/ref-before-close/{pdn.kicad_pcb,pdn.kicad_pro,pdn.kicad_dru,positions.csv,routing-drc.json} tools/out/pdn/
```

The closing trial starts from the baseline routed copper. `prepare` updates the footprint positions, trims displaced branches, protects the AUX approach and adds scripted tracks and drops. The router input contains only DRC opens on nets of the changed parts. The router returns status 1 when any open remains. `finish` applies the scripted connections to the routed board.

```bash
cd tools
export TMPDIR="$PWD/.work" XDG_CONFIG_HOME="$PWD/.work/config" XDG_CACHE_HOME="$PWD/.cache"
export XDG_DATA_HOME="$PWD/.work/data" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
pdn_layout=../layout/pdn
mkdir -p "$pdn_layout/work"
taskset -c 0 .venv/bin/python "$pdn_layout/finish_pdn.py" prepare
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_layout/work/pre-route-drc.json" out/pdn/pdn.kicad_pcb
taskset -c 0 .venv/bin/python "$pdn_layout/finish_pdn.py" router-input "$pdn_layout/work/pre-route-drc.json" "$pdn_layout/work/router-input.json"
taskset -c 0 timeout 590 .venv/bin/python route.py ../pdn --seconds 540 --open-from "$pdn_layout/work/router-input.json"
taskset -c 0 .venv/bin/python "$pdn_layout/finish_pdn.py" finish
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_layout/work/final-drc.json" out/pdn/pdn.kicad_pcb
taskset -c 0 .venv/bin/python "$pdn_layout/review.py" --out "$pdn_layout/work/placement.svg" --json "$pdn_layout/work/placement.json"
taskset -c 0 timeout 560 .venv/bin/python "$pdn_layout/measure.py" --json "$pdn_layout/work/widths.json"
taskset -c 0 timeout 560 .venv/bin/python "$pdn_layout/finish_pdn.py" thermal ../pdn --spec "$pdn_layout/post-spec-main60.json" --out "$pdn_layout/work/main60.json" --no-map
```

The one restricted run took 57.6 seconds. Its evaluated board and reports are in `ref/closing-pass/`. The replay recipe includes fixes to preserve the project settings and export width results as JSON. The post-fix replay has no DRC or thermal result.

## D79 circuit change recorded before the layout trial

- **Removed parts:**
  - Q_ID_3 and Q_HS_3 (IPT015N10N5).
  - R_ID_G3 (10 Ω) and R_HS_G3 (22 Ω), each used only by its own transistor (nets ID_GATE_Q3 and HS_GATE_Q3).
  - No shared part was removed.
- **Rows changed:**
  - parts.csv: 4 rows removed.
  - netlist.csv: 10 rows removed.
  - switch_ratings.csv: 2 rows removed. Q_ID_1/2 and Q_HS_1/2 are now 60 A continuous, 3.9 W each at 60 A and about 11 W each in the 100 A, 10 s burst.
- **Text changed:**
  - The placement notes list transistors 1 and 2 per stage, a 60 A continuous rating, a 100 A rating for 10 s and about 16 W of transistor heat at 60 A.
  - pdn/CHANGES.md: new D79 entry.
  - pdn/DECISIONS.md: new row P27.
- Backups of the original files are in the scratch folder `layout/pdn/circuit-bak/`.
- **Check results:**
  - `verify.py`: 291 ok, 40 OPEN, 2 FAIL, then it stops with an error (details below).
  - `cross_check.py`: 13 ok, 0 FAIL.
  - `sim.py`: 272 ok, 0 FAIL, 2 OPEN (the existing bench items).
- The circuit check still expects three transistors per stage.
  - J1 "three ID/HS transistors share the path" fails twice.
  - Check C4 then stops the script with `KeyError: 'Q_ID_3'` because it reads rows for k = 1, 2, 3. The checks after C4 did not run.
  - Per the instructions the check was not edited. See owner items.

## Layer plan and neck targets (computed before copper)

**Target width.** IPC-2221 area scales as I^(1/0.725). So 56.6 mm × (60/100)^1.38 = 28.0 mm of 2 oz-equivalent width for every main neck. Equivalent width counts outer layers as 1 and inner layers as 0.5.

**Block geometry.** The block is 2+2:
- Q_HS and Q_ID columns at x 49.75 and 61.25, symmetric about the shunt at x 55.5, which is also about the heatsink centre.
- Block E edge at x 68.

**Layer use by section** (min-cut widths measured after routing are in the last section):

| Section | F | In1 | In2 | In3 | In4 | B | Planned neck (2 oz eq) |
|---|---|---|---|---|---|---|---|
| VBAT_RAW entry + R band (x 21..68, y 69..90) | pour | pour | pour | pour | pour | pour | 66 mm from six layers of 16.5 mm each, weighted by thickness. No-track area x 21..37.5 |
| VBAT_PROT P band → shunt pad 1 | pour | pour | pour minus channel | pour minus channel | pour | pour | ≥ 28 mm |
| HS_DRAIN D band → Q_HS tabs | pour | pour | pour minus channel | pour minus channel | pour | pour | ≥ 28 mm |
| VBUS V band → NE → P_OUT_PLUS | pour | pour | pour | pour | pour | pour | V band on all layers and V_e on F, In3 and B. No-track area x 56..78, y 24..36 |
| PWR_GND return | pour | pour | pour | pour | pour except the S band | pour | continuous plane |
| Block channel y 59.6..62.4, x 51.5..68 | – | – | signals | signals | – | – | Each of the two inner layers leaves 1.4 mm of lateral D/P copper beside the shunt |
| E column x 68..74.5, y 39..90 | VBAT_PROT and VBUS | signals | signals | VBAT_PROT and VBUS | signals | VBAT_PROT and VBUS | new from the narrower block |
| +5V_PRI | – | – | – | – | pour, S band x 22..89.5, y 90.6..115.5 | – | – |
| Brake drain / VBAT_AUX / PCH_DRAIN | F/In3 | – | – | F/In3 | – | B (AUX) | 9.4 / 10.7 / 8.3 mm |

**Scripted critical nets** (pad positions read from the board):
- **Kelvin pair:** S- on In1 and S+ on In4, from vias at the shunt Kelvin pad ends to vias W of U_HOTSWAP (rotated 180°).
- **HS_GATE_COMMON:** from the pin 14/15 tie, by via to In2, up the W column at x 34.9 and E along y 37.4 to vias beside the R_HS_G pads. It no longer runs on F.
- **VBUS sense (pin 13):** by via to In2, up the W column at x 35.7 into the V band.
- **ID_GATE** runs on F from U_IDEAL_DIODE at the east side of the block west along y 84.35 to the R_ID_G pads. It stays east of the VBAT_RAW entry.

**Rule areas and pad joins:**
- No-track rule areas: VBAT_RAW entry (all layers), V band → NE junction (F/In3/B) and brake corridor (F/In3).
- Board-level overrides give the XF_*, J_BRAKE_DUMP and J_LINK power pads solid zone joins.

**Via fields:**
- 1.0 mm pitch in the block (thermal and current).
- 1.5 mm pitch at the VBAT_RAW entry.
- 2 rows on the post rings.

## Closing trial

The trial changed the position or rotation of 29 footprints. The relocated bypasses, divider parts and switches reduced several local spans. Several comparator and latch escapes still need space. The baseline open pairs are recorded in `ref-before-close/routing-drc.json`.

| Cluster | Changed | Footprints |
|---|---:|---|
| Battery ID and E-stop | 1 | `R_LOOP_2` |
| Midpoint window | 6 | `R_MID_B` · `C_CMP_MID` · `R_VW_B` · `R_VW_T3` · `R_VW_M` · `Q_MID_OFF` |
| Reference and 14S UV | 3 | `R_REF` · `Q_UV_14S` · `R_UV_14S` |
| Comparator, fault and latch | 8 | `C_CMP_A` · `R_V5_KILL` · `R_LATCH` · `R_VB_T` · `R_VB_B` · `C_VB` · `C_VP` · `R_FAULT_PU` |
| Monitor, I/O and AUX control | 9 | `U_BAT_MON` · `C_BATMON` · `R_DONE_PU` · `R_CHOP_LEDPU` · `Q_PCOFF` · `R_PCOFF_S` · `R_PCOFF_PD` · `R_PDN_PRI_SCL_PU` · `R_PDN_PRI_SDA_PU` |
| Buck bypass and bootstrap | 2 | `C_B5_VCC` · `C_B5_BST` |

U_BAT_MON moved from (71.25, 74.50) to (78.98, 87.18) mm. Its fan-out joins pins 2 and 6 to +5V_PRI and takes ground to the planes before routing. Pin 8 is VBAT_PROT in the frozen netlist and uses a top-layer stub to its sense tap. The five original monitor opens are absent after the trial. The three short repairs are the VBAT_RAW top stub at U_IDEAL_DIODE, the drop at U_PDN_INA238 pin 7 and CHOP_N along the west corridor.

The fuse-to-link approach reserves F.Cu, In3.Cu and B.Cu. The clip approach is 8.4 mm tall before clearances. The three layers give 21.0 mm of 2 oz-equivalent copper before pad clearances and turn losses. The filled board has 13.8 mm at the limiting section. Q_PCOFF moved west of the protected area and the two I²C pull-ups moved out of the pour.

Removing displaced branches opened existing connections at the new footprints. After scripted fan-out there were 72 opens. The single restricted run left 24. The final trial after manual tracks has 14 unconnected items and six other DRC errors. Parity is zero. The 40 warnings comprise 35 silkscreen warnings and five dangling tracks.

Five errors are copper-to-edge distances from 0.315 to 0.350 mm against a 0.500 mm project setting loaded from the router's saved board. The baseline project uses 0.300 mm and the original netclass assignments. The sixth error is one In2 thermal spoke at the master-switch shield against two required. The restricted router now retains the input project settings, and the shield fix applies to both shield pads. These fixes were made after the one routing run.

### Remaining connections on the closing trial

| Net | Connection | Cause |
|---|---|---|
| +5V_PRI | F.Cu branch at (80.85, 91.85) to TP_5V_PRI.1 | The top-layer supply detour cleared the expander's DONE sense lead and left the test point branch isolated |
| BUCK5_VCC | U_BUCK_5V.6 to C_B5_VCC.1 | The bootstrap switch-node trace crosses the top-layer approach to the capacitor |
| CHOP_LED_SINK | R_CHOP_LEDPU.2 to Q_LED_CHOP.3 | The west exit reaches the battery-entry boundary, and the eastbound run lacks clearance through the comparator via rows |
| FAULT_N | Main fault run to D_CLR.1 | VBAT_PROT and the arm timing branch obstruct the diode escape |
| MID_SNS | R_MID_B.1 to the In2 midpoint run | The 5 V stubs and their drops enclose the resistor's south escape |
| MODE14 | Q_OV_14S.2 to U_CMP_C.7 | The SC-70 pad row and ground via at (47.05, 98.25) obstruct the overvoltage-switch escape |
| MODE14 | Q_OV_14S.2 to the branch at (53.55, 107.20) | The overvoltage-switch escape and the southbound track channel are blocked |
| MODE14 | Q_OV_14S.2 to Q_UV_14S.1 | The overvoltage-switch escape must reach the separate UV-switch island |
| PWR_GND | C_B5_VCC.2 to the ground plane | The top-layer island is 3.31 mm². The buck switch and DONE fan-out occupy the neighboring landing space |
| PWR_GND | Q_PCOFF.2 to the ground plane | The top-layer island is 1.44 mm². The precharge gate and I²C escape occupy its landing space |
| REF25 | U_CMP_B.6 to U_CMP_A.6 | The inboard DONE fan-out and outboard WIN pull-up bound the U_CMP_B exit |
| VBUS_MOTOR | R_CB_T1.1 to the VBUS divider feed | The chopper divider faces the south ground drops and has no local VBUS via landing |
| VPROT_DIV | C_VP.1 to the In2 divider run | The VBAT_PROT feed crosses the capacitor's top-layer exit |
| VW_LO | R_VW_B.1 to the In2 midpoint window | The master-enable pull-down and ground drops obstruct the resistor's escape |

### Placement rules

The trial has zero courtyard overlaps. The two failures predate the trial. The battery pad edges are 31.00 mm apart, and the maximum separation within one TVS footprint's copper is 9.74 mm. Even the best orientation leaves a sum of at least 21.26 mm for the two TVS-to-post gaps, against 20.00 mm allowed.

| Rule | Measured result | Result |
|---|---|---|
| battery posts 45.0 mm apart | 45.0 | Pass |
| P_BAT_PLUS: no part within 14.5 mm of centre (7.5 mm around pad) | None | Pass |
| P_BAT_PLUS: pad and standoff (7.5 mm) outside heatsink area | 8.4 | Pass |
| P_BAT_MINUS: no part within 14.5 mm of centre (7.5 mm around pad) | None | Pass |
| P_BAT_MINUS: pad and standoff (7.5 mm) outside heatsink area | 7.0 | Pass |
| P_OUT_PLUS: no part within 7.5 mm of centre | None | Pass |
| P_OUT_PLUS: parts within 14.5 mm of centre (info) | LED_VBUS, H_MOUNT_2, H_MOUNT_7, TP_VBUS_MOTOR | Pass |
| P_OUT_MINUS: no part within 7.5 mm of centre | None | Pass |
| P_OUT_MINUS: parts within 14.5 mm of centre (info) | R_PCH_1, H_MOUNT_7, H_MOUNT_8, Q_PCH | Pass |
| P_OUT_MINUS_2: no part within 7.5 mm of centre | None | Pass |
| P_OUT_MINUS_2: parts within 14.5 mm of centre (info) | R_PCH_3, R_PCH_1, J_CAN5V_OUT, R_PCH_2, R_PCH_4, H_MOUNT_8 | Pass |
| link pads vector PLUS->MINUS (0,+23) | 0.0, 23.0 | Pass |
| link pads vector MINUS->MINUS_2 (0,+23) | 0.0, 23.0 | Pass |
| D_TVS_IN_1 to P_BAT_PLUS pad (<=10 mm) | 9.96 | Pass |
| D_TVS_IN_1 to P_BAT_MINUS pad (<=10 mm) | 11.95 | **Fail** |
| D_TVS_IN_2 to P_BAT_PLUS pad (<=10 mm) | 9.96 | Pass |
| D_TVS_IN_2 to P_BAT_MINUS pad (<=10 mm) | 11.95 | **Fail** |
| Q_ID_1 inside heatsink area | Geometric check | Pass |
| Q_ID_2 inside heatsink area | Geometric check | Pass |
| R_SHUNT inside heatsink area | Geometric check | Pass |
| Q_HS_1 inside heatsink area | Geometric check | Pass |
| Q_HS_2 inside heatsink area | Geometric check | Pass |
| Q_CHOP inside heatsink area | Geometric check | Pass |
| no through-hole pins in heatsink area | None | Pass |
| heatsink holes 50.8 x 48.3 | [29.6, 80.4], [28.35, 76.65] | Pass |
| C_HS_TMR within 15 mm of U_HOTSWAP pin 9 | 6.78 | Pass |
| C_HS_TMR >= 10 mm from plugs, clips, holes, posts | [18.07, 'H_HEATSINK_M3_3'], [29.38, 'H_HEATSINK_M3_4'], [34.73, 'P_BAT_MINUS'] | Pass |
| C_HS_TMR >= 10 mm from board edge | 46.51 | Pass |
| R_HS_TMR beside C_HS_TMR (<=4 mm) | 3.32 | Pass |
| XF_AUX_1/XF_AUX_2 13.5 mm apart | 13.5 | Pass |
| F_AUX centred | Geometric check | Pass |
| XF_BRAKE_1/XF_BRAKE_2 13.5 mm apart | 13.5 | Pass |
| F_BRAKE centred | Geometric check | Pass |
| LED_FUSE_BRAKE within 10 mm of F_BRAKE | 9.91 | Pass |
| precision cluster span (info) | 12.5 | Pass |
| Q_V5_KILL near LM2903B (<=15 mm) | 5.37 | Pass |
| Q_V5_OK near LM2903B (<=15 mm) | 4.67 | Pass |
| TMP1075 away from LM2903B (>=10 mm) | 44.33 | Pass |
| Q_DONE_SNS beside U_PDN_IO_EXP (<=8 mm) | 5.12 | Pass |
| R_DONE_T beside U_PDN_IO_EXP (<=8 mm) | 7.84 | Pass |
| R_DONE_PU beside U_PDN_IO_EXP (<=8 mm) | 3.95 | Pass |
| J_BRAKE_DUMP at W edge (<=3 mm) | 0.51 | Pass |
| J_LINK at E edge (<=3 mm) | 0.31 | Pass |
| J_BAT_MID at S edge (<=3 mm) | 0.11 | Pass |
| J_ESTOP_SCREW at S edge (<=3 mm) | 0.11 | Pass |
| J_MASTER_PWR_SCREW at S edge (<=3 mm) | 0.11 | Pass |
| SW_ONBOARD_ARM at S edge (<=3 mm) | 0.11 | Pass |
| SW_ONBOARD_MASTER_PWR at S edge (<=3 mm) | 0.11 | Pass |
| LED_MASTER at S edge (<=3 mm) | 0.28 | Pass |
| LED_5V at S edge (<=3 mm) | 0.08 | Pass |
| J_CAN5V_OUT at E edge (<=3 mm) | 0.56 | Pass |
| J_BRAKE_DUMP: screw within 40 mm | 15.5 | Pass |
| J_LINK: screw within 40 mm | 35.3 | Pass |
| J_BAT_MID: screw within 40 mm | 9.5 | Pass |
| J_ESTOP_SCREW: screw within 40 mm | 18.5 | Pass |
| J_MASTER_PWR_SCREW: screw within 40 mm | 21.0 | Pass |
| J_CAN5V_OUT: screw within 40 mm | 22.6 | Pass |

### Copper width and thermal comparison

Outer copper counts at full width and inner copper at half width. The table lists the narrowest cross-section in equivalent millimetres of 2 oz copper. The 60 A rise excludes transistor heat and uses the same 45 °C ambient conditions as the baseline.

| Path | Required width | Baseline width | Trial width | Baseline rise (K) | Trial rise (K) |
|---|---:|---:|---:|---:|---:|
| VBAT_RAW posts to Q_ID sources | 28.0 | 48.4 | 30.4 | 5.1 | 5.87 |
| VBAT_PROT Q_ID tabs to shunt | 28.0 | 37.0 | 37.0 | 6.8 | 6.93 |
| HS_DRAIN_NODE shunt to Q_HS tabs | 28.0 | 38.9 | 38.9 | 5.7 | 6.04 |
| VBUS_MOTOR Q_HS sources to P_OUT_PLUS | 28.0 | 34.1 | 34.1 | 10.2 | 10.24 |
| PWR_GND motor return to P_BAT_MINUS | 28.0 | 41.4 | 40.8 | 10.2 | 10.24 |
| Brake feed / fuse / drain | 9.4 | 10.5 / 16.1 / 11.9 | 10.5 / 16.1 / 11.9 | | |
| VBAT_PROT shunt to XF_AUX_1 | 10.7 | 7.5 | 10.8 | | |
| VBAT_AUX XF_AUX_2 to J_LINK | 10.7 | 4.0 | 13.8 | | |
| VBAT_PROT shunt to R_PCH | 8.3 | 7.5 | 10.8 | | |
| PCH_DRAIN Q_PCH to R_PCH | 8.3 | 10.8 | 10.8 | | |

The trial's VBAT_RAW and ground losses were 0.794 W and 2.203 W, up from 0.69 W and 2.18 W. The peak rise with transistor heat was 38.57 K against 38.6 K on the baseline. The trial met the 20 K copper-rise limit but regressed on main-path width and loss. The measured trial widths came from the console because the first JSON export could not serialize a NumPy Boolean. The export now writes a native Boolean.

## Restored-board heat (`post.py` board model, 45 °C ambient, h = 10 W/m²K, heatsink 1.8 K/W)

**Model inputs and method:**
- The transistor heat uses the budget values:
  - 3.9 W per FET at 60 A, from 30 A × 1.3 share and 2.55 mΩ hot.
  - 10.8 W per FET at 100 A.
- The rise for each section is the maximum and mean of the model temperature over that net's zone copper.
- Copper and transistor heat are separated by a second solve without the FET sources. The model is linear, so the difference is the transistor and heatsink part.

**60 A acceptance (copper rise of 20 K or less in each main section): PASS.** The table is from the bulk-route copper. On the restored baseline the copper-only maximum / mean are: VBAT_RAW 5.1/4.5, VBAT_PROT 6.8/4.4, HS_DRAIN 5.7/4.5, VBUS 10.2/8.6, PWR_GND 10.2/5.9 K. The peak with FET heat is 38.6 K. Losses: 0.69, 0.10, 0.09, 1.42 and 2.18 W.

| Section | Copper loss | Copper-only rise, max / mean | With FET heat, max | 100 A copper loss | 100 A steady copper rise (bound) |
|---|---|---|---|---|---|
| VBAT_RAW | 0.63 W | 4.6 / 4.1 K | 34.7 K | 1.75 W | 12.8 K |
| VBAT_PROT | 0.10 W | 6.6 / 4.3 K | 38.1 K | 0.29 W | 18.4 K |
| HS_DRAIN_NODE | 0.09 W | 5.5 / 4.2 K | 36.5 K | 0.24 W | 15.2 K |
| VBUS_MOTOR | 1.40 W | 9.9 / 8.3 K | 31.3 K | 3.88 W | 27.5 K |
| PWR_GND | 2.02 W | 9.9 / 5.6 K | 33.6 K | 5.61 W | 27.5 K |

- **Whole-board numbers at 60 A:**
  - Copper peak 10.5 K, at (99, 9) on the VBUS N strip.
  - Peak with the FETs 38.1 K, at (53, 71.5) on the Q_ID row. Of that, 28 K is the heatsink: 15.6 W × 1.8 K/W.
  - Series drop 71 mV at 60 A and 119 mV at 100 A.
- **For judging 1 oz outer copper later.** The 60 A loss is split as outer / inner / vias below. On 1 oz outer, the outer share roughly doubles; the copper weight was not changed.

  | Section | Outer | Inner | Vias |
  |---|---|---|---|
  | VBAT_RAW | 0.30 W | 0.30 W | 0.03 W |
  | VBAT_PROT | 0.06 W | 0.02 W | 0.02 W |
  | HS_DRAIN | 0.05 W | 0.02 W | 0.02 W |
  | VBUS | 1.02 W | 0.30 W | 0.08 W |
  | PWR_GND | 0.37 W | 1.62 W | 0.03 W |

- **Via currents.** At 60 A the maximum is 2.0 A (VBAT_RAW), 4.0 A (VBUS) and 3.7 A (GND); 9 vias exceed the 2 A planning value. At 100 A the maximum is 6.6 A on VBUS and 6.1 A on GND; 42 vias are over 2 A. The heavy vias are field-edge vias at the V band and the return.

**FET current share** (`post.py` equal-split run; only the terminal voltages differ):
- **Q_ID sources:** 10.51 vs 11.94 mV at 30 A each. That is 0.048 mΩ of copper difference against 2.55 mΩ per hot FET, which gives 50.5 / 49.5 %. Q_ID_1 (W, nearer the battery) carries more.
- **Q_HS tabs:** 1.73 vs 1.46 mV, which gives 50.1 / 49.9 %.
- **Dissipation per FET at the measured share:** about 2.3 W at 60 A and 6.4 W at 100 A (30² and 50² × 2.55 mΩ). The budget of 3.9 W and 10.8 W (1.3 share) is what the model used.

**100 A for 10 s, then recovery.** Arithmetic only, no transient solver.
- Heat capacity of each section: zone copper volume × 3.45 J/cm³K, plus half the FR4 (1.32 mm × 2.0 J/cm³K) under its footprint. No heatsink credit is taken for the copper sections.
  - VBAT_RAW 3.2 J/K, VBAT_PROT 3.4, HS_DRAIN 0.9, VBUS 5.0, PWR_GND 21.2.
- Adiabatic rise = P(100 A) × 10 s / C, added to the 60 A steady maximum. The result is checked against the steady 100 A bound.

  | Section | Adiabatic rise | Burst peak |
  |---|---|---|
  | VBAT_RAW | 5.5 K | 10.1 K |
  | VBAT_PROT | 0.8 K | 7.4 K |
  | HS_DRAIN | 2.7 K | 8.2 K |
  | VBUS | 7.8 K | 17.7 K |
  | PWR_GND | 2.6 K | 12.5 K |

  All are under 20 K. The section averages understate the local rise at a neck; the local maximum cannot exceed the steady 100 A bound in the table above (27.5 K on VBUS and GND). That bound would apply only if 100 A lasted many time constants.
- **Transistors and heatsink.** Assumptions:
  - The heatsink is about 60 g of aluminium (54 J/K); the board under it adds 13 J/K. Total about 67 J/K.
  - 2.0 K/W per FET from tab to heatsink (placement_notes guess) and 0.4 K/W junction to case.
- **Transistor temperatures:**
  - Heatsink adiabatic rise: 43.2 W × 10 s / 67 J/K = 6.4 K.
  - Junction steady at 60 A: 45 + 38.1 + 3.9 × 2.4 = 92 °C.
  - Burst junction peak: 45 + 38.1 + 6.4 + 10.8 × 2.4 = 115 °C (175 °C maximum).
- **Recovery.**
  - Board: about 50 J/K against about 0.86 W/K (both faces at h = 10 W/m²K, plus the heatsink path), so the time constant is about 1 min.
  - VBAT_RAW local: C × R_th ≈ 3.2 J/K × 6.5 K/W ≈ 21 s.
  - Back to within 5 % of the 60 A level in about 3 min. The heatsink has the same order of time constant: 67 J/K × 1.8 K/W ≈ 2 min.

**Result.** Neither the 60 A model nor the 100 A, 10 s check fails, so no bars or bare-copper strips were added (cancelled under D79).

## Owner items

1. The frozen circuit check still assumes three transistors per stage. It reports two J1 failures and stops at C4 with `KeyError: 'Q_ID_3'`.
2. The 10 mm TVS placement rule is geometrically incompatible with the fixed pad gap and the frozen SMC footprint. The measured gaps to the negative post are 11.95 mm.
3. The accepted baseline needs 6.7 mm more 2 oz-equivalent VBAT_AUX copper and 3.2 mm more in the protected fuse feed. The trial shows that the fuse corridor and a monitor outside the protected pour can meet both branch-width targets. Main-path copper needs to retain its baseline cross-section.
4. The FET tabs and shunt current pads use vias inside the pads, which require filled, plated-over vias.
5. The heatsink's 1.8 K/W target at 45 °C ambient and the working via-current limits still need bench confirmation.
