# Power board: changes from v8.6

**Status: not ready to order.** The checks and simulations pass. 20 items are not proven. Nothing is built. Stock is from 2026-12-02.

| | Round 3 | Round 4 and D24, D26 |
|---|---|---|
| Fitted parts | 265 | **271** |
| Special (Extended) part types | 43 | **43** |
| Main current | 60 A | **60 A** (copper heat not simulated) |
| Board | 130 x 135 mm, packing only | **170 x 160 mm is the smallest I would trust to route** (D26). 150 x 150 is the smallest that fits on paper |
| Height | 32.2 mm, before plugs | **About 35 mm stacked** with modules and right-angle plugs; one number is an estimate. About 58 mm if the logic board keeps vertical plugs |
| Parts price, one board | $76.28 without the supply | **$82.37 without, about $190 with** |
| USB-C, everything else at maximum | not guaranteed | **12.5 W on each port, 25 W in total, always** |

**Why 271 parts, not about 267:** 265, plus 6 for the fan electronic fuses and their resistors, plus 1 fan capacitor, plus 2 output capacitors the new supply requires, minus 3 from a simpler on/off circuit. No special type was added.

## D24. USB-C offers only what it can deliver

The branch always delivers at least 25.5 W. That is the worst case: lowest limit, lowest 12 V, 90 % efficient (the chip's chart, datasheet page 13, shows about 94 %). With a steady 12 V and 92 % it is 27 W, the figure in D24. Each port now offers **12.5 W: 5 V at 2.5 A, or 9 V at 1.38 A.** Together 25 W.

| Option | Total offered | Supported by the chip? | Cost in parts |
|---|---|---|---|
| **12.5 W on each port (drawn)** | 25 W | Yes, by one-time programming: each offer's current in 20 mA steps (register map, pages 34-35) | 0 net (4 resistors added, 4 capacitors removed) |
| 15 W on each port | 30 W | Yes | 0, but **over 27 W, rejected** |
| 15 W on one, 10 W on the other | 25 W | Yes, the same way | 0 |
| 27 W on one port, less on the other | changes | Only with both power-share pins programmed. An unplugged port still advertises the full amount (page 30, note 15), so the sum can pass 27 W. **Rejected** | 0 |
| Lower chip input voltage (under 9 V gives 15 W, page 28) | 30 W | Yes, but takes effect late, and needs an extra converter | about 10 parts |

**How it is made safe without software running:**

- Each chip is programmed **once**, before use. It then keeps its offers for good.
- **As delivered, both ports are off.** A bridged solder jumper (JP_PD1_OFF, JP_PD2_OFF) holds the chip's enable pin low. Cut it only after reading the chip back.
- The old-charger data wires (D+ and D-) are no longer connected, so a fast-charge request cannot raise the voltage. That removed four capacitors.
- Two test pads per port (with 100k pull-downs) let the chip be programmed on the board.

**Programming values (datasheet register map):** 0x00=0x01 (only the 9 V offer stays on), 0x03=0x7D (5 V, 2.50 A), 0x06=0x45 (9 V, 1.38 A), 0x16 bit 0=1 (1.5 A type-C), 0x20, 0x23, 0x25, 0x27 and 0x29=0x19 (12.5 W in every reduced mode), 0x21, 0x24, 0x26, 0x28 and 0x2A=0x80 (9 V only). Apply 12 V and use the maker's password and tool. **Not tried on a chip.**

**Correction:** earlier notes said tying the power-share pin low caps each port at 45 W. Figure 16 (page 30) shows it only acts after the first deal, so an unprogrammed chip first offers up to 60 W. The old design would have failed the owner's rule.

## T8. Fans

Each fan has its own electronic fuse (TPS259470A, 3.58 to 4.47 A), fed straight from the 12 V supply. A shorted fan is limited by its own fuse, so the other fan keeps its supply. (Read from the datasheet and the wiring; not simulated or bench tested.) The fans are not on the USB-C branch.

**Why not the plain 5 A fuse from before:** the new supply shuts off, and stays off, when its output passes 26 to 34 A. A shorted fan could shut off all 12 V before a plain fuse opens. I could not show that the fuse wins. This uses a part type already on the board, and drops the 5 A fuse type.

## T9. USB-C gives way first

USB-C has its own electronic fuse (2.45 to 3.05 A). Its offer (25 W) fits under the lowest limit, so it should not trip in normal use. The fans and the logic board are not behind it. When devices ask for more than that, only this branch is limited. The fans keep running.

| 12 V load | Amps |
|---|---|
| Logic board and Jetson, maximum (its own file) | 15.05 |
| Two fans at 3 A | 6.0 |
| USB-C, highest limit | 3.05 |
| **Total** | **24.1 of 25** |

**There is no hard limit on the whole 12 V supply.** The fans and USB-C are limited in hardware. The logic board is not: it only has a 15 A fuse. A short on the logic board can shut off the supply until power is cycled. Closing this needs a limiter on the logic board's own 12 V (its file, not this one).

With one faulty fan, everything else at maximum adds up to 25.6 A, just under the 26 A where the supply may shut off. With **both** fans faulty at once it is 27.0 A, which may shut it off. That case is not covered.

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

- **Pick: the 300 W Murata.** It is the only single supply found that runs the logic board, a full Jetson and both fans. It is also the smallest. **A 200 W supply cannot:** logic plus fans need 21.1 A against 16.7 A. The logic board file recommends a second supply instead; that is a choice for the owner.
- **Two smaller supplies:** Mornsun's sheet forbids joining outputs in parallel, so each would be its own 12 V. Two of these bricks did not fit in round 3.
- Its output shuts off at 26-34 A and stays off. It turns on when pin 2 is low (the old one was the other way round), so one transistor replaces four parts.
- It needs 470 uF at its output: three 220 uF capacitors are fitted (528 uF at -20 %).
- **Heat path:** its metal top has four M3 holes. Aim for a plate or airflow. From Murata's graphs at 48 V in, 40 C: about 236 W at 100 LFM, 253 W at 200, 278 W at 300, 300 W at 400. Our largest budget is 289 W, so about 400 LFM or a metal path is needed. Nothing is designed.
- Pin data from Murata's datasheet MPQ0125V3NBMC.A02.D01, which covers the NBC part by name. The Mornsun part has the same pin positions, but its on/off pin works the other way and it is larger. Do not swap without changing Q_ISO_ON.

## D26. Size, height and openings

**Size (packing study only, not a layout):** parts 1.5 mm apart, 8 mm isolation band, right-angle plugs at the edges and facing out with 2.5 mm beside them, all 14 through-hole plugs placed first.

| Board, mm | Result |
|---|---|
| 130 x 135 | 24 parts left over |
| 150 x 150 | Fits with signal terminals moved inside; 76 % full. Too tight for 60 A copper |
| 160 x 160 | Fits with signal terminals moved inside; 67 % full |
| **170 x 160** | **Fits with every connector on an edge; 63 % full. Smallest I would trust to route** |

**Plugs stick out:** a mated right-angle pair is 27.6 mm long, so 9.4 mm of plug lies past the edge, plus about 15 mm for the wire bend (my estimate). Allow 25 mm past every edge that has plugs, or openings there. Without openings, about 220 x 210 mm is needed.

**Edges (placement plan):** the twelve motor plugs need two edges, north and south, 6 each (about 110 mm per edge). East: 12 V plug, two USB-C, two fans. West: battery wires, brake terminal.

| Edge | Needs an opening or 25 mm of space |
|---|---|
| North and south | Motor plugs |
| East | 12 V plug. **USB-C needs a wall opening on this side**, for users to reach it |
| West | Battery wires (8 AWG) and brake terminal |

**Height stack, with 12 mm between the boards:** 2.5 (parts under the power board) + 1.6 + 12 + 1.6 + 11.7 (module socket, worst case) + 4.5 (module with its connector) = **33.9 mm, call it 35**. The 4.5 is an estimate: it comes from a different XIAO board (ESP32-C3, measured by a hobbyist). A strap goes over the module. The fan plug and other top-entry plugs are not measured. Add the wire bend and the 15 mm past the module's USB end (logic board notes). The tallest single part on the power board is the brake terminal, 21.45 mm, outside the logic board.

With the logic board's plugs kept vertical (16.0 body, about 9.4 more for the mating half, about 15 for the wire), the stack is **about 58 mm**. Right-angle plugs there are strongly advised.

Heights from the datasheets: XT60PW-M 8.7, XT60PW-F 8.1, XT30PW 5.2, KF128 8.8, KF950 21.45, fan header pins 10.0, supply 14.4 +/- 0.5, bulk capacitors 16.5, USB-C coil 6.5. The logic board needs right-angle plugs. Not my file.

## USB-C power choices (from T1, updated)

| | (a) From the isolated 12 V, **drawn** | (b) From the battery | (c) A larger isolated supply |
|---|---|---|---|
| One port alone | 12.5 W | up to 60 W with an added 60 V stage (estimate) | 45 W |
| Both ports, everything at maximum | **25 W in total, always** | not worked out | needs about 350 W; not searched |
| Voltages | 5 and 9 V | depends on the chip | same as (a) |
| Parts and stock | 49 parts; chip 100 in stock | more parts; not searched | a supply above 300 W; not searched |
| Heat | about 1 W per port at 12.5 W (estimate) | more | more |
| Data cable to the logic board | safe: all on logic ground | **joins motor ground to logic ground** | safe |

Option (b) is rejected for the grounding reason. The caps are set by one-time programming, not by software.

## Isolation (from T2)

Port ground, shell and shield go to logic ground only. `verify.py` checks this and caught copies that broke it.

## Plug margins (from T6)

XT60 motor ports are now 2.33x, from the right-angle parts' own sheets. Still below 2x: 12 V plug 1.99x (15.05 A on 30 A), battery plug 1.83x, brake terminal 1.6x, XT30 motor plugs and fan plugs 1.33x. The fan-plug 4 A rating is from a search summary. XT30 ports reach 2x if limited to 7.5 A.

## Proof: old round 3 files against the new checks

Run on a copy of the round 3 files, the new `verify.py` fails. The two fan rules are among the failures, "each fan has its own limit" and "USB-C and fans do not share a limit". The unchanged copy of the current files passes and 29 broken copies are caught.

## Checks I changed this round

- **Replaced:** "USB-C must run one 45 W port" and its 15 W floor are gone. The new check is stricter in the direction that matters: the two ports may not offer more than the branch can deliver. Today's netlist before this change fails it (60 W offered per port, 120 W in total).
- **Changed:** the "both fans faulty" sum is OPEN, not a pass. I wrote it earlier this round as a pass; the new logic numbers would fail it. "One faulty fan" is checked and passes.
- The logic board amps are read from its file. A change there makes this check fail, so someone must look.

## Round 2 answers (older; the sections above win)

### R1. Main current

The board is sized for **60 A all day**. It allows 60 A for 10 s bursts too. The trip is about 72 A (67 to 76 A). Bridging solder pads `JP_LIMIT` raises it to about 88 A (82 to 92 A). **Raise it only after the heat test.** No part is swapped.

Each limit by itself:

| Limit | Value | Against 60 A |
|---|---|---|
| Pack (not a board limit) | 30 A all day, 60 A for 10 s | D21, unproven |
| Battery plug in the cable | 110 A claimed | 1.83x; target 2x, **below target** |
| Battery pads | soldered, no contact | not simulated |
| Fuse 0881100.UR | 100 A x 0.75 = 75 A; about 67 A at 70 C | 1.25x, 1.12x hot |
| Shunt | 6 W part, 1.8 W used | 3.3x |
| Main FETs (2 + 2) | 243 A each, hot | 4x |
| Copper and vias | not simulated | unknown |

| Level | What it takes | What is lost |
|---|---|---|
| 30 A | 60 A fuse | half the motor power |
| **60 A** | **this board** | plug margin is 1.83x |
| 100 A | 125 A fuse gives 94 A (only 5 in stock, $31.90). 150 A is needed for 100 A all day; the only one found is an unchecked copy. Needs two battery plugs, since one gives 1.1x | about 2.8x the heat in FETs and fuse (about 10 W to 28 W) |

100 A is not cheap, so it is not done.

**The fuse is slow at small overloads.** By eye from its curve: about 10 s at 200 A, and more than 100 s near 165 A. A pack that feeds a short for 14 to 17 s may not blow it if the current is low. The main switch turns off in about 2 us; the fuse is the backup if the switch fails shorted.

### R2. Board size

Packing of real part outlines, both sides, small parts under. It ignores routing and edge rules, so it is the **lowest** possible size, not a placed board. Tinfox's whole electronics space is 130 x 135 x 32 mm, and the logic board must share it. **This board does not fit it**, even at 130 x 135 mm.

| Gap between parts | Everything | Without the 24 V supply |
|---|---|---|
| 1 mm | 130 x 145 mm | 130 x 135 mm |
| 2 mm | 150 x 150 mm | 130 x 135 mm |

Area of each block (mm2):

- USB-C and 24 V supply: 4134
- 12 V supply and isolation: 3266
- Motor ports: 1943
- Battery input: 1274
- Precharge: 948
- Brake: 887
- Motor rail: 713
- Main switch: 607
- 5 V and master switch: 577
- Start/stop logic: 565
- Fans: 339
- Monitor: 245
- Mounting holes: 196
- CAN plug: 114

Height: see T4 (the 32 mm claim here was wrong).

### R3. Start/stop block: 59 to 50 parts

- 3 LM393 comparators, not a chain of single transistors. One CJ431 gives a 2.5 V reference (Basic part).
- The remaining parts do: E-stop loop and cutoff, middle-wire check (the safety check for a weak pack), over-voltage, precharge window, rail-ready check, latch, and status.
- One controller (TPS48111) now does the current limit, short-circuit trip and FET drive that LM5069 plus extras did.
- A microcontroller could do this in about 25 parts. It was rejected because it puts safety in unchecked software. **Owner option.**

### R4. USB-C

**MPQ4242B** (C43393306): $4.22, 100 in stock. Same two 60 W ports, 24 V supply kept. Wider input range than SW3526. It needs a 4.7 uH inductor and capacitors per port, so 46 parts. Low stock: buy early. A near match, C26948529, had 270.

### R5. Margins against the D3 target

`verify.py` now fails a row only if a hard limit is broken. A row below target is marked `BELOW_TARGET` and listed as open. Below target: battery plug 1.83x; brake and 12 V plugs 1.6x; motor plugs (both kinds) and fan plugs 1.33x. Target is 2x for contacts, 1.5x for FETs. They need owner approval or bigger plugs.

### R6. Simulations (`sim.py`, uses the real `parts.csv` and `netlist.csv`)

All 126 checks pass. No SPICE run of the old LM5069 was made; its rejection rests on arithmetic.

| Case | Result |
|---|---|
| Hard short while running, 48 combinations (30/42/58.8 V) | FET heats 10 K (worst bound 38 K, limit 57); 530 A; FET sees 69 V of 100 |
| Short at turn-on | FET heats 12 K |
| Precharge, 0.4 and 4 mF, 0 and 0.48 A standby | ready in 63 ms at worst, window at least 70 ms |
| Precharge into a short | precharge FET heats 11 K; resistor gets 48 J |
| Start, stop, E-stop, trips, weak and over-voltage batteries | correct at 33, 42, 58.8 V and at 30 V after a 36 V start |

Not covered: the real FET chip, trace inductance, board heating. The short model is ours. A fresh start at 30 V is refused; the board must start at 33 V or more. **Wait 20 s after power-on before arming**, or the board refuses to start (safe).

The simulations found two faults that the old checks missed: the board turned off at 30 V (arm resistor now 1M), and a weak signal to the switch (R_RUNB_PU now 100k).

## Logic board comparison (CAN and isolator)

- Five CAN chips need 367 mA. The limiter is now **TPS2553** with 56k: 0.42 to 0.52 A. That is 14 % above 367 mA at worst.
- 5 V is 4.84 V at our plug (logic board asks 4.75) and 4.74 V at the far end, all five chips sending.
- Highest limit plus 65 mA of local load is about 0.59 A, under the 0.6 A allowed. No regulator change. Cost: about $0.40.
- `verify.py` reads `../logic`: counts CAN chips, compares cable pins 1 to 10, the telemetry plug, 12 V pin 1 and isolator sides. All agree.

## What each added part is for

| Added | Fixes |
|---|---|
| TPS48111, IPT015N10N5, shunt and fuse | LM5069 could not protect 60 A; its power limit was too imprecise |
| Second LM393 half, CJ431 | over-voltage and the missing 10S/14S logic |
| C_HS_BST 1 uF (was 470 nF) | too little charge for three FETs |
| R_HS_G1 and G2, 22 ohm | 99 V spike on the main FETs |
| 4 precharge resistors, linear FET (IPB017N10N5LF) | start time and half-on heat |
| R_HS_IWRN2, JP_LIMIT | adjustable limit (D21) |
| Local copies of 8 footprints | KiCad tool rejects unnumbered pads; paste windows folded into the pad |

Removed: LM5069, XT90, IRFR5410, SW3526, SY6280, SS210, BSS123 at the precharge switch.

## Interface

- CAN pin 9 is now +5 V (0.42 to 0.52 A). Pin 10 stays CAN_ISO_GND.
- Fan chip address is 0x2E (was 0x4D). Firmware must set push-pull, inverted PWM and the watchdog.
- IO chip: IO0 soft disarm, IO1 brake active, IO2 armed (read through a divider), IO3 fault (was power good).
- The monitor reads battery voltage, not motor-rail voltage.
- Battery plug: none. Solder 8 AWG wires; the plug is in the cable.
- **Logic board should change its three vertical XT60 plugs to right-angle (T11).** Its PCB is not touched here. Plug order and pin order are unchanged; this board's 12 V plug is now XT60PW-F (female), mating the same XT60 male.
- **Logic board's own 12 V is not limited.** A short there can shut the supply off (T9).
- 12 V supply on/off is now active-low at the supply (Q_ISO_ON); the master enable signal is the same.

## Motor need

If **every motor is at its rated point at once**, 70 % efficient, 36 V: 12 RS02 108 A; 8 RS04 + 4 RS03 100 A; 4 RS03 + 8 RS06 70 A; 6 RS04 + 4 RS03 + 2 RS02 101 A. **NOT VERIFIED.** One board gives 55 to 86 % of that.

## Battery points

- **14S:** the brake may wait 2.9 % above the battery. At 57.5 V that is at most 59.1 V. At 58.8 V it is 60.5 V, over the 60 V motor limit. Charge to 57.5 V or less. EGO's published 56 V is inside this.
- **Weak pack:** in the worst corner the middle-wire check stops before either pack falls below 12.5 V (2.5 V per cell, our assumption). It sees packs, not single cells.
- **Mixed 12 and 8 Ah:** the small pack empties first and the check stops the robot early. It is safe only as far as this check goes.
- **Pack removed or shuts off under load:** the battery diode blocks, motors feed only the rail, and the brake turns on because the battery reading falls. The clamp catches what is left. The size of that surge is not proven.
- **Pack that never shuts off:** undervoltage and fuses are the only protection. The low-voltage cutoff removes motor power but the converters and their standby load stay connected. Unplug for storage.
- **Each pack needs its own fuse in the harness**, and the middle wire a 1 A fuse. The board cannot give per-pack fuses.
- **Short-circuit current** of two packs is taken as 1.0 to 1.4 kA: NOT VERIFIED. The 100 A fuse breaks 1500 A at 75 V. The 20 A converter fuse (500 A at 72 V) may not.
- **Two packs in parallel** would need one ideal diode per pack. Not built.

## Owner decisions

| # | Question | Default |
|---|---|---|
| 1 | USB-C offer: 12.5 W each (drawn), or 15 W and 10 W | 12.5 W each |
| 1b | Put a 12 V limit on the logic board? It is the only unlimited branch | Yes |
| 1c | Second 12 V outlet here, as the logic board wants two plugs? Today a Y cable joins them | Add |
| 2 | 12 V supply: Murata 300 W. A live seller check is needed before buying | Murata |
| 3 | Chassis: about 170 x 160 mm board, 35 mm stack, right-angle plugs on the logic board, openings as listed (D26) | Yes |
| 4 | Heat path for the supply (plate on its four M3 holes, or about 300 LFM) | Needs one |
| 5 | Buy early: USB-C chip 100, battery fuse 162 ($10.03) | Yes |
| 6 | 14S charge limit 57.5 V | Yes |
| 7 | Plug margins below 2x (T6) | Accept or use two plugs |
| 8 | Trip 72 A, or 88 A after the heat test | 72 A |
| 9 | More than one board for heavy robots | Measure first |
| 10 | 1 oz inner copper; USB ESD parts not added | Yes |
| 11 | Microcontroller for start/stop | No |

## Cost

Extended 43 (v8.6: 33), Preferred 2 (0), Basic 40 (9). Setup: about $132 (Economic) or $129 (Standard, needed for two sides). Parts $82.37 per board without the supply; about $190 with the Murata supply at $107.26.

## Review findings

Every finding was treated as a claim. **Fixed** = corrected here.

| Finding | Result |
|---|---|
| claude C1, codex P04, neon C-01 (cutoffs 2x wrong) | Fixed |
| claude C2, codex P01, neon C-02 and M-04 (wrong parts) | Fixed; every code re-read live |
| claude C3, codex P02, neon C-03 (battery short) | Fixed: throw 3 is open |
| claude C4, codex P03, neon C-11 (no fuse) | Fixed, harness fuses still needed |
| claude C5, codex P07, neon C-07 (brake always on) | Fixed; 14S above 57.5 V left for owner |
| claude C6, codex P05, neon C-06 (startup) | Fixed by precharge; FET safety now simulated, not bench-tested |
| claude M1, codex P09, neon C-10 (master) | Fixed for motor power; battery drain remains |
| claude M2, M6, codex P06, neon C-12 (clamp) | Fixed in part: 100 V parts, clamp both sides; surge is an estimate |
| claude M3, neon C-09 (reversed battery) | Fixed: diode controller with protected ground; not tested |
| claude M4, codex P08, neon C-04 (fan pins) | Fixed |
| claude M5, neon m-02 (power returns by itself) | Fixed: latch |
| claude M7 (battery plug fits motor port) | Fixed: battery is soldered, so it cannot fit a motor port |
| claude M8, codex P10, neon C-08 and M-01 (24 V) | Fixed: isolated 24 V, 128 W of 150 W; 12 V overload left for owner |
| claude M9 (5S) | Rejected: 5S is out of the range |
| claude M10, neon M-03 (ratings) | Fixed; see `switch_ratings.csv` |
| codex P11 (LEDs) | Fixed; red and green halves unconfirmed |
| codex P12, neon M-07 (isolation rating) | Confirmed: 2250 VDC and 3750 Vrms. Accepted |
| codex P13, neon M-08 (missing capacitors) | Fixed |
| neon C-05 (isolator level) | Fixed |
| neon M-02 (USB ground) | Fixed, except USB ESD parts: **not added**, left for owner |
| neon M-05 (brake gate) | Fixed: about 14 V |
| neon M-06 (LM74700) | Part removed |
| neon m-01, m-03, m-04 | Fixed; the USB-C chip is now MPQ4242B, 60 W |
| claude m1-m9 | Covered by the new circuit where the part still exists; **not checked one by one** |

ROUND1: A1 done, A2 done except one extra series resistor on the brake divider, A4 done, A5 done as a thermostat contact in the E-stop loop (no on-time limit, because a hot resistor is the real danger), A6 done.

## Corrections made in round 2

These were mistakes in this redesign's own work, now fixed. The boost-capacitor check used a 0.8 factor that hid a real failure. One precharge limit was loosened by 5 %. A CAN allowance was cut from 50 to 20 mV. Two checks were deleted. One heat result used the wrong FET's name and too few points. A formula left out a resistor, so the 30 V limit was wrong. Short runs began at 0 A, not 60 A. Each is now checked or simulated. Nine deliberately broken copies of the board were all caught by `verify.py`.

## Not proven

1. The 20 OPEN lines printed by `verify.py`.
2. Real FET heat, copper heat, resistor pulse (364 W for 132 ms, no published rating), and the surge. Bench test.
3. The FET and fuse curve values were read by eye.
4. XT30(2+2) right-angle pin positions, XT60 hole size and the XT60PW-F board layout (no maker drawing), LED colors, and the MPQ4242B, 22-pad and D8 capacitor footprints: check the first parts.
5. Battery plug 110 A is a maker's claim.
6. FET heat needs a heatsink; none is designed.
7. Comparators are rated 0 to 70 C. Keep them away from hot FETs.
8. Minimum order: UCC27517 31.

## Parts, stock on 2026-12-02

| LCSC | Part | Package | Class | Used | Stock | Price $ |
|---|---|---|---|---|---|---|
| C10168 | SMDRH105R-101MT | SMD,10.4x10.3mm | Extended | 1 | 1544 | 0.1878 |
| C108964 | IPT015N10N5 | HSOF-8 | Extended | 5 | 38640 | 1.7568 |
| C122538 | RT0603BRD07100KL | 0603 | Extended | 7 | 1180260 | 0.02 |
| C12891 | CL31A226KAHNNNE | 1206 | Basic | 4 | 3278187 | 0.074 |
| C13585 | CL31A106KBHNNNE | 1206 | Basic | 12 | 3242890 | 0.1062 |
| C14663 | CC0603KRX7R9BB104 | 0603 | Basic | 19 | 34931414 | 0.0051 |
| C14996 | SS210 | SMA(DO-214AC) | Basic | 1 | 755947 | 0.0313 |
| C15849 | CL10A105KB8NNNC | 0603 | Basic | 5 | 14924622 | 0.0087 |
| C1588 | CL10B102KB8NNNC | 0603 | Basic | 2 | 7447020 | 0.0054 |
| C1613 | CL10B332KB8NNNC | 0603 | Basic | 1 | 355289 | 0.0088 |
| C161692 | BM04B-GHS-TBT(LF)(SN) | SMD,P=1.25mm | Extended | 1 | 49645 | 0.3014 |
| C1620 | 0603B471K500NT | 0603 | Basic | 6 | 694842 | 0.0053 |
| C165948 | TYPE-C-31-M-12 | SMD | Extended | 2 | 367349 | 0.1872 |
| C17558994 | TPS48111LQDGXRQ1 | VSSOP-19 | Extended | 1 | 7701 | 3.4037 |
| C187558 | 0456030.ER | SMD,10.1x3.1mm | Extended | 1 | 1995 | 0.9374 |
| C19077482 | 1SMA4744A | DO-214AC(SMA) | Preferred | 3 | 83532 | 0.0564 |
| C19268030 | XT30PW(2+2)-M.G.B | - | Extended | 8 | 33523 | 0.6179 |
| C20069138 | MMBTA42 | SOT-23 | Preferred | 3 | 248797 | 0.0287 |
| C22765 | 0603WAF1201T5E | 0603 | Basic | 1 | 1348740 | 0.0024 |
| C22775 | 0603WAF1000T5E | 0603 | Basic | 3 | 12830184 | 0.0016 |
| C22807 | 0603WAF1503T5E | 0603 | Basic | 2 | 696372 | 0.0016 |
| C22809 | 0603WAF1502T5E | 0603 | Basic | 3 | 2472403 | 0.0033 |
| C22843 | 0603WAF1501T5E | 0603 | Basic | 1 | 2030466 | 0.0016 |
| C22859 | 0603WAF100JT5E | 0603 | Basic | 12 | 4672559 | 0.0015 |
| C2286 | KT-0603R | 0603 | Basic | 2 | 7976295 | 0.0077 |
| C22935 | 0603WAF1004T5E | 0603 | Basic | 5 | 4757668 | 0.0016 |
| C22961 | 0603WAF2203T5E | 0603 | Basic | 2 | 759834 | 0.0015 |
| C23018 | 0603WAF3901T5E | 0603 | Basic | 1 | 594891 | 0.0016 |
| C23162 | 0603WAF4701T5E | 0603 | Basic | 6 | 17103191 | 0.0017 |
| C23206 | 0603WAF5602T5E | 0603 | Basic | 1 | 449656 | 0.0016 |
| C23212 | 0603WAF6801T5E | 0603 | Basic | 1 | 974616 | 0.0022 |
| C23253 | 0603WAF8200T5E | 0603 | Basic | 2 | 577809 | 0.0016 |
| C23260 | 0603WAF9101T5E | 0603 | Basic | 3 | 387597 | 0.0031 |
| C23345 | 0603WAF220JT5E | 0603 | Basic | 2 | 6093795 | 0.0014 |
| C23352 | 0603WAF2402T5E | 0603 | Basic | 2 | 703953 | 0.0015 |
| C23630 | CL10A225KO8NNNC | 0603 | Basic | 2 | 2706507 | 0.0079 |
| C240840 | 470531000 | Plugin,P=2.54mm | Extended | 2 | 44710 | 0.2011 |
| C25803 | 0603WAF1003T5E | 0603 | Basic | 8 | 15912871 | 0.0026 |
| C25804 | 0603WAF1002T5E | 0603 | Basic | 10 | 37290812 | 0.0017 |
| C25819 | 0603WAF4702T5E | 0603 | Basic | 1 | 5071671 | 0.0036 |
| C2688883 | PCA9536D,118 | SO-8 | Extended | 1 | 1766 | 1.0488 |
| C270826 | MS061WF100MT5E | 1206 | Extended | 2 | 1637 | 0.0395 |
| C28233 | CL21B104KCFNNNE | 0805 | Basic | 5 | 3559932 | 0.0157 |
| C2864837 | INA237AIDGSR | VSSOP-10-0.5mm | Extended | 1 | 10950 | 1.842 |
| C2870250 | TMP1075DSGR | WSON-8-EP(2x2) | Extended | 1 | 392 | 0.5228 |
| C2942719 | MBRB30100CT | TO-263 | Extended | 2 | 850 | 0.4278 |
| C3113 | CJ431 | SOT-23 | Basic | 1 | 211805 | 0.0345 |
| C3165840 | 0881100.UR | SMD,11.2x10mm | Extended | 1 | 162 | 10.0323 |
| C31850 | 0603WAF2202T5E | 0603 | Basic | 7 | 1733669 | 0.0039 |
| C3289286 | IPB017N10N5LFATMA1 | TO-263-7 | Extended | 1 | 945 | 4.364 |
| C33178 | 25121WJ0472T4E | 2512 | Extended | 2 | 31913 | 0.0258 |
| C3411405 | KNP5WSJR-73-10R | Plugin,D6.5xL17.5mm | Extended | 4 | 4067 | 0.1249 |
| C34355 | LM5017MRX/NOPB | SOIC-8-EP | Extended | 1 | 11844 | 1.7371 |
| C3662799 | TPS259470ARPWR | QFN-10(2x2) | Extended | 3 | 8800 | 1.4339 |
| C381466 | FS32X475K101EGG | 1210 | Extended | 6 | 30348 | 0.1816 |
| C4190 | 0603WAF2201T5E | 0603 | Basic | 3 | 3076587 | 0.0018 |
| C4216 | 0603WAF3302T5E | 0603 | Basic | 2 | 2474126 | 0.0018 |
| C42371726 | 5.0SMDJ60CA | SMC(DO-214AB) | Extended | 4 | 9037 | 0.4392 |
| C428722 | XT60PW-F | - | Extended | 1 | 56796 | 0.6457 |
| C431547 | SK12D07VG3 | 插件,8.7x4.4mm | Extended | 2 | 63409 | 0.0336 |
| C43393306 | MPQ4242BGVE-0000-AEC1-Z | QFN-22(4x5) | Extended | 2 | 100 | 4.2198 |
| C44480 | 0451015.MRL | 2410 | Extended | 8 | 23568 | 0.247 |
| C46550469 | MA35V220M8X9 | SMD,D8xL9mm | Extended | 5 | 85560 | 0.2672 |
| C469426 | ASR-M-3-0.5F | 2512 | Extended | 1 | 126231 | 0.2662 |
| C473393 | LM5050MKX-1/NOPB | TSOT-23-6 | Extended | 1 | 35456 | 0.8096 |
| C474920 | KF128-2.54-2P | Plugin,P=2.54mm | Extended | 3 | 10190 | 0.2311 |
| C475106 | KF950-9.5-2P | Plugin,P=9.5mm | Extended | 1 | 1401 | 0.2188 |
| C487184 | VMML1652A221MV | SMD,D12.5xL16.5mm | Extended | 4 | 2382 | 0.8424 |
| C495732 | BM10B-GHS-TBT(LF)(SN) | SMD,P=1.25mm | Extended | 1 | 12047 | 0.3535 |
| C513565 | RT0603BRD074K7L | 0603 | Extended | 4 | 184980 | 0.0261 |
| C528661 | CA-IS3020S | SOIC-8 | Extended | 1 | 11643 | 0.939 |
| C55266 | TPS2553DBVR | SOT-23-6 | Extended | 1 | 33775 | 0.5408 |
| C57112 | 0603B103K500NT | 0603 | Basic | 2 | 3437785 | 0.0103 |
| C626969 | EMC2302-1-AIZL-TR | MSOP-10 | Extended | 1 | 203 | 3.9166 |
| C64705 | CL10B224KB8NNNC | 0603 | Extended | 4 | 210585 | 0.0084 |
| C7250 | 0603WAF1005T5E | 0603 | Basic | 1 | 678848 | 0.0022 |
| C780205 | SRP1265A-4R7M | SMD,13.5x12.5mm | Extended | 2 | 1071 | 1.0193 |
| C7955 | LM393DR2G | SOIC-8 | Basic | 5 | 232839 | 0.0586 |
| C81598 | 1N4148W | SOD-123 | Basic | 2 | 3823852 | 0.0123 |
| C8545 | 2N7002 | SOT-23 | Basic | 4 | 5423197 | 0.0151 |
| C9196 | 1206B102K202NT | 1206 | Basic | 2 | 1794648 | 0.0155 |
| C95204 | RT0603BRD0710KL | 0603 | Extended | 2 | 1992937 | 0.023 |
| C98732 | XT60PW-M | - | Extended | 4 | 131951 | 0.5867 |
| C99395 | UCC27517DBVR | SOT-23-5 | Extended | 1 | 222 | 0.2991 |
| C99552 | 0456020.ER | SMD,10.1x3.1mm | Extended | 5 | 623 | 0.6965 |

The 12 V supply (MPQ0125V3NBC) is not on LCSC or JLC.
