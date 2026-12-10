# Tinfox order readiness · 2026-12-10

**Hold the four-board order.** The core needs a confirmed brake resistor and the revised logic board needs two reviews. The gate has released no upload package. [Fault evidence](NETS-FILL-2026-12-10.md#hardware-changes-and-remaining-faults) · [Sign-offs](../pcbcheck/signoff.csv)

| Board | Verdict | Owner hand-fits |
| --- | --- | --- |
| `pdn` | **Hold.** The 30 A fuse, clips and terminal have margin at the modeled 8.3 A RMS descent load. Confirm the off-board resistor’s continuous and pulse power ratings in its mounting. The corrected labels passed re-inspection. | Capacitors, precharge resistor, switches, plug, brake terminal, clips, blades and posts. Connect the off-board brake resistor. [List](../../pdn/HAND-FIT.md) |
| `pdn2` | **Ready at board level.** Checks and both reviews passed. | Four capacitors, three XT30 connectors. [List](../../pdn2/HAND-FIT.md) |
| `logic` | **Hold for review.** The replacement fan diodes pass the supply check. Design and fabrication checks passed with the coordinator’s fault decisions recorded. The independent and visual reviews need to sign off the updated board file. | Six connectors, five modules, straps and antenna. [List](../../logic/HAND-FIT.md) |
| `breakout6` | **Ready for Tinfox at board level.** The checks and reviews passed and its 58 V fuses cover Tinfox’s 42 V pack. | Six 40 A blades and three posts per board. [Fuse notes](../../pdn/breakout6/placement_notes.md) |

## Assembly estimate in USD

| Boards | 1 set | 2 sets | 5 sets |
| --- | ---: | ---: | ---: |
| `pdn` | 267.77 | 267.77 | 407.92 |
| `pdn2` | 131.61 | 131.61 | 209.02 |
| `logic` | 184.96 | 184.96 | 316.43 |
| `breakout6` (two per set) | 37.81 | 52.17 | 91.56 |
| **Total** | **622.15** | **636.51** | **1,024.93** |

Estimates exclude bare boards, hand-fit parts, shipping and tax. JLC stock covers five sets including expected assembly losses. The new fan diode C2892054 has 573 in stock against 12 required. The logic spring contact C54799669 is the only thin-stock item, with 330 against 160. Recheck its allocation when ordering.

## Upload files after release

| Gerber ZIP | BOM | Placement |
| --- | --- | --- |
| `pdn-gerbers.zip` | `pdn-bom.csv` | `pdn-cpl.csv` |
| `pdn2-gerbers.zip` | `pdn2-bom.csv` | `pdn2-cpl.csv` |
| `logic-gerbers.zip` | `logic-bom.csv` | `logic-cpl.csv` |
| `breakout6-gerbers.zip` | `breakout6-bom.csv` | `breakout6-cpl.csv` |

After the gate releases, make each ZIP from that board’s released `gerbers/` contents. The BOM and placement CSVs are beside that directory. [JLC upload instructions](https://jlcpcb.com/help/article/how-to-place-a-pcba-order)
