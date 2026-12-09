# Test board: procedures, predictions and safety

Each test lists what is measured, the prediction with its source, the tolerance, and what a mismatch means for the main boards. Sections and their purpose are in `TEST-PLAN.md`; the firmware is `firmware/testbed/testbed.ino`.

## Safety

- **Voltages.** The actuator bus and the hot-swap input run up to 60 V DC. Treat every terminal, the XT30 ports and the dump resistor as live while a supply is connected. Work one-handed on a live board; keep the board on a non-conductive mat.
- **Stored charge.** C_ACT_BULK (220 µF) holds 0.4 J at 60 V. The bus has no bleeder of its own. It discharges through the chopper's supply and the brake stage (a few mA while the bus is above about 15 V) and then through the backup divider (R_CB, 116.7 kΩ, a time constant near 26 s). After switching off, wait one minute and check T_DUMP_P to ground with a meter (under 5 V) before touching the board or unplugging an actuator.
- **The brake fires when the supply is absent.** Rev B's relative trigger compares the bus with the supply side of D_IN (T_VSUP). With nothing on T_VSUP and more than about 1 V on the bus, the chopper turns on, as the core's does with the pack absent. Keep the dump resistor unplugged whenever the bus is fed from T_DUMP_P alone, unless the test wants the chopper to dump.
- **Fuses.** Each supply goes through an inline fuse at its terminal: 15 A on T_VSUP, 2 A on T_VIN_HS. Set the bench supplies' current limits before connecting: 1 A for the hot-swap tests, 3 A for first power of the bus.
- **The dump resistor** (10 Ω, 100 W, aluminium housing) gets hot. Bolt it to a heat sink or metal plate, away from wiring. At 60 V it takes 360 W while the chopper is on; the chopper's duty limits the average only while regeneration lasts.
- **Moving parts.** In R1 two actuators are coupled by a shaft. Clamp both to the bench, guard the coupling, and keep hands clear while CAN commands are live. Set each motor's `CAN_TIMEOUT` (ACTUATORS.md section 8; 20000 = 1 s) so a motor stops if the XIAO hangs.
- **Eye protection** for the hot-swap short-trip tests and the first power of the bus.
- **USB ground.** The XIAO's USB ground is the board's ground, which is the bench supplies' negative. Use a laptop on battery or a USB isolator if the supplies' negatives are earthed.

## Test-point key

The silk beside each test pad carries a short name (the reference designators are hidden on the board). This text uses the full reference.

| Silk | Reference | Net | Silk | Reference | Net |
|---|---|---|---|---|---|
| DRN | TP_HS_DRAIN_NODE | HS_DRAIN_NODE | LDG | TP_HSL_GATE | HSL_GATE |
| G1 | TP_HS_GATE_Q1 | HS_GATE_Q1 | 3V3 | TP_3V3 | +3V3 |
| GAT | TP_HS_GATE_COMMON | HS_GATE_COMMON | DRV | TP_CHOP_DRV_OUT | CHOP_DRV_OUT |
| BST | TP_HS_BST | HS_BST | CHG | TP_CHOPPER_GATE | CHOPPER_GATE |
| OUT | TP_VOUT_HS | VOUT_HS | BRK | TP_BRAKE_DRAIN | BRAKE_DRAIN |
| TMR | TP_HS_TMR | HS_TMR | BSN | TP_VBUS_SNS | VBUS_SNS (backup divider) |
| FLT | TP_HS_FLT | HS_FLT | BKO | TP_BK_OUT | BK_OUT (brake trigger node) |
| INP | TP_HS_INP | HS_INP | REF | TP_REF_CHOP | REF_CHOP |
| K+ | TP_HS_VIN_KELVIN | HS_VIN_KELVIN | CHN | TP_CHOP_N | CHOP_N |
| K- | TP_HS_SENSE_KELVIN | HS_SENSE_KELVIN | VCH | TP_VCHOP | VCHOP |
| LDG | TP_HSL_GATE | HSL_GATE | BUS | TP_VBUS_ACT | VBUS_ACT |
| MID | TP_MID | MID_IN (middle input, supply side of R_MW) | PRS | TP_PR_SNS | PR_SNS (ready node) |
| MSN | TP_MID_SNS | MID_SNS (lower-pack node) | RDY | TP_PR_OK | PR_OK |
| TSN | TP_TOP_SNS | TOP_SNS (upper-pack node) | R25 | TP_REF25 | REF25 |
| MOK | TP_MID_OK | MID_OK | GND | TP_GND_1 to TP_GND_6 | GND |

Ground pads: TP_GND_1 is at the end of the hot-swap row (after INP), TP_GND_2 beside LDG, TP_GND_3 beside 3V3, TP_GND_4 beside the bulk capacitor, TP_GND_5 at the west end of the brake row (BSN to VCH), and TP_GND_6 under the sense row (MID to R25), beside J_MID.

## Off-board items (US sources, Amazon first)

| Item | Use | Source | Approx. |
|---|---|---|---|
| Seeed XIAO ESP32-C6 (or C5) | The board's controller | Amazon (Seeed Studio store) | $6–10 |
| Two 1x7 2.54 mm female headers, 8.5 mm (or the XIAO's own male strips) | XIAO mounting | Amazon | $5 per pack |
| Inline blade-fuse holders, 14 AWG, with 2 A and 15 A ATO fuses | Supply fuses | Amazon | $8 |
| 10 Ω 100 W aluminium-housed resistor | Dump resistor (T_DUMP_P to T_DUMP_N) | Amazon | $8 |
| 100 Ω 25 W (or 50 W) aluminium-housed resistor | Hot-swap load (T_VOUT_HS to T_HS_LOAD) | Amazon | $6 |
| 10 kΩ B3950 NTC beads on leads | J_NTC1; in section S, taped beside the thermocouple so each logged threshold carries a temperature | Amazon | $6 per pack |
| K-type thermocouple bead and a meter that reads it (many DMMs do) | Section S board temperature | Amazon | $10–15 |
| Freeze spray (component cooler aerosol, rated to about −50 °C) | Section S cold step | Amazon | $10–15 |
| Hot-air rework station with temperature setting | Section S hot step | Amazon | $40–70 |
| Polyimide (Kapton) tape | Holding the thermocouple and NTC on the board | Amazon | $6 |
| JST GH 1.25 mm 5-pin cable, or two 5-pin pigtails, 30 AWG, at the robot's link length | Section L test cable on J_LINK_N and J_LINK_F | Amazon | $8 per pack |
| GH1.25 2-pin pigtails | J_CAN to an RS03 or RS04 CAN plug | Amazon | $7 per pack |
| M3 ring lugs, M3 x 8 screws and nuts, 14 AWG silicone wire | Terminals | Amazon or Lowe's | $10 |
| Stock RS02/RS06 XT30(2+2) leads | Ports A and B | Shipped with the motors | — |

The owner's own instruments: two 0–60 V bench supplies (one for most tests; two for R2's optional part, R3 and section S), a DMM with a 10 A range and 0.05 % DC accuracy, and a two-channel oscilloscope (100 MHz or better) with 10x probes and short ground springs.

## First power (every board, before any test)

1. Fit the hand-fit parts (`HAND-FIT.md`). Do not plug in the XIAO yet.
2. With no supply: ohmmeter from T_VSUP, T_DUMP_P, T_VIN_HS and T_VOUT_HS to ground. Each should read above 1 kΩ after the capacitors charge. **A short means a placement or solder fault; stop.**
3. Check the XT30 signal pins with a stock lead and a meter: the lead's CAN_H wire must reach `J_PORT_A` pad 4 (the footprint's assumption, breakout6 open item). **If it reaches pad 3, the breakout's footprint swaps CAN_H and CAN_L; record it and swap the two in the breakout before its order.**
4. Plug in the XIAO on USB alone. Flash `testbed.ino`. It prints both INA237 manufacturer IDs (0x5449) and the CAN controller state. **A missing INA at 0x41 or 0x44 means an address strap or I2C fault.**
5. On USB alone, read with the DMM: the XIAO's 5 V pin at least 4.6 V (the sense comparators run from it, and their inputs sit at 2.5 V; the LM2903B's input range ends 2 V below its supply over temperature, SLCS005AH 5.6); TP_REF25 2.500 V ±5 mV (LM4040A, ±0.1 %, SNOS633N). The firmware's `c` command prints PR_OK 1 (no pack, no rail) and MID_OK 0 (no middle input). **A low 5 V pin means a weak USB port or cable; use another before section S.**
6. Bus, no actuators, no dump resistor: bench supply on T_VSUP at 3 A limit, raised to 48 V. The bus sits a diode drop below the supply, so the relative trigger stays off. Read with the DMM: TP_VCHOP 14.3 V ±0.5 V (the 1SMA4744A's 15 V Zener less a base-emitter drop); TP_REF_CHOP 2.500 V ±5 mV (the LM4040A on VCHOP); TP_VBUS_SNS about 1.93 V (48 V less the diode, x 4.7 / 116.7). CHOP_SENSE must read high (chopper off). **If the chopper is on at idle, the brake stage or its pin map is wrong (Q_BK, Q_BKC and the comparator's half 1); stop and probe TP_BK_OUT, which sits well below REF_CHOP at idle, before any further test.**

## H. Hot-swap (TPS48111 copy, shunt 0.1 Ω)

Set-up: bench supply 2 A limit, through the 2 A fuse, to T_VIN_HS and T_GND_HS. The 100 Ω load between T_VOUT_HS and T_HS_LOAD; Q_HSL switches its low end. DMM on TP_HS_VIN_KELVIN to TP_HS_SENSE_KELVIN (the shunt's sense pads). Scope ground on TP_GND_1.

| Test | How | Prediction (source) | Tolerance | A mismatch means |
|---|---|---|---|---|
| H1 Enable threshold | INP on (firmware `i1`). Raise VIN from 10 V. Note the VIN at which the gates rise (TP_HS_GATE_Q1). | 12.8–13.2 V: V(UVLOR) 1.16–1.20 V (SLUSEE5E table 7.5) x (100 k + 10 k) / 10 k, 1 % resistors | ±0.3 V | Outside: the DGX pin map or the EN divider is wrong. A core respin risk. |
| H2 Overload threshold and wait | VIN 20 V, Q_HSL on (`l1`, 0.2 A). Raise VIN slowly. At the first rise of TP_HS_TMR, read the DMM. Then hold, and time TMR to FLT (TP_HS_FLT falls) and the gates falling. | 22.6–29.0 mV (0.226–0.290 A), the core's 113–145 A band scaled by 1/500 (P58, +1.6 % for the slew filter); wait 1.55–6.18 s (P36) | Threshold within the band; wait within the band | Threshold outside: the IWRN level or the P58 filter's shift is wrong, so the core's overload rating (D79, P51) moves. Wait outside: the timer bank's DC-bias loss differs from P36. |
| H3 Short-trip threshold | VIN 30 V, load step by Q_HSL (`p20`: 20 µs pulse). Raise VIN by 2 V a step until the trip latches (FLT low); reset with INP (`i0`, `i1`). The trip current is VIN / (100 Ω + R_DS(on)). | 36.2–50.0 mV, 0.362–0.500 A, so a trip between VIN 36 and 50 V (the core's 181–250 A band, P58) | Within the band | Outside: the ISCP level or the Kelvin filter is wrong; the core's short trip (and the sim4 overshoot that rests on it) moves. |
| H4 Short-trip delay and turn-off | VIN 55 V, one 20 µs step. Scope: CH1 TP_HSL_GATE (trigger, rising), CH2 TP_HS_GATE_COMMON, then TP_HS_GATE_Q1. | Gate common below 1 V within about 2 µs of the step: 1.0 µs typ, 1.4 µs max internal delay (`sim/circuits/results/tps48111-validation.json`, internal_delay_us), plus the Kelvin filter (4.7 Ω, 100 nF, 0.47 µs time constant) and the PD discharge (142–185 ns for 47 nF, same file) | ±30 % on the delay | Longer: `tps48111.py`'s delay is short, so sim4's turn-off overshoot (`sim4-bench.json`) is optimistic; re-run sim4 with the measured delay before the core's step 7. |
| H5 BST and gate charge | VIN 48 V, gates on, no load. Scope TP_HS_BST to TP_VOUT_HS (two probes, math). | BST holds above its UVLO with three gates; gates reach about 11–12 V above the source (SLUSEE5E charge pump) | — | A sag means C_HS_BST + C_HS_BST2 is too small for three gates; change the core's value. |

## R. Actuator bus

Set-up: bench supply or M18 pair through the 15 A fuse to T_VSUP and T_GND_SUP. Actuators on ports A and B by their stock XT30(2+2) leads (RS02, RS06), or by power wires plus the GH pigtail on J_CAN (RS03, RS04). Dump resistor on T_DUMP_P and T_DUMP_N except in R2. Firmware logs INA A and INA B (shunt and bus) and CAN feedback.

**R1. Regeneration fraction.** Couple two identical actuators shaft to shaft. Actuator A runs a speed profile (accelerate to 20 rad/s, hold, stop); B holds a torque against it (`t <id> <Nm>`, start at 2 N·m). Log at the INA's 84 µs conversion. For the braking actuator: f = −∫P_bus dt / ∫τω dt over the braking intervals, P_bus = V_bus × I_shunt from its INA, τ and ω from its CAN feedback.
- Prediction: `sim/scenarios/motor.py` `bus_power` at the regen_max and loss_max ends (scenarios REPORT.md sections 7 and 10): f between about 0.29 and 1 depending on speed and torque; the measurement places it.
- Tolerance: INA237 gain error ±0.1 % and the ASR's 1 % give ±1.5 % on P_bus; CAN torque is the motor's estimate (no stated accuracy), so f carries the torque estimate's error.
- Mismatch: f near 1 on the RS04 pair means the heavy robots need the larger brake (TEST-PLAN R1).
- Keep each port under 15 A continuous (the XT30(2+2) rating and the field-solve case); the firmware prints a warning above it.

**R2. The actuators' over-voltage trip.** Dump resistor unplugged (the relative trigger turns the chopper on as soon as the bus passes the first supply by 0.8 V, but with no resistor it switches nothing). One idle actuator on port A (enabled, zero torque). A second bench supply on T_DUMP_P (bus) and T_GND_SUP; D_IN blocks it from the first supply. Raise in 0.1 V steps from 55 V, 2 s a step. Log INA A's bus voltage, the DMM on T_DUMP_P, the actuator's `VBUS` (0x701C) and its fault bit 3.
- Prediction: unknown; that is the test. The design assumes a trip at about 60 V.
- Stop at 59.92 V (the core brake's top) unless doing the optional part (TEST-PLAN R2, at the owner's risk).
- Mismatch: a trip inside 59.16–59.92 V means the core's brake band must move down, or 14S option a/b/c (REPORT.md 11.3) is decided by it.

**R3. Brake chopper (rev B copy): switching and backup level.** The relative trigger's thresholds and their temperature steps are in section S1; this step covers the switching edge and the backup level.
- Switching edge: dump resistor on, no actuators. Supply 1 on T_VSUP at 40 V. Supply 2 on T_DUMP_P at 41.5 V with a 1 A limit. The chopper turns on 0.8 V above supply 1, the resistor pulls the bus down past the release level, and the chopper cycles; supply 2's limit keeps the resistor under 45 W. Scope CH1 TP_CHOP_DRV_OUT (trigger, falling), CH2 TP_BRAKE_DRAIN, ground spring to TP_GND_5. Read the ring frequency f at turn-off and the loop L = 1 / ((2πf)² x 4.2 nF). Run `sim/circuits/sim_brake.py` at that L and 4 A (40 V into 10 Ω) and compare the peak drain voltage. Tolerance ±3 V. A larger measured peak means the model's diode or switch is wrong; the core's brake overshoot (`brake-bench.json`) is then optimistic.
- Backup level, without passing 60 V: dump resistor unplugged, supply 1 on both T_VSUP and T_DUMP_P (so the relative trigger stays off). Read V(TP_VBUS_SNS) and V(T_DUMP_P) at 40 V and at 55 V, and V(TP_REF_CHOP). The trip is the bus voltage at which the straight line through the two points reaches REF_CHOP. The line includes the hysteresis leg's pull while the chopper is off, so it gives the rising trip directly. Prediction: 62.1 V with nominal parts (REF_CHOP x 116.7 / 4.7 = 62.07 V, plus 0.05 V from the hysteresis leg's pull); 60.7–63.4 V over part tolerances at 25 °C (`testbed/predict_revb.py`); the core band is 59.50–64.75 V over −40 to 85 °C (revb REPORT section 2). Tolerance ±0.05 V between the extrapolated and the directly measured trip, if the optional direct step is run. A level outside the core band means the divider or the LM4040A is not what the core assumes; the backup and the cutoff (60.18–61.85 V) then act in another order.
- Optional, direct: two supplies in series on both T_VSUP and T_DUMP_P, raised slowly past 61 V with no actuator on the board, until CHOP_SENSE goes low. Then lower until it goes high: hysteresis 0.23–0.29 V (revb REPORT section 2).
- Pin maps: a working chopper proves the LM4040A, LM2903B and UCC27517 pin maps; the S1 thresholds prove the DMMT5401 pairs'. VCHOP must stay above 13 V during sustained chopping (scope TP_VCHOP); a sag means the BCP56 follower is starved, a core risk.

**INA and ASR land check.** Bus 24 V, a 2 Ω 100 W load (or an actuator holding torque) on port A, the DMM's 10 A range in series. INA A's current must agree within ±1.5 %. Repeat on port B. A larger error points at the ASR land's Kelvin pads (`SHUNT_ASR5_KELVIN`), which the core's 60 A path uses.

## S. Rev B sense stages: thresholds at three temperatures

These are copies of the core's rev B stages (P59) with the core's parts and values (`TEST-PLAN.md` section S). Each stage is measured three times: at room temperature, at about 85 °C under hot air, and at about −20 °C under freeze spray. **The predictions below were written before any measurement**, by `testbed/predict_revb.py` (results in `testbed/predictions/revb-bench.json`). That script runs `sim/circuits/revb/revb.py` unchanged, at the bench conditions given here, with the makers' models (TI LM2903B; onsemi MMBT5401, MMBT5551, 1N4148). Its docstring states the two things it adds: a −20 °C gain row taken from the onsemi model's temperature shape, and part tolerances at each temperature instead of over −40 to 85 °C.

**Values changed 2026-12-09 (P59 stability basis, P60):** `R_CB_T1`, `R_CB_B`, `R_MID_T`, `R_MID_B` (24k), `R_TOP_E`, `R_TOP_L` are 0.1 % thin film, `R_TOP_E2` is 1k and `R_PR_E` 82k. The step tables below still quote the earlier values; the current predictions are `predictions/revb-bench.json` and the table `predict_revb.py` prints (ready 2.46–2.90 V at 25 °C, lower pack 12.78–13.27 V, upper pack 12.84–14.00 V). Regenerate the step tables from it before the bench.

**What each column means.**
- *Nominal*: nominal parts. The ngspice figure is the expected reading; the closed form is beside it.
- *Range*: the reading any good board may give at that temperature, over 1 % resistors (plus 100 ppm/K), the LM4040A's limits, the comparator's offset and revb.py's gain, VBE and pair-match bounds. It spans both the closed form and ngspice at the closed form's corners.
- *Shift from 25 °C*: the change on one board between its room reading and the hot or cold one. The parts' room-temperature tolerances cancel in it, so it is the sharper test of the temperature claims. Its range takes each part at the same end of its tolerance at both temperatures.

**Temperature method.**
- Tape the thermocouple bead (polyimide tape) to the board beside the stage's transistors, and the NTC1 bead beside it; the firmware prints the NTC reading with every change of a comparator output, as an `S` line. Convert it with T = 1 / (1/298.15 + ln(R/10 kΩ)/3950) K, R = 10 kΩ x n / (4095 − n).
- Hot: hot air at about 100–120 °C, the nozzle 5–10 cm off the board, moving over the whole stage, until the thermocouple holds 80–90 °C for 30 s. Then take the reading while holding it. The air heats the transistors, the LM4040A, the LM2903B and the resistors together, as the core's own heat does in use; the predictions assume all of them at the thermocouple's temperature.
- Cold: short bursts of freeze spray on the stage until the thermocouple reads about −20 °C. The board warms within seconds, so sweep quickly and read the thermocouple at the moment the output changes; repeat as it warms to collect several (temperature, threshold) pairs, which give the slope as well. Frost or condensation can leak across the 100 kΩ nodes: discard readings taken with visible frost or water, and let the board dry before raising a supply again.
- Tolerance from the method: the thermocouple reads the board surface, and a part can sit 10 K from it under hot air or spray. The per-kelvin slopes below turn that into volts.
- Sweep slowly near a threshold: 10 mV steps, about 1 s each, for the brake and ready stages; 20 mV steps, 0.5 s each, for the weak-pack stage (its filters are 40–47 ms). The DMM's 0.05 % adds under 5 mV at these readings.

### S1. Brake relative trigger (core U_CHOP_COMP half 1, Q_BK, Q_BKC)

**Set-up.** Dump resistor unplugged, no actuators. Supply 1 (the pack) on T_VSUP at 40.00 V, 0.5 A limit. Supply 2 (the bus) on T_DUMP_P, 0.5 A limit, starting at 39 V; D_IN blocks it from supply 1, and the bus sits at whichever is higher (supply 1 less a diode, or supply 2). DMM directly between the T_VSUP and T_DUMP_P lugs (it reads the bus minus the pack). Raise supply 2 until CHOP_SENSE goes low (firmware `S` line; scope or DMM on TP_CHOP_N): that DMM reading is the **trigger**. Lower it until CHOP_SENSE goes high: the **release**. Their difference is the **hysteresis**. Probe ground: TP_GND_5. TP_BK_OUT sits at REF_CHOP (2.5 V) at each threshold.

| Step | Thermocouple | Trigger, V above the pack: nominal ngspice (closed form) | Range | Shift from 25 °C | Release, V above the pack: nominal ngspice (closed form) | Range | Hysteresis nominal, range |
|---|---|---|---|---|---|---|---|
| S1a room | 25 °C | 0.79 (0.783) | 0.72–0.88 | — | 0.43 (0.434) | 0.34–0.53 | 0.36, 0.31–0.40 |
| S1b hot | 85 °C | 0.78 (0.773) | 0.70–0.88 | −0.01 (−0.03 to +0.01) | 0.41 (0.417) | 0.31–0.53 | 0.37, 0.31–0.41 |
| S1c cold | −20 °C | 0.80 (0.793) | 0.71–0.90 | +0.01 (−0.01 to +0.03) | 0.44 (0.448) | 0.34–0.56 | 0.36, 0.30–0.40 |

- Slope: about −0.2 mV/K on the trigger and −0.3 mV/K on the release, so 10 K of thermocouple error moves them by under 5 mV.
- Tolerance: inside the range at each step, and the shift inside its range ±10 mV.
- **A mismatch means:**
  - Trigger outside 0.70–0.93 V at any step (the core window, revb REPORT section 1): the core's brake fires early (dumping at idle on a sagging pack) or late (the bus nears the actuators' 60 V trip in regeneration). Rev B's stage values need changing before the core order.
  - Release under 0.30 V: the core may not release when the bus returns to the pack level; rev B's claim of at least 0.30 V fails.
  - A shift larger than its range: the matched pair does not cancel its VBE drift as revb.py assumes (a poor match inside the DMMT5401, or a gradient between the two packages). Recompute the core's −40/85 °C window with the measured slope.

### S2. Precharge-ready (core U_CMP_B half 1, Q_PR, REF25)

**Set-up.** VIN_HS stands for the pack (VBAT_PROT) and VOUT_HS for the motor rail (VBUS_MOTOR). Hot-swap off (`i0`); the 100 Ω load disconnected. Supply 1 on T_VIN_HS at 48.00 V (2 A fuse, 0.2 A limit). Supply 2 on T_VOUT_HS (positive) and T_GND_HS, 0.1 A limit, starting at 40 V; keep it below supply 1, since the hot-swap transistors' body diodes conduct from VOUT_HS to VIN_HS. DMM from TP_HS_VIN_KELVIN (K+) to TP_VOUT_HS (OUT): it reads the pack minus the rail. Raise supply 2 until PR_OK goes high (`S` line; TP_PR_OK): that reading is the **ready level**. Probe ground: TP_GND_6. TP_PR_SNS crosses TP_REF25 at the threshold.

| Step | Thermocouple | Ready, V below the pack: nominal ngspice (closed form) | Range | Shift from 25 °C, ngspice (closed form, its range) |
|---|---|---|---|---|
| S2a room | 25 °C | 3.48 (3.67) | 3.38–3.93 | — |
| S2b hot | 85 °C | 3.30 (3.48) | 3.14–3.75 | −0.18 (−0.19, −0.31 to −0.07) |
| S2c cold | −20 °C | 3.63 (3.86) | 3.46–4.26 | +0.15 (+0.19, +0.06 to +0.34) |

- The closed form reads about 0.19 V above ngspice at nominal parts; revb REPORT section 3 shows the same gap (closed form 2.19–3.48 V, ngspice 2.13–3.06 V; R_PR_E 82k). The board decides which is closer.
- Slope: about −3 mV/K hot and −3 to −4 mV/K cold (Q_PR's VBE), so 10 K of thermocouple error moves the level by 0.03–0.04 V.
- Tolerance: inside the range at each step; the shift inside its range ±0.04 V.
- **A mismatch means:**
  - Under 2.13 V at any step (the core's lowest level, which `pdn/sim.py` uses for the latest hand-off): the precharge hands over later than the core's window and timer assume; re-run `sim/circuits/revb/precharge.py` with the measured level.
  - Over 3.48 V (the largest switch-on step `pdn/sim.py` takes): the hand-off step into the rail capacitors is larger than the core's analysis covers.
  - A shift outside its range: the VBE temperature coefficient revb.py uses is wrong; recompute the core's −40/85 °C band with the measured slope.

### S3. Weak-pack check, each 5S pack (core U_CMP_MID, Q_TOP, Q_TOPN)

**Set-up.** VIN_HS stands for the pack's top (VBAT_PROT); J_MID takes the middle wire through R_MW, the 1 kΩ that stands for the one in series with the middle wire inside the battery adapter (revb.py `RMW`). Hot-swap off (`i0`). Supply 1 on T_VIN_HS (2 A fuse, 0.2 A limit). Supply 2 on J_MID pad 1 (positive) and pad 2, 0.1 A limit. MID_OK (`S` line; TP_MID_OK) is high only while both packs are above their trip. Probe ground: TP_GND_6.
- **Lower pack:** supply 1 at 36.00 V, supply 2 lowered from 16 V. DMM from TP_MID to TP_GND_6. MID_OK falls at the **lower-pack trip**. TP_MID_SNS crosses TP_REF25 there.
- **Upper pack:** supply 2 at 18.00 V, supply 1 lowered from 36 V. DMM from TP_HS_VIN_KELVIN to TP_MID (it reads the upper pack). MID_OK falls at the **upper-pack trip**. TP_TOP_SNS crosses TP_REF25 there.

| Step | Thermocouple | Lower pack trips below, V: nominal ngspice (closed form) | Range | Shift from 25 °C | Upper pack trips below, V: nominal ngspice (closed form) | Range | Shift from 25 °C, ngspice (closed form, its range) |
|---|---|---|---|---|---|---|---|
| S3a room | 25 °C | 13.98 (13.98) | 13.72–14.24 | — | 13.44 (13.51) | 13.01–14.03 | — |
| S3b hot | 85 °C | 13.98 (13.98) | 13.49–14.48 | 0.00 (−0.22 to +0.24) | 13.41 (13.46) | 12.76–14.20 | −0.03 (−0.05, −0.34 to +0.25) |
| S3c cold | −20 °C | 13.98 (13.98) | 13.55–14.42 | 0.00 (−0.17 to +0.18) | 13.49 (13.58) | 12.84–14.38 | +0.06 (+0.08, −0.18 to +0.35) |

- The lower pack is a divider against REF25, so it moves only with the LM4040A's drift, the resistors' 100 ppm/K and the comparator's offset; the nominal reading stays put. The upper pack moves with the difference of Q_TOP's and Q_TOPN's VBE, about −0.5 to −1.7 mV/K.
- Tolerance: inside the range at each step; the shift inside its range ±0.05 V.
- **A mismatch means:**
  - A trip under 12.5 V (2.5 V a cell, our assumed floor): the core lets a 5S pack run lower than the check intends.
  - A trip over 14.67 V (the upper share of a 30 V two-wire 10S pack with the 51k/82k stand-in, D96): the core would refuse a pack D96 requires it to run.
  - A shift outside its range on the upper pack: the NPN-PNP VBE pair does not track as revb.py assumes; recompute the core's band.
- Open middle wire, as on the core (revb REPORT section 4): with J_MID open and supply 1 at 36 V, MID_OK must read 0 and TP_MID_SNS under 1.4 V. With 60 V on VIN_HS and J_MID open, R_TOP_E (0.1 W) dissipates about 0.1 W; keep that case short. The core has the same case with an open middle wire at its 58.8 V maximum (about 94 mW).

## L. I2C link over the robot's cable length

**What is in the path** (`TEST-PLAN.md` section L): the XIAO's I2C bus with the logic board's 2.2 kΩ pull-ups, the pdn2 level shifter (BSS138, gate on 3.3 V), J_LINK_N, the test cable, J_LINK_F, the core's 4.7 kΩ pull-ups to +5V_LINK behind 100 Ω, and an INA237 at 0x40 standing for the core's INA238. The bus runs at 100 kHz, the robot's link speed (pdn P13, pdn2 P23).

**Set-up.**
1. Cable: the robot's whole link length in one cable, the logic-to-pdn2 run and the pdn2-to-core run added together (the repository does not record these lengths; measure them on the robot's harness route, and write the length in the result). Solder wire n to pad n at both rows (`HAND-FIT.md`).
2. First, idle: no actuator running. Firmware `k60`. It prints DEVICE_ID, then one `L` line a second with the error counts, and a result line.
3. Lay the cable along port A's actuator power lead for its full length, taped to it, as the robot's harness runs beside the motor power. Run the actuator on port A through a speed profile with braking (as R1: accelerate to 20 rad/s, hold, stop, repeated), with the dump resistor on, so the chopper also switches. Firmware `k600` (10 minutes). The `L` lines carry INA A's current, so errors can be matched to motor current.
4. Rise time: scope on J_LINK_F pad 3 (SDA at the far end, ground spring to the cable's ground at pad 2), during the test. Measure the 30 %–70 % rise of a released low.
5. Variant, cheap: unsolder the cable's ground wire (pad 2) at J_LINK_N and repeat step 3. In the robot the logic-to-pdn2 cable carries no ground: pdn2's J_PDN_TELEM_QWIIC pin 1 is not connected, so that segment's signals return through the power ground. This shows whether that matters.
6. Optional: `k60 400` repeats at 400 kHz to show the margin.

**Pass.** Zero errors (address NACK, data NACK, bus error, timeout, short read, wrong data) over the 10-minute run with the actuator running and the chopper switching, at 100 kHz. That is about 1.3 million transactions; zero errors bounds the rate under about 2.3 in a million (95 %). The far-end rise time under 1000 ns, the standard-mode limit (NXP UM10204 rev. 7, table 10).

**A failure means.**
- Errors only with the actuator running: the motor lead couples into the link. The core and logic boards need a differential I2C buffer on the link, or the harness must run the link away from motor power; a lower bus speed helps only if the errors are timing errors.
- Errors at idle too, or a rise time over 1000 ns: the cable's capacitance is too much for the 4.7 kΩ pull-ups. Lower the core's pull-ups (standard-mode devices sink 3 mA at 0.4 V, UM10204 table 9; 2.2 kΩ to 5 V draws 2.3 mA) or lower the bus speed.
- Errors only in the variant: the logic-to-pdn2 cable needs a ground wire; pdn2's J_PDN_TELEM_QWIIC pin 1 should be wired to ground.
