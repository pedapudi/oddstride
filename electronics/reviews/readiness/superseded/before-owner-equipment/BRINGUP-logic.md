# Logic board bring-up

Power one stage at a time from a current-limited bench supply. Expected values come from the design files; values marked "estimate" are mine. The board's ground for every measurement is TP_LOGIC_GND (65.0, 1.6) or TP_TAP_GND_1/2.

## Before power

1. **Inspect the board.**
   - Check every QFN and SOT-223 for solder bridges: U_BUCK_5V_BANK1/2, U_USBC_PORT_1/2, U_USBC_UP_CC and U_EFUSE_FAN_1/2.
   - On each TPS25810, look for solder that has wicked through the six thermal-pad holes onto the bottom side (finding S3). A large bead there means a thin joint on top.
   - Check the pin-1 marks against the assembly drawing for U_USB_HUB_1/2 (CH334R, QSOP-16), the five SOIC-8 CAN chips and U_RECOVERY.
2. **Resistance checks**, power off, meter on the ohms range:

| From | To | Expected |
|---|---|---|
| +12V_LOGIC (TP_12V_LOGIC) | GND | Above 10 kΩ once the input capacitors charge. The EN dividers are 122 k and 470 k. |
| +5V_SYS (TP_5V_SYS) | GND | Above 1 kΩ. The feedback divider is 52.6 k; the hubs and LDO add load. |
| +5V_USBC_BANK2 (TP_5V_BANK2) | GND | Above 1 kΩ |
| +3V3_CLEAN (TP_3V3_CLEAN) | GND | Above 500 Ω |
| BUCK5_B1_SW (L_BUCK5_B1 pad 1) | GND | Not a short. Repeat for bank 2. |
| CANn H to L (J_CAN_BUS_n pins 1–3) | — | 77.6 Ω (120 Ω in parallel with 220 Ω) |
| XIAO_INTERNAL_CANFD2 H to L (R_INT_CANFD_TERM_1 pads) | — | 60 Ω with no modules fitted |

3. **Do not fit the modules yet.** Leave the fans, the Pi and every cable unplugged.

## Stage 1: 12 V input and the fan eFuses

- **Supply.** 12.0 V into J_UMBILICAL_LOGIC: pad 1 (west contact, silk "+", beside the moulded +) is +, pad 2 is −; a stock XT30 lead from any + outlet fits it the right way round (2026-12-09). Limit 0.3 A.
  - Before the first power-on, check that the wire to the "+" contact matches the moulded mark on the XT30 (see "Could not verify").
- **Expected input current with no modules and no fans: 50–150 mA (estimate).** Two FCCM bucks at 400 kHz with no load, five CAN PHYs, two hubs in reset, the LDO and LEDs.
- **Measure:**
  - TP_12V_LOGIC: 12.0 V. LED_LOGIC_12V lit at about 2 mA.
  - R_BUCK5_EN_B pad 1 (BUCK5_EN): 2.16 V at 12 V input.
  - J_FAN_1 and J_FAN_2 pin 2: 12 V. The eFuses enable through 470 k; FAN1_EN and FAN2_EN sit at their internal clamp.

## Stage 2: the 5 V stages

The bucks start on their own with 12 V present.

| Point | Expected |
|---|---|
| TP_5V_SYS (bank 1) | 5.09 V nominal, 5.074–5.223 V |
| TP_5V_BANK2 | 5.15 V nominal, 5.07–5.22 V |
| C_BUCK5_B1_VREG5 / C_BUCK5_B2_VREG5 | About 4.7 V (RT6243 VCC) |
| R_BUCK5_B1_MODE_L pad 1 (MODE) | About 0.22 V (mode 2: FCCM, 400 kHz) |
| L_BUCK5_Bn pad 1 (switch node) | 400 kHz square wave on a scope, 0 to 12 V |
| Soft start (scope on TP_5V_SYS at power-on) | Monotonic ramp of about 10 ms |
| LED_LOGIC_5V | Lit |

Raise the supply limit to 1 A. Load each bank with 1–2 A (a resistor or electronic load at TP_TAP_5V for bank 1, at C_USBC2_IN for bank 2). Check regulation within the range above and look at the inductor temperature.

## Stage 3: 3.3 V, power-good and the I2C expander

| Point | Expected |
|---|---|
| TP_3V3_CLEAN | 3.30 V; LED_LOGIC_3V3 lit |
| TP_5V_PGOOD | 3.3 V (both stages in regulation; 10 k pull-up to +3V3_CLEAN) |
| U_RECOVERY pin 2 (A1) | 3.3 V; pins 1 and 3 at 0 V, giving address 0x22 |
| SUP_REC_BOOT_EN_N (Q_REC_BOOT gate) | 3.3 V through the pull-up, so the BOOT line is off |
| SUP_REC_BOOT (Q_REC_BOOT drain) | 0 V |
| USB_NO_VBUS | 3.3 V; no Pi yet |
| USB_HUB_TREE_RST_N | 0 V; hubs held in reset |
| CAN PHY pin 3 and pin 5, each PHY | 5.09 V and 3.3 V |
| Each PHY RXD (pin 4) | 3.3 V (recessive) |

## Stage 4: the supervisor module

1. Fit a XIAO ESP32 in U_XIAO_SUP_5, component side up, USB end to the south (toward J_USBC_SUP). Fit the strap.
2. Power up. XIAO_SUP_VBUS_5V_IN (D_XIAO_SUP_VBUS pad 1) should read about 4.7–4.9 V: 5.09 V minus the Schottky drop.
3. **Flash.** Use a C-to-C cable into the module's own USB-C, from the PC, or from camera port USB 1 or USB 2 so that the Pi reaches the module through hub 2. J_USBC_SUP cannot take a standard cable (finding S1). D_XIAO_SUP_VBUS keeps the port's VBUS out of the board's 5 V.
4. **I2C scan** on D4/D5: expect 0x22. **Display (J_LOGIC_OLED_I2C):** use an OLED module with its own pull-ups removed (or 10 kΩ). The bus already has this board's 2.2 kΩ to 3.3 V and the motor core's 4.7 kΩ through pdn2's shifter, about 2.3-2.45 mA into a driver at 0.4 V; a module's 4.7 kΩ adds 0.62 mA, past the TCA9534's 3 mA point for VOL ≤ 0.4 V (TI SCPS197D 6.5; Neon review R10). Write the TCA9534 registers and check each line:
   - P0–P3 driven low: XIAOn_NRST_PAD at the R_REC_NRST_n pad reads 0 V.
   - P4 driven low: SUP_REC_BOOT reads 3.3 V. With no limb modules fitted, each XIAOn_BOOT0_PAD (R_REC_BOOT_n far end) reads 3.0 V: 1 k into the 10 k pull-down. With limb modules fitted it reads about 2.97 V (1 k into 10 k in parallel with the module's 100 k).
   - P6 reads 1 (power good).
5. **CAN TX/LED.** Toggle D9 (TWAI TX) low: LED_CANFD1_ACT lights at about 2.8 mA.
6. **Fans.** Plug in one fan. With D7 low (the gate pull-down), the fan runs at full speed. Drive 25 kHz PWM on D7 and check FAN1_PWM at J_FAN_1 pin 4 switches to ground. Read the tach on D10 (fan 1) and D6 (fan 2).
7. **ARGB.** With an ARGB strip on J_ARGB/J_ARGB_GND, drive D0. J_ARGB pin 2 should swing 0 to 5 V. The data path is not inverted (SN74LV1T34 buffer, then the 470 Ω R_ARGB_DATA). Budget the strip at 0.8 A at a 35 °C inlet, or 0.7 A in a warmer bay. F_AUX_5V sits on board copper about 23 K above the bay air, and its hold current falls about 13 mA per kelvin. At 0.8 A it may open above about a 43 °C inlet (Neon review R9).

## Stage 5: the Orange Pi link and the USB hubs

1. Connect the Pi's USB 2.0 power port to J_USBC_UPSTREAM_DATA ("SBC"). Raise the supply limit to 3 A.
2. Measure:
   - USB_HOST_VBUS_RAW at C_SBCHDR_OUT: 5.15 V once the Pi presents Rd. It is 0 V with no device attached; U_USBC_UP_CC holds the socket cold.
   - USB_NO_VBUS: goes to 0 V.
   - USB_HUB_TREE_RST_N: goes high. **If it stays low or floats, check finding V1 (no confirmed pull-up on CH334 pin 9).**
3. On the Pi, `lsusb` should show two cascaded CH334 hubs (WCH, vendor 1a86). J_USBC_SUP cannot be looped (S1), so hub 2 port 2 stays empty; the supervisor appears behind USB 1 or USB 2 when its module is cabled there.
4. Check the hub crystals with a scope through a 10× probe on HUB1_XO and HUB2_XO: 12 MHz. Measuring the crystal capacitance is not possible, so enumeration is the test.

## Stage 6: the camera ports

1. Plug a USB-C device (or a 5.1 k Rd test plug) into USB 1. TP_USBC_DATA_15W_1_VBUS should read 5.09 V.
2. Load the port to 3 A. VBUS must stay at 4.76 V or more (L71 worst case). The TPS25810 limits at 3.16–3.64 A.
3. Repeat on USB 2. It has no test point; probe C_USBC_15W_VBUS_2 at 5.15 V.
4. After an hour at 3 A, check each TPS25810 case temperature. L71's reopen clause is 100 °C.

## Stage 7: the limb modules

1. **Cut JP1 on each XIAO STM32C5 first** (finding S4). JP1 is on the module's bottom side, a copper-bridged solder jumper next to the CAN pads. After cutting, measure CANH to CANL at the module's pads: no 120 Ω path.
2. Fit the modules one at a time, component side up with the USB end east, and fit the straps.
3. With all four modules fitted, the internal bus (R_INT_CANFD_TERM_1 pads) should read 60 Ω. If it reads 20 Ω, a JP1 is still closed.
4. **Spring contacts.** With the board unpowered, check continuity from each module's bottom pads to the board nets: BOOT0 TP13 to XIAOn_BOOT0_PAD, NRST TP12, USB D− TP14, D+ TP4, D11 TP5, D12 TP6, CANH TP19, CANL TP20. Press lightly on the module. The CAN contacts sit only 0.28 mm inside their pad edges (CANH 0.281/0.279 mm, CANL 0.281/0.406 mm, after the 2026-12-08 move), so check both twice.
   At the 10.6 mm and 11.7 mm ends of the stack tolerance, confirm the strapped module seats fully and check all eight contacts without hand pressure. At 10.6 mm the contacts have only 0.10 mm nominal travel left before bottoming. At 11.7 mm the contacts have less compression and may lose continuity.
   If your multimeter has a thermocouple input, you can also check the mounted temperature during normal operation. With power off, tape an electrically insulated bead against an accessible spring barrel near its solder land, keeping the bead and wire clear of the contacts and the strap. Read the temperature after it stabilizes with the cover and fans in place.
5. Power up. Each XIAOn_VBUS_5V_IN should read about 4.7–4.9 V. Each XIAOn_3V3_LOCAL_OUT (J_EXP_B_n pin 2) should read 3.3 V.
6. **DFU.** From the Pi, assert BOOT (expander P4 low), pulse NRST (P0–P3 low for 10 ms), then release. `dfu-util -l` should list the STM32 bootloader on each module in turn.
7. **CAN.** Send frames on the internal bus between the supervisor and the limbs, then on each motor bus J_CAN_BUS_n with a 240 Ω far-end plug. The bus should read 58.7 Ω (77.6 Ω in parallel with 240 Ω).

## Probe points

| Signal | Probe point | Test point? |
|---|---|---|
| 12 V | TP_12V_LOGIC | yes |
| 5 V bank 1 | TP_5V_SYS | yes |
| 5 V bank 2 | TP_5V_BANK2 | yes |
| 3.3 V | TP_3V3_CLEAN | yes |
| Power good | TP_5V_PGOOD | yes |
| Ground | TP_LOGIC_GND | yes |
| Port 1 VBUS | TP_USBC_DATA_15W_1_VBUS | yes |
| Port 2 VBUS | C_USBC_15W_VBUS_2 pad | no test point |
| Pi VBUS | C_SBCHDR_OUT pad | no test point |
| Switch nodes | Inductor pad 1 | no test point |
| Hub reset | Q_USB_RESET drain | no test point |

None of the missing test points is needed for a pass or fail judgement; every signal can be reached on a component pad.
