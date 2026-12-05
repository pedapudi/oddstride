# Simplification review: power board (PDN) and logic board, v8.6

Baseline (v8.6 files): 375 fitted parts per set, 64 part types of which 49 are JLCPCB "Extended" (about $3 setup each), about $87.50 of parts per set. The isolated 12 V brick alone is $28.50.

Nothing here was simulated or built. Part counts come from the v8.6 netlists.

## Ranked changes

"Accept": nothing is lost. "Ask": the owner gives something up or must supply a fact.

| # | Change | Parts removed | Types removed | Cost effect | Function change | Risk | Evidence or arithmetic | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | Delete the two 65 W USB-C PD outlets on the PDN and their 24 V buck (`U_BUCK_24V_PDN`, `U_PDN_SW3526_1/2`, 3 inductors, 2 sockets) | 26 | 2 (SW3526, 10 mΩ) | −$4.60 per set, −$6 setup | No laptop or accessory charging from the PDN | Low | Two 60 W ports need 120/0.94/23.1 = 5.5 A from a 5 A part; inductor peak 5.8 A against 5.5 A saturation. The ports sit on motor ground, so any device that also has a data link to the logic side bridges the isolation. | Ask, recommend |
| 2 | Fix the board to the one battery (10S, 30–42 V): remove `SW_UVLO_RANGE`, `R_UV_M18_BYP`, the QS8 pads and every 5S, 12S and 14S setting. Wire the two pack inputs in series on the board with one fuse in the link between them | 2 plus the QS8 pads | 0 | Small | None. Removes the external series harness | Low | 5S peaks at 21 V; RS02 needs 24 V. The v8.6 inputs are in parallel and cannot make a series pack. One fuse in a series loop protects both packs. | Accept |
| 3 | Replace the ideal-diode controller plus LM5069 with one switch controller that has a built-in precharge driver and latch-off (TPS48111-Q1 class), driving back-to-back FET pairs and a resistor precharge path | About 3 net (5 out, 2 in), 4 against a corrected LM5069 design with precharge added | 1 | Neutral | Braking current returns to the battery while the switch is on, so the chopper works only after a trip or E-stop | Medium | LM5069 power limit is 338 W + 2.36 W/V = 437 W at 42 V, beyond one FET's safe area (10.4 A drawn, 9.6 A safe). A fully-on switch with a 10 Ω precharge resistor never runs the FETs partly on: 4.2 A peak, 1.85 J into the resistor for 2.1 mF. Same four FETs, same 2 mΩ path. | Ask (see owner item 2) |
| 4 | Supervisor: keep one MCP2518FD on the internal bus. Remove the second controller, the fifth ISO1042, both bus-bridging DIP banks and the CAN activity LED | 12 | 0 (1 with row 6) | −$2.90 | The supervisor reaches motors through the limb controllers, not directly. A board with no limb controllers can no longer drive motors | Low | Closing the bridge switches joins four buses into one unterminated star, which contradicts "four buses" and is unproven at 5 Mbps.  Frees supervisor pins D6 and D7 (used in row 8). | Ask, recommend |
| 5 | Feed the bus side of the four ISO1042 from the PDN 5 V housekeeping buck over the spare ground pin of the 10-pin CAN cable. Delete `U_CAN_ISO5V_SHARED` and its bulk capacitor | 2 | 1 | −$1.20, −$3 setup | None | Low | That side is already on motor ground. The module is wired backward, needs 40 mA minimum load (idle draw 20.5 mA), may give 4.25–5.75 V against 4.5–5.5 V allowed, and is the weakest isolation part (1500 V). Load is 4 × 73.4 = 294 mA of a 2 A buck. Cable drop: 0.294 A × 64 mΩ = 19 mV. Set that rail to 5.0 V. | Accept |
| 6 | One hybrid port per bus (4 XT30(2+2), not 8), keep the 4 XT60. The board is then always the bus end: fixed 120 Ω (one Basic resistor) per channel, no termination switches, no split capacitors | 17, plus 4 port fuses never added | 3 (60.4 Ω, 4.7 nF, DIP switch) | −$1.60, −$6 setup | A second motor chain on one bus needs a Y-cable or the motors' own pass-through port | Low to medium | Two ports per bus put the board mid-bus, where its termination must be off, and "off" in v8.6 still leaves 60.4 Ω + 4.7 nF on CAN_L (RC 284 ns against a 200 ns bit). Each XIAO has its own 120 Ω link, so the board's internal-bus terminator is redundant. | Ask |
| 7 | Remove the common-mode choke and PESD2CAN diode on all four motor CAN channels | 8 | 2 | −$1.06, −$6 setup | None intended | Medium | ISO1042 survives ±70 V on the bus and ±16 kV human-body ESD. PESD2CAN conducts above about 26 V, so a CAN-to-42 V short inside a hybrid connector destroys it; the transceiver alone survives. The choke is a 20 V USB part, wired rotated. | Accept after ESD test |
| 8 | Remove the fan controller. Put two fan headers on the logic board (12 V is there), PWM from D6, tach on D7 | 9 net | 1 (EMC2305) | −$1.70, −$3 setup | Speed control moves to firmware; 2 fans, not 4 | Low | The controller has 11 of 16 pins miswired. Heat at 40 A: 40² × 1.2 mΩ = 1.9 W per FET stage, 0.8 W in the shunt, about 15 W in the brick at full load. | Ask (fan count) |
| 9 | Remove `U_PDN_TEMP`. Use the INA238 die temperature sensor and its latched over-temperature alert | 1 | 1 | −$0.48, −$3 setup | Trip stays in hardware and becomes latched | Low | INA238: ±1 °C sensor, TEMP_LIMIT register, TMPOL flag, ALATCH bit. It sits at the shunt, between the FETs. TMP1075 un-trips at 75 °C and re-arms motor power by itself. | Accept |
| 10 | Remove pogo pins and headers for SWD, reset and boot (flash over USB with the module's own buttons), and the LiPo backup terminal | About 36 (19 pogo, 4 headers, 10 resistors, 2 buttons, 1 terminal) | 0 | −$2.00 | No on-board debug header; no backup battery input | Low | The backup never worked: display and CAN controllers run from a rail that dies with main power. Pogo reach is unproven (5 mm pin, about 11 mm gap). | Ask |
| 11 | Remove the two 15 W USB-C device ports, 5 V bank 2 and the second hub | About 27 | 0 | −$4.50 | Cameras plug into the computer | Low | Two 3 A ports on a 5 A bank. USB 2.0 ports cannot serve USB 3 depth cameras. The ESP32-C6 has no USB pads underneath, so the hub serves only four limb modules: one 4-port hub is enough. | Ask |
| 12 | Stop building odd values from few resistor lines. Basic parts have no setup fee: use one Basic 1% value per divider | 4 | 0 | Negligible | None | Low | Chopper divider 4 → 2 resistors; each 5 V feedback 3 → 2. | Accept |

All rows: about 145 of 375 parts (39%), 10 Extended types, $20 per set and $30 setup. Accept rows alone: 17 parts, 4 types.

## Owner must decide

1. **Which computer?** v8.6 feeds a Jetson Orin (120 W fused port) and an Orange Pi (3 A USB-C) at once. Loads total 171 W before losses against a 150 W brick. Jetson only: the upstream power switch and its fuse go, and one 5 V buck may be enough. Orange Pi only: the Orin port goes and a brick of about 50 W does the job at roughly half the price and heat. This is the largest cost lever.
2. **May braking current flow back into the packs?** If yes, row 3 applies and the brake resistor can be small. If the packs or their electronics refuse charge current, keep an ideal diode and size the resistor for all braking energy.
3. **Peak and continuous battery current.** In series, each pack connector carries the full current. XT60 is 30 A continuous, XT90 40–45 A. A different connector family for battery inputs also stops a battery being plugged into a motor port.
4. **Largest motor chain per port** (row 6). XT30(2+2) power pins are rated 15 A continuous, not 30 A.
5. **Wireless supervisor, or a fifth STM32C5?** A fifth STM32C5 has CAN-FD built in and removes the last MCP2518FD, the oscillator and one ISO1042. Wireless would then come from the computer.
6. **Sockets with pogo pins, or modules soldered down?** Soldering removes all 47 pogo pins and 15 socket strips but ends plug-in service.
7. **Keep the isolated brick?** A plain buck would save about $25 and 10–15 W of heat. Keep it: without it the CAN isolation protects nothing, and a failed buck switch would put 42 V on the computer.

## Do not remove

- Isolated 12 V brick, I2C isolator and the four limb ISO1042: together they form the one isolation barrier.
- Shunt, INA238 and PCA9536: current telemetry, software disarm, fault readback.
- Hardware E-stop loop into the switch controller.
- Two FETs in parallel per switch position: 30 A each at 60 A is 2.2 W; one FET would be 8.6 W.
- Chopper gate driver, freewheel diode and snubber. A comparator with a 4.7 kΩ pull-up switches a 118 nC gate in about 50 µs, which is roughly 24 mJ per edge at 48 V and 20 A.
- Bulk capacitors, input surge clamp, the 10 A computer fuse, USB ESD arrays, per-module Schottky diodes, the 1 kHz sync buffer.

## Too simple: parts to add

- Fuses: one battery fuse rated at least 58 V DC, one per motor port, one for the brick. v8.6 has none.
- A precharge path and a latched fault that needs a person to reset it.
- A clamp and a bleed resistor on the motor bus. Today an unplugged brake resistor lets the bus climb past 60 V.
- A chopper supply taken from the motor bus itself at 10–12 V (resistor, zener, capacitor) with an on-time or temperature limit. It then brakes with the master switch off, and the FET gets its rated gate drive (5.3 V today, 6 V minimum specified).
- A 10 kΩ pull-up on each ISO1042 TXD pin so an empty socket cannot hold a bus dominant.
- A rated load switch for computer USB power (the slide switch is rated 0.3 A and carries 3 A) and a proper USB-C source role.
- Datasheet capacitor values on every LM76005, a bypass capacitor at each IC, crystal pads for the hub, a reverse-safe enable on the housekeeping buck.

## Better architecture

**PDN.** Two keyed battery inputs in series with one link fuse, then the surge clamp, then one controller driving back-to-back FET pairs with shunt, resistor precharge, latch-off and the E-stop loop. On the motor bus: bulk capacitors, clamp, bleed, self-powered chopper, eight fused ports. Ahead of the switch: the brick, sized for the chosen computer, and one 5 V buck for telemetry and the CAN bus sides.

**Logic.** 12 V in, a fused computer output, one or two 5 V bucks and hubs, four limb sockets each with a fixed-terminated ISO1042, a supervisor with one CAN controller, two fan headers.

**Option worth a study.** Move the four ISO1042 onto the PDN, into the space the PD block frees. One 12-pin cable then carries four TXD, four RXD, SDA, SCL, 3.3 V and ground, replacing the 10-pin and 4-pin cables. The logic board loses its isolation gap entirely, and CAN pairs run straight from transceiver to motor port. Risk: eight 5 Mbps logic signals share one ground wire, which needs measurement first.

## What would prove it

- Row 3: measured motor input capacitance; SPICE of precharge, hard short and E-stop over tolerance and temperature; the controller datasheet (SLUSEE5) for latch-off and reverse-battery behaviour; live JLCPCB stock; a pack test showing charge current is accepted.
- Row 5: 5 V measured at each ISO1042 with all four buses dominant.
- Rows 6 and 7: eye diagram at 5 Mbps on the longest real harness with fixed termination and no choke; ±8 kV contact discharge at a motor connector; a deliberate CAN-to-42 V short.
- Rows 8 and 9: thermal run at continuous current with two fans; INA238 reading against a thermocouple on a FET tab.
- Row 10: all four limb modules flashed over USB through the hub with no debug probe; a sample socket-and-pogo stack measured for contact travel.
- Chopper: SPICE and bench test of full-speed braking with the switch open, checking bus peak, resistor temperature and behaviour with the resistor unplugged.
- Fuses: each must clear before its connector and wire overheat at the pack's short-circuit current.
