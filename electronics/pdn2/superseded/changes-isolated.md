# Board 2 (computer power): changes

**Status: not ready to order. Nothing is built.** Fitted 146 parts, 50 types, 27 Extended. Parts $44.70 without the 12 V supply. `verify.py` lists what is not proven. `sim.py` covers only the cable feed. The single board this came from is in `../pdn/reference_single_board/`; `../pdn/CHANGES.md` has the link table.

- Holds the 12 V supply, the isolator, fans, USB-C, the 12 V plug and the telemetry plug.
- Motor ground and logic ground meet only in the supply and the isolator. The gap (2.5 mm or more) is on this board.
- Size, packing study only: **115 x 90 mm** (110 x 90 without the hand-space rules, D40). The wider plug outlines cost 5 mm. Six mounting holes.
- Six unplated M3 holes; the heatsink holes are on board 1.
- 2026-12-04 (L4) — Trimmed the hole-side corners of USB4105 lands A1, A12, B1 and B12 by up to 0.025 mm. Both receptacles measure 0.200095 mm at all four affected land edges.

## Round 12 review fixes

This section wins over everything below it.

**For the layout copy, applied:** `U_PDN_FAN_CTRL` middle pad 29 is now 2.6 x 2.6 mm (was 2.4). The maker outline for T2844-1 is 2.5 to 2.7 mm (from a maker sheet quoted in the review; drawing 21-0139 not opened). The speed pin change below is also applied.

**Speed pin limit: applied (Round 13).** The pin allows VCC + 0.3 V. The old 10k in series limited the current, not the voltage.

| File | Change |
|---|---|
| `parts.csv`, `netlist.csv` | `R_FAN_TACH_S_1/2` become `Q_FAN_T_1/2` (BSS138, C7420339, already used): gate `PDN_ISO_3V3_IN`, source `FANk_TACH_IC`, drain `NOCTUA_FANk_TACH` |
| `netlist.csv` | `R_FAN_TACH_PU_1/2` pad 2 moves from `NOCTUA_FANk_TACH` to `FANk_TACH_IC` |
| `switch_ratings.csv`, `placement_notes.md`, `verify.py` | two rows, one note, the new checks |
| logic board | `KNOWN` in `logic/verify.py` needs `Q_FAN_T_1` and `Q_FAN_T_2` at 0 A (the logic designer adds them). Until then one logic check fails |

The transistor only passes voltages below the chip supply. With the supply off it stays shut. No part is added: two resistors go and two transistors come.

## Stock pass (D47)

This section wins over everything below it.

### For the layout copy: exactly what changed on board 2

| What | Change |
|---|---|
| New part and footprint | `U_PDN_FAN_CTRL`: MAX31790ATI+T C570996, `board:QFN-28-1EP_4x4mm_P0.4mm_MAX31790`, pads 1 to 29 (all pads renumbered, see `netlist.csv`) |
| New refs | `Q_FAN_I_1`, `Q_FAN_I_2` (MMBTA42, SOT-23), `R_FAN_PU_1`, `R_FAN_PU_2`, `R_FAN_TACH_S_1`, `R_FAN_TACH_S_2` (10k 0603) |
| Moved pad | `R_FAN_B_1` pad 1 and `R_FAN_B_2` pad 1 now on `PDN_ISO_3V3_IN` (were `FAN1_DRV`, `FAN2_DRV`) |
| New nets | `FAN1_TACH_IC`, `FAN2_TACH_IC`. None removed |
| Net classes | `AUX` 15 to 30 A (about 10.7 mm of 2 oz), because the link fuse is now 30 A |
| Placement rules | Fan chip capacitor, middle pad, transistors. The fuse label rule is gone |
| Text only | `J_LINK` (16 AWG) |

### Stock at JLCPCB, 2026-12-03 (Global Sourcing not counted)

| Part | Old stock | New part | New stock | Note |
|---|---|---|---|---|
| EMC2302-1-AIZL-TR | 198 | MAX31790ATI+T C570996 | 5059 | six fans, two used; PWM, speed reading and speed control stay; address stays 0x2E; $5.22 against $3.92 |
| MPQ4242BGVE-0000-AEC1-Z | 100 | **kept** | 100 | see below |

**Fan chip.** Its PWM pins only pull low, so two transistors per fan now pass the signal the right way round (the old circuit needed an inverted signal). Chip off, pin high, or unplugged: full speed. At power-up: 100 %, 25 kHz. No I2C for 30 s: full speed. The old chip's other sizes (EMC2301 1023, EMC2303 34, EMC2305 186) do not work: two EMC2301 share one fixed address. Added 10k in each speed wire, so a 5.5 V signal is still allowed. Supply 3.0 mA at most (was 0.5).

**USB-C: MPQ4242B stays.** Nothing at 1000 or more keeps the PD and PPS offers, the shared power and the software control. MPQ4242GVE has 270; TPS25751, TPS25762, TPS25772 and CYPD7271 have 44 or less. **Second choice: IP6559-C, C5140592, 2791 in stock.** It offers 5, 9, 12, 15 and 20 V and PPS 3.3 to 21 V up to 100 W. It would lose: I2C control, software limits and readings (none in its sheet); the 24 W share between the two ports; our exact offers (a resistor picks one of the maker's lists); the automotive grade. It also needs four power transistors per port, so a new layout. Not checked further.

## Round 11

No part, pad, net, net class or placement rule changed on this board (only a note on `J_UMBILICAL_PDN_XT60`: any brand with the same shape, D46). The logic board's pull-ups are now 2.2k (F9), and a check here reads them: 0.51 mA per weak side at least, 2.1 mA at most (0.5 to 3.5 allowed); the old 4.7k fails. Board 1's "motors on" bit is inverted (`CONTRACT.md`).

## Pin check and layout check

This section wins over everything below it. Every row has a check that fails on the old files, except P07 and P11.

| ID | What was wrong | Fix | Cost |
|---|---|---|---|
| P02 | The isolator's low is 0.63 to 0.76 V; the USB-C chips need 0.54 V | `U_I2C_BUF`, a second CA-IS3020S as a buffer. Its weak side ignores the isolator's low, so every board 2 chip sees only clean lows. No firmware steps | +5 parts |
| P03 | The connector was rated 20 V; a port reaches 22 V | USB4105-GF-A, C3020560, 48 V DC in its specification (27/02/23). Its 2019 drawing says 20 V: OPEN | none |
| P05 | 15 V offered 45.0 W, 20 V 44.8 W | 20 V at 2.26 A (45.2 W). The chip counts in 20 mA; 2.25 A is not possible: OPEN | none |
| P13 | No 3.3 to 16 V 3 A programmable range | Added; 3.3 to 21 V is now 2.25 A. Sharing 24 W each (was 23.5) | none |
| P05, P13 | Branch 0.02 W short for 45.2 W plus a new device | R_USBC_ILM2 39 to 38.3 ohm: 52.715 W always delivered | none |
| P07 | Between 25 A and the 26 A trip | All loads are 24.78 A or less. The supply's sheet gives over-current (26 to 34 A, latching) and 120 C over-temperature shutdown. OPEN: no time limit is given | none |
| P11 | Old numbers in notes | Corrected | none |
| P12 | 220 uF -20 % is 176 uF; the supply needs 220 | C_ISO12_IN 330 uF 100 V (264 at -20 %), LKML2502A331MF C443153, 25 mm tall | none |
| LAY-1 to LAY-3 | Net classes, shell pads, 2.5 mm gap | `netclasses.csv`; rings of 0.254 mm or more | none |

P12 and Q_BRICK: the capacitor sits on the battery side of Q_BRICK, so Q_BRICK's turn-on is unchanged. The plug-in charge of the capacitor is about 4.6 A2s at 58.8 V (`sim.py`), peak 402 A through F_AUX with no limit modelled: OPEN.

P02, options compared (thresholds from the CA-IS3020, MPQ4242B, INA228 and TCA9534 sheets):

| Option | Parts | Firmware steps | Proven? |
|---|---|---|---|
| (a) Swap the isolator sides | 0 | none | No. The INA228 reads low only under 0.4 V; the weak side gives 0.63 to 0.76 V |
| (b) Second I2C on the supervisor | 0 plus 2 wires | none | No. All 11 supervisor pins are used (checked in the logic netlist) |
| (c) Another isolator, or a buffer | 1 or more | none | Other I2C isolators have the same weak side. A TCA9517-type buffer gives 0.47 to 0.6 V on one side: over the USB-C chips' 0.54 V |
| (d) Clock gates on P2, P3 | 2 | before every transaction | Levels yes, but firmware can lose the heartbeat |
| (e) Second CA-IS3020S as a buffer (chosen) | 5 | none | Yes, all levels from sheets: weak low 0.63 V at least, read as high above 0.62 V. Room is 0.01 V at the worst corner |

Parts: 140 fitted (135), 50 types, $43.32 (was $41.13). Live on JLC 2026-12-03: C3020560 1748, $1.02 (GCT only; the HRO part is not a substitute); C443153 26284, $0.41 (substitute C383057); C54102355 19800 (substitute C23035); C528661 10031, $0.94.

Pin check, partly checked: fan header 47053 (Molex product record 4 A, 3 A needed, drawing not obtained); J_LINK contacts 5 A assumed. Both OPEN.

## Round 10: fixes after two reviews of the frozen files

This section wins over everything below it, except where the section above differs.

| ID | What was wrong | Fix | Result |
|---|---|---|---|
| B2-1 | The USB-C cut could act at 12.88 A; the logic board needs 12.91 A (now 12.78 A after it lowered its row) | LM2903B comparator; R_IMON2 6.2 to 4.3 ohm; 10 nF on USBC_EN | Cut 12.96 to 14.02 A. Margin 0.18 A. Worst total 25.99 A of 26 |
| X-1 | No 12 V light. Plain USB-C was held at 1.5 A | Red LED and 4.7k from +12V_SUP. Register 0x16 = 0x00 (3 A) | Software writes 1.5 A to an empty port only when the other holds over 37 W |
| F04 | A CC wire shorted to VBUS put 24.6 V on a 5.5 V switch | Two transistors per line in one 2N7002DW, sources joined, 60 V. Heartbeat still opens them | Part count unchanged: the TS5A23157, its capacitor, resistor and transistor are gone |
| F05 | A second ground cable (a charging laptop also plugged into USB data) bypassed the ground shunts | Shunt moved to the positive wire (MCSF2512DR010Q9, S02). INA240A1 copies its voltage to the chip's ground-side sense pins | No shunt in any ground. Highest real current is 9.8 % over the set value (was 10 %, checked from part errors) |
| F06 | Copper classes said 12 A | New classes: 26 A supply and ground, 17.5 A logic outlet, 6 A USB-C, 4 A fans and ports | A check compares each class with its load |
| S01 | Unfitted trim pad | Removed; trim pin open | |
| F10 | The 14.9 mm converter was not an obstacle | Counted | |

**F05, the stronger reason.** A laptop on both cables also carries part of the logic board's 12 V return current. That return is 12.8 A (not 24 A, which is the whole supply; fans and USB-C return on this board). Our 7.5 mohm return allowance drops 96 mV. A 60 to 110 mohm cable loop then takes about 0.9 to 1.6 A. With the old ground shunt it flows the same way as the load, so the chip would read high and trip a port falsely in ordinary laptop use. The positive-wire shunt does not see it.

**F05, and what it does not do.** A shorted shunt reads zero. Then only the branch limit (5.97 A) and the chip's own peak limits hold. The sense pins' input current is not published, so a matching 10 ohm resistor is on both pins; bench test it.

**Ground current through the logic board.** A laptop on both cables can send at most 3.25 A back that way per port, if its charging-cable ground is open. Both ports: 6.5 A, only if two grounds are open at once, above the 5 A rating of the upstream plug.

The 12 V plug ground then carries 14.55 A with good cables (2.06 times under its 30 A), 1.85 times with one open charging-cable ground, and 1.54 times with two. Our rule is 2.0. A device that also draws 3 A from a camera port can put 6.25 A through one USB-C plug ground (5 A) with a single broken cable. Both are open items.

New parts, live on JLC 2026-12-03: INA240A1PWR C93965 (7001), RT0603BRD0710RL C861082 (49545), RT0603BRD07187RL C861173 (4745), 2N7002DW-7-F C83571 (293131), LM2903BIDR C2869804 (141143), FRC0603F4R30TS C2933230 (198532), MCSF2512DR010Q9 C49325911 (10989), KT-0603R C2286.

Parts: 122 to 135 fitted, 46 to 50 types, $34.70 to $41.13. Net 13: ten for F05 (two amplifiers, six resistors, two capacitors), two for X-1 (light and resistor), one 10 nF. F04 swaps eight for eight. `verify.py` passes with 31 OPEN.

**PD transient.** Register 0x16 = 0x00 is safe while both ports are empty. A late software write can let a laptop at 45 W and a 3 A phone total 60 W. The branch limit then restarts both ports. No damage; a bench test.

## Round 9 (M4)

Hand-space rules (D40) were added: XT60 outline 23.5 mm wide, USB-C 18 mm center to center, 10 mm free on two sides of the fans and telemetry plug. Two mounting holes were added near the USB-C and XT60 plugs. Rules and reasons are in `placement_notes.md`, `service.csv` and board 1's Round 9; `verify.py` checks them. No part changed.

## Round 7 (J7)

This section wins over everything below it. The logic board's current limiter (INA301A1, D33) leaves more 12 V for USB-C. Sharing the spare 12 V is not built.

| | Before | Now |
|---|---|---|
| USB-C, one port | 38 W | **45 W** |
| USB-C, both ports | 20.5 W each | **23.5 W each** |
| USB-C branch limit | 4.34 to 5.17 A | 5.02 to 5.97 A |
| Branch always delivers | 45.7 W | 52.7 W |
| USB-C turns off when the logic outlet passes | 13.62 to 14.82 A | 12.88 to 14.01 A |
| Highest 12 V total, supply trips at 26 A | 25.98 A | 25.98 A |
| 12 V budget total, of 25 A | 24.77 A | 24.83 A |

- Parts: R_USBC_ILM 1k with new R_USBC_ILM2 39 ohm (C2907032); R_IMON 750 ohm 0.1 % (C724881, 3,975 in stock) with R_IMON2 6.2 ohm (C3013206). Substitutes for the 750 ohm: C2692788 (451), C543637.
- The logic outlet limiter's lowest level is 13.77 A; its failed-sensor case is 13.64 A. The 12 V budget table is the same, byte for byte, in both boards' files.
- **Little room:** the logic board may draw up to 12.86 A, and the cut starts at 12.88 A. That is 0.02 A.
- **Open:** for about 25 us the total may reach 29.5 A.
- **Open:** a second port plugged in can briefly be offered 68.5 W together with the first, against 52.7 W. Both may drop out and restart.

## Round 6

**H9: closed, with one condition.** The logic outlet plus fans plus USB-C could reach 28.7 A, over the 26 A where the supply may trip. Now `U_USB_CUT` turns USB-C off when the logic outlet passes 12.88 to 14.01 A (Round 7). It reads the limiter's current pin (`IMON`, gain +-3 % in the datasheet). Then the highest total is 25.98 A, and 23.5 A with USB-C off. It does not act inside the 12.86 A the shared table allows.

| Case | Highest total |
|---|---|
| Just under the cut, fans at 6 A, USB-C at its limit | 25.98 A |
| USB-C off, logic at its limiter top, fans at 6 A | 23.49 A |
| ...and both fans faulty | 25.45 A |

Still not proven: the cut takes about 25 us, and for that long up to 29.5 A may flow (the supply's capacitors hold it to a 0.13 V dip; the supply's own trip time is not published). Two faults at once (both fans at limit and the logic outlet just under the cut) reach 28 A. A soft short of 26 to 48 A still takes 270 us.

Parts: LM393 (Basic, 233,884 in stock), LM4040A (C111866, $0.81, 6,479), the 750 ohm resistor of Round 7, and 6 small resistors and capacitors. The IMON filter has 10k in series, as the datasheet asks.

## Round 5B

**G9:** Q_BRICK (type already used on board 1) opens the supply's return when AUX_EN is low. The supply's on/off pin is wired so it is always on when fed. Turn-off takes about 0.3 ms with about 40 K heating at worst (estimate); turn-on into the supply's input capacitors is not simulated.

**G18:** `U_LOGIC_EFUSE` (TPS259827O, C2155761, 2,241 in stock, $4.77) sits between the supply and the 12 V plug: limit 13.8 to 17.5 A, rated 15 A, retries every 0.4 s. It carries the 13.6 A the shared table needs. A short on the cable or at the logic input is cut here. Not proven: a soft short of 26 to 48 A is cut only after 270 us, and the supply may trip first. A steady overload near 17.5 A with everything else at maximum is 28.7 A, over the 26 A trip; with the real loads (about 4 A) it is not.

**G14:** plain USB-C gets 5 V 1.5 A by default. Software may allow 3 A (register 0x16 = 0x00) when the other port is empty, holds 23.5 W or less, or is plain Type-C. The check adds the port states and fails above 52.7 W; a 45 W port plus a 3 A plug-in would be 60 W, so 3 A cannot be the default.

### G12 and G23. Sharing the spare 12 V

Closed by D33: the INA301A1 is used on the Jetson port, and sharing is not built.

## F4. USB-C fast charge with PD and PPS (round 5)

| | One port in use | Both ports in use, each |
|---|---|---|
| Watts, guaranteed at worst case | **45 W** | **24 W** |
| Fixed voltages | 5, 9, 12, 15 V at 3 A; 20 V at 2.26 A | 5 V 3 A, 9 V 2.66 A, 12 V 2.0 A, 15 V 1.6 A, 20 V 1.2 A |
| PPS | 3.3-16 V at 3 A; 3.3-21 V at 2.25 A | 3.3-11 V at 2.18 A; 3.3-21 V at 1.14 A |

"Both" values follow the chip's own rule (datasheet p29: shared watts divided by the highest voltage). The branch always delivers 52.7 W: lowest limit 5.02 A, lowest 12 V 11.76, 90 % efficient. PPS counts 10 % for the chip's current-limit error (p9).

**How it is limited.** One electronic fuse (TPS25970A, tighter and cheaper than the old part) feeds both ports, 5.02 to 5.97 A. Whatever the chips offer, the ports cannot draw more than 5.97 A from the 12 V supply.

**How the two ports share.** Each chip's attach output drives the other's power-share input (p6, p28). One port in use: 45 W. Second port plugged in: both drop to 23.5 W, with no software. At the moment of plugging in, 45 W plus the second port's 5 V 1.5 A (7.5 W) fits. But the second port may then be given its 23.5 W before the first has stepped down: 68.5 W, over the 52.7 W. The electronic fuse then limits the current and both ports may drop out and restart. The 12 V total stays safe. How often this happens is **not proven**; bench test it.

**How the ports stay off until set.** The supervisor writes `usb_settings.csv` to both chips at every startup, and never programs them for good. A chip's CC lines reach its plug only through a switch that is open by default. The switch closes only while the supervisor's software keeps toggling one expander output every 5 ms, and it may do that only after reading the settings back.

| What happens | Result |
|---|---|
| Nothing has written the settings | CC open. A plugged device sees nothing. No voltage, no 60 W offer |
| Supervisor stops, hangs, or loses its power | Toggling stops; CC opens in at most 77 ms; the port turns off |
| Chip resets (12 V dip) | It loses its settings. Software sees it at the next check; CC opens within 88 ms, before the chip's 100 ms attach delay (p11) |
| One port unplugged | The other goes back to 45 W by itself |
| Settings wrong but read back correctly (a software mistake) | Ports could offer too much; the 5.97 A fuse still holds the 12 V total |

**Where every control signal comes from.** The supervisor XIAO on the logic board, over the existing 4-wire telemetry cable (3.3 V, I2C, logic ground), to the expander TCA9534 (0x20) on this board. The chips are at 0x62 and 0x61; the fan chip is 0x2E. On the isolated side: IO chip 0x21, monitors 0x40 and 0x41. Every control part is on logic ground; none touches motor ground. Four small transistors keep an unpowered USB-C chip from pulling the shared I2C down.

**Chips compared**

| Chip | Verdict |
|---|---|
| MPQ4242B, settings written at startup (chosen) | All voltages from 12 V, PPS, 100 in stock, $4.22. Datasheet-backed except the guesses listed as open |
| SW3526 (v8.6) | 0 in stock on 2026-12-03 (minimum 90). Step-down only; 12 V input cannot give 12 V or more |
| IP6559-C | Best no-writing part: 2,793, $1.96, 3.6-31 V in, PPS 3.3-21 V. Its offers are set by a resistor whose table I could not find, so the power cap is unproven. Needs external transistors |
| IP6520T, IP6538, XPD parts | Step-down: no 12 V or more from a 12 V input |

## F5. Shared 12 V budget (worst case, limiter maximums)

Copy of the table the logic board must also hold. Values in amps at 12 V.

<!-- 12V-BUDGET START -->
| Load | A |
|---|---|
| Logic board with both 15 W camera ports | 6.53 |
| Jetson port at its limiter maximum (65 W guaranteed) | 6.28 |
| Two fans, 3 A each | 6.00 |
| USB-C fast-charge branch, limiter maximum | 5.97 |
| Total | 24.78 |
| Supply rating | 25.00 |
<!-- 12V-BUDGET END -->

With one fan shorted (3.98 A) and everything else at maximum: 25.75 A, under the supply's 26 A trip. The table is the same in the logic board's file; the check fails if they differ.

**Real loads, guesses marked.** Robots are not tied to computers yet, so this is per setup.

| Amps at 12 V | Orange Pi only | Jetson |
|---|---|---|
| Orange Pi 3 A at 5 V | 1.4 | 0 |
| Rest of logic, guess | 1.4 | 1.4 |
| Two cameras, 5 W each, guess | 0.9 | 0.9 |
| Jetson at 65 W | 0 | 5.4 |
| Two fans, 0.3 A each, guess | 0.6 | 0.6 |
| USB-C, both ports at 23.5 W, 92 % | 4.3 | 4.3 |
| **Total** | **8.6** | **12.6** |

So real setups leave 12 to 16 A unused. Sharing it is not built (D33).

## F6. Study: two ports that charge and carry data (not built)

Replaces four ports: two charge (here), two data (logic board).

| | Today: 2 charge + 2 data | Two combined ports |
|---|---|---|
| Ports | 4 | 2 |
| Charge, both in use | 23.5 W each | about 33 W each: no separate 15 W ports frees about 1.4 A and the branch can go to 7 A (arithmetic, not checked) |
| Data | 480 Mbit/s on two ports | 480 Mbit/s on both (each port's D+ and D- go to a hub port, not to the charger chip) |
| Parts | logic: 2 switch chips, 2 ESD, 2 capacitors, 2 sockets; here as drawn | saves about 8 parts on the logic board, adds 2 ESD here and a USB cable between the boards |
| Types | | about -1 |
| Area | | about 2 x (socket 9 x 7 mm, plus parts) less on the logic board, estimated |
| Lost | | two ports; can charge one laptop and run only one camera, not both cameras plus a charger; USB signals cross a board-to-board cable (quality not checked); a powered port that also carries data joins grounds at the computer |

Not built. Owner to choose.

## Below v8.6 on the power boards

| v8.6 | Ours | Why |
|---|---|---|
| USB-C ports 60-65 W each, 116 W in all | 45 W alone, 23.5 W each | 12 V budget; owner chose no second supply (D24, D28) |
| USB-C 5 V 3 A without PD, and QC/FCP | 5 V 1.5 A first; software may raise to 3 A (G14). No QC/FCP | keeps the plug-in moment inside the limit |
| 8 ports 30 A, 4 ports 60 A | one generic 30 A fuse on every motor plug | fuses for wiring shorts (D35); v8.6 had none |
| Main path 100 A, trip 110 A | 100 A, trip near 127 A (112 to 142) | D32 |
| 5S (one M18) bench mode | none; 10S, 12S, 13S, 14S | owner range is 10S to 14S (D1a) |
| Standby under 5 uA | about 4.6 mA at 42 V, estimated | master switch supply, LM5050, loop (G9) |
| 4 fan headers | 2 | owner, D16 |
| Jetson 120 W | 65 W | owner, D28 (logic board) |
| Board 95 x 78 mm | 160 x 160 and 110 x 90 | D26, D27 |

## T8. Fans

Each fan has its own electronic fuse (TPS259470A), fed straight from the 12 V supply. A shorted fan is limited by its own fuse, so the other fan keeps its supply. (Read from the datasheet and the wiring; not simulated or bench tested.) The fans are not on the USB-C branch.

**Why not the plain 5 A fuse from before:** the new supply shuts off, and stays off, when its output passes 26 to 34 A. A shorted fan could shut off all 12 V before a plain fuse opens. I could not show that the fuse wins. This uses a part type already on the board, and drops the 5 A fuse type.

## T10. 12 V supply

Each row: stock and price are the best source found. Findchips rows are an aggregator page, not the seller's own. Only 18-75 V input parts fit a 10S pack.

| Part | Power | Size, mm | Price | Stock found | Heat at full load |
|---|---|---|---|---|---|
| **Murata MPQ0125V3NBC (drawn)** | 300 W | 58.4 x 36.8 x 14.4 | $102.85-107.26 | Sager 90 (Findchips). DigiKey regional pages list 35 to 38 | about 19-21 W, 93-94 % |
| Mornsun URF4812QB-200WR3 | 200 W | 61.8 x 40.2 x 12.7 | $162.82 | 1 (Findchips) | about 20-25 W; flat limit 7.5 C/W, so it needs help |
| XP QSB20048S12 | 200 W | 61 x 57.9 x 12.7 | $153-192 | 1-2 (search) | about 27 W, 88 % |
| XP QSB30048S12 | 300 W | 60.9 x 57.9 x 12.7 | about GBP 131 | 1 at RS, 17 at DigiKey UK (search) | about 37 W, 89 % |
| Bel VHB200W-Q48-S12 | 200 W | 61 x 57.9 x 13.2 | $251.95 | 0 | not read |
| Two smaller: Recom RP100-4812SFW/P | 2 x 100 W | not read | GBP 106 each | not confirmed | not read |
| Two smaller: Cincon CQB150W-48S12 | 2 x 150 W | 57.9 x 36.8 x 12.7 | $76-140 each | 0 at most sellers; 19 at Neutron | not read |

- **Pick: the 300 W Murata.** It is the only single supply found that runs the logic board, a full Jetson and both fans. It is also the smallest. **A 200 W supply cannot:** logic, Jetson and fans need 19.6 A against 16.7 A. 
- **Two smaller supplies:** Mornsun's sheet forbids joining outputs in parallel, so each would be its own 12 V. Two of these bricks did not fit in round 3.
- Its output shuts off at 26-34 A and stays off. It turns on when pin 2 is low (the old one was the other way round), so the board keeps it always on and Q_BRICK disconnects it.
- It needs 470 uF at its output: three 220 uF capacitors are fitted (528 uF at -20 %).
- **Heat path:** its metal top has four M3 holes. Aim for a plate or airflow. From Murata's graphs at 48 V in, 40 C: about 236 W at 100 LFM, 253 W at 200, 278 W at 300, 300 W at 400. Our largest budget is 289 W, so about 400 LFM or a metal path is needed. Nothing is designed.
- Pin data from Murata's datasheet MPQ0125V3NBMC.A02.D01, which covers the NBC part by name. The Mornsun part has the same pin positions, but its on/off pin works the other way and it is larger. Do not swap without checking the on/off pin (here it is wired always on).

## Isolation (from T2)

Port ground, shell and shield go to logic ground only. `verify.py` checks this and caught copies that broke it.

## Parts, stock on 2026-12-03

| LCSC | Part | Package | Class | Used | Stock | Price $ |
|---|---|---|---|---|---|---|
| C108964 | IPT015N10N5 | HSOF-8 | Extended | 1 | 38519 | 1.7568 |
| C11133 | TS5A23157DGSR | MSOP-10 | Extended | 2 | 12075 | 0.5408 |
| C111866 | LM4040AIM3X-2.5/NOPB | SOT-23 | Extended | 1 | 6481 | 0.8145 |
| C12891 | CL31A226KAHNNNE | 1206 | Basic | 2 | 3251128 | 0.074 |
| C13585 | CL31A106KBHNNNE | 1206 | Basic | 10 | 3199255 | 0.1062 |
| C14663 | CC0603KRX7R9BB104 | 0603 | Basic | 12 | 33924681 | 0.0051 |
| C14996 | SS210 | SMA(DO-214AC) | Basic | 1 | 748254 | 0.0313 |
| C1613 | CL10B332KB8NNNC | 0603 | Basic | 1 | 353432 | 0.0088 |
| C161692 | BM04B-GHS-TBT(LF)(SN) | SMD,P=1.25mm | Extended | 1 | 48166 | 0.3017 |
| C1620 | 0603B471K500NT | 0603 | Basic | 7 | 681549 | 0.0053 |
| C1622 | CL10B473KB8NNNC | 0603 | Basic | 1 | 1957975 | 0.0055 |
| C165948 | TYPE-C-31-M-12 | SMD | Extended | 2 | 368707 | 0.1872 |
| C20069138 | MMBTA42 | SOT-23 | Preferred | 2 | 247797 | 0.0287 |
| C21190 | 0603WAF1001T5E | 0603 | Basic | 1 | 32592821 | 0.0015 |
| C2155761 | TPS259827ONRGER | VQFN-24(4x4) | Extended | 1 | 2237 | 4.7671 |
| C22365661 | DLL-5569-16AW | Push-Pull,P=4.2mm | Extended | 1 | 840 | 0.5425 |
| C22765 | 0603WAF1201T5E | 0603 | Basic | 1 | 1714381 | 0.0028 |
| C22775 | 0603WAF1000T5E | 0603 | Basic | 3 | 14153080 | 0.0016 |
| C22859 | 0603WAF100JT5E | 0603 | Basic | 6 | 4634782 | 0.0015 |
| C22935 | 0603WAF1004T5E | 0603 | Basic | 2 | 4680643 | 0.0016 |
| C23162 | 0603WAF4701T5E | 0603 | Basic | 2 | 16623377 | 0.0016 |
| C23253 | 0603WAF8200T5E | 0603 | Basic | 2 | 565084 | 0.0016 |
| C23630 | CL10A225KO8NNNC | 0603 | Basic | 2 | 2637565 | 0.0082 |
| C240840 | 470531000 | Plugin,P=2.54mm | Extended | 2 | 44379 | 0.2011 |
| C25803 | 0603WAF1003T5E | 0603 | Basic | 8 | 15705312 | 0.002 |
| C25804 | 0603WAF1002T5E | 0603 | Basic | 9 | 51893112 | 0.0017 |
| C270826 | MS061WF100MT5E | 1206 | Extended | 2 | 1577 | 0.0395 |
| C2907032 | FRC0603F39R0TS | 0603 | Extended | 1 | 314263 | 0.0018 |
| C3013206 | FRC0603F6R20TS | 0603 | Extended | 1 | 158154 | 0.0019 |
| C31850 | 0603WAF2202T5E | 0603 | Basic | 2 | 1713269 | 0.0039 |
| C3662799 | TPS259470ARPWR | QFN-10(2x2) | Extended | 2 | 8090 | 1.4339 |
| C428722 | XT60PW-F | - | Extended | 1 | 56641 | 0.6457 |
| C43393306 | MPQ4242BGVE-0000-AEC1-Z | QFN-22(4x5) | Extended | 2 | 100 | 4.2198 |
| C46550469 | MA35V220M8X9 | SMD,D8xL9mm | Extended | 5 | 85552 | 0.2672 |
| C487184 | VMML1652A221MV | SMD,D12.5xL16.5mm | Extended | 1 | 2384 | 0.8424 |
| C5219036 | TPS25970ARPWR | VQFN-10-HR(2x2) | Extended | 1 | 2986 | 0.9407 |
| C528661 | CA-IS3020S | SOIC-8 | Extended | 1 | 10036 | 0.939 |
| C57112 | 0603B103K500NT | 0603 | Basic | 2 | 3361023 | 0.0103 |
| C626969 | EMC2302-1-AIZL-TR | MSOP-10 | Extended | 1 | 198 | 3.9166 |
| C64705 | CL10B224KB8NNNC | 0603 | Extended | 4 | 189041 | 0.0084 |
| C724881 | AR03BTB7500 | 0603 | Extended | 1 | 3975 | 0.1485 |
| C7420339 | BSS138 | SOT-23 | Preferred | 6 | 577599 | 0.0266 |
| C780205 | SRP1265A-4R7M | SMD,13.5x12.5mm | Extended | 2 | 1071 | 1.0193 |
| C783615 | TCA9534PWR | TSSOP-16 | Extended | 1 | 9598 | 0.6736 |
| C7955 | LM393DR2G | SOIC-8 | Basic | 1 | 233462 | 0.0574 |
| C81598 | 1N4148W | SOD-123 | Basic | 2 | 3763049 | 0.0123 |

The 12 V supply (MPQ0125V3NBC) is not on LCSC or JLC.

Added for the split: C22365661 DLL-5569-16AW, 2x8 4.2 mm right-angle plug, Extended, 840 in stock, $0.5425, checked 2026-12-02.
