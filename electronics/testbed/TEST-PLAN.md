# Test board ("testbed"): plan

The test board is ordered and measured before the four main boards (motor core `pdn`, `pdn2`, `logic`, `pdn/breakout6`). A main-board respin costs about $800 and weeks. The test board earns its place only through measurements that do one of two things:

1. settle an unknown the simulations could not settle, because a measurement is the strongest outside truth (`sim/scenarios/REPORT.md` section 2);
2. prove a risky circuit, footprint or assembly step of a main board on cheap copper, so a fault appears on a $20 board instead of an $800 one.

Every section below names the decision or main-board risk it retires. A candidate that retires nothing was dropped.

## Board at a glance

- **One design**, two copper layers, 1 oz, lead-free HASL, 1.6 mm, about 120 x 100 mm. JLC makes 5 and assembles 2 (its minimums). Only one working board is needed; the second is a spare.
- **Why two layers.** No section needs the main boards' stack-up for its purpose:
  - the hot-swap section runs at a scaled current of under 1 A;
  - the 250 A pack path is pulsed (1 s at most) and its posts sit beside the transistor and shunt;
  - the CAN and I2C runs are short.
- **What two layers give up.** The core's TOLL tabs sit on about 50 filled, capped vias (POFV) with a windowed stencil. The test board does not reproduce that: its TOLL pads have no vias in the pad. The test board proves the land pattern and JLC's placement and rotation, not the core's via-in-pad solder joint.
- **One microcontroller.** A XIAO ESP32 sits on the logic board's socket rows. The ESP32-C6 suits classic CAN at 1 Mbps; the ESP32-C5, the robot's supervisor module, also does CAN FD. Its USB is the log link to a laptop.
- **Common ground.** All sections share one ground. Each power input has its own terminal, and the owner fuses it off the board.

## Sections kept

### A. Measurement and control

**What it is.**
- The XIAO, on the logic board's socket part (C54876729, JLC fitted, `logic/parts.csv` J_SOCKET_*).
- Four INA237 monitors, one type: H on the hot-swap shunt, A and B on the two actuator branches, P on the pack shunt.
  - Each reads its shunt and a bus voltage at 50 to 540 µs per conversion (SBOSA20A, table 7.5).
  - Polling all four gives about 1 kHz. Polling one device alone gives up to about 5 kHz.
- TCAN1042HGV on the XIAO's D9 (TXD) and D8 (RXD), wired as the logic board's supervisor transceiver (`logic/parts.csv` U_SUP_CANFD_PHY), with a 120 Ω terminator.
- The CAN bus reaches two places:
  - pins 3 (CAN_L) and 4 (CAN_H) of both actuator ports, so a stock 4-wire XT30(2+2) lead commands an RS02 or RS06;
  - a vertical JST GH 3-pin header with the logic board's leg-header pinout (1 CAN_H, 2 open, 3 CAN_L; `logic/parts.csv` J_CAN_BUS_1). The robot's own leg harness plugs in there, for example to reach RS03 and RS04 CAN on GH1.25 (ACTUATORS.md section 7).
- Two NTC thermistor inputs on the XIAO's A0 and A1, for transistor tabs, resistor bodies and pack cases.
- A scope trigger output on D10.
- Plated test points with a ground point beside each.

**What it retires.**
- It is the instrument for sections H, R and P.
- It also proves, before the logic board is ordered, that the supervisor's CAN circuit (XIAO ESP32 D8/D9, TCAN1042, STB grounded) commands real RobStride motors with the robot's harness and termination (D74, D80).

**Extended types:** INA237, TCAN1042HGV, GH 3-pin vertical and the XIAO socket. All four are already on the core or logic board.

### H. Hot-swap unit test (core `HOTSWAP` subsystem, scaled)

**Why it is the strongest candidate.** TI's TPS48111-Q1 model is encrypted. Our behavioural model (`sim/circuits/tps48111.py`, REPORT.md section 3) rests on datasheet numbers only: no waveform validates its delays or its PU and PD stages (REPORT.md section 9). The trip levels, the overload wait and the turn-off of the 60 A main path all rest on it.

**What it is.** A pin-for-pin copy of the core's `HOTSWAP` netlist:
- U_HOTSWAP on the core's own `VSSOP-19_DGX0019A` footprint;
- three HYG015N10NS1TA, each with its own 120 Ω gate resistor (P56);
- R_HS_SET 100 Ω, R_HS_ISCP 2.2 kΩ, R_HS_IWRN 47 kΩ;
- the four 47 µF timer capacitors with the 39 kΩ reset resistor (P36);
- C_HS_BST and C_HS_BST2;
- the P58 slew filter: R_HS_VS with C_HS_VIN, and R_HS_KP/C_HS_KP and R_HS_KN/C_HS_KN on the Kelvin lines;
- the INA237 taps on the raw Kelvin lines through 10 Ω, 10 Ω and 100 nF, as the core has them.

**What changes, and why.**
- **The shunt.** It is a 0.1 Ω 1 % 1206, a Basic part (C25334), instead of the 0.2 mΩ ASR. Every threshold of the TPS48111 is a sense voltage (SLUSEE5E equations 6 and 11), so the controller sees exactly the core's millivolts at 1/500 of the current. A 0–60 V, 3 A bench supply can then trip it. The core's bands scale as follows (P58: 113–145 A overload, 181–250 A short):
  - overload: 22.6–29.0 mV, which is 0.226–0.290 A here;
  - short trip: 36.2–50.0 mV, which is 0.362–0.500 A here;
  - overload wait: 1.55–6.18 s (P36; 1.7–4.8 s without the hot-leak allowance, P9).
- **Enable and input.** INP comes from the XIAO (D3) instead of DONE. EN/UVLO comes from a divider on the input (about 13 V) instead of SYS_PWR_EN. Toggling INP resets the latch (SLUSEE5E section 8.3.3.2).
- **The load.** An external resistor from the output to the section-P load switch (or to ground), pulsed by the firmware.

**Measurements and predictions** (full procedures in `PROCEDURES.md`):
- the short-trip and overload thresholds in mV, read by INA H on the same Kelvin points;
- the overload wait;
- the short-trip delay, from the current step to the gate falling;
- the gate-common and gate waveforms at turn-off (TPS48111 PD through 3 x 120 Ω into three HYG015 gates), against `tps48111.py` with the HYG015 model at this current;
- the BST charge after turn-on with three gates;
- FLT_I timing.

**Risks retired.**
- The DGX footprint and its pin map. A pin error there is a core respin.
- The TOLL land and JLC rotation (270°, `pdn/rotation_offsets.csv`), on three parts.
- The P58 filter topology: does it shift the thresholds by the predicted +1.6 % (overload) and to 181–250 A (short)?
- The timer bank.
- The trip and wait values the overload rating (D79, P51) is built on.

**Not retired here.**
- The turn-off overshoot and the drain-side pin slew. Both need tens of amps through the core's own loop; that is core bring-up step 7 at 20 A.
- See "What the test board cannot settle".

**Extended types:** TPS48111, HYG015, 47 µF 1210. All three are on the core.

### R. Actuator bus: regeneration, over-voltage trip, brake-chopper replica

**What it is.**
- A supply input (bench supply or M18 pair), through an MBRB30150CT (the core's D2PAK diode), to an actuator bus with a hand-fitted 100 V electrolytic. The supply can push power in but never absorb it.
- Two actuator ports, XT30(2+2) male (the breakout's part, JLC fitted), each through its own 0.2 mΩ ASR shunt read by INA A or INA B.
- As the clamp, a copy of the core's `CHOPPER` comparator and drive:
  - U_CHOP_COMP LM2903B, with the 0.1 % dividers, hysteresis resistors and filter capacitors at the core's values;
  - the ADR02 reference;
  - the BCP56 and 15 V zener supply follower;
  - the UCC27517 driver and Q_CHOP HYG015 with its 20 Ω gate resistor;
  - the 10 Ω + 1 nF snubber and the MBRB30150CT freewheel diode;
  - LED_CHOP, with its drive state also read by the XIAO (D6).
- The comparator's "battery" input is the supply side of the diode. The rail input is the actuator bus. That is the core's topology: an ideal diode with ratio and fixed-level brake comparators.
- The dump resistor (10 Ω, 100 W) is off board on two terminals.
- **Why the copy is faithful.** Its fixed level is the core's 59.16–59.92 V (P54). That keeps the bus below the actuators' 60 V trip whatever the firmware does.

**R1. Regeneration fraction (deciding unknown; scenarios REPORT.md sections 7, 10 and 11.4; BRINGUP-pdn S1).**
- **Set-up.** One actuator drives a second one through a shaft coupling, both on this bus. INA A and INA B log each actuator's battery-side power at about 1 kHz. CAN logs each one's speed and torque.
- **Result.** The braking actuator's returned power against its own τ·ω gives f directly. It is compared with `sim/scenarios/motor.py`'s `bus_power` at the regen_max and loss_max ends.
- **Why not S1 as first written.** Measuring the braking motor's own current does not lean on the 75 W model figure that S1's bleeder method needs.
- **Which motors.** Run it on the RS06 pair (Tinfox) and on an RS04 pair: the heavy robots' brake depends on the RS04 (REPORT.md section 7: "The RS04 ... will return a larger share"). The owner holds both.
- **What it decides.** Whether the heavy robots need a different brake (about 0.37 Ω and 160 A at f near 1) or keep the present one (f near 0.29).

**R2. The actuators' over-voltage trip (deciding unknown; scenarios REPORT.md sections 5.4 and 11.3c).**
- One idle actuator sits on the bus. A bench supply is raised slowly, directly onto the bus terminal.
- INA A's bus voltage (checked against a 0.05 % DMM) is logged against the actuator's own `VBUS` report and its fault bit 3.
- With the clamp at the core's level, the test answers the design question directly: does an actuator trip inside the brake's 59.16–59.92 V band?
- Bridging one solder jumper (JP_OV) puts 330 kΩ across the lower leg of the fixed-level divider. That moves the clamp to about 61.1 V, inside the core's own cutoff band of 60.18–61.85 V (P3), so the trip itself can be found. A 0–60 V supply reaches only 60 V. Two supplies in series can go higher, and the clamp still holds the bus.
- **What it decides.** 14S support (option a, b or c of section 11.3).

**R3. Brake-chopper replica (core `CHOPPER`; BRINGUP-pdn step 4).**
- **Measurements.** The ratio trip (predicted at 1.018 x supply), the fixed level (59.16–59.92 V), the 0.26 V hysteresis, the UCC27517 drive and the HYG015 turn-off with the snubber, at 40 V into the dump resistor.
- **What is compared.** The edge is compared with `sim/circuits/sim_brake.py` at the loop read from the ring (L = 1 / ((2πf)² x 4.2 nF)). This board's loop is not the core's, so the test checks the model, not the core's copper.
- **Risks retired.**
  - The ADR02 pinout. The readiness review listed it as "written from memory". Our copy of ADI's data sheet (ADR01/ADR02/ADR03/ADR06 Rev. R, figure 2: 2 VIN, 3 TEMP, 4 GND, 5 TRIM, 6 VOUT, NIC 1/7/8) now matches `reviews/readiness/pins/ADR02ARZ-REEL7.csv`; the board confirms it in hardware.
  - The comparator network values.
  - The UCC27517 pin map.
  - JLC fitting the MBRB30150CT D2PAK, which has no EasyEDA model, on three parts.
- **Left out, because they are specific to the core's layout and checked at its bring-up:** L_BRAKE_FEED, R_BRAKE_DAMP, the ten-capacitor brake bank, the brake fuse and its LED.

**Extended types:** XT30(2+2), ASR-M-5-0.2F, MBRB30150CT, LM2903B, UCC27517, ADR02, the 100 kΩ and 10 kΩ 0.1 % resistors. All are on the core or breakout6. The 5.1 MΩ (C13320), BCP56-16 and 1SMA4744A are Preferred parts on the core (P54), with Preferred status unconfirmed.

### P. Pack step load (M18 resistance, sag and protection trip)

**What it is.**
- M5 brass posts (the core's `LINK_M5_STANDOFF` land) for PACK+ and LOAD and two for PACK−.
- A low-side HYG015 (Q_LOAD), from LOAD through the 0.2 mΩ ASR shunt (INA P) to PACK−.
- A UCC27517 with a 1 kΩ gate resistor. That gives about 8 µs edges, so 0.5 µH of pack-lead inductance adds about 16 V at 250 A.
- An MBRB30150CT freewheel diode across the external resistor bank.
- A hand-fitted 100 V electrolytic and two 100 nF capacitors on PACK+.
- A PACK_SENSE terminal for a sense wire to the pack terminal, which INA P's bus input reads.
- **A hardware limit on the on-time, independent of the firmware.** The driver input is AC-coupled from the XIAO (D2) through 4.7 µF into 100 kΩ, so a stuck-high pin turns the load off after 0.4–0.6 s. A solder jumper (JP_HOLD) bridges the coupling capacitor for the owner's 10 s steps at 60 A or less.

**What it measures.**
- Pack resistance from current steps of 20, 40, 60, 100 and 150 A, logged at up to 5 kHz (BATTERIES.md "Measure this" tests 5 and 6).
- The sag waveform.
- Whether and when the pack's own protection turns off.

**What it decides.**
- The 15–60 mΩ range behind the jump limit (D113: 12 cm holds 142 A at the worn 60 mΩ, hot end).
- The undervoltage filter's ride-through (P57, `uv_filter.py`).
- Whether the pack or the board limits a full-height jump: option A or B of scenarios REPORT.md section 11.1.

**Risks retired.**
- The ASR land with Kelvin pads (`SHUNT_ASR5_KELVIN`), which the core's 60 A path and its INA237 depend on. Here INA P's reading is checked against a DMM's 10 A range.
- The TOLL at real current.

**The 250 A pack-limit test.**
- The board side costs nothing extra:
  - the copper is sized for 1 s pulses at 250 A, with the posts within one part-length of Q_LOAD and the shunt;
  - the HYG015 is rated for 1200 A pulses;
  - the ASR is 0.2 mΩ, which is 50 mV at 250 A, inside INA P's ±163.84 mV range.
- Off the board it needs:
  - a resistor bank of about 0.12 Ω (eight 1 Ω 100 W aluminium resistors in parallel);
  - a 300 A fuse;
  - 4 AWG leads;
  - an M18 adapter and contacts rated for it. BATTERIES.md requires test 10 (adapter and contacts) before test 6, and the adapter, not the board, is the limit.
- It is kept as an option, on the order of the owner.

**Extended types:** HYG015, UCC27517, MBRB30150CT, ASR, INA237. All are shared with sections H and R; this section adds no type.

## Candidates dropped

| Candidate | Why dropped |
|---|---|
| External Kelvin shunt plug and panel shunt | The on-board 0.2 mΩ ASR covers 250 A (50 mV) and also proves the core's shunt land. A panel shunt would add an off-board part and a connector and prove nothing on a main board. |
| LM5146 RGY on its land, fitted as a dummy | The fixed footprint (c900439) matches TI's RGY0020E land pattern pad for pad, and JLC's own footprint for C1850329 overlays it at 270° (`reviews/readiness/REPORT.md`, must-fix 1). The remaining risk is JLC's rotation, which the owner sees in the placement preview at order time. Cost: $7.08 a part plus a type fee, about $17 an order. JLC stock is 392, shared with pdn2. |
| LM5050 ideal diode (Sim 2) | Its prediction rests on TI's own LM5050-1 model run unchanged (`validate_vendor.py`), which is stronger outside truth than ours. The core measures it at bring-up step 4 with the real part and copper. It has no land pattern of its own beyond the TOLL, which this board already carries. |
| PDN2 buck loop (L1) | It needs a full buck: LM5146, two BSC070N10NS5 and the 20-stock L_BUCK, four or more Extended types. A mismatch changes compensation values, not copper. pdn2 bring-up measures it. |
| TPS2490 precharge (Sim 7, never run) | TI's TPS2490 model is not encrypted, so the cheaper retirement is to run Sim 7. A hardware copy needs the core's whole precharge stage. |
| Undervoltage filter (S4) | It is a value on the core's own divider (P57), measured on the core. A copy here would test a capacitor, not the core's circuit. |
| A bleeder-based regeneration measurement (S1 as written) | Replaced by direct per-actuator power measurement (section R1), which needs no model figure. |
| SMDJ60CA clamps | The test board needs no plug-in clamp. Its pack path has slow edges and a bulk capacitor, and the actuator bus has the chopper. |

## Cost estimate (JLC Economic PCBA; 5 boards made, 2 assembled, read 2026-12-08)

Board and assembly fees are from `JLC-PRICES.md`; part prices are JLC catalogue prices read 2026-12-08 (`tools/jlc.py`). The figures are refined from the routed board and its BOM in `COST.md`.

| Item | Estimate |
|---|---|
| Bare boards, 2 layers 1 oz HASL, about 120 x 100 mm, 5 pcs | $12 |
| Assembly setup and stencil (Economic) | $9.79 |
| Extended-type fees: 15 types x $2.96 (plus up to 3 Preferred types, $8.88, if JLC charges them) | $44.40 (up to $53.28) |
| Parts for 2 boards (5 HYG015, 4 INA237, 1 TPS48111, 1 ADR02 per board and the rest) | about $70 |
| Joints and THT hand-soldering (sockets, XT30) | about $8 |
| Shipping | about $25 |
| **Order total** | **about $170, or $85 per assembled board** |
| Off-board items (XIAO, posts, fuses, resistors, wire), see `OFF-BOARD.md` | about $60–100 without the 250 A option |

## What the test board cannot settle

- The core's TOLL solder joints on POFV via fields with the windowed stencil. This board's pads have no vias.
- The core's commutation-loop inductances, the main-switch overshoot at the trip, and the drain-side pin slew (P56, P58). These need the core's copper and tens of amps: core bring-up step 7.
- Copper heating of the main boards (post.py results), the INA237-to-tab mapping (T2), and the brake pulse heat (T4).
- The switch-on current with the robot connected (S2) and the robot jump current (S5). Section P gives the pack side of S5.
- The STM32C5 limb modules' CAN through pogo contacts. This board uses an ESP32 module on edge pins.
