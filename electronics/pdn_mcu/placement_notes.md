# Placement notes, board 1 (motor power), controller version (pdn_mcu)

This board is the analog core (`../pdn/`) with the analog sequencer replaced by a XIAO ESP32-C5 and a few gates (CHANGES.md). The power path, chopper, precharge, hot-swap, fuses, link and breakout placement below are unchanged from the analog core and the layout keeps them where they are.

- All parts on the top side (one assembly pass). Keep 0402 or larger. Clips and plugs are through hole.
- Current path, in order and wide: battery pads, clamp, diode FETs, shunt, hot-swap FETs, motor rail. Use pours, not tracks.
- Battery posts (D66, Round 14): P_BAT_PLUS and P_BAT_MINUS, 14 mm pads 45.0 mm apart at the battery edge (a 6 AWG M5 lug reaches about 34 mm from its hole: TKDMR B08SKSWTZ2, 37.1 mm long with an 11.7 mm ring, from the listing image, provisional, measure on arrival; turned toward the other post it stays about 5 mm clear of that post's lug ring), each with a standoff post on the top side (screw from below: 8 mm free under the board), same screws and washers as the link. Keep 7.5 mm around each pad free on both sides. Fit an insulating boot on each battery lug and tie each battery lead to the body within 50 mm of its lug. Hold the post hex with an 8 mm spanner while torquing the lug screw, or the post turns on its bottom screw.
- Put the clamp within 10 mm of the battery pads. The motor fuses and plugs are on the breakout board (`breakout/`).
- Shunt sense lines (pads 2 and 3) run as a pair, with nothing else on them.
- Place the TPS48111 beside the shunt and FETs. Place LM5050 beside its FETs.
- Put TMP1075 (VSSOP-8, no metal pad under it) on the hot-swap FET copper, over a ground pour, with its ground pin 4 on wide copper. It senses through its legs. Keep the LM2903B comparator chips away from it.
- Fit R_PCH_CS upright with its body 3 mm off the board and its formed return lead clear of the body.
- Brake loop: FET, diode, fuse and terminal close together. C_BRAKE_HF_1 and C_BRAKE_HF_2 connect BRAKE_POS, at the diode cathode after the fuse, to local ground. Place the 2 W snubber resistor beside its capacitor and keep their drain lead short.
- Main path carries 60 A continuous and 100 A for 10 s bursts (D79): use pours on every layer.
- Edges: battery W; link plugs J_LINK_PWR (XT30(2+2)) and J_LINK_SIG (GH 5) E; brake terminal W.
- Blown-fuse LED for F_BRAKE (D76): R_FUSE_BRAKE, LED_FUSE_BRAKE and D_FUSE_BRAKE beside XF_BRAKE, LED within 10 mm of the fuse, silk "LIT = FUSE OPEN"; R_BRK_PD_1 (100k) pulls BRAKE_POS to PWR_GND, so it lights whenever F_BRAKE is open (0.17 mA at 36 V, 0.28 mA at 58.86 V; brighter while braking); keep them beside the LED. R from the rail clip to the LED anode, LED cathode and D anode on BRAKE_POS. 0.3 mm tracks, not the pours.
- J_LINK_PWR next to the link fuse, J_LINK_SIG next to R_LINK5_*. XF_AUX_1 and XF_AUX_2: clip hole rows exactly 13.5 mm apart on one line, L clip left, R clip right, closed backs outward, the fuse outline F_AUX centred between them. Same for XF_BRAKE. The 12 motor fuses on the breakout board use the same clip and spacing. The blade tips touch the board: under each blade (1.5 to 7.9 mm from the fuse centre, 1 mm wide) keep only that clip's own net on the top layer, covered by mask, no vias. See Hand space below for fuse room. Print one legend beside the fuses: "58 V ONLY. LINK 20 A, BRAKE 30 A" (D72). Print no other value at any clip pair. Name the brake and link clips only. Never a 32 V blade fuse. Keep 3 mm to other metal; plan a cover.
- U_LOGIC_EFUSE and Q_BRICK are on board 2. LED_STAT (controller status) and LED_CHOP at the edge, labelled.
- Keep the battery pins away from the signal traces.
- C_HS_TMR: within 15 mm of U_HOTSWAP pin 9, with R_HS_TMR beside it. Keep it off the copper of the main transistors and the shunt, and 10 mm or more from plugs, fuse clips, board edges and screw holes: a bent board can crack it, and a shorted one switches the overload trip off without warning.
- Main transistors to heatsink: 2.0 K/W or less for each of Q_ID_1 to 2 and Q_HS_1 to 2 (vias under the drain tab, thin pad). This is a guess to be measured. Solved on the board (2026-12-05, `layout/pdn/toll_tab_thermal.py`): 2.68-2.81 K/W tab to sink with 77-80 vias per tab (2.23-2.31 with 150), because the pad and spreading dominate; junction 95 C at 60 A and 123.5 C at 100 A for 10 s on the 82.5 C sink bound, against 175 C. 80 vias are kept.
- Heatsink envelope (same for all robots): on the UNDERSIDE, 61 x 58 mm, 25 mm deep below the board (24 mm heatsink plus pad). This is the common half-brick size, sold by several makers (example Wakefield 517-95AB, 2.1 K/W, air flow not stated). Aluminium base 4 mm or thicker.
- Heatsink area on the board: keep 63 x 60 mm on the underside free of parts, pins and solder joints. Put H_HEATSINK_M3_1 to 4 at 48.3 x 50.8 mm (the usual half-brick spacing; check it on the part bought). M3 screws, 6 mm or less into the heatsink.
- Inside that area, on the top side: Q_ID_1 to 2, R_SHUNT, Q_HS_1 to 2 and Q_CHOP. Under each tab and just beside it, about 150 vias of 0.3 mm. (Arithmetic, not a test: 1.3 K/W for the vias with 20 um plating, 0.4 K/W for a 0.5 mm pad of 6 W/mK.)
- The tabs carry battery voltage and the heatsink is on CHASSIS_PE. One insulating pad, 0.5 mm, 6 W/mK, rated 1 kV or more, covers the whole area. Solder mask on all copper under it except the four screw rings.
- Keep 5 mm of air below the fins. Heatsink to air must be 1.8 K/W or less for 60 A continuous at 45 C (D79: 4 x 3.9 W = 16 W, about 73 C at the base; the copper heat is not counted; 100 A for 10 s bursts ride on the heatsink mass). By hand sums this needs a fan. OPEN.
- PCH_DRAIN: one pour at least 0.80 mm wide in 2 oz-equivalent copper between R_PCH_CS and the Q_PCH drain. The limit comes from the 9.51 A²s charge pulse if Q_PCH fails short.
- Battery rules: link plugged in, with its fuse, before a 12S to 14S battery; battery loop 2 uH or less (short, twisted wires).
- Power links to the breakout (D49, D54): P_OUT_PLUS, P_OUT_MINUS and P_OUT_MINUS_2 (second ground link, D62) on one line, pad centres 23.0 mm apart, PLUS, MINUS, MINUS_2 in the same direction as P_IN_PLUS, P_IN_MINUS and P_IN_MINUS_2 on the breakout: the same pad-to-pad vector on both layouts. Posts (stacked): the standoff presses on the BOTTOM of this board, screw from the top; board gap 10 mm (the standoff length); nothing on the bottom side over the overlap strip. Cable: the standoff stands on the TOP of each pad as a terminal post, screw from below, so leave 8 mm free under the board at each pad. Keep 7.5 mm around each pad free on both sides, and the 100 A pours on every layer up to the pad. No CAN pair on board 1 (D74): the motor buses leave the logic board on its own headers.
- Link screws (D54): M5 x 8 socket head (ISO 4762) at every standoff end, one flat washer ISO 7089 (10 mm) and one conical spring washer DIN 6796 (11 mm) under each head, 2 N m. Washers stay on the 14 mm pad.
- Motor return: the whole motor current comes back at P_OUT_MINUS and P_OUT_MINUS_2; join both pads to one pour. Run its pour to the battery pads away from U_REF, the divider resistors and the shunt sense pair; never under them.
- D81 places the single power-return star on the motor core's PWR_GND plane. The logic and computer return reaches it through pdn2 and the link: J_LINK_PWR pin 2 carries the power return, and J_LINK_SIG pin 2, the signal ground, runs beside it (D102; it carries a few percent of the return, by the wire resistances). No other board-to-board ground path carries logic or computer power return. The logic board supplies its own CAN transceivers.
- Heatsink holes are the four plated M3 holes. Keep the eight H_MOUNT holes out of the main-path copper.
- U_REF, U_CHOP_REF, R_OV_TOP, R_OV_T2, R_OV_BOT, R_CB_B, R_CB_T2 and R_CR_T2 close together, away from the brake and the hot FETs: their drift sets the 59 to 60 V levels.

## Hand space (D40)

Numbers are the arbiter's bare-hand numbers. MIL-STD-1472F 5.9.14.7 asks for 25 mm between connectors; we do not meet that and do not claim to. The same numbers are in `logic/placement_notes.md`.

- XT30: 8 mm or more between plug bodies, 23.5 mm center to center (the 15.5 mm body is the socket drawing; the mated plug is not measured). USB-C: 18 mm center to center.
- Edge plugs are gripped from above and below: the chassis must leave 20 mm clear on each side, past the board edge.
- Fuses: the fuse top is about 19 mm above the board. Keep 40 mm above the board free with the cover off (fuse, 6.5 mm blade and a hand). Keep 10 mm free beside one long side. Place them in pairs: two fuses 8.9 mm apart, then a 15.1 mm step, so every fuse has one lane. The 3.8 mm gap in a pair takes a plastic puller jaw (3 mm, guess). Low parts (5 mm or less) may sit in a lane. Pulling needs no board removal.
- Upright plugs (fans, JST GH): 10 mm free on two opposite sides. Bodies in a row keep 3 mm. Screw terminals (now only J_BRAKE_DUMP) need a screwdriver, so clear the top.
- Cable room past the plug: XT30 15 mm, USB-C 25, GH and fans 10 (up), J_LINK_PWR 15 (an XT30, D102).
- Screw: within 25 mm of every XT30, 30 mm of USB-C, 40 mm of other plugs. H_MOUNT holes at the corners and between plugs, out of the main-path copper. Pull forces assumed: USB-C 20 N, others 30 N.
- Labels: beside the plug, 1.5 mm letters, not under plug or cable. No clip carries a value, see the legend. Print the plug name at each outlet.
- E-stop, arm, master, link, battery identity and brake connections at the edge, labelled. The battery leads bolt to P_BAT_PLUS and P_BAT_MINUS (D66); their plug and the main fuse are in the cable. The battery middle and identity wires (J_BAT_MID), the E-stop loop (J_ESTOP) and the power button (J_MASTER_PWR) are JST GH side-entry plugs on the south edge (D104), mating face 0.6 mm inside the edge as J_LINK_SIG, labelled BATT MID/ID, E-STOP and POWER BTN. Pin counts 4, 3 and 2: the battery lead, whose pin 1 carries the middle wire (about 21 V), fits neither other socket. They are undone by hand from the edge, latch side up; only the brake resistor keeps a screw terminal (J_BRAKE_DUMP).
- J_MASTER_PWR pin 2 takes the momentary button to pin 1 (ground). SW_ONBOARD_MASTER_PWR grounds SYS_PWR_EN in LOCK. Place Q_PRESS, Q_BTN_DIS, D_BTN and C_BTN_FILTER beside J_MASTER_PWR. Keep the timing capacitor and divider near U_OFF_CMP. Use the existing signal via positions across the protected feed to XF_AUX_1. Keep the feed at 10.7 mm of equivalent copper or wider.
- Exempt: setup-only jumpers and debug plugs (there are none here).
- Service order in Tinfox (from `tinfox/design/chassis-assembly-review.md`; assumes the boards sit on the electronics deck, which is not confirmed): 1. unplug the battery. 2. Main cover: four M3 screws, disconnect its display and switch wires, lift. 3. Fuses and plugs come out from above if the cover left 20 mm. Otherwise lift the deck: four top screws.

## Wire rule

- Link cable (D102): XT30(2+2) power cable, two Amass XT30(2+2)-F plugs (C19268028) wired pin n to pin n: 16 AWG 200 C silicone on pins 1 (VBAT_AUX) and 2 (ground), the only wire per pole; 24 AWG on the loop pins 3 and 4. Signal cable: JST GH 5, pin n to pin n (same-direction), 30 AWG, not thicker: the ground wire parallels the 16 AWG return and takes at most R16/(R16+R_GH) of it, 3.7 % (0.56 A at 15 A) with 30 AWG against 9 % (1.34 A, over the 1 A GH contact) with 26 AWG. Tie the XT30 cable down near each plug: the XT30 holds by friction.
- 200 C silicone-insulated copper wire on every motor plug, 14 AWG or thicker. 12 AWG behind a 40 A blade (breakout wire rule).
- With an RS04: 12 AWG (D71: every outlet is XT30(2+2)).
- The motor plug takes 16 AWG or thinner by its sheet: keep the last piece short.

## Review layout record (2026-12-05)

- The revised shunt uses 0.70 mm Kelvin tabs recessed into the current lands. The tabs span 1.60 to 2.30 mm from the transverse centreline, inside the 2.35 mm minimum terminal half-width.
- H_MOUNT_1/2/3/6/7/8 have all-layer 4.6 mm copper keep-outs. H_MOUNT_4/5 still require clearance through the south signal lanes.
- Fit insulating flat washers at H_HEATSINK_M3_1/4 under the M3 heads. The conductive radius is 3.0 mm at M3_1 and 3.2 mm at M3_4, including the PE rings. Use a head no larger than 5.5 mm across and omit metal washers there. H_HEATSINK_M3_2/3 use the 4.5 mm live-copper clearance with the original pad sizes.
- The TMP1075 uses F.Cu and In2.Cu ground copper with six stitches beside the hot-swap FETs. The pulse shunt spans the protected and precharge drain pours. Fill and cap the two in-pad stitches on the precharge MOSFET source lands.
- Each shunt current land has eight 0.40 mm through vias. Use plated-over via-in-pad with epoxy filling and copper capping to keep solder out of the barrels. Apply the same process to the Q_VCHOP tab vias.

## Overload timer bank (2026-12-05)

- C_HS_TMR and R_HS_TMR retain their anchors. Route the three additional 125 °C X7R capacitors to HS_TMR on In4.Cu and return each to ground. Fill and copper-cap the new timer vias that lie in solder lands. Confirm timing and leakage with the board hot and biased. The original timer assembly's copper and heatsink placement findings remain recorded by the layout review.

## D88 distributed reservoirs

Keep the existing brake ceramics beside the freewheel diode and chopper. Connect the ten 22 µF brake reservoirs on the load side of F_BRAKE. Route the north capacitor rows on two inner layers and the nearest can on the west branch. Fit the 1.5 µH choke between the motor rail and the fuse input. Its 150 mΩ parallel damper bridges the same two nodes. Keep each side of that feed at 9.4 mm of 2 oz-equivalent width or more. The three core motor-rail capacitors share one 50 mΩ series damping resistor. C_PROT_BULK remains upstream of precharge. [Capacitance and thermal bench limits](../layout/pdn/report-4.md#d88-distributed-bank-and-rs02-bench-criterion)

## Controller block (pdn_mcu)

- U_XIAO sits in the freed sequencer strip at (58, 99.8) mm, rotated 270 deg, on two 1x7 8.5 mm sockets (J_SOCKET_XIAO_A/B) whose rows run north-south at x = 50.4 and 65.6. Its USB-C faces the south edge so a cable reaches it with the board fitted; the plug passes over J_MASTER_PWR and the service switch, which must stay lower than the plug (chassis check). Its north pins stay 1.3 mm from the VBAT_RAW pour, which ends at y = 90 and carries the 100 A entry path; the module must not move north into it. The module stands about 12 mm above the board: a chassis height item.
- The module's radio uses its U.FL jack (check against Seeed's drawing; not verified in this work) and an FPC antenna stuck inside the nonconductive cover, 10 mm from metal, copper and battery wiring, as on the logic board. No board keep-out is needed.
- The two strap slots (x = 47.5 and 68.5) hold the module against vibration, as on the logic board.
- Low parts (under 7 mm) may sit between the socket rows: the permit logic, the module feed, the ADC switch and U_CHOP_COMP, which moved there from under the west row. Test pads stay outside the rows, where a probe reaches them with the module fitted; TP_SYS_PWR_EN moved out for that reason.
- U_XIAO_5V, U_PERMIT, U_ADC_MUX and U_PDN_IO_EXP within 15 mm of the module pins they serve. ARM_REQ and MAIN_REQ short, away from the chopper switch node.
- U_CAN and R_CAN_TERM beside J_CAN; CAN_INT_H/L routed as a pair, 120 ohm differential where practical; the terminator at the plug (this end of the bus).
- U_I2C_RPT between the controller bus and the link plug; keep the 3.3 V side short.
- U_BUCK_5V: the LM5163 replaces the LM5017 on its land (same pins except pin 6). Keep the switch node and the ripple-injection parts (R_RIP, C_RIP, C_RAC) tight to the chip as before.
- C_HOLD (10 uF) and R_HOLD beside U_CMP_C; Q_HOLD_DIS at the capacitor.
- The XIAO, its sockets and the expander are on the top side with the other logic; nothing tall within 5 mm of the module USB-C opening.
- New signal tracks stay out of the VBAT_RAW and VBAT_PROT fills (vias may pass), and the controller links that cross the middle of the board stay off In1, In2 and In4, where the 60 A ground return from the motor plug to the battery runs with no spare width (route.py options in `../tools/out/pdn_mcu/layout.json`). The analog core's signal crossings of the battery pours are kept as they were.
- Moved after the first route, to clear the battery pours and the ground return: R_ID_14S_PU (71.75, 82.0), R_I2C3_SCL_PU (69.3, 81.25), R_MID_T (76.5, 93.5), and TP_3V3 (47.25, 105.0), outside the west socket row.
