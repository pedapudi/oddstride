# Test board: procedures, predictions and safety

Each test lists what is measured, the prediction with its source, the tolerance, and what a mismatch means for the main boards. Sections and their purpose are in `TEST-PLAN.md`; the firmware is the ESP-IDF project `firmware/testbed_idf/` (section "Firmware" below).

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
| BUS | TP_VBUS_ACT | VBUS_ACT | TX | TP_TOP_X | TOP_X (U_TOP's loop, north of the hot-swap) |
| MID | TP_MID | MID_IN (middle input, supply side of R_MW) | PRS | TP_PR_SNS | PR_SNS (ready node) |
| MSN | TP_MID_SNS | MID_SNS (lower-pack node) | RDY | TP_PR_OK | PR_OK |
| TSN | TP_TOP_SNS | TOP_SNS (upper-pack node) | R25 | TP_REF25 | REF25 |
| MOK | TP_MID_OK | MID_OK | PRE | TP_PRS_OUT | PRS_OUT (presence output, east of the sense row) |
| GND | TP_GND_1 to TP_GND_6 | GND | | | |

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

## Firmware

`firmware/testbed_idf/` is an ESP-IDF project, on the same release as the supervisor's firmware (ESP-IDF 6.1; `electronics/usbpd/FIRMWARE.md`). The Arduino sketch it replaces is kept in `firmware/superseded/arduino/` for reference.

- **Build.** `. ~/git/esp-idf/export.sh`, then in `firmware/testbed_idf/`: `idf.py set-target esp32c6 build`. For a XIAO ESP32-C5 use `esp32c5`; the pin map follows the target.
- **Flash and console.** Both go over the XIAO's USB-C (the chip's USB-Serial-JTAG): `idf.py -p /dev/ttyACM0 flash monitor`. If the port does not answer, hold the XIAO's BOOT button while plugging it in. Flashing on the board is safe: R_HS_INP_PD and R_HSL_PD hold the hot-swap and the load switch off while the XIAO resets. UART0 is not used; on both modules it is D6 and D7, which the board drives.
- **Recording.** In `idf.py monitor`, Ctrl+T then Ctrl+L starts and stops saving the output to a file. Lines that begin with `#` are comments. Every other line is CSV, and its first field names its kind.

| Command | Action |
|---|---|
| `r` | Start or stop the INA A and B log (`I` lines) |
| `i1`, `i0` | Hot-swap INP on, off. `i0` then `i1` resets a latched fault |
| `l1`, `l0` | Load switch Q_HSL on, off |
| `p<us>` | One load-switch pulse of `<us>` µs (`p20`). Pulses up to 1000 µs run with interrupts off, so they are not stretched |
| `e<id>`, `s<id>` | RobStride enable (type 3), stop (type 4) |
| `t<id> <Nm>` | Torque in operation-control mode with Kp = Kd = 0 (type 1); scaled to ±36 N·m, the RS06 range (`TORQUE_MAX`, set per model) |
| `v<id>` | Read the motor's VBUS, parameter 0x701C (type 17); the answer is a `P` line |
| `c` | Print the sense-stage states now (`S` line) |
| `n` | Print the NTC reading |
| `u<mV>` | The 3.3 V rail as read on TP_3V3 (default 3300), used to convert the NTC reading |
| `k<s> [kHz]` | Link test, section L (default `k60 100`); any key ends it early |

The RobStride frame layouts (types 1, 2, 3, 4 and 17) follow the maker's CAN manuals and Python sample. Check them against the manual of the motor in use before the first run: scaling differs per model. A frame no motor acknowledges is dropped after 16 tries (about 2 ms at 1 Mbps) and counted in a `#` line, so a missing motor does not hold up later commands.

| Line | Fields |
|---|---|
| `I` | t_us, INA (A or B), shunt µV, current A (0.2 mΩ), bus V, chopper on, HS_FLT. A `#` warning follows any port above 15 A |
| `S` | t_us, chopper on, PR_OK, MID_OK, NTC1 mV, NTC1 °C. Printed at start and on every change of the three outputs |
| `C` | t_us, motor ID, angle rad, speed rad/s, torque N·m, temperature °C, fault bits (RobStride type 2) |
| `P` | t_us, motor ID, parameter index, value (type 17) |
| `L` | s since start, rounds, nack, timeout, other, wrong_data, INA A current (section L) |

INA A and B run at 400 kHz with 84 µs conversions of shunt and bus (ADC_CONFIG 0xB240) and the ±40.96 mV range (CONFIG ADCRANGE = 1, 1.25 µV per LSB; VBUS 3.125 mV per LSB; TI SBOSA20A sections 6.5 and 7.6). The NTC is read through the ADC with the chip's calibration, in mV, and converted with R = 10 kΩ × V / (V_3V3 − V) and T = 1 / (1/298.15 + ln(R/10 kΩ)/3950) K. The ADC's error and the rail make the NTC a log for matching readings to time; the thermocouple is the temperature reference (section S).

## First power (every board, before any test)

1. Fit the hand-fit parts (`HAND-FIT.md`). Do not plug in the XIAO yet.
2. With no supply: ohmmeter from T_VSUP, T_DUMP_P, T_VIN_HS and T_VOUT_HS to ground. Each should read above 1 kΩ after the capacitors charge. **A short means a placement or solder fault; stop.**
3. Check the XT30 signal pins with a stock lead and a meter: the lead's CAN_H wire must reach `J_PORT_A` pad 4 (the footprint's assumption, breakout6 open item). **If it reaches pad 3, the breakout's footprint swaps CAN_H and CAN_L; record it and swap the two in the breakout before its order.**
4. Plug in the XIAO on USB alone. Build and flash the firmware (section "Firmware") and open the monitor. It prints both INA237 manufacturer IDs (0x5449), whether the link INA at 0x40 answers (absent without the section L cable) and the TWAI result. **A missing INA at 0x41 or 0x44 means an address strap or I2C fault.**
5. On USB alone, read with the DMM: the XIAO's 5 V pin at least 4.6 V (the sense comparators run from it, and their inputs sit at 2.5 V; the LM2903B's input range ends 2 V below its supply over temperature, SLCS005AH 5.6); TP_REF25 2.500 V ±1.3 mV (REF3425, ±0.05 % at 25 °C, ZHCSGP2A 7.5; P62); TP_3V3, sent to the firmware as `u<mV>` for the NTC conversion. The firmware's `c` command prints PR_OK 1 (no pack, no rail) and MID_OK 0 (no middle input). **A low 5 V pin means a weak USB port or cable; use another before section S.**
6. Bus, no actuators, no dump resistor: bench supply on T_VSUP at 3 A limit, raised to 48 V. The bus sits a diode drop below the supply, so the relative trigger stays off. Read with the DMM: TP_VCHOP 14.3 V ±0.5 V (the 1SMA4744A's 15 V Zener less a base-emitter drop); TP_REF_CHOP 2.500 V ±5 mV (the LM4040A on VCHOP); TP_VBUS_SNS about 1.93 V (48 V less the diode, x 4.7 / 116.7). CHOP_SENSE must read high (chopper off). **If the chopper is on at idle, the brake stage or its pin map is wrong (Q_BK, Q_BKC and the comparator's half 1); stop and probe TP_BK_OUT, which sits well below REF_CHOP at idle, before any further test.**

## H. Hot-swap (TPS48111 copy, shunt 0.1 Ω)

Set-up: bench supply 2 A limit, through the 2 A fuse, to T_VIN_HS and T_GND_HS. The 100 Ω load between T_VOUT_HS and T_HS_LOAD; Q_HSL switches its low end. Read the load's resistance with the DMM before connecting it (H3 uses it). DMM on TP_HS_VIN_KELVIN to TP_HS_SENSE_KELVIN (the shunt's sense pads). Scope ground on TP_GND_1.

The trip settings on this board are R_HS_ISCP 2.0 kΩ 1 %, the core's part and value, and R_HS_SET 100 Ω and R_HS_IWRN 47 kΩ at 1 %, where the core uses 0.1 % thin film. The shunt already differs from the core's (0.1 Ω for 0.2 mΩ), so each test measures one of the TPS48111's own constants and carries it to the core through the same equation, as each row's last column says. In H2 the controller's ±2 mV, about ±8 % of 25.7 mV, outweighs the 1 % resistors. The predictions below are for this board's parts, fresh and at room temperature.

| Test | How | Prediction (source) | Tolerance | A mismatch means |
|---|---|---|---|---|
| H1 Enable threshold | INP on (firmware `i1`). Raise VIN from 10 V. Note the VIN at which the gates rise (TP_HS_GATE_Q1). | 12.8–13.2 V: V(UVLOR) 1.16–1.20 V (SLUSEE5E table 7.5) x (100 k + 10 k) / 10 k, 1 % resistors | ±0.3 V | Outside: the DGX pin map or the EN divider is wrong. A core respin risk. |
| H2 Overload threshold and wait | VIN 20 V, Q_HSL on (`l1`, 0.2 A). Raise VIN slowly. At the first rise of TP_HS_TMR, read the DMM. Then hold, and time TMR to FLT (TP_HS_FLT falls) and the gates falling. | 23.2–28.3 mV (0.232–0.283 A), nominal 25.7 mV: 11.9 V × R_HS_SET / R_HS_IWRN within ±2 mV (SLUSEE5E; the form `pdn/verify.py` J1 uses) with both resistors at 1 %, raised 1.6 % by the slew filter (P58); wait 1.55–6.18 s (P36) | Threshold within the band; wait within the band | Threshold outside: the IWRN level or the P58 filter's shift is wrong, so the core's overload trip (111–143 A with its 0.1 % parts, `pdn/verify.py` J1; D79, P51) moves by the same fraction. Wait outside: the timer bank's DC-bias loss differs from P36. |
| H3 Short-trip threshold | VIN 30 V, load step by Q_HSL (`p20`: 20 µs pulse). Raise VIN by 2 V a step until the trip latches (FLT low); reset with INP (`i0`, `i1`). The trip current is VIN over the load's measured resistance (the 0.1 Ω shunt and the switches add about 0.1 %), and the sense voltage is that current times 0.1 Ω. | 33.5–43.7 mV, 0.33–0.44 A, so a trip between VIN 33 and 44 V with 100 Ω: I_ISCP 13.7–17.6 µA × (R_HS_ISCP + 464 Ω), R_HS_ISCP 2.0 kΩ 1 % (SLUSEE5E equation 11; `pdn/verify.py` B1-5). The Kelvin filter settles within the 20 µs step, so it does not move this level | Within the band | Outside: I_ISCP or the 464 Ω term is not the datasheet's. The core has the same R_HS_ISCP, so its short trip is the measured sense voltage over its 0.2 mΩ shunt (160–228 A on the core's stability basis); outside, the core's trip and the sim4 overshoot that rests on it move. |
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
- Stop at 60.0 V, the bench supply's limit, unless doing the optional part (TEST-PLAN R2, at the owner's risk). With a full 14S pack (58.8 V) the core's rev B brake triggers at 59.46–59.76 V and its rail peaks at 59.97 V with nominal parts and 60.11 V at the worst corner (revb REPORT section 2); the default sweep covers all but that corner's last 0.11 V.
- Mismatch: a trip at or below 60.11 V means the actuators can trip on the core brake's own overshoot with a full 14S pack; the core's brake band must move down, or 14S option a/b/c (REPORT.md 11.3) is decided by it.

**R3. Brake chopper (rev B copy): switching and backup level.** The relative trigger's thresholds and their temperature steps are in section S1; this step covers the switching edge and the backup level.
- Switching edge: dump resistor on, no actuators. Supply 1 on T_VSUP at 40 V. Supply 2 on T_DUMP_P at 41.5 V with a 1 A limit. The chopper turns on 0.8 V above supply 1, the resistor pulls the bus down past the release level, and the chopper cycles; supply 2's limit keeps the resistor under 45 W. Scope CH1 TP_CHOP_DRV_OUT (trigger, falling), CH2 TP_BRAKE_DRAIN, ground spring to TP_GND_5. Read the ring frequency f at turn-off and the loop L = 1 / ((2πf)² x 4.2 nF). Run `sim/circuits/sim_brake.py` at that L and 4 A (40 V into 10 Ω) and compare the peak drain voltage. Tolerance ±3 V. A larger measured peak means the model's diode or switch is wrong; the core's brake overshoot (`brake-bench.json`) is then optimistic.
- Backup level, without passing 60 V: dump resistor unplugged, supply 1 on both T_VSUP and T_DUMP_P (so the relative trigger stays off). Read V(TP_VBUS_SNS) and V(T_DUMP_P) at 40 V and at 55 V, and V(TP_REF_CHOP). The trip is the bus voltage at which the straight line through the two points reaches REF_CHOP. The line includes the hysteresis leg's pull while the chopper is off, so it gives the rising trip directly. Prediction: 62.1 V with nominal parts (REF_CHOP x 116.7 / 4.7 = 62.07 V, plus 0.05 V from the hysteresis leg's pull); 61.7–62.4 V over part tolerances at 25 °C, plus the same 0.05 V (`testbed/predict_revb.py`; R_CB_T1 and R_CB_B are 0.1 % thin film, R_CB_T2 1 %); the core band is 59.80–64.43 V over −40 to 85 °C on the stability basis (revb REPORT section 2, `results/dividers.json`). Tolerance ±0.05 V between the extrapolated and the directly measured trip, if the optional direct step is run. A level outside 61.7–62.5 V means the divider or the LM4040A is not what the prediction assumes; recompute the core's backup band with the measured ratio, and with it the overlap with the over-voltage cutoff (61.30–66.12 V; either may act first, revb REPORT sections 1 and 2).
- Optional, direct: two supplies in series on both T_VSUP and T_DUMP_P, raised slowly past 61 V with no actuator on the board, until CHOP_SENSE goes low. Then lower until it goes high: hysteresis 0.23–0.30 V (the core band, `results/dividers.json`).
- Pin maps: a working chopper proves the LM4040A, LM2903B and UCC27517 pin maps; the S1 thresholds prove the DMMT5401 pairs'. VCHOP must stay above 13 V during sustained chopping (scope TP_VCHOP); a sag means the BCP56 follower is starved, a core risk.

**INA and ASR land check.** Bus 24 V, a 2 Ω 100 W load (or an actuator holding torque) on port A, the DMM's 10 A range in series. INA A's current must agree within ±1.5 %. Repeat on port B. A larger error points at the ASR land's Kelvin pads (`SHUNT_ASR5_KELVIN`), which the core's 60 A path uses.

## S. Rev B sense stages: thresholds at three temperatures

These are copies of the core's rev B stages (P59) with the core's parts and values (`TEST-PLAN.md` section S). Each stage is measured three times: at room temperature, at about 85 °C under hot air, and at about −20 °C under freeze spray. **The predictions below were written before any measurement**, by `testbed/predict_revb.py` (results in `testbed/predictions/revb-bench.json`). That script runs `sim/circuits/revb/revb.py` unchanged, at the bench conditions given here, with the makers' models (TI LM2903B; onsemi MMBT5401, MMBT5551, 1N4148). Its docstring states the two things it adds: a −20 °C gain row taken from the onsemi model's temperature shape, and part tolerances at each temperature instead of over −40 to 85 °C.

The tables are for the values on the board since 2026-12-09 (P59 stability basis, P60): `R_CB_T1`, `R_CB_B`, `R_MID_T`, `R_MID_B` (24k), `R_TOP_E` and `R_TOP_L` are 0.1 % thin film, `R_TOP_E2` is 1k and `R_PR_E` 82k. `predict_revb.py` checks that every stage value matches `pdn/parts.csv` before it predicts.

**What each column means.**
- *Nominal*: nominal parts. The ngspice figure is the expected reading; the closed form is beside it.
- *Range*: the reading any good board may give at that temperature, over the resistors' tolerances (1 % thick film plus 100 ppm/K, 0.1 % thin film plus 25 ppm/K, each part by its own type; not the makers' soldering-heat or load-life shifts), the LM4040A's and the REF3425's limits, the comparators' and the LM358B's offsets and revb.py's gain, VBE and pair-match bounds. It spans both the closed form and ngspice at the closed form's corners.
- *Shift from 25 °C*: the change on one board between its room reading and the hot or cold one. The parts' room-temperature tolerances cancel in it, so it is the sharper test of the temperature claims. Its range takes each part at the same end of its tolerance at both temperatures.

**Temperature method.**
- Tape the thermocouple bead (polyimide tape) to the board beside the stage's transistors, and the NTC1 bead beside it; the firmware prints the NTC reading, in mV and converted to °C (section "Firmware"), with every change of a comparator output, as an `S` line. The thermocouple reading is the one the tables are judged by.
- Hot: hot air at about 100–120 °C, the nozzle 5–10 cm off the board, moving over the whole stage, until the thermocouple holds 80–90 °C for 30 s. Then take the reading while holding it. The air heats the transistors, the LM4040A, the LM2903B and the resistors together, as the core's own heat does in use; the predictions assume all of them at the thermocouple's temperature.
- Cold: short bursts of freeze spray on the stage until the thermocouple reads about −20 °C. The board warms within seconds, so sweep quickly and read the thermocouple at the moment the output changes; repeat as it warms to collect several (temperature, threshold) pairs, which give the slope as well. Frost or condensation can leak across the 100 kΩ nodes: discard readings taken with visible frost or water, and let the board dry before raising a supply again.
- Tolerance from the method: the thermocouple reads the board surface, and a part can sit 10 K from it under hot air or spray. The per-kelvin slopes below turn that into volts.
- Sweep slowly near a threshold: 10 mV steps, about 1 s each, for the brake and ready stages; 20 mV steps, 0.5 s each, for the weak-pack stage (its filters are 40–47 ms). The DMM's 0.05 % adds under 2 mV at the brake and ready readings and about 7 mV at the weak-pack readings.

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
  - Trigger outside 0.66–0.96 V at any step (the core's band over −40 to 85 °C, closed form and ngspice, revb REPORT section 2): the core's brake fires early (dumping at idle on a sagging pack) or late (the bus nears the actuators' 60 V trip in regeneration). Rev B's stage values need changing before the core order.
  - Release under 0.24 V: the core may not release when the bus returns to the pack level (the window in revb REPORT section 2; the core's band starts at 0.27 V).
  - Hysteresis under 0.29 V: the chopper switches faster than the 11.5 kHz that Q_CHOP's heat budget allows (P55; revb REPORT section 2).
  - A shift larger than its range: the matched pair does not cancel its VBE drift as revb.py assumes (a poor match inside the DMMT5401, or a gradient between the two packages). Recompute the core's −40/85 °C window with the measured slope.

### S2. Precharge-ready (core U_CMP_B half 1, Q_PR, REF25)

**Set-up.** VIN_HS stands for the pack (VBAT_PROT) and VOUT_HS for the motor rail (VBUS_MOTOR). Hot-swap off (`i0`); the 100 Ω load disconnected. Supply 1 on T_VIN_HS at 48.00 V (2 A fuse, 0.2 A limit). Supply 2 on T_VOUT_HS (positive) and T_GND_HS, 0.1 A limit, starting at 40 V; keep it below supply 1, since the hot-swap transistors' body diodes conduct from VOUT_HS to VIN_HS. DMM from TP_HS_VIN_KELVIN (K+) to TP_VOUT_HS (OUT): it reads the pack minus the rail. Raise supply 2 until PR_OK goes high (`S` line; TP_PR_OK): that reading is the **ready level**. Probe ground: TP_GND_6. TP_PR_SNS crosses TP_REF25 at the threshold.

| Step | Thermocouple | Ready, V below the pack: nominal ngspice (closed form) | Range | Shift from 25 °C, ngspice (closed form, its range) |
|---|---|---|---|---|
| S2a room | 25 °C | 2.51 (2.69) | 2.43–2.90 | — |
| S2b hot | 85 °C | 2.34 (2.51) | 2.22–2.72 | −0.17 (−0.18, −0.27 to −0.09) |
| S2c cold | −20 °C | 2.66 (2.86) | 2.53–3.18 | +0.14 (+0.17, +0.07 to +0.29) |

- The closed form reads about 0.18 V above ngspice at nominal parts; revb REPORT section 3 shows the same gap (closed form 2.19–3.48 V, ngspice 2.13–3.06 V). The board decides which is closer.
- Slope: about −3 mV/K hot and −3 to −4 mV/K cold (Q_PR's VBE), so 10 K of thermocouple error moves the level by 0.03–0.04 V.
- Tolerance: inside the range at each step; the shift inside its range ±0.04 V.
- **A mismatch means:**
  - Under 2.13 V at any step (the core's lowest level, which `pdn/sim.py` uses for the latest hand-off): the precharge hands over later than the core's window and timer assume; re-run `sim/circuits/revb/precharge.py` with the measured level.
  - Over 3.48 V (the largest switch-on step `pdn/sim.py` takes): the hand-off step into the rail capacitors is larger than the core's analysis covers.
  - A shift outside its range: the VBE temperature coefficient revb.py uses is wrong; recompute the core's −40/85 °C band with the measured slope.

### S3. Weak-pack check, each 5S pack (core U_CMP_MID, U_TOP, Q_TOP, Q_LWEAK; P62)

**Set-up.** VIN_HS stands for the pack's top (VBAT_PROT); J_MID takes the middle wire through R_MW, the 1 kΩ that stands for the one in series with the middle wire inside the battery adapter (revb.py `RMW`). Hot-swap off (`i0`). Supply 1 on T_VIN_HS (2 A fuse, 0.2 A limit). Supply 2 on J_MID pad 1 (positive) and pad 2, 0.1 A limit. MID_OK (`S` line; TP_MID_OK) is high only while both packs are above their trip (on the core the upper stage pulls FAULT_N instead; here both halves share MID_OK). Probe ground: TP_GND_6.
- **Lower pack:** supply 1 at 36.00 V, supply 2 lowered from 16 V. DMM from TP_MID to TP_GND_6. MID_OK falls at the **lower-pack trip**. TP_MID_SNS crosses TP_REF25 there.
- **Upper pack:** supply 2 at 18.00 V, supply 1 lowered from 36 V. DMM from TP_HS_VIN_KELVIN to TP_MID (it reads the upper pack). MID_OK falls at the **upper-pack trip**. TP_TOP_SNS crosses TP_REF25 there; TP_TOP_X reads within a few millivolts of TP_MID (the op amp holds Q_TOP's source at the middle input).

| Step | Thermocouple | Lower pack trips below, V: nominal ngspice (closed form) | Range | Shift from 25 °C | Upper pack trips below, V: nominal ngspice (closed form) | Range | Shift from 25 °C |
|---|---|---|---|---|---|---|---|
| S3a room | 25 °C | 12.715 (12.717) | 12.677–12.746 | — | 12.703 (12.703) | 12.649–12.753 | — |
| S3b hot | 85 °C | 12.715 (12.717) | 12.634–12.790 | 0.00 (−0.043 to +0.043) | 12.703 (12.703) | 12.599–12.804 | 0.00 (−0.051 to +0.051) |
| S3c cold | −20 °C | 12.715 (12.717) | 12.643–12.781 | 0.00 (−0.034 to +0.034) | 12.703 (12.703) | 12.609–12.793 | 0.00 (−0.040 to +0.040) |

ngspice at the closed form's extreme corners agrees within 10 mV (`predictions/revb-bench.json`). The ranges take new parts at the stated temperature: TNPW0603 0.1 % and 25 ppm/K (Vishay doc 28758), the REF3425 at 0.05 % and 6 ppm/K (ZHCSGP2A 7.5), the LM2903B and LM358B at their over-temperature offset limits; they leave out the core's life allowance.

- Both stages are ratios against REF25, the REF3425: the lower pack a TNPW divider, the upper pack (VIN_HS − MID)/R_TOP_E mirrored into R_TOP_L by the op amp's loop, which removes Q_TOP's threshold from the level. No transistor's VBE or gain enters either, so the nominal does not move with temperature; only the reference, the resistors' 25 ppm/K and the offsets do.
- Tolerance: inside the range at each step; the shift inside its range ±0.02 V.
- **Middle-wire presence (S3d, room):** supply 1 at 36 V, supply 2 raised from 0 V. PRS_OUT (TP_PRS_OUT) falls when the middle input reads present: predicted 2.8–6.2 V at 25 °C (2N7002DW 1.0–2.0 V, DS30120 p.2; LBSS84 0.8–2.0 V, LRC Rev.A p.1; doubled by R_PRS_T/R_PRS_B). The core needs it between 2.0 and 10.3 V over temperature.
- **A mismatch means:**
  - A trip under 12.5 V (2.5 V a cell, the owner's floor; revb REPORT section 4): the core lets a 5S pack run lower than the guard intends.
  - A trip over 12.92 V (half the INA237's lowest 10S cutoff at 2.6 V per cell, P62): the core would stop balanced packs before the INA237.
  - A shift outside its range: the reference or the resistors drift more than their datasheets allow; recompute the core's band in revb.py.
  - TP_TOP_X far from TP_MID: the op amp loop is not closed (supply, pin map or oscillation; scope TOP_G).
- Open middle wire, as on the core (revb REPORT section 4): with J_MID open and supply 1 at 36 V, MID_OK must read 0, TP_MID_SNS under 1.4 V and PRS_OUT high. With 60 V on VIN_HS and J_MID open, the R_TOP_E string carries about 0.6 mA; nothing on the stage is near its rating.

## L. I2C link over the robot's cable length

**What is in the path** (`TEST-PLAN.md` section L): the XIAO's I2C bus with the logic board's 2.2 kΩ pull-ups, the pdn2 level shifter (BSS138, gate on 3.3 V), J_LINK_N, the test cable, J_LINK_F, the core's 4.7 kΩ pull-ups to +5V_LINK behind 100 Ω, and an INA237 at 0x40 standing for the core's INA238. The bus runs at 100 kHz, the robot's link speed (pdn P13, pdn2 P23).

**Set-up.**
1. Cable: the robot's whole link length in one cable, the logic-to-pdn2 run and the pdn2-to-core run added together (the repository does not record these lengths; measure them on the robot's harness route, and write the length in the result). Solder wire n to pad n at both rows (`HAND-FIT.md`).
2. First, idle: no actuator running. Firmware `k60`. It prints the far-end INA237's ADC_CONFIG (0xFB68, its reset value, SBOSA20A table 7-6; the firmware never writes that device's configuration), then one `L` line a second with the error counts, and a result line. Each round is four transactions: read MANUFACTURER_ID (0x5449), read ADC_CONFIG (against its first reading), write SHUNT_CAL with a changing 15-bit pattern and read it back.
3. Lay the cable along port A's actuator power lead for its full length, taped to it, as the robot's harness runs beside the motor power. Run the actuator on port A through a speed profile with braking (as R1: accelerate to 20 rad/s, hold, stop, repeated), with the dump resistor on, so the chopper also switches. Firmware `k600` (10 minutes). The `L` lines carry INA A's current, so errors can be matched to motor current.
4. Rise time: scope on J_LINK_F pad 3 (SDA at the far end, ground spring to the cable's ground at pad 2), during the test. Measure the 30 %–70 % rise of a released low.
5. Variant, cheap: unsolder the cable's ground wire (pad 2) at J_LINK_N and repeat step 3. In the robot the logic-to-pdn2 cable carries no ground: pdn2's J_PDN_TELEM_QWIIC pin 1 is not connected, so that segment's signals return through the power ground. This shows whether that matters.
6. Optional: `k60 400` repeats at 400 kHz to show the margin.

**Error counts.** ESP-IDF 6.1's I2C master returns one code for a NACK and for its SCL timeout, so the firmware classes a failed transaction by how long it took. `nack`: it ended within its own length (under 50 clocks): a NACK, or a bit the master read back wrong (lost arbitration, which with one master on the bus is a corrupted bit). `timeout`: SCL stalled for the 2 ms limit or the 10 ms transfer limit passed; the INA237 never stretches the clock (SBOSA20A figure 7-7), so this is a bus fault. `other`: any other driver error. `wrong_data`: a read that completed with the wrong value. Address and data NACKs are not told apart.

**Pass.** Zero errors (nack, timeout, other, wrong data) over the 10-minute run with the actuator running and the chopper switching, at 100 kHz. That is about 1.3 million transactions; zero errors bounds the rate under about 2.3 in a million (95 %). The far-end rise time under 1000 ns, the standard-mode limit (NXP UM10204 rev. 7, table 10).

**A failure means.**
- Errors only with the actuator running: the motor lead couples into the link. The core and logic boards need a differential I2C buffer on the link, or the harness must run the link away from motor power; a lower bus speed helps only if the errors are timing errors.
- Errors at idle too, or a rise time over 1000 ns: the cable's capacitance is too much for the 4.7 kΩ pull-ups. Lower the core's pull-ups (standard-mode devices sink 3 mA at 0.4 V, UM10204 table 9; 2.2 kΩ to 5 V draws 2.3 mA) or lower the bus speed.
- Errors only in the variant: the logic-to-pdn2 cable needs a ground wire; pdn2's J_PDN_TELEM_QWIIC pin 1 should be wired to ground.
