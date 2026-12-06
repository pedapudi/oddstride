# Logic board placement notes

Board: 110 x 112 mm, six layers (was 110 x 95; it grew for hand space). All factory-fitted parts go on the top side. Nothing is fitted on the bottom.

`positions.csv` records the placed component centres. Spring-contact coordinates are relative to their modules. L47 defines GH latch access and module reach. The `zones` entries describe the initial supply regions. The [finished board](../tools/out/logic/logic.kicad_pcb) contains the filled copper.

## Hand space (owner rule D40)

A bare hand must pull every plug with the other plugs connected. The numbers are shared with the power boards. `verify.py` section 15 checks the ones marked yes; the block has them under `service`.

| Rule | Number | Checked here |
|---|---|---|
| XT60 plugs, body to body | 8 mm or more | yes |
| USB-C ports, center to center | 18 mm | yes |
| Plugs past the board edge: clear height above and below | 20 mm each side | no. **The robot body must keep this** |
| Upright JST GH plugs: free on the latch side across the actuator (L47) | 4 mm | yes |
| Other upright plugs, including the power headers: free on two opposite sides across the connector width | 10 mm | yes |
| Each GH8 expansion port, measured from its module centre (L47) | 40 mm maximum | yes |
| Upright plugs in a row, body to body | 3 mm | yes |
| Modules: free past both short ends, at module height. Take the strap off first | 10 mm | yes |
| Jetson fuse: for a puller, two sides / for a finger, one side | 8 / 10 mm | yes |
| Jetson fuse: clear above | 20 mm | no. The robot body must keep this |
| Screw, from the plug's center | XT60 25, USB-C 30, others 40 mm | yes |
| Cable bend room past the plug | XT60 15, USB-C 25, JST GH 10 mm | no |
| Label letters | 1.5 mm, clear of parts, near the plug | yes |

All of these are stated assumptions or the arbiter's ruling. Pull forces: USB-C 20 N (datasheets), XT60 60 N, others 30 N (assumed). "Tall" means over 5 mm by the height table in `verify.py`, or any connector with its plug in. Unknown height counts as tall.

- **Battery:** the GH2 plugs directly into the board. Pin 1 is positive and pin 2 is return.
- **Screws:** seven M3 holes. `H_LOGIC_HS_M3_3` to `_7` are new.

## Must be close

The machine-readable list is in the block at the end (`close`, `hot_loops`). In words:

- 5 V regulators: the 100 nF input capacitor is within 1.5 mm of the input and ground pads. The switch node stays on the top layer and as small as its current allows. Feedback parts sit at the feedback pin, away from the inductor.
- Run the Orin fuse clip directly to the eFuse input in wide copper.
- Each chip's capacitors sit at its supply pins. Each `U_CAN_PHY_n` has two, one at pin 3 and one at pin 5.
- Hub crystals touch the hub, on the same layer, with ground around them.
- The supervisor USB switches `Q_SUP_USB_*` sit on the pair, at hub 2, matched left and right.
- USB protection chips sit between the connector and the hub, on a straight pair.
- Each motor bus runs from the limb FDCAN spring contacts through `U_CAN_PHY_n` to its own 3-pin header `J_CAN_BUS_n` (Round 14: H on 1, L on 3, 2 open) (D74; the leg chain starts there, 4 m or less, far end at the last motor). The headers stand upright at 270 degrees with 4 mm clear on the latch side and 3 mm between plug bodies, each within 40 mm of a screw. `R_CAN_TERM_n` and `R_CAN_TERMB_n` sit beside the data header.

## Module sockets and spring contacts

- The spring contacts must sit exactly where `rigid` says, measured from the module centre with the USB end at +x. `verify.py` checks this on the finished layout.
- Turn a module and its contacts together.
- `CANH` and `CANL` pads on the limb module are only 1.5 mm apart, so their contacts are staggered along the 2.3 mm long pads. Do not move them back to the pad centres.
- Each socket has two 5.6 x 2.0 mm slots. A reusable hook-and-loop strap (5 mm wide) goes through both slots and over the module. It opens by hand. The contacts push up with up to 14 N and the sockets promise only 7 N, so the strap is required. Keep the strip under the board between the slots free of tall parts.
- The space between the two sockets is free for parts up to 5 mm tall. No connectors, buttons, test pads, lights or fuses there.
- Leave 15 mm clear past the USB end of each module for a plug. Switch off logic power before inserting or removing a limb module. The 1 kΩ CAN RX resistors limit current through an unpowered input during sequencing.
- Connect the Seeed A-02 2.4 GHz FPC antenna to the supervisor module's U.FL jack. Stick the antenna to the inside of the nonconductive cover above the expansion edge, outside the plug and wire sweep. Keep the antenna at least 10 mm from metal, copper and battery wiring. Restrain the pigtail and check RF coverage with the assembled cover. [Seeed antenna](https://www.seeedstudio.com/2-4GHz-FPC-Antenna-1-16dBi-for-XIAO-ESP32S3-p-6440.html)

## Ground and telemetry

In1 and In4 carry one continuous logic ground. The computer power board provides the only return to the motor-core star through the logic XT60. The telemetry GH4 carries 3.3 V, SDA and SCL. Pin 1 connects directly to logic ground at this end and is open on the power board. The motor CAN harness carries H and L only.

## Edges

North: one XT60 input (logic) and the computer output. Both are right-angle and hang past the edge: the input by 8.4 mm, the output by 7.6 mm. Leave 33 mm past the edge for the mated plug and wire (the last 15 mm is bend room). West: three USB-C connectors and the 12 V wire tap. The USB-C mouths must reach the board edge; `positions.csv` leaves them 0.5 mm inside because the checker wants the courtyard on the board. South: battery, display, power-board I2C and 5 V/3.3 V taps. East: the four GH3 CAN ports.

**Upright mounting:** upright works only if the bottom (south) edge stays clear, so the buttons and upright sockets there can be reached. The east edge may face down: no plug passes it. Its motor plugs still need their hand room and cable bend room. Do not put the north edge (XT60) or the west edge (USB-C) down: their plugs pass the edge. Heat and cable pull when upright are not checked.

## Heat

- The two TPS56C215 stages supply 5.1232 A and 6.012 A. Bank 1 feeds camera port 1. Bank 2 feeds camera port 2 and the Orange Pi. At 5.223 V and 93% efficiency the stages dissipate 2.01 W and 2.36 W, including winding losses. Use thermal vias into both ground planes and keep at least 15 mm between regulators.
- `U_LDO_3V3_CLEAN`: 0.8 W, 400 mm2 of copper on its tab.
- `U_EFUSE_*`: 0.03 to 0.4 W each, copper on the input and output pads.

## Stay apart

- Regulators and inductors: 10 mm from USB pairs and hub crystals.
- XT60 and 12 V copper: not under modules. `F_ORIN` (10 A 58 V ATO blade, D69) sits in clips `XF_ORIN_1` (+12V_LOGIC, left) and `XF_ORIN_2` (+12V_ORIN_IN, right), hole rows 13.5 mm apart on one line, closed backs outward, blade centred between them, as on board 1. Only the clip's own net under each blade tip. Leave 20 mm above it so a person can pull the blade.
- Spring contacts: no silkscreen or via in the pad.
- Mounting holes are bare and touch no net; keep copper 3 mm from them.

## Expansion and recovery

All expansion headers use upright JST GH8. The A ports carry clean 3.3 V, the B ports expose the corresponding module’s local 3.3 V, and the supervisor port uses its backup-capable 3.3 V. Port A pins 5 and 6 are D7 and D6. On the factory UART they receive and transmit respectively. D1 carries sync. The supervisor D2 also reaches the RGB/GPIO header. Limb A pin 7 is open and marked NC. Supervisor pins 6 and 7 carry D3 and D6. Its D7 and expander P5 sit on bare pads beside the connector. Pin 2 retains 3.3 V. The silk must show pin 1 and the full order in the service pin legends below.

The four reset branches use the module’s R26 pull-up and a 1 kΩ series resistor. P4 sinks the BOOT MOSFET gate. Release P4 for user flash. Fit the recovery capacitor beside pin 16 and route the gate pull-up to the MOSFET source.

## Wire taps and host harness

The exposed 2 × 3 mm wire pads carry 12 V logic, bank-1 5 V, clean 3.3 V and two logic returns. Each pad is bare copper and mask opening with no solder paste or assembly entry. Use strain relief on the wire harness.

- 12 V. The PDN2 logic eFuse limits at 13.77 to 17.5 A. The combined logic and Orin load is about 12.68 A. A tap load shares that branch and the system's 25 A supply.
- 5 V. TPS56C215 is rated for 12 A. Bank 1 uses 5.123 A before tap loads. The configured valley limit spans 11.73 to 15.87 A, plus inductor ripple. Check the tap path at 17.5 A.
- 3.3 V. TLV1117LV33 is rated for 1 A, with 1.1 A minimum current limit. Figure 6-8 reaches roughly 1.65 A. The copper calculation uses 1.7 A and the regulator can enter thermal shutdown. Existing loads reserve 0.2032 A. [TI TLV1117LV, §§6.5 and 7.3.1](https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf)

Connect the Orange Pi Zero 3W USB 2.0 power port to SBC using one USB-C cable. Power the Orange Pi exclusively from the logic board (D14). The logic port presents 3 A Rp and sources VBUS through the reverse-blocking eFuse after it detects Rd. Its two data lines go to the hub upstream. The two-MOSFET reset circuit senses the locally switched VBUS. The Pi must retain Rd, keep its own VBUS source disabled and force its USB controller to host in the device tree. Verify simultaneous boot, 3 A operation and hub enumeration on the bench. The old GPIO header carries sync and ground. The Orange Pi is the sole USB host. Develop over Wi-Fi or SSH and flash the modules from the Pi using USB DFU (D82). [Orange Pi Zero 3W user manual](https://cdn.promelec.ru/upload/items/2026/10/22/OrangePi_Zero3W_A733_User%20Manual_v1.0.pdf#page=9)

Use a protected 1S, 100–300 mAh pouch cell rated for at least 100 mA charging, 0.40 A continuous discharge and 0.60 A radio bursts. The standard module's listed fast charge is 50 mA, with 100 mA listed for the Plus. The 0.474 A 3.3 V load takes 0.594 A at 3.1 V after the PTC, assuming 85% conversion efficiency. The 0.75 A PTC holds 0.57 A at 50 °C and 0.49 A at 60 °C. It trips at 1.5 A at 25 °C. Its hot hold rating falls below the burst demand. The 22 µF on the VBAT net filters short edges. Qualify backup with the selected cell at low voltage and 60 °C. The cell protection provides the cell-specific fault cutoff. [Seeed XIAO ESP32-S3 power modes](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [BHFUSE derating](https://file.elecfans.com/web2/M00/2B/7A/poYBAGHTw1iAL_4DAAZebH4RYPQ382.pdf#page=3)

## Orin fault recovery and D85 power sequence

The TPS259814L uses the existing 1,033 Ω ILM resistance, 3.3 nF DVDT capacitor and open ITIMER pin. The 10 A blade remains fitted ahead of the eFuse. TCA9534 `0x22` P6 drives the Basic AO3400A gate. Its local 10 kΩ pull-down keeps the MOSFET off when the expander resets to inputs. P7 reads the active-low open-drain FLT pin with a 10 kΩ pull-up to supervisor 3.3 V. P5 remains accessible at its bare tap.

Configure P7 as input. Write P6 low before setting it to output. Log a low P7 as a fault. Re-arm only after the fault is cleared and the switch has cooled. Set P6 high for 10 ms, then set it low to release EN and let DVDT control the ramp. Poll P7 again and leave a repeated fault latched. TI requires EN/UVLO below the shutdown threshold to clear FLT. TI specifies 18.8 µs typical turn-off delay at 12 V and gives no separate minimum reset pulse. Validate the 10 ms firmware pulse on the bench. [TPS25981 §§6.5–6.7 and 7.3.5–7.3.6](https://www.ti.com/lit/ds/symlink/tps25981.pdf) · [TCA9534 §§6.5 and 8.3](https://www.ti.com/lit/ds/symlink/tca9534.pdf)

| Start stage | Fitted timing and capacitance | Capacitive inrush |
|---|---|---|
| TPS56C215 bank 1 | 100 nF SS, 10 ms nominal, 231.40 µF directly across the rail | 0.119 A nominal, 0.193 A with fast SS and high capacitance |
| TPS56C215 bank 2 | 100 nF SS, 10 ms nominal, 216.20 µF directly across the rail | 0.111 A nominal, 0.180 A with fast SS and high capacitance |
| TPS259470A on Orange Pi and each camera port | 10 nF DVDT, 0.20 V/ms typical, 4.7 µF fitted per port | 0.94 mA per board port, plus 0.20 mA per µF in the attached device. At 470 µF total, about 0.094 A typical. |
| TPS259814L on Orin | 3.3 nF DVDT, about 1.0 V/ms, 1 µF fitted plus the 1,000 µF design load | 1.001 A nominal or about 1.84 A in the fastest modeled corner. With 470 µF attached, about 0.47 A nominal. |

The values use `I = C × dV/dt`. Buck values count capacitance directly across the rails. The dV/dt model excludes running load current and unknown computer, cable and camera capacitance. Check the installed loads and concurrent startup on the bench. The two buck checks include their allocated running loads against the 11.73 A minimum valley limit. [TPS56C215 §§5.5 and 6.3.5](https://www.ti.com/lit/ds/symlink/tps56c215.pdf) · [TPS25947 §7.3.5.1](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

1. Poll the motor-core expander at 0x21 over the existing telemetry bus. The proposed off-request input is P6, active low, subject to the motor-core wiring update. The current core ties P6 to ground. An I²C timeout requests a best-effort OS shutdown and inhibits arming. A timeout does not confirm that motors are off.
2. Command zero torque/current on all four limb buses and wait for acknowledgements or the motor-core deadline. Assert soft disarm by driving 0x21 P0 high. Confirm that 0x21 P2 reports off and cross-check the measured motor rail before issuing a software power release. E-stop and fault trips remain independent.
3. Send shutdown over USB CDC to a service on the Orange Pi, which stays the USB host. If an Orin is installed, send shutdown to its service over the supervisor's local Wi-Fi. Each service must acknowledge shutdown readiness late in its OS shutdown. The host services and acknowledgment timing require a bench test.
4. After motor-off confirmation and shutdown readiness from all fitted computers, set 0x21 P4 (`PC_OFF`) high. The motor interlock lets it pull `J_LINK.14 AUX_EN` low on the computer-power board. Verify the hardware motor deadline below 1 s and the computer hold-up of about 30 s on the power boards. Unplugging the full `J_LINK` removes both battery feed and I²C. A guaranteed unplug sequence requires an early-break request that leaves the power and data contacts engaged, or independent computer hold-up.

## Machine-readable block

```json
{
 "size_mm": [
  110,
  112
 ],
 "layers": 6,
 "zones": [
  {
   "net": "LOGIC_GND",
   "layer": "In1.Cu",
   "rect_mm": [
    0.18,
    0.18,
    109.82,
    111.82
   ]
  },
  {
   "net": "LOGIC_GND",
   "layer": "In4.Cu",
   "rect_mm": [
    0.18,
    0.18,
    109.82,
    111.82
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
    6.5,
    30,
    19.5,
    41.0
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
  }
 ],
 "close": [
  {
   "ref": "Q_ORIN_REARM",
   "target": "U_EFUSE_ORIN",
   "pad": "1",
   "max_mm": 12
  },
  {
   "ref": "R_ORIN_REARM_PD",
   "target": "Q_ORIN_REARM",
   "pad": "1",
   "max_mm": 6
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
   "ref": "R_CAN_TXD_PU_1",
   "target": "U_CAN_PHY_1",
   "pad": "1",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_1",
   "target": "U_XIAO_1",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "R_CAN_TXD_PU_2",
   "target": "U_CAN_PHY_2",
   "pad": "1",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_2",
   "target": "U_XIAO_2",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "R_CAN_TXD_PU_3",
   "target": "U_CAN_PHY_3",
   "pad": "1",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_3",
   "target": "U_XIAO_3",
   "pad": "12",
   "max_mm": 8
  },
  {
   "ref": "R_CAN_TXD_PU_4",
   "target": "U_CAN_PHY_4",
   "pad": "1",
   "max_mm": 8
  },
  {
   "ref": "C_XIAO_3V3_4",
   "target": "U_XIAO_4",
   "pad": "12",
   "max_mm": 8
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
   "ref": "C_RGB_BUF",
   "target": "U_RGB_BUF",
   "pad": "5",
   "max_mm": 3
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
   "ref": "C_RECOVERY",
   "target": "U_RECOVERY",
   "pad": "16",
   "max_mm": 3.0
  },
  {
   "ref": "Q_USB_VBUS_SENSE",
   "target": "U_USB_ESD",
   "max_mm": 10,
   "reason": "Fixed upstream USB/power configuration",
   "pad": "5"
  },
  {
   "ref": "Q_USB_RESET",
   "target": "Q_USB_VBUS_SENSE",
   "max_mm": 6,
   "reason": "Fixed upstream USB/power configuration",
   "pad": "3"
  },
  {
   "ref": "R_USB_RESET_BIAS",
   "target": "Q_USB_RESET",
   "max_mm": 4,
   "reason": "Fixed upstream USB/power configuration",
   "pad": "1"
  },
  {
   "ref": "R_SBCHDR_EN_PU",
   "target": "U_EFUSE_SBC_HDR",
   "max_mm": 5,
   "reason": "Fixed upstream USB/power configuration",
   "pad": "1"
  },
  {
   "ref": "R_CAN_TERM_1",
   "target": "J_CAN_BUS_1",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "3"
  },
  {
   "ref": "R_CAN_TERMB_1",
   "target": "J_CAN_BUS_1",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "1"
  },
  {
   "ref": "R_CAN_TERM_2",
   "target": "J_CAN_BUS_2",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "1"
  },
  {
   "ref": "R_CAN_TERMB_2",
   "target": "J_CAN_BUS_2",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "1"
  },
  {
   "ref": "R_CAN_TERM_3",
   "target": "J_CAN_BUS_3",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "3"
  },
  {
   "ref": "R_CAN_TERMB_3",
   "target": "J_CAN_BUS_3",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "1"
  },
  {
   "ref": "R_CAN_TERM_4",
   "target": "J_CAN_BUS_4",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "1"
  },
  {
   "ref": "R_CAN_TERMB_4",
   "target": "J_CAN_BUS_4",
   "max_mm": 6,
   "reason": "Fixed near-end termination",
   "pad": "1"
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
  "+5V_SYS": 0.2,
  "+5V_USBC_BANK2": 0.2,
  "+5V_SBC_HDR": 0.2,
  "USBC_DATA_15W_1_VBUS": 0.2,
  "USBC_DATA_15W_2_VBUS": 0.2,
  "+5V_AUX": 0.2,
  "LIPO_IN": 0.2,
  "LIPO_UPS_VBAT_BUS": 0.2,
  "BUCK5_B1_SW": 0.2,
  "BUCK5_B2_SW": 0.2,
  "+3V3_CLEAN": 0.2,
  "LOGIC_GND": 0.2,
  "+12V_ORIN_OUT": 0.2,
  "+12V_ORIN_IN": 0.2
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
  "note": "bare hand, neighbors plugged in (arbiter ruling on D40); finger, height, screw, letter and force numbers are stated assumptions D40 applies to non-GH plugs. L47 defines the GH latch and expansion reach.",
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
  "exempt": [],
  "screwdriver": [],
  "labels": {
   "J_UMBILICAL_LOGIC_XT60": {
    "text": "12V IN",
    "x": 22.408,
    "y": 12.0,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 0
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
    "text": "SBC",
    "x": 3,
    "y": 28.4,
    "w_mm": 3.9,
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
    "x": 102.5,
    "y": 23.9,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 0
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
    "x": 109.105,
    "y": 58.695,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_CAN_BUS_4": {
    "text": "CAN4",
    "x": 101.7,
    "y": 90.6,
    "w_mm": 5.0,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_LIPO_UPS_BACKUP": {
    "text": "BAT",
    "x": 31.60,
    "y": 108.75,
    "w_mm": 4,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_LOGIC_OLED_I2C": {
    "text": "OLED",
    "x": 68.56,
    "y": 103.485,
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
    "x": 58.995,
    "y": 19.495,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_2": {
    "text": "LIMB 2",
    "x": 58.695,
    "y": 40.529,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 90
   },
   "U_XIAO_3": {
    "text": "LIMB 3",
    "x": 62.845,
    "y": 35.769,
    "w_mm": 7.8,
    "h_mm": 1.5,
    "rot": 0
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
    "text": "SYNC",
    "x": 35.29,
    "y": 106.07,
    "w_mm": 5.2,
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
    "x": 45.865,
    "y": 1.595,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_B_1": {
    "text": "B1",
    "x": 48.4,
    "y": 13.145,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_A_2": {
    "text": "A2",
    "x": 60.35,
    "y": 52.885,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_B_2": {
    "text": "B2",
    "x": 58.495,
    "y": 65.82,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_A_3": {
    "text": "A3",
    "x": 70.6,
    "y": 101.105,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_B_3": {
    "text": "B3",
    "x": 88.605,
    "y": 92.1,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_A_4": {
    "text": "A4",
    "x": 8.1,
    "y": 17.1,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 0
   },
   "J_EXP_B_4": {
    "text": "B4",
    "x": 37.365,
    "y": 72.0,
    "w_mm": 2.6,
    "h_mm": 1.5,
    "rot": 90
   },
   "J_EXP_SUP": {
    "text": "SUP",
    "x": 50.8,
    "y": 91.0,
    "w_mm": 3.9000000000000004,
    "h_mm": 1.5,
    "rot": 90
   }
  },
  "shunt_label_mm": 1.0,
  "marks": {},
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
    "GND",
    "3V3",
    "SDA",
    "SCL",
    "D2",
    "D3",
    "D6",
    "GND"
   ]
  },
  "gh_latch_mm": 4,
  "expansion_reach_mm": 40
 }
}
```

**Cooling (2026-12-05).** At 55 °C air the board needs both of the following:

- At least 3 m/s of fan air over both faces.
- A 6061 fin sink pressed through a soft 1.0 mm gap pad onto the 41.5 × 38.5 mm bottom land under both buck stages. The land is board (11.5, 66)–(53, 104.5), marked on B.Fab and kept free of bottom parts.

The sink must give at most 3.67 K/W to air. The estimate is 2.13 K/W, which puts the plate at 69 °C with every part at least 4 K inside its rating. At 2 m/s the board fails. The backup connector is a GH4 with two contacts per pole, and the board has no LiPo fuse: the protected cell limits the line (F_LIPO removed). [Thermal design](../layout/logic/airflow.md#conducted-cooling-design-2026-12-05)
