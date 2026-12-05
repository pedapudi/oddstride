# Logic board decisions

Same columns as `../DECISIONS.md`. Priority: safety, works at worst case, ease of use, fewer types, cost, size.

| ID | Decision | Source | Reopen if |
|---|---|---|---|
| L1 | Modules plug into 8.5 mm sockets with 12.5 mm contacts, held by a hand-opened strap through two slots. Rejected: cable tie (needs a cutter), weaker contacts (stock 166),: soldering flat (no service), 5 mm contacts (miss by 6 mm), short sockets with 8.5 mm contacts (pins must be trimmed, weak press) | evidence. Plug-in modules were asked for; this method is not an owner choice | sample test fails, or contact stock runs out |
| L2 | Bus joining in copper with jumper headers; 1 Mbit/s while joined. Every far-end plug is 240 ohm and the jumpers set the rest. Rejected: DIP switches (25 mA), joining in logic (replies collide), 120 ohm far ends (30 ohm when all are joined) | evidence. Bus joining was asked for; this method is not an owner choice | bench test allows more, or a driver cannot cope |
| L3 | Board end 120 and 220 ohm in parallel, moved out of circuit by the same shunt that joins the bus. Rejected: split pair with 4.7 nF, one 82 ohm 1206 (Extended type) | evidence (A3) | EMC test needs a split end |
| L4 | CAN-side 5 V over the cable, 22 uF at the connector. Rejected: isolated supply (A1), no capacitor (0.2 V dip) | evidence (A1) | power board cannot hold 4.75 V at 0.37 A |
| L5 | Backup cell feeds the module; display, link and CAN controllers run from the module's 3.3 V. Rejected: second supply, diode OR | evidence. A working backup battery was asked for; this method is not an owner choice | module 3.3 V cannot carry 62 mA more |
| L6 | Single USB-C cable; mode slide carries signals only. Bank 2 set to 5.07-5.22 V for cable loss. Rejected: second cable, a USB-PD chip (both ends would need one) | provisional. One cable was asked for; this method is not an owner choice | bench test shows no host role |
| L7 | Supervisor ESP32-S3 only. Rejected: ESP32-C6 (shorts 3.3 V to USB D+) | evidence | a footprint without that pad |
| L8 | **Replaced by L22.** Both USB-C data ports 15 W | D29 | see L22 |
| L9 | **Replaced by L23.** Jetson port 65 W by limiter; its fuse and plug removed | D28, D30 | see L23 |
| L10 | Replaced by L32: the board is now 110 x 112 mm. Old text: board 110 x 95 mm. All wires connect with a patched tool; power copper and USB pairs are not finished. Rejected: 100 x 90 (leaves 41 pads unreached with the old files), 105 x 90 (connects, but no room kept to widen power copper) | provisional | power copper done at a smaller size |
| L11 | AO3400A for all small transistors, one resettable fuse, no electrolytic. Rejected: separate parts per use | cost | a rating fails |
| L12 | TJA1051T/3 on the internal bus. Rejected: isolated part where there is no barrier, MCP251863 (new type) | evidence | stock ends |
| L13 | Copper crosses the gap only at the five `U_CAN_ISO` and `C_Y_ISO1`, 2.6 mm at the capacitor. Rejected: claiming 3000 or 5000 V | evidence | EMC test shows the capacitor is not needed |
| L14 | Two BSS138 open the supervisor's USB wires when 5 V is off. Rejected: AO3400A (630 pF is too much), firmware only (fails on a sudden loss) | evidence (round 2) | signal test fails |
| L15 | RGB data through a BSS138 and a 1k pull-up to 5 V, inverted. Rejected: direct drive (2.64 V against 3.12 V) | evidence (round 2) | none |
| L16 | One USB-C connector at 1.67x. Rejected: none exists above 5 A | evidence | owner rejects it |
| L17 | Right-angle XT60PW plugs for all 12 V, inputs male, output female. They save height; the modules now set the height. Rejected: vertical plugs (about 29 mm plus wire) | evidence (round 3) | a plug is too loose or too hot |
| L18 | Fast USB pairs keep the pair rule; slow USB (12 Mbit/s) and CAN nets do not, because their runs are short and have branches. Rejected: pair rule on nets with three pads (the tool cannot route it) | evidence (round 3) | signal test fails |
| L19 | Extra vias beside supply pins, and vias kept off seven spots that took too much current. Rejected: 0.5 mm holes (made no difference) | power check (round 4) | a re-layout gives more room |
| L20 | **Done.** One 12 V input, 2.2x contact margin at 13.6 A | D30, provisional | owner asks, or a proven fault |
| L21 | **Open.** USB-C data ports at 1.67x contact margin; rule is 2.0x, USB-C plugs stop at 5 A | evidence (round 5) | owner picks a lower power or another plug |
| L22 | TPS56C215 12 A on both banks; own TPS259470A switch per port. Rejected: third 5 A regulator (cannot carry 6 A), two more (about 50 parts), one bank only (25 types) | D29, evidence (round 5) | bank above 10.9 A |
| L23 | TPS259814A switches the Jetson; its own limit is 5.73 to 7.02 A. **The steady limit is now the INA301A1 (L31).** Rejected: TPS24772 (stock 3), LM25066 (0.19 A) | D28, evidence (round 5, 7) | tighter part in stock |
| L24 | 1 or 3 joined buses use one spare 240 ohm plug in a free outlet. Rejected: more board resistors and headers | simulation (round 5) | no free outlet in a real robot |
| L25 | Jetson backup fuse in a pull-out holder, before the limiter. Rejected: soldered fuse (a reversed supply on the Jetson port can open it with a healthy limiter) | D31, evidence (round 5B) | limiter gains reverse blocking |
| L26 | 12 V terminal behind a TPS259470A, 0.54 to 0.76 A. Rejected: 3.9k resistor for 0.72 A (uses all spare 12 V) | G16, simulation (round 5B) | more 12 V is free |
| L27 | Power switches are turned on by their enable pin, never by OVLO. Rejected: 470k on OVLO (above its 1.5 V rating, and skips soft start) | datasheet (round 5B) | none |
| L28 | Jetson soft start 3.3 nF. Rejected: 10 nF (overheats with a 4 A load), a trip delay (16.9 A for 3 ms) | simulation (round 5B) | measured start-up current |
| L29 | **Withdrawn.** Early-motor settings are gone; motors hold no resistor | D36 (owner) | a motor reads about 240 ohm across CAN |
| L30 | I2C addresses follow the power boards; the check works them out from their pins | evidence (round 6) | a power board moves a chip |
| L31 | INA301A1 with a 10 mohm 0.5 % shunt turns the Jetson switch off above 5.72 to 6.23 A after 0.44 to 1.26 ms. Rejected: 1 % shunts (6.26 to 6.32 A), a 0.1 % resistor (one more charged type) | D33 (owner), evidence (round 7) | shunt stock ends, or the Jetson restarts in normal use |
| L32 | Hand space: XT60 bodies 8 mm apart, USB-C 18 mm centers, 10 mm on two sides of upright plugs, 8 mm for the fuse puller, seven screws, 20 mm above and below edge plugs left to the robot body. LiPo: pull-apart plug in its lead, no board change. Board 110 x 112 mm. Rejected: 25 mm everywhere (131 x 166 mm) | D40 (owner), arbiter ruling; numbers shared with the power boards | a real hand test fails |
| L33 | Jetson shunt on the maker's four pads, with one 15k limit resistor: 5.73 to 6.28 A, 65.2 W at least, 0.3 % soldering shift counted. Table 24.88 A. Rejected: 0.1 % resistor (66 W, but one more charged type), two pads (63.8 to 64.4 W) | review L-1, coordinator's ruling | shunt stock ends, or the low end is measured under 65 W |
| L34 | The Orange Pi power header and the buzzer header (now the RGB/GPIO header, D70) need hand room like any plug; obstacles count by height, unknown height counts as tall | review F10 | chassis fixes a different access |
| L35 | Both 5 V banks use 47k and 6.2k, 0.1 % 25 ppm: 5.07 to 5.22 V with drift and hot reference. Rejected: 20k and 2.7k 1 % on bank 1 only (bank 2 then fails with drift, and the 12 V table) | pin check, coordinator's ruling | resistor stock ends |
| L36 | XT60 tabs sit in 0.8 x 1.9 mm slots | Amass drawing | first XT60PW-F does not fit |
| L37 | Supervisor wire pull-ups 2.2k: weak-side current 1.02 to 2.1 mA with display pull-ups of 4.7k. Rejected: 4.7k (0.48 mA, outside the sheet) and 1k (3.8 mA with the display) | Round 11 F9 | a display is chosen |
| L38 | CAN: ISO7721DWR isolator and TCAN1042HGVDRQ1 CAN chip instead of ISO1042DWR (329 in stock). Keeps 70 V, 16 kV, 5000 V, 8 mm, 5 Mbit/s. Rejected: SIT1042AT/3 (only 27 V between bus wires, 4 kV shock), CA-IS3721HG (75 kV/us), one-chip parts under 70 V | owner rule D47, stock of 2026-12-03 | a one-chip part with the ratings has 1000 in stock |
| L39 | Jetson switch TPS259814ARPWR (194) and spring contact (330) kept: no high-stock part meets the limits (TPS259827ONRGER overheats while starting a 1000 uF load). Jetson sensor is the INA301A1QDGKRQ1 code (2087) | owner rule D47 | stock falls under 100, or the owner accepts smaller start-up loads |
| L40 | A1. Use ROM USB DFU, four series-limited reset lines and one shared BOOT signal from 0x22. Retain module BOOT and RESET button access. | owner, 2026-12-04 | module revision changes pinout or boot options |
| L41 | A2. Replace the limb breakouts and Qwiic ports with eight upright GH8 connectors. D7 and D6 keep their specified pin numbers. | owner, 2026-12-04 | owner changes the expansion interface |
| L42 | A3. Use one supervisor GH8 with D2 and recovery P5. Reserve five 20 mA 5 V loads. Hold the five feeds under the specified stop rule pending an overload decision. | owner, 2026-12-04 | owner selects branch protection or revises the power interface |
| L43 | A4a. Retain both camera eFuses and the attach FETs for continuous margin and reverse blocking. | owner, 2026-12-04 | a replacement meets the 15 W port requirements |
| L44 | A4b. Remove the eight covered WS2812s and their capacitors. Keep the external light header and three status LEDs. | owner, 2026-12-04 | owner changes lighting |
| L45 | A4c. Retain the two external CH334R clocks. | owner, 2026-12-04 | the populated ordering code guarantees a qualified internal clock |
| L46 | A5. Use GH3 H/open/L at each data port and GH4 with alternating 5 V/return contacts at both ends of the isolated supply cable. | owner, 2026-12-04 | the mating interface or upstream current limit changes |
