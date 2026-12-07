# Board 1, controller version (pdn_mcu)

This is the motor-power core board (`../pdn/`) with its analog sequencer replaced by a XIAO ESP32-C5 module and a few gates. The power path, hot-swap, precharge limiter, brake chopper, fuses, link plugs and breakout are unchanged. The analog core stays as the reference design, so the two versions can be compared (COMPARISON.md).

The owner asked for this version: "design the XIAO ESP32 C5 version of the core PDN. Have both designs to compare." Their earlier words set the purpose: "I want to be able to power the robot on and off remotely if the power board has an ESP32".

## Present state

- Circuit: `parts.csv` and `netlist.csv` hold 263 rows, of which 233 are fitted. `gen.py` exports the schematic.
- Checks: `verify.py` passes with 0 failures, 0 requirements not met and 57 open items. `cross_check.py` passes against PDN2 as it stands. `sim.py` passes; its power-path and brake runs are the analog ones, and its precharge readiness now uses the TPS2490 power-good.
- Firmware requirements: `FIRMWARE.md`.
- Layout: placed and routed on the analog core's six layers. DRC 0 errors, 0 unconnected, 0 parity. Every main current path matches or beats the analog board (`../layout/pdn_mcu/measure.py`); see the step-3 note.

## What moved where

The design rule is to keep in hardware anything that must work when the firmware is wrong or absent. That means anything that opens the motor path or stops a fire. The firmware may only ask for power, and it can always be overruled.

| Analog circuit (removed parts) | Its job now |
|---|---|
| Undervoltage cutoff, two modes (R_UV_SER, R_UV_BOT, R_UV_14S, Q_UV_14S, R_UV_14SB, Q_UV_14SB) | Firmware. It reads the battery on the INA237 and drops ARM_REQ below the limit for the cell count. |
| Midpoint window (R_VW_T1-3, R_VW_M, R_VW_B, C_VW, U_CMP_MID, R_MIDOK_PU, C_CMP_MID, R_M14_PU) | Firmware. It reads the middle wire through the ADC switch on D0. |
| Start latch and precharge window (R_CW_T, C_WIN, R_CW_DIS, Q_ARM, U_CMP_A, U_CMP_B, R_WIN_PU, R_RUNB_PU, R_DONE, R_LATCH, D_SET, D_CLR) | The latch is now the U_PERMIT flip-flop, in hardware: FAULT_N clears it and only a fresh ARM_REQ edge sets it. The re-arm wait is the hardware hold-off (R_HOLD, C_HOLD, the spare half of U_CMP_C): 4.5 to 9.7 s after PERMIT falls. The precharge window (1.0 s) is firmware. |
| Rail-ready divider (R_VP_T1, R_VP_T2, R_VP_B, C_VP) | The TPS2490 power-good, RAIL_READY. Through D_INP it holds the main switch input low until the rail is within 0.8 to 1.7 V of the battery. |
| 5 V-loss kill (R_V5_KILL, Q_V5_OK, Q_V5_KILL) | Needs no parts. The E-stop loop is fed from +5V_SW and FAULT_N is pulled up from the loop, so losing 5 V clears the permit. |
| 10S over-voltage setting and its mode transistors (R_OV_10S, Q_OV_14S, Q_MID_OFF) | Firmware pack limits. One hardware cutoff, 60.2 to 61.9 V, now watches the motor rail. |
| Precharge stall latch (Q_PCH_LATCH, R_PCH_STALL_PU) | The U_SOFT_CMP inputs are swapped so that it sinks FAULT_N directly. The flip-flop latches the fault. |
| Master-source zener supply for the 5 V converter (R_MSTR, D_MSTR, C_B5_VCC) | An always-on LM5163 with EN tied to VIN. |
| Software power-off path (R_PCOFF_S, R_PCOFF_PD, Q_PCOFF, Q_PCOFF_BLK, D_AUX_OFF) | Expander P0, the power hold. Firmware disarms before it drops the hold (FIRMWARE.md). |
| Button latch and edge circuit (R_OFF_PULL, R_OFF_GATE, R_OFF_P6, R_OFF_RESET, Q_OFF_HOLD, D_OFF_EDGE, D_OFF_HELD, R_OFF_BASE, R_BTN_FB, C_BTN_EDGE, R_BTN_BIAS, Q_OFF_SENSE) | A short press wakes the controller through D_BTN on D1. The long-press hard off stays in hardware with the same timer parts (R_OFF_MOTOR, C_BTN_TIME, R_OFF_TH_HI/LO, LM2903B). Q_PRESS powers the timer only while the button is held. Its two outputs reset the expander and pull SYS_PWR_EN to ground. |
| DONE sense (R_DONE_T, R_DONE_PU, Q_DONE_SNS) | The expander reads PERMIT, RAIL_READY, FAULT_N and the loop directly. |
| Soft disarm (R_SOFT_DISARM_PU, Q_SOFT_DISARM) | Dropping ARM_REQ pulls PERMIT low through D_PERMIT. |
| 5 V and master lights (LED_5V, R_LED_5V, LED_MASTER, R_LED_M1, R_LED_M2, R_LED_MB, Q_LED_M) | LED_STAT on expander P7, and the module's own LED. An always-lit LED would draw more than the whole standby budget. |
| TP_DONE, TP_MODE14 | TP_PERMIT, TP_5V_SW, TP_3V3. |

**Added parts, each with its reason**

- **Controller.**
  - U_XIAO: a XIAO ESP32-C5 in two J_SOCKET_XIAO sockets, the same parts as on the logic board. JLC does not load the module.
  - U_XIAO_5V: an LM66100 that feeds the module's 5V pin.
- **Switched 5 V rail (+5V_SW).** Parts: Q_5V_SW, Q_5V_SW_DRV and R_5V_SW_PU. SYS_PWR_EN switches the rail. Everything that only needs to work while the robot is on sits behind it, so it draws nothing in standby.
- **Power hold (R_PH).** Expander P0 drives SYS_PWR_EN through 1 kohm. This lets the service LOCK switch and the long-press comparator overrule the expander.
- **LM5050 ground switch (Q_LM5050_GSW, R_LM5050_GSW).** It removes the LM5050's 0.5 to 0.7 mA in standby. With the switch off, the ideal-diode FET body diodes carry the standby current.
- **Expander (TCA6408A, replacing the TCA9534).** The TCA6408A has a RESET pin. The long press uses it to drop the power hold whatever the firmware is doing.
- **Permit logic.**
  - U_PERMIT, R_PERMIT and D_PERMIT form the permit.
  - R_ARM_REQ_PD and R_MAIN_PD hold the requests low.
  - R_INP and D_INP gate the main switch on RAIL_READY; R_RAIL_PU pulls RAIL_READY up.
  - Q_HOLD_DIS, R_HOLD_DIS, R_HOLD, C_HOLD and R_HOLD_OK_PU form the hold-off.
- **E-stop loop feed (R_LOOP_FEED, R_LOOP_SNS).**
- **Battery identity read-back (Q_BATID_SNS, R_ID_14S_PU).**
- **ADC switch (U_ADC_MUX).** The XIAO has one ADC pin on its edge (D0). The switch shares it between the middle wire and the motor rail.
- **CAN to the supervisor.**
  - Parts: U_CAN (TJA1051T/3), R_CAN_TERM and J_CAN (GH 6).
  - D83 and D109 settled on wired CAN rather than ESP-NOW.
  - The plug has six pins so that the four-pin battery lead cannot be pushed into it (D104).
- **I2C repeater (U_I2C_RPT, TCA9517).**
  - It joins the 3.3 V controller bus to the 5 V link bus that runs to PDN2.
  - It disconnects that bus while +5V_SW is off.
- **Core TMP1075 on the controller bus (changed during layout).** In the analog core it sat on the link bus, because the supervisor read it. Here the controller is its only reader: it writes the limit and reports the temperature over CAN. On the controller bus and +3V3 it needs neither +5V_SW nor the repeater, keeps its limit while +5V_SW is off, and reuses the analog sensor-to-INA237 copper. A 5 V link-bus run from the sensor across the power region could not be routed. Its ALERT is rated 6.5 V with no clamp to V+ (pdn2/CHANGES.md), so FAULT_N at 5 V is safe. Standby rises by under 3 uA at the module (TI product page: 2.7 uA average, 4 uA max).
- **Expander ports P2 and P5 swapped (changed during layout).** The identity line runs west to its pull-up, and the loop sense line runs south-east. The ports are alike, so only the firmware map changes (FIRMWARE.md).

## Controller pins

| XIAO pin | GPIO | Net | Use | Why there |
|---|---|---|---|---|
| D0 | 1 | ADC_IN | ADC: middle wire or motor rail | the only ADC pin on the edge |
| D1 | 0 | BUTTON | wake from deep sleep, press timing | an LP GPIO, so it can wake the chip |
| D2 | 25 | CAN_RX | CAN receive | Strap pin. Only the transceiver drives it, and GPIO25 only selects the SDIO edge, which is unused. |
| D3 | 7 | EXP_INT_N | expander interrupt | Strap pin. It has only the internal pull-up, so no board load sets its level at reset. |
| D4, D5 | 23, 24 | I2C3_SDA, I2C3_SCL | INA237, expander, repeater | |
| D6 | 11 | MUX_SEL | ADC switch select | UART0 TX. The boot log only toggles the switch. |
| D7 | 12 | BRAKE_ACT_N | brake active (input) | UART0 RX, used as an input only |
| D8 | 8 | CAN_TX | CAN transmit | no pull at reset, so the bus stays recessive |
| D9 | 9 | ARM_REQ | arm request | no pull at reset; external pull-down |
| D10 | 10 | MAIN_REQ | main switch request | no pull at reset; external pull-down |

The firmware moves its console to USB-Serial/JTAG and must never burn EFUSE_JTAG_SEL_ENABLE (FIRMWARE.md).

## 5 V converter (calculated; TI SNVSB04 equations)

- **Converter and output.**
  - Part: LM5163DDAR, on the LM5017 land; pin 6 becomes PGOOD and is left open.
  - EN/UVLO is tied to VIN, so the converter runs whenever the pack is fitted.
  - Output: 5.00 to 5.32 V. This allows for the 1.181 to 1.218 V reference and 1 % resistors (R_B5_T 330 k, R_B5_B 100 k).
- **Timing (R_RON 47 k to ground).**
  - Switching frequency: 274 kHz.
  - On-time: 320 ns at 58.8 V, well above the 50 ns minimum; 783 ns at 24 V.
  - Off-time at 24 V: 2.9 us.
- **Inductor (100 uH, rated 1.35 A).**
  - Ripple: 184 to 214 mA.
  - The current limit (IPEAK 0.87 A maximum) caps the peak below the inductor rating.
- **Load and capability.**
  - Peak load is 406 mA: about 316 mA into the module at its 5 GHz transmit peak, plus 90 mA of switched loads, most of it the TJA1051 when dominant.
  - Capability is at least 0.56 A: the 0.50 A valley limit plus half the ripple. That is 1.38 times the peak.
- **Radio burst.** A 0.35 A step dips the output by about 16 mV before the next on-time, with two 22 uF outputs derated 40 % for bias.
- **Ripple injection.** R_RIP 150 k, C_RIP 3.3 nF and C_RAC 100 nF are unchanged. They give 30 mV at the FB node at 24 V and 35 mV at 58.8 V.
- **Heat.** The junction rises about 23 K at the peak load, assuming 80 % efficiency (an estimate).
- **Module feed.**
  - The module switches from its 5V pin to its battery input below 4.0 to 4.7 V: TPS2116 VREF 0.92 to 1.08 V times the 130/30 divider on the Seeed schematic.
  - A Schottky diode (0.3 to 0.45 V drop) would leave no margin, so the LM66100 is used instead. It drops 42 mV at most at 0.35 A, leaving the pin at least 0.16 V above the switch-over.
  - Its CE pin is tied to its output, so USB 5 V cannot back-feed the board rail.

## Standby draw (robot off, controller asleep)

Calculated by `verify.py` (section G9). "Sheet" means a datasheet maximum, and "est." an estimate.

| Mode | 42 V typ / worst | 58.8 V typ / worst | Analog core (same rules) |
|---|---|---|---|
| Deep sleep, button wake only | 0.50 / 0.72 mA | 0.66 / 0.88 mA | 4.59 mA |
| BLE listening (1 s advertising, est.) | 0.57 / 0.84 mA | 0.70 / 0.96 mA | n/a |

At 42 V the largest terms are:
- the chopper's raw-battery divider, 0.36 mA (calc.);
- the TPS2490 while disabled, 90 to 250 uA (sheet);
- the INA237 VBUS pin, 35 to 52 uA (sheet);
- the LM5163, 10.5 to 25 uA (sheet).

PDN2's battery-undervoltage divider (258 uA at 42 V) is a system term and is not included. An 8 Ah pack pair lasts about 590 days with the controller listening (typ.).

## Open items specific to this version

All of these are also printed by `verify.py`.

- **Firmware dependence.** Firmware now owns the precise undervoltage, the 10S and 14S limits and the middle-wire check. Until it is written and tested, the board protects only against faults that hardware catches: E-stop, over-current, the 61 V rail limit, the brake, over-temperature, the precharge stall and the long press.
- **Over-voltage cutoff on the motor rail.**
  - The cutoff moved from the battery side to the motor rail. It now also sees braking spikes while the main switch is open.
  - With worst-case parts, the sim's 25 A regen case peaks at 60.33 V against a lowest cutoff of 60.18 V. The analog core has the same exposure with the main switch closed. A trip disarms, which is safe.
- **LM5163 land.** The LM5163 is placed on the LM5017 land, whose pad is 2.29 x 3.0 mm against the part's 2.71 x 3.4 mm. At 0.1 W this is adequate.
- **Module figures.** The module's regulator tolerance and efficiency are estimates; Seeed publishes neither.

## Alternatives (new or changed parts; JLC catalogue read 2026-12-07)

The columns follow `../PARTS-ALTERNATIVES.csv`.

| Refs | Current (LCSC, MPN) | Class, stock | Function and requirement | Basic or Preferred replacement | Alternative 1 (check needed) | Alternative 2 (check needed) | Why Extended is kept |
|---|---|---|---|---|---|---|---|
| U_BUCK_5V | C2873264 LM5163DDAR | Extended, 3,721 | Always-on 5 V from 9 to 100 V at 0.5 A; 10.5 uA sleep current sets the standby budget | none | C2877984 LM5163QDDARQ1, 555 (same die, automotive) | C404013 MP9486AGN-Z, 3,572 (catalogue quiescent 170 uA against 10.5 uA: adds about 0.16 mA from the pack, a third more standby; new SOIC-8-EP land and compensation) | No Basic 100 V buck. The LM5164 is excluded by the brief. The LM5017 (C34355, 11,709 in stock) fits the land but draws 1.75 mA, four times the budget. |
| U_PDN_IO_EXP | C206177 TCA6408APWR | Extended, 4,981 | 8-bit expander with RESET for the hard off | none | C181499 TCA6408ARGTR, 15,740 (QFN-16: new land) | C2649390 TCA6408ARSVR, 5,786 (UQFN: new land) | The TCA9534 has no reset pin |
| U_XIAO_5V | C2869734 LM66100DCKR | Extended, 45,996 | Module feed with at most 42 mV drop that blocks USB back-feed | none | C5219211 LM66100QDCKRQ1, 3,131 (same pinout) | C8678 SS34 Schottky (Basic; only with the rail raised about 0.4 V, which leaves less than 0.2 V to the 5.5 V parts) | The diode drop fails the module's switch-over |
| U_PERMIT | C70285 SN74LVC1G74DCUR | Extended, 9,363 | Hardware arm latch, cleared by FAULT_N | none | C840104 SN74LVC1G74DCTR, 2,309 (MSOP-8: new land) | C82608 SN74LVC1G74DCUT, 296 (same land) | No Basic single D flip-flop |
| U_ADC_MUX | C38663 SN74LVC1G3157DCKR | Extended, 52,116 | Shares the one ADC pin | none | C52140494 74LVC1G3157GW, 9,295 (same SOT-363 pinout; check leakage) | C10426 SN74LVC1G3157DBVR, 13,614 (SOT-23-6: new land) | The module has one ADC pin on its edge |
| U_CAN | C38695 TJA1051T/3/1J | Extended, 141,175 | CAN to the supervisor; VIO 3.3 V | none | C58988 TJA1051T/3,118, 3,916 (same) | C5342108 TJA1051T/3, 9,554 (same) | Same family as the logic board |
| J_CAN | C133065 SM06B-GHS-TB | Extended, 28,779 | GH 6 internal CAN plug (D104 pin count) | none | C51940119 XY-SM06B-GHS-TB, 26,287 (same footprint; check the drawing) | | GH is the signal family (D104) |
| U_I2C_RPT | C201698 TCA9517ADGKR | Extended, 15,463 | 3.3 V controller bus to the 5 V link bus | none | C1848315 TCA9517DGKRQ1, 697 (same land) | C182421 TCA9517DR, 4,502 (SOIC-8: new land) | PDN2's TCA9534 needs 3.5 V highs at 5 V |
| J_SOCKET_XIAO_A, J_SOCKET_XIAO_B | C54876729 PM2.54-1x7PZZ-H8.5 | Extended, 11,243 | Module sockets, as on the logic board | none | C22438157 HX PM2.54-1x7P ZC-Y | | Shared with the logic board |
| Q_5V_SW, Q_PRESS | C15127 AO3401A | Basic | | | C2936839 FS3401M | | |
| Q_5V_SW_DRV | C20917 AO3400A | Basic | Logic-level gate (1.45 V maximum threshold) | | C86883 WST3400 | | |
| Q_LM5050_GSW | C2145 MMBT5551 | Basic | | | | | |
| D_BTN, D_PERMIT, D_INP | C7420332 BAT46W | Preferred, 626,281 | | | | | |

The resistors and capacitors are Basic 0603 parts, plus R_CAN_TERM (1206) and C_HOLD (10 uF 50 V 1206, the same part as C_BTN_TIME).

## Status notes

**Step 1, circuit (2026-12-07).**
- Built and checked:
  - The circuit, the converter design and the standby budget.
  - The pin-safety, fail-safe and hold-off checks, and the switch-rating rows. `service.csv` gained J_CAN.
  - `verify.py`, `cross_check.py` and `sim.py` all pass.
- Choices made at this step:
  - LM66100 for the module feed; a diode drop fails the switch-over.
  - AO3400A for the 5 V switch driver, because SYS_PWR_EN is only 2.77 V at worst.
  - Firmware precharge window of 1.0 s: the slowest ramp is 0.50 s, and the hardware stall cutoff covers the transistor.

**Step 2, firmware requirements (2026-12-07).**
- `FIRMWARE.md` written. It contains no code. It covers:
  - the hardware overrides and the input and output map;
  - the states and their transitions;
  - the thresholds, each with its source;
  - the CAN identifiers (proposals, ordered by priority);
  - BLE pairing and commands: passkey on the label, a pairing window opened by a physical action, bonded encryption, a per-bond counter and a rate limit;
  - brown-out and reset behaviour, and boot and pin rules;
  - what does not work without firmware.
- Open: the core TMP1075 limit has no recorded value (it is a heatsink item). The CAN identifiers need the supervisor's bus plan.

**Step 3, layout (2026-12-07).**
- Board: `../tools/out/pdn_mcu/pdn_mcu.kicad_pcb`. Placement and routing scripts are in `../layout/pdn_mcu/`. The power path, chopper, precharge, hot-swap, fuses, link plugs and their copper are the analog core's, copied unchanged.
- DRC: 0 errors, 0 unconnected, 0 schematic parity. Warnings left:
  - 22 dangling track stubs, 15 of them inherited from the analog core (which has 7 of its own); the stubs removed were checked one at a time against the ratsnest.
  - Silk: 7 overlaps and 9 over copper. The legends POWER BTN, RUN LOCK, MASTER ON and LINK SIG sit among new parts by the module and found no clear spot within 4 mm; 3 of the over-copper items are analog footprint outlines.
- Current paths (`measure.py`, min-cut width as 2 oz equivalent, against need; analog core in brackets):
  - Battery entry VBAT_RAW 43.1 / 28 mm (38.8). Protected rail to the shunt 43.2. Hot-swap drain 45.6.
  - Motor rail 28.2 / 28 mm. Main ground return, motor plug to battery 29.1 / 28 mm (28.0).
  - Link feed 12.4 / 10.7 mm (10.8). Brake paths 9.8 to 18.8 / 9.4 mm.
  - VBAT_AUX, fuse to link plug, 8.1 / 10.7 mm: the same on the analog core, not caused by this layout (open item there too).
- How the main paths were kept:
  - `route.py` options, all opt-in and off for other boards: `track_layer_mask` (In1 kept whole as the ground reference); `fence_pours_tracks` with `fence_erode_mm`, which keeps new signal tracks out of the VBAT_RAW and VBAT_PROT fills but lets vias pass; `net_layer_masks`, which keeps ten controller links that run north-south across the middle off In1, In2 and In4, where the 60 A ground return runs east-west with no spare width. `fence_pours` (vias too) exists but is unused. Reasons are in `../tools/out/pdn_mcu/layout.json` notes.
  - Analog crossings restored where the finisher had cut a pour: FAULT_N down the west edge on B.Cu, ID_GATE, and the I2C SDA lane (`restore_crossing.py NET[:ANALOG_NET]`).
- Part moves after the first route (`move_part.py`, positions in `../layout/pdn_mcu/positions.json`): R_ID_14S_PU, R_I2C3_SCL_PU and R_MID_T to free spots outside the battery pours; TP_3V3 to (47.25, 105.0), outside the west socket row where a probe reaches it with the module fitted. Q_LM5050_GSW stays about 25 mm from D_ID_GND: no free spot beside the diode lies outside the battery pours, so its link is kept off the ground layers instead.
- U_XIAO pin 13 (ground) has a solid pad connection: its neighbours take the thermal spokes and through-hole soldering handles a plane-joined pin.
- Reference designators hidden, as on the analog core. Legends moved off new parts by `legends.py`.
- Renders: `../tools/out/pdn_mcu/top.png`, `bottom.png`, `assembly.png`, `render3d_top.png`, `render3d_bottom.png`. Looked at for: legends hidden under right-angle plug and switch bodies (ARM, RUN LOCK partly); the module has no 3D model, so its 12 mm height and the USB-C plug path over J_MASTER_PWR are not shown and stay chassis checks.
- Rerun after layout: `verify.py` 0 not met, 57 open; `cross_check.py` passes; `sim.py` all cases pass.

**Step 4, comparison (2026-12-07).**
- `COMPARISON.md` written. Each figure carries a label: calc, cat (JLC catalogue, read 2026-12-07) or est.
- Headline (calc from catalogue ladders):
  - Parts per set: $56.04 against $58.30 at 5 sets, $49.51 against $51.56 at 10, plus the module (about $7, est).
  - Loading fees per order: $156 against $174, from 52 against 58 non-Preferred Extended types.
  - Standby at 42 V: 4.59 mA against 0.57 mA with BLE listening.
- Recommendation: adopt the controller version, and keep the analog core buildable until the firmware passes its bench tests.
- Part change made while laying out: U_I2C_RPT is now the TCA9517A in VSSOP-8 (C201698, 15,463 in stock), for board room and deeper stock. U_PERMIT uses a 0.30 mm-pad DCU land (`lib.pretty/VSSOP-8_2.3x2mm_P0.5mm_DCU`), so its 0.5 mm-pitch pads keep the 0.2 mm signal clearance.
