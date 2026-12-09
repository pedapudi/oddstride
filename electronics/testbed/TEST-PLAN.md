# Test board ("testbed"): plan

The test board is ordered and measured before the four main boards (motor core `pdn`, `pdn2`, `logic`, `pdn/breakout6`). A main-board respin costs about $800 and weeks. The test board earns its place only through measurements that do one of two things:

1. settle an unknown the simulations could not settle, because a measurement is the strongest outside truth (`sim/scenarios/REPORT.md` section 2);
2. prove a risky circuit, footprint or assembly step of a main board on cheap copper, so a fault appears on a $20 board instead of an $800 one.

Every section below names the decision or main-board risk it retires. A candidate that retires nothing was dropped.

## Board at a glance

- **One design**, two copper layers, 1 oz, HASL, 1.6 mm, green, 100 x 90 mm (under JLC's 100 x 100 price step). JLC makes 5 and assembles 2 (its minimums) with Economic assembly: every JLC part is SMD on the top side, and JLC solders no through-hole part. Only one working board is needed; the second is a spare.
- **Why two layers.** No section needs the main boards' stack-up for its purpose:
  - the hot-swap section runs at a scaled current of under 1 A;
  - the actuator bus is rated 15 A on one port at a time (the XT30(2+2) continuous rating, ACTUATORS.md section 7), on F.Cu pours over an unbroken B.Cu ground. post.py's field solves (`layout/testbed/post-spec-portA.json`, `-portB.json`) give a 57 K peak copper rise (112 °C in the 55.5 °C air ceiling check.py assumes, under the 130 °C laminate limit) with port A at 15 A while the chopper dumps 6.1 A, and 32 K with port B alone (2026-12-09 layout; 51 K and 28 K before the rev B parts). The busiest ground via then carries 3.07 A, at the 0.4 mm via's 3 A guide, and one 0.3 mm router via beside the brake stage carries 2.15 A against its 2 A guide; both are guides in the post.py spec, and check.py passes;
  - the CAN and I2C runs are short; the one long I2C run, section L's, is a cable off the board.
- **What two layers give up.** The core's TOLL tabs sit on about 50 filled, capped vias (POFV) with a windowed stencil. The test board does not reproduce that: its TOLL pads have no vias in the pad. The test board proves the land pattern and JLC's placement and rotation, not the core's via-in-pad solder joint.
- **One microcontroller.** A XIAO ESP32 sits on two 1x7 2.54 mm headers the owner solders, with the logic board's pin map for CAN and I2C. The ESP32-C6 suits classic CAN at 1 Mbps; the ESP32-C5, the robot's supervisor module, also does CAN FD. Its USB is the log link to a laptop.
- **Common ground.** All sections share one ground. Each power input has its own terminal, and the owner fuses it off the board.

## Sections kept

### A. Measurement and control

**What it is.**
- The XIAO, on plain plated holes for 2.54 mm headers (`XIAO_Header_2x7`: the logic board's pads without its strap slots). The owner solders the headers (`HAND-FIT.md`).
- Two INA237 monitors, A and B, on the two actuator branches.
  - Each reads its shunt and a bus voltage at 50 to 4120 µs per conversion (SBOSA20A table 7-6); the firmware uses 84 µs.
  - Polling both at 84 µs conversions gives about 2 kHz each.
- TCAN1042HGV on the XIAO's D9 (TXD) and D8 (RXD), wired as the logic board's supervisor transceiver (`logic/parts.csv` U_SUP_CANFD_PHY), with a 120 Ω terminator.
- The CAN bus reaches two places:
  - pins 3 (CAN_L) and 4 (CAN_H) of both actuator ports, so a stock 4-wire XT30(2+2) lead commands an RS02 or RS06;
  - a row of three plated holes, CAN_H, GND, CAN_L, for a GH1.25 pigtail to the RS03 and RS04, whose CAN is on a separate GH1.25 2-pin plug (ACTUATORS.md section 7). A JST GH header here would only repeat the logic board's leg header, whose JLC fit is already verified (`logic/rotation_offsets.csv`), so it is not worth its type fee.
- One NTC thermistor input on the XIAO's A0 (D0), for transistor tabs, resistor bodies and section S's temperature log.
- The I2C bus (D4 SDA, D5 SCL) with the logic board's supervisor pull-ups, 2.2 kΩ to 3.3 V (`logic/parts.csv` R_SUP_I2C_SDA_PU, R_SUP_I2C_SCL_PU), so section L sees the robot's near end.
- Plated test points with a ground point beside each group.
- **Firmware:** `firmware/testbed_idf/`, an ESP-IDF project on the supervisor's release (ESP-IDF 6.1), built with `idf.py set-target esp32c6 build` (or `esp32c5`) and flashed over the XIAO's USB with `idf.py flash monitor`. Its commands and output lines are in `PROCEDURES.md`, section "Firmware". The Arduino sketch first written for the board is kept in `firmware/superseded/arduino/` for reference only.

**XIAO pins.** All eleven were in use before rev B. Section S needs two more inputs, PR_OK and MID_OK (the brake shares the chopper's existing D6 input). They take D10, which carried a scope trigger, and D1, which carried a second NTC input. Neither is needed: the load-step test triggers the scope from TP_HSL_GATE, the gate the pulse drives, and no procedure used a second NTC. Neither D1 nor D10 is a strapping pin on the ESP32-C6 or C5 (`electronics/reviews/readiness/MCU-PINS.md`).

**What it retires.**
- It is the instrument for sections H, R, S and L.
- It also proves, before the logic board is ordered, that the supervisor's CAN circuit (XIAO ESP32 D8/D9, TCAN1042, STB grounded) commands real RobStride motors with the robot's harness and termination (D74, D80).

**Extended types:** INA237 and TCAN1042HGV, both on the core or logic board.

### H. Hot-swap unit test (core `HOTSWAP` subsystem, scaled)

**Why it is the strongest candidate.** TI's TPS48111-Q1 model is encrypted. Our behavioural model (`sim/circuits/tps48111.py`, REPORT.md section 3) rests on datasheet numbers only: no waveform validates its delays or its PU and PD stages (REPORT.md section 9). The trip levels, the overload wait and the turn-off of the 60 A main path all rest on it.

**What it is.** A pin-for-pin copy of the core's `HOTSWAP` netlist:
- U_HOTSWAP on the core's own `VSSOP-19_DGX0019A` footprint;
- three HYG015N10NS1TA, each with its own 120 Ω gate resistor (P56);
- R_HS_SET 100 Ω, R_HS_ISCP 2.0 kΩ, R_HS_IWRN 47 kΩ, all 1 % (see "What changes");
- the four 47 µF timer capacitors with the 39 kΩ reset resistor (P36);
- C_HS_BST and C_HS_BST2;
- the P58 slew filter: R_HS_VS with C_HS_VIN, and R_HS_KP/C_HS_KP and R_HS_KN/C_HS_KN on the Kelvin lines;

**What changes, and why.**
- **The shunt.** It is a 0.1 Ω 1 % 1206, a Basic part (C25334), instead of the 0.2 mΩ ASR. Every threshold of the TPS48111 is a sense voltage (SLUSEE5E equations 6 and 11), so the controller sees the core's millivolts at 1/500 of the current. A 0–60 V, 3 A bench supply can then trip it.
- **The trip resistors.** R_HS_ISCP is the core's 2.0 kΩ 1 % (Basic), so the short trip is the core's setting. R_HS_SET and R_HS_IWRN stay 1 % Basic parts where the core uses 0.1 % thin film (P59 stability basis; core overload 111–143 A, short trip 160–228 A): the overload level's spread is set by the controller's ±2 mV, about ±8 % of 25.7 mV, so the 0.1 % parts would add two Extended fees for little. Each threshold measures a constant of the TPS48111 (the IWRN gain with P58's filter shift, and I_ISCP with its 464 Ω term), and the core's thresholds follow from the same equations with the core's values. This board's bands, fresh at room temperature (`PROCEDURES.md` H2, H3):
  - overload: 23.2–28.3 mV, which is 0.232–0.283 A here;
  - short trip: 33.5–43.7 mV, which is 0.33–0.44 A here;
  - overload wait: 1.55–6.18 s (P36; 1.7–4.8 s without the hot-leak allowance, P9). The timer bank is the core's.
- **Enable and input.** INP comes from the XIAO (D3) instead of DONE. EN/UVLO comes from a divider on the input (about 13 V) instead of SYS_PWR_EN. Toggling INP resets the latch (SLUSEE5E section 8.3.3.2).
- **The load.** An external resistor from the output to a low-side switch (Q_HSL, a sixth HYG015 driven by a UCC27517 with 10 Ω, so the step is about 0.1 µs). The switch gives the short trip a clean current step to time from. The driver runs from the chopper's VCHOP supply, which a diode-OR feeds from either the hot-swap input or the actuator bus.

**Measurements and predictions** (full procedures in `PROCEDURES.md`):
- the short-trip and overload thresholds in mV, read with a DMM on two test pads at the shunt's Kelvin pads (the core's INA237 tap on these lines is the same part as INA A and B, so a third INA237 would prove nothing new);
- the overload wait;
- the short-trip delay, from the current step to the gate falling;
- the gate-common and gate waveforms at turn-off (TPS48111 PD through 3 x 120 Ω into three HYG015 gates), against `tps48111.py` with the HYG015 model at this current;
- the BST charge after turn-on with three gates;
- FLT_I timing.

**Risks retired.**
- The DGX footprint and its pin map. A pin error there is a core respin.
- The TOLL land and JLC rotation (270°, `pdn/rotation_offsets.csv`), on three parts.
- The P58 filter topology: does it shift the overload threshold by the predicted +1.6 %, and leave the short-trip level of a clean step where SLUSEE5E equation 11 puts it?
- The timer bank.
- The trip and wait values the overload rating (D79, P51) is built on.

**Not retired here.**
- The turn-off overshoot and the drain-side pin slew. Both need tens of amps through the core's own loop; that is core bring-up step 7 at 20 A.
- See "What the test board cannot settle".

**Extended types:** TPS48111, HYG015, 47 µF 1210. All three are on the core.

### R. Actuator bus: regeneration, over-voltage trip, brake-chopper replica

**What it is.**
- A supply input (bench supply or M18 pair), through an MBRB30150CT (the core's D2PAK diode), to an actuator bus with a hand-fitted 100 V electrolytic. The supply can push power in but never absorb it.
- Two actuator ports, XT30(2+2) male (the breakout's part, C19268030), each through its own 0.2 mΩ ASR shunt read by INA A or INA B. The owner fits the two plugs (8 joints), as on the core (D110). A through-hole plug cannot go in the wrong way round, so JLC fitting it would prove nothing; the board still checks which signal hole is CAN_H, an open item on the breakout's footprint.
- As the clamp, a copy of the core's rev B `CHOPPER` (P59, `pdn/CHANGES.md` "Rev B") with the core's parts and values:
  - U_CHOP_COMP LM2903B from VCHOP. Half 1 takes the **relative trigger**, half 2 the **backup level**; their open outputs are wired together;
  - the relative trigger: the matched PNP pairs Q_BK and Q_BKC (DMMT5401), the sink Q_BK_SINK, the R_BK network, the 22 Ω and 100 nF input filters and the 1N4148W blocking diodes. It fires 0.66–0.96 V above the pack and releases at least 0.27 V above it over −40 to 85 °C (revb REPORT section 2);
  - the backup level: R_CB_T1 100 kΩ plus R_CB_T2 12 kΩ over R_CB_B 4.7 kΩ against REF_CHOP, an LM4040A fed from VCHOP through 10 kΩ. R_CB_T1 and R_CB_B are 0.1 % thin film (P60). It trips at 59.80–64.43 V on the core's stability basis, 62.1 V nominal;
  - the hysteresis leg on the backup is three Basic 2 MΩ (6.0 MΩ; the core's 5.1 + 1 MΩ is 6.1 MΩ): hysteresis +1.7 %, nothing else changes;
  - the BCP56 and 15 V Zener supply follower;
  - the UCC27517 driver and Q_CHOP HYG015 with its 20 Ω gate resistor;
  - the 10 Ω + 1 nF snubber and the MBRB30150CT freewheel diode;
  - the core's LED level shift (a 2N7002), without the LED: the XIAO reads the drive state on D6.
- The trigger's pack input is the supply side of the diode (VSUP, the core's VBAT_RAW); its bus input is the actuator bus (the core's VBUS_MOTOR). A second supply on T_DUMP_P therefore sets the difference the trigger reads, and section S1 measures it with a DMM across the two terminals.
- The dump resistor (10 Ω, 100 W) is off board on two terminals.
- **Every value is the core's**, so the board's thresholds are the core's and section S1 measures them directly. Rev A's copy needed changed values (1 % dividers, a retuned trim and ratio resistor) and measured divider ratios; rev B's stages are copied with the core's own parts, including the 0.1 % thin-film backup divider and weak-pack legs that P60 brought back, so the copy is exact. (The hot-swap's trip resistors are the exception, section H.) With 40 V on T_VSUP the trigger holds the bus under about 41 V whatever the firmware does. With nothing on T_VSUP it fires at any bus above about 1 V, as the core's does with the pack absent (`PROCEDURES.md`, safety).

**R1. Regeneration fraction (deciding unknown; scenarios REPORT.md sections 7, 10 and 11.4; BRINGUP-pdn S1).**
- **Set-up.** One actuator drives a second one through a shaft coupling, both on this bus. INA A and INA B log each actuator's battery-side power at about 1 kHz. CAN logs each one's speed and torque.
- **Result.** The braking actuator's returned power against its own τ·ω gives f directly. It is compared with `sim/scenarios/motor.py`'s `bus_power` at the regen_max and loss_max ends.
- **Why not S1 as first written.** Measuring the braking motor's own current does not lean on the 75 W model figure that S1's bleeder method needs.
- **Which motors.** Run it on the RS06 pair (Tinfox) and on an RS04 pair: the heavy robots' brake depends on the RS04 (REPORT.md section 7: "The RS04 ... will return a larger share"). The owner holds both.
- **What it decides.** Whether the heavy robots need a different brake (about 0.37 Ω and 160 A at f near 1) or keep the present one (f near 0.29).

**R2. The actuators' over-voltage trip (deciding unknown; scenarios REPORT.md sections 5.4 and 11.3c).**
- One idle actuator sits on the bus. The dump resistor is unplugged, so the chopper switches nothing. A bench supply on T_DUMP_P (the bus terminal) is raised slowly.
- INA A's bus voltage (checked against a 0.05 % DMM) is logged against the actuator's own `VBUS` report and its fault bit 3.
- The test answers the design question directly: does an actuator trip at or below 60.11 V, the highest rail peak the core's rev B brake lets through with a full 14S pack (trigger 59.46–59.76 V at 58.8 V, plus overshoot; 59.97 V with nominal parts; revb REPORT section 2)? The default test stops at 60.0 V, the bench supply's limit.
- **Optional, at the owner's risk, with one actuator the owner is willing to lose.** The actuators' absolute maximum voltage is not published, and an RS06 or RS04 costs far more than the board. To find a trip above the band, the supply is raised past 60 V, toward the core's backup brake level (59.80–64.43 V) and over-voltage cutoff (61.30–66.12 V, revb REPORT sections 1 and 2). A 0–60 V supply reaches only 60 V; two supplies in series go higher. The bus then has no clamp, so the owner's hand on the supply is the limit.
- **What it decides.** 14S support (option a, b or c of section 11.3).

**R3. Brake chopper, rev B copy (core `CHOPPER`; BRINGUP-pdn step 4).**
- **Measurements.** The UCC27517 drive and the HYG015 turn-off with the snubber, at 40 V into the dump resistor; the backup level, from the backup divider's line measured at 40 and 55 V and extrapolated to REF_CHOP, so the bus need not pass 60 V (62.1 V nominal; 61.7–62.5 V over part tolerances at 25 °C, `predict_revb.py`). The relative trigger's thresholds, at three temperatures, are section S1.
- **What is compared.** The edge is compared with `sim/circuits/sim_brake.py` at the loop read from the ring (L = 1 / ((2πf)² x 4.2 nF)). This board's loop is not the core's, so the test checks the model, not the core's copper.
- **Risks retired.**
  - The LM4040A on VCHOP as REF_CHOP, and its SOT-23 pin map, which rev B adds to the core.
  - The DMMT5401 SOT-23-6 pin map and JLC's rotation for it (two parts), which the relative trigger depends on.
  - The comparator network's topology and timing, now with the core's own values.
  - The UCC27517 pin map.
  - JLC fitting the MBRB30150CT D2PAK, which has no EasyEDA model, on two parts.
  - The ASR land with recessed Kelvin pads (`SHUNT_ASR5_KELVIN`), which the core's 60 A path and its INA237 depend on, on two parts. INA A's reading is checked against a DMM's 10 A range.
- **Left out, because they are specific to the core's layout and checked at its bring-up:** L_BRAKE_FEED, R_BRAKE_DAMP, the ten-capacitor brake bank, the brake fuse and its LED.

**Extended types:** ASR-M-5-0.2F, MBRB30150CT, LM2903B, UCC27517, LM4040A, DMMT5401, BCP56-16, 1SMA4744A. All are on the core or breakout6 (the last two are marked Preferred on the core, P54; the catalogue no longer shows the flag, so they are counted as charged). The ADR02 has left the board with rev A's copy.

### S. Rev B sense stages at three temperatures (test 2; P59)

**Why.** Rev B (P59) replaces three ratio thresholds that needed 0.1 % resistors and the ADR02 with transistor stages that sense a small voltage difference directly. Their windows rest on `sim/circuits/revb/revb.py`: closed forms beside ngspice with the makers' models, over −40 to 85 °C. No measurement backs the temperature behaviour: the matched pair's drift, the VBE coefficients and the gain table. A core respin costs about $800; these stages cost a few dollars here.

**What it is.** Faithful copies of the three stages, with the core's parts and values (`testbed/predict_revb.py` checks every value and LCSC number against `pdn/parts.csv` before it predicts anything):
- **Brake relative trigger and backup:** section R's chopper copy. Inputs: VSUP (pack) and the actuator bus. Output: CHOP_N, read through the existing level shift on D6 and on TP_CHOP_N; the trigger node on TP_BK_OUT.
- **Precharge-ready:** Q_PR (MMBT5401) with R_PR_E, R_PR_B, R_PR_C, R_PR_L and C_PR, into U_CMP_B half 1 against REF25. Inputs: the hot-swap section's VIN_HS stands for the pack (VBAT_PROT) and VOUT_HS for the motor rail (VBUS_MOTOR); with the hot-swap off, two supplies set the difference. Output: PR_OK (the core's RUN_B) on D10 and TP_PR_OK.
- **Weak-pack check (P62):** lower pack by the R_MID_T string (203.3k: 100k + 100k + three 10k in parallel) over R_MID_B ‖ R_MID_B2 (50k) with C_MID into U_CMP_MID half 1; upper pack by the op-amp level shifter: U_TOP (LM358B) holds Q_TOP's (LBSS84) source at the middle input through R_TOP_IN, so (VIN_HS − MID)/R_TOP_E (70k string) flows into R_TOP_L (13.7k) and C_TOP, into half 2; open outputs wired as MID_OK (on the core half 2 pulls FAULT_N). The op amp's supply is the core's: Q_TOPN on D_TOP (33 V) fed by R_TOP_BIAS through Q_TOPS, whose driver Q_TOPG is held on by 5 V here. The middle-wire presence divider R_PRS_T/R_PRS_B drives Q_LWEAK half 1 onto PRS_OUT (pulled up to 3.3 V, TP_PRS_OUT); half 2, gated by MODE14 on the core, is unused. Inputs: VIN_HS (the pack's top) and a new middle input, J_MID, through R_MW, a 1 kΩ that stands for the one inside the battery adapter (revb.py `RMW`). Output: MID_OK on D1 and TP_MID_OK.
- REF25 is the core's arrangement: a REF3425 (U_REF) on 5 V with 100 nF at its input and output, here the XIAO's USB 5 V instead of +5V_PRI. U_CMP_B and U_CMP_MID run from the same 5 V. The open outputs are pulled up to the XIAO's 3.3 V through 10 kΩ.
- U_CMP_B's half 2 (the core's DONE latch) is not part of the test: its inputs are tied off so its output stays off.
- Test pads on every threshold node (PR_SNS, MID_SNS, TOP_SNS, REF25, BK_OUT, REF_CHOP) and output, with a ground pad by each group.

**What it does to the other tests.** The ready and weak stages draw at most about 3 mA from VIN_HS (the op amp and its zener feed, and the sense leg with an open middle wire at 60 V), upstream of the hot-swap shunt, so the H2 and H3 thresholds are unaffected; R_PR_B adds under 0.3 mA to VOUT_HS. Every input survives the 60 V these tests use: the transistors are 150 V parts, the comparator inputs see at most 10.8 V (rated 38 V, SLCS005AH 5.1), the op amp's inputs take 40 V whatever its supply (ZHCSIT6AA 6.1) and its supply is clamped at 34.15 V. With J_MID open and 60 V on VIN_HS, each 10k of R_TOP_E dissipates about 5 mW.

**Measurements and predictions.** Each threshold at room temperature, at about 85 °C under hot air, and at about −20 °C under freeze spray, with the predictions written before measurement (`PROCEDURES.md` section S; `testbed/predict_revb.py`; `testbed/predictions/revb-bench.json`). The hot air heats the comparators and references too, as the core's own heat does in use.

**Risks retired.**
- The temperature claims of P59 and P62 on real parts: the matched pair's cancelling of VBE drift (brake), Q_PR's VBE coefficient (ready, the largest predicted shift, about −0.18 V at 85 °C), and the weak-pack bands of P62 (about ±0.1 V a pack), which rest on the REF3425, the TNPW resistors and the op amp's offset.
- The middle-wire presence level (P62), which rests on our temperature widening of the BSS84 and 2N7002DW thresholds.
- Whether the ready level follows ngspice or the closed form, which differ by about 0.18 V at nominal parts.
- The pin maps and JLC fit of the DMMT5401 (SOT-23-6), the LM4040A, the REF3425 (SOT-23-6), the LM358B, the LBSS84 and the MMBT5401 and MMBT5551 in these roles.

**Not retired here.** −40 °C (freeze spray reaches about −20 °C on a board that warms within seconds), the core's own copper and its gradients between the paired parts, the precharge stage around Q_PCH (test 1, "not now"), and the arm window that times it (P61; "What the test board cannot settle").

**Extended types:** LM2903B (already on the board), LM4040A and DMMT5401 (section R's, shared), and since P62 the REF3425, LM358B, 2N7002DW and the TNPW0603 10k, 13.7k and 100k (all on the core). LBSS84 and BZT52C33 are Preferred; the MMBT5401, MMBT5551 and 2N7002 are Basic.

### L. The core-to-supervisor I2C link over the robot's cable length (test 3; D112)

**Why.** D112 keeps the core-to-supervisor link on I2C over JST GH cables, core to pdn2 to logic, and that harness runs beside motor power. Nothing has yet tested the link's path over its real length beside a running actuator.

**The path in the robot** (read from the boards' files):
- Logic: the supervisor XIAO's SUP_I2C with 2.2 kΩ pull-ups to +3V3_CLEAN (`logic/parts.csv` R_SUP_I2C_SDA_PU, R_SUP_I2C_SCL_PU), out on J_QWIIC_SUP_PDN (GH 4: 1 GND, 2 3V3, 3 SDA, 4 SCL).
- Pdn2: J_PDN_TELEM_QWIIC (GH 4, pin 1 not connected), then the BSS138 level shifters Q_I2C_SDA and Q_I2C_SCL (gate on +3V3_TELEM, source on the 3.3 V side, drain on the 5 V side; pdn2 P23), out on J_LINK_SIG (GH 5: 1 AUX_EN, 2 GND, 3 SDA, 4 SCL, 5 +5V_LINK).
- Core: J_LINK_SIG with 4.7 kΩ pull-ups to +5V_LINK (`pdn/parts.csv` R_PDN_PRI_SDA_PU, R_PDN_PRI_SCL_PU); +5V_LINK comes from +5V_PRI through R_LINK5_1..4 (100 Ω effective). The devices are the INA238 at 0x40 and the TCA9534 at 0x21.
- The link has no series resistors and no TVS parts at either end. It runs at 100 kHz (pdn P13, pdn2 P23).

**What it is.**
- The XIAO's I2C bus with the logic board's 2.2 kΩ pull-ups (section A) is the near end.
- Two BSS138 (Q_LINK_SDA, Q_LINK_SCL), pdn2's part and connection, shift it to the 5 V side, which leaves the board on J_LINK_N.
- J_LINK_F is the far end: 4.7 kΩ pull-ups to +5V_LINK, fed from 5 V through 100 Ω (R_LINK5), as on the core, and an INA237 at 0x40 (U_INA_L) standing for the core's INA238. INA A and B are at 0x41 and 0x44, so the address is free.
- J_LINK_N and J_LINK_F are plated holes in J_LINK_SIG's pinout, side by side. The test cable is soldered pin for pin to both, as the CAN pigtail is to J_CAN; a JLC-fitted GH header would add a type fee and prove nothing the logic board's verified GH header does not.
- **One cable, the whole length, on the 5 V side.** The robot has two cables in series, the GH 4 logic-to-pdn2 run on the 3.3 V side and the GH 5 pdn2-to-core run on the 5 V side. The test puts their combined length on the 5 V side. The 5 V side has the weaker pull-ups (4.7 kΩ against 2.2 kΩ), so the whole capacitance on it is the harder case for rise time and noise. It is the simplest arrangement that puts the real length in the path: one cable, no second shifter board.
- Without the cable, U_INA_L hangs off the shifters alone and the XIAO's bus is unaffected.

**Measurements.** NACK and error counts over 10 minutes at 100 kHz, first idle and then with the cable taped along port A's power lead while the actuator runs and the chopper switches; the far-end rise time; and a variant with the cable's ground wire open at the near end, because the robot's logic-to-pdn2 cable carries no ground (pdn2's J_PDN_TELEM_QWIIC pin 1 is not connected). Procedure, pass criterion and what a failure means: `PROCEDURES.md` section L.

**Risks retired.** Whether D112's link needs a buffer, stiffer pull-ups or a lower speed before the core, pdn2 and logic boards are ordered; whether the logic-to-pdn2 cable needs a ground wire. Also pdn2's BSS138 shifter in use.

**Not retired here.** The robot's own grounding and cable routing, and the 3.3 V-side cable as a separate segment. The cable length is not recorded in the repository; the owner measures it on the harness route.

**Extended types:** INA237 (already on the board) and BSS138 (pdn2's part, C7420339; listed as Extended, so counted as charged). A Basic 2N7002 (already on the board) could replace the BSS138 and save its fee, but its threshold reaches 2.5 V against a 3.3 V gate, so it would be a different shifter from pdn2's and the test would not show the robot's path.

## Candidates dropped

| Candidate | Why dropped |
|---|---|
| Pack step load (M18 resistance, sag and protection trip; was section P) | Dropped on the owner's decision (2026-12-08): "Testing high current pack draws seems potentially damaging to the packs, right? Do you really need that information? Short bursts of 300A draw were demonstrated for the M18 Forge 12.0". The pack's pulse capability and protection are covered by that evidence, which is owner-reported; its source is not yet cited here. The pack resistance needs no dedicated load: the core's own INA237 logs pack voltage and current, and ΔV/ΔI over ordinary motion steps gives it with no extra stress on the packs (`reviews/readiness/BRINGUP-pdn.md` step 7). The ASR land is still proven by section R's two shunts. |
| External Kelvin shunt plug and panel shunt | Its only use was the pack load, which is dropped. |
| LM5146 RGY on its land, fitted as a dummy | The fixed footprint (c900439) matches TI's RGY0020E land pattern pad for pad, and JLC's own footprint for C1850329 overlays it at 270° (`reviews/readiness/REPORT.md`, must-fix 1). The remaining risk is JLC's rotation, which the owner sees in the placement preview at order time. Cost: $7.08 a part plus a type fee, about $17 an order. JLC stock is 392, shared with pdn2. |
| LM5050 ideal diode (Sim 2) | Its prediction rests on TI's own LM5050-1 model run unchanged (`validate_vendor.py`), which is stronger outside truth than ours. The core measures it at bring-up step 4 with the real part and copper. It has no land pattern of its own beyond the TOLL, which this board already carries. |
| PDN2 buck loop (L1) | It needs a full buck: LM5146, two BSC070N10NS5 and the 20-stock L_BUCK, four or more Extended types. A mismatch changes compensation values, not copper. pdn2 bring-up measures it. |
| TPS2490 precharge (Sim 7, never run) | TI's TPS2490 model is not encrypted, so the cheaper retirement is to run Sim 7. A hardware copy needs the core's whole precharge stage. |
| Undervoltage filter (S4) | It is a value on the core's own divider (P57), measured on the core. A copy here would test a capacitor, not the core's circuit. |
| A bleeder-based regeneration measurement (S1 as written) | Replaced by direct per-actuator power measurement (section R1), which needs no model figure. |
| JST GH 3-pin header | It would repeat the logic board's verified leg header. Three plated holes take a GH pigtail instead (section A). Saves one type. |
| XT30(2+2) fitted by JLC | The owner fits them (D110). Saves one type. |
| SMDJ60CA clamps | The test board needs no plug-in clamp: the bench supplies are current-limited, and the actuator bus has the chopper. |
| Precharge stage copy (test 1) | "Not now" (the owner). Sim 7 and revb REPORT section 5 cover its timing with TI's TPS2490 model. |
| Scope trigger on D10, second NTC input on D1 | Their pins now carry PR_OK and MID_OK (section A). The load step triggers the scope from TP_HSL_GATE; no procedure used a second NTC. Saves two fitted parts and two pads. |

## Extended types: what each one retires

JLC charges each Extended type once per order ($2.96 on Economic, `JLC-PRICES.md`), so a type stays only if it retires a main-board risk that a Basic part would not, or is a core part a faithful copy needs. Twenty-two remain:

| Type | Parts | Main-board risk it retires |
|---|---|---|
| TPS48111LQDGXRQ1 | 1 | The core hot-swap's trip levels, delays and gate stages (section H); the DGX footprint and pin map |
| HYG015N10NS1TA | 5 | The TOLL land and JLC's 270° rotation (three hot-swap parts and Q_CHOP); the gate load the TPS48111 drives. Q_HSL shares the type at no fee |
| CL32B476KPJNNWE 47 µF 1210 | 4 | The core's timer bank with its DC-bias loss (overload wait) |
| INA237AIDGSR | 3 | The core's current monitor on the ASR land (INA A, INA B); the link's far-end device (U_INA_L) shares the type at no fee |
| ASR-M-5-0.2F | 2 | The core's 60 A shunt land with recessed Kelvin pads |
| MBRB30150CT | 2 | JLC fitting a D2PAK with no EasyEDA model; the supply diode and the freewheel diode share it |
| LM2903BIDR | 3 | The brake comparator's pin map and behaviour; the ready and weak-pack comparators share the type (section S) |
| LM4040AIM3X-2.5 | 1 | Rev B's REF_CHOP on VCHOP (section R); replaces the ADR02 |
| REF3425IDBVR | 1 | REF25 from 5 V since P62 (section S): its pin map (SOT-23-6) and the 0.05 % and 6 ppm/K the weak-pack bands rest on |
| LM358BIDR | 1 | The upper-pack level shifter of P62 (section S): its loop with Q_TOP and its input range near the middle wire |
| 2N7002DW-7-F | 1 | Q_LWEAK, the middle-wire presence stage of P62 (section S3d) |
| DMMT5401-7-F | 2 | The relative trigger's matched pairs: their pin map, JLC rotation and the drift cancelling P59 rests on (section S1) |
| UCC27517DBVR | 2 | The chopper driver's pin map; the hot-swap load step shares it |
| BCP56-16, 1SMA4744A | 1 each | The chopper supply (VCHOP) holding up while the chopper switches. A Basic SOT-23 follower (MMBT5551, 0.3 W) would overheat at the gate-charge current of sustained chopping, and JLC has no Basic Zener; the chopper must stay powered whenever the bus is live, so an off-board supply is not a substitute |
| TCAN1042HGVDRQ1 | 1 | The supervisor's CAN circuit commanding real RobStride motors; the regeneration test needs their torque and speed on the INA's clock |
| BSS138 (C7420339) | 2 | Pdn2's link level shifter in the link test (section L) |
| RT0603 0.1 % thin film: 100 kΩ (C122538), 4.7 kΩ (C513565) | 1 each | None of their own: they are the core's backup divider (R_CB_T1, R_CB_B), so the R3 threshold stays the core's |
| TNPW0603 0.1 % thin film: 10 kΩ (C844890), 13.7 kΩ (C2075559), 100 kΩ (C844888) | 5, 1, 6 | None of their own: they are the core's weak-pack legs since P62 (R_MID_T string, R_MID_B ‖ R_MID_B2, R_TOP_E string, R_TOP_L, R_TOP_IN), so the S3 thresholds stay the core's. A 1 % Basic part would widen the bench ranges (the lower pack from ±0.04 V to about ±0.25 V at 25 °C) and the copy would no longer test the core's parts |

## Cost: what was removed for the owner's "as cheap as possible" (2026-12-08)

| Removed or changed | What it saved per order (2 assembled boards) | Why nothing tested is lost |
|---|---|---|
| XIAO sockets fitted by JLC (2 x PM2.54-1x7, C54876729) | $2.96 type fee, $7.22 JLC hand-soldering ($3.61 a board), $0.58 parts | The owner solders two header strips (`HAND-FIT.md`); the logic board's socket fit is its own order's check |
| 0.1 % divider resistors (100 kΩ C122538, 10 kΩ C95204) → 1 % Basic | $5.92 for two types, $0.87 parts | Predictions use the measured divider ratios; the trim and ratio resistor are retuned so the clamp stays under 60 V (section R) |
| 5.1 MΩ hysteresis resistor (C13320) → three Basic 2 MΩ | $2.96 if JLC charges it (Preferred status unconfirmed) | Hysteresis 0.26 V either way (+1.7 %) |
| INA H on the hot-swap shunt, with its filter and bypass (5 parts) | $3.68 parts | A DMM on the Kelvin test pads reads the thresholds; INA A and B prove the core's INA237 tap |
| LED_ACT, R_ACT_LED, LED_CHOP, R_CHOP_LEDPU | $0.22 parts and joints | The XIAO reads the chopper state; the bus bleeds through its dividers (procedure: check the bus with a meter) |
| C_3V3, C_5V, C_HS_IN2, C_ACT_HF3 (repeated bypass) | under $0.50 | The XIAO module carries its own 3.3 V and 5 V capacitors; each IC keeps its datasheet bypass |
| JP_OV and R_OV | under $0.05 | The optional over-band test unplugs the dump resistor instead (R2) |
| Board 120 x 90 → 100 x 90 mm; T_BUS merged into T_DUMP_P | about $1.50 (interpolated between the 100 x 64 and 130 x 116 quotes in `JLC-PRICES.md`) | |
| R_HS_BLEED 10 kΩ 1206 → 100 kΩ 0603 | pennies | Also fixes a 0.36 W load on a 0.25 W part at 60 V |
| **Total saved** | **about $30** | |

## Cost change for rev B and tests 2 and 3 (2026-12-09)

Part prices read from JLC's catalogue on 2026-12-09 (`tools/jlc.py`), for 2 assembled boards at JLC's minimum quantities, against the 2026-12-08 parts list read the same day.

| Change | Types | Parts per board | Cost per order |
|---|---|---|---|
| Rev A chopper copy out: the ADR02 (replaced by the LM4040A, below), the ratio divider and its capacitor (R_CR_T, R_CR_T2, R_CR_B, C_CR), the trim R_CB_TRIM, and the ADR02's output network (R_CHOP_REF_ESR, C_CHOP_REFIN) | −1 (ADR02) | −7 | −$2.96 fee, about −$8 parts ($7.73 of it the ADR02) |
| Rev B brake stage and backup in (section R): LM4040A on VCHOP, two DMMT5401, Q_BK_SINK, the R_BK network, filters and diodes, R_CHOP_REF, R_RAW_BLEED | +2 (LM4040A, DMMT5401) | +19 | +$5.92 fee, about +$3 parts |
| Precharge-ready and weak-pack stages (section S): REF25, two LM2903B, the MMBT5401 and MMBT5551 transistors, clamps, the R_MW stand-in, pull-ups | 0 (shares LM2903B and LM4040A) | +28 | about +$2.50 parts |
| Link test (section L): two BSS138, an INA237, pull-ups and feed | +1 (BSS138) | +7 | +$2.96 fee, about +$4 parts |
| Second NTC input out (R_NTC2_PU, C_NTC2); the scope trigger pad out; the main I2C pull-ups changed to 2.2 kΩ (logic values) | 0 | −2 | pennies |
| Weak-pack stage to P62 (section S, 2026-12-09): REF3425 for the LM4040A on REF25, the LM358B level shifter and its switched supply, the TNPW legs, Q_LWEAK with its pull-up and two test pads; the RT0603 24 kΩ, D_TOPB, D_TOPC and R_REF go | +5 (REF3425, LM358B, 2N7002DW, three TNPW values, less RT0603 24 kΩ) | +17 | +$14.80 in fees; parts not re-read (about +$2 a board, the core's P62 estimate) |
| **Net before P62** | **+2 (12 → 14)** | **+45 (101 → 146), 42 → 57 BOM lines** | **about +$8.50: +$5.92 in fees, +$1.98 in parts ($61.77 → $63.75), about +$0.55 in joints** |

The board stays 100 x 90 mm and two layers, so the board price does not change. Hand-fit parts are unchanged ($2.12 a board); the new pads (J_MID, J_LINK_N, J_LINK_F) take wires and a GH cable, not LCSC parts.

## Cost estimate (JLC Economic assembly; 5 boards made, 2 assembled; parts read 2026-12-09)

Board and assembly fees from `JLC-PRICES.md`. Part prices from JLC's catalogue (`tools/jlc.py`), read 2026-12-09, at the quantity JLC buys (its minimum order per line, often 20 for passives).

| Item | Estimate |
|---|---|
| Bare boards: 2 layers, 1 oz, lead-free HASL, 100 x 90 mm, 5 pcs | about $11 (interpolated, not quoted) |
| Assembly setup and stencil (Economic) | $9.79 |
| Extended-type fees: 22 types x $2.96 since P62 (20 if BCP56-16 and 1SMA4744A are free as Preferred; LBSS84 and BZT52C33 are Preferred) | $65.12 ($59.20) |
| Parts for 2 boards: 146 fitted parts, 61 lines a board since P60 and R_HS_ISCP 2.0 kΩ (10 HYG015 $24.02, 6 INA237 $11.03, 2 TPS48111 $6.80, 4 LM4040A $3.49, the rest $18.41; read before the six 0.1 % parts replaced 1 % ones, not re-read) | $63.75 |
| SMT joints (397 SMD pads a board, counted on the layout; 277 before) | about $1.80 |
| **Board order total, before shipping and coupons** | **about $156 since P62 (fees +$14.80, parts about +$4), or $78 per assembled board** |
| Hand-fit parts in the same LCSC cart (2 XT30(2+2), 1 polymer capacitor per board) | $2.12 a board |
| Off-board items (XIAO, headers, fuses, resistors, wire), listed in `PROCEDURES.md` | about $60–90 |

**Levers the owner chooses at order time, not in the total.** Shipping (about $25 by UPS; slower services cost less), coupons, and leaded HASL instead of lead-free (about $1.30 less; JLC's form lists both).

## What the test board cannot settle

- The core's TOLL solder joints on POFV via fields with the windowed stencil. This board's pads have no vias.
- The core's commutation-loop inductances, the main-switch overshoot at the trip, and the drain-side pin slew (P56, P58). These need the core's copper and tens of amps: core bring-up step 7.
- Copper heating of the main boards (post.py results), the INA237-to-tab mapping (T2), and the brake pulse heat (T4).
- The switch-on current with the robot connected (S2) and the robot jump current (S5).
- The pack resistance. It moves to the core's bring-up and normal running (`BRINGUP-pdn.md` step 7): ΔV/ΔI from the core INA237's logs over ordinary motion steps. Until those logs show it, the jump limit of D113 (12 cm, set at the worn 60 mΩ end) stays.
- The STM32C5 limb modules' CAN through pogo contacts. This board uses an ESP32 module on edge pins.
- The arm window (P61): the 555-form timer in which `Q_ARM` discharges `C_WIN` through `R_CW_DIS` to 0.385 of the 5 V rail, 1.95–3.60 s over every corner. This board carries neither the window nor the precharge stage it times, so it is a core bring-up item: `reviews/readiness/BRINGUP-pdn.md` step 3, the optional failed-precharge check, times it.
