# Motor core (`pdn`): first bring-up

The plan powers one stage at a time from a current-limited bench supply. Each step states what to fit, what to apply, what to measure and the expected value, with the design file it comes from. Stop at the first value that is wrong. Values marked *derived* were worked out here from the netlist and are not stated in a design file.

**Equipment:**
- one bench supply 0–60 V, 0–3 A, with a current limit;
- for step 5, a second supply of 0–60 V and 1 A;
- a DMM;
- a two-channel scope;
- a 5 V USB–I²C adapter;
- jumper leads;
- a 2.2 Ω or larger power resistor for the brake terminal;
- a 10 Ω 25 W resistor for the optional fault test.

**Probe points on the board:**
- test points `TP_VBAT_RAW`, `TP_VBAT_PROT`, `TP_VBUS_MOTOR`, `TP_5V_PRI`, `TP_SYS_PWR_EN`, `TP_DONE`, `TP_MODE14`, `TP_VCHOP` and `TP_PWR_GND`;
- for anything else, the component pads named in each step.

There is no test point on VBAT_AUX, FAULT_N, WIN, REF25 or the gates. Their resistor pads are reachable, so this is not a defect.

## 0. Before any power (board as delivered, plus hand-fit parts)
1. Inspect the board.
   - Polarity: every polymer `+` (square pad) should be on the rail side.
   - LED and diode cathode bands should match the silk.
   - Check the 2N7002DW and TCA9534 pin-1 dots.
   - The seven TOLL packages (`Q_ID_1`–`3`, `Q_HS_1`–`3`, `Q_CHOP`) should sit flat; look for tilt. Their drain tabs are printed through 42 round apertures, 44 % of the tab (findings S2, pdn CHANGES "Readiness fixes after core-cuts").
   - The board must have been ordered with epoxy-filled, capped vias (POFV; JLC's default at six layers). About 50 vias per TOLL tab and the four in the LM5017 pad sit under paste; open vias would wick the solder away.
2. Fit the hand-fit parts in the HAND-FIT.md order.
   - Do **not** fit F_AUX or F_BRAKE yet.
   - Leave the E-stop plug and the link cables off.
   - Set SW_ONBOARD_MASTER_PWR to LOCK and SW_ONBOARD_ARM to DISARMED.
3. Measure resistance to `TP_PWR_GND`:
   - `TP_VBAT_RAW`: no short. It reads tens of kΩ and creeps upward as the capacitors charge.
   - `TP_VBUS_MOTOR`: about 3 kΩ (R_BLEED_1 ∥ R_BLEED_2 = 3.4 kΩ, in parallel with dividers of about 100 kΩ; *derived*).
   - `TP_5V_PRI`: no short.
   - Between `TP_VBAT_RAW` and `TP_VBUS_MOTOR`: open, with no conduction in either direction beyond the dividers. This means the main switch and the precharge switch are off.

## 1. Battery input, protection and the always-on nodes (master locked)
- **Apply:** 30 V at a 50 mA limit, into P_BAT_PLUS (+) and P_BAT_MINUS (−).
- **Expect:**
  - Supply current of a few mA. The design figure is 3.44 mA off at 36 V (P38), and the 42 V standby budget is 4.592 mA (POWER-SEQUENCE.md). It is lower here because the E-stop loop is open.
  - `TP_VBAT_PROT` within about 50 mV of `TP_VBAT_RAW`: LM5050 drives Q_ID_1/2 on.
  - LM5050 GATE (pad 5 of `U_IDEAL_DIODE`, or `R_ID_G1`) about 12 V above VBAT_RAW (SNVS629F).
  - MASTER_SRC (cathode of `D_MSTR`) about 15 V (zener, 14.25–15.75 V).
  - `TP_SYS_PWR_EN` 0 V. `TP_5V_PRI` 0 V. `TP_VBUS_MOTOR` 0 V.
  - Every LED dark.
- Step the supply to 42 V, then 58.8 V, still at a 50 mA limit. The current should stay in the low mA. MASTER_SRC should stay at about 15 V.

## 2. Master on: 5 V supply, latch and computer enable
- **Fit:** F_AUX (20 A blade). VBAT_AUX should equal VBAT_PROT; measure at the C_AUX_1 pads.
- **Apply:** 36 V at a 200 mA limit. Set SW_ONBOARD_MASTER_PWR to RUN.
- **Press the button:** short J_MASTER_PWR pin 1 (contact) to pin 3 (ground) for under 1 s. Pin 2 is the lamp feed (D104).
- **Expect:**
  - `TP_SYS_PWR_EN` about 11–15 V (*derived*: MASTER_SRC less the PNP saturation voltage).
  - `TP_5V_PRI` 5.06 V (1.225 V x (1 + 47k/15k), LM5017).
  - LED_5V and LED_MASTER on.
  - J_MASTER_PWR pin 2 feeds an illuminated button's lamp (pin 2 to pin 3) from +5V_PRI through 1 kΩ and `D_BTN_LED`: about 2.3 mA while the master is on, none while it is off (D104). Without a lamp, a 10 kΩ load from pin 2 to pin 3 reads about 4.0 V (*derived*: 5.06 V less a 0.65 V diode drop, shared 10k in 11k).
  - AUX_EN at J_LINK_SIG pin 1 about equal to SYS_PWR_EN, through 100 kΩ.
  - +5V_LINK at J_LINK_SIG pin 5 about 5 V.
  - REF25 2.50 V, 2.4987–2.5013 V (`U_REF` pins 5 and 6, REF3425: ±0.05 % initial at 25 °C, ZHCSGP2A §7.5; P62).
  - `TP_DONE` 0 V.
  - Supply current up by some tens of mA.
- **Scope:** BUCK5_SW (`L_BUCK5` pad 1) shows clean switching. The 5 V rise is monotonic, with no overshoot above 5.5 V.
- **I²C:** connect the 5 V adapter to J_LINK_SIG (pin 2 GND, 3 SDA, 4 SCL). The pull-ups are on the board, so do not use the adapter's own.
  - Scan: 0x21 (TCA9534) and 0x40 (INA237), nothing else. The core has no TMP1075 since P52.
  - INA237 DEVICE_ID should read 0x237x (the part is INA237, not INA238).
  - VBUS register at 3.125 mV/LSB: within about 0.4 V of the supply (CHANGES "Reads within 0.36 V at 58.8 V").
  - INA237 DIETEMP: room temperature. TEMP_LIMIT reads its reset value after power-up; write 0x3580 (107 °C) and read it back, as the supervisor does before it permits arming (P52).
  - INA237 BUVL (P60, P62): reads 0 after power-up (off). The supervisor writes it with TEMP_LIMIT before it permits arming: 2.6–2.8 V per cell (firmware's choice; 2.61 or more for a two-wire battery with the G3 stand-in) times the cell count from BAT_ID, at 3.125 mV a count. At 2.6 V per cell: 10S 26.0 V = 8320 (0x2080), 12S 31.2 V = 9984 (0x2700), 13S 33.8 V = 10816 (0x2A40), 14S 36.4 V = 11648 (0x2D80); at 2.8: 10S 0x2300, 12S 0x2A00, 13S 0x2D80, 14S 0x3100. Averaging near 1 s and SLOWALERT set, so ALERT compares the averaged value (the load sags of P57 pass). Read it back, and in service about once a second: an INA237 reset clears BUVL to 0 with no flag, so firmware rewrites it on a mismatch and logs the event (the analog guards hold 2.5 V per cell or more meanwhile). Check once: with a bench supply on the battery input and BUVL at 2.6 V per cell, lower it through 26.0 V and see FAULT_N fall within about 2 s; the analog cutoff must not act above 25.81 V.
  - TCA9534 input port: P0 = 1 (disarm pull-up, P31); P2 DONE_SNS = 1 (DONE low; read inverted, P22); P4 = 0; P6 = 0 with the button released; P7 = 0.
- **Button checks (D91):**
  - A short press reads P6 = 1 during the press and 0 after, and the power stays on.
  - Holding the button turns the board off after 4.1–7.9 s (POWER-SEQUENCE.md: 5.73 s nominal).
  - LOCK drops SYS_PWR_EN to 0 at once.
  - Return to RUN, then press again to restart.

## 3. Arm loop and precharge (no motors, no brake fuse)
- **Fit:** close the arm loop.
  - Mate J_LINK_PWR to pdn2 through the real link cable, or plug in an XT30(2+2) female with pins 3 and 4 joined.
  - Plug a 3-way GH into J_ESTOP with pins 1 and 2 joined (E-stop closed).
- **Apply:** 36 V at a 2 A limit. Press to start. Over I²C, set TCA9534 P0 to an output and write it low (supervisor permit).
- **Arm:** set SW_ONBOARD_ARM to ARMED.
- **Expect:**
  - LOOP_SENSE (J_ESTOP pin 2) about 10–15 V. It reaches the 15 V clamp only at higher pack voltage; *derived*.
  - The precharge current pulse is 0.92–1.30 A (P47). It is very short here, because the board holds only about 0.12 mF (*derived*: C_VBUS_BULK 47 + 47 + 22 µF), so watch it on the supply or with a current probe.
  - `TP_VBUS_MOTOR` rises to the supply voltage.
  - `TP_DONE` goes high (about LOOP_SENSE); P2 reads 0.
  - Q_HS gates (`R_HS_G1` pads) about 10–12 V above VBUS (TPS48111 charge pump).
  - LED_VBUS on. `TP_VCHOP` about 14 V (BCP56-16 follower from the 15 V zener).
- **Disarm:** set ARMED back to DISARMED. DONE should fall at once, and VBUS should decay through the 3.4 kΩ bleeders.
- **Also check the disarm paths:**
  - Write P0 high: the board disarms.
  - Unplug the J_ESTOP jumper: the board disarms.
  - Unplug J_LINK_PWR: the board disarms (P12).
- **Precharge-ready level (P59, prediction written before the bench, `sim/circuits/revb/revb.py ready`).** Disarmed, keep 36 V on the battery input and put a second supply (0.2 A limit) on P_OUT_PLUS and P_OUT_MINUS, starting at 30 V. Watch U_CMP_B pin 2 (PR_SNS) against pin 3 (REF25, 2.5 V) and raise the second supply slowly.
  - PR_SNS sits near 6 V with the rail low and falls through 2.5 V when the rail is 2.13–3.48 V below the battery over −40 to 85 °C and all parts (ngspice and closed form, `R_PR_E` 82k); the room-temperature band comes from `revb.py ready` before the bench. Under 1.5 V would leave too little above the rail's 0.5–0.7 V standby drop; over 3.6 V brings the switch-on peak near the lowest short trip.
  - The model is wrong if the crossing is outside 3.0–4.5 V below the battery.
- **Shorted-rail current through the precharge path (rev B screen, prediction written before the bench, `sim/circuits/revb/precharge.py`).** Put a 48 V supply (2 A limit) on the battery input and short P_OUT_PLUS to P_OUT_MINUS through a 10 A ammeter. Arm once and read the current while the try lasts (1.95–3.60 s; one try only, then let Q_PCH cool for 2 minutes).
  - Expected 0.92 A typical (TPS2490 in power limit: about 44 W across Q_PCH). The datasheet's −32 % power-limit corner with every other part at its slow end gives 0.51 A; at that corner the slowest 58.8 V precharge (5.32 mF, 0.48 A standby) still finishes in 1.58 s (1.45 s in TI's model), inside the 1.85 s firmware arm allowance and the 1.91 s shortest window the TPS2490 sees.
  - A board that draws less than 0.51 A has a power limit outside the datasheet's spread: replace U_PCH_LIMIT, or check R_PCH_SENSE_TOP (47 Ω), R_PCH_SENSE (1 kΩ), R_PCH_PROG (47 kΩ) and VREF (3.9–4.1 V) before anything else.
- **Optional fault check** of a failed precharge (P47): put 10 Ω across P_OUT_PLUS and P_OUT_MINUS and arm at 30 V.
  - The rail stays near 11 V. Precharge ends within the 1.95–3.60 s arm window (rev B, 555 form: `C_WIN` through `R_CW_DIS` down to 0.385 of the 5 V rail; about 2.9 s with a nominal capacitor at room temperature) and the board does not arm. Time it: outside 1.95–3.60 s, check `C_WIN`, `R_CW_DIS` and `R_WTH_T`/`R_WTH_B` before anything else.
  - Q_PCH takes about 40 J (*derived*), well under the 278 J a full window allows (rev B).
  - Do this test once only.

## 4. Brake chopper (F_BRAKE fitted)
- **Fit:** F_BRAKE (30 A blade) and a 2.2 Ω or larger power resistor on J_BRAKE_DUMP. The brake bank of 10 x 22 µF charges through L_BRAKE_FEED.
- With the board armed at 40 V, LED_FUSE_BRAKE should be off; it lights only when the fuse is open (P24). Pull F_BRAKE: the LED lights.
- **Relative trip (P59, prediction written before the bench, `sim/circuits/revb/revb.py brake`):** connect the second supply (+ to P_OUT_PLUS, − to P_OUT_MINUS) at a 0.5 A limit and raise it slowly above 40 V. The ideal diode stops it pushing into the first supply.
  - The chopper starts when the rail is 0.78–0.80 V above the battery input (VBAT_RAW) with typical parts, 0.71–0.90 V over all parts at room temperature, and 0.70–0.93 V over −40 to 85 °C (closed form and ngspice with TI's LM2903B and onsemi's transistor models). It releases 0.40–0.46 V above the battery with typical parts (0.33–0.51 V over all parts at room temperature), never less than 0.30 V.
  - Measure the difference directly: scope `TP_VBUS_MOTOR` minus `TP_VBAT_RAW` (two probes, math channel) or a DMM between them, and watch LED_CHOP. The trip does not move with the battery voltage: repeat at 30 V and 48 V and expect the same difference within 0.02 V.
  - The model is wrong if the trip is outside 0.65–1.0 V above the battery, or if it moves by more than 0.05 V between 30 V and 48 V.
  - Expect LED_CHOP on and the second supply's current limit taken by the dump resistor.
- **Ideal-diode recovery (prediction written before the bench, `sim/circuits/sim2_reversal.py bench`).** With the second supply holding VBAT_PROT above the battery, `Q_ID_1`–`3` are off (LM5050 GATE at VBAT_RAW). Load VBUS_MOTOR with about 2 A (a 20 Ω resistor at 40 V) and switch the second supply off. Scope LM5050 GATE (`R_ID_G1` pad on the ID_GATE side) against `TP_VBAT_RAW`, and `TP_VBAT_PROT` against `TP_VBAT_RAW`.
  - Predicted: GATE rises from 1 V to 3 V above VBAT_RAW at 0.37–0.82 V/ms (0.59–0.63 V/ms typical), set by the LM5050-1 charge current (20–41 µA, SNVS629F p.5) and 19 nF of gate capacitance per transistor near zero VDS (HYG015 Fig. 10). VBAT_RAW − VBAT_PROT sits at about 0.7 V (body diodes) and falls below 0.1 V 3.9–10.4 ms after the supply is removed, when GATE is 3.2–3.9 V above VBAT_RAW.
  - The model is wrong if the ramp is outside 0.33–0.9 V/ms: the gate capacitance near zero VDS is then not 19 nF per transistor, and Sim 2's diode-heating times scale by the same ratio.
  - Scope BRAKE_DRAIN (the `Q_CHOP` tab) against `Q_CHOP`'s source pins with a short ground spring, 200 MHz bandwidth, triggered on the falling gate. The dump resistor draws its full current from the brake bank (about 19 A at 40 V with 2.2 Ω), whatever the supply limit.
  - Predicted at a 40 V rail (prediction written before the bench, `sim/circuits/sim_brake.py bench`, TI's UCC27517 and LM2903B models with the datasheet HYG015 model): turn-off peak 52.6–63.8 V for a commutation loop of 13.6–27.1 nH (48.9 V at 8.1 nH), ringing at 14–20 MHz (26 MHz at 8.1 nH) after the peak. At the 61.4 V brake rail the same models give 87.3–87.5 V at 27.1 nH and 77.0 V at 13.6 nH; P55's model gave 77.9 V at 27.1 nH because its transistor model carries 66–81 % less current than the datasheet's Fig. 5 near threshold, so its current falls more slowly.
  - Read the loop from the ring: L = 1 / ((2π f)² × 4.2 nF), with Q_CHOP's output capacitance at the rail (about 3.2 nF) and the 1 nF snubber capacitor. A loop above about 19 nH puts the full-rail peak above 83 V, P55's 100 V / 1.2 limit (ours); the cheapest response is a larger `R_CHOP_G`, re-checked for heat.
  - The model is wrong if the 40 V peak exceeds 66 V or the ring is outside 12–30 MHz.
- **Backup level and over-voltage cutoff (P59):** these need both supplies above 59 V, so do them only with 60 V-rated gear. The backup brake level (LM4040A on REF_CHOP, R_CB divider) trips at 59.5–64.8 V over all parts and temperatures (nominal 62.1 V). The cutoff opens at 61.8–65.6 V over parts and temperature (REF3425 on REF25 since P62; `sim/circuits/revb/results/dividers.json`), below the SMDJ60CA clamps' 66.7 V.
- **10S start limit (P59, testable on 48 V gear):** tie BAT_ID to minus (10S) with half the supply on the middle wire, and try to start at 44 V, 46 V and 48 V. It starts below 45.1 V and refuses above 48.5 V over parts and temperature (REF3425 since P62; `results/dividers.json`). A full 12S pack (50.4 V) is always refused.

## 5. Battery identity and pack mode
Use J_BAT_MID (pin 1 middle wire, pin 2 BAT_ID).

| BAT_ID | Middle wire | Expected `TP_MODE14` and TCA9534 P5 |
|---|---|---|
| Open | Any | High (14S) |
| Tied to minus | Half the supply on pin 1 | Low |
| Tied to minus | Absent | High |

All three rows are *derived* from the netlist. Confirm the third row against P2's intent (findings, "Could not verify").

**Weak-pack check, each 5S pack (P62, prediction written before the bench, `sim/circuits/revb/revb.py weak`).** With BAT_ID tied to minus and a 30 V battery supply, feed the middle wire (J_BAT_MID pin 1) from a second supply through a 1 kΩ resistor (the adapter's, D45), and read MID_OK (U_CMP_MID pin 1) and FAULT_N (TCA9534 P3). The bands below are over −40 to 85 °C and component life; a new board at room temperature sits well inside them (the test board's S3 table gives the 25 °C ranges, about ±0.05 V).
- Lower pack: lower the middle-wire supply from 15 V. MID_OK falls, and with it FAULT_N through `Q_LWEAK` (the middle wire is present), at 12.60–12.83 V measured at the supply side of the 1 kΩ (closed form; ngspice 12.60–12.83 V).
- Upper pack: raise the middle-wire supply from 15 V. FAULT_N falls (MID_OK stays high) when the battery minus the middle wire is 12.54–12.87 V (closed form; ngspice 12.65–12.76 V).
- Both must lie inside 12.5–12.92 V: 2.5 V per cell, and half the INA237's lowest 10S cutoff at 2.6 V per cell.
- Middle-wire presence: with 36 V on the battery input, raise the middle wire from 0 V. FAULT_N falls (`Q_LWEAK` on, the lower pack weak) somewhere between 2.0 and 10.3 V and stays low up to the lower-pack trip; above that trip FAULT_N rises again.
- Unplug the middle wire on a 12S setting (BAT_ID tied to minus, 36–50 V): MID_OK low, MODE14 high, FAULT_N high (the presence stage reads the wire absent).
- Two-wire 10S adapter with the G3 stand-in (49.9 kΩ from + and 61.9 kΩ to −, TNPW 0.1 %; CONTRACT.md): at 30 V MID_OK and FAULT_N are high; lowering the supply, a stage trips at 25.20–25.89 V.
- With the master off the upper stage's op amp is unpowered (`Q_TOPS` off): the storage drain is 4.3 mA at 42 V (G9).
- The model is wrong if either trip is outside 12.5–12.92 V, or the presence level is outside 2.0–10.3 V.

## 6. Plug-in transient (findings S4)
Use the real battery and the real cable, with the link mated first (placement notes, "Battery rules"). The INA237's pins are rated 85 V absolute. `verify.py` P08 gives 82.2 V at 2 µH and 15 mΩ, the battery rule's floor, and 88.0 V at 5 mΩ.
- Before the first plug-in, measure the loop resistance from pack, contacts and leads (a four-wire milliohm reading, or the voltage drop at a known current). It should be 15 mΩ or more. A 14S pack of up to three 4 mΩ cells in parallel meets this on its cells alone.
- Capture `TP_VBAT_PROT` on the scope at plug-in. A capture over about 82 V reopens P08.

## 7. Heat and load (later, with the heatsink fitted)
- 60 A continuous and 100 A for 10 s (P27).
- The INA237 die sensor trips FAULT_N at the written TEMP_LIMIT, 107 °C (P52). Check once by writing a limit just above the room reading and warming the INA237: FAULT_N must fall.
- The overload trip is at 112–142 A with a 1.55–6.18 s wait (P9, P36).
- **Pack resistance, from the robot's own running (replaces the test board's pack load, dropped 2026-12-08).** Log the core INA237's pack current and VBUS at its fastest conversion during ordinary motion: standing up, trotting, small hops. For each current step of 20 A or more, R = ΔV/ΔI over the first 5 ms after the step. Record the pack pair, its charge state and its temperature. The jump limit of D113 rests on the worn 60 mΩ end of the 15–60 mΩ range (`sim/scenarios/REPORT.md` section 6); it stays at 12 cm until these logs show the pack resistance, then `jump_sweep.py` is re-run at the measured value.
- **Main-switch turn-off and the commutation-loop inductance (prediction written before the bench, `sim/circuits/sim4_turnoff.py bench`, `results/sim4-bench.json`).** The 120 Ω gate resistors (`R_HS_G1`–`3`, pdn decision P56) were chosen for a loop extracted from the copper: 9.4–22.7 nH realistic, 36 nH upper bound (`sim/circuits/loop_inductance.py`). This step checks that figure at a safe current.
  - Do it **before fitting `C_VBUS_BULK_1`–`3`.** With the bank fitted, VBUS_MOTOR is held up and the turn-off no longer commutes through D_VBUS_NEG, so the loop under test is a different one.
  - Run the board from the battery (or the 0–60 V supply at its highest setting with a current limit above 25 A) with a 3 Ω power resistor on P_OUT, about 20 A at 58.8 V, on leads of about 1 µH. Open the E-stop. Scope `Q_HS_1` drain (the tab, HS_DRAIN_NODE) against its source pins (VBUS_MOTOR) with a differential probe, or two probes and math, at 200 MHz bandwidth with short ground springs. Scope VBAT_PROT at `TP_VBAT_PROT` on the second channel.
  - Predicted, HYG015 model, spread to matched thresholds:

    | Loop | Overshoot of VDS above VBAT_PROT | Ring after the peak | Current fall, PD command to 5 % |
    |---|---|---|---|
    | 9.4 nH (realistic low) | 2.5–4.1 V | 15–17 MHz | 4.6–5.9 µs |
    | 22.7 nH (realistic high) | 3.8–7.1 V | 9.6–11 MHz, or damped within a cycle | 4.6–5.9 µs |
    | 36 nH (post.py upper bound) | 4.9–9.6 V | 8.3–9.1 MHz, or damped | 4.6–5.9 µs |

    Each range runs from 1 µH leads to a 50 µH choke in series with the resistor, which holds the current like the robot's rail. With 22 Ω the same loops gave 12–28 V.
  - Read the loop from the ring when one is visible: L = 1 / ((2π f)² × 10 nF). The 10–12 nF is what the model rings against, mainly the three transistors' output capacitance (our reading of the model, which has no datasheet data above 30 V). Otherwise read it from the overshoot in the table.
  - **Controller pin slew (pdn decision P58).** The TPS48111 allows 60 V/µs on its drain-side pins, VS, CS+, CS− and ISCP (SLUSEE5E section 6.1); they hang on the shunt's Kelvin lines behind the new filters. Predicted for this 20 A E-stop against ground (`sim/circuits/sim4_turnoff.py bench-pins`, `results/sim4-bench-pins.json`, over the three loops, both lead cases and both thresholds): CS− (`C_HS_KN.1`), CS+ and ISCP (`R_HS_ISCP.2`) 1.0–4.1 V/µs with the capacitors at 100 nF, up to 7.9 V/µs at 50 nF; VS (`C_HS_VIN.1`) under 0.5 V/µs. The shunt's S+ pad (`R_SHUNT` pin 2), ahead of the filters, moves at 22–100 V/µs in the same runs. At the 242 A trip the model gives at most 22 V/µs on the pins (32 V/µs at 50 nF; `REPORT.md` section 12). Use a third channel with a short ground spring to the nearest ground via, or move one probe between E-stop openings, and read the steepest 5 ns of each edge.
    - The model is wrong if a filtered pin moves faster than 15 V/µs, or faster than a quarter of the S+ pad in the same opening. Then find the cause (capacitor value at bias, a missing ground via) and re-run `sim4_turnoff.py pins` with the measured S+ slew before arming the robot.
  - What it means: up to 22.7 nH, the 120 Ω resistors hold the 242 A trip at 81 V or less with both transistor models (20 % under the 100 V pin rating). Between 22.7 and 36 nH the margin shrinks (89 V with the HYG015 model, 104 V with Infineon's model at 36 nH): re-run `sim4_turnoff.py design` at the measured loop before arming the robot.
  - The model is wrong if the overshoot exceeds 12 V, or a ring is below 7 MHz or above 30 MHz.

These are the bench items in `reviews/test-pcb-plan-neon.md`, Wave 2. They need the robot's supply or a load bank, so they are outside first power-up.

## 8. Predictions from the scenario simulations

These values come from `electronics/sim/scenarios/` (method, inputs and limits in its `REPORT.md`). Each one was written before any board existed. A result outside the stated range means the model is wrong in the way the last column says. In that case, correct the model and rerun the scenarios before trusting their other results.

| # | Prediction | How to measure | A result that means the model is wrong |
|---|---|---|---|
| S1 | **Actuator regeneration** (ACTUATORS.md test 6, line 456, changed so that it can tell the cases apart). Drive one RS06 output with a second RS06 at 10 rad/s against 11 N·m of braking torque. Feed the braking motor from 36 V through a diode, with a 22 Ω bleeder and 1 mF on the motor side. The bleeder draws V²/22 Ω, about 57 W at 35.5 V. The braking motor supplies f × 75 W of it, and the bench supply supplies the rest. The 75 W is our model's figure: 110 W of mechanical power less 35 W of copper loss at 14.3 Apk. So f = (V²/22 Ω − V × I_supply) / 75 W. Above f = 0.76 the diode blocks and the capacitor rises to √(f × 75 W × 22 Ω), which is 40.6 V at f = 1. Turning the output slowly by hand, as test 6 is written, cannot tell the cases apart: below about 3 rad/s the copper loss exceeds the mechanical power. | Log the supply current, the capacitor voltage and the motor's `VBUS`. Stop at 50 V. | f is the unknown, so neither end means the model is wrong. The model is wrong if f comes out above 1 or below −0.1 (the drive drawing power while braking). The measured f replaces the 0–1 range in `inputs/motors.csv` `all.regen_fraction` and decides the heavy-robot landing results. |
| S2 | **Switch-on current at the first arm with the robot connected** (breakouts and motors). Peak current in R_SHUNT: 97 A at 36 V and 112 A at 42 V, if the loop inductance between the banks is 30 nH or more (crosscheck_simpy.py, scaled from sim.py's 153.4 A at 58.8 V). With no inductance it would be about 2.7 times higher, and above the 177 A short trip. | Differential probe across R_SHUNT (0.2 mΩ: 100 A is 20 mV), triggered on arm. | A peak above 150 A at 36 V, or a short-circuit latch on arming. Either means the inductance is lower than sim.py assumes (15 nH per capacitor), and its pass is void. |
| S3 | **Precharge with both breakouts connected and no motors** (1.08 mF ±20 %). The ready signal comes 39–65 ms after the gate delay at 36 V, and 43–74 ms at 42 V. | Scope `TP_VBUS_MOTOR` from arm to the hot-swap turning on. | Outside the range by more than 20 %. |
| S4 | **Undervoltage cutoff filter** (`C_UV_FILT`, 4.7 µF on HS_UVLO_NODE, pdn decision P57). With the loop closed and a 10S pack, HS_UVLO_NODE settles with a time constant of 35 ms nominal, 20.5–39 ms over tolerance, temperature, ageing and DC bias (the bias is our estimate). A 2 ms dip from 36 V to 27 V, below the whole 27.83–29.84 V cutoff range, does not turn the motors off (the filtered view falls by under 1 V); without the capacitor it would. A step from 36 V to 26 V that stays turns them off 26–50 ms later (1.27 time constants). The E-stop still cuts DONE at once. `sim/scenarios/uv_filter.py`: every Tinfox trot and downhill case at the HOT-36 corner rides through; the 30 cm drop at 2× gain needs 21 ms. | Armed at 36 V on the bench supply, with no motors, 10S settings (middle wire present). (a) Pull the supply to 27 V for 2 ms (second supply through a MOSFET, or a supply with a list mode) and watch FAULT_N at the R_UV_SER pad. (b) Step the supply from 36 V to 26 V and hold it; scope HS_UVLO_NODE at `C_UV_FILT` and FAULT_N. Read the time constant from the HS_UVLO_NODE step (about 3.0 V to 2.15 V). (c) Open the E-stop: DONE falls at once, as before (0.02 ms in `pdn/sim.py`). | FAULT_N falls during the 2 ms dip; the time constant is under 21 ms (then the drop case would cut the motors; fit the board's 10 µF C15850 on the same land) or over 45 ms; or DONE lags the E-stop. |
| S5 | **Robot jump current**, Tinfox on M18 packs near 36 V, windings cool. A hop of about 8 cm peaks at about 41 A; the scripted 20–22 cm crouch-jump peaks at 131–139 A for 16–25 ms above 112 A (`results/jump_sweep.json`). | Differential probe across R_SHUNT, or the INA237 at its fastest conversion, during the jump. Record the jump height. | At a 20 cm jump with cool windings, a peak above 160 A or below 100 A. The 8 cm hop outside 30–55 A. |
| S6 | **Bus during a 30 cm drop on a full 42 V pair.** The brake engages and the bus peaks at 43.1 V (OV-42 end). | Scope `TP_VBUS_MOTOR` and LED_CHOP during a drop onto the feet. | A peak above 45 V means the actuators return more than the regen_max end allows. No brake activity together with a bus rise under 0.3 V means they return almost nothing (f near 0). |
| T1 | **Main path at 60 A steady** in 40 °C air with the heatsink fitted (`sim/scenarios/thermal.py`). The hottest transistor tab is at 52–65 °C and the INA237 die reads about 53 °C. The low end uses RDS(on) at the actual junction temperature; the high end is the fixed 1.7× hot RDS(on) of the earlier design check. | Thermocouple on the Q_ID_3 drain tab; INA237 DIETEMP over I²C. | A tab more than 15 K above 65 °C. |
| T2 | **INA237 against the hottest tab** at 60 A: 3–4 K apart. Decision P52 maps the 107 °C INA237 trip to a 130 °C tab on this basis. | As T1, both readings at once. | A difference above 10 K: P52's mapping is wrong. |
| T3 | **Thermal solver on a coupon.** One TOLL on 6 cm² of 70 µm copper, 40×40×1.5 mm FR4, held vertical in still air, dissipating 1.5 W: RthJA 38–56 K/W (Infineon publishes 40 K/W for this board; the solver gives 45–56 K/W). | Power the body diode at a known current; read Tj from its forward voltage, calibrated in an oven. | Above 56 K/W: the solver is no longer conservative. |
| T4 | **Brake pulse.** 10 J into the dump resistor from a warm 60 A start (a 30 cm drop at 42 V). The Q_CHOP tab rises by less than 5 K. | Thermocouple on the Q_CHOP tab; LED_CHOP shows the pulse. | A rise above 10 K: the brake's switching-loss model is wrong. |
