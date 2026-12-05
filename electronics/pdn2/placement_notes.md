# Placement notes, board 2 (computer power)

- Isolation: keep at least 2.5 mm between motor-side copper (PWR_GND, VBAT_AUX, ISO_VINN, the LOOP pins) and logic-side copper, on every layer. Keep more where it is free. Only U_PDN_I2C_ISO and the U_ISO_12V supply cross the gap. (2.5 mm is the v8.6 value, not a certified distance. The isolator pads are 3.0 mm apart. The battery side is 58.8 V at most in normal use, with short surges up to the clamp level.)
- Keep the supply's input and output pin groups on their own sides of the gap.
- MPQ4242B: input and output capacitors within 3 mm; keep both switch nodes short.
- U_ISO_12V (14.9 mm) needs a metal plate on its four M3 holes, or about 300 LFM of air. Parts over 10 mm stay outside the logic board footprint.
- Right-angle plugs: the mating face must sit on the board edge, facing out. The mated plug reaches about 10 mm past the edge, plus the wire bend.
- Fan chip U_PDN_FAN_CTRL: its capacitor within 3 mm of pin 21. Join pads 7, 8, 9, 11, 13 and 15 to the middle pad. Q_FAN_T_1 and 2 beside the chip, with R_FAN_TACH_PU_1 and 2. Q_FAN_I_1 and 2 beside Q_FAN_1 and 2.
- Keep the two fan electronic fuses (U_FAN_EFUSE_1 and 2) near their headers, and U_USBC_EFUSE near the USB-C block, so a fault on one does not heat the others.
- C_ISO12_OUT_B, C, D go close to the supply's output pins 4 and 8.
- Motor-ground side (W): J_LINK, C_ISO12_IN, the supply primary pins, the isolator primary pins. Logic-ground side (E): the 12 V plug, fans, USB-C, telemetry.
- U_I2C_BUF beside J_PDN_TELEM_QWIIC and U_PDN_I2C_ISO: keep the two weak wires between the three short. C_I2C_BUF_A and _B beside its pins 1 and 8.
- C_ISO12_IN is 25 mm tall (12.5 mm across).
- C_ISO12_IN beside J_LINK and the supply input pins.
- The LOOP pins (8 and 16) are joined by one short trace on this board, on the motor-ground side only.
- The supply needs air or a metal plate (19 to 21 W at full load): nothing is designed.
- Six unplated M3 holes: one per corner and two beside the USB-C and XT60 plugs. Keep copper 3 mm away.

- USB-C: Q_PD*_CC* within 10 mm of its socket; R_PD*_CS and U_PD*_AMP together, with sense wires from pads 3 and 4; the shunt is on the positive wire; R_PS and the two power-share traces short. U_USB_IOX near J_PDN_TELEM_QWIIC. The pass transistors near their chip.
- Give each MPQ4242B a copper area: about 3 to 4 W at 45 W out (a guess).
- All parts on the top side. Q_BRICK next to the supply's input pins and J_LINK (it carries up to 11.6 A: wide copper). U_LOGIC_EFUSE next to the supply output and the 12 V plug; copper for 0.8 W; its current-limit resistors close to it.

## Hand space (D40)

Numbers are the arbiter's bare-hand numbers. MIL-STD-1472F 5.9.14.7 asks for 25 mm between connectors; we do not meet that and do not claim to. The same numbers are in `logic/placement_notes.md`.

- XT60, XT30: 8 mm or more between plug bodies, 23.5 mm center to center (the 15.5 mm body is the socket drawing; the mated plug is not measured). USB-C: 18 mm center to center.
- Edge plugs are gripped from above and below: the chassis must leave 20 mm clear on each side, past the board edge.
- Fuses: 20 mm above, and 10 mm free beside one long side. Place them in pairs: two fuses 8.9 mm apart, then a 16.35 mm step, so every fuse has one lane. Low parts (5 mm or less) may sit in a lane. Pulling needs no board removal.
- Upright plugs (fans, JST GH): 10 mm free on two opposite sides. Bodies in a row keep 3 mm. Screw terminals need a screwdriver, so clear the top.
- Cable room past the plug: XT60 and XT30 15 mm, USB-C 25, GH and fans 10 (up), J_LINK 20 above for its latch.
- Screw: within 25 mm of every XT60 and XT30, 30 mm of USB-C, 40 mm of other plugs. H_MOUNT holes at the corners and between plugs, out of the 100 A copper. Pull forces assumed: USB-C 20 N, XT60 60 N, others 30 N.
- Labels: beside the plug, 1.5 mm letters, not under plug or cable. Print the plug limit too.
- E-stop, arm, master, link, battery identity and brake terminals at the edge, labelled. The main battery wires are soldered (J_BAT); their plug is in the cable.
- Exempt: setup-only jumpers and debug plugs (there are none here).
- Service order in Tinfox (from `tinfox/design/chassis-assembly-review.md`; assumes the boards sit on the electronics deck, which is not confirmed): 1. unplug the battery. 2. Main cover: four M3 screws, disconnect its display and switch wires, lift. 3. Fuses and plugs come out from above if the cover left 20 mm. Otherwise lift the deck: four top screws.
