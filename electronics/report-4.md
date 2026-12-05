# Logic board owner changes · 2026-12-05

The motor core needs `J_CAN5V_OUT`, a vertical JST BM04B-GHS-TBT GH4. Pins 1/3 carry CAN 5 V and pins 2/4 carry return. The committed core has it. The live core files omit it.

| Decision | Circuit change | Nets |
|---|---|---:|
| L57 · Supervisor | `J_EXP_SUP` pins 1–8 are GND, 3V3, SDA, SCL, D2, D3, D6 and GND. Added bare `TP_SUP_D7` and `TP_SUP_REC_P5` beside the GH8. Both pads are excluded from BOM and CPL. | +3 |
| L58 · Orin | Kept the 10 A blade. Owner accepts 6.00 A with life margin at 60 °C against the eFuse’s 7.02 A maximum. | 0 |
| L59 · Motor CAN | Removed all four `L_CAN_CMC` and four `D_CAN_TVS` footprints. All four direct H/L pairs are connected. Each logic end retains 120 Ω ∥ 220 Ω (77.65 Ω). Full-load PWM-correlated CAN errors trigger a 51 µH CAN-FD choke trial. | −8 |
| L60 · Orange Pi | Removed two CC Rd resistors. Added the TPS25810 Rp controller and six support parts. Its Rd detector enables the retained reverse-blocking eFuse. Local switched VBUS feeds the hub detector. The old power header retains sync and ground. | +2 |

Schematic export matched **327 footprints, 215 nets and 1,098 pin records**. The circuit targets 5 V/3 A and hub data on one cable. The Pi must retain Rd, disable its own VBUS sourcing and run as a forced USB host. This requires bench confirmation. Reverse blocking prevents the laptop from driving the board rail. A fixed-host laptop leaves the eFuse off. A dual-role laptop presenting Rd can receive 5 V, so use Wi-Fi/SSH for laptop development. [Owner changes and datasheets](logic/CHANGES.md)

Local routing left **218 opens in 95 nets**, up from 207. KiCad reported **0 parity discrepancies, 0 DRC errors and 221 warnings** under the committed rules. Isolation minima are 8.000 mm and 2.600 mm at the south transition. The four fast USB pairs retain their copper. Three pair checks pass. The cascade lacks 1.093 mm² of reference plane.

Power passes **1/49**. The Orange Pi VBUS path has one of 12 required eFuse-output vias. It carries 3.00 A at rated load and 4.56 A at the limiter maximum against a 0.40 A sharing allowance. Its CC links, hub detector branch and several supervisor links remain open. [Edited endpoints](layout/logic/dec05-checks/edited-opens.csv) · [All power results](layout/logic/dec05-checks/power.json)

Verification passes **587/600** with live power-board files and **600/600** with committed inputs. The 13 live cross-board failures blocked the full mutation suite. All six targeted mutations were caught using committed inputs. The local edit used no full router run. [Checks](layout/logic/dec05-checks/) · [Layout notes and rebuild](layout/logic/NOTES.md)
