# Test board: procedures, predictions and safety

Each test lists what is measured, the prediction with its source, the tolerance, and what a mismatch means for the main boards. Sections and their purpose are in `TEST-PLAN.md`; the firmware is `firmware/testbed/testbed.ino`.

## Safety

- **Voltages.** The actuator bus and the hot-swap input run up to 60 V DC. Treat every terminal, the XT30 ports and the dump resistor as live while a supply is connected. Work one-handed on a live board; keep the board on a non-conductive mat.
- **Stored charge.** C_ACT_BULK (220 µF) holds 0.4 J at 60 V. The bus has no bleeder of its own: it discharges through the chopper's dividers (about 59 kΩ in parallel), a time constant near 13 s. After switching off, wait one minute and check T_DUMP_P to ground with a meter (under 5 V) before touching the board or unplugging an actuator.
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
| G1 | TP_HS_GATE_Q1 | HS_GATE_Q1 | TRG | TP_TRIG | TRIG |
| GAT | TP_HS_GATE_COMMON | HS_GATE_COMMON | 3V3 | TP_3V3 | +3V3 |
| BST | TP_HS_BST | HS_BST | DRV | TP_CHOP_DRV_OUT | CHOP_DRV_OUT |
| OUT | TP_VOUT_HS | VOUT_HS | CHG | TP_CHOPPER_GATE | CHOPPER_GATE |
| TMR | TP_HS_TMR | HS_TMR | BRK | TP_BRAKE_DRAIN | BRAKE_DRAIN |
| FLT | TP_HS_FLT | HS_FLT | BSN | TP_VBUS_SNS | VBUS_SNS |
| INP | TP_HS_INP | HS_INP | SSN | TP_VRAW_SNS | VRAW_SNS |
| K+ | TP_HS_VIN_KELVIN | HS_VIN_KELVIN | REF | TP_REF_CHOP | REF_CHOP |
| K- | TP_HS_SENSE_KELVIN | HS_SENSE_KELVIN | CHN | TP_CHOP_N | CHOP_N |
| GND | TP_GND_1 to TP_GND_4 | GND | VCH | TP_VCHOP | VCHOP |
| | | | BUS | TP_VBUS_ACT | VBUS_ACT |

Ground pads: TP_GND_1 is at the end of the hot-swap row (after INP), TP_GND_2 beside LDG, TP_GND_3 beside TRG, and TP_GND_4 beside the bulk capacitor.

## Off-board items (US sources, Amazon first)

| Item | Use | Source | Approx. |
|---|---|---|---|
| Seeed XIAO ESP32-C6 (or C5) | The board's controller | Amazon (Seeed Studio store) | $6–10 |
| Two 1x7 2.54 mm female headers, 8.5 mm (or the XIAO's own male strips) | XIAO mounting | Amazon | $5 per pack |
| Inline blade-fuse holders, 14 AWG, with 2 A and 15 A ATO fuses | Supply fuses | Amazon | $8 |
| 10 Ω 100 W aluminium-housed resistor | Dump resistor (T_DUMP_P to T_DUMP_N) | Amazon | $8 |
| 100 Ω 25 W (or 50 W) aluminium-housed resistor | Hot-swap load (T_VOUT_HS to T_HS_LOAD) | Amazon | $6 |
| 10 kΩ B3950 NTC beads on leads | J_NTC1, J_NTC2 | Amazon | $6 per pack |
| GH1.25 2-pin pigtails | J_CAN to an RS03 or RS04 CAN plug | Amazon | $7 per pack |
| M3 ring lugs, M3 x 8 screws and nuts, 14 AWG silicone wire | Terminals | Amazon or Lowe's | $10 |
| Stock RS02/RS06 XT30(2+2) leads | Ports A and B | Shipped with the motors | — |

The owner's own instruments: a 0–60 V bench supply (two for R2's optional part), a DMM with a 10 A range and 0.05 % DC accuracy, and a two-channel oscilloscope (100 MHz or better) with 10x probes and short ground springs.

## First power (every board, before any test)

1. Fit the hand-fit parts (`HAND-FIT.md`). Do not plug in the XIAO yet.
2. With no supply: ohmmeter from T_VSUP, T_DUMP_P, T_VIN_HS and T_VOUT_HS to ground. Each should read above 1 kΩ after the capacitors charge. **A short means a placement or solder fault; stop.**
3. Check the XT30 signal pins with a stock lead and a meter: the lead's CAN_H wire must reach `J_PORT_A` pad 4 (the footprint's assumption, breakout6 open item). **If it reaches pad 3, the breakout's footprint swaps CAN_H and CAN_L; record it and swap the two in the breakout before its order.**
4. Plug in the XIAO on USB alone. Flash `testbed.ino`. It prints both INA237 manufacturer IDs (0x5449) and the CAN controller state. **A missing INA at 0x41 or 0x44 means an address strap or I2C fault.**
5. Bus, no actuators, no dump resistor: bench supply on T_VSUP at 3 A limit, raised to 48 V. Read with the DMM: TP_VCHOP 14.3 V ±0.5 V (the 1SMA4744A's 15 V Zener less a base-emitter drop); TP_REF_CHOP 5.000 V ±5 mV (ADR02A, ±0.1 %); TP_VBUS_SNS and TP_VRAW_SNS. CHOP_SENSE must read high (chopper off). **If the chopper is on at idle, the ratio divider's 1 % parts have eaten the 2.3 % margin; measure the two ratios (step 6) and replace R_CR_T2 by hand with a 3 kΩ 0603 (C4211, Basic; ratio trip 1.031 x supply) before any further test.**
6. Record the two divider ratios at 48 V with the DMM: k_bus = V(TP_VBUS_SNS) / V(T_DUMP_P) and k_sup = V(TP_VRAW_SNS) / V(T_VSUP). The predictions in R3 use these measured ratios. The DMM's 10 MΩ input loads the 9.4 kΩ divider nodes by 0.1 %; correct for it or accept it.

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

**R2. The actuators' over-voltage trip.** Dump resistor unplugged. One idle actuator on port A (enabled, zero torque). A second bench supply on T_DUMP_P (bus) and T_GND_SUP; D_IN blocks it from the first supply. Raise in 0.1 V steps from 55 V, 2 s a step. Log INA A's bus voltage, the DMM on T_DUMP_P, the actuator's `VBUS` (0x701C) and its fault bit 3.
- Prediction: unknown; that is the test. The design assumes a trip at about 60 V.
- Stop at 59.92 V (the core brake's top) unless doing the optional part (TEST-PLAN R2, at the owner's risk).
- Mismatch: a trip inside 59.16–59.92 V means the core's brake band must move down, or 14S option a/b/c (REPORT.md 11.3) is decided by it.

**R3. Brake-chopper replica.** Dump resistor on. No actuators. Supply on T_VSUP.
- Ratio trip: raise a second supply on T_DUMP_P slowly above the first (VSUP = 40 V). Note the bus voltage when CHOP_SENSE goes low. Prediction: V_bus = V_sup × k_sup / k_bus (measured ratios, first power step 6), 1.023 x V_sup nominal, plus the LM2903B offset (±2.5 mV at the 3.5 V node, about ±0.03 V on the bus). Tolerance ±0.1 V.
- Fixed level: VSUP at 58 V, so the ratio trip sits at about 59.3 V, above the fixed level (with VSUP absent the ratio half fires at once). Raise the bus supply from 57.5 V. Prediction: V_bus = V_REF / k_bus, 58.2 V nominal, 56.9–59.7 V worst case. Tolerance ±0.05 V against the measured-ratio value.
- Hysteresis: lower the bus supply until CHOP_SENSE goes high. Prediction: 0.26 V (14.3 V x 9.4 kΩ / 6.0 MΩ at the divider node, x 1 / k_bus on the bus). Tolerance ±20 %.
- Switching edge: bus at 40 V, scope CH1 TP_CHOP_DRV_OUT, CH2 TP_BRAKE_DRAIN, ground spring to TP_GND_3. Read the ring frequency f at turn-off and the loop L = 1 / ((2πf)² x 4.2 nF). Run `sim/circuits/sim_brake.py` at that L and 4 A (40 V into 10 Ω) and compare the peak drain voltage. Tolerance ±3 V. A larger measured peak means the model's diode or switch is wrong; the core's brake overshoot (`brake-bench.json`) is then optimistic.
- Pin maps: a working chopper proves the ADR02, LM2903B and UCC27517 pin maps (TEST-PLAN R3). VCHOP must stay above 13 V during sustained chopping (scope TP_VCHOP); a sag means the BCP56 follower is starved, a core risk.

**INA and ASR land check.** Bus 24 V, a 2 Ω 100 W load (or an actuator holding torque) on port A, the DMM's 10 A range in series. INA A's current must agree within ±1.5 %. Repeat on port B. A larger error points at the ASR land's Kelvin pads (`SHUNT_ASR5_KELVIN`), which the core's 60 A path uses.
