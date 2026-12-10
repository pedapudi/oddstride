# Logic board placement notes

Board: 110 x 112 mm, six layers (was 110 x 95; it grew for hand space). All factory-fitted parts go on the top side. Nothing is fitted on the bottom.

`positions.csv` records the placed component centres. Spring-contact coordinates are relative to their modules. L47 defines GH latch access and module reach. The `zones` entries describe the initial supply regions. The [finished board](../tools/out/logic/logic.kicad_pcb) contains the filled copper.

## Hand space (owner rule D40)

A bare hand must pull every plug with the other plugs connected. The numbers are shared with the power boards. `verify.py` section 15 checks the ones marked yes; the block has them under `service`.

| Rule | Number | Checked here |
|---|---|---|
| 12 V XT30 plugs, body to body | 8 mm or more | no longer applies: one 12 V plug is left |
| USB-C ports, center to center | 18 mm | yes |
| Plugs past the board edge: clear height above and below | 20 mm each side | no. **The robot body must keep this** |
| Upright JST GH plugs: free on the latch side across the actuator (L47) | 4 mm | yes |
| Other upright plugs, including the power and fan headers: free on two opposite sides across the connector width | 10 mm | yes. An open board edge on one side counts as access (`verify.py`): `FAN 2` has the board edge to its north, with the ARGB header `J_ARGB` 8.4 mm to its south |
| Each GH8 expansion port, measured from its module centre (L47) | 40 mm maximum | yes |
| Upright plugs in a row, body to body | 3 mm | yes |
| Modules: free past both short ends, at module height. Take the strap off first | 10 mm | yes |
| Screw, from the plug's center (soft heuristic for board flex, which goes as F × L³) | XT30 25, USB-C 30, others 40 mm | yes, by flex: within 10 % of the heuristic's flex (L at most 1.032 × the distance). J_CAN_BUS_2 (40.3 mm) and J_EXP_A_2 (40.5 mm) to H_LOGIC_HS_M3_5 pass this way |
| Cable bend room past the plug | XT30 15, USB-C 25, JST GH 10 mm | no |
| Label letters | 1.5 mm, clear of parts, near the plug | yes |

All of these are stated assumptions or the arbiter's ruling. Pull forces: USB-C 20 N (datasheets), XT30 60 N (assumed, kept from the XT60), others 30 N (assumed). "Tall" means over 5 mm by the height table in `verify.py`, or any connector with its plug in. Unknown height counts as tall.

- **Screws:** seven M3 holes. `H_LOGIC_HS_M3_3` to `_7` are new.

## Must be close

The machine-readable list is in the block at the end (`close`, `hot_loops`). In words:

- 5 V regulators: the 100 nF input capacitor is within 1.5 mm of the input and ground pads. The switch node stays on the top layer and as small as its current allows. Feedback parts sit at the feedback pin, away from the inductor.
- Each fan PTC sits between the 12 V feed pour and its header's pin 2, in short wide copper. The PWM switch sits near the header's pin 4.
- Each chip's capacitors sit at its supply pins. Each `U_CAN_PHY_n` has two, one at pin 3 and one at pin 5.
- Hub crystals touch the hub, on the same layer, with ground around them.
- The supervisor USB switches `Q_SUP_USB_*` sit on the pair, at hub 2, matched left and right.
- USB protection chips sit between the connector and the hub, on a straight pair.
- Each motor bus runs from the limb FDCAN spring contacts through `U_CAN_PHY_n` to its own 3-pin header `J_CAN_BUS_n` (Round 14: H on 1, L on 3, 2 open) (D74; the leg chain starts there, 4 m or less, far end at the last motor). The headers stand upright at 270 degrees with 4 mm clear on the latch side and 3 mm between plug bodies, each within 40 mm of a screw. `R_CAN_TERM_n` and `R_CAN_TERMB_n` sit beside the data header.

## Module sockets and spring contacts

- The spring contacts must sit exactly where `rigid` says, measured from the module centre with the USB end at +x. `verify.py` checks this on the finished layout.
- Turn a module and its contacts together.
- `CANH` and `CANL` pads on the limb module (TP19, TP20: 2.032 x 1.016 mm, 1.502 mm apart) are too close for two 2.1 mm contact pads, so the contacts are staggered along the pads, 2.35 mm apart. Each contact keeps at least 0.279 mm to its pad edge, the most the CANL contact's clearance to the socket row allows. Do not move them back to the pad centres.
- Each socket has two 5.6 x 2.0 mm slots. A reusable hook-and-loop strap (5 mm wide) goes through both slots and over the module. It opens by hand. The contacts push up with up to 14 N and the sockets promise only 7 N, so the strap is required. Keep the strip under the board between the slots free of tall parts.
- The space between the two sockets is free for parts up to 5 mm tall. No connectors, buttons, test pads, lights or fuses there.
- Leave 15 mm clear past the USB end of each module for a plug. Switch off logic power before inserting or removing a limb module. The 1 kΩ CAN RX resistors limit current through an unpowered input during sequencing.
- The supervisor socket takes any XIAO ESP32 (S3, C5, C6, C3). The board uses only the module's edge pins, so no module's bottom pads are needed. See "Supervisor module" below.
- Connect the Seeed A-02 2.4 GHz FPC antenna to the supervisor module's U.FL jack. Stick the antenna to the inside of the nonconductive cover above the expansion edge, outside the plug and wire sweep. Keep the antenna at least 10 mm from metal, copper and battery wiring. Restrain the pigtail and check RF coverage with the assembled cover. [Seeed antenna](https://www.seeedstudio.com/2-4GHz-FPC-Antenna-1-16dBi-for-XIAO-ESP32S3-p-6440.html)

## Supervisor module

Owner: "i want to be able to switch between different xiao boards. let's make lipo optional. flashing the supervisor from the orange pi or jetson is still desirable."

The socket fits any XIAO ESP32: the S3, C5, C6 and C3 share the 14 edge pins. The board uses those pins and nothing on the module's underside. Each pin is assigned so that no board load holds a boot-strap pin at reset on any of these modules. Strap pins: S3 GPIO 0, 3, 45, 46; C5 GPIO 2, 3, 7, 25-28; C6 GPIO 8, 9, 15; C3 GPIO 2, 8, 9.

| Pin | S3 / C5 / C6 / C3 GPIO | Board use | Why this pin |
|---|---|---|---|
| D0 | 1 / 1 / 0 / 2 | ARGB data through `U_RGB_BUF`; 100 kΩ pull-down | The pull-down only keeps the strip dark at reset. On the C3, GPIO2 is a strap that should be high, so a C3 needs firmware-side care (open item). |
| D1 | 2 / 0 / 1 / 3 | Sync from the buffered Orange Pi 1 kHz | Not a strap on any module |
| D2, D3 | 3, 4 / 25, 7 / 2, 21 / 4, 5 | Expansion port only, no board load | D2 is a strap on the S3 and C5 and D3 on the C5, so they carry nothing on the board |
| D4, D5 | 5, 6 / 23, 24 / 22, 23 / 6, 7 | Supervisor I2C, 2.2 kΩ to clean 3.3 V | Not straps |
| D6 | 43 / 11 / 16 / 21 | Fan 2 tach input, through 10 kΩ | UART0 TX on every module; an input here never drives the boot log into anything |
| D7 | 44 / 12 / 17 / 20 | Fan PWM, both fan switches; 2.2 kΩ gate pull-down | UART0 RX on every module. The pull-down holds the gates at 0.35 V or less against a 20 kΩ pin pull-up at reset, so the fans run at full speed until firmware takes over |
| D8 | 7 / 8 / 19 / 8 | Internal CAN receive | C3 GPIO8 must be high to enter download mode; the transceiver's RXD idles high (recessive) |
| D9 | 8 / 9 / 20 / 9 | Internal CAN transmit; 10 kΩ pull-up | C3 GPIO9 must be high for normal boot; the pull-up keeps it high and the bus recessive |
| D10 | 9 / 10 / 18 / 10 | Fan 1 tach input, through 10 kΩ | Not a strap |
| 3V3 | - | Open | The module's regulator powers only the module |
| 5V | - | Supervisor 5 V through `D_XIAO_SUP_VBUS` | |

Power: the board loads that used to hang on the module's 3.3 V (I2C pull-ups, the CAN transceiver's I/O side, the expander, the display, the power-board link, the expansion port) run from the board's `+3V3_CLEAN`. The module draws at most 0.55 A at 5 V: the C5's 408 mA radio peak at 3.3 V through an 85 % converter from 4.6 V, plus its 200 mA cell charger. Bank 1 carries that allowance.

Flashing: `J_USBC_SUP` is a USB-C receptacle between the socket rows, mouth toward the module's own USB-C port. A short C-to-C cable (or a right-angle adapter) joins the two. D+ and D- come from hub 2 port 2 through `Q_SUP_USB_DM/DP`, so the Orange Pi (or a Jetson on the hub) sees the module's own USB: USB-Serial/JTAG on the S3, C5, C6 and C3. esptool resets the module over that link, so the board has no reset button. VBUS, CC and SBU on `J_USBC_SUP` are unconnected: the module takes 5 V from its 5V pin and the cable's VBUS goes nowhere, so neither side can back-feed the other. A cable with an e-marker is harmless; CC is open. **A standard C-to-C plug cannot mate with `J_USBC_SUP`** (readiness S1): it is top-mounted mid-board, with no cutout, so the plug overmould meets the board, and parts sit 1.7-3.7 mm in front of its mouth. Making it mate would need a board cutout and moved parts. It and `Q_SUP_USB_DM/DP`, which serve only it, are therefore not fitted (populate 0); their footprints and copper stay for a later layout. Flash and talk to the supervisor instead with a C-to-C cable from camera port USB 1 or USB 2 (hub 2) into the module's own USB-C. The port then also feeds the module's VBUS. `D_XIAO_SUP_VBUS` (cathode on the module side) keeps that from reaching the board's 5 V, and the board keeps the module's VBUS pin at about 4.8 V, so neither back-feeds the other.

LiPo (optional): the board has no LiPo connector. A cell soldered to the module's own BAT pads keeps the module and its radio up without main power; the board's clean 3.3 V is then off, so the module runs alone (no I2C, no CAN). Use a protected 1S cell. Whether the supervisor must reach the power boards in battery mode (D17) is open for the owner.

Internal CAN: the module's controller sets the data rate. On the C5 (CAN FD controllers) the TJA1051T/3 runs CAN FD with data phases up to 5 Mbit/s; the S3, C6 and C3 run classic CAN at 1 Mbit/s or less. The leg transceivers (TCAN1042HGV) are also rated for 5 Mbit/s. The speed is a firmware choice (D109).

## Sync header

`J_SBC_SYNC` is a 1x2 2.54 mm header, ground / sync, printed `GND` and `SYNC 1kHz IN`, with a pin-1 mark and the name `SBC SYNC`. It uses the same header part as the ARGB header. The Orange Pi pin is the firmware's choice: any 3.3 V GPIO on its 40-pin header that can toggle at 1 kHz (a PWM pin is easiest).

## ARGB header

The standard motherboard 5 V addressable-RGB header: four positions on a 2.54 mm line, `5V`, `DATA`, key (no pin), `GND`, printed at each pin with `5V ARGB` and a pin-1 mark. No 1x4 with position 3 removed is stocked, so it is two stocked headers on one line: `J_ARGB`, a 1x2 (the sync header's type), at positions 1-2 and `J_ARGB_GND`, a 1x1, at position 4. Position 3 has no pin and no hole.

Budget: 0.8 A continuous at the 35 °C design inlet, 0.7 A for a warmer bay. `F_AUX_5V` (BSMD1812-150) is rated by its own temperature. The board under it runs hotter than the bay air: about 63 °C at a 35 °C inlet and 3 m/s (mounted model, `layout/logic/airflow.md`), where the maker's derating (1.50/1.23/1.09/0.95/0.82/0.61 A at 25/40/50/60/70/85 °C) gives about 0.91 A, 1.14 times 0.8 A. The hold falls by about 13 mA per kelvin. 0.8 A keeps the D3 1.1 times up to about a 37 °C inlet, and the fuse may open above about a 43 °C inlet. 0.7 A keeps 1.1 times up to about a 45 °C inlet (Neon review R9). The earlier 1.02 A figure was the hold at 55 °C air, not at the part. The fuse trips at 3.0 A at 25 °C. Bank 1 carries the 0.8 A in its load. A WS2812-type LED draws about 60 mA at full white and about 3 mA at a dim status level, so 0.8 A runs 13 LEDs at full white or about 250 at status brightness. Firmware must cap the brightness of a longer strip. The data line comes from `U_RGB_BUF` (3.3 V to 5 V).

## Ground and telemetry

In1 and In4 carry one continuous logic ground. The computer power board provides the only return to the motor-core star through the logic XT30. The telemetry GH4 carries 3.3 V, SDA and SCL. Pin 1 connects directly to logic ground at this end and is open on the power board. The motor CAN harness carries H and L only.

## Edges

North: one XT30 input (logic), right-angle, its mating face 0.5 mm past the edge (D103). Leave 33 mm past the edge for the mated plug and wire (the last 15 mm is bend room). Beside it, where the computer output was, two upright 4-pin fan headers `FAN 1` and `FAN 2` (Molex KK 254), pin 1 (ground) to the west; the fan cables leave toward the body's side inlet. West: three USB-C connectors and the 12 V wire tap. The USB-C mouths stand 0.95 mm inside the outline, and the board has a 1.41 mm deep, 12.4 mm wide notch in front of each. The notch edge sits where HRO's recommended layout puts the PCB edge, 5.79 mm from the locating holes, so the receptacle stands 0.46 mm past it and the plug overmould has no board in front of it. South: battery, display, power-board I2C and 5 V/3.3 V taps. East: the four GH3 CAN ports.

**Upright mounting:** upright works only if the bottom (south) edge stays clear, so the buttons and upright sockets there can be reached. The east edge may face down: no plug passes it. Its motor plugs still need their hand room and cable bend room. Do not put the north edge (XT30) or the west edge (USB-C) down: their plugs pass the edge. Heat and cable pull when upright are not checked.

## Heat

- The RT6243B stages and their inductors dissipate 1.32 W at Tinfox loads and 2.98 W with all three USB-C outputs supplying 3 A each. Bank 1 supplies the logic loads, including the supervisor and ARGB. Bank 2 supplies both USB-C camera ports and the Orange Pi. Use thermal vias into both ground planes and keep at least 15 mm between regulators.
- `U_LDO_3V3_CLEAN` dissipates 0.63 W with 315 mA on the clean rail. Its tab has 400 mm² of copper.
- Each fan eFuse dissipates about 0.033 W with two fitted 5 W fans. Keep copper on the input and output pads. [Sustained heat inputs](CONTACTS-2026-12-10.md#sustained-heat-at-the-fitted-parts)

## Stay apart

- Regulators and inductors: 10 mm from USB pairs and hub crystals.
- XT30 and 12 V copper: not under modules.
- Spring contacts: no silkscreen or via in the pad.
- Mounting holes are bare and touch no net; keep copper 3 mm from them.

## Expansion and recovery

All expansion headers use upright JST GH8. The A ports carry clean 3.3 V, the B ports expose the corresponding module’s local 3.3 V, and the supervisor port carries clean 3.3 V. Port A pins 5 and 6 are D7 and D6. On the factory UART they receive and transmit respectively. D1 carries sync. Limb A pin 7 is open and marked NC. Supervisor port pins 5, 6 and 7 carry D2, D3 and expander P5. The fan PWM (D7) and expander P5 keep their bare pads beside the connector. The silk must show pin 1 and the full order in the service pin legends below.

The four reset branches use the module’s R26 pull-up and a 1 kΩ series resistor. P4 sinks the BOOT MOSFET gate. Release P4 for user flash. Fit the recovery capacitor beside pin 16 and route the gate pull-up to the MOSFET source.

## Wire taps and host harness

The exposed 2 × 3 mm wire pads carry 12 V logic, bank-1 5 V, clean 3.3 V and two logic returns. Each pad is bare copper and mask opening with no solder paste or assembly entry. Use strain relief on the wire harness.

- 12 V. The PDN2 logic eFuse limits at 8.51 to 10.81 A. The logic load with both fan headers is about 7.25 A. A tap load shares that branch.
- 5 V. RT6243B is rated for 12 A. Bank 1 uses 6.02 A before tap loads. The configured valley limit spans 11.73 to 15.87 A, plus inductor ripple. Check the tap path at 10.81 A.
- 3.3 V. TLV1117LV33 is rated for 1 A, with 1.1 A minimum current limit. Figure 6-8 reaches roughly 1.65 A. The copper calculation uses 1.7 A and the regulator can enter thermal shutdown. Existing loads reserve about 0.32 A, including the supervisor's board loads and its expansion allowance; with the 1.2 D3 factor that is 0.38 A of the 1 A rating. [TI TLV1117LV, §§6.5 and 7.3.1](https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf)

Connect the Orange Pi Zero 3W USB 2.0 power port to SBC using one USB-C cable. Power the Orange Pi exclusively from the logic board (D14). The logic port presents 3 A Rp and sources VBUS through the reverse-blocking eFuse after it detects Rd. Its two data lines go to the hub upstream. The two-MOSFET reset circuit senses the locally switched VBUS. The Pi must retain Rd, keep its own VBUS source disabled and force its USB controller to host in the device tree. Verify simultaneous boot, 3 A operation and hub enumeration on the bench. The old GPIO header carries sync and ground. The Orange Pi is the sole USB host. Develop over Wi-Fi or SSH and flash the modules from the Pi using USB DFU (D82); the supervisor flashes through `J_USBC_SUP` (see "Supervisor module"). [Orange Pi Zero 3W user manual](https://cdn.promelec.ru/upload/items/2026/10/22/OrangePi_Zero3W_A733_User%20Manual_v1.0.pdf#page=9)

## Fan headers

Two 4-wire fan headers, `FAN 1` (`J_FAN_1`) and `FAN 2` (`J_FAN_2`), take 12 V from the logic input through one TPS259470A eFuse each (`U_EFUSE_FAN_1`, `U_EFUSE_FAN_2`, L77), on the axis of header pin 2. Each header supplies 2 A continuously (D84); the eFuse limits at 2.45-3.12 A, under the 4 A KK contact and far below the computer board's logic outlet limit, so a shorted fan cable no longer pulls this board's 12 V down. The fitted load is two daisy-chained 5 W fans, 0.83 A.

PWM: the supervisor drives D7 at 25 kHz into both AO3400A switches, which pull each fan's PWM input low (open drain; the fan has its own pull-up). Both headers get the same duty. A 2.2 kΩ gate pull-down keeps the switches off while the supervisor is off or in reset, so the fans then run at full speed. Tach: each fan's open-collector output has a 2.2 kΩ pull-up to clean 3.3 V and reaches the supervisor through 10 kΩ, on D10 (fan 1) and D6 (fan 2). The series resistor holds a mis-plugged 12 V under 1 mA into the pin clamp. A daisy-chained pair reports only one fan's tach. D6 and D7 are the module's UART0 pins: firmware must leave that UART unused.

Temperature: the supervisor reads the computer power board's TMP1075 at 0x4A (buck) and the motor core's INA237 die temperature at 0x40 (DIETEMP register, pdn P52) through `J_QWIIC_SUP_PDN`, and the modules' die sensors. Fan duty follows the hottest, subject to the minimum airflow through the assembled duct. This board's own TMP1075 (0x49) was removed on 2026-12-07 (L76); the core's TMP1075 (0x48) was removed on 2026-12-08 (pdn P52). [Airflow floor](#cooling-and-airflow)

Expander `0x22`: P6 reads `LOGIC_5V_PGOOD` (both 5 V stages in regulation). P5 is on `J_EXP_SUP` pin 7 and its bare tap. P7 is a spare with a 10 kΩ pull-up to clean 3.3 V (`R_REC_P7_PU`).

## D85 power sequence

| Start stage | Fitted timing and capacitance | Capacitive inrush |
|---|---|---|
| RT6243B bank 1 | 100 nF SS, 10 ms nominal, 231.40 µF directly across the rail | 0.119 A nominal, 0.193 A with fast SS and high capacitance |
| RT6243B bank 2 | 100 nF SS, 10 ms nominal, 216.20 µF directly across the rail | 0.111 A nominal, 0.180 A with fast SS and high capacitance |
| TPS259470A on each fan header (L77) | 10 nF DVDT, 0.20 V/ms typical, 10 µF fitted | 2 mA on the board; the fans start as the 12 V rises over 60 ms. |
| TPS25810 on the Orange Pi port (L75) | OUT rise 1.2 ms minimum (0.5 to 4.5 V), 10 µF fitted | 33 mA on the board, plus 3.3 mA per µF in the Pi. |
| TPS25810 on each camera port (L71) | OUT rise 1.2 ms minimum (0.5 to 4.5 V), 10 µF fitted per port | 33 mA on the board, plus 3.3 mA per µF in the attached device. At 470 µF total, about 1.6 A at the fastest rise, inside the 3.16 A minimum current limit. |

The values use `I = C × dV/dt`. Buck values count capacitance directly across the rails. The dV/dt model excludes running load current and unknown computer, cable and camera capacitance. Check the installed loads and concurrent startup on the bench. The two buck checks include their allocated running loads against the 11.73 A minimum valley limit. [TPS56C215 §§5.5 and 6.3.5](https://www.ti.com/lit/ds/symlink/tps56c215.pdf) · [TPS25947 §7.3.5.1](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

1. Poll the motor-core expander at 0x21 over the existing telemetry bus. The proposed off-request input is P6, active low, subject to the motor-core wiring update. The current core ties P6 to ground. An I²C timeout requests a best-effort OS shutdown and inhibits arming. A timeout does not confirm that motors are off.
2. Command zero torque/current on all four limb buses and wait for acknowledgements or the motor-core deadline. Assert soft disarm by driving 0x21 P0 high. Confirm that 0x21 P2 reports off and cross-check the measured motor rail before issuing a software power release. E-stop and fault trips remain independent.
3. Send shutdown over USB CDC to a service on the Orange Pi, which stays the USB host. If a Jetson is installed (powered from the computer board's 12V EXT), send shutdown to its service over the supervisor's local Wi-Fi. Each service must acknowledge shutdown readiness late in its OS shutdown. The host services and acknowledgment timing require a bench test.
4. After motor-off confirmation and shutdown readiness from all fitted computers, set 0x21 P4 (`PC_OFF`) high. The motor interlock lets it pull `J_LINK.14 AUX_EN` low on the computer-power board. Verify the hardware motor deadline below 1 s and the computer hold-up of about 30 s on the power boards. Unplugging the full `J_LINK` removes both battery feed and I²C. A guaranteed unplug sequence requires an early-break request that leaves the power and data contacts engaged, or independent computer hold-up.

## Machine-readable block

```json
{
 "size_mm": [
  110,
  112
 ],
 "corner_radius_mm": {
  "top_left": 3,
  "top_right": 3,
  "bottom_left": 3,
  "bottom_right": 3
 },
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
   "net": "FAN1_12V",
   "layer": "F.Cu",
   "rect_mm": [
    28.34,
    2.3,
    30.39,
    10.6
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
   "net": "FAN2_12V",
   "layer": "F.Cu",
   "rect_mm": [
    42.53,
    2.3,
    44.58,
    10.6
   ]
  }
 ],
 "close": [
  {
   "ref": "Q_FAN_1_PWM",
   "target": "J_FAN_1",
   "pad": "4",
   "max_mm": 12
  },
  {
   "ref": "R_FAN_PWM_PD",
   "target": "Q_FAN_1_PWM",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "Q_FAN_2_PWM",
   "target": "J_FAN_2",
   "pad": "4",
   "max_mm": 14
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
   "ref": "R_BUCK5_B1_FB_RT",
   "target": "U_BUCK_5V_BANK1",
   "pad": "13",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B1_FB_BOT",
   "target": "R_BUCK5_B1_FB_RT",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B1_FB_TOP",
   "target": "R_BUCK5_B1_FB_RT",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "C_BUCK5_B1_FF",
   "target": "R_BUCK5_B1_FB_RT",
   "pad": "1",
   "max_mm": 7
  },
  {
   "ref": "C_BUCK5_B1_SS",
   "target": "U_BUCK_5V_BANK1",
   "pad": "14",
   "max_mm": 5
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
   "ref": "R_BUCK5_B2_FB_RT",
   "target": "U_BUCK_5V_BANK2",
   "pad": "13",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B2_FB_BOT",
   "target": "R_BUCK5_B2_FB_RT",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "R_BUCK5_B2_FB_TOP",
   "target": "R_BUCK5_B2_FB_RT",
   "pad": "1",
   "max_mm": 6
  },
  {
   "ref": "C_BUCK5_B2_FF",
   "target": "R_BUCK5_B2_FB_RT",
   "pad": "1",
   "max_mm": 7
  },
  {
   "ref": "C_BUCK5_B2_SS",
   "target": "U_BUCK_5V_BANK2",
   "pad": "14",
   "max_mm": 5
  },
  {
   "ref": "C_FAN1_IN",
   "target": "U_EFUSE_FAN_1",
   "pad": "5",
   "max_mm": 3,
   "reason": "TI SLVSFC9C 8.4.1: input capacitor closest to IN and GND"
  },
  {
   "ref": "C_FAN2_IN",
   "target": "U_EFUSE_FAN_2",
   "pad": "5",
   "max_mm": 3,
   "reason": "TI SLVSFC9C 8.4.1: input capacitor closest to IN and GND; R_FAN2_EN holds the place under IN"
  },
  {
   "ref": "R_ARGB_DATA",
   "target": "U_RGB_BUF",
   "pad": "4",
   "max_mm": 2,
   "reason": "series resistor at the source, so the buffer pin never sees the cable"
  },
  {
   "ref": "C_RGB_BUF",
   "target": "U_RGB_BUF",
   "pad": "5",
   "max_mm": 5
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
    -8.513,
    -4.047
   ],
   "POGO_XIAO1_CANL": [
    -9.983,
    -5.88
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
    -8.513,
    -4.047
   ],
   "POGO_XIAO2_CANL": [
    -9.983,
    -5.88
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
    -8.513,
    -4.047
   ],
   "POGO_XIAO3_CANL": [
    -9.983,
    -5.88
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
    -8.513,
    -4.047
   ],
   "POGO_XIAO4_CANL": [
    -9.983,
    -5.88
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
  "BUCK5_B1_SW": 0.2,
  "BUCK5_B2_SW": 0.2,
  "+3V3_CLEAN": 0.2,
  "LOGIC_GND": 0.2,
  "FAN1_12V": 0.2,
  "FAN2_12V": 0.2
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
  "+5V_SBC_HDR": "B.Cu",
  "+5V_AUX": "B.Cu"
 },
 "power_vias": [],
 "soft": [],
 "service": {
  "note": "bare hand, neighbors plugged in (arbiter ruling on D40); finger, height, screw, letter and force numbers are stated assumptions D40 applies to non-GH plugs. L47 defines the GH latch and expansion reach.",
  "upright_mm": 10,
  "low_part_mm": 5,
  "row_gap_mm": 3,
  "xt_body_gap_mm": 8,
  "usbc_center_mm": 18,
  "module_end_mm": 10,
  "edge_clear_mm": 20,
  "fuse_mm": {
   "above": 20,
   "side_min": 8,
   "one_side": 10
  },
  "support_mm": {
   "XT": 25,
   "USBC": 30,
   "other": 40
  },
  "label_mm": 1.5,
  "cable_room_mm": {
   "XT": 15,
   "USBC": 25,
   "GH": 10
  },
  "pull_n": {
   "USBC": 20,
   "XT": 60,
   "other": 30
  },
  "exempt": ["J_USBC_SUP"],
  "screwdriver": [],
  "labels": {"J_UMBILICAL_LOGIC": {"text": "12V IN", "x": 16.7, "y": 6.0, "w_mm": 7.21, "h_mm": 1.5, "rot": 90}, "J_FAN_1": {"text": "FAN 1", "x": 23.0, "y": 10.6, "w_mm": 6.01, "h_mm": 1.5, "rot": 0}, "J_FAN_2": {"text": "FAN 2", "x": 37.7, "y": 3.85, "w_mm": 6.01, "h_mm": 1.5, "rot": 90}, "J_USBC_UPSTREAM_DATA": {"text": "SBC", "x": 3.0, "y": 28.4, "w_mm": 3.61, "h_mm": 1.5, "rot": 0}, "J_USBC_DATA_15W_1": {"text": "USB 1", "x": 4.16, "y": 64.8, "w_mm": 6.01, "h_mm": 1.5, "rot": 0}, "J_USBC_DATA_15W_2": {"text": "USB 2", "x": 4.16, "y": 47.5, "w_mm": 6.01, "h_mm": 1.5, "rot": 0}, "J_CAN_BUS_1": {"text": "CAN1", "x": 103.4, "y": 18.05, "w_mm": 4.81, "h_mm": 1.5, "rot": 0}, "J_CAN_BUS_2": {"text": "CAN2", "x": 103.4, "y": 41.85, "w_mm": 4.81, "h_mm": 1.5, "rot": 0}, "J_CAN_BUS_3": {"text": "CAN3", "x": 101.9, "y": 65.85, "w_mm": 4.81, "h_mm": 1.5, "rot": 0}, "J_CAN_BUS_4": {"text": "CAN4", "x": 102.9, "y": 94.05, "w_mm": 4.81, "h_mm": 1.5, "rot": 0}, "J_LOGIC_OLED_I2C": {"text": "OLED", "x": 68.56, "y": 103.485, "w_mm": 4.81, "h_mm": 1.5, "rot": 0}, "J_QWIIC_SUP_PDN": {"text": "PDN I2C", "x": 76.0, "y": 103.5, "w_mm": 8.41, "h_mm": 1.5, "rot": 0}, "U_XIAO_SUP_5": {"text": "SUPV", "x": 39.5, "y": 43.6, "w_mm": 4.81, "h_mm": 1.5, "rot": 90}, "U_XIAO_1": {"text": "LIMB 1", "x": 69.6, "y": 12.2, "w_mm": 7.21, "h_mm": 1.5, "rot": 0}, "U_XIAO_2": {"text": "LIMB 2", "x": 69.6, "y": 36.0, "w_mm": 7.21, "h_mm": 1.5, "rot": 0}, "U_XIAO_3": {"text": "LIMB 3", "x": 69.6, "y": 59.8, "w_mm": 7.21, "h_mm": 1.5, "rot": 0}, "U_XIAO_4": {"text": "LIMB 4", "x": 69.6, "y": 88.2, "w_mm": 7.21, "h_mm": 1.5, "rot": 0}, "J_SBC_SYNC": {"text": "SBC SYNC", "x": 50.25, "y": 106.1, "w_mm": 10.98, "h_mm": 1.5, "rot": 90}, "J_ARGB": {"text": "5V ARGB", "x": 51.21, "y": 21.27, "w_mm": 9.28, "h_mm": 1.5, "rot": 90}, "J_EXP_A_1": {"text": "A", "x": 63.6, "y": 11.1, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_B_1": {"text": "B", "x": 63.6, "y": 13.3, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_A_2": {"text": "A", "x": 63.6, "y": 34.9, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_B_2": {"text": "B", "x": 63.6, "y": 37.1, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_A_3": {"text": "A", "x": 63.6, "y": 58.7, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_B_3": {"text": "B", "x": 63.6, "y": 60.9, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_A_4": {"text": "A", "x": 63.6, "y": 87.1, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_B_4": {"text": "B", "x": 63.6, "y": 89.3, "w_mm": 1.21, "h_mm": 1.5, "rot": 0}, "J_EXP_SUP": {"text": "SUPV", "x": 55.95, "y": 28.8, "w_mm": 4.81, "h_mm": 1.5, "rot": 0}},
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
    "P5",
    "GND"
   ]
  },
  "gh_latch_mm": 4,
  "expansion_reach_mm": 40
 }
}
```

## Cooling and airflow

At the 35 °C design inlet, firmware must keep at least **2.0 m/s** over both faces and through the sink, equivalent to **6.6 L/s (14 CFM)** delivered through the 110 × 30 mm free air path. Set the minimum PWM for that flow in the assembled duct. In the mounted full-USB case (three ports at 3 A each), the warm estimate puts the limiting USB-C socket at 76.0 °C at 2 m/s and 82.6 °C at 1.5 m/s, against its 80 °C rating. The restored contacts reach 61.6 °C at 2 m/s, against 70 °C. The lowest tested speed that clears the component temperature ratings is 2 m/s. Keep **3 m/s (9.9 L/s)** as the design target and for the full 0.8 A ARGB allowance, which relies on extra fuse hold-current margin. [Mounted temperatures, warm sensitivity and fuse bound](CONTACTS-2026-12-10.md#mounted-temperatures-at-a-35-c-inlet)

Fit the 6061 fin sink through a soft 1.0 mm gap pad onto the 41.5 × 38.5 mm bottom land under both buck stages. The land is board (11.5, 66)–(53, 104.5), marked on B.Fab and kept free of bottom parts. [Sink and air path](../layout/logic/airflow.md#conducted-cooling-design-2026-12-05)
