Motor core `J_CAN5V_OUT` already uses vertical JST GH4 BM04B-GHS-TBT(LF)(SN), C161692, footprint `Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical`. Pins 1 and 3 carry CAN_5V, pins 2 and 4 carry PWR_GND, and the mounting tabs are open.

# Logic board owner cuts

| Decision | Circuit change | Net change |
|---|---|---:|
| L49 | Removed three screw outputs, their eFuse, diode and six passives. `F_AUX_5V` still protects the RGB/GPIO header at a 0.2 A budget. | −4 |
| L50 | Added five 2 × 3 mm bare pads for 12 V, system 5 V, clean 3.3 V and two returns. All five are excluded from BOM and placement files. | 0 |
| L51 | Removed supervisor motor CAN 5 and all join hardware, 19 references. Buses 1–4 each have 120 Ω ∥ 220 Ω on the board and 240 Ω at the last motor, 58.67 Ω combined. Controller 1 remains on internal CAN-FD. D6/D7 are open. | −20 |
| L52 | Removed five buttons and four pull-ups. Supervisor reset and OLED remain. D3 is spare. | −3 |
| L53 | Removed 18 USB mode and source parts. Added two AO3400A FETs and two bias resistors. The Orange Pi uses its USB-A host and the protected 5 V header. A laptop can replace its data cable. The 100 kΩ input bleed draws ≤56 µA. | −8 |
| L54 | Removed INA301, shunt and four passives. Retained the Orin 12 V feed, eFuse and blade. | −5 |
| L55 | Fitted battery GH2 C161690 and 0.75 A hold PTC C883145 at existing references. JLC stock was 293 and 8,841, both Extended. Specify a protected 100–300 mAh cell rated for 0.40 A continuous and 0.60 A bursts. | 0 |
| L56 | Retained both USB-C peripheral ports, both bucks, both hubs, sync buffer and all three status packages. | 0 |

The circuit went from 382 to 328 footprints and 258 to 218 nets. Schematic export verified 1,093 pin records. Full reference and stock details are in [CHANGES.md](logic/CHANGES.md).

## Layout and checks

The previous board had 345 opens. The custom route and scripted closure finished at **207 opens**, 0 DRC errors, 197 warnings and 0 schematic-parity issues under the committed rules. Freerouting reached 29 minutes without exporting a session. The best internal count of 51 could not be imported.

Circuit verification passed 599/600. The retained Orin blade allows 6.00 A at 60 °C with the life margin, against 7.02 A from the eFuse. USB reference-plane checks passed 3/4. The cascade retains two signal vias and misses 1.093 mm² of reference ground. Power passed **1/50**. Twenty-nine cases have disconnected copper and 20 exceed limits. Isolation measures 8.0 mm above the transition and 2.6 mm at the south, with both strips copper-free on all layers. The layout stopped above the 10-open limit. [Each open and its placement constraint](layout/logic/owner-cuts-checks/open-connections.csv) · [Every power case](layout/logic/owner-cuts-checks/power-cases.csv).
