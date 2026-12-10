# Placement notes, breakout board (motor plugs and fuses)

Board 1 is the core (`../`) and two copies of this six-outlet breakout, front and rear, one design with no variants (D49, D77). This board has no small parts (D48).

```pcb-layout
{"size_mm": [91.0, 69]}
```

- Hand solderable (D48): through-hole parts, plus the 1206, 0805 and SOD-123 blown-fuse parts (D76), all on the top side. JLCPCB may assemble it; every fitted part has 1000 or more in stock.
- Spokes (D48): plug, clip and capacitor pads join the pours with four spokes on every layer (in the footprints: 1.0 mm on XT30 and clips, 0.5 mm gap; 1.5 mm on C_BRK_BULK). A 60 to 80 W iron with a 3 to 5 mm chisel tip is enough; no preheater. Only the bolted link pads are solid.
- Right-angle plugs: the mating face must sit on the board edge, facing out. The mated plug reaches about 10 mm past the edge, plus the wire bend.
- Plug-nose clearance (2026-12-05): the N and S board edges sit 1.0 mm in from the old edges, so each edge is 0.5 mm behind its XT30 mating face (face 0.5 mm beyond the edge). The female plug nose reaches 2.25 mm below the pin axis against 2.60 mm of header height, 0.35 mm of margin; with the 0.30 mm connector and about 0.2 mm outline tolerances, no board lip may lie under the nose. The routed board measures 96.05 x 67.1 mm (2026-12-09; the 91.0 x 67.0 mm figure and the size_mm line above predate the D88 branches).
- Edges: three motor plugs on N, three on S, all XT30(2+2) (D71). The link end (W) holds P_IN_PLUS, P_IN_MINUS and P_IN_MINUS_2.
- Link strip (D77, cable only): the W end, as wide as the 7.5 mm keep-free round the link pads needs. The board does not sit under the core. In it only the three link pads, their pours and board holes: no plug, fuse, clip, header or capacitor.
- Put each motor fuse beside its plug. XF_X30_k_1 and XF_X30_k_2 (k = 1 to 6): clip hole rows exactly 13.5 mm apart on one line, both clips are the one footprint FUSE_CLIP_ATO, drawn as the part is (the _1 rail clip is the same part turned 180 degrees, 2026-12-09), closed backs outward, the fuse outline centred between them. The blade tips touch the board: under each blade (1.5 to 7.9 mm from the fuse centre, 1 mm wide) keep only that clip's own net on the top layer, covered by mask, no vias. Print one legend beside the fuses: "58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A". Fit the blade the legend gives for the motor on that outlet. Beside each clip pair print two empty tick boxes marked 20 and 40; tick the fitted rating with a paint pen when the motor is assigned (D72, Round 14). Print no other value at any clip pair. Never a 32 V blade fuse. Beside each outlet print only the plug name: XT30. Keep 3 mm to other metal; plan a cover.
- Blown-fuse LEDs (D76): beside each clip pair, R_FUSE_X30_k (100k), LED_FUSE_X30_k and D_FUSE_X30_k on the top side, the LED within 10 mm of its fuse outline where it can be seen with the board installed, and silk "LIT = FUSE OPEN" beside each LED. R from the _1 clip (rail) side to the LED anode; LED cathode and D anode on the _2 clip (outlet) side; D cathode on the LED anode. Join them with 0.3 mm tracks, not the pours, and keep them out of the blade-tip strips. 1206, 0805 (the LED, owner exception) and SOD-123 parts, hand solderable (D48).
- Main path: VBUS_MOTOR from P_IN_PLUS to every _1 clip, and PWR_GND from P_IN_MINUS to every plug ground pin. 50 A in total (half of 100 A, D77): pours on every layer.
- Power links (D49, D54): P_IN_PLUS, P_IN_MINUS and P_IN_MINUS_2 (second ground link, D62) on one line, pad centres 23.0 mm apart, PLUS, MINUS, MINUS_2 in the same direction as P_OUT_PLUS, P_OUT_MINUS and P_OUT_MINUS_2 on the core: the same pad-to-pad vector on both layouts. Cable only (D77): an M5 x 10 brass hex standoff on the top side of each pad as a terminal post, the lug on its top, screw from below. Keep 7.5 mm around each pad free on both sides, and 8 mm free under the board at each pad for the screw head. The 12 vias in the pad join all layers; keep them. The link pads join the pours solid (bolted, not soldered).
- Link screws (D54, D77). Use M5 x 8 socket head screws (ISO 4762) from below both boards and on top of each one-lug breakout post. Use an M5 x 10 socket head screw on top of each two-lug core post. Use a through-threaded standoff or at least 5.0 mm of thread at each end. Fit one flat washer ISO 7089 (10 mm) and one conical spring washer DIN 6796 (11 mm) under each head and tighten to 2 N m. The washers stay on the 14 mm pad.
- Link cable (D54, D62). Use a twisted bundle of three wires, one plus and two ground, each wire of the size below, one full twist per 50 mm or less (or tied together every 50 mm), 0.5 m or less lug centre to lug centre, 200 C silicone wire. Wire by robot: agile 72 A steady 8 AWG; load 100 A steady 6 AWG. These sizes were set for the whole robot's current on one link, before the breakout was split in two (D77). Each link now carries half: at most 36.3 A on Tinfox (six RS02 at rated torque and top speed) and 30 A continuous, 50 A for 10 s on load robots (D79). The wire sizes stay until they are re-derived from these currents (ACTUATORS.md section 11, "Current at one motor port"). Lugs: tinned copper tube, M5 hole, palm 1.6 to 2.0 mm, crimped (2026-12-09: a core post carries two lugs under an M5 x 10 screw, and thinner palms let that screw meet the bottom screw inside the 10 mm standoff, so the lugs are not clamped). Tie the cable to the body within 50 mm of each lug so it never hangs on a lug. The breakout then sits on its own H_BRK holes wherever the cable reaches.
- C_BRK_BULK: within 30 mm of the link pads, outside their 7.5 mm keep-free. It holds the rail at this end when a motor current stops fast (D54).
- Print once along each outlet edge: "POWER PINS ONLY, NO STOCK 4-WIRE LEADS" (Round 14: pins 3 and 4 are open, so a stock 4-wire lead would leave its CAN pair as an open stub on the motor bus).
- No CAN on this board (D74): pins 3 and 4 of every XT30(2+2) outlet stay unconnected, with no copper but their own pads. CAN chains through the motors from the logic board headers; the harness table is in CHANGES.md (D74).
- Keep the H_BRK holes out of the 100 A copper. Put one near every plug (soft guide, about 25 mm; relaxed by the owner 2026-12-06, the motif board has 27.7 mm).

## Hand space (D40)

- XT30: 8 mm or more between plug bodies, 23.5 mm center to center. Edge plugs are gripped from above and below: the chassis must leave 20 mm clear on each side, past the board edge.
- Fuses: the fuse top is about 19 mm above the board. Keep 40 mm above the board free with the cover off. Keep 10 mm free beside one long side. Place them in pairs: two fuses 8.9 mm apart, then a 15.1 mm step, so every fuse has one lane. The 3.8 mm gap in a pair takes a plastic puller jaw (3 mm, guess). Pulling needs no board removal.
- Cable room past the plug: 15 mm. Labels: beside the plug, 1.5 mm letters.
- To take the board out: the three link screws or the three lug screws (4 mm hex key) and the H_BRK screws (2.5 mm hex key). Nothing is soldered between the boards.

## Wire rule

- 200 C silicone-insulated copper wire on every motor plug, by the fuse in the legend: RS02 (20 A) 14 AWG or thicker; RS03, RS06 and RS04 (40 A) 12 AWG (D71; bench: 12 AWG in the XT30(2+2) cup).
- Motor leads (D74): power only, one fused lead per motor; harness table in CHANGES.md.
- The motor plug takes 16 AWG or thinner by its sheet: keep the last piece short.

## Link service (D54)

- H_BRK_1 to H_BRK_6: M3 ISO 4762 socket head, no washer. A 7 mm ISO 7089 washer at H_BRK_5 and H_BRK_6 would come within 0.08 to 0.15 mm of the 6.8 mm capacitor cans; the 5.5 mm head clears them by 0.83 mm (Neon review R4, 2026-12-09).
- A pulled fuse does not make its outlet dead while the rail is up: the 100 k blown-fuse indicator charges the outlet capacitor to within about 1.5 V of the rail (at most 0.6 mA). Take the battery out before any outlet work (Neon review R5, 2026-12-09).
- Motor power leads in or out only with the rail off (Round 14, D74: the motor CAN stays connected, so a live plus pin touching first charges the motor through its CAN chip).
- Hold the post hex with an 8 mm spanner while torquing a link or lug screw, or the post turns on its other screw.
- Battery out before any link screw or lug is touched. Unplug the motor data cables at the logic board before a link is loosened (there are two ground links, D62; loosen and torque them one at a time), and plug them in last, after both links are torqued. Never power the robot with the data cables in and a link open: with both ground links open the motor return finds the CAN wires through the motors and the logic board CAN ground.
- After link work, before arming: drive 10 A through each link and read the drop with separate sense leads. Posts: 1.6 mV or less a link, each of the three links on its own. Cable: 10 A x (wire ohm per metre x length + 0.34 mohm) or less a conductor (8 AWG, 0.5 m: 14 mV). Repeat after the first hot runs; the board resin creeps under the washers.

## D88 distributed reservoirs

Keep C_BRK_BULK and C_BRK_BULK_2 across the trunk. Fit one 22 µF through-hole reservoir downstream of each outlet fuse. Route both pins to the serving outlet and ground copper, with inner branches at the outlets where the existing top and bottom pours cannot directly reach. Keep the hole keep-outs and XT30 access. All branches are on In2.Cu as islands in the VBUS_MOTOR plane (four-layer stack: F.Cu, In1 PWR_GND, In2 VBUS_MOTOR, B.Cu). The longest branch is outlet 1, which follows the north edge. The outlet 3 branch runs west of H_BRK_3.
