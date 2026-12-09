# Test board ("testbed"): plan

The test board is ordered and measured before the four main boards (motor core `pdn`, `pdn2`, `logic`, `pdn/breakout6`). A main-board respin costs about $800 and weeks. The test board earns its place only through measurements that do one of two things:

1. settle an unknown the simulations could not settle, because a measurement is the strongest outside truth (`sim/scenarios/REPORT.md` section 2);
2. prove a risky circuit, footprint or assembly step of a main board on cheap copper, so a fault appears on a $20 board instead of an $800 one.

Every section below names the decision or main-board risk it retires. A candidate that retires nothing was dropped.

## Board at a glance

- **One design**, two copper layers, 1 oz, HASL, 1.6 mm, green, 100 x 90 mm (under JLC's 100 x 100 price step). JLC makes 5 and assembles 2 (its minimums) with Economic assembly: every JLC part is SMD on the top side, and JLC solders no through-hole part. Only one working board is needed; the second is a spare.
- **Why two layers.** No section needs the main boards' stack-up for its purpose:
  - the hot-swap section runs at a scaled current of under 1 A;
  - the actuator bus is rated 15 A on one port at a time (the XT30(2+2) continuous rating, ACTUATORS.md section 7), on F.Cu pours over an unbroken B.Cu ground. post.py's field solves (`layout/testbed/post-spec-portA.json`, `-portB.json`) give a 51 K peak copper rise (106 °C in the 55.5 °C air ceiling check.py assumes, under the 130 °C laminate limit) with port A at 15 A while the chopper dumps 6.1 A, and 28 K with port B alone. The busiest ground via then carries 3.0 A, at the 0.4 mm via's 3 A guide;
  - the CAN and I2C runs are short.
- **What two layers give up.** The core's TOLL tabs sit on about 50 filled, capped vias (POFV) with a windowed stencil. The test board does not reproduce that: its TOLL pads have no vias in the pad. The test board proves the land pattern and JLC's placement and rotation, not the core's via-in-pad solder joint.
- **One microcontroller.** A XIAO ESP32 sits on two 1x7 2.54 mm headers the owner solders, with the logic board's pin map. The ESP32-C6 suits classic CAN at 1 Mbps; the ESP32-C5, the robot's supervisor module, also does CAN FD. Its USB is the log link to a laptop.
- **Common ground.** All sections share one ground. Each power input has its own terminal, and the owner fuses it off the board.

## Sections kept

### A. Measurement and control

**What it is.**
- The XIAO, on plain plated holes for 2.54 mm headers (`XIAO_Header_2x7`: the logic board's pads without its strap slots). The owner solders the headers (`HAND-FIT.md`).
- Two INA237 monitors, A and B, on the two actuator branches.
  - Each reads its shunt and a bus voltage at 50 to 540 µs per conversion (SBOSA20A, table 7.5).
  - Polling both at 84 µs conversions gives about 2 kHz each.
- TCAN1042HGV on the XIAO's D9 (TXD) and D8 (RXD), wired as the logic board's supervisor transceiver (`logic/parts.csv` U_SUP_CANFD_PHY), with a 120 Ω terminator.
- The CAN bus reaches two places:
  - pins 3 (CAN_L) and 4 (CAN_H) of both actuator ports, so a stock 4-wire XT30(2+2) lead commands an RS02 or RS06;
  - a row of three plated holes, CAN_H, GND, CAN_L, for a GH1.25 pigtail to the RS03 and RS04, whose CAN is on a separate GH1.25 2-pin plug (ACTUATORS.md section 7). A JST GH header here would only repeat the logic board's leg header, whose JLC fit is already verified (`logic/rotation_offsets.csv`), so it is not worth its type fee.
- Two NTC thermistor inputs on the XIAO's A0 and A1, for transistor tabs and resistor bodies.
- A scope trigger output on D10.
- Plated test points with a ground point beside each.

**What it retires.**
- It is the instrument for sections H and R.
- It also proves, before the logic board is ordered, that the supervisor's CAN circuit (XIAO ESP32 D8/D9, TCAN1042, STB grounded) commands real RobStride motors with the robot's harness and termination (D74, D80).

**Extended types:** INA237 and TCAN1042HGV, both on the core or logic board.

### H. Hot-swap unit test (core `HOTSWAP` subsystem, scaled)

**Why it is the strongest candidate.** TI's TPS48111-Q1 model is encrypted. Our behavioural model (`sim/circuits/tps48111.py`, REPORT.md section 3) rests on datasheet numbers only: no waveform validates its delays or its PU and PD stages (REPORT.md section 9). The trip levels, the overload wait and the turn-off of the 60 A main path all rest on it.

**What it is.** A pin-for-pin copy of the core's `HOTSWAP` netlist:
- U_HOTSWAP on the core's own `VSSOP-19_DGX0019A` footprint;
- three HYG015N10NS1TA, each with its own 120 Ω gate resistor (P56);
- R_HS_SET 100 Ω, R_HS_ISCP 2.2 kΩ, R_HS_IWRN 47 kΩ;
- the four 47 µF timer capacitors with the 39 kΩ reset resistor (P36);
- C_HS_BST and C_HS_BST2;
- the P58 slew filter: R_HS_VS with C_HS_VIN, and R_HS_KP/C_HS_KP and R_HS_KN/C_HS_KN on the Kelvin lines;

**What changes, and why.**
- **The shunt.** It is a 0.1 Ω 1 % 1206, a Basic part (C25334), instead of the 0.2 mΩ ASR. Every threshold of the TPS48111 is a sense voltage (SLUSEE5E equations 6 and 11), so the controller sees exactly the core's millivolts at 1/500 of the current. A 0–60 V, 3 A bench supply can then trip it. The core's bands scale as follows (P58: 113–145 A overload, 181–250 A short):
  - overload: 22.6–29.0 mV, which is 0.226–0.290 A here;
  - short trip: 36.2–50.0 mV, which is 0.362–0.500 A here;
  - overload wait: 1.55–6.18 s (P36; 1.7–4.8 s without the hot-leak allowance, P9).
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
- Two actuator ports, XT30(2+2) male (the breakout's part, C19268030), each through its own 0.2 mΩ ASR shunt read by INA A or INA B. The owner fits the two plugs (8 joints), as on the core (D110). A through-hole plug cannot go in the wrong way round, so JLC fitting it would prove nothing; the board still checks which signal hole is CAN_H, an open item on the breakout's footprint.
- As the clamp, a copy of the core's `CHOPPER` comparator and drive:
  - U_CHOP_COMP LM2903B, with the dividers, hysteresis and filter capacitors in the core's topology. Three values differ, to use Basic parts: the dividers are 1 % (core 0.1 %), the trim under the fixed-level divider is 330 Ω (core 100 Ω) and the ratio divider's middle resistor is 3.9 kΩ (core 6.8 kΩ); the hysteresis leg is three 2 MΩ (6.0 MΩ, core 5.1 + 1 MΩ);
  - the ADR02 reference;
  - the BCP56 and 15 V zener supply follower;
  - the UCC27517 driver and Q_CHOP HYG015 with its 20 Ω gate resistor;
  - the 10 Ω + 1 nF snubber and the MBRB30150CT freewheel diode;
  - the core's LED level shift (a 2N7002), without the LED: the XIAO reads the drive state on D6.
- The comparator's "battery" input is the supply side of the diode. The rail input is the actuator bus. That is the core's topology: an ideal diode with ratio and fixed-level brake comparators.
- The dump resistor (10 Ω, 100 W) is off board on two terminals.
- **Why the levels differ from the core's, and what that loses.** With the core's values and 1 % dividers the fixed level could reach about 60.9 V, past the actuators' 60 V trip. The 330 Ω trim lowers it to 58.2 V nominal, 56.9–59.7 V worst case (1 % dividers, ADR02 ±0.1 %, LM2903B offset, 0.26 V hysteresis), so the clamp still keeps the bus under 60 V whatever the firmware does. The ratio divider is retuned with it: the ratio trip is 1.023 x the supply (core 1.018); the extra 0.5 % covers the 1 % dividers, so that the replica does not dump at idle. Nothing tested is lost. The board tests the core's topology, pin maps and parts, and its predictions use the divider ratios measured on the board (`PROCEDURES.md`, R3), not the nominal values. The core's 0.1 % values are datasheet arithmetic (P54), which a measurement on 1 % parts could not confirm anyway.

**R1. Regeneration fraction (deciding unknown; scenarios REPORT.md sections 7, 10 and 11.4; BRINGUP-pdn S1).**
- **Set-up.** One actuator drives a second one through a shaft coupling, both on this bus. INA A and INA B log each actuator's battery-side power at about 1 kHz. CAN logs each one's speed and torque.
- **Result.** The braking actuator's returned power against its own τ·ω gives f directly. It is compared with `sim/scenarios/motor.py`'s `bus_power` at the regen_max and loss_max ends.
- **Why not S1 as first written.** Measuring the braking motor's own current does not lean on the 75 W model figure that S1's bleeder method needs.
- **Which motors.** Run it on the RS06 pair (Tinfox) and on an RS04 pair: the heavy robots' brake depends on the RS04 (REPORT.md section 7: "The RS04 ... will return a larger share"). The owner holds both.
- **What it decides.** Whether the heavy robots need a different brake (about 0.37 Ω and 160 A at f near 1) or keep the present one (f near 0.29).

**R2. The actuators' over-voltage trip (deciding unknown; scenarios REPORT.md sections 5.4 and 11.3c).**
- One idle actuator sits on the bus. The dump resistor is unplugged, so the chopper switches nothing. A bench supply on T_DUMP_P (the bus terminal) is raised slowly.
- INA A's bus voltage (checked against a 0.05 % DMM) is logged against the actuator's own `VBUS` report and its fault bit 3.
- The test answers the design question directly: does an actuator trip inside the core brake's 59.16–59.92 V band? The default test stops at 59.92 V.
- **Optional, at the owner's risk, with one actuator the owner is willing to lose.** The actuators' absolute maximum voltage is not published, and an RS06 or RS04 costs far more than the board. To find a trip above the band, the supply is raised past 59.92 V, toward the core's own cutoff band of 60.18–61.85 V (P3). A 0–60 V supply reaches only 60 V; two supplies in series go higher. The bus then has no clamp, so the owner's hand on the supply is the limit.
- **What it decides.** 14S support (option a, b or c of section 11.3).

**R3. Brake-chopper replica (core `CHOPPER`; BRINGUP-pdn step 4).**
- **Measurements.** The ratio trip (1.023 x supply nominal), the fixed level (58.2 V nominal), each predicted from the divider ratios measured on the board; the 0.26 V hysteresis; the UCC27517 drive and the HYG015 turn-off with the snubber, at 40 V into the dump resistor.
- **What is compared.** The edge is compared with `sim/circuits/sim_brake.py` at the loop read from the ring (L = 1 / ((2πf)² x 4.2 nF)). This board's loop is not the core's, so the test checks the model, not the core's copper.
- **Risks retired.**
  - The ADR02 pinout. The readiness review listed it as "written from memory". Our copy of ADI's data sheet (ADR01/ADR02/ADR03/ADR06 Rev. R, figure 2: 2 VIN, 3 TEMP, 4 GND, 5 TRIM, 6 VOUT, NIC 1/7/8) now matches `reviews/readiness/pins/ADR02ARZ-REEL7.csv`; the board confirms it in hardware.
  - The comparator network's topology and timing (three values differ from the core's, see above).
  - The UCC27517 pin map.
  - JLC fitting the MBRB30150CT D2PAK, which has no EasyEDA model, on two parts.
  - The ASR land with recessed Kelvin pads (`SHUNT_ASR5_KELVIN`), which the core's 60 A path and its INA237 depend on, on two parts. INA A's reading is checked against a DMM's 10 A range.
- **Left out, because they are specific to the core's layout and checked at its bring-up:** L_BRAKE_FEED, R_BRAKE_DAMP, the ten-capacitor brake bank, the brake fuse and its LED.

**Extended types:** ASR-M-5-0.2F, MBRB30150CT, LM2903B, UCC27517, ADR02, BCP56-16, 1SMA4744A. All are on the core or breakout6 (the last two are marked Preferred on the core, P54; the catalogue no longer shows the flag, so they are counted as charged).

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

## Extended types: what each one retires

JLC charges each Extended type once per order ($2.96 on Economic, `JLC-PRICES.md`), so a type stays only if it retires a main-board risk that a Basic part would not. Twelve remain:

| Type | Parts | Main-board risk it retires |
|---|---|---|
| TPS48111LQDGXRQ1 | 1 | The core hot-swap's trip levels, delays and gate stages (section H); the DGX footprint and pin map |
| HYG015N10NS1TA | 5 | The TOLL land and JLC's 270° rotation (three hot-swap parts and Q_CHOP); the gate load the TPS48111 drives. Q_HSL shares the type at no fee |
| CL32B476KPJNNWE 47 µF 1210 | 4 | The core's timer bank with its DC-bias loss (overload wait) |
| INA237AIDGSR | 2 | The core's current monitor on the ASR land (INA A, INA B) |
| ASR-M-5-0.2F | 2 | The core's 60 A shunt land with recessed Kelvin pads |
| MBRB30150CT | 2 | JLC fitting a D2PAK with no EasyEDA model; the supply diode and the freewheel diode share it |
| LM2903BIDR | 1 | The brake comparator's pin map and behaviour |
| ADR02ARZ | 1 | The brake reference; its pinout was written from memory in the readiness review |
| UCC27517DBVR | 2 | The chopper driver's pin map; the hot-swap load step shares it |
| BCP56-16, 1SMA4744A | 1 each | The chopper supply (VCHOP) holding up while the chopper switches. A Basic SOT-23 follower (MMBT5551, 0.3 W) would overheat at the gate-charge current of sustained chopping, and JLC has no Basic Zener; the chopper must stay powered whenever the bus is live, so an off-board supply is not a substitute |
| TCAN1042HGVDRQ1 | 1 | The supervisor's CAN circuit commanding real RobStride motors; the regeneration test needs their torque and speed on the INA's clock |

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

## Cost estimate (JLC Economic assembly; 5 boards made, 2 assembled; read 2026-12-08)

Board and assembly fees from `JLC-PRICES.md`. Part prices from JLC's catalogue (`tools/jlc.py`), read 2026-12-08, at the quantity JLC buys (its minimum order per line, often 20 for passives).

| Item | Estimate |
|---|---|
| Bare boards: 2 layers, 1 oz, lead-free HASL, 100 x 90 mm, 5 pcs | about $11 (interpolated, not quoted) |
| Assembly setup and stencil (Economic) | $9.79 |
| Extended-type fees: 12 types x $2.96 (10 if BCP56-16 and 1SMA4744A are free as Preferred) | $35.52 ($29.60) |
| Parts for 2 boards: 101 fitted parts, 42 lines a board (10 HYG015 $24.04, 4 ADR02 and TPS48111 $14.54, 4 INA237 $7.36, the rest $15.88) | $61.82 |
| SMT joints (about 330 a board) | about $1.50 |
| **Board order total, before shipping and coupons** | **about $120, or $60 per assembled board** |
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
