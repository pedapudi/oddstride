# Logic board placement notes

Board: 110 x 112 mm, six layers (was 110 x 95; it grew for hand space). All factory-fitted parts go on the top side. Nothing is fitted on the bottom.

`positions.csv` records the connector centre candidates and fixed components. The revised expansion-port positions are provisional. The centre and hand-clearance rules conflict at limb 2. The old layout's copper, vias and stitching have been removed from the block; `zones` holds one rough area per supply net, to be drawn properly.

## Hand space (owner rule D40)

A bare hand must pull every plug with the other plugs connected. The numbers are shared with the power boards. `verify.py` section 15 checks the ones marked yes; the block has them under `service`.

| Rule | Number | Checked here |
|---|---|---|
| XT60 plugs, body to body | 8 mm or more | yes |
| USB-C ports, center to center | 18 mm | yes |
| Plugs past the board edge: clear height above and below | 20 mm each side | no. **The robot body must keep this** |
| Upright plugs (JST GH, including all nine expansion ports, and the two power headers): free on two opposite sides, as wide as the plug | 10 mm | yes |
| Upright plugs in a row, body to body | 3 mm | yes |
| Modules: free past both short ends, at module height. Take the strap off first | 10 mm | yes |
| Jetson fuse: for a puller, two sides / for a finger, one side | 8 / 10 mm | yes |
| Jetson fuse: clear above | 20 mm | no. The robot body must keep this |
| Screw, from the plug's center | XT60 25, USB-C 30, others 40 mm | yes |
| Cable bend room past the plug | XT60 15, USB-C 25, JST GH 10 mm | no |
| Label letters | 1.5 mm, clear of parts, near the plug | yes |

All of these are stated assumptions or the arbiter's ruling. Pull forces: USB-C 20 N (datasheets), XT60 60 N, others 30 N (assumed). "Tall" means over 5 mm by the height table in `verify.py`, or any connector with its plug in. Unknown height counts as tall.

- **Exempt, done with fingertips or tweezers:** the CAN join jumpers.
- **Battery:** put a pull-apart plug in the LiPo lead, close to the board. The lead itself stays in the screw terminal. Match plus and minus on both halves of the plug.
- **Screw terminals** need a small screwdriver from above.
- **Screws:** seven M3 holes. `H_LOGIC_HS_M3_3` to `_7` are new. Use plastic standoffs on the CAN side of the gap.

## Must be close

The machine-readable list is in the block at the end (`close`, `hot_loops`). In words:

- 5 V regulators: the 100 nF input capacitor is within 1.5 mm of the input and ground pads. The switch node stays on the top layer and as small as its current allows. Feedback parts sit at the feedback pin, away from the inductor.
- The Jetson shunt `R_ORIN_SNS` has four pads. Pads 1 and 2 carry the current. Run two thin tracks from pads 3 and 4 only to `U_ORIN_MON`, side by side. Do not join pads 1 and 3, or 2 and 4, in copper.
- Each chip's capacitors sit at its supply pins. Each `U_CAN_ISO_n` has one on both sides. Each `U_CAN_PHY_n` has two, one at pin 3 and one at pin 5.
- Hub crystals touch the hub, on the same layer, with ground around them.
- The 40 MHz oscillator sits between the two MCP2518FD chips, at least 25 mm from both 5 V regulators.
- The supervisor USB switches `Q_SUP_USB_*` sit on the pair, at hub 2, matched left and right.
- USB protection chips sit between the connector and the hub, on a straight pair.
- Each motor bus runs in this order: `U_CAN_ISO_n` (across the gap), `U_CAN_PHY_n` (bus side), choke, protection diode, join header, its own 3-pin header `J_CAN_BUS_n` (Round 14: H on 1, L on 3, 2 open) (D74; the leg chain starts there, 4 m or less, far end at the last motor). The headers stand upright at 270 degrees with 10 mm clear west and east, 3 mm apart, each within 40 mm of a screw. `R_CAN_TERM_n` sits at the join header.

## Module sockets and spring contacts

- The spring contacts must sit exactly where `rigid` says, measured from the module centre with the USB end at +x. `verify.py` checks this on the finished layout.
- Turn a module and its contacts together.
- `CANH` and `CANL` pads on the limb module are only 1.5 mm apart, so their contacts are staggered along the 2.3 mm long pads. Do not move them back to the pad centres.
- Each socket has two 5.6 x 2.0 mm slots. A reusable hook-and-loop strap (5 mm wide) goes through both slots and over the module. It opens by hand. The contacts push up with up to 14 N and the sockets promise only 7 N, so the strap is required. Keep the strip under the board between the slots free of tall parts.
- The space between the two sockets is free for parts up to 5 mm tall. No connectors, buttons, test pads, lights or fuses there.
- Leave 15 mm clear past the USB end of each module for a plug. Keep metal and copper 10 mm away from the ESP32-S3 antenna end.

## Isolation gap

- Logic side: everything on LOGIC_GND. Bus side: CAN_ISO_GND, +5V_CAN_ISO_BUS, CAN_STAR_*, CAN?_?_RAW, CAN?_?_OUT, CAN?_TERM_SW_H.
- Only the five `U_CAN_ISO` chips and `C_Y_ISO1` may cross. No copper on any layer inside the gap.
- Keep 8 mm everywhere except at `C_Y_ISO1`, where the pads are 2.6 mm apart. That capacitor sits at the south end of the gap.
- Keep screws, standoffs, cable shields and the heatsink from bridging the gap. A metal part touching both sides must keep 8 mm from one of them.
- Real rating: the isolator (ISO7721DWR) is rated 5000 V rms, but the board is limited by the 2.6 mm pad gap and the capacitor's 250 V ac rating. Treat it as working insulation for 60 V motor ground noise. It is not certified safety insulation.

## Edges

North: one XT60 input (logic) and the computer output. Both are right-angle and hang past the edge: the input by 8.4 mm, the output by 7.6 mm. Leave 33 mm past the edge for the mated plug and wire (the last 15 mm is bend room). West: three USB-C connectors, the mode switch and screw terminals. The USB-C mouths must reach the board edge; `positions.csv` leaves them 0.5 mm inside because the checker wants the courtyard on the board. South: buttons, display and power-board I2C connectors. East: the four GH3 CAN ports and the join headers.

**Upright mounting:** upright works only if the bottom (south) edge stays clear, so the buttons and upright sockets there can be reached. The east edge may face down: no plug passes it. Its motor plug and jumpers still need their hand room and cable bend room. Do not put the north edge (XT60) or the west edge (USB-C) down: their plugs pass the edge. A metal support must not bridge the isolation gap. Heat and cable pull when upright are not checked.

## Heat

- `U_BUCK_5V_BANK1` and `_BANK2`: about 2.2 W each. Thermal vias into both ground planes, at least 15 mm between them.
- `U_LDO_3V3_CLEAN`: 0.8 W, 400 mm2 of copper on its tab.
- `U_EFUSE_*`: 0.03 to 0.4 W each, copper on the input and output pads.

## Stay apart

- Regulators and inductors: 25 mm from the oscillator, 10 mm from USB pairs and hub crystals.
- XT60 and 12 V copper: not under modules. `F_ORIN` (10 A 58 V ATO blade, D69) sits in clips `XF_ORIN_1` (+12V_LOGIC, left) and `XF_ORIN_2` (+12V_ORIN_IN, right), hole rows 13.5 mm apart on one line, closed backs outward, blade centred between them, as on board 1. Only the clip's own net under each blade tip. Leave 20 mm above it so a person can pull the blade.
- `U_EFUSE_SCREW` sits by the 12 V terminal.
- Spring contacts: no silkscreen or via in the pad.
- Mounting holes are bare and touch no net; keep copper 3 mm from them.

## Expansion and recovery

All expansion headers use upright JST GH8. The A ports carry clean 3.3 V, the B ports expose the corresponding module’s local 3.3 V, and the supervisor port uses its backup-capable 3.3 V. Port A pins 5 and 6 are D7 and D6. On the factory UART they receive and transmit respectively. D1 carries sync. The supervisor D2 also reaches the RGB/GPIO header. Pin 7 of the A and supervisor ports is reserved pending 5 V branch protection. The silk must show pin 1 and the full order in the service pin legends below.

The four reset branches use the module’s R26 pull-up and a 1 kΩ series resistor. P4 sinks the BOOT MOSFET gate. Release P4 for user flash. Fit the recovery capacitor beside pin 16 and route the gate pull-up to the MOSFET source.

## Machine-readable block

```json
{
 "size_mm": [
  110,
  112
 ],
 "layers": 6,
 "isolation": [
  {
   "rect_mm": [
    88.0,
    0,
    96.0,
    102
   ],
   "domains": [
    [
     "LOGIC_GND",
     "+12V_*",
     "+5V_SYS",
     "+5V_USBC_BANK2",
     "+5V_AUX",
     "+5V_SBC_HDR",
     "+3V3_CLEAN",
     "XIAO_*",
     "XIAO?_*",
     "SUP_*",
     "CAN?_MCU_*",
     "USB*",
     "HUB*",
     "BUCK5_*",
     "SYNC_*",
     "LOGIC_*",
     "LAPTOP_MODE",
     "LED_*",
     "LIPO_*",
     "SBC*",
     "UART*",
     "UP_CC*"
    ],
    [
     "CAN_ISO_GND",
     "+5V_CAN_ISO_BUS",
     "CAN_STAR_*",
     "CAN?_?_RAW",
     "CAN?_?_OUT",
     "CAN?_TERM_SW_H",
     "CAN?_ISO_?XD"
    ]
   ],
   "min_mm": 2.4
  },
  {
   "rect_mm": [
    90.8,
    102,
    93.2,
    112
   ],
   "domains": [
    [
     "LOGIC_GND",
     "+12V_*",
     "+5V_SYS",
     "+5V_USBC_BANK2",
     "+5V_AUX",
     "+5V_SBC_HDR",
     "+3V3_CLEAN",
     "XIAO_*",
     "XIAO?_*",
     "SUP_*",
     "CAN?_MCU_*",
     "USB*",
     "HUB*",
     "BUCK5_*",
     "SYNC_*",
     "LOGIC_*",
     "LAPTOP_MODE",
     "LED_*",
     "LIPO_*",
     "SBC*",
     "UART*",
     "UP_CC*"
    ],
    [
     "CAN_ISO_GND",
     "+5V_CAN_ISO_BUS",
     "CAN_STAR_*",
     "CAN?_?_RAW",
     "CAN?_?_OUT",
     "CAN?_TERM_SW_H",
     "CAN?_ISO_?XD"
    ]
   ],
   "min_mm": 2.4
  }
 ],
 "bridges": [
  "U_CAN_ISO_1",
  "U_CAN_ISO_2",
  "U_CAN_ISO_3",
  "U_CAN_ISO_4",
  "U_CAN_ISO_SUP_5",
  "C_Y_ISO1"
 ],
 "zones": [
  {
   "net": "LOGIC_GND",
   "layer": "In1.Cu",
   "rect_mm": [
    0.5,
    0.5,
    87.8,
    111.5
   ]
  },
  {
   "net": "LOGIC_GND",
   "layer": "In4.Cu",
   "rect_mm": [
    0.5,
    0.5,
    87.8,
    111.5
   ]
  },
  {
   "net": "CAN_ISO_GND",
   "layer": "In1.Cu",
   "rect_mm": [
    96.2,
    0.5,
    109.5,
    111.5
   ]
  },
  {
   "net": "CAN_ISO_GND",
   "layer": "In4.Cu",
   "rect_mm": [
    96.2,
    0.5,
    109.5,
    111.5
   ]
  },
  {
   "net": "+5V_SYS",
   "layer": "B.Cu",
   "rect_mm": [
    0.5,
    0.5,
    87.8,
    111.5
   ],
   "priority": 0
  },
  {
   "net": "+5V_CAN_ISO_BUS",
   "layer": "B.Cu",
   "rect_mm": [
    96.2,
    0.5,
    109.5,
    111.5
   ],
   "priority": 1
  },
  {
   "net": "LOGIC_GND",
   "layer": "F.Cu",
   "rect_mm": [
    0.5,
    0.5,
    87.8,
    111.5
   ],
   "priority": 22
  },
  {
   "net": "+3V3_CLEAN",
   "layer": "In3.Cu",
   "rect_mm": [
    0.5,
    0.5,
    87.8,
    111.5
   ],
   "priority": 23
  },
  {
   "net": "+5V_CAN_ISO_BUS",
   "layer": "In3.Cu",
   "rect_mm": [
    96.2,
    0.5,
    109.5,
    111.5
   ],
   "priority": 24
  },
  {
   "net": "CAN_ISO_GND",
   "layer": "F.Cu",
   "rect_mm": [
    96.2,
    0.5,
    109.5,
    111.5
   ],
   "priority": 25
  },
  {
   "net": "+12V_LOGIC",
   "layer": "F.Cu",
   "rect_mm": [
    7.6,
    2.12,
    49.48,
    93.6
   ]
  },
  {
   "net": "+12V_ORIN_OUT",
   "layer": "F.Cu",
   "rect_mm": [
    18.6,
    5.15,
    25.7,
    15.4
   ]
  },
  {
   "net": "+12V_SCREW",
   "layer": "F.Cu",
   "rect_mm": [
    2.35,
    79.22,
    8.88,
    100.27
   ]
  },
  {
   "net": "+5V_AUX",
   "layer": "F.Cu",
   "rect_mm": [
    0.5,
    12.95,
    32.6,
    88.52
   ]
  },
  {
   "net": "BUCK5_B1_SW",
   "layer": "F.Cu",
   "rect_mm": [
    16.32,
    63.05,
    32.23,
    82.5
   ]
  },
  {
   "net": "BUCK5_B2_SW",
   "layer": "F.Cu",
   "rect_mm": [
    21.45,
    83.95,
    34.53,
    92.4
   ]
  },
  {
   "net": "+5V_USBC_BANK2",
   "layer": "F.Cu",
   "rect_mm": [
    0.5,
    0.5,
    70.97,
    94.42
   ]
  },
  {
   "net": "USBC_DATA_15W_1_VBUS",
   "layer": "F.Cu",
   "rect_mm": [
    7.42,
    56.75,
    21.97,
    87.97
   ]
  },
  {
   "net": "USBC_DATA_15W_2_VBUS",
   "layer": "F.Cu",
   "rect_mm": [
    1.73,
    45.25,
    15.3,
    86.47
   ]
  },
  {
   "net": "USB_HOST_VBUS_RAW",
   "layer": "F.Cu",
   "rect_mm": [
    7.42,
    29.03,
    16.85,
    39.25
   ]
  },
  {
   "net": "+5V_SBC_HDR",
   "layer": "F.Cu",
   "rect_mm": [
    12.38,
    76.21,
    68.85,
    83.35
   ]
  },
  {
   "net": "LIPO_UPS_VBAT_BUS",
   "layer": "F.Cu",
   "rect_mm": [
    38.0,
    59.52,
    46.77,
    93.8
   ]
  },
  {
   "net": "LIPO_IN",
   "layer": "F.Cu",
   "rect_mm": [
    42.28,
    89.4,
    70.18,
    93.8
   ]
  },
  {
   "net": "+12V_ORIN_IN",
   "layer": "F.Cu",
   "rect_mm": [
    18.89,
    16.2,
    31.0,
    24.11
   ]
  },
  {
   "net": "+12V_ORIN_SNS",
   "layer": "F.Cu",
   "rect_mm": [
    22.0,
    11.0,
    30.6,
    19.2
   ]
  }
 ],
 "close": [
  {
   "ref": "C_CAN_PHY_VCC_SUP",
   "target": "U_CAN_PHY_SUP_5",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VIO_SUP",
   "target": "U_CAN_PHY_SUP_5",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VCC_4",
   "target": "U_CAN_PHY_4",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VIO_4",
   "target": "U_CAN_PHY_4",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VCC_3",
   "target": "U_CAN_PHY_3",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VIO_3",
   "target": "U_CAN_PHY_3",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VCC_2",
   "target": "U_CAN_PHY_2",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VIO_2",
   "target": "U_CAN_PHY_2",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VCC_1",
   "target": "U_CAN_PHY_1",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_CAN_PHY_VIO_1",
   "target": "U_CAN_PHY_1",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_ISO_VCC1_1",
   "target": "U_CAN_ISO_1",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_ISO_VCC2_1",
   "target": "U_CAN_ISO_1",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_CAN_TXD_PU_1",
   "target": "U_CAN_ISO_1",
   "pad": "5",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_1",
   "target": "U_XIAO_1",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "C_ISO_VCC1_2",
   "target": "U_CAN_ISO_2",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_ISO_VCC2_2",
   "target": "U_CAN_ISO_2",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_CAN_TXD_PU_2",
   "target": "U_CAN_ISO_2",
   "pad": "5",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_2",
   "target": "U_XIAO_2",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "C_ISO_VCC1_3",
   "target": "U_CAN_ISO_3",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_ISO_VCC2_3",
   "target": "U_CAN_ISO_3",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_CAN_TXD_PU_3",
   "target": "U_CAN_ISO_3",
   "pad": "5",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_3",
   "target": "U_XIAO_3",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "C_ISO_VCC1_4",
   "target": "U_CAN_ISO_4",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_ISO_VCC2_4",
   "target": "U_CAN_ISO_4",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_CAN_TXD_PU_4",
   "target": "U_CAN_ISO_4",
   "pad": "5",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_4",
   "target": "U_XIAO_4",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "C_ISO_VCC1_SUP",
   "target": "U_CAN_ISO_SUP_5",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "C_ISO_VCC2_SUP",
   "target": "U_CAN_ISO_SUP_5",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "C_CAN5V_BULK",
   "target": "J_CAN5V_IN",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "Y_USB_HUB1",
   "target": "U_USB_HUB_1",
   "pad": "16",
   "max_mm": 8
  },
  {
   "ref": "C_USB_HUB1_DEC",
   "target": "U_USB_HUB_1",
   "pad": "13",
   "max_mm": 5
  },
  {
   "ref": "C_USB_HUB1_V5_HF",
   "target": "U_USB_HUB_1",
   "pad": "12",
   "max_mm": 5
  },
  {
   "ref": "C_SUP_MCP1_DEC",
   "target": "U_SUP_CANFD_CTRL",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_SUP_OSC_DAMP_1",
   "target": "Y_SUP_CANFD_40M",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "U_USBC_15W_ESD_1",
   "target": "J_USBC_DATA_15W_1",
   "pad": "A6",
   "max_mm": 9
  },
  {
   "ref": "C_USBC1_IN_HF",
   "target": "U_USBC_PORT_1",
   "pad": "2",
   "max_mm": 5
  },
  {
   "ref": "Y_USB_HUB2",
   "target": "U_USB_HUB_2",
   "pad": "16",
   "max_mm": 8
  },
  {
   "ref": "C_USB_HUB2_DEC",
   "target": "U_USB_HUB_2",
   "pad": "13",
   "max_mm": 5
  },
  {
   "ref": "C_USB_HUB2_V5_HF",
   "target": "U_USB_HUB_2",
   "pad": "12",
   "max_mm": 5
  },
  {
   "ref": "C_SUP_MCP2_DEC",
   "target": "U_SUP_CANFD_CTRL_2",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_SUP_OSC_DAMP_2",
   "target": "Y_SUP_CANFD_40M",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "U_USBC_15W_ESD_2",
   "target": "J_USBC_DATA_15W_2",
   "pad": "A6",
   "max_mm": 9
  },
  {
   "ref": "C_USBC2_IN_HF",
   "target": "U_USBC_PORT_2",
   "pad": "2",
   "max_mm": 5
  },
  {
   "ref": "C_SUP_OSC_DEC",
   "target": "Y_SUP_CANFD_40M",
   "pad": "4",
   "max_mm": 4
  },
  {
   "ref": "C_SUP_PHY_VIO",
   "target": "U_SUP_CANFD_PHY",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_SUP_PHY_VCC",
   "target": "U_SUP_CANFD_PHY",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "U_USB_ESD",
   "target": "J_USBC_UPSTREAM_DATA",
   "pad": "A6",
   "max_mm": 9
  },
  {
   "ref": "C_SBCUSB_IN",
   "target": "U_EFUSE_SBC_USB",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_SBCHDR_IN",
   "target": "U_EFUSE_SBC_HDR",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_LDO3V3_IN",
   "target": "U_LDO_3V3_CLEAN",
   "pad": "3",
   "max_mm": 6
  },
  {
   "ref": "C_LDO3V3_OUT",
   "target": "U_LDO_3V3_CLEAN",
   "pad": "2",
   "max_mm": 7
  },
  {
   "ref": "L_BUCK5_B1",
   "target": "U_BUCK_5V_BANK1",
   "pad": "6",
   "max_mm": 9
  },
  {
   "ref": "C_BUCK5_B1_IN_HF",
   "target": "U_BUCK_5V_BANK1",
   "pad": "2",
   "max_mm": 4
  },
  {
   "ref": "C_BUCK5_B1_IN_HF2",
   "target": "U_BUCK_5V_BANK1",
   "pad": "11",
   "max_mm": 4
  },
  {
   "ref": "C_BUCK5_B1_IN1",
   "target": "U_BUCK_5V_BANK1",
   "pad": "2",
   "max_mm": 6
  },
  {
   "ref": "C_BUCK5_B1_BOOT",
   "target": "U_BUCK_5V_BANK1",
   "pad": "1",
   "max_mm": 5
  },
  {
   "ref": "C_BUCK5_B1_VREG5",
   "target": "U_BUCK_5V_BANK1",
   "pad": "17",
   "max_mm": 5
  },
  {
   "ref": "R_BUCK5_B1_FB_BOT",
   "target": "U_BUCK_5V_BANK1",
   "pad": "13",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B1_FB_TOP",
   "target": "U_BUCK_5V_BANK1",
   "pad": "13",
   "max_mm": 6
  },
  {
   "ref": "C_BUCK5_B1_FF",
   "target": "U_BUCK_5V_BANK1",
   "pad": "13",
   "max_mm": 7
  },
  {
   "ref": "C_BUCK5_B1_SS",
   "target": "U_BUCK_5V_BANK1",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_BUCK5_B1_MODE_H",
   "target": "U_BUCK_5V_BANK1",
   "pad": "18",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B1_MODE_L",
   "target": "U_BUCK_5V_BANK1",
   "pad": "18",
   "max_mm": 6
  },
  {
   "ref": "R_PORT1_ILM",
   "target": "U_EFUSE_PORT_1",
   "pad": "9",
   "max_mm": 5
  },
  {
   "ref": "C_PORT1_DVDT",
   "target": "U_EFUSE_PORT_1",
   "pad": "7",
   "max_mm": 5
  },
  {
   "ref": "C_PORT1_IN",
   "target": "U_EFUSE_PORT_1",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_USBC_15W_VBUS_1",
   "target": "U_EFUSE_PORT_1",
   "pad": "6",
   "max_mm": 7
  },
  {
   "ref": "L_BUCK5_B2",
   "target": "U_BUCK_5V_BANK2",
   "pad": "6",
   "max_mm": 9
  },
  {
   "ref": "C_BUCK5_B2_IN_HF",
   "target": "U_BUCK_5V_BANK2",
   "pad": "2",
   "max_mm": 4
  },
  {
   "ref": "C_BUCK5_B2_IN_HF2",
   "target": "U_BUCK_5V_BANK2",
   "pad": "11",
   "max_mm": 4
  },
  {
   "ref": "C_BUCK5_B2_IN1",
   "target": "U_BUCK_5V_BANK2",
   "pad": "2",
   "max_mm": 6
  },
  {
   "ref": "C_BUCK5_B2_BOOT",
   "target": "U_BUCK_5V_BANK2",
   "pad": "1",
   "max_mm": 5
  },
  {
   "ref": "C_BUCK5_B2_VREG5",
   "target": "U_BUCK_5V_BANK2",
   "pad": "17",
   "max_mm": 5
  },
  {
   "ref": "R_BUCK5_B2_FB_BOT",
   "target": "U_BUCK_5V_BANK2",
   "pad": "13",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B2_FB_TOP",
   "target": "U_BUCK_5V_BANK2",
   "pad": "13",
   "max_mm": 6
  },
  {
   "ref": "C_BUCK5_B2_FF",
   "target": "U_BUCK_5V_BANK2",
   "pad": "13",
   "max_mm": 7
  },
  {
   "ref": "C_BUCK5_B2_SS",
   "target": "U_BUCK_5V_BANK2",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "R_BUCK5_B2_MODE_H",
   "target": "U_BUCK_5V_BANK2",
   "pad": "18",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B2_MODE_L",
   "target": "U_BUCK_5V_BANK2",
   "pad": "18",
   "max_mm": 6
  },
  {
   "ref": "R_PORT2_ILM",
   "target": "U_EFUSE_PORT_2",
   "pad": "9",
   "max_mm": 5
  },
  {
   "ref": "C_PORT2_DVDT",
   "target": "U_EFUSE_PORT_2",
   "pad": "7",
   "max_mm": 5
  },
  {
   "ref": "C_PORT2_IN",
   "target": "U_EFUSE_PORT_2",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_USBC_15W_VBUS_2",
   "target": "U_EFUSE_PORT_2",
   "pad": "6",
   "max_mm": 7
  },
  {
   "ref": "R_ORIN_ILM",
   "target": "U_EFUSE_ORIN",
   "pad": "9",
   "max_mm": 5
  },
  {
   "ref": "C_ORIN_DVDT",
   "target": "U_EFUSE_ORIN",
   "pad": "7",
   "max_mm": 5
  },
  {
   "ref": "C_ORIN_IN",
   "target": "U_EFUSE_ORIN",
   "pad": "5",
   "max_mm": 6
  },
  {
   "ref": "C_ORIN_OUT",
   "target": "U_EFUSE_ORIN",
   "pad": "6",
   "max_mm": 5
  },
  {
   "ref": "D_ORIN_OUT",
   "target": "U_EFUSE_ORIN",
   "pad": "6",
   "max_mm": 8
  },
  {
   "ref": "R_SCREW_ILM",
   "target": "U_EFUSE_SCREW",
   "pad": "9",
   "max_mm": 5
  },
  {
   "ref": "C_SCREW_DVDT",
   "target": "U_EFUSE_SCREW",
   "pad": "7",
   "max_mm": 5
  },
  {
   "ref": "C_SCREW_IN",
   "target": "U_EFUSE_SCREW",
   "pad": "5",
   "max_mm": 5
  },
  {
   "ref": "C_SCREW_OUT",
   "target": "U_EFUSE_SCREW",
   "pad": "6",
   "max_mm": 5
  },
  {
   "ref": "D_SCREW_OUT",
   "target": "U_EFUSE_SCREW",
   "pad": "6",
   "max_mm": 8
  },
  {
   "ref": "R_SCREW_EN_B",
   "target": "U_EFUSE_SCREW",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "R_CAN_SPARE_12",
   "target": "JP_CAN_JOIN_ALL",
   "pad": "6",
   "max_mm": 10
  },
  {
   "ref": "C_RGB_BUF",
   "target": "U_RGB_BUF",
   "pad": "5",
   "max_mm": 3
  },
  {
   "ref": "XF_ORIN_2",
   "target": "R_ORIN_SNS",
   "pad": "1",
   "max_mm": 12
  },
  {
   "ref": "Q_PORT1_EN",
   "target": "U_EFUSE_PORT_1",
   "pad": "1",
   "max_mm": 9
  },
  {
   "ref": "Q_PORT2_EN",
   "target": "U_EFUSE_PORT_2",
   "pad": "1",
   "max_mm": 9
  },
  {
   "ref": "Q_SBCUSB_EN",
   "target": "U_EFUSE_SBC_USB",
   "pad": "1",
   "max_mm": 9
  },
  {
   "ref": "R_ORIN_SNS",
   "target": "U_EFUSE_ORIN",
   "pad": "5",
   "max_mm": 8
  },
  {
   "ref": "U_ORIN_MON",
   "target": "R_ORIN_SNS",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "C_ORIN_MON",
   "target": "U_ORIN_MON",
   "pad": "1",
   "max_mm": 4
  },
  {
   "ref": "R_ORIN_LIM_A",
   "target": "U_ORIN_MON",
   "pad": "3",
   "max_mm": 5
  },
  {
   "ref": "R_ORIN_ALERT",
   "target": "U_EFUSE_ORIN",
   "pad": "1",
   "max_mm": 8
  },
  {
   "ref": "C_ORIN_EN",
   "target": "U_EFUSE_ORIN",
   "pad": "1",
   "max_mm": 8
  },
  {
   "ref": "C_RECOVERY",
   "target": "U_RECOVERY",
   "pad": "16",
   "max_mm": 3.0
  }
 ],
 "hot_loops": [
  {
   "refs": [
    "U_BUCK_5V_BANK1",
    "C_BUCK5_B1_IN_HF",
    "C_BUCK5_B1_IN1"
   ],
   "max_span_mm": 9
  },
  {
   "refs": [
    "U_BUCK_5V_BANK2",
    "C_BUCK5_B2_IN_HF",
    "C_BUCK5_B2_IN1"
   ],
   "max_span_mm": 9
  }
 ],
 "rigid": {
  "U_XIAO_SUP_5": {
   "POGO_SUP_MTDI": [
    8.632,
    -1.2975
   ],
   "POGO_SUP_MTDO": [
    8.632,
    1.2425
   ],
   "POGO_SUP_EN": [
    6.092,
    -1.2975
   ],
   "POGO_SUP_MTMS": [
    3.552,
    -1.2975
   ],
   "POGO_SUP_MTCK": [
    3.552,
    1.2425
   ],
   "POGO_SUP_USB_DM": [
    1.012,
    -1.2975
   ],
   "POGO_SUP_USB_DP": [
    1.012,
    1.2425
   ],
   "POGO_SUP_VBAT": [
    0.382,
    -4.4725
   ]
  },
  "U_XIAO_1": {
   "POGO_XIAO1_D11_RX": [
    3.862,
    5.044
   ],
   "POGO_XIAO1_D12_TX": [
    1.322,
    5.044
   ],
   "POGO_XIAO1_NRST": [
    6.162,
    -1.236
   ],
   "POGO_XIAO1_USB_DM": [
    3.622,
    -1.236
   ],
   "POGO_XIAO1_USB_DP": [
    3.622,
    1.294
   ],
   "POGO_XIAO1_BOOT": [
    1.082,
    -1.236
   ],
   "POGO_XIAO1_CANH": [
    -8.55,
    -4.1
   ],
   "POGO_XIAO1_CANL": [
    -10.05,
    -5.95
   ]
  },
  "U_XIAO_2": {
   "POGO_XIAO2_D11_RX": [
    3.862,
    5.044
   ],
   "POGO_XIAO2_D12_TX": [
    1.322,
    5.044
   ],
   "POGO_XIAO2_NRST": [
    6.162,
    -1.236
   ],
   "POGO_XIAO2_USB_DM": [
    3.622,
    -1.236
   ],
   "POGO_XIAO2_USB_DP": [
    3.622,
    1.294
   ],
   "POGO_XIAO2_BOOT": [
    1.082,
    -1.236
   ],
   "POGO_XIAO2_CANH": [
    -8.55,
    -4.1
   ],
   "POGO_XIAO2_CANL": [
    -10.05,
    -5.95
   ]
  },
  "U_XIAO_3": {
   "POGO_XIAO3_D11_RX": [
    3.862,
    5.044
   ],
   "POGO_XIAO3_D12_TX": [
    1.322,
    5.044
   ],
   "POGO_XIAO3_NRST": [
    6.162,
    -1.236
   ],
   "POGO_XIAO3_USB_DM": [
    3.622,
    -1.236
   ],
   "POGO_XIAO3_USB_DP": [
    3.622,
    1.294
   ],
   "POGO_XIAO3_BOOT": [
    1.082,
    -1.236
   ],
   "POGO_XIAO3_CANH": [
    -8.55,
    -4.1
   ],
   "POGO_XIAO3_CANL": [
    -10.05,
    -5.95
   ]
  },
  "U_XIAO_4": {
   "POGO_XIAO4_D11_RX": [
    3.862,
    5.044
   ],
   "POGO_XIAO4_D12_TX": [
    1.322,
    5.044
   ],
   "POGO_XIAO4_NRST": [
    6.162,
    -1.236
   ],
   "POGO_XIAO4_USB_DM": [
    3.622,
    -1.236
   ],
   "POGO_XIAO4_USB_DP": [
    3.622,
    1.294
   ],
   "POGO_XIAO4_BOOT": [
    1.082,
    -1.236
   ],
   "POGO_XIAO4_CANH": [
    -8.55,
    -4.1
   ],
   "POGO_XIAO4_CANL": [
    -10.05,
    -5.95
   ]
  }
 },
 "neck_mm": {
  "+12V_LOGIC": 0.2,
  "+12V_SCREW": 0.2,
  "+5V_SYS": 0.2,
  "+5V_USBC_BANK2": 0.2,
  "+5V_SBC_HDR": 0.2,
  "USB_HOST_VBUS_RAW": 0.2,
  "USBC_DATA_15W_1_VBUS": 0.2,
  "USBC_DATA_15W_2_VBUS": 0.2,
  "+5V_AUX": 0.2,
  "LIPO_IN": 0.2,
  "LIPO_UPS_VBAT_BUS": 0.2,
  "BUCK5_B1_SW": 0.2,
  "BUCK5_B2_SW": 0.2,
  "+3V3_CLEAN": 0.2,
  "+5V_CAN_ISO_BUS": 0.2,
  "LOGIC_GND": 0.2,
  "CAN_ISO_GND": 0.2,
  "+12V_ORIN_OUT": 0.2,
  "+12V_ORIN_IN": 0.2,
  "+12V_ORIN_SNS": 0.2
 },
 "preroute": [],
 "pair_pour_gap_mm": 0.4,
 "pour_min_mm": 0.3,
 "power_only_bottom": true,
 "stitch": [],
 "via_drop": [],
 "joined": [],
 "plane_layer": {
  "+12V_LOGIC": "B.Cu",
  "+5V_SYS": "B.Cu",
  "+5V_USBC_BANK2": "B.Cu",
  "USB_HOST_VBUS_RAW": "B.Cu",
  "USBC_DATA_15W_1_VBUS": "B.Cu",
  "USBC_DATA_15W_2_VBUS": "B.Cu",
  "LIPO_UPS_VBAT_BUS": "B.Cu",
  "+5V_SBC_HDR": "B.Cu",
  "+5V_AUX": "B.Cu",
  "LIPO_IN": "B.Cu"
 },
 "power_vias": [],
 "soft": [],
 "service": {
  "note": "bare hand, neighbors plugged in (arbiter ruling on D40); finger, height, screw, letter and force numbers are stated assumptions",
  "upright_mm": 10,
  "low_part_mm": 5,
  "row_gap_mm": 3,
  "xt60_body_gap_mm": 8,
  "usbc_center_mm": 18,
  "module_end_mm": 10,
  "edge_clear_mm": 20,
  "fuse_mm": {
   "above": 20,
   "side_min": 8,
   "one_side": 10
  },
  "support_mm": {
   "XT60": 25,
   "USBC": 30,
   "other": 40
  },
  "label_mm": 1.5,
  "cable_room_mm": {
   "XT60": 15,
   "USBC": 25,
   "GH": 10
  },
  "pull_n": {
   "USBC": 20,
   "XT60": 60,
   "other": 30
  },
  "exempt": [
   "JP_CAN_JOIN_12",
   "JP_CAN_JOIN_34",
   "JP_CAN_JOIN_ALL"
  ],
  "screwdriver": [
   "J_SCREW_LOGIC_12V",
   "J_SCREW_LOGIC_5V",
   "J_SCREW_LOGIC_3V3",
   "J_LIPO_UPS_BACKUP"
  ],
  "labels": {
   "J_UMBILICAL_LOGIC_XT60": {
    "text": "12V IN",
    "x": 14.9,
    "y": 17.875,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_ORIN_12V_XT60": {
    "text": "JETSON",
    "x": 20.9,
    "y": 8.88,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_USBC_UPSTREAM_DATA": {
    "text": "USB UP",
    "x": 4.66,
    "y": 42.5,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_USBC_DATA_15W_1": {
    "text": "USB 1",
    "x": 4.16,
    "y": 65.5,
    "w_mm": 6.55,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_USBC_DATA_15W_2": {
    "text": "USB 2",
    "x": 4.16,
    "y": 47.5,
    "w_mm": 6.55,
    "h_mm": 1.5,
    "rot": 0
   },
   "F_ORIN": {
    "text": "10A JETSON",
    "x": 31.9,
    "y": 38.8,
    "w_mm": 12.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_CAN_BUS_1": {
    "text": "CAN1",
    "x": 95.7,
    "y": 14.35,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_CAN_BUS_2": {
    "text": "CAN2",
    "x": 103.9,
    "y": 47.9,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_CAN_BUS_3": {
    "text": "CAN3",
    "x": 92.75,
    "y": 52.9,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_CAN_BUS_4": {
    "text": "CAN4",
    "x": 92.75,
    "y": 86.6,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_CAN5V_IN": {
    "text": "CAN 5V",
    "x": 97.9,
    "y": 111.0,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_LIPO_UPS_BACKUP": {
    "text": "BAT",
    "x": 19.5,
    "y": 107.0,
    "w_mm": 4.05,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_LOGIC_OLED_I2C": {
    "text": "OLED",
    "x": 60.0,
    "y": 95.5,
    "w_mm": 5.3,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_QWIIC_SUP_PDN": {
    "text": "PDN I2C",
    "x": 76.0,
    "y": 103.5,
    "w_mm": 9.05,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_SCREW_LOGIC_12V": {
    "text": "12V",
    "x": 1.4,
    "y": 99.0,
    "w_mm": 4.05,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_SCREW_LOGIC_5V": {
    "text": "5V",
    "x": 11.6,
    "y": 19.7,
    "w_mm": 2.8,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_SCREW_LOGIC_3V3": {
    "text": "3V3",
    "x": 13.2,
    "y": 16.0,
    "w_mm": 4.05,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_SUP_5": {
    "text": "SUPV",
    "x": 35.6,
    "y": 62.12,
    "w_mm": 5.3,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_1": {
    "text": "LIMB 1",
    "x": 66.0,
    "y": 22.23,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_2": {
    "text": "LIMB 2",
    "x": 66.0,
    "y": 37.02,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_3": {
    "text": "LIMB 3",
    "x": 66.0,
    "y": 48.33,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_4": {
    "text": "LIMB 4",
    "x": 35.6,
    "y": 39.23,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_SBC_GPIO_5V": {
    "text": "PI 5V",
    "x": 35.29,
    "y": 106.07,
    "w_mm": 6.55,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_SUP_RGB_GPIO": {
    "text": "RGB IO",
    "x": 77.28,
    "y": 81.79,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_A_1": {
    "text": "A1",
    "x": 56.245,
    "y": 10.665,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_B_1": {
    "text": "B1",
    "x": 66.5,
    "y": 16.81,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_A_2": {
    "text": "A2",
    "x": 67.53,
    "y": 34.275,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_B_2": {
    "text": "B2",
    "x": 66.035,
    "y": 58.075,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_A_3": {
    "text": "A3",
    "x": 60.855,
    "y": 97.58,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_B_3": {
    "text": "B3",
    "x": 73.0,
    "y": 105.03,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_A_4": {
    "text": "A4",
    "x": 46.653,
    "y": 27.125,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_B_4": {
    "text": "B4",
    "x": 39.995,
    "y": 75.995,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_SUP": {
    "text": "SUP",
    "x": 54.695,
    "y": 110.59,
    "w_mm": 3.9000000000000004,
    "h_mm": 1.5,
    "rot": 0
   }
  },
  "shunt_label_mm": 1.0,
  "shunts": {
   "JP_CAN_JOIN_ALL": [
    {
     "text": "2-4 JOIN",
     "x": 94.4,
     "y": 91.9,
     "rot": 0,
     "w_mm": 6.6,
     "h_mm": 1.0
    },
    {
     "text": "4-6 UNUSED",
     "x": 92.0,
     "y": 94.9,
     "rot": 0,
     "w_mm": 8.2,
     "h_mm": 1.0
    },
    {
     "text": "6-8 SPARE",
     "x": 92.4,
     "y": 97.0,
     "rot": 0,
     "w_mm": 7.4,
     "h_mm": 1.0
    }
   ]
  },
  "marks": {
   "J_CAN5V_IN": {
    "text": "+",
    "pad": "1",
    "x": 95.7,
    "y": 102.4,
    "w_mm": 1.5,
    "h_mm": 1.5
   }
  },
  "pin_legends": {
   "J_EXP_A_1": [
    "1 GND",
    "3V3",
    "SDA",
    "SCL",
    "D7 RX (peer TX)",
    "D6 TX (peer RX)",
    "NC",
    "GND"
   ],
   "J_EXP_B_1": [
    "1 GND",
    "3V3",
    "SCK",
    "MISO",
    "MOSI",
    "D2",
    "D0",
    "D3"
   ],
   "J_EXP_A_2": [
    "1 GND",
    "3V3",
    "SDA",
    "SCL",
    "D7 RX (peer TX)",
    "D6 TX (peer RX)",
    "NC",
    "GND"
   ],
   "J_EXP_B_2": [
    "1 GND",
    "3V3",
    "SCK",
    "MISO",
    "MOSI",
    "D2",
    "D0",
    "D3"
   ],
   "J_EXP_A_3": [
    "1 GND",
    "3V3",
    "SDA",
    "SCL",
    "D7 RX (peer TX)",
    "D6 TX (peer RX)",
    "NC",
    "GND"
   ],
   "J_EXP_B_3": [
    "1 GND",
    "3V3",
    "SCK",
    "MISO",
    "MOSI",
    "D2",
    "D0",
    "D3"
   ],
   "J_EXP_A_4": [
    "1 GND",
    "3V3",
    "SDA",
    "SCL",
    "D7 RX (peer TX)",
    "D6 TX (peer RX)",
    "NC",
    "GND"
   ],
   "J_EXP_B_4": [
    "1 GND",
    "3V3",
    "SCK",
    "MISO",
    "MOSI",
    "D2",
    "D0",
    "D3"
   ],
   "J_EXP_SUP": [
    "1 GND",
    "3V3",
    "SDA",
    "SCL",
    "D2",
    "P5",
    "NC",
    "GND"
   ]
  }
 }
}
```
