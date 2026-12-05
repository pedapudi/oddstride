# Placement exceptions and installed clearances

The PCB passes 125 of 146 additional geometry checks. The project placement checker reports the same 15 pin-distance exceptions listed below. Distances run from the component centre to the specified IC pad centre. The USB separation check measures the shortest distance in plan view from a component courtyard to USB copper on any layer. [Geometry measurements](placement.json) · [Project placement check](../../../tools/out/logic/placement.json)

| Component and target | Measured | Required | Reason |
|---|---:|---:|---|
| C_USBC1_IN_HF to U_USBC_PORT_1.2 | 5.411 mm | ≤ 5 mm | C_USBC1_IN occupies the space between the controller supply pin and its high-frequency capacitor. |
| C_SBCHDR_IN to U_EFUSE_SBC_HDR.5 | 12.538 mm | ≤ 5 mm | The eFuse sits at the upstream receptacle. Its capacitor remains behind the input via array and current-limit resistor. |
| C_BUCK5_B1_BOOT to U_BUCK_5V_BANK1.1 | 7.614 mm | ≤ 5 mm | The bootstrap capacitor is on the switch side of the winding, beyond the high-frequency input capacitor. |
| R_BUCK5_B1_FB_TOP to U_BUCK_5V_BANK1.13 | 7.533 mm | ≤ 6 mm | The feedback divider sits outside the feed-forward and soft-start capacitors. |
| R_BUCK5_B1_MODE_H to U_BUCK_5V_BANK1.18 | 6.138 mm | ≤ 6 mm | The regulator bypass capacitor occupies the direct path to the mode pin. |
| R_BUCK5_B1_MODE_L to U_BUCK_5V_BANK1.18 | 7.177 mm | ≤ 6 mm | The mode divider sits outside the bulk input capacitor. |
| C_PORT1_DVDT to U_EFUSE_PORT_1.7 | 10.025 mm | ≤ 5 mm | The current-limit resistor and input via array sit between the eFuse and timing capacitor. |
| C_PORT1_IN to U_EFUSE_PORT_1.5 | 7.099 mm | ≤ 5 mm | The input capacitor sits beyond the via array that carries the port current. |
| C_USBC_15W_VBUS_1 to U_EFUSE_PORT_1.6 | 12.392 mm | ≤ 7 mm | The timing capacitor and the port input via array occupy the space south of the eFuse. |
| R_BUCK5_B2_FB_TOP to U_BUCK_5V_BANK2.13 | 11.635 mm | ≤ 6 mm | The feedback pickup is beyond the input ceramics beside the port test pad. |
| R_BUCK5_B2_MODE_L to U_BUCK_5V_BANK2.18 | 6.438 mm | ≤ 6 mm | The mode divider sits outside C_BUCK5_B2_IN3. |
| C_USBC_15W_VBUS_2 to U_EFUSE_PORT_2.6 | 14.104 mm | ≤ 7 mm | The port controller and reference resistor occupy the direct path to the eFuse. |
| Q_PORT1_EN to U_EFUSE_PORT_1.1 | 11.822 mm | ≤ 9 mm | Both controller input capacitors occupy the approach to the eFuse enable pin. |
| Q_PORT2_EN to U_EFUSE_PORT_2.1 | 13.803 mm | ≤ 9 mm | The enable divider and bypass capacitors occupy the approach to the eFuse enable pin. |
| R_USB_RESET_BIAS to Q_USB_RESET.1 | 9.163 mm | ≤ 4 mm | The upstream port controller and its high-frequency capacitor lie between the resistor and reset transistor. |
| U_BUCK_5V_BANK2 to USB copper | 4.715 mm | ≥ 10 mm | The closest copper is pad 4 of camera 1’s USB protection IC, beside the west-side regulator cell. |
| L_BUCK5_B2 to USB copper | 5.57 mm | ≥ 10 mm | Camera 1’s USB D+ trace on F.Cu passes the inductor on its way to the west port. |
| U_LDO_3V3_CLEAN to USB copper | 0 mm | ≥ 10 mm | Limb 3 USB D+ crosses below the LDO on In2.Cu. The closest 480 Mbit/s trace is 34.255 mm away. |
| U_XIAO_SUP_5 antenna copper | 229.349 mm² | ≤ 0.001 mm² | The 10 mm antenna envelope extends into the interior planes. Removing copper there would interrupt the present return paths. The antenna needs an installed RF test. |
| U_XIAO_SUP_5 antenna components | 11 parts | ≤ 0 parts | The supervisor antenna faces the expansion cluster. Its 10 mm envelope contains C_XIAO_SUP_3V3, D_XIAO_VBUS_3, J_EXP_A_2, J_EXP_B_2, R_LED_CANFD1_ACT, R_QWIIC_SCL_4, R_QWIIC_SDA_3, R_QWIIC_SDA_4, R_SUP_CANFD_TXD_PU, R_SYNC_2, R_SYNC_3. Antenna performance needs an installed RF test. |
| U_XIAO_4 USB-end 15 mm plug space | 2 tall parts | ≤ 0 tall parts | The retained Orin fuse clips XF_ORIN_1 and XF_ORIN_2 occupy the outer part of this service envelope. The separate 10 mm module-end rule passes. Direct USB programming needs a plug-fit check. |

## Service access

The D40 checks pass for 4 mm of latch-side access at every GH connector, 10 mm on opposite sides of the other upright plugs, 18 mm USB-C centre spacing, plug-to-screw reach, module removal and fuse puller access. All seven holes have 3 mm of bare copper clearance. The pogo lands are clear of vias and silkscreen. Both faces beneath each Orin clip are clear of foreign copper. [Board verification](verify.log) · [Geometry measurements](placement.json)

The chassis and harness determine the remaining access dimensions. Edge plugs need 20 mm above and below, the fuse needs 20 mm overhead, and the north XT60 needs 33 mm past the PCB edge. Cable bend allowances are 15 mm for XT60, 25 mm for USB-C and 10 mm for GH. The mounted assembly must keep the south edge accessible, provide strain relief for tap wires, and allow the installed USB-C plugs to reach the recess at the west edge. Cable pull and cooling in the upright orientation need an assembly check. [Placement requirements](../../../logic/placement_notes.md)

## Signal placement

The supervisor USB switches sit beside the socket. Their courtyards are 7.81 mm and 11.21 mm from hub 2. This departs from the requested matched placement at the hub. The hub-side D− and D+ copper lengths are 21.15 mm and 25.14 mm. The difference follows from the two switch positions and the escape from the hub pins. [Signal measurements](placement-details.json)

Each USB protector shares its receptacle’s horizontal centreline and sits between the connector and hub in the east–west direction. All three connector-side pairs branch and bend to serve the duplicate contacts for plug reversal. The upstream port uses one via on each conductor. Camera 1 uses one on D+ and zero on D−. Camera 2 uses one on each. These branches depart from the straight-pair guidance and sit outside the four hub-side pair checks. [Connector-side measurements](placement-details.json)

The hub crystals have courtyard gaps of 0.06 mm and 0.76 mm to their respective hubs. The adjacent ground plane covers 98.46% and 99.36% of the crystal courtyards. All 40 spring contacts follow their module offsets within 0.000001 mm. Each of the nine GH8 footprints has a front pin-1 mark and a service identifier. All 72 back-silk pin labels match the netlist. [Footprint and silk measurements](placement-details.json)
