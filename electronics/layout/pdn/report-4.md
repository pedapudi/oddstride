# PDN layout review 4 — 2026-12-05

KiCad reports **0 errors, 0 opens, 0 parity issues** and 20 warnings. Placement passes 65 of 74 rules with zero overlaps. `pdn/verify.py` logged 358 passes, 47 open items and one failure. The logic circuit has four populated CAN transceivers against five expected.

| Finding | Change | Measured result or remaining work |
|---|---|---|
| 1. Unplated mounting holes | Added all-layer keep-outs and relocated H_MOUNT_2/7/8. | Six clear 4.609 mm. H_MOUNT_4/5 stay at 1.90 mm. Their clearances intersect south signal lanes and the R_RON, R_PDN_PRI_SDA_PU and Q_UV_14S lands. |
| 2. Heatsink screws | Cut all-layer copper clearance, specified insulating washers at M3_1/4 and reduced the M3_1 PE land to Ø6.0 mm. | Live-copper radius 4.509 mm at M3_2/3. The insulated stack gives 1.029 mm clearance at M3_1/4. |
| 3. Protected bulk capacitor | Added two 7 mm stitched inner pours to the existing capacitor behind the AUX clips. | Q_ID tabs → VBAT_PROT → C_PROT_BULK → ground planes → P_BAT_MINUS. Modeled copper loop is 4.85 mΩ at 100 °C, excluding capacitor ESR. |
| 4. Shunt | Recessed the symmetric Kelvin tabs into the two current lands and retained the sense branches. | Tabs span 1.60–2.30 mm from centre, within the 2.35 mm minimum terminal half-width. The manufacturer's 11 mm pad span and 2.7 mm axial land length are retained. [Yezhan ASR datasheet, p. 2](https://atta.szlcsc.com/upload/public/pdf/source/20231030/E912096EFF708041568A0F74B4C79E56.pdf#page=2) |
| 5. Temperature sensor | Moved TMP1075 beside Q_HS_1. | Courtyards are 2.16 mm apart. Pin 4 joins F.Cu ground directly beside six stitches to the planes. |
| 6. Timer heat | Timer pair remains in place. | U_HOTSWAP.9 is 24.0 mm from the nearest heatsink boundary. The 15 mm limit requires relocating the controller to get both parts outside. |
| 7. Output lug space | Restored the 14.5 mm rule and moved the precharge bank, mounts, indicator and test point. | PLUS and MINUS pass. GH4 remains 7.74 mm from MINUS_2 centre. The fixed J_LINK footprint blocks the southward shift needed at the east edge. |
| 8. Silkscreen | Moved the warning, separated terminal labels, labelled both LEDs and added the controller outline and pin 1 dot. | No DRC findings on the requested markings. |
| 9. Via current | Added parallel stitches at the VBUS band and bulk return. | VBUS/GND peaks are 2.22/2.89 A at 60 A and 3.70/4.82 A at 100 A by linear scaling. |
| 10. Owner rulings | U_BAT_MON pitch and precharge pulse rating remain owner items. | The two existing TVS gaps to battery minus remain 11.95 mm against 10 mm. |

All 15 width checks pass. RAW, PROT, HS_DRAIN, VBUS and ground measure 43.2, 37.2, 38.9, 34.0 and 30.0 mm in 2 oz-equivalent width. Their 60 A copper rises are 5.86, 11.30, 6.62, 13.28 and 13.28 K. VBAT_AUX measures 13.8 mm equivalent.

## D81

Removed U_CAN5V_SW, J_CAN5V_OUT, R_CAN5_SET, C_CAN5 and C_CAN5_IN, along with 40 track segments, two vias and the connector markings. All other footprints kept their positions. U_BUCK_5V still supplies the local logic, monitors, TMP1075, I/O expander, indicators and resistor-fed link.

P29 records the motor-core star ground. Logic and computer power returns reach PWR_GND through pdn2's J_LINK pins 4, 7, 11, 12 and 15.

KiCad DRC under the committed rules reports 0 errors, 0 opens, 0 parity issues and 20 warnings. All 15 measured widths match review 4. Placement passes 62 of 70 rules, including all three output lugs. The nearest courtyard to P_OUT_MINUS_2 is H_MOUNT_8 at 15.94 mm, against 14.50 mm required.

`verify.py` finds one fitted transceiver on each of the four motor buses and one on the internal bus. Its remaining failure is the logic table's legacy J_CAN5V_IN and associated isolated supply nets.

## PI/SI fixes

The D81 circuit and routed board are the comparison baseline. All numerical temperatures and current densities below are model results. The [breakout report](../breakout6/report-pisi.md) covers the outlet board.

| Finding | Change and result |
|---|---|
| 1. Brake commutation | The diode already returned dump-resistor current on the load side of F_BRAKE. Two 4.7 µF, 100 V X7R capacitors now supply the switching transient from the same side of the fuse. The routed loop shrank from 163 mm through the fuse to 80 mm locally. Its projected inductance is 25.8–27.1 nH, above the 20 nH target. With a 59.8 V rail, 1.3 V diode drop and 27.3 A current step, the 27.1 nH estimate gives 70.7 V at 77 ns or 98.1 V at 20 ns against the 100 V MOSFET rating. Package and lead inductance and actual switching speed remain unverified. The snubber went from 0.1 to 2 W. The fuse stayed in place and the chopper rate stayed unchanged. |
| 2. Overload timer | C_HS_TMR and R_HS_TMR remain over hot copper. The review predicts 84.2 °C at 60 A and 45 °C ambient against the capacitor’s 85 °C rating. The nearest point outside the heatsink is 24 mm from pin 9 and the placement rule allows 15 mm. A higher-temperature capacitor bank and its 1.5–7 s trip range remain open. |
| 3. Bulk ripple | C_PROT_BULK remains in its previous position. The modeled loop resistance fell from 4.85 to 4.12 mΩ (2.32 mΩ positive and 1.80 mΩ return). The worst-duty ripple is 27.3 A × √(0.5 × 0.5) = 13.65 A RMS. Three motor-rail polymers see 4.55 A each if they share equally with the switch open. Six would see 2.28 A each against the 2.45 A rating at 10–100 kHz and 105 °C. The existing bank lacks room for three additional radial cans. Polymer ripple remains above the rating in this model. |
| 4. Q_VCHOP heat | Added 330 mm² of back copper and two tab vias. The review’s 0.80 W estimate at a 65 °C board permits 106 K/W to stay below 150 °C. The transistor’s 83.3 K/W rating uses 600 mm² of collector copper. Scaling the spreading term by the inverse square root of area estimates about 155 °C here. The thermal target remains open. [Onsemi datasheet](https://www.onsemi.com/pdf/datasheet/pzta42t1-d.pdf) |
| 5. Via crowding | Both shunt pads already had eight in-pad drills. Changed all sixteen from 0.30 to 0.40 mm and added stitches at the motor rail and ground transitions. At 60 A, the worst motor-rail and return vias fell from 2.22 and 2.89 A to 1.89 and 2.57 A. The worst via on any main rail carries 2.63 A. At 100 A, linear scaling gives 3.15, 4.29 and 4.38 A respectively. Specify plated-over via-in-pad with epoxy fill, copper caps and ENIG for the six-layer board. [JLCPCB process](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) |
| 6. Breakout pads | The outlet pins, fuse clips and bulk capacitor now join solid below F.Cu. The far-outlet model peaks at 7.32 K, down from 8.01 K. [Breakout report](../breakout6/report-pisi.md) |
| 7. Buck input | Moved C_AUX_HF from 12.6 mm to 2.51 mm from VIN and joined it to VIN and RTN on F.Cu. The 1210 input capacitor, two-via VCC path, SW path and FB corridor still need a grouped placement change. [LM5017 layout guidance](https://www.ti.com/lit/ds/symlink/lm5017.pdf) |
| 8. Kelvin and gate | Removed 47.2 mm of redundant gate copper under the sense wiring. The Kelvin traces still use different inner layers, and the INA input filter remains in its previous position. |
| 9. Ground star | The five J_LINK ground pins measure 43.58–43.66 mV above P_BAT_MINUS at 60 A, up from 42.16–42.24 mV in the same model. The tested slot raised the offset or disconnected the quiet ground. An inner return crossed the dense VBAT_RAW via field and remained open. The dedicated star return remains unresolved. |
| 10. Reference | Changed the output bypass from 1 to 4.7 µF and added 1 Ω in series. Moved 25 mm of CHOP_N from B.Cu to In1.Cu, away from CHOP_DRV_OUT. Input bypass remains 100 nF, below TI’s 1 µF recommendation. [REF5050 datasheet](https://www.ti.com/lit/ds/symlink/ref5020.pdf) |
| 11. Standby | R_MSTR went from 33 to 39 kΩ. The modeled 28 V enable margin is 8.44 V at resistor tolerance against 8.0 V required. The proposed 100 and 220 kΩ values give 4.14 and 2.09 V. Estimated off drain at 36/58.8 V went from 3.54/6.03 to 3.44/5.82 mA (127/355 to 124/342 mW). Armed idle went from 0.850/2.080 to 0.847/2.068 W. The E-stop feed and bleeders remain. Changing the bleeders from 6.8 kΩ each to 22–33 kΩ would lengthen passive discharge by 3.2–4.9×, and the acceptable discharge interval is unspecified. |

| Changed part | Stock in JLCPCB’s overseas catalog on 2026-12-05 |
|---|---|
| Two brake ceramics | C381466, Extended, 28,607. No stocked Basic 4.7 µF, 100 V X7R part was found. [Catalog](https://jlcpcb.com/partdetail/C381466) |
| 10 Ω pulse snubber resistor | C5123625, Extended, 47,181. No Basic 10 Ω 1 W or higher pulse-duty part was found. [Catalog](https://jlcpcb.com/partdetail/C5123625) |
| REF5050 output capacitor | C19666, Basic, 3,572,223. [Catalog](https://jlcpcb.com/partdetail/C19666) |
| REF5050 ESR resistor | C22936, Basic, 309,018. [Catalog](https://jlcpcb.com/partdetail/C22936) |
| Master feed resistor | C23153, Basic, 603,340. [Catalog](https://jlcpcb.com/partdetail/C23153) |

Both boards have zero DRC errors, unconnected items and schematic parity differences under the existing project and rule files. The core has 21 warnings and the breakout has six. Core verify.py reports 355 passes and 47 existing bench items. Core placement passes 62 of 70 rules. The timer accounts for four failures. Each input TVS is 11.95 mm from the ground post against 10.00 mm allowed, and H_MOUNT_4/5 have 1.90 mm copper clearance against 4.60 mm required.

| 60 A main section | Width before → after, mm equivalent | Copper rise before → after, K |
|---|---:|---:|
| VBAT_RAW | 43.2 → 38.8 | 5.86 → 6.24 |
| VBAT_PROT | 37.2 → 37.2 | 11.30 → 11.19 |
| HS_DRAIN_NODE | 38.9 → 39.1 | 6.62 → 6.58 |
| VBUS_MOTOR | 34.0 → 34.0 | 13.28 → 13.13 |
| PWR_GND | 30.0 → 30.4 | 13.28 → 13.13 |

All fifteen width checks pass. BRAKE_POS measures 10.2 mm equivalent against 9.4 mm required, down from 12.8 mm. VBAT_AUX remains at 13.8 mm against 10.7 mm. The board-wide peak is 13.15 K from copper loss alone, or 39.33 K including the model’s FET heat sources. D79 applies the 20 K limit to copper heating.

## Soft on/off

### Motor-rail start

D77 fits two 220 µF breakout capacitors in addition to the three on the core motor rail. At +20% that is 1.32 mF of board bulk. Allow another 4.00 mF for twelve motors, or 333 µF each, and 0.48 A total standby. **BENCH** Measure capacitance and standby current with all twelve actuators fitted. The fitted resistor precharge reaches the existing ready threshold in at most 84.2 ms in the model, with a timer range of 100.44–217 ms. The four 10 Ω resistors reach 364 W apiece for a short. Their published 50 W overload test uses a 5 s pulse and leaves the short-pulse rating open.

At 58.8 V the latest ready threshold is about 55.7 V. A fixed-current ramp needs `0.48 A + 5.32 mF × 55.7 V / 100.44 ms = 3.43 A`, or 2.95 A with zero standby load. Diagram 3 of the IPB017N10N5LF datasheet gives a DC limit of about 3.5 A at 59 V and a 25 °C case. It has no 100–217 ms curve. Diagram 4 gives about 0.40 K/W at the longest window. Starting at a 90 °C case, limiting the junction to 150 °C gives 150 W, or 2.55 A at 58.8 V. This ceiling uses the full junction allowance and omits local die heating. The required 3.43 A yields about 202 W, 171 °C and a current margin of 0.74×. At 2.55 A the normal charge would take 143 ms. The bank and ready comparator therefore stay. [Infineon SOA and thermal curves, p. 6](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipb017n10n5lf-datasheet-en.pdf#page=6)

### Motor and computer shutdown

The fitted master switch breaks SYS_PWR_EN, which enables the hot-swap, 5 V monitor supply and AUX_EN. P15 still describes that behavior. VBAT_AUX is fused and stays live at a connected J_LINK while the battery is attached. Pulling the link removes its I²C and battery contacts and opens the wired arm loop. The supervisor cannot be signalled over the removed cable or return a confirmation on it. Coordinated unplugging requires a service request before separation, with power and telemetry connected through computer release, or an independent supply and signalling path.

For the attached-link hardware design, sense the raw master contact separately on spare expander P6. During a normal off request, a held enable would keep LM5017 and AUX_EN alive. The motor timeout must start at the request and pull FAULT_N low after 0.50 s even if the supervisor stops. Only an already-armed motor rail may remain on during that interval. The hardware must also honor the earlier P0 confirmation and retain the E-stop and fault clamps. A second hardware timeout must drop the held enable after 30 s. Existing P4 may drop AUX_EN earlier once DONE falls. The timed holds and P6 input are pending.

With the master on and the link attached, the simulated supervisor-initiated stop holds AUX_EN at 9.09 V when P4 requests cutoff while the motors are still enabled. When the supervisor asserts P0, DONE falls below 8 mV and the waiting P4 request pulls AUX_EN below 1 mV.

| Turn-off case | Fitted hard-off peak at VBAT_PROT | Peak at the same opening current with coordinated shutdown |
|---|---:|---:|
| 60 A | 60.85 V, 2.05 V above the pack | 60.85 V if a fault or timeout forces opening at 60 A |
| 0 A | 58.80 V, no lead-induced rise | 58.80 V after a successful zero-current confirmation |

The P08 energy model uses a 58.8 V pack, 1.5 µH of battery lead inductance, 185.4 µF effective input capacitance and 30 mΩ bulk ESR. It gives `sqrt(Vpack² + L × I² / C) + I × ESR`. The protected-input transient excludes the motor-side switching waveform. A successful coordinated shutdown moves the operating point from the 60 A row to the 0 A row. The fault envelope still sizes the input TVS and bulk for pack and load disconnects, the snubbers for hard switch interruption and brake commutation, and the chopper and motor bulk for regen. The fuses and independent overcurrent trip still protect shorts.

### Pre-arm checks and service

R_SOFT_DISARM_PU defaults P0 to inhibit at TCA9534 power-on reset. The existing Q_SOFT_DISARM pulls FAULT_N low and the circuit inhibits WIN and DONE. WIN and DONE stayed below 8 mV in the reset model, even with the rail already live. For a granted arm with the precharge path open, WIN fell below 10 mV by 250 ms and DONE stayed below 8 mV. The hardware preserves the E-stop and fault trip. A CPU-only reset with the expander still powered leaves its last port state until it is written again. [TCA9534 power-on reset](https://www.ti.com/lit/ds/symlink/tca9534.pdf)

The supervisor must start with P0 high, check fresh INA237 battery and INA228 motor-rail and shunt readings, and require the motor rail below 2 V and shunt current within ±0.10 A before permitting arm. The two 6.8 kΩ bleeders alone take about 61 s to pull a 5.32 mF rail from 58.8 V to 2 V. Report a rising rail during disarm or one that stays high after the discharge interval. Bus voltage detects either shorted switch path at no load. Only the main path runs through the shunt. If the transistor path remains short, isolate the pack.

After power-up or a failed attempt, leave the arm switch released for 20 s with 5 V valid to recharge C_WIN. Write P0 low to the expander's output register before setting its direction to output. Start the 250 ms precharge observation when P3 releases on a valid physical arm attempt. A low P3 means an inhibit or a fault. If the rail fails to rise and P2 still reads disarmed at 250 ms, assert P0 and report a precharge failure. A fresh rail-voltage reading and P2 armed together allow actuation. Supervisor firmware and fault injection on the assembled robot remain pending. [Board sequence and fault messages](../../POWER-SEQUENCE.md#failure-detection-and-repair)

Disconnect the packs and verify VBAT_PROT and VBUS_MOTOR are discharged before removing the heatsink and its insulating pad. Use an ESD-safe holder, controlled underside preheat and thermocouples at the joints and nearby heat-sensitive components. Establish the profile against the alloy and assembly ratings on a spare board. Use a top hot-air nozzle to reflow the D2PAK-7 tab and leads on Q_PCH or the hidden TOLL drain and source joints on Q_ID_1/2, Q_HS_1/2 and Q_CHOP. Lift with a vacuum pickup after full reflow. Inspect or X-ray the hidden joints after replacement, restore the heatsink insulation, check isolation from the live pads, and use a current-limited first power-up. [Infineon D2PAK rework](https://www.infineon.com/assets/row/public/documents/packages/infineon-board-assembly-recommendations-to-package-v04-00-en.pdf#page=28) · [Infineon TOLL rework](https://www.infineon.com/assets/row/public/documents/24/42/infineon-applicationnote-optimos-in-toll-package-an-en.pdf#page=19)

### Board checks

The existing 10 kΩ resistor was reused in place. LCSC C25804 is Basic and JLCPCB's public catalog reported 50,005,438 in overseas stock on 2026-12-05. [JLCPCB catalog](https://jlcpcb.com/partdetail/C25804)

KiCad parity DRC reports 0 errors, 0 unconnected items and 0 parity differences, with 21 warnings. Placement passes 62 of 70 rules, with the eight PI/SI failures above. All 15 width checks pass, with 30.4 mm the minimum 60 A cut and 13.8 mm for VBAT_AUX. The 60 A section rises to two decimal places and the 13.15 K copper-only board peak match the PI/SI results. Verify passes 356 checks with 49 open items, and SPICE passes 286 checks.

## PI/SI round 2

The comparison board is the routed D85 pre-arm interlock revision. Temperatures, currents and transients below are modeled.

| Finding | Before and after |
|---|---|
| 1. Brake turn-off | The highest modeled chopper rate fell from 45.3 to 34.3 kHz. At both rates, a 27.1 nH loop, 20 ns fall, 2.09 Ω dump resistor, 60.15 V rail and 1.3 V diode drop give about 100.5 V at the FET. The 80 V target requires at most 12.9 nH at 20 ns, or at least 42 ns at 27.1 nH. The 33 Ω gate-resistor trial gave 79.4 V at 57.8 ns with a 36 nH budget. It raised modeled FET switching loss to 18.4 W and exceeded the gate resistor's derated power. The fitted resistor is 10 Ω. The fuse stays upstream of the local bypass. **Open.** |
| 2. Overload timer | At 60 A and 45 °C air, capacitor/resistor sites went from 78.6/76.4 °C to 78.7/76.4 °C. The nearest cooler site checked within 15 mm of pin 9 was 65.4 °C before braking and remained within the heatsink outline. A 125 °C parallel X7R candidate lacked a hot leakage and capacitance bound for the 1.5–7 s trip requirement. **Open.** |
| 3. Bulk ripple | Three motor-rail capacitors still share about 13.65 A RMS after main-switch opening. At equal sharing, 4.55 A each exceeds the 2.45 A rating. Six would give 2.28 A each before spread in impedance and layout. Three extra 220 µF cans add up to 0.79 mF to the precharge load. The protected capacitor remains at the far end of the board, with 4.12 → about 4.14 mΩ round-trip copper. The vacant area beside the shunt is under the heatsink, where the through-hole solder joints would interfere. The larger motor-rail bank needs space for three additional 12.5 mm cans and a validated precharge limit. **Open.** |
| 4. Chopper supply junction | Higher hysteresis and a 10 kΩ pull-up reduce modeled peak pass-transistor dissipation from 0.69 to 0.53 W. The connected bottom spreader grows from 326 to 582 mm². With 60 A main-path heating and an additional 8.6 W at Q_CHOP, the transistor site reaches 81.8 °C at 45 °C ambient. Scaling the datasheet's 83.3 K/W at 600 mm² by the square root of the area ratio gives 84.6 K/W and an estimated 126.7 °C junction. **BENCH** The 130 °C target allows 0.57 W with these assumptions, equivalent to about 255 nC of gate charge at peak rate. The datasheet specifies a gate-charge maximum at 10 V and the model uses 230 nC at 14.3 V. [Supply transistor](https://www.onsemi.com/pdf/datasheet/pzta42t1-d.pdf#page=1) · [Brake MOSFET](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt015n10n5-datasheet-en.pdf#page=4) |
| 5. LM5017 | Bulk input pad spacing to VIN fell from 10.24 to 2.57 mm. The HF input capacitor is 2.51 mm away. The 5.63 mm VCC feed with two vias is now 2.00 mm with a top-layer return and zero vias. The divider moved beside FB, and the ripple-injection connection uses In2.Cu. The 21.1 mm SW route still has three vias, and the ripple injection capacitor remains remote. **Partial.** [LM5017 layout guidance](https://www.ti.com/lit/ds/symlink/lm5017.pdf) |
| 6. Kelvin sense | The shunt-to-hot-swap span moved from split layers to In1.Cu. The parallel segment runs 8.4 mm at 0.40 mm center spacing. Projected area is about 14.6 mm², down from about 110 mm². The INA filter inputs remain 8.9 and 11.2 mm from the respective INA pins against 3 mm required. The attempted move crossed the monitor's bus and supply fan-out. **Partial.** |
| 7. Ground star | J_LINK contact offsets went from 43.58–43.66 to 43.62–43.70 mV at 60 A with the load split across both return lugs. The separate return corridor remains blocked by the battery-entry via field. The offsets exceed 10 mV. **Open.** |
| 8. REF5050 input | The input bypass grew from 100 nF at 7.60 mm from VIN to 10 µF at 2.29 mm. At 15 V bias the new capacitor retains about 1.7 µF typical, or about 1.3 µF after applying capacitance and temperature allowances to the typical bias curve. TI specifies 1–10 µF nominal. The capacitor's ground via uses the same filled and capped process as the shunt vias. [TI input bypass guidance](https://www.ti.com/lit/ds/symlink/ref5020.pdf#page=21) · [Samsung bias curve](https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL21A106KAYNNNE_Char.pdf#page=1) |
| 9. Standby | Off drain remains 3.44/5.82 mA at 36/58.8 V. Armed idle remains about 0.847/2.068 W. Master-gating the loop would save about 1.20/2.45 mA in the off state. Candidate routes crossed the RAW-entry keep-out or its battery feed. The 6.8 kΩ bleeders discharge the 5.32 mF motor rail from 58.8 to 2 V in about 61 s. A 22 kΩ pair would take about 198 s, with no allowable longer interval specified. **Open.** |

| Changed part | JLCPCB overseas stock on 2026-12-05 |
|---|---|
| R_CHOP_HYS, 6.2 MΩ 1% | C2906532, Extended, 3,353. The stocked Basic catalog did not provide a 0603 part at the required value and tolerance. [Catalog](https://jlcpcb.com/partdetail/VO-0603_1_6M2/C2906532) |
| R_CHOP_PULLUP, 10 kΩ 1% | C25804, Basic, 49,999,639. [Catalog](https://jlcpcb.com/partdetail/C25804) |
| C_CHOP_REFIN, 10 µF 25 V X5R | C15850, Basic, 8,878,305. [Catalog](https://jlcpcb.com/partdetail/CL21A106KAYNNNE/C15850) |

KiCad parity DRC gives 0 errors, 0 unconnected items and 0 parity differences under the existing rules. Warnings went from 21 to 22. The additional warning is a dangling VBAT_AUX segment beside the buck input. Placement passes 62 of 70 rules. The two TVS gaps are 11.95 mm against 10 mm allowed. H_MOUNT_4 and H_MOUNT_5 have 1.90 mm copper clearance against 4.60 mm required. Four failures concern the timer parts over the main pour and inside the heatsink outline. Verify passes 357 checks with 49 open items and the circuit model passes 286 checks.

| Main section at 60 A | 2 oz-equivalent width before → after, mm | Copper rise before → after, K |
|---|---:|---:|
| VBAT_RAW | 38.8 → 38.8 | 6.24 → 6.23 |
| VBAT_PROT | 37.2 → 43.2 | 11.19 → 11.18 |
| HS_DRAIN_NODE | 39.1 → 45.6 | 6.58 → 6.55 |
| VBUS_MOTOR | 34.0 → 34.0 | 13.13 → 13.12 |
| PWR_GND | 30.4 → 30.4 | 13.13 → 13.12 |

All 15 copper widths pass. VBAT_AUX remains 13.8 mm against 10.7 mm required. The board-wide copper-only rise is 13.14 K against 13.15 K on the D85 board.

## Soft on/off round 2

### The longer ramp separates normal charge from a short

The proposed ramp replaces R_PCH_1–4 with a 40 mΩ shunt and a TPS2490 driving the existing IPB017N10N5LF. The controller regulates at 1.25 A nominal, or 1.105–1.400 A with sense tolerance. It charges its TIMER capacitor only while limiting current. A comparator discharges the arm-window capacitor and inhibits rearm if TIMER overtakes the scaled motor-rail voltage. The ready comparator still transfers the load to the main hot-swap. A failed-open branch still ends at the arm-window timeout. [TPS2490 timing and enable, pp. 11–13](https://www.ti.com/lit/ds/symlink/tps2490.pdf#page=11) · [TI's 47 kΩ connection for current-limit operation](https://www.ti.com/lit/an/slua500/slua500.pdf#page=4)

The 58.8 V model uses a 5.32 mF upper bound comprising 1.32 mF of board bulk and 4.00 mF of actuator input capacitance. **BENCH** Confirm the actuator allowance of 333 µF per motor and 0.48 A total standby during charging. The model gives 229–492 ms to the conservative 95% ready threshold, including up to 16.4 ms to build gate charge. A full charge stores `½ × 5.32 mF × (58.8 V)² = 9.20 J`. The model integrates FET power to hand-off and gives 9.16 J at zero load, 14.87 J at nominal current with standby and 16.20 J at the slow standby corner.

At the slow corner, the sense inputs can include at most 0.372 mΩ of copper beyond the shunt's tolerance budget before charge time exceeds 0.50 s. The precharge-only PCB brings separate sense connections to the shunt lands.

During a healthy start, the scaled rail rises at least 5.24 V/s and TIMER rises at most 4.74 V/s. With the rail shorted, TIMER overtakes the startup offset after 4.3–26.8 ms of current regulation. Allowing 1 ms for cutoff gives `58.8 V × 1.400 A × 27.8 ms = 2.29 J`. At a 90 °C case, 0.32 K/W at 35 ms bounds the short-pulse junction at 116.3 °C. A conservative 82.3 W rectangle and the 0.40 K/W DC limit bound the normal junction at 122.9 °C. The 25 °C SOA curve at 60 V gives about 3.4 A DC and 9 A at 10 ms. Scaling by the 90 °C case temperature leaves a 1.63 A DC screen, 1.17 times the 1.400 A peak. It bounds the full ramp and the short. **BENCH** Confirm the hot-case SOA, actual current-limit behavior with the PROG strap, turn-off time, and repeated-arm temperatures. [Infineon SOA and thermal curves, p. 6](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipb017n10n5lf-datasheet-en.pdf#page=6)

A drain–source short inside Q_PCH bypasses the controller. An empty 5.32 mF rail at 58.8 V with 85 mΩ total series resistance gives a resistive estimate of 692 A initially and 108 A²s. The 40 mΩ shunt would absorb 4.33 J. The existing voltage monitor can report the live rail while disarmed. Safe clearing of the pulse in the shunt and branch copper remains open. [Milliohm shunt listing](https://www.lcsc.com/product-detail/C49067828.html)

### The attached link supports orderly shutdown

Master-off pulls expander P6 low and inhibits a new arm. The held enable powers the comparators, 5 V regulator and AUX_EN. A rising-edge LTC6994-1 timer pulls FAULT_N low after 0.469 s nominal, with a calculated 0.445–0.492 s range. Supervisor P0 can open it sooner. A falling-edge LTC6994-1 releases the hold after 29.99 s nominal, with a 28.51–31.51 s range. After motor disarm, supervisor P4 can release AUX_EN earlier. Hardware controls both deadlines even if software stops. The wired E-stop stays immediate. Pulling J_LINK also disarms immediately and breaks the only computer feed and telemetry. The master switch is the orderly shutdown control before cable removal. [Analog Devices edge selection and delay equation](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6994-1-6994-2.pdf#page=13)

| Proposed part | LCSC | JLCPCB class | Overseas stock on 2026-12-05 |
|---|---|---|---:|
| TPS2490DGSR, 80 V current limiter with latch | [C139631](https://jlcpcb.com/partdetail/C139631) | Extended | 4,892 |
| HoCG25123R040F4, 40 mΩ shunt | [C49067828](https://jlcpcb.com/partdetail/C49067828) | Extended | 1,102 |
| CL32B106KBJNNNE, 10 µF X7R timing capacitor | [C138687](https://jlcpcb.com/partdetail/C138687) | Extended | 33,381 |
| TLV1702AIDGKR, low-offset rail-to-rail comparator | [C2870937](https://jlcpcb.com/partdetail/C2870937) | Extended | 1,152 |
| LTC6994HS6-1#TRPBF, two single-edge timers rated to 125 °C | [C690030](https://jlcpcb.com/partdetail/C690030) | Extended | 50 |
| RC0603FR-07715KL, 715 kΩ timer set resistors | [C137685](https://jlcpcb.com/partdetail/C137685) | Extended | 5,440 |
| BAS116,215, low-leakage master diode | [C68953](https://jlcpcb.com/partdetail/C68953) | Extended | 5,425 |
| MMBT3906, high-side hold transistor | [C2143](https://jlcpcb.com/partdetail/C2143) | Extended | 285,326 |
| 2N7002 | [C8545](https://jlcpcb.com/partdetail/C8545) | Basic | 5,277,283 |
| 100 nF 100 V X7R | [C28233](https://jlcpcb.com/partdetail/C28233) | Basic | 3,434,451 |
| 100 nF 50 V X7R | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | Pending |
| 10 Ω / 5.1 kΩ / 9.1 kΩ | [C22859](https://jlcpcb.com/partdetail/C22859), [C23186](https://jlcpcb.com/partdetail/C23186), [C23260](https://jlcpcb.com/partdetail/C23260) | Basic | 4,845,800 / 15,179,488 / 367,497 |
| 10 kΩ / 47 kΩ / 100 kΩ | [C25804](https://jlcpcb.com/partdetail/C25804), [C25819](https://jlcpcb.com/partdetail/C25819), [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 49,994,179 / 4,893,194 / 15,418,513 |
| 1 MΩ / 10 MΩ | [C22935](https://jlcpcb.com/partdetail/C22935), [C7250](https://jlcpcb.com/partdetail/C7250) | Basic | 4,517,153 / 638,374 |
| 33 kΩ | [C4216](https://jlcpcb.com/partdetail/C4216) | Basic | Pending |

The catalog search did not establish Basic matches for the latched 80 V limiter, 40 mΩ 1% shunt, 10 µF X7R in 1210, low-offset comparator, single-edge timing parts, low-leakage diode or the selected high-side PNP. The 50-unit timer listing leaves volume availability open.

### PCB disposition

The fitted board rechecked at zero errors, zero opens and zero parity differences under the committed rules, with 22 warnings. The precharge-only trial also passes zero errors, zero opens and zero parity differences, with 23 warnings. Placement passes 62 of 70 rules with the same eight failures as PI/SI round 2 and zero courtyard overlaps. The two precharge paths with their routed tracks included have 0.438 and 0.250 mm of 2 oz-equivalent copper against 0.157 mm required. The other 13 width checks also pass. The 60 A cuts are 38.8, 43.1, 45.6, 34.0 and 32.9 mm in the section order above. Respective copper rises are 6.22, 11.04, 6.50, 12.95 and 12.95 K. VBAT_AUX is 13.8 mm against 10.7 mm required.

The combined shutdown placement draft has 113 errors, 75 opens and zero parity differences. The raw master sense, P6, timer outputs and held enable still need routed copper. The fitted board retains its four-resistor precharge and the 364 W pulse-rating item pending qualification of the replacement. The two boards and their check results are under `tools/out/pdn/.work/soft-on-off-round2/`. Run `python3 pdn/soft_power_round2.py` from `electronics/` to reproduce the electrical and timing calculations.

## PI/SI round 3

### Brake switch and freewheel

IPT025N15NM6 replaces the 100 V brake switch in the same TOLL footprint. At a 60.15 V rail, the 2.09 Ω minimum dump resistance limits current to 28.8 A. A 20 ns edge through the 27.1 nH loop adds 39.0 V. With 1.3 V allowed for diode drop, the modeled peak is **100.45 V**, or 67.0% of the 150 V rating. A 13.32 ns edge reaches the 120 V design limit. **BENCH** Scope the assembled board at the highest regen current and verify both edges. [Infineon datasheet](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt025n15nm6-datasheet-en.pdf#page=4)

At the modeled 34.3 kHz and 58% duty, 4.75 mΩ hot on-resistance gives about 2.27 W conduction. Gate-charge overlap and output-capacitance charging add 9.06 W, for 11.34 W against the 12.5 W budget. The overlap estimate uses 62 nC, from maximum source and Miller charge less typical threshold charge. The 12.5 W budget allows about 71 nC effective overlap charge. Assigning all 88 nC of specified maximum source and Miller charge to overlap gives a 14.8 W screen. **BENCH** Measure switching energy at the worst gate and brake condition. The gate charge is 137 nC maximum at 10 V and the model allows 175 nC at 14.3 V. That takes about 6.0 mA average from the driver supply at 34.3 kHz. The 10 Ω gate resistor limits initial drive to less than 1.5 A against the driver's 4 A peak rating. At the modeled 108.2 °C site, the original resistor's derated capacity is 55 mW against 69 mW dissipated. The same-footprint 250 mW pulse-rated replacement allows 138 mW there. [Infineon gate-charge data](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt025n15nm6-datasheet-en.pdf#page=5) · [TI gate driver](https://www.ti.com/lit/ds/symlink/ucc27517.pdf) · [TE gate resistor and derating](https://docs.rs-online.com/65b2/0900766b81662da2.pdf#page=2)

The dump pulse spends its on-time at about 0.137 V across the MOSFET and below 28.8 A, or 3.93 W at continuous on-time. The datasheet permits at least 120 A with a 135 °C case and at least 500 A at 120 V for a single 1 µs pulse at 25 °C. Scaling that current by the thermal headroom to 175 °C leaves at least 133 A at a 135 °C case against the modeled overlap of less than 0.2 µs. The thermal screen adds continuous brake heat to 60 A drive heat and gives a 132.8 °C MOSFET site. The 0.38 K/W junction-to-case limit adds 4.31 K at 11.34 W, giving a 137.1 °C junction estimate if the tab follows the site temperature. The chopper supply transistor estimates are about 116 °C junction for steady braking alone and 136 °C in the concurrent-load screen. The highest-rate braking case has the main switch open. Confirm the transition from hot drive to braking on the bench. [Infineon SOA and thermal curves](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt025n15nm6-datasheet-en.pdf#page=6)

The old 100 V diode had 0.85 V of headroom at the modeled 99.15 V reverse peak. The same-footprint 150 V MBRB30150CT keeps the freewheel path. The sheet gives up to 0.93 V at 15 A per junction at 25 °C. The two junctions share the 28.8 A commutation peak. A conservative 2.39 µs decay constant gives at most 2.36 A average across both junctions and 3.1 W forward heat at 34.3 kHz. This projects about 132 °C junction from the 125.4 °C site and 2 K/W junction-to-case resistance, before reverse leakage. The original 1 nF, 2 kV capacitor and 10 Ω, 2 W snubber see up to 7.92 µJ per edge at the 120 V design limit, or 0.54 W average for two edges per cycle. The linear derating screen gives 0.73 W available at the modeled 123.8 °C resistor site. **BENCH** Inspect the diode temperature and the snubber resistor's repetitive pulse performance. The resistor's catalog gives the continuous rating and does not specify this approximately 10 ns pulse. [Baocheng diode datasheet](https://datasheet.lcsc.com/datasheet/pdf/f536c8bfadfff1fca0f870cf94ab0dd0.pdf?productCode=C3874016) · [Snubber resistor](https://jlcpcb.com/partdetail/C5123625)

### Overload timer

The original capacitor site was 78.7 °C in the 60 A, 45 °C ambient model. Four parallel 47 µF, 10 V X7R capacitors are rated to 125 °C. C_HS_TMR and R_HS_TMR keep their anchors. The original capacitor is 6.78 mm from pin 9. The three added capacitor centres are 10.50, 17.72 and 18.35 mm from that pin. The added brake-load model raises the hottest capacitor site to 88.7 °C. The capacitors total 188 µF nominal. X7R temperature drift alone contributes up to ±15% delay at a fixed bias and leakage. The timer charges at 73–91 µA against a 39 kΩ reset resistor. The 1.03–1.30 V trip thresholds give **1.55–6.18 s** after tolerance, temperature, bias, aging and leakage allowances. This meets D42's 1.5–7 s range. The maximum retry equilibrium is 0.131 V. **BENCH** Verify that the bank retains at least 85% of its zero-bias capacitance at timer voltage and at least 200 kΩ of parallel insulation resistance when hot. Fill and copper-cap the vias within the new solder lands. [Samsung capacitor specification](https://static6.arrow.com/aropdfconversion/c7e5b96f5adb3eaf6629444f21b61edc6908d644/specsheetcl32b476kpjnnw20250411.pdf#page=1) · [TPS48111 timing](https://www.ti.com/lit/ds/symlink/tps48111-q1.pdf)

| Fitted part | LCSC | JLCPCB class | Overseas stock on 2026-12-05 |
|---|---|---|---:|
| IPT025N15NM6ATMA1, 150 V TOLL | [C30698831](https://jlcpcb.com/partdetail/C30698831) | Extended | 3,359 |
| MBRB30150CT, 150 V dual Schottky | [C3874016](https://jlcpcb.com/partdetail/C3874016) | Extended | 1,114 |
| CRGP0603F10R, 10 Ω gate resistor, 250 mW | [C2074090](https://jlcpcb.com/partdetail/TEConnectivity-CRGP0603F10R/C2074090) | Extended | 20,988 |
| CL32B476KPJNNWE, four 47 µF X7R | [C2932479](https://jlcpcb.com/partdetail/3277792-CL32B476KPJNNWE/C2932479) | Extended | 1,402 |
| 0603WAF3902T5E, 39 kΩ | [C23153](https://jlcpcb.com/partdetail/C23153) | Basic | 603,808 |

The Basic catalog search yielded no 150 V TOLL switch, 150 V common-cathode D2PAK rectifier, 1210 capacitor with the required 47 µF and 125 °C rating, or 0603 10 Ω resistor with enough power at the 108.2 °C site.

### Bulk ripple and accepted operating results

The fitted 100 V, 220 µF capacitors remain in place, including C_PROT_BULK. After main-switch opening the motor-rail bank takes 13.65 A RMS, or 4.55 A RMS per can at equal sharing. At the chopper frequency the maker's 0.7 multiplier reduces 3.5 A to **2.45 A per can at 105 °C**. Six cans give 2.50 A worst-case with 10% sharing spread. Seven give 2.15 A and meet the rating. The 41 × 13 mm area fits three 12.5 mm cans. The smaller 100 V, 47 µF cans would need eight positions at the same sharing allowance and leave 376 µF against the fitted 660 µF. The motor-rail TVS can clamp as high as 96.8 V at its rated fault current. No stocked replacement was qualified within the allotted area, voltage and capacitance requirements. The modeled hottest can site is 95.7 °C in the concurrent-load screen before capacitor self-heating. The 2,000 h at 105 °C endurance rating extrapolates to about 3,800 h at a 95.7 °C can temperature using a screening factor of two per 10 K. That estimate assumes rated ripple and provides no life estimate for the fitted bank under overload. [Polymer series ripple table](https://datasheet.lcsc.com/datasheet/pdf/8685f4e01f0a8e82f7069acefad17517.pdf?productCode=C54915538#page=7) · [Fitted capacitor](https://jlcpcb.com/partdetail/C54915544) · [Motor-rail TVS](https://www.lcsc.com/product-detail/C42371726.html)

At 60 A, the prior modeled 43.7 mV return offset stands as the accepted result. The connector mapping on both boards shows two I²C lines, an arm-loop closure, an enable line and power conductors. Voltage and current measurements are referenced locally and cross the link as digital readings. The motor CAN transceivers allow ±30 V common mode. Off drain at 36 V remains 3.44 mA, equivalent to 96.9 days from 8 Ah without self-discharge. Armed idle remains 0.85 W. The two INA filter distances remain 8.9 and 11.2 mm because the move crosses the monitor's supply and data fan-out. [Motor-core connector](../../pdn/netlist.csv) · [Supply-board connector](../../pdn2/netlist.csv) · [TI CAN common-mode specification](https://www.ti.com/product/TCAN1042HGV)

### Board checks

KiCad parity DRC on the fitted board gives zero errors, zero unconnected items and zero parity differences under the existing rules, with 22 warnings. Placement passes 62 of 70 checks with zero courtyard overlaps. The eight placement findings from round two remain. No existing component moved. The routed changes replace two segments of a local 5 V feed and add the timer branches and returns. The contract check passes 358 checks and lists 49 open items. The circuit model passes 289 checks. [DRC output](../../tools/out/pdn/routing-drc.json)

| Main section at 60 A | Minimum 2 oz-equivalent width, mm | Copper rise, K |
|---|---:|---:|
| VBAT_RAW | 38.8 | 6.23 |
| VBAT_PROT | 43.2 | 11.19 |
| HS_DRAIN_NODE | 45.6 | 6.55 |
| VBUS_MOTOR | 34.0 | 13.13 |
| PWR_GND | 30.4 | 13.13 |

All 15 width checks pass. VBAT_AUX is 13.8 mm against 10.7 mm required. The board-wide copper-only rise is 13.15 K. [Width results](../../tools/out/pdn/.work/pisi-round3/timer-pcb/widths-final.json) · [60 A thermal model](../../tools/out/pdn/.work/pisi-round3/timer-pcb/thermal-final.json) · [Concurrent brake-load screen](../../tools/out/pdn/.work/pisi-round3/brake-thermal.json)

## Soft on/off adopted

The fitted board now uses the TPS2490 to regulate the existing IPB017N10N5LF. The four 10 Ω resistors are removed, closing their 364 W pulse-rating item. The ready comparator retains the hand-off to the main hot-swap. Hardware master-off timing remains pending. [D85 power sequence](../../POWER-SEQUENCE.md)

### Ramp and fault limits

The 1 Ω PAC05 and 39 Ω / 1 kΩ divider translate the TPS2490's 45–55 mV sense range to 1.10–1.56 A, nominally 1.32 A. The bound includes sense current and up to 10 mΩ of unshared copper. At 58.8 V with 5.32 mF and 0.48 A of standby load, the worst constant-load calculation gives 497 ms to the conservative 95% ready threshold. The circuit model gives 469 ms with standby load increasing below 12 V and the real ready divider. The minimum hardware window is 524 ms after the settle interval. A failed-open precharge path times out within 1.15 s. **BENCH** Verify the 333 µF and 40 mA allowances per actuator and the start window after a reset. [TI controller ratings and divided sense connection](https://www.ti.com/lit/ds/symlink/tps2490.pdf#page=21)

Full charge stores 9.20 J. Charging to hand-off dissipates up to 15.8 J in Q_PCH with the stated standby load. The normal ramp stays below 126.6 °C junction from a 90 °C case. The healthy tracking signal rises by at least 5.19 V/s against the fastest timer rise of 4.74 V/s. Into a hard short the comparator ends current regulation within 27.8 ms. This puts at most 2.54 J into Q_PCH and bounds its junction at 119.3 °C using 0.32 K/W at 35 ms. The derated 60 V DC SOA current is 1.63 A, or 1.05× the new maximum. The accepted 40 mΩ trial gave 1.17×. **BENCH** Verify the hot ramp, stalled-rail cutoff and repeated-arm temperature. [Infineon SOA and thermal curves](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipb017n10n5lf-datasheet-en.pdf#page=6)

A drain–source short in Q_PCH puts the 1 Ω shunt in series with the rail. At −1.7% resistance, initial current is 59.9 A. Charging the empty 5.32 mF rail with a 0.48 A load gives 9.51 A²s and 9.34 J in the shunt over the first 35 ms. The 0.48 A load then dissipates less than 0.24 W in the element. Vishay directs PAC05 users to the AC05 pulse curve. The curve allows at least 16 A²s at 1 Ω and 25 °C. Scaling the energy by the remaining headroom to the 275 °C hot-spot limit gives 11.84 A²s at 90 °C. The divider's 1 kΩ resistor sees at most 3.52 W initially and is pulse rated. The two copper cuts are 1.0 and 12.5 mm of 2 oz equivalent against 0.80 mm needed to limit the modeled charge-pulse rise to 20 K. Form the shunt for upright insertion with a 3 mm body standoff. This single-fault check covers charge into the bounded capacitance and standby load. A simultaneously shorted rail would bypass the ability of Q_PCH to interrupt sustained current. [Vishay PAC05](https://xonstorage.z8.web.core.windows.net/pdf/vishay_pac500005601fac000_xondec20_20_link.pdf#page=1) · [Vishay AC05 pulse curve](https://datasheet.octopart.com/AC10000001508JAB00-Vishay-datasheet-10328148.pdf#page=8) · [TE divider resistor pulse curve](https://www.tme.eu/Document/fedbede1c1b432512c7c29966cbad3a0/CRGP.pdf#page=5)

The modeled motor-rail undershoot is −5.26 V. R_PCH_OUT limits current into the local 100 V Schottky clamp to 9.50 mA and the clamp keeps it within the TPS2490 OUT rating. The controller adds up to 0.25 mA disabled. **BENCH** Check the undershoot at pin 7 and the disabled drain. [TI OUT-pin clamp guidance](https://www.ti.com/lit/ds/symlink/tps2490.pdf#page=11)

### Parts

JLCPCB stock checked on 2026-12-05. The Extended choices supply the 80 V current-limit controller, the low-offset comparator, the timer's minimum effective capacitance, the precision pulse element, the 2 W divider resistor, the required 39 Ω in 0603 and the 100 V Schottky in SOD-323. The 831-stock ±5% AC05 lacks the precision needed for the ramp window and hot SOA. The fitted PAC05 needs upright lead forming.

| Part | LCSC | Catalog | Stock |
|---|---|---|---:|
| U_PCH_LIMIT TPS2490 | [C139631](https://jlcpcb.com/partdetail/C139631) | Extended | 4,892 |
| U_SOFT_CMP TLV1702 | [C2870937](https://jlcpcb.com/partdetail/C2870937) | Extended | 1,152 |
| R_PCH_CS PAC500001008FAC000 | [C1366639](https://jlcpcb.com/partdetail/C1366639) | Extended | 98 |
| R_PCH_SENSE CRGP2512F1K0 | [C2075482](https://jlcpcb.com/partdetail/C2075482) | Extended | 3,816 |
| R_PCH_SENSE_TOP 39 Ω | [C23154](https://jlcpcb.com/partdetail/C23154) | Extended | 59,994 |
| C_PCH_TIMER 10 µF 1210 X7R | [C138687](https://jlcpcb.com/partdetail/C138687) | Extended | 54,426 |
| D_PCH_OUT BAT46WS | [C42394245](https://jlcpcb.com/partdetail/C42394245) | Extended | 8,731 |
| R_PCH_OUT 560 Ω | [C23204](https://jlcpcb.com/partdetail/C23204) | Basic | 1,996,119 |
| C_PCH_IN 100 nF 100 V X7R | [C28233](https://jlcpcb.com/partdetail/C28233) | Basic | 3,433,229 |
| R_PCH_G 10 Ω | [C22859](https://jlcpcb.com/partdetail/C22859) | Basic | 4,839,553 |
| R_PCH_PROG, R_PCH_SCORE 47 kΩ | [C25819](https://jlcpcb.com/partdetail/C25819) | Basic | 4,892,731 |
| R_PCH_BIAS 10 MΩ | [C7250](https://jlcpcb.com/partdetail/C7250) | Basic | 638,144 |
| R_PCH_STALL_PU 10 kΩ | [C25804](https://jlcpcb.com/partdetail/C25804) | Basic | 49,963,160 |
| R_CW_DIS 100 kΩ | [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 15,411,819 |
| Q_PCH_LATCH 2N7002 | [C8545](https://jlcpcb.com/partdetail/C8545) | Basic | 5,276,674 |

### Shutdown status

Master-off still removes SYS_PWR_EN and AUX_EN directly. P6 remains unassigned on the fitted expander. The hardware motor cutoff and computer hold-up remain open. A candidate with a clock, divider and latch calculates 0.459 s for motor cutoff (0.416–0.497 s) and 29.36 s for computer release (27.0–31.8 s). The LTC6994-1 is Extended with 50 stocked. The two attempted clock placements met copper keep-outs or lacked via clearance in the main stitch arrays. The clock and the master-sense and held-enable routes were left outside the fitted assembly. P0 and P4 remain wired, and link pull and E-stop open the arm loop immediately. [LTC6994-1 stock](https://jlcpcb.com/partdetail/C690030)

### Board checks

KiCad parity DRC on the fitted PCB gives zero errors, zero unconnected items and zero parity differences, with 22 warnings. All 15 width checks pass. Placement passes 62 of 70 checks with zero courtyard overlaps. The previous eight placement findings remain. `verify.py` passes 368 checks, lists 48 open items, and flags zero unmet requirements. `sim.py` passes 291 checks. [DRC](../../tools/out/pdn/routing-drc.json) · [Width results](../../tools/out/pdn/.work/soft-adopt/qualified/widths.json) · [Placement](../../tools/out/pdn/.work/soft-adopt/qualified/placement.json) · [Verify](../../tools/out/pdn/.work/soft-adopt/qualified/verify.log) · [Simulation](../../tools/out/pdn/.work/soft-adopt/qualified/sim.log)

| Main section | Minimum 2 oz-equivalent width at 60 A, mm | Copper rise, K |
|---|---:|---:|
| VBAT_RAW | 38.8 | 6.22 |
| VBAT_PROT | 43.1 | 11.10 |
| HS_DRAIN_NODE | 45.6 | 6.49 |
| VBUS_MOTOR | 34.0 | 12.98 |
| PWR_GND | 32.9 | 12.98 |

VBAT_AUX measures 13.8 mm against 10.7 mm required. All main sections exceed 28.0 mm and stay below 20 K in the copper-only model. The project and design rule files match the saved round-three files byte for byte. [60 A thermal model](../../tools/out/pdn/.work/soft-adopt/qualified/thermal.json) · [Rebuild commands](NOTES.md#fitted-precharge-rebuild)

## PI/SI round 4

### Cabled breakout ripple remains above the can rating

The 4.55 A RMS figure is the review's 27.3 A, 50%-duty square wave. Its 13.65 A RMS AC component divides equally among three 220 µF cans with the hot-swap open. The calculation omits the two breakout capacitors, all twelve motor input capacitors, lead impedance, dump-resistor inductance and frequency-dependent sharing. The 2.45 A rating at 105 °C applies from 10 kHz to below 100 kHz. The same datasheet permits 1.05 A from 1 kHz to below 10 kHz and 3.5 A from 100 to below 300 kHz. [Original ripple review](../reviews/review-pisi-pdn-breakout-neon.md) · [PA series rating and coefficients](https://datasheet.lcsc.com/datasheet/pdf/8685f4e01f0a8e82f7069acefad17517.pdf?productCode=C54915538)

The harmonic model uses a 2.2 Ω, 5 µH dump branch and the simulated brake duty and switching rate. It includes each breakout can and six motor branches per breakout. Core-to-breakout link estimates are 20 nH for stacked posts and 350 nH for twisted cable. The separate motor power leads use the D86 estimates of 0.28 µH and 13 mΩ at 0.40 m, and 0.36 µH and 17.5 mΩ at about 0.55 m. Motor input capacitance is unpublished. The model samples 100 and 333 µF per motor, with 30 mΩ assumed ESR. A zero-capacitance case tests the benefit of the two breakout cans alone. [D54, D77 and D86](../../DECISIONS.md) · [Harmonic calculation](../../pdn/brake_ripple.py)

Lead inductance can isolate motor PWM at high frequency and increase coupling near the lead-capacitor resonance. With 100 µF at a motor and a stiff breakout, the front and rear leads respectively transmit 20% and 15% of an injected motor current at 100 kHz. At 40 kHz they transmit 93% and 70%. At 20 kHz the ratios rise to 1.38 and 1.45 because the capacitor and lead currents partially cancel at the injection node. The actual PWM frequencies, phase relationships and braking spectrum remain **BENCH** items. These transfer ratios exclude PWM amplitudes, which are also unpublished.

| Model at the dominant brake rate | Core can RMS at 34.33 kHz, A | Core can RMS at 25.83 kHz, A |
|---|---:|---:|
| Cable, motor capacitance omitted | 3.97 | 3.43 |
| Cable, 100 µF per motor | 4.59 | 5.10 |
| Cable, 333 µF per motor | 4.55 | 5.04 |
| Stacked posts, 100 µF per motor | 1.74 | 1.38 |
| Stacked posts, 333 µF per motor | 2.15 | 1.77 |

In the 25.83 kHz cabled case with 100 µF per motor, the fundamental is 11.93 A RMS. The next four chopper harmonics at 51.67, 77.50, 103.33 and 129.16 kHz are 0.68, 3.39, 0.91 and 1.69 A RMS. The core can takes 4.86 A RMS at the fundamental and 1.13 A RMS at the third harmonic. The calculation uses the last available rating coefficient above 300 kHz as an extrapolation. The core can impedance is about 44 mΩ each. A six-part bank of 10 µF, 100 V X7R with 2 µF effective per part at 60 V has about 0.51 Ω aggregate impedance at that frequency. Complex current division gives 0.41 A RMS in the ceramic bank and 4.81 A in each core can at the fundamental. The can's current over the modeled spectrum remains 5.07 A RMS. The TDK bias curve leaves about 20% of nominal capacitance at 60 V. Even granting the full nominal 10 µF at 60 V, at least 50 pieces are needed to pass the fundamental alone. At 2 µF effective, that lower bound rises to 248 pieces. [TDK DC-bias characteristic](https://product.tdk.com/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3225x7r2a106k250ac_211104.pdf#page=1) · [TDK equivalent circuit](https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/mlcc_commercial_midvoltage_c3225_ecm.pdf#page=3) · [Screened part C49296968, Extended, 16,584 stocked on 2026-12-05](https://jlcpcb.com/partdetail/C49296968)

About 0.50 mF of added effective capacitance would be needed in that case. The 0.50 s precharge bound with 0.48 A standby leaves about 32 µF of extra capacitance beyond the fitted 5.32 mF design load. Even holding the added capacitance at only 0.50 mF during the full ramp increases the worst-case charge time to 542 ms. Enlarging the board would leave the precharge limit unresolved. The fitted cans and board outline remain in use, and the cabled ripple finding remains open. Bench measurement must capture per-can RMS and spectrum during braking with the main switch open and closed, and with the permitted cable and stacked configurations.

### Brake switching loss falls with a slower regulator and a faster gate

An 820 pF, 2% C0G sense-filter capacitor raises the nominal time constant from 4.31 to 7.50 µs. The brake's static voltage thresholds and hysteresis use their existing resistors. The gate uses 10 Ω in parallel with a 20 Ω series pair, or 6.67 Ω. The faster gate reduces overlap loss. The longer filter time reduces the highest calculated switching rate from 34.3 to 25.8 kHz, including the low-capacitance timing corner. The highest loss occurs near 56% duty. At 94% duty the lower switching rate leaves less total heat.

The loss model gives 2.21 W conduction and 5.22 W switching in the hottest case. The 88 nC upper switching-charge screen gives 9.35 W total against the previous 14.8 W. Heat flows from the junction through the drain tab, six-layer copper and plated barrels to the solder mask, insulating pad and 1.8 K/W heatsink. The estimate includes 77 plated 0.30 mm holes inside the drain tab, 18 µm barrel plating and 0.38 K/W junction-to-case resistance. The heatsink heat-soak screen keeps the sink at 82.5 °C, the bound from 20.82 W of prior 60 A drive heat at 45 °C ambient. The coupled thermal model and bench conditions are linked with the board checks below. [Infineon thermal, resistance and gate parameters](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt025n15nm6-datasheet-en.pdf)

The gate model scales the turn-off edge from 20 ns to 14.6 ns. At a 60.24 V rail, the 27.1 nH loop and 28.8 A dump current give 115.1 V peak against the 120 V limit. The remaining margin corresponds to 29.6 nH at that edge. Nominal rail peaks remain 59.82 V with the main switch on and 59.91 V with it off. With worst fixed threshold and the slower filter corner, the modeled rail reaches 60.24 V and can invoke the actuator trip under D34. **BENCH** Measure gate and drain waveforms, total repetitive switching energy, the brake lead inductance, and the hot-case junction estimate on the installed heatsink. [D34](../../DECISIONS.md)

| Changed part | LCSC | Catalog | Stock on 2026-12-05 |
|---|---|---|---:|
| C_CB, Yageo CC0603GRNPO9BN821, 820 pF C0G ±2% | [C519474](https://jlcpcb.com/partdetail/C519474) | Extended | 4,007 |
| R_CHOP_G_A and R_CHOP_G_B, TE CRGP0603F10R, 10 Ω pulse-rated | [C2074090](https://jlcpcb.com/partdetail/C2074090) | Extended | 20,988 |

The Basic catalog search yielded no stocked 820 pF, 2% C0G match or 0603 10 Ω part with a published pulse curve. The three gate resistors use the same qualified pulse family. The estimated gate drive draws less than 69 mW, including energy dissipated in the driver and the MOSFET gate. [TE pulse curve](https://www.tme.eu/Document/fedbede1c1b432512c7c29966cbad3a0/CRGP.pdf#page=5)

### Board checks

The fitted board passes KiCad parity DRC with zero errors, zero opens and zero parity differences. The 22 warnings match the previous count. Placement passes 62 of 70 rules with zero courtyard overlaps. All 15 width checks pass. The 60 A ground cut drops from 32.9 to 31.2 mm against 28.0 mm needed. The other main cuts are 38.8, 43.1, 45.6 and 34.0 mm. The AUX branch is 13.8 mm against 10.7 mm required. At 60 A, the copper rises are 6.28 K on VBAT_RAW, 11.16 K on VBAT_PROT, 6.53 K on HS_DRAIN_NODE, and 13.05 K on VBUS_MOTOR and PWR_GND. [60 A thermal model](../../tools/out/pdn/.work/pisi-round4/main60.json) · [KiCad DRC](../../tools/out/pdn/routing-drc.json) · [Placement](../../tools/out/pdn/.work/pisi-round4/placement.json) · [Widths](../../tools/out/pdn/.work/pisi-round4/widths.json)

The 45 °C thermal calculation gives 117.7 °C during isolated braking at the previous upper loss and 91.9 °C at the new loss. Starting with the 82.5 °C hot-sink bound gives 132.9 °C before and 114.7 °C after. The board calculation uses copper from each half of the stack, through-via conductance, and thermal contact through the mask and pad. At maximum return current, conduction with the switch continuously on is about 3.95 W. [Thermal calculation](pisi_brake_thermal.py) · [Thermal results](../../tools/out/pdn/.work/pisi-round4/heat-stack.json)

Simulation passes 291 checks. Verification passes 370 checks and reports one cross-board failure. The current logic netlist grounds the mounting tabs of all four JST GH CAN connectors, while the motor-core verification contract expects them open. No logic files or cross-board requirements were changed. [Simulation](../../tools/out/pdn/.work/pisi-round4/sim.log) · [Verification](../../tools/out/pdn/.work/pisi-round4/verify.log) · [Logic connector netlist](../../logic/netlist.csv)

## D85 fitted precharge cutoff

The 0805 bias resistor fits at the original R_PCH_BIAS anchor. Its larger value reduces the stalled-ramp allowance at the comparator. At the tolerance extremes, the allowance at the start of current regulation is at least 0.74 mV. The rail score rises at least 5.21 V/s against 4.74 V/s for the fastest timing slope. The current remains 1.10–1.56 A and the 5.32 mF normal start stays within 497 ms at 58.8 V and 0.48 A standby.

The stalled-ramp cutoff falls from 27.8 to 9.91 ms, including 1 ms for the latch and gate response. At 58.8 V and 1.56 A the stalled ramp deposits at most 0.91 J after current regulation begins. At a 90 °C case the temperature bounds are 126.6 °C for normal precharge and 134.8 °C for the short. In normal precharge the high-current interval before the MOSFET drain-to-source voltage falls below 55.6 V is at most 9.57 ms. Using the 10 ms SOA curve for that interval and the DC curve once the drain voltage is lower gives 1.152× minimum margin. The dedicated 10 ms check gives 1.632× into a short. The model derates the pulse curve for the prior gate-charge interval. **BENCH** Verify the short cutoff, the high-current interval and the comparator offset at 90 °C. [Infineon SOA and transient impedance, diagrams 3 and 4](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipb017n10n5lf-datasheet-en.pdf#page=6)

| Changed part | LCSC | JLCPCB catalog | Stock on 2026-12-05 |
|---|---|---|---:|
| R_PCH_BIAS, Yageo RC0805JR-0747ML, 47 MΩ ±5% | [C137426](https://jlcpcb.com/partdetail/C137426) | Extended | 4,321 |

The Basic search yielded no 47 MΩ part. KiCad DRC with schematic parity gives 0 errors, 0 opens, 0 parity differences and 22 warnings. All 15 widths pass. The minimum 60 A cut is 31.2 mm and the AUX cut is 13.8 mm. Placement passes 62 of 70 rules with zero overlaps. The 60 A copper rises are 6.28, 11.16, 6.53, 13.05 and 13.05 K in order from VBAT_RAW through the return. All 293 simulation checks pass. Verification passes 373 checks and reports the existing logic CAN mounting-tab mismatch. [Board checks](../../tools/out/pdn/.work/d85-off/precharge/)

### Hardware shutdown routing remains open

The routing draft fits a TLV3201 clock and MC14060B counter near J_LINK and includes an APX803S supply guard. The calculated deadlines remain 0.416–0.497 s for the motor and 27.0–31.8 s for the computer. The P6 pad escape reaches its series resistor. The sense network remains open on the other side of that resistor. The master-off path is still the direct SYS_PWR_EN and AUX_EN cut on the fitted board.

KiCad reports 19 errors, 22 opens and zero parity differences on the shutdown draft. Four drills on VBAT_PROT conflict with the timer-adjacent MOSFET, pull-up or bypass pads. Moving the ground stitches in the draft did not clear those high-current barrels. The mounting-hole exclusion at H_MOUNT_7 and the grounded vias along the AUX approach restrict the master and held-enable crossings. At the southwest switch, the existing +5V_PRI escape fence blocks both master contacts from joining the new common signal. The draft retains all board rules. [Scripted route audit](../../tools/out/pdn/.work/d85-off/draft/routing-audit.log) · [KiCad draft report](../../tools/out/pdn/.work/d85-off/draft/drc.json) · [Placement and route draft](ref/soft-off-draft.py)

| Open connections | Count | Obstruction |
|---|---:|---|
| +5V_PRI | 2 | Bias supply and clock bypass escapes meet ground or clock copper. |
| FAULT_N / PC_TIMEOUT | 2 | Adjacent clock and timer traces block the separate deadline outputs. |
| MASTER_SRC / PWR_GND | 2 | Ground stitch blocks the source route. Refill also isolates a top ground island. |
| SYS_PWR_EN / HOLD_EN | 5 | Ground stitching and crossing hold-control traces block the enable connections. |
| MASTER_SW | 3 | The master-contact routes meet +5V_PRI escapes and the mounting-hole rule area. |
| MASTER_ON_LOGIC / MASTER_OFF | 3 | The P6 route, +5V_PRI and the auxiliary approach block the reset and sense connections. |
| OFF_CLK / OFF_CLK_TH | 2 | VCW crosses the clock feedback route. The threshold escape lacks drill clearance. |
| HOLD_BASE / HOLD_SINK | 3 | The bias links cross the source, grounded vias and held-enable copper. |

## PI/SI round 5

### Cabled ripple and bench criterion

The previous 5.10 A RMS per can came from the brake chopper alone, with 100 µF assumed at each motor and the hot-swap open. The 60.15 V brake model uses a 2.2 Ω, 5 µH dump load at 25.83 kHz and 56% duty. Its fundamental draws 11.93 A RMS from the rail. The three motor-rail cans share that current with a 220 µF can on each breakout, the fused ceramic bypass and the motor input capacitors. The protected-side can is upstream of the open switch.

Each motor adds an assumed 10 A peak-to-peak, 50%-duty DC-input pulse at 20 kHz. Its 5 A mean magnitude represents one twelfth of the 60 A rail budget. The model varies each motor's effective input capacitance at rail voltage and assumes 30 mΩ ESR and 3 nH ESL. D86 gives 0.28 µH and 13 mΩ per 0.40 m loop for ten motors, and 0.36 µH and 17.5 mΩ per 0.55 m loop for the two rear knees. Each cabled core-to-breakout link adds 0.35 µH and 5 mΩ. The published motor specifications give phase current. The input capacitance, DC-input waveform and carrier frequency require measurement. [RS02 specifications](https://robstride.com/products/robStride02) · [D86](../../DECISIONS.md)

At each harmonic, the motor shunt and series lead divide the PWM source current. The breakout shunts and link divide it again. At the core, one can receives its share of the total complex admittance. The model sums the first 200 harmonics in mean square for uncorrelated motor PWM and distinct brake and motor carriers. At 100 µF per motor, 40 and 100 kHz would reduce only the PWM contribution to 0.45 and 0.08 A RMS. A coherent motor PWM bound at 20 kHz gives 8.38 A RMS combined at the same capacitance. [Reproduce with `brake_ripple.py --from-source`](../../pdn/brake_ripple.py) · [Model output](../../tools/out/pdn/.work/pisi-round5/ripple.log)

| Effective input per motor, µF | Brake, A RMS per can | Motor PWM, A RMS per can | Combined, A RMS per can | Fraction of frequency-weighted rating |
|---:|---:|---:|---:|---:|
| 0 | 3.43 | 4.44 | 5.61 | 2.27 |
| 10 | 3.78 | 4.57 | 5.93 | 2.40 |
| 47 | 5.02 | 3.32 | 6.02 | 2.44 |
| 100 | 5.11 | 1.92 | 5.46 | 2.21 |
| 220 | 5.08 | 1.07 | 5.19 | 2.10 |
| 333 | 5.06 | 0.87 | 5.14 | 2.08 |
| 1,000 | 5.04 | 0.70 | 5.08 | 2.05 |

**No per-motor capacitance meets the cabled rating in this model.** Even allowing arbitrary motor input reactance and zero capacitor ESR, the lead resistance bounds the combined admittance at 25.83 kHz to 87.82 S. At least 109.93 S is needed. The brake fundamental alone is therefore at least 3.07 A RMS per can against 2.45 A at 105 °C.

**BENCH.** Measure biased RS02 input capacitance and impedance, PWM current and phase relationships, and per-can current spectra and temperatures in the permitted cabled and stacked builds. Include regen with the hot-swap open and closed. Each can passes when the square root of the sum of squared ratios of harmonic current to rated current is at most 1.00 at the measured operating temperature. Use the 105 °C datasheet band limits, and verify any material current outside the published 120 Hz to below 300 kHz bands. The cabled result remains open. [PA series rating and frequency factors](https://datasheet.lcsc.com/datasheet/pdf/8685f4e01f0a8e82f7069acefad17517.pdf?productCode=C54915538)

### Same-land capacitor screen

The 58.8 V, 0.48 A standby and 0.50 s precharge bound allows 5.352 mF total. The 5.32 mF allocation leaves 32 µF of tolerance-inclusive headroom, or about 229 µF nominal per core slot at ±20% with the breakout and motor allowances fixed. Screening required at least 100 V, 5 mm lead pitch and 1,000 units in JLCPCB stock. The strongest qualified candidate is already fitted. All rows are Extended. The stock counts are from 2026-12-05. [Fitted precharge calculation](../../pdn/soft_power.py)

| 100 V part | Diameter × height, mm | JLCPCB stock | Rating at 100 kHz × frequency factor = rating at 25.83 kHz, A RMS at 105 °C | Modeled A RMS per can / rating fraction at 100 µF per motor |
|---|---:|---:|---:|---:|
| PA100V220M12X17 [C54915544](https://jlcpcb.com/partdetail/C54915544), fitted | 12.5 × 17 | 2,081 | 3.50 × 0.70 = 2.45 | 5.46 / 2.21 |
| PA100V150M10X17 [C53120975](https://jlcpcb.com/partdetail/C53120975) | 10 × 17 | 18,851 | 3.10 × 0.70 = 2.17 | 5.53 / 2.52 |
| PA100V100M10X12 [C46550452](https://jlcpcb.com/partdetail/C46550452) | 10 × 12.5 | 63,497 | 2.60 × 0.70 = 1.82 | 6.17 / 3.36 |
| KNSCHA 217EC0028 [C42371899](https://jlcpcb.com/partdetail/C42371899) | 10 × 12 | 7,606 | 2.50 × 0.70 = 1.75 | 6.70 / 3.80 |
| Rubycon 100ZLH220MEFC12.5X25 [C437647](https://jlcpcb.com/partdetail/C437647) | 12.5 × 25 | 1,865 | 1.62 × 0.92 = 1.49 | 4.13 / 2.76 |

The Rubycon row uses the conservative 10 kHz factor and its 100 kHz impedance as the ESR estimate. Its installed height is unqualified. No screened Basic part met the rating and fit requirements. The fitted polymer has 2,000 h endurance at 105 °C and rated load. The prior board estimate is 95.7 °C before can self-heating. At a measured can temperature of 95.7 °C **with rated ripple**, the twofold-per-10 K screen gives about 3,800 h. The modeled overload gives about 0.89 W of internal heat per can at 30 mΩ. Service life at that load remains unqualified. [JIERR PA datasheet](https://datasheet.lcsc.com/datasheet/pdf/8685f4e01f0a8e82f7069acefad17517.pdf?productCode=C54915538) · [KNSCHA datasheet](https://datasheet.lcsc.com/datasheet/pdf/d65166c394e86777fce896f102717e0e.pdf?productCode=C42371899) · [Rubycon ZLH datasheet](https://xonstorage.z8.web.core.windows.net/pdf/2339543_100ZLH100MEFC10X20_link.pdf) · [Temperature-life screening](https://www.nichicon.com/en-us/design-support/lifetime-calculator/)

### CAN tabs and checks

L68 grounds the two local reinforcement tabs on each logic GH header. Both tabs share footprint pad `MP` and sit outside the three mated contacts. Pins 1 and 3 carry CAN_H and CAN_L. Pin 2 stays open. This wiring preserves D81 and P29, which assign the normal logic and computer power return to the five J_LINK grounds via pdn2. Keep the tabs on `LOGIC_GND` and the harness free of a ground or shield bond. The cross-board script also checks the D81 AUX enable, battery nodes and level shifter against the current circuit. [L68](../../logic/DECISIONS.md) · [D81](../../DECISIONS.md) · [P29](../../pdn/DECISIONS.md) · [JST header drawing](https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf#page=3)

The fitted board gives 0 DRC errors, 0 opens, 0 parity differences and 22 warnings. Verification passes 374 checks with 48 open evidence items. Cross-board verification passes 13 checks and simulation passes 293. All 15 width checks pass. At 60 A the smallest cut is 31.2 mm against 28.0 mm, the largest section rise is 13.05 K, and three ground vias exceed 3.0 A with a 3.355 A peak. Placement passes 62 of 70 rules. The two TVS distances, four overload-timer rules and two mounting-hole copper clearances still fail. The generic tool reports 2,882 individual copper screens because it applies whole-net current separately to each via, track and zone layer. The fitted design uses parallel copper and vias. The hardware shutdown holds remain unrouted. [KiCad DRC](../../tools/out/pdn/.work/pisi-round5/drc.json) · [Width checks](../../tools/out/pdn/.work/pisi-round5/widths.json) · [60 A model](../../tools/out/pdn/.work/pisi-round5/main60.json) · [Placement](../../tools/out/pdn/.work/pisi-round5/placement.log) · [Generic screen](../../tools/out/pdn/.work/pisi-round5/generic-check.log) · [Verification and simulation logs](../../tools/out/pdn/.work/pisi-round5/)

## D85 dual-comparator shutdown

The closed master contact discharges both timing capacitors through a low-leakage dual diode. Opening it asserts active-low P6 on expander 0x21, blocks new precharge and lets both capacitors charge toward the 5 V supply. A shared divider sets both comparator thresholds to half the supply. The motor output sinks FAULT_N at its threshold. The computer output releases the diode-OR gate of a P-channel switch, dropping SYS_PWR_EN and AUX_EN. P0 can disarm sooner. P4 can release AUX_EN sooner once DONE falls. With the supervisor stopped, both hardware deadlines still apply. E-stop and link removal open the wired arm loop immediately. Link removal also breaks computer power and telemetry. [Power sequence](../../POWER-SEQUENCE.md#turn-off-order) · [LM2903B limits](https://www.ti.com/lit/ds/symlink/lm2903b.pdf)

| Output | Timing R and C | Nominal | Calculated range, −40 to 85 °C |
|---|---|---:|---:|
| Motor comparator | 470 kΩ and 1 µF | 0.285 s | 0.158–0.444 s |
| Computer comparator | 2.2 MΩ and 22 µF | 29.5 s | 15.3–53.3 s |

The RC calculation starts at the reset diode's forward voltage and solves for the time the capacitor reaches the comparator threshold. The limits include resistor drift, initial capacitance tolerance, bias, X7R temperature drift, aging, comparator offset, and leakage. The calculation assumes each assembled timer leaks at most 0.25 µA to ground near threshold. Measure that leakage and both deadlines on the bench. Allow 20 ms for motor gate release, giving a 0.464 s maximum. The nominal circuit simulation releases AUX_EN at 27.2 s when software stops. Qualify operating-system shutdown against the shortest measured hold. [Timing model](../../pdn/soft_off.py) · [Timing capacitor characteristics](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GCM32ER71A226KE12-01.pdf) · [Reset diode leakage](https://assets.nexperia.com/documents/data-sheet/BAV170.pdf) · [Simulation](../../tools/out/pdn/.work/d85-rc/board/sim.log)

The circuit adds 16 parts. It uses the fitted LM2903B type for its low input current and threshold accuracy. The Basic catalog screen yielded no 2.2 MΩ 1% resistor, low-leakage dual reset diode or 22 µF timing capacitor with a usable bias curve in the available area. The extended gate parts provide a ±20 V gate rating, two independent open-drain outputs and a dual common-anode diode within the allotted space.

| Added references | LCSC | JLCPCB catalog | Stock on 2026-12-05 |
|---|---|---|---:|
| U_OFF_CMP | [C2869804](https://jlcpcb.com/partdetail/C2869804) | Extended | 191,121 |
| C_OFF_BYP | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | 33,677,725 |
| R_OFF_TH_HI, R_OFF_TH_LO, R_OFF_P6 | [C25804](https://jlcpcb.com/partdetail/C25804) | Basic | 49,934,866 |
| R_OFF_PULL, R_OFF_GATE | [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 15,430,204 |
| R_OFF_MOTOR | [C23178](https://jlcpcb.com/partdetail/C23178) | Basic | 1,013,634 |
| R_OFF_PC | [C22938](https://jlcpcb.com/partdetail/C22938) | Extended | 136,475 |
| R_OFF_RESET | [C22775](https://jlcpcb.com/partdetail/C22775) | Basic | 13,782,024 |
| C_OFF_MOTOR | [C28323](https://jlcpcb.com/partdetail/C28323) | Basic | 3,915,893 |
| C_OFF_PC | [C913632](https://jlcpcb.com/partdetail/C913632) | Extended | 1,775 |
| Q_OFF_HOLD | [C8492](https://jlcpcb.com/partdetail/C8492) | Extended | 135,894 |
| Q_OFF_SENSE | [C83571](https://jlcpcb.com/partdetail/C83571) | Extended | 292,465 |
| D_OFF_RESET | [C109309](https://jlcpcb.com/partdetail/C109309) | Extended | 6,298 |
| D_OFF_OR | [C181106](https://jlcpcb.com/partdetail/C181106) | Extended | 68,207 |

The timing cluster sits west of H_MOUNT_7. The hold switch and gate diodes sit north of J_LINK, outside its grip area. One ground stitch moved 1.2 mm and six were added for the new circuit. The longer signal crossings use In2.Cu across the protected feed, and the In4.Cu copper joins the fuse and protected bulk branches. The protected fuse cut is 11.1 mm and the fused AUX cut is 13.8 mm against 10.7 mm required for each. All 15 width checks pass and the smallest main cut is 31.2 mm. At 60 A the highest copper-only rise is 13.26 K against 20 K allowed. Three ground vias still exceed 3 A, with a 3.352 A peak. [Rebuild](NOTES.md#dual-comparator-shutdown-rebuild) · [Widths](../../tools/out/pdn/.work/d85-rc/board/widths.log) · [60 A model](../../tools/out/pdn/.work/d85-rc/board/main60.json)

KiCad parity DRC gives zero errors, opens and parity differences, with 22 warnings. The verifier passes 382 checks and retains 48 open evidence items. Cross-board verification passes 13 checks and simulation passes 305. Placement passes 62 of 70 with zero courtyard overlaps. The eight failures are the two TVS distances at 11.95 mm, four overload-timer placement checks and two mounting holes with 1.9 mm copper clearance against 4.6 mm. The generic per-feature current screen reports 2,904 findings, up from 2,882. It applies the whole-net current to each track, via and individual zone layer. [KiCad DRC](../../tools/out/pdn/routing-drc.json) · [Placement](../../tools/out/pdn/.work/d85-rc/board/placement.log) · [Circuit verification](../../tools/out/pdn/.work/d85-rc/board/verify.log) · [Cross-board verification](../../tools/out/pdn/.work/d85-rc/board/cross-check.log) · [Generic screen](../../tools/out/pdn/.work/d85-rc/board/generic-check.log)

The companion power board specifies a controlled VBAT_AUX rise of at most 2.0 V/ms, then at least 1 ms before AUX_EN rises. The fitted motor core supplies fused battery voltage at J_LINK and switches AUX_EN. The feed slew remains open. [Computer power input requirements](../pdn2/NOTES.md#motor-core-feed-requirements)

## Hold-up tolerance and distributed ripple

### Fitted shutdown timers

Master-off still asserts P6 and prevents a fresh arm. The motor comparator charges a 220 nF C0G capacitor through 2.2 MΩ to the half-supply threshold. The calculated motor cutoff is **0.208–0.446 s** over −40 to 85 °C, including the 20 ms gate-release allowance in the upper limit. The previous upper limit was 0.464 s. The new bound includes ±5% initial capacitance, ±30 ppm/K drift, resistor tolerance and drift, comparator offset and bias, reset diode leakage, and 0.25 µA maximum assembled leakage to ground. [Timing calculation](../../pdn/hold_timing.py) · [Comparator limits](https://www.ti.com/lit/ds/symlink/lm2903b.pdf) · [Reset diode leakage](https://assets.nexperia.com/documents/data-sheet/BAV170.pdf)

When P6 falls, a P-channel MOSFET supplies power to the TPL5110 one-shot. A 16.9 kΩ resistor with ±0.1% tolerance and ±25 ppm/K drift gives a nominal interval of 30.55 s. The second comparator sees the DRV output through a 100 kΩ upper and 130 kΩ lower divider and the existing 22 µF capacitor. This filter rejects the startup pulse during resistance conversion. The calculated release is **29.4–39.0 s** over −40 to 85 °C, down from the original 15.3–53.3 s spread. Nominal release is 33.2 s and simulation gives 33.32 s. The bounds include a 2% allowance for characterization-only setting and aging terms. The bench check covers the startup guard, leakage, reset after master reclosure and hot and cold release. Early P0 and P4 commands, immediate E-stop and link pull retain their previous behavior. [One-shot and conversion timing](https://www.ti.com/lit/ds/symlink/tpl5110.pdf#page=9) · [Simulation](../../tools/out/pdn/.work/hold-ripple/pcb/sim.log)

The circuit adds seven parts. Extended parts provide the one-shot, the high-value motor resistor, the C0G capacitance in one 1206, and the precision timing resistance in a single 0603. Stock was checked on 2026-12-05.

| Reference | LCSC | Catalog | Stock |
|---|---|---|---:|
| C_OFF_MOTOR | [C36911385](https://jlcpcb.com/partdetail/C36911385) | Extended | 1,226 |
| R_OFF_MOTOR | [C22938](https://jlcpcb.com/partdetail/C22938) | Extended | 136,525 |
| U_OFF_PC_TMR | [C2651358](https://jlcpcb.com/partdetail/C2651358) | Extended | 3,278 |
| R_OFF_PC_SET | [C2984328](https://jlcpcb.com/partdetail/C2984328) | Extended | 4,705 |
| Q_OFF_PC_PWR | [C15127](https://jlcpcb.com/partdetail/C15127) | Basic | 1,322,820 |
| C_OFF_PC_BYP | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | 33,671,422 |
| R_OFF_PC_DIS | [C25804](https://jlcpcb.com/partdetail/C25804) | Basic | 49,917,211 |
| R_OFF_PC, R_OFF_PC_LOW | [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 15,429,578 |
| R_OFF_PC_TRIM | [C22984](https://jlcpcb.com/partdetail/C22984) | Basic | 1,941,932 |

The clock sits beside the shutdown comparator. Moving VBUS_DIV to In1.Cu opens the B.Cu protected feed. The added In4.Cu branch bypasses the timer drill field. The protected feed measures 10.8 mm against 10.7 mm required, and VBAT_AUX measures 13.8 mm. All 15 widths pass. The five 60 A cuts hold at 38.8, 43.1, 45.6, 34.0 and 31.2 mm. These yield copper-rise estimates of 11.7, 9.8, 8.9, 14.5 and 16.7 K using the same width-sizing equation as the 28 mm requirement. The board thermal model gives 39.16 K rise including MOSFET loss, compared with 39.14 K before the timing changes. The 60 A path drop is 88.91 mV, up from 88.03 mV. Three ground vias still exceed 3 A, with a 3.347 A modeled peak. [Widths](../../tools/out/pdn/.work/hold-ripple/pcb/widths.log) · [60 A model](../../tools/out/pdn/.work/hold-ripple/pcb/main60.json)

KiCad parity DRC reports 0 errors, 0 opens and 0 parity differences on both boards, with 22 core and six breakout warnings. Circuit verification passes 384 checks with 48 open evidence items. Cross-board verification passes 13 and simulation passes 306. Core placement stays at 62 of 70, with the same eight findings listed in the preceding section. Breakout placement stays at 25 of 27. Its fixed link lands are 4.02 mm from H_BRK_1 and H_BRK_2 against 4.60 mm required, and the outlet 4 indicator resistor is 2.89 mm from clip metal against 3.0 mm required. [Core checks](../../tools/out/pdn/.work/hold-ripple/pcb/) · [Breakout checks](../../tools/out/breakout6/.work/hold-ripple/)

### D88 capacitor trial

The cabled model puts twelve 0–10 A, 50% duty PWM current sources at 20 kHz behind D86 lead loops of 0.28 or 0.36 µH. With 0 µF inside each motor, the lead inductance changes motor terminal voltage and the full ideal source current reaches its outlet. Each cabled breakout link contributes 0.35 µH and 5 mΩ. The brake model draws an 11.93 A RMS fundamental at 25.83 kHz and 56% duty from the 60.15 V rail through the 2.2 Ω, 5 µH dump load. The model includes 200 harmonics for each source. It also checks the 6.67 kHz, 94% duty brake case and stacked links. [Ripple model](../../pdn/distributed_ripple.py)

The trial moves capacitance from the existing bulk positions to ten local brake cans, five core cans and 17 per breakout. Each outlet gets two cans on the motor side of its fuse. Five cans at each breakout entry buffer the corresponding cable. The brake bank is on the load side of the fuse and choke, in parallel with the commutation supply. A 1.5 µH choke shunted by 220 mΩ separates the bank from the core. The modeled brake fundamental through the five core cans falls to 0.97 A RMS combined. The trial uses 49 × 22 µF, or 1,078 µF nominal. At +20%, with 15 µF for board bypasses and 4 mF allowed in the motors, the precharge load is **5.309 mF** against 5.32 mF. The screened 100 V polymer C49233038 is Extended, with 29,275 in stock. Its 2.60 A rating at 100 kHz and 105 °C becomes 1.82 A at both carrier frequencies. No Basic match was found. [Polymer datasheet and ripple multipliers](https://datasheet.lcsc.com/datasheet/pdf/8685f4e01f0a8e82f7069acefad17517.pdf?productCode=C54915538#page=2) · [Stock](https://jlcpcb.com/partdetail/C49233038)

| One can, cabled, 25.83 kHz brake | Brake A RMS | Motor PWM A RMS, independent phases | Combined A RMS | Frequency-weighted rating used |
|---|---:|---:|---:|---:|
| Core, one +20% can among −20% cans | 0.31 | 0.72 | 0.78 | 43% |
| Local brake, same tolerance case | 2.00 | 0.29 | 2.02 | 110% |
| Breakout entry, same tolerance case | 0.15 | 1.71 | 1.72 | 94% |
| Outlet, same tolerance case | 0.16 | 1.88 | 1.89 | 100% |

The trial stays unfitted. At equal capacitance the local brake can carries 1.43 A RMS combined. The allowed capacitance mismatch raises that to 2.02 A. Motor phase alignment can produce a 5.35 A RMS 20 kHz fundamental at an outlet can before any brake contribution. A 1.5 µH, 35 A choke screened for the brake feed also showed zero JLCPCB stock. The zero-motor-capacitance cabled model gives 5.61 A RMS per fitted core can against 2.45 A at the dominant frequency. The model gives the load to qualify for an outlet filter and local brake bank. [Equal-can cases](../../tools/out/pdn/.work/hold-ripple/ripple.log) · [Tolerance cases](../../tools/out/pdn/.work/hold-ripple/ripple-mismatch.log) · [Choke screen](https://jlcpcb.com/partdetail/C53133010)

## D88 distributed bank and RS02 bench criterion

The component arrangement uses 116 µF on the core motor rail, 220 µF behind the brake fuse and 374 µF on each breakout. On each breakout, 242 µF sits at the trunk and one 22 µF can sits after each fuse. Two 47 µF cans and one 22 µF can fit the core reservoir space. One 22 µF can per outlet fits without moving the connectors or fuse clips. The fitted total is 1,084 µF nominal, up from 1,078 µF in the trial. With +20% tolerance, 15 µF for bypasses and 4 mF in the twelve motors, precharge sees at most **5.3158 mF of 5.32 mF**. C_PROT_BULK remains upstream. A 50 mΩ damper in the core-capacitor branch gives a modeled D54 cable-mode Q of 0.92. The brake reservoir receives power through a 1.5 µH choke shunted by 150 mΩ. The existing ceramics still close the commutation loop. [Network and ratings](../../pdn/distributed_ripple.py) · [Waveform calculation](../../tools/out/pdn/.work/d88-fit/pcb/motor-bound.log)

The RS02 manual gives 7 A rated phase-peak current with ±10% tolerance. The screening model uses 7.7 A and assumes a 20 kHz carrier. At 50% duty, the local capacitor supplies 3.85 A RMS and moves 96.25 µC per cycle. A 1.5 V peak-to-peak budget, 5% of the 30 V system minimum, leaves 1.269 V for charging after a 0.231 V step across the assumed 30 mΩ ESR. That requires **75.85 µF effective per motor**. At 7.7 A, opening the 0.36 µH D86 lead loop in 100 ns would produce 27.7 V without a local commutation path. Limiting transfer of that lead's stored energy from 58.8 to 60 V needs 0.15 µF at rated current. The charge criterion governs. The rated current comes from the manual. Carrier frequency, voltage ripple allowance and ESR are model inputs. The vendor does not publish the actual motor capacitance. The short and long D86 loops use 0.28 and 0.36 µH. Independent PWM clocks give a root-sum-square current across the twelve motors over the heating interval. Verify the carrier phase relation and the actual spectrum on hardware. [RS02 manual, rated current](https://files.seeedstudio.com/products/RobStride/Product%20Literature/RS02/RS02User%20Manual251112.pdf#page=3) · [Inverter capacitor RMS analysis](https://www.ams-publications.ee.ethz.ch/uploads/tx_ethpublications/round_JournalIEE_2006.pdf)

| Worst capacitor in each group | At 75.85 µF per motor | At 120 µF per motor |
|---|---:|---:|
| Core 47 µF | 0.68 A RMS, 33.6% of rating | 0.66 A RMS, 32.3% |
| Local brake 22 µF | 1.97 A RMS, 107.6% | 1.97 A RMS, 107.4% |
| Breakout trunk 220 µF | 2.81 A RMS, 127.1% | 2.07 A RMS, 94.5% |
| Outlet 22 µF | 0.46 A RMS, 26.0% | 0.35 A RMS, 19.7% |

The rating percentages weight each harmonic by its 105 °C current limit. The trunk's worst case combines motor PWM and a 6.67 kHz brake waveform. Its low-frequency rating is 1.05 A before summing the harmonic heating terms. The 25.83 kHz brake waveform controls the local brake rating. Equal brake cans reach 1.40 A RMS, or 76.4% of the frequency-weighted rating. One +20% can among −20% neighbors uses 107.6% during sustained braking. Weight the brake contribution by the fraction of time braking occupies the capacitor thermal averaging interval. The 105 °C dissipation limit is met at **86% braking occupancy or less** in that corner. The design retains the existing 22 µF candidate. Each can is specified for 2,000 h at 105 °C by the PA series endurance test. Installed life requires the measured can temperature and braking duty. [PA series capacitance, ripple multipliers and endurance](https://datasheet.lcsc.com/datasheet/pdf/8685f4e01f0a8e82f7069acefad17517.pdf?productCode=C54915538)

**BENCH.** The model crosses the trunk rating at about **110 µF effective per motor**. Use **120 µF** as the go/no-go value with a 30 mΩ ESR model. Measure input impedance at the RS02 power pins with the motor disabled. Check the biased capacitance at operating rail voltage with suitable isolation and confirm the per-can spectrum and temperature during sustained braking and walking. Keep the twelve motors' actual aggregate capacitance within 4 mF for precharge.

| Parts changed or added | LCSC | JLC catalog | Stock on 2026-12-05 |
|---|---|---|---:|
| Core and local brake 22 µF, breakout trunk supplement and outlet caps | [C49233038](https://jlcpcb.com/partdetail/C49233038) | Extended | 29,275 |
| Core 47 µF | [C49233039](https://jlcpcb.com/partdetail/C49233039) | Extended | 43,044 |
| Breakout 220 µF, retained | [C54915544](https://jlcpcb.com/partdetail/C54915544) | Extended | 2,081 |
| Core 50 mΩ 1 W damper | [C601088](https://jlcpcb.com/partdetail/C601088) | Extended | 16,591 |
| Brake 150 mΩ 2 W damper | [C2924565](https://jlcpcb.com/partdetail/C2924565) | Extended | 4,143 |
| Brake 1.5 µH choke | [C357270](https://jlcpcb.com/partdetail/C357270) | Extended | 320 |

The Basic parts screened lacked the ripple rating, package fit or hot current capacity. The choke is the stock-limited item. Its datasheet gives 27 A temperature-rise and 45 A saturation ratings. The modeled 25 A braking case plus 5 A RMS ripple is 25.5 A RMS. The worst modeled damper loss is 1.16 W. The fixed-brake transient checks use the new choke and both breakout links. The nominal motor rail stays at or below 60 V, and the model gives 117.2 V peak on the 150 V brake switch against the 120 V limit. The D34 tolerance case still requires the existing bench check. [Choke datasheet](https://media.digikey.com/pdf/Data%20Sheets/Tai%20Tech%20PDFs/TMPC_G.pdf) · [Simulation](../../tools/out/pdn/.work/d88-fit/pcb/sim.log)

KiCad parity DRC reports **0 errors, 0 opens and 0 parity differences** on both fitted boards, with 22 core and 16 breakout warnings. The project and rule files are byte-identical to their pre-bank versions. Circuit verification passes 390 checks with 48 open evidence items. Cross-board verification passes 13 checks and simulation passes 306. The shutdown timers remain at 0.208–0.446 s and 29.4–39.0 s. [Core DRC](../../tools/out/pdn/checks-drc.json) · [Breakout DRC](../../tools/out/breakout6/checks-drc.json) · [Verification](../../tools/out/pdn/.work/d88-fit/pcb/verify.log)

| 60 A core section | Before, mm 2 oz equivalent | Fitted, mm | Fitted width-based rise |
|---|---:|---:|---:|
| VBAT_RAW | 38.8 | 38.8 | 11.7 K |
| VBAT_PROT | 43.1 | 43.1 | 9.8 K |
| HS_DRAIN_NODE | 45.6 | 45.6 | 9.0 K |
| VBUS_MOTOR | 34.0 | 28.2 | 19.8 K |
| PWR_GND | 31.2 | 28.0 | 20.0 K |

All 16 width checks pass, including 11.2 and 10.6 mm on the two sides of the brake choke against 9.4 mm required. The protected AUX feed remains 10.8 mm and VBAT_AUX remains 13.8 mm. The full-board model peaks at 39.54 K with semiconductor heat included and gives 100.59 mV drop at 60 A. Motor-supply and ground vias peak at 2.79 A and 2.54 A with zero modeled barrel overloads. Scaling the same DC split to 100 A gives 4.64 and 4.23 A for the burst. [Width report](../../tools/out/pdn/.work/d88-fit/pcb/widths.log) · [60 A model](../../tools/out/pdn/.work/d88-fit/pcb/main60.json)

Core placement passes 62 of 70 and breakout placement passes 25 of 27. The eight core failures are the two TVS distances at 11.95 mm, four timer placement checks covered by the high-temperature parts, and the two existing 1.90 mm hardware clearances against 4.60 mm. The breakout's two failures are 4.02 mm at the fixed mounting-hole link lands against 4.60 mm and 2.89 mm at the outlet 4 clip against 3.00 mm. The breakout thermal model gives 3.71 K with 30 A spread evenly, 7.36 K with 15 A at each far outlet and 10.3 K with 50 A spread evenly. [Core placement](../../tools/out/pdn/.work/d88-fit/pcb/placement.log) · [Breakout placement](../../tools/out/breakout6/.work/d88-fit/pcb/placement.log) · [Far-outlet thermal model](../../tools/out/breakout6/.work/d88-fit/pcb/far30.json)

## D91 power button trial

**Superseded trial.** This section records the rejected design that switched raw battery power. Corrected D91 uses the existing computer-board enable. [Fitted circuit and measurements](#d91-fitted-power-button)

The original trial assumed D91 required a short press to ask the supervisor to shut down and a long press to remove both feeds in hardware. The fitted AUX fuse connects battery power directly to J_LINK. Dropping AUX_EN alone leaves VBAT_AUX live, so the trial puts a high-side MOSFET before the fuse. Its TPS2490 pulls AUX_EN low until the switched feed is up. The button latch's output controls the motor hot-swap and the new AUX switch through the existing SYS_PWR_EN. [D91 button sequence](../../POWER-SEQUENCE.md#power-button-and-shutdown-d91) · [TPS2490](https://www.ti.com/lit/ds/symlink/tps2490.pdf)

The trial removes the 17 references in the D85 timer and hold circuit and adds 34 references. It replaces the LM2903B at U_OFF_CMP with the TLV1702 already used in the fitted precharge circuit. The comparator filters the button, reports the press on P6, and clears the SN74HCS74 latch on a sustained press. The service switch grounds the latch's asynchronous clear. P4 grounds the same input after DONE falls. A power-up reset holds the latch off until the standby rail settles. The wired E-stop and J_LINK arm loop remain in the original circuit. [Trial contract](../../tools/out/pdn/.work/d91/stage_d91.py) · [Latch](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf) · [Comparator](https://www.ti.com/lit/ds/symlink/tlv1702.pdf)

The trial uses a 16.1 MΩ charge path and two parallel 220 nF C0G capacitors. The comparator trips at 11/21 of the standby rail before the latch clears. The timing calculation gives 4.153–6.869 s for a sustained press following a settled release, with 5.256 s nominal. The bound includes 20 nA comparator input bias and a 10 nA allowance for board leakage. It assumes at least 2 GΩ insulation resistance for the pair. Verify that assumption and the release filter with the actual button at temperature. Estimated added standby draw is 364 µA in RUN with the robot off and 869 µA with the service switch OFF. These figures cover the added circuit. [Timing and standby calculation](button_d91.py)

The proposed switch starts in series with a 3 mΩ current sense. At 11.6 A its nominal shunt loss is 0.40 W. The nominal controller power limit is 61 W and the nominal fault timer is 0.16 ms in limit. The X7R slew capacitor's biased capacitance and the output leakage still need bounds. Switch temperature, hot SOA, and the two new copper sections from shunt to switch and switch to fuse need qualification. [Linear MOSFET](https://www.infineon.com/assets/row/public/documents/24/49/infineon-isc035n10nm5lf2-datasheet-en.pdf)

The fitted D88 board remains in use. A new parity DRC gives 0 errors, 0 opens and 0 parity differences, with 22 warnings. The 390 circuit checks, 13 cross-board checks and 306 simulations pass for that board. The proposed placement puts signal pads and escapes across the RAW via field. In one refill, 87 existing RAW vias acquired the nets of overlapping pads. The routed trial left 82 opens. In an intermediate trial the 60 A return narrowed from 28.0 to 27.6 mm. With all original power vias held at their fitted positions and nets, the trial has **392 errors, 88 opens and zero parity differences**. The errors are 150 hole clearances, 101 solder-mask bridges, 92 shorts and 49 copper clearances. The mounting-hole keep-out also blocks a direct gate escape on the AUX switch. These findings rule out adopting the trial placement. The fitted board, project and rule files are byte-identical to the starting copies. [Trial DRC](../../tools/out/pdn/.work/d91/pcb/drc-protected.json) · [Fitted DRC](../../tools/out/pdn/.work/d91/source/drc-fitted.json)

The power-via-preserving trial still gives 27.6 mm of 2 oz-equivalent ground copper against the 28.0 mm minimum. Its RAW path gives 36.9 mm and the fuse-to-J_LINK AUX path gives 13.8 mm. The original protected-feed check ends at the first fuse clip, which the trial puts on a separate switched net. The replacement path needs independent width and continuity checks. The existing placement rules give 62 passes and eight failures, as on the fitted board. [Trial widths](../../tools/out/pdn/.work/d91/pcb/width-protected.log) · [Trial placement](../../tools/out/pdn/.work/d91/pcb/placement-protected.json)

| Trial part or value | LCSC | JLC catalog | Stock on 2026-12-05 |
|---|---|---|---:|
| TLV1702 comparator at U_OFF_CMP | [C2870937](https://jlcpcb.com/partdetail/C2870937) | Extended | 1,152 |
| TPS7A4001 standby regulator | [C55006](https://jlcpcb.com/partdetail/C55006) | Extended | 4,944 |
| SGM803B reset detector | [C699597](https://jlcpcb.com/partdetail/C699597) | Extended | 2,821 |
| SN74HCS74 Schmitt-input latch | [C2862638](https://jlcpcb.com/partdetail/C2862638) | Extended | 1,492 |
| 2N7002 | [C8545](https://jlcpcb.com/partdetail/C8545) | Basic | 5,285,253 |
| 330 kΩ | [C23137](https://jlcpcb.com/partdetail/C23137) | Basic | 600,051 |
| 100 kΩ | [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 15,424,603 |
| 100 nF 100 V X7R | [C28233](https://jlcpcb.com/partdetail/C28233) | Basic | 3,433,282 |
| 22 µF 25 V X5R | [C12891](https://jlcpcb.com/partdetail/C12891) | Basic | 3,175,841 |
| 100 nF 50 V X7R | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | 33,689,060 |
| 10 kΩ | [C25804](https://jlcpcb.com/partdetail/C25804) | Basic | 49,923,394 |
| 47 kΩ | [C25819](https://jlcpcb.com/partdetail/C25819) | Basic | 4,890,711 |
| 24 kΩ | [C23352](https://jlcpcb.com/partdetail/C23352) | Basic | 658,087 |
| 1 MΩ | [C22935](https://jlcpcb.com/partdetail/C22935) | Basic | 4,509,738 |
| 15 MΩ | [C3016111](https://jlcpcb.com/partdetail/C3016111) | Extended | 8,624 |
| 220 nF 50 V C0G | [C36911385](https://jlcpcb.com/partdetail/C36911385) | Extended | 1,226 |
| 1 µF 50 V X5R | [C15849](https://jlcpcb.com/partdetail/C15849) | Basic | 14,185,124 |
| TPS2490 AUX switch controller | [C139631](https://jlcpcb.com/partdetail/C139631) | Extended | 4,889 |
| ISC035N10NM5LF2 linear 100 V MOSFET | [C22408528](https://jlcpcb.com/partdetail/C22408528) | Extended | 100 |
| 3 mΩ 3 W sense shunt | [C481528](https://jlcpcb.com/partdetail/C481528) | Extended | 462 |
| 1 kΩ | [C21190](https://jlcpcb.com/partdetail/C21190) | Basic | 31,123,541 |
| 10 Ω | [C22859](https://jlcpcb.com/partdetail/C22859) | Basic | 4,844,134 |
| 1 nF 50 V X7R | [C1588](https://jlcpcb.com/partdetail/C1588) | Basic | 6,991,152 |
| SS210 100 V Schottky diode | [C14996](https://jlcpcb.com/partdetail/C14996) | Basic | 734,453 |

The screened Basic catalog lacked the required standby regulator, Schmitt latch, reset detector, linear-mode switch, 15 MΩ resistor and C0G timing value. The TLV1702 lets both comparators use the same half-supply reference across temperature. Suitable dedicated power-button controllers showed low JLC stock. The industrial LTC2955 had 495 units, the industrial LTC2954 had 197, and the STM6601 variant had 69. The trial's MOSFET and sense shunt also fall short of the high-stock preference. [LTC2955](https://jlcpcb.com/partdetail/C473668) · [LTC2954](https://jlcpcb.com/partdetail/C580654) · [STM6601](https://jlcpcb.com/partdetail/C2067209)


## D91 fitted power button

J_MASTER_PWR_SCREW connects the button to ground. Its falling edge couples through 1 µF to the gate of Q_OFF_HOLD. The existing 15 V-clamped MASTER_SRC supplies the starting pulse. Once switched 5 V rises, one LM2903B channel holds the gate low through D_OFF_OR. The other channel breaks that feedback on a sustained press. Grounding SYS_PWR_EN with the service switch or guarded P4 also releases the latch. The motor hot-swap opens and pdn2 disables its 12 V converter. The raw link contacts stay fused-live. [Operating sequence](../../POWER-SEQUENCE.md#power-button-and-shutdown-d91) · [LM2903B input and output limits](https://www.ti.com/lit/ds/symlink/lm2903b.pdf)

The contact filter uses 47 kΩ and 1 µF. P6 reads high while pressed. The supervisor must ignore the startup press and recognize a subsequent short press on release. During a continuous press, 2 MΩ charges 4.7 µF to 10/22 of the switched rail. Releasing the button closes the TS5A3167 and discharges the timing capacitor through 100 Ω. The calculated interval is **5.730 s nominal, 4.122–7.945 s over −40 to 85 °C**. The transient model cuts power at 5.576 s with the supervisor stopped. Simulated AUX_EN stays below 1 mV through continued hold and release, then rises on the next press. The motor-core standby budget is **4.592 mA at 42 V**, including the existing controller and clamp allowances. [Timing calculation](../../pdn/button_timing.py) · [Transient tests](../../pdn/sim.py)

The timing bound includes ±1% resistor tolerance, ±100 ppm/°C, 4 mV comparator offset, input bias, ±150 nA switch leakage, ±10% initial capacitance, ±6% environmental capacitance variation, the input filter and 20 ms for gate release. The film insulation allowance is 40 nA at threshold and the assembly allowance is 10 nA. Rubycon gives about +520 ppm/°C for this film. Measure hot leakage, capacitance drift, contact bounce and cold start before qualifying the physical 4–8 s interval. A ±10% X7R with its full ±15% dielectric tolerance exceeds the interval even before DC bias and aging. The Extended film capacitor and low-leakage reset switch meet the timing budget. [Rubycon MU series](https://www.rubycon.co.jp/wp-content/uploads/catalog-pmlcap/MU.pdf) · [Rubycon technical notes, pp. 6–7](https://www.mouser.com/pdfDocs/rubycon-mu-appnote.pdf) · [TI switch specifications](https://www.ti.com/lit/ds/symlink/ts5a3167.pdf)

The fitted design adds seven references and removes ten, taking the motor core from 292 to 289 parts. The removed parts are U_OFF_PC_TMR, Q_OFF_PC_PWR, D_OFF_RESET, C_OFF_MOTOR, C_OFF_PC, R_OFF_PC, R_OFF_PC_LOW, R_OFF_PC_TRIM, R_OFF_PC_DIS and R_OFF_PC_SET. The long-press timer replaces both shutdown deadlines. The retained comparator, dual MOSFET, latch MOSFET and steering diode already occupy their fitted footprints.

| Added, revalued or reused references | Fitted part | LCSC | JLC catalog | JLC stock, 2026-12-05 |
|---|---|---|---|---:|
| U_BTN_RESET | TS5A3167DBVR | [C128416](https://jlcpcb.com/partdetail/C128416) | Extended | 9,051 |
| C_BTN_TIME | 4.7uF 35V acrylic 10% | [C3778321](https://jlcpcb.com/partdetail/C3778321) | Extended | 1,454 |
| C_BTN_EDGE, C_BTN_FILTER | 1uF 50V X5R | [C15849](https://jlcpcb.com/partdetail/C15849) | Basic | 14,183,068 |
| R_BTN_FB, R_BTN_BIAS, R_OFF_PULL, R_OFF_GATE | 100kohm 1% | [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 15,426,490 |
| R_BTN_DIS, R_OFF_RESET | 100ohm 1% | [C22775](https://jlcpcb.com/partdetail/C22775) | Basic | 13,782,605 |
| R_OFF_MOTOR | 2Mohm 1% | [C22976](https://jlcpcb.com/partdetail/C22976) | Basic | 654,826 |
| R_OFF_TH_HI | 12kohm 1% | [C22790](https://jlcpcb.com/partdetail/C22790) | Basic | 1,233,347 |
| R_OFF_P6 | 47kohm 1% | [C25819](https://jlcpcb.com/partdetail/C25819) | Basic | 4,890,986 |
| R_OFF_TH_LO | 10kohm 1% | [C25804](https://jlcpcb.com/partdetail/C25804) | Basic | 49,926,904 |
| C_OFF_BYP, C_OFF_PC_BYP | 100nF 50V X7R | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | 33,685,062 |
| U_OFF_CMP | LM2903BIDR | [C2869804](https://jlcpcb.com/partdetail/C2869804) | Extended | 191,121 |
| D_OFF_OR | BAW56 | [C181106](https://jlcpcb.com/partdetail/C181106) | Extended | 68,207 |
| Q_OFF_HOLD | LBSS84LT1G | [C8492](https://jlcpcb.com/partdetail/C8492) | Extended | 135,884 |
| Q_OFF_SENSE | 2N7002DW-7-F | [C83571](https://jlcpcb.com/partdetail/C83571) | Extended | 292,471 |
| Q_PCOFF | 2N7002 | [C8545](https://jlcpcb.com/partdetail/C8545) | Basic | 5,285,317 |
| U_PDN_IO_EXP | TCA9534PWR | [C783615](https://jlcpcb.com/partdetail/C783615) | Extended | 9,470 |
| SW_ONBOARD_MASTER_PWR | SK12D07VG3 | [C431547](https://jlcpcb.com/partdetail/C431547) | Extended | 62,905 |
| J_MASTER_PWR_SCREW | KF128-2.54-2P | [C474920](https://jlcpcb.com/partdetail/C474920) | Extended | 15,916 |

The reset switch and film capacitor are the two new Extended types. Their JLC listings showed 9,051 and 1,454 units, respectively. The other new references and all three resistor value changes use Basic types.

The final placement-only parity check found zero errors and 25 opens before scripted routing. The timing circuit reuses the former timer's signal vias across the protected feed. The starting pulse and latch feedback terminate beside Q_OFF_HOLD at the link. All 2,193 existing power and ground vias retain their identities, nets, diameters, drills, coordinates and free-via settings. Standalone KiCad reports **0 errors, 0 opens and 0 parity differences**, with the same 22 warnings by category as the baseline. The shared check wrapper also reports an unavailable Inductor_SMD library for the existing brake choke, bringing its warning count to 23. All 16 width checks pass, including 10.8 mm to the AUX fuse, 13.8 mm from fuse to link and 28.0 mm motor return. Circuit, cross-board and simulation checks pass 390/390, 13/13 and 306/306. The placement review still passes 62/70 with no courtyard overlaps. Its eight earlier findings concern the two TVS distances, two mounting-hole radii and heatsink or main-copper proximity of each overload-timer part. [Parity DRC](../../tools/out/pdn/checks-drc.json) · [Width measurements](final-widths.json) · [Placement measurements](final-placement.json)

The shared single-item current screen flags 2,982 items, down from 2,986 before D91, with no new findings. It applies each net’s full current separately to each track, via and pour. The board-specific 16-path check sums the copper crossing each bottleneck over the six layers. The reset-switch 5 V branch uses 0.55 mm inner copper against the single-track screen’s 0.513 mm. [Shared check](../../tools/out/pdn/checks.json) · [Before and after](../../tools/out/pdn/.work/d91-compact/current-screen-delta.json)
