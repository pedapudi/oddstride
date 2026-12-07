# Computer power board changes

D81 replaces the isolated supply with a 100 V synchronous buck, an independent high-side overvoltage disconnect and a power-off high-impedance I²C translator. J_LINK retained its pinout until D102 (2026-12-06), which replaced it with J_LINK_PWR and J_LINK_SIG. Five ground contacts connect the board return to the motor-core star point. AUX_EN enables the buck and the output switch. The MPQ4242B USB-C converters and the downstream branch limiters remain in the design.

The prior isolated design is recorded in [the archived changes](superseded/changes-isolated.md). The active design calculations and layout status are in [layout notes](../layout/pdn2/NOTES.md).

## D102 link, and XT60 leaves Tinfox (2026-12-06)

Owner: "sure, switch to XT30 2+2 and JST GH"; and, for the logic feed, "proceed".

The board-to-board link moves from one 16-pin Mini-Fit Jr (DLL-5569-16AW, C22365661) to two plugs, the same parts on both boards, wired pin n to pin n:

| Plug | Pins | Why this order |
|---|---|---|
| `J_LINK_PWR` XT30PW(2+2)-M.G.B, C19268030, Extended, 68,250 in stock | 1 VBAT_AUX, 2 ground, 3 and 4 the arm loop out and back | The pin roles are fixed by the part: plus, minus, and two signal contacts beside the minus. A shorted loop pin touches only ground or the other loop pin, which opens the loop (motors off). |
| `J_LINK_SIG` JST GH 5, SM05B-GHS-TB(LF)(SN), C189896, Extended, 22,541 in stock | 1 AUX_EN, 2 ground, 3 SDA, 4 SCL, 5 +5V_LINK | AUX_EN has only ground beside it: a short there turns the computer supply off (obvious), never on. A short to 5 V or a pulled-up bus line could back-feed SYS_PWR_EN through D_AUX_OFF. +5V_LINK is at the end, beside SCL only; its 100 ohm feed limits that short to 54 mA and stops the bus (obvious, harmless). |

Gender: VBAT_AUX is live whenever the pack is connected, master on or off (LM5050 OFF pin grounded, fuse feed unswitched). The live end would normally take the female, but no right-angle female XT30(2+2) board part is sold, so both boards carry the male (the leg-outlet part). The pins sit inside the XT30 shroud; undo the link with the battery out.

Cable (buy or make): two Amass XT30(2+2)-F.G.B plugs (C19268028), 16 AWG 200 C silicone on pins 1 and 2 (one wire per pole: about 104 C at 27 A, 1.35 x the 20 A F_AUX, by the D45 wire model; 16 AWG is the largest the XT30 cup takes), 24 AWG on pins 3 and 4. GH: a same-direction 5-way GH cable, 30 AWG. Its ground wire parallels the 16 AWG return and takes at most R16/(R16+R_GH) of it: 3.7 % (0.56 A at 15 A) at 30 AWG, against 9 % (1.34 A, over the 1 A GH contact) at 26 AWG.

Soft rules relaxed, with reasons: the D3 2x connector target is not met by one XT30 contact per pole (owner's choice of part); the link plugs keep the LINK service rule (40 mm screw, rarely undone, battery out) instead of the 25 mm XT rule; the GH signal ground is a second board-to-board ground path beside the power return (D81 asks for one), carrying at most 3.7 % of it.

Logic feed: `J_UMBILICAL_PDN_XT60` is now an XT30PW-F (XT30PW-F20.G.Y, C2913282, Extended, 78,363 in stock), the same part as `J_PDN_EXT_XT30`, on the same east edge with the same mating direction. It is rated 15 A against the 10.7 A logic load, which is below the D3 2x target (owner's choice). The reference keeps its XT60 name because `logic/verify.py` looks it up by name. The logic board's mating XT60PW-M is unchanged until the logic agent finishes.

Results: DRC with schematic parity gives 0 errors, 0 unconnected and 0 parity. There are 16 warnings, against 22 before. Post check (`tools/out/pdn2/post.json`):
- Link to buck: 1.41 mΩ, previously 1.26 mΩ; 13.4 mV at 9.5 A.
- Buck to link return: 0.22 mΩ, previously 0.14 mΩ.
- Logic fuse to the XT30 (the 17.5 A strip): 0.620 mΩ, previously 0.635 mΩ; 10.8 mV.
- No via is over its limit. The copper peak rise is 14.2 K, previously 14.3 K.

Space freed:
- Link: the courtyards drop from 796.2 to 394.7 mm², freeing 401.5 mm².
- Logic outlet: 30.6 mm² of courtyard. The 23.5 mm service pitch sets that courtyard, so most of the smaller body's saving stays as hand room.

The link label now reads "LINK PWR  20 A". The longer "LINK TO BOARD 1" text read as "1+" against the plug's pin-1 mark.

Files:
- Script: `layout/pdn2/link_xt30.py pdn2`.
- Previous board: `layout/pdn2/ref-before-link/`.
- Previous sources: `superseded/before-link-xt30/`.
- Renders: `layout/pdn2/renders/link/`.

## D81 parts availability before the 240 W revision

The board now uses the pin-compatible LM5146-Q1, a stocked listing for the identical low-side and disconnect MOSFETs, and the exact MSOP-10 LTC4368-2 assembly listing. The BOM corrects the catalog codes for the buck timing, gate, feed-forward and bypass parts and the protection dividers. The buck current limit remains at least 26.07 A at 30 V input. The maximum calculated overvoltage threshold is 13.38 V with resistor drift included.

The fan PWM transistors, USB-C bootstrap capacitors and USB-C cutoff trim now use Basic parts. The 4.7 Ω cutoff trim yields a 12.95–14.01 A threshold. The [parts availability audit](../layout/pdn2/parts-availability.md) records the part codes, observed stock and remaining sourcing constraints.

## 12 V load budget

The supply is rated 240 W at 12 V. D84 guarantees 14.65 A for the computers and daisy-chained fans (16.63 A before the 45 W Jetson cap). The 12V EXT outlet (formerly the USB-C fast-charge branch) is limited to 4.34–5.17 A and rated 4.3 A; it uses headroom the other loads leave. A comparator senses total current across the 1 mΩ output shunt and sheds the outlet within the supply rating.

<!-- 12V-BUDGET START -->
| Load | A |
|---|---|
| Logic board with both 15 W camera ports | 5.61 |
| Orin eFuse maximum | 5.04 |
| Two daisy-chained fan headers, 2 A each | 4.00 |
| Guaranteed load | 14.65 |
| Electrical headroom at guaranteed load | 5.35 |
| Supply rating | 20.00 |
<!-- 12V-BUDGET END -->

The electrical difference between the rating and the guaranteed load is 5.35 A. The Jetson port is capped at 45 W (owner, 2026-12-05); its eFuse maximum is 5.04 A, so the shed moves down by 1.98 A to 14.75–16.17 A (see the 45 W section below). Keep the 240 W supply rating and the 5.61 A computer reservation.

The D84 buck switching frequency fell from 200 kHz to 122 kHz to reduce switching and gate-drive heat. The feedback resistors hold the worst calculated raw voltage including ripple to 12.28 V. The lower overvoltage trip is 12.49 V. The Type III compensation model gives a crossover no higher than 11.95 kHz and a phase margin of at least 53.7° across the modeled corners.

The INA190A3 senses total output current across the existing high-side shunt. Its Kelvin pickups add a modeled 28 µV to the 20 mV shunt signal at 20 A. At D84 the comparator shed USB-C at 18.24–19.88 A and restored it at 10.11–12.79 A. Hysteresis exceeds the maximum USB-C branch current, so shedding alone cannot trigger restart.

Two NTC comparators shed USB-C and then turn off both the buck and the series disconnect. The thermostat remains powered from the link while the output is off. The [floor plate interface](../layout/pdn2/NOTES.md#floor-plate-interface) and [thermal acceptance results](../layout/pdn2/report-noiso.md#thermal) specify the mounting and cooling conditions.

## Operating loads

The operating estimates include cameras, fans and USB-C charging. The Orange Pi and Jetson columns describe alternative computer configurations.

| Amps at 12 V | Orange Pi only | Jetson |
|---|---|---|
| Orange Pi 3 A at 5 V | 1.4 | 0 |
| Rest of logic, guess | 1.4 | 1.4 |
| Two cameras, 5 W each, guess | 0.9 | 0.9 |
| Jetson at 65 W | 0 | 5.4 |
| Two fans, 0.3 A each, guess | 0.6 | 0.6 |
| USB-C, both ports at 23.5 W, 92 % | 4.3 | 4.3 |
| **Total** | **8.6** | **12.6** |

## D85 soft start and power release

The LM5146 charges the raw rail in 8.0 ms nominal. Its 100 nF soft-start capacitor and the fitted raw capacitance bound the charging current at 3.73 A. A Basic 47 nF gate capacitor and the existing 22 kΩ series resistor limit the LTC4368 output turn-on. The pass MOSFETs share sources and oppose each other's body diodes. The added MOSFET blocks charge from the protected rail into the buck when the gate is off.

A 22 µF capacitor delays the logic and fan enables at least 148 ms from the start of the protected-rail rise. The three branches use 10 nF slew capacitors. The USB-C eFuse retains its 10 nF capacitor. The logic-board Orin eFuse retains its own slew capacitor. P27 sets the connection capacitance allowance.

At a normal off request the supervisor asserts P2 on the 0x20 expander and stops the USB-C heartbeat. An AO3400A pulls the fast-charge eFuse enable low independent of the current and temperature cutoffs. P2 defaults inactive at reset so the supervisor can program the charging controllers. This board keeps the computers and fans powered while the motor core maintains the link feed, 5 V reference supply and AUX_EN. The motor core must implement its own timeout and release. P28 records the interface and undervoltage limits.

The spare LM2903B channel compares a divided battery voltage with the thermostat reference. Positive feedback sets 24.0 V falling and 25.0 V rising nominal. The LTC4368 opens at 10.52 V falling on the raw rail. It rearms at 11.05 V nominal after 22–45 ms of valid supply. The output switch blocks reverse flow into the raw rail after cutoff.

The schematic and board contract retain the Basic 4.7 nF feed-forward capacitor. See the startup calculation, assembly stock and pending bench checks in the [D85 report](../layout/pdn2/report-noiso.md#soft-on-and-soft-off).

## Bay plate thermal revision

The 146 × 76 mm board fits the Coilcraft SER2918H-682KL without changing the USB-C plug row spacing or trim. The lower switching frequency and protected 11.36 V gate-bias supply reduce switching and internal regulator heat. The 40 V reverse-blocking switch reduces output loss. The forward switch still blocks the full battery fault voltage. Both pass MOSFETs use opposing body diodes. The buck still delivers 20 A electrically.

The current cutoff senses the complete protected 12 V feed. It sheds USB-C at 16.67–18.17 A, with hysteresis greater than the USB-C branch current limit. At a rising battery voltage above normal use, an independent comparator opens the USB-C eFuse directly. Both computer configurations retain their full loads at 42 V. The 16.63 A branch allocation remains as specified by D84.

The body bay uses the existing buck spreader and two additional raised faces, with insulating compression pads at the buck, disconnect and USB-C. The model uses the chassis study's 1.9 K/W plate-to-inlet-air bound, 1.68 L/s airflow and 40 °C inlet. The updated thermal report records temperatures, stock, model assumptions and the checks still required on hardware. [Bay thermal report](../layout/pdn2/report-noiso.md#thermal)

## JLCPCB stock follow-up

The LM5146-Q1 valley current-limit check now uses the datasheet's −8 mV and +3.5 mV comparator limits and the regulated-voltage corners. The 430 Ω resistor allowed a modeled peak above the fitted inductor's 45.9 A saturation point. Fit a 402 Ω thin-film resistor, C666875, rated 0.1% and 25 ppm/K. The calculated minimum average current limit is 20.12 A at 30 V, and the modeled peak is 45.64 A at 80 V. The footprint is the existing 0603. [LM5146-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [Assembly inventory](https://jlcpcb.com/partdetail/C666875)

## Winding and cold-loop margins

Three 220 µF polymers and one 330 µF liquid capacitor now populate the raw rail. The existing footprints fit both parts. The mixed bank gives 792 µF at initial minimum tolerance and cuts the maximum raw-bank charging current from 3.73 A to 2.80 A. The revised Type III compensation yields at least 52.06° of modeled phase margin at −20 °C and 85 °C, including a fivefold cold rise in liquid ESR. The 220 Ω feed-forward resistor joins the two existing fan-limit trim resistors on the Basic C22962 listing. [Phase margin and sourcing](../layout/pdn2/report-noiso.md#inductor-and-cold-loop-margins)

The 5 mΩ Kelvin shunt and 976 Ω trip resistor supersede the 2 mΩ and 402 Ω pair. The new values keep the 30 V minimum average trip above 20 A and bound the modeled coincident first-pulse peak to 45.14 A at 25 °C. The D87 inductor stays in its footprint. An electrically insulated copper strap carries heat from its exposed winding to the bay plate through H_THERM_3. The model gives 106.65 °C at 42 V and 20 A, an 18.35 K margin. Qualify the strap and the hot first-pulse inductance on the first assembly. [Floor plate interface](../layout/pdn2/NOTES.md#floor-plate-interface)

The whole-output thermostat uses 0.1%, 25 ppm/K parts for its 33 kΩ and 120 kΩ divider. The new tolerance bounds give 88.83–97.68 °C at the same nominal setpoint. The brake-shed edge keeps the guaranteed loads enabled in the mounted model. The post-layout copper, thermal and DRC checks pass. [Mounted results](../layout/pdn2/report-noiso.md#mounted-thermal-results)

The fitted inductor and output-protection controller still fall below the 1,000-unit assembly threshold. The stock report records the candidate loss and saturation checks and the protection functions that still need a qualified circuit. [Stock report](../layout/pdn2/report-noiso.md#jlcpcb-stock-follow-up)

## Fault-current and protection-controller swap

The motor short drives the auxiliary feed above 58.8 V in SPICE. Aligning the excursion with the longest applicable switching pulse gives 112 µV·s against the 58 µV·s lower-inductance budget to the C881788 data limit. The LM5146 hiccup starts after 128 consecutive current-limit cycles. Its first-pulse clamp has no guaranteed maximum pulse width in the datasheet. The fitted inductor remains in the BOM pending a first-pulse fault bound for a stocked part.

The staged TPS48111 circuit uses the existing opposing FETs, adds 24 components and retains the 2.15 A calculated startup charging current. The first-pulse fault calculation, stock and remaining TPS48111 checks are in the [report](../layout/pdn2/report-noiso.md#first-pulse-fault-current-and-swaps).

## Input ripple and 45 W USB-C review

The original input reservoir exceeded its ripple rating. The input ceramics and polymer branch described below replace it. The initial USB-C check screened a range of efficiency values before the converter loss was split among the package and external parts. D87 still needs a decision on the low-stock USB-C converter. [Review results](../layout/pdn2/report-noiso.md#neon-review-fixes)

The USB-C heat path and two hardware temperature inputs are fitted. I²C skirts the USB-C switch copper, the seven listed stubs are removed and the link has polarity markings. Hot package loss from the vendor curves puts both 45 W fixed profiles below 135 °C, including the retained input reservoir’s ripple heat. All fixed profiles are preserved. [Updated review results](../layout/pdn2/report-noiso.md#neon-review-fixes)

## Input damping, front assembly and fault telemetry

The motor core ramps the feed after the link is mated. The computer input uses fifteen ceramics and a 220 µF polymer behind 0.44 Ω. At 2.0 V/ms, maximum capacitive inrush is 0.612 A. The feed requires 0.50–2.30 µH total series inductance to meet the modeled switching-ripple limits. [Motor-core feed requirements](../layout/pdn2/NOTES.md#motor-core-feed-requirements)

All eight underside parts move to the component face. The LM2903B now handles brake shedding. An added 10 kΩ pull-up routes LTC4368 FAULT to P3 on the telemetry expander. The 45 W USB-C profiles and board outline are preserved. [Review results](../layout/pdn2/report-noiso.md#neon-review-fixes)

## Part temperature limits and Kelvin pickups

The six-layer Tg155 stackup sets a 130 °C board-surface limit. The 175 °C power MOSFETs have a 125 °C junction limit. The verification retains the separate reservoir, winding, damping-resistor and USB-C ratings. The buck and output disconnect use shunt-pad Kelvin routes. The brake and thermistor comparators use the existing hardware shutdown paths.

## Buck review acceptance

The positive pad of C_BUCK_HOT now has a 2.15 mm, 1.75 mm-wide connection to the high-side drain. A third ground stitch connects the bypass return to the planes. The gate and protected-rail routes use In3 and In2. In1 and In4 each retain a connected ground fill under the switch node, with no signal traces crossing its projection. [Routing rules and checks](../tools/out/pdn2/routing-drc.json), [LM5146 layout guide](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf)

The 6.8 kΩ trim gives at least 1.15 V LP2951 headroom at 20 A and 8.29 V at LM5146 VCC. The protected-rail supply saves about 0.40 W at 42 V relative to internal bias. The 220 mΩ high-side gate resistor offsets the extra switching loss from reduced gate voltage. [Bias check](../tools/out/pdn2/verify.log), [LP2951 data](https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf)

The 42 V, 20 A case gives 116.65 °C board surface, 113.41 °C hottest MOSFET junction and 124.91 °C winding. The 20 A copper solve gives 12.61 K maximum rise and zero overloaded vias. The −20 °C phase margin and installed winding temperature require bench validation. [Review results](../layout/pdn2/report-noiso.md#last-review-items)

## Pre-fab audit: U_BUCK pin-1 mark (2026-12-05)

`U_BUCK` (LM5146, VQFN-20 RGY) had no pin-1 mark on silk or fab. `layout/pdn2/pin1_buck.py` adds board graphics, as for the MPQ4242B dots, so the footprint still equals its library:

| Layer | Mark | Position |
|---|---|---|
| F.SilkS | Filled dot, 0.20 mm radius | (33.75, 54.05): 0.60 mm W, 0.45 mm N of pad 1 (EN/UVLO); 0.24 mm to the pad-1 mask opening, 0.31 mm to the BUCK_RT via |
| F.Fab | 0.5 mm chamfer across the pin-1 body corner | (34.25, 54.75) to (34.75, 54.25) |

KiCad DRC with parity: before 0 errors / 0 unconnected / 0 parity, 36 warnings; after the same, 36 warnings (no new silk warning).

## 45 W Jetson cap: USB-C shed threshold (2026-12-05)

Owner: "orin nano / orin nx. cap at 45W." The logic board's Orin eFuse maximum falls from 7.02 A to 5.04 A, so the D84 guaranteed load falls from 16.63 A to 14.65 A. Two resistors lower the total-current shed by the same 1.98 A. `layout/pdn2/total_trip_45w.py` makes the change; it is rerunnable from `layout/pdn2/ref-before-45w/`.

| Part | Before | After | LCSC | Class | JLC stock (2026-12-05) |
|---|---|---|---|---|---:|
| R_TOTAL_GND | 14k 1 % (C22803, Extended) | 8.2k 1 % 0603WAF8201T5E | C25981 | Basic | 464,342 |
| R_TOTAL_HYS | 11k 1 % (C25950, Extended) | 5.6k 1 % 0603WAF5601T5E | C23189 | Basic | 726,648 |

| Quantity (`protection.thresholds`, all tolerance corners) | Before | After | Requirement |
|---|---:|---:|---|
| Shed (trip) | 16.67–18.17 A | 14.75–16.17 A | low corner ≥ 14.65 + 0.033 A |
| Re-arm | 9.05–11.43 A | 5.89–8.43 A | — |
| Minimum hysteresis | 6.16 A | 7.04 A | ≥ 5.97 A (USB-C limiter maximum) |
| Buck loss at the shed high corner, 42 V (`buck_analysis.losses`, maximum Miller charge, 125 °C winding) | 10.82 W | 9.03 W | — |
| Same at the 46.63 V brake-shed edge | 11.07 W | 9.27 W | — |
| Same with USB-C off at the guaranteed load, 42 V | 9.43 W | 7.82 W | — |

The owner's 39 W assumes 3.75 A of Jetson load. The guarantee has to hold at the eFuse maximum (5.04 A), so the shed falls by 23.8 W, not 39 W. The 20 A converter rating, the brake shed and the thermostats are unchanged. The D84 load constants in `bay_thermal.py` and `d84_thermal.py` now use 10.65 A of computer load and a 14.65 A guaranteed load. The mounted thermal solve was not rerun.

KiCad DRC with parity: before, 0 errors, 0 unconnected and 0 parity, with 36 warnings; after, the same. [DRC](../tools/out/pdn2/total-trip-45w/)

## 12V EXT outlet replaces the USB-C PD section (2026-12-05)

Owner: "it's meant for small computers. how about this: can this circuit be replaced with extensibility in mind? can a through hole XT30 (or XT60) footprint be added in this place?"

`layout/pdn2/ext_outlet.py` patches the board from `layout/pdn2/ref-before-ext/`. It removes 88 parts: 87 move with their copper to the optional usbpd board (`../usbpd/`), and R_USBC_ILM2 is dropped. It adds J_PDN_EXT_XT30 (Amass XT30PW-F, C2913282, silk "12V EXT", + and −) and D_EXT_CLAMP (B5819W, C8598, Basic) on the outlet.

- U_USBC_EFUSE (TPS25970A) stays. R_USBC_ILM is 1.2 kΩ, so I_LIM = 5747/R gives 4.34–5.17 A at the datasheet corners (4.79 A nominal). The physical bound is 20 − 14.65 = 5.35 A. The outlet rating is 4.3 A (about 52 W). Worst-case continuous current is 5.17 A.
- The shed rule is unchanged: 14.65 A guaranteed, shed at 14.75–16.17 A. Its 7.04 A hysteresis exceeds 5.17 A.
- U_USB_IOX stays: P2 is the 12V EXT off request (Q_USB_SEQUENCE_OFF, P28) and P3 the LTC4368 fault input. P0, P1 and P4–P7 are unconnected and driven low by firmware. The port enable and fast-charge off functions went with the PD ports.
- `verify.py` replaces the PD offer, heartbeat and CC checks with outlet checks. The thermal models (`bay_thermal.py`, `d84_thermal.py`) use the 35 °C design inlet (D92), the outlet at 4.3 A in the computer cases and at 5.17 A in the rated case.

## Board temperature sensor for fan control (2026-12-05)

Owner request: the supervisor reads this board's temperature and sets the fan speed through the MAX31790. `layout/pdn2/board_temp.py` patches the board from `layout/pdn2/ref-before-temp/` and adds two parts. The existing routing finisher connected the new pads; no other copper changed.

| Part | Value | LCSC | Class | JLC stock (2026-12-04 lookup) |
|---|---|---|---|---:|
| U_BUCK_TEMP | TMP1075DGKR, as U_PDN_TEMP on pdn | C2864807 | Extended | 20,316 |
| C_BUCK_TEMP | 100 nF 50 V X7R 0603 | C14663 | Basic | 34,378,633 |

- **Address 0x4A.** A1 is tied to 3.3 V and A2 and A0 to ground. The supervisor bus already holds 0x20, 0x21, 0x22, 0x2E, 0x3C, 0x40 and 0x48, the pdn TMP1075. Only the middle address pin is high, so the address does not depend on which end pin is taken as the low bit.
- **ALERT is unconnected.** U_USB_IOX P4–P7 have no internal pull-ups, so an alert input there would need an extra resistor. The supervisor polls the temperature register instead.
- **Placement.** The sensor sits on the front ground pour at (42.8, 33.9), just north of the buck input bank and about 15 mm from Q_BUCK_HS. The pour connects to the In1 ground plane, which spreads the buck heat. A position south of the low-side switch would be closer to the shunt, but its I²C would have to cross the switch node and the gate routes. SDA, SCL and 3.3 V join the bus at U_USB_IOX, about 5 mm away.
- **Readings.** The sensor measures the board near the buck, not the MOSFET junction. Under load, it reads below the RT_BUCK thermistor beside the high-side drain. RT_BUCK and the LM2903B thermostat remain the hardware over-temperature path. Calibrate the fan curve against RT_BUCK on the first assembly.
- **Neon cut #5.** None of the listed low-use Extended parts remain on pdn2. The EXT change dropped R_USBC_ILM2 (38.3 Ω). The 220 nF parts are Basic C21120, and the MPQ4242B units moved to usbpd. No parts were swapped.

`verify.py` passes and includes the bus membership, wiring and free-address checks. KiCad DRC with parity reports 0 errors, 0 unconnected items and 0 parity errors. It also reports 25 warnings, the same count as the reference board. [DRC](../tools/out/pdn2/routing-drc.json)
