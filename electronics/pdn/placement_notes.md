# Placement notes, board 1 (motor power)

- All parts on the top side (one assembly pass). Keep 0402 or larger. Clips and plugs are through hole.
- Current path, in order and wide: battery pads, clamp, diode FETs, shunt, hot-swap FETs, motor rail. Use pours, not tracks.
- Battery posts (D66, Round 14): P_BAT_PLUS and P_BAT_MINUS, 14 mm pads 45.0 mm apart at the battery edge (a 6 AWG M5 lug reaches about 34 mm from its hole: TKDMR B08SKSWTZ2, 37.1 mm long with an 11.7 mm ring, from the listing image, provisional, measure on arrival; turned toward the other post it stays about 5 mm clear of that post's lug ring), each with a standoff post on the top side (screw from below: 8 mm free under the board), same screws and washers as the link. Keep 7.5 mm around each pad free on both sides. Fit an insulating boot on each battery lug and tie each battery lead to the body within 50 mm of its lug. Hold the post hex with an 8 mm spanner while torquing the lug screw, or the post turns on its bottom screw.
- Put the clamp within 10 mm of the battery pads. The motor fuses and plugs are on the breakout board (`breakout/`).
- Shunt sense lines (pads 2 and 3) run as a pair, with nothing else on them.
- Place the TPS48111 beside the shunt and FETs. Place LM5050 beside its FETs.
- Put TMP1075 (VSSOP-8, no metal pad under it) on the hot-swap FET copper, over a ground pour, with its ground pin 4 on wide copper. It senses through its legs. Keep the LM2903B comparator chips away from it.
- Raise the four precharge resistors 3 mm off the board.
- Brake loop: FET, diode, fuse and terminal close together.
- Main path carries 60 A continuous and 100 A for 10 s bursts (D79): use pours on every layer.
- Edges: battery W; link plug J_LINK E; brake terminal W.
- Blown-fuse LED for F_BRAKE (D76): R_FUSE_BRAKE, LED_FUSE_BRAKE and D_FUSE_BRAKE beside XF_BRAKE, LED within 10 mm of the fuse, silk "LIT = FUSE OPEN"; R_BRK_PD_1 (100k) pulls BRAKE_POS to PWR_GND, so it lights whenever F_BRAKE is open (0.17 mA at 36 V, 0.28 mA at 58.86 V; brighter while braking); keep them beside the LED. R from the rail clip to the LED anode, LED cathode and D anode on BRAKE_POS. 0.3 mm tracks, not the pours.
- J_LINK next to R_LINK5_* and the link fuse. XF_AUX_1 and XF_AUX_2: clip hole rows exactly 13.5 mm apart on one line, L clip left, R clip right, closed backs outward, the fuse outline F_AUX centred between them. Same for XF_BRAKE. The 12 motor fuses on the breakout board use the same clip and spacing. The blade tips touch the board: under each blade (1.5 to 7.9 mm from the fuse centre, 1 mm wide) keep only that clip's own net on the top layer, covered by mask, no vias. See Hand space below for fuse room. Print one legend beside the fuses: "58 V ONLY. LINK 20 A, BRAKE 30 A" (D72). Print no other value at any clip pair. Name the brake and link clips only. Never a 32 V blade fuse. Keep 3 mm to other metal; plan a cover.
- U_LOGIC_EFUSE and Q_BRICK are on board 2. LED_MASTER and LED_5V at the edge, labelled.
- Keep the battery pins away from the signal traces.
- C_HS_TMR: within 15 mm of U_HOTSWAP pin 9, with R_HS_TMR beside it. Keep it off the copper of the main transistors and the shunt, and 10 mm or more from plugs, fuse clips, board edges and screw holes: a bent board can crack it, and a shorted one switches the overload trip off without warning.
- Main transistors to heatsink: 2.0 K/W or less for each of Q_ID_1 to 2 and Q_HS_1 to 2 (vias under the drain tab, thin pad). This is a guess to be measured.
- Heatsink envelope (same for all robots): on the UNDERSIDE, 61 x 58 mm, 25 mm deep below the board (24 mm heatsink plus pad). This is the common half-brick size, sold by several makers (example Wakefield 517-95AB, 2.1 K/W, air flow not stated). Aluminium base 4 mm or thicker.
- Heatsink area on the board: keep 63 x 60 mm on the underside free of parts, pins and solder joints. Put H_HEATSINK_M3_1 to 4 at 48.3 x 50.8 mm (the usual half-brick spacing; check it on the part bought). M3 screws, 6 mm or less into the heatsink.
- Inside that area, on the top side: Q_ID_1 to 2, R_SHUNT, Q_HS_1 to 2 and Q_CHOP. Under each tab and just beside it, about 150 vias of 0.3 mm. (Arithmetic, not a test: 1.3 K/W for the vias with 20 um plating, 0.4 K/W for a 0.5 mm pad of 6 W/mK.)
- The tabs carry battery voltage and the heatsink is on CHASSIS_PE. One insulating pad, 0.5 mm, 6 W/mK, rated 1 kV or more, covers the whole area. Solder mask on all copper under it except the four screw rings.
- Keep 5 mm of air below the fins. Heatsink to air must be 1.8 K/W or less for 60 A continuous at 45 C (D79: 4 x 3.9 W = 16 W, about 73 C at the base; the copper heat is not counted; 100 A for 10 s bursts ride on the heatsink mass). By hand sums this needs a fan. OPEN.
- Q_DONE_SNS, R_DONE_T and R_DONE_PU beside U_PDN_IO_EXP. R_DONE_T at the DONE end, so only the gate trace is long.
- PCH_DRAIN: one pour, 3 mm or more wide, from the four R_PCH resistors to Q_PCH.
- Battery rules: link plugged in, with its fuse, before a 12S to 14S battery; battery loop 2 uH or less (short, twisted wires).
- Q_V5_KILL and Q_V5_OK near the LM2903B comparator chips.
- Power links to the breakout (D49, D54): P_OUT_PLUS, P_OUT_MINUS and P_OUT_MINUS_2 (second ground link, D62) on one line, pad centres 23.0 mm apart, PLUS, MINUS, MINUS_2 in the same direction as P_IN_PLUS, P_IN_MINUS and P_IN_MINUS_2 on the breakout: the same pad-to-pad vector on both layouts. Posts (stacked): the standoff presses on the BOTTOM of this board, screw from the top; board gap 10 mm (the standoff length); nothing on the bottom side over the overlap strip. Cable: the standoff stands on the TOP of each pad as a terminal post, screw from below, so leave 8 mm free under the board at each pad. Keep 7.5 mm around each pad free on both sides, and the 100 A pours on every layer up to the pad. No CAN pair on board 1 (D74): the motor buses leave the logic board on its own headers.
- Link screws (D54): M5 x 8 socket head (ISO 4762) at every standoff end, one flat washer ISO 7089 (10 mm) and one conical spring washer DIN 6796 (11 mm) under each head, 2 N m. Washers stay on the 14 mm pad.
- Motor return: the whole motor current comes back at P_OUT_MINUS and P_OUT_MINUS_2; join both pads to one pour. Run its pour to the battery pads away from U_REF, the divider resistors and the shunt sense pair; never under them.
- J_CAN5V_OUT (D52, D65) is a vertical JST GH4 at (124.00, 72.00) mm, 0°. Pins 1 and 3 carry the limited CAN 5 V. Each path from U_CAN5V_SW pin 6 must be at least 0.5 mm wide and at most 80 mm long, with 40 mohm or less resistance. Pins 2 and 4 join the PWR_GND pour directly, with 10 mohm or less resistance. Both mounting tabs are electrically open. Put the plug at the edge nearest the logic board and label it "CAN 5V". Print "+" beside pin 1. Use a four-conductor cable 0.4 m or less to the matching logic-board GH4. Connect each pin to the same pin number and verify the cable before applying power.
- Heatsink holes are the four plated M3 holes. Keep the eight H_MOUNT holes out of the main-path copper.
- U_REF, U_CHOP_REF, R_OV_TOP, R_OV_T2, R_OV_BOT, R_CB_B, R_CB_T2 and R_CR_T2 close together, away from the brake and the hot FETs: their drift sets the 59 to 60 V levels.

## Hand space (D40)

Numbers are the arbiter's bare-hand numbers. MIL-STD-1472F 5.9.14.7 asks for 25 mm between connectors; we do not meet that and do not claim to. The same numbers are in `logic/placement_notes.md`.

- XT30: 8 mm or more between plug bodies, 23.5 mm center to center (the 15.5 mm body is the socket drawing; the mated plug is not measured). USB-C: 18 mm center to center.
- Edge plugs are gripped from above and below: the chassis must leave 20 mm clear on each side, past the board edge.
- Fuses: the fuse top is about 19 mm above the board. Keep 40 mm above the board free with the cover off (fuse, 6.5 mm blade and a hand). Keep 10 mm free beside one long side. Place them in pairs: two fuses 8.9 mm apart, then a 15.1 mm step, so every fuse has one lane. The 3.8 mm gap in a pair takes a plastic puller jaw (3 mm, guess). Low parts (5 mm or less) may sit in a lane. Pulling needs no board removal.
- Upright plugs (fans, JST GH): 10 mm free on two opposite sides. Bodies in a row keep 3 mm. Screw terminals need a screwdriver, so clear the top.
- Cable room past the plug: XT30 15 mm, USB-C 25, GH and fans 10 (up), J_LINK 20 above for its latch.
- Screw: within 25 mm of every XT30, 30 mm of USB-C, 40 mm of other plugs. H_MOUNT holes at the corners and between plugs, out of the main-path copper. Pull forces assumed: USB-C 20 N, others 30 N.
- Labels: beside the plug, 1.5 mm letters, not under plug or cable. No clip carries a value, see the legend. Print the plug name at each outlet.
- E-stop, arm, master, link, battery identity and brake terminals at the edge, labelled. The battery leads bolt to P_BAT_PLUS and P_BAT_MINUS (D66); their plug and the main fuse are in the cable.
- Exempt: setup-only jumpers and debug plugs (there are none here).
- Service order in Tinfox (from `tinfox/design/chassis-assembly-review.md`; assumes the boards sit on the electronics deck, which is not confirmed): 1. unplug the battery. 2. Main cover: four M3 screws, disconnect its display and switch wires, lift. 3. Fuses and plugs come out from above if the cover left 20 mm. Otherwise lift the deck: four top screws.

## Wire rule

- Link cable: 16 AWG 200 C silicone on the ten VBAT and GND pins (Molex 39-00-0077 type contacts, 16 AWG); 24 AWG on the rest.
- 200 C silicone-insulated copper wire on every motor plug, 14 AWG or thicker. 12 AWG behind a 40 A blade (breakout wire rule).
- With an RS04: 12 AWG (D71: every outlet is XT30(2+2)).
- The motor plug takes 16 AWG or thinner by its sheet: keep the last piece short.
