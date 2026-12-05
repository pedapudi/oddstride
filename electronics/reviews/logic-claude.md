# Board 2 logic hub: design review

**Do not lay out this board yet.** No CAN channel (the motor data link) can work as listed. One supply is wired backward, one footprint is too narrow, 11 part codes order the wrong part, and the spring contacts look too short.

**VERIFIED** means I read it in the named source. **NOT VERIFIED** means I could not confirm it. The netlist is `connections.csv`.

## Findings

| ID | Severity | Problem |
|---|---|---|
| C1 | CRITICAL | The isolated 5 V supply is wired backward |
| C2 | CRITICAL | The CAN chips do not fit their footprint |
| C3 | CRITICAL | 11 LCSC codes order the wrong part |
| C4 | CRITICAL | Spring contacts are too short to reach the modules |
| C5 | CRITICAL | The "oscillator" is a bare crystal and may short 3.3 V |
| C6 | CRITICAL | A 0.3 A switch carries 3 A |
| M1 | MAJOR | The 5 V regulators need more capacitance |
| M2 | MAJOR | The internal CAN bus has too many end resistors |
| M3 | MAJOR | Turning a CAN end resistor off leaves half of it connected |
| M4 | MAJOR | The supervisor module lacks needed pads |
| M5 | MAJOR | The backup battery does not keep the display on |
| M6 | MAJOR | Loads exceed the supplies |
| M7 | MAJOR | Power can flow backward from the computer (SBC) |
| M8 | MAJOR | The upstream USB-C port gives power but says it takes power |
| M9 | MAJOR | Empty sockets leave CAN inputs floating |
| M10 | MAJOR | The USB hubs may need a crystal |
| M11 | MAJOR | Isolation is weaker than claimed |
| M12 | MAJOR | One 18 V battery cannot run RS02 motors |
| N1-N10 | MINOR | Listed near the end |

## Critical

### C1. Isolated supply is backward (`U_CAN_ISO5V_SHARED`)
- **Claim:** pin 1 = LOGIC_GND, 2 = +5V_SYS, 3 = CAN_ISO_GND, 4 = +5V_CAN_ISO_BUS.
- **Evidence:** Hi-Link B_S-2WR3 datasheet, page 4: 1 = +Vin, 2 = -Vin, 4 = -Vout, 6 = +Vout. There is no pin 3 or 5. VERIFIED.
- **Math:** the input sees about -5.1 V. Page 2 allows -0.7 V. VERIFIED.
- **Fix:** 1 = +5V_SYS, 2 = LOGIC_GND, 4 = CAN_ISO_GND, 6 = +5V_CAN_ISO_BUS. Add 4.7 uF at the input.

### C2. Footprint too narrow (`U_ISO1042_1..4`, `U_ISO1042_SUP_5`, `U_SUP_CANFD_PHY`)
- **Claim:** `SOIC-8_5.3x5.3mm` fits ISO1042DWVR.
- **Evidence:** TI ISO1042, drawing DWV0008A: pad rows are 10.9 mm apart. VERIFIED. A normal 5.3 mm footprint has rows about 7 mm apart. NOT VERIFIED (file not supplied).
- **Math:** 10.9 - 7 = about 4 mm short. All six CAN chips fail to fit, and the safety gap shrinks.
- **Fix:** use TI's DWV0008A pads. The pin order is correct.

### C3. LCSC codes order different parts
Checked in LCSC and JLCPCB. C408335 was found only in JLCPCB. VERIFIED.

| Code | BOM says | Code is | Effect |
|---|---|---|---|
| C15850 (7) | 47 uF 35 V, 1210 | 10 uF 25 V, 0805 | See M1 |
| C408335 (2) | 4.7 uH 10 A | 2.2 uH, 4.5 A, smaller | Overloaded, does not fit |
| C23218 (11) | 60.4 ohm | 619 ohm | CAN end resistor is 1,238 ohm, not 121 |
| C70110 (3) | 3 A resettable fuse | 0.5 A | Trips at 1 A |
| C106200 (1) | 2.2 nF **2 kV** | 100 pF **50 V** | 50 V part across the isolation gap |
| C3294354 (1) | Oscillator | Crystal | See C5 |
| C431547 (2) | K3-1296S surface-mount | SK12D07VG3 through-hole | Does not fit, see C6 |
| C492408 (20) | Female sockets | Male 9-pin header | Modules cannot plug in |
| C492401 (6) | 2x3 header | 1x2 header | Wrong part |
| C1538 (5) | 4.7 nF, 0603 | 4.7 nF, 0402 | Wrong size |
| C17520 (1) | 22 k | 2.2 k | Works, brighter LED |

- **Math (inductor):** ripple = (12 - 5.12) x 0.427 / (2.2 uH x 400 kHz) = 3.3 A. Peak at 5 A = 6.7 A, above its ratings (4.5 A and 5 A).
- **Fix:** choose each code again from the exact part number. C408447 is the named 4.7 uH inductor, in a 7 x 6.6 mm size.

### C4. Spring contacts too short (`POGO_*`, 47 pins)
- **Claim:** 5 mm pins touch the socketed modules.
- **Evidence:** BAT WIRELESS drawing, page 5: 5.0 mm tall. VERIFIED. No valid socket is in the BOM. An 8.5 mm socket plus a 2.5 mm pin strip puts the module 11 mm up. NOT VERIFIED.
- **Math:** 11 - 5 = 6 mm gap. USB, CAN, reset, boot, debug and battery would all be open.
- **Fix:** choose the socket first, then a pin whose *pressed* height matches.

### C5. Crystal instead of oscillator (`Y_SUP_CANFD_40M`)
- **Claim:** pins 1 and 4 = +3V3_CLEAN, 2 = LOGIC_GND, 3 = clock out.
- **Evidence:** the YXC sheet says "Crystal Unit" with pads 2 and 4 as ground. VERIFIED.
- **Result:** neither MCP2518FD gets a clock. If pads 2 and 4 join inside, as is normal (NOT VERIFIED), 3.3 V shorts to ground.
- **Fix:** a 40 MHz 3.3 V oscillator with its own footprint.

### C6. Overloaded switch (`SW_UP_SBC_5V_PWR`)
- **Claim:** passes 5 V at 3 A.
- **Evidence:** the named K3-1296S-E1 is 300 mA (JLCPCB). The part ordered is also 300 mA (its datasheet). VERIFIED.
- **Math:** 3 / 0.3 = 10 times over. It can overheat before the fuse trips.
- **Fix:** let the small switch control a load-switch chip.

## Major

### M1. Regulator capacitors (`U_BUCK_5V_BANK1/2`)
- **Claim:** 47 uF out, 0.1 uF local in, 0.1 uF boot.
- **Evidence:** LM76005 Table 8-1: 180 uF and 6.8 uH at 5 V, 400 kHz. Section 8.2.2.4: 10-22 uF input. Pin table: 0.47 uF boot. VERIFIED.
- **Math:** loop speed (Eq. 22) is 15.46 / (Vout x Cout). With 180 uF it is 17 kHz. With 47 uF it is 64 kHz. With the 10 uF ordered it is 302 kHz, too close to the 400 kHz switching speed, so it is likely unstable.
- **Fix, each regulator:** four 47 uF out, two 10 uF in, 0.47 uF boot, and a checked Eq. 23 capacitor.

### M2. Too many end resistors (`XIAO_INTERNAL_CANFD2_H/L`)
- **Claim:** one switchable 121 ohm resistor ends the bus.
- **Evidence:** Seeed XIAO STM32C5 v1.0, page 4: each module has its own 120 ohm, which its wiki says is on by default. VERIFIED.
- **Math:** four modules = 30 ohm, or 24 ohm with the board switch on. TCAN3403 needs 45-70 ohm. VERIFIED.
- **Fix:** cut link JP1 on each module. Keep two resistors, one per end.

### M3. "Off" leaves half connected (`SW_CAN_TERM_BANK_A`, `SW_INT_CANFD_TERM`)
- **Claim:** switches turn termination off.
- **Evidence:** netlist: CAN_L stays joined to ground through `R_CAN_TERM_L_1..4` or `R_INT_CANFD_TERM_L` and 4.7 nF. CAN_H does not. VERIFIED.
- **Math:** 60.4 ohm plus a 13.5 ohm capacitor at 2.5 MHz is about 62 ohm on one wire only.
- **Fix:** switch both wires.

### M4. Missing pads (`POGO_SUP_USB_DM/DP`, `POGO_SUP_BOOT`)
- **Claim:** accepts an ESP32-C6 or S3.
- **Evidence:** Seeed schematics: the C6 has no USB pads underneath. The S3 has no BOOT pad. VERIFIED.
- **Fix:** choose one module. Connect a C6 by its own USB plug.

### M5. Backup battery (`J_LIPO_UPS_BACKUP`)
- **Claim:** keeps the supervisor, display and data running.
- **Evidence:** the display runs on +3V3_CLEAN, which needs main power. VERIFIED. `R_XIAO_SUP_NRST_PU` and `R_SUP_BOOT_PU` then pull the module's own 10 k pull-ups down.
- **Math:** 3.3 x 10 / 20 = 1.65 V on reset and boot, so the module may not start (NOT VERIFIED).
- **Fix:** feed the display and pull-ups from the module's 3.3 V. Fuse the battery.

### M6. Power budget
- **Claim:** 10 A at 5 V and 120 W for the Orin.
- **Math:** two ports offer 3 A each = 6 A, but Bank 2 gives 5 A (VERIFIED). Bank 1 by my estimate: 3.0 + 0.4 + 0.45 + 0.17 + 0.5 + 1.0 = 5.5 A (SBC, 3.3 V, isolated supply, hubs, supervisor, four modules), against 4.5 A claimed. At 12 V: 120 + 51.2 / 0.92 = 176 W against 150 W.
- **Fix:** offer 1.5 A per port (22 k resistors), limit the Orin, and fuse the 5 V outputs.

### M7. Backward power (`J_SBC_GPIO_5V`)
- **Claim:** none stated.
- **Evidence:** netlist: pins 1-2 join the SBC's 5 V to +5V_SYS with no diode. With 12 V off, current can pass back through Bank 1 to +12V_LOGIC. Path VERIFIED; size NOT VERIFIED.
- **Fix:** add a one-way switch. Leave pin 6 (3.3 V) open.

### M8. USB-C role (`J_USBC_UPSTREAM_DATA`)
- **Claim:** safe power and data for the SBC.
- **Evidence:** netlist: 5.1 k pull-downs say "I take power", but SBC mode sends 5 V out. A laptop would then feed 5 V into 5 V. VERIFIED. Orange Pi port behavior: NOT VERIFIED.
- **Fix:** use a USB-C controller or separate connectors.

### M9. Floating inputs (`CAN1..4_MCU_TXD`)
- **Claim:** works with empty sockets.
- **Evidence:** ISO1042 section 7.3.2: an external pull-up "must be used" if the pin can float. VERIFIED.
- **Fix:** 10 k from each to +3V3_CLEAN.

### M10. Hub crystal (`U_USB_HUB_1/2`)
- **Claim:** needs no crystal.
- **Evidence:** CH334 datasheet V2.91, section 6.2: some packages have this off by default; confirm when ordering. VERIFIED. For C4154405: NOT VERIFIED.
- **Fix:** add 12 MHz crystal pads.

### M11. Isolation rating
- **Claim:** 3,000 VDC / 5,000 Vrms.
- **Evidence:** Hi-Link 1,500 VDC (page 3); Mornsun brick 2,250 VDC; `C_Y_ISO1` as ordered 50 V. VERIFIED. The weakest part sets the limit.
- **Fix:** lower the claim or change those parts.

### M12. Single 18 V battery (5S)
- **Claim:** 5S is supported.
- **Evidence:** the document lists 24 V minimum for RS02; 5S reaches about 21 V. Mornsun lists start-up as 18 V maximum and shutdown at 14-16 V, so a low pack may not start this board. VERIFIED.
- **Fix:** require 10S for RS02.

## Minor

- **N1.** MCP2518FD SPI limit is 17 MHz, not 20. VERIFIED. Use 16 MHz.
- **N2.** `PESD2CAN` adds 25-30 pF and conducts above 26 V, so battery voltage on CAN can destroy it. `L_CAN_CMC_*` is a 90 ohm, 20 V choke. VERIFIED. Use CAN-FD parts.
- **N3.** Bridging makes a star, and its H and L switches can disagree. Use 1-2 Mbps there.
- **N4.** Five idle ISO1042 draw 14 mA; the Hi-Link needs 40 mA. At 10% load its output may reach about 5.65 V (limit 5.5 V). Add a 120 ohm, 0.5 W load.
- **N5.** Add capacitors at hub V5, each WS2812, `U_SYNC_STAR_BUF` and the LDO input.
- **N6.** Worst-case 5 V rail is 5.26 V; the hub limit is 5.25 V. VERIFIED.
- **N7.** `SYNC_STAR_CENTER` drives five modules directly. Add 100 ohm to each.
- **N8.** The buzzer pin has no transistor.
- **N9.** USB-C power is always on and SBU pins are grounded. Leave SBU open.
- **N10.** C2983879 is correct, but JLCPCB stock was 0.

## Checked and correct

- Pin order: LM76005, ISO1042, CH334R, MCP2518FD, TLV1117LV33, USBLC6. Regulator feedback gives 5.12 V.
- STM32C5 edge pins and all bottom signals exist as named. Its boot pull-down is fine.
- Module diodes block reverse flow. Modules get about 4.7 V; they switch over at 4.33 V.
- Only the five isolated CAN chips, the isolated supply and `C_Y_ISO1` cross the isolation gap.
- Board-to-board CAN order, I2C order and XT60 polarity match by net name.
- Codes matching their parts: C1591, C15578, C161692, C165948, C23162, C23186, C25804, C2671714, C273608, C2826549, C2866241, C2983879, C318884, C4154405, C44479, C474920, C5365300, C52917434, C54950, C626758, C75176, C7519, C7836, C8598, C97855, C19268037, C19268038. C15849 is 1 uF as needed, but a 50 V version.

## Cannot be determined

- Module pad positions, XT60 pad order, LED polarity and footprint files.
- Cable lengths and motor end resistors, so 5 Mbps signal quality.
- Firmware, real heat, and Orange Pi port roles.
- Nothing was simulated or measured.
