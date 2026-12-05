# Logic board · D81–D83 · 2026-12-05

| Decision | Removed | Added or rewired |
|---|---|---|
| D81 · Common ground | Four ISO7721s, eight isolator bypass capacitors, the Y capacitor, the CAN 5 V header, its bulk capacitor and two test pads | Four TCAN1042HGVs now receive direct limb TX/RX, bank-1 5 V and clean 3.3 V. The telemetry cable retains 3.3 V and I²C, with its ground contact open at both ends. The 12 V XT60 provides the return through the computer power board. The four motor CAN cables carry H/L only. |
| D82 · Sole USB host | Five laptop charging-return cases | The Orange Pi retains the D14 5 V/3 A USB-C source and hub data path. The attachment detector, eFuse and switched VBUS sensing serve this port. Laptop development and module flashing go through the Pi. |
| D83 · Classic internal CAN | MCP2518FD, 40 MHz oscillator and five support parts | ESP32-S3 MTDO/GPIO40 drives TXD and MTDI/GPIO41 reads RXD through the retained TJA1051T/3 at 1 Mbit/s. D8–D10 are unconnected spares. |

The schematic export verified **303 footprints, 197 nets and 979 pin records**. No new BOM parts were added. Bank 1 supplies 2.123 A and bank 2 supplies 9.012 A. The logic and Orin allocation is 12.63 A at 11.4 V. [Circuit decisions and sources](logic/CHANGES.md)

The new placement moved 29 parts and passed the courtyard and placement checks. The custom pass reduced 499 opens to 221, and scripted closure reached 215 before Freerouting. One Freerouting pass exported its session in 2 minutes 27 seconds. KiCad found 77 opens on import. The final scripts removed 57 imported traces that violated width or clearance rules, completed the USB upstream hub landing and repaired local connections.

The final board has **100 opens in 48 nets, 0 DRC errors, 0 parity discrepancies and 102 warnings**. Bank 2 accounts for 32 opens and ground for 10. All four fast pairs pass `pair_check.py`. The wider reference envelope in `post.py` still flags gaps on all four. The KiCad project and rules match the committed bytes. [USB geometry and reference measurements](layout/logic/d81-checks/final-post.json)

Power passes **5/39**. Sixteen cases have disconnected paths and 18 exceed a limit. At 4.56 A the Pi branch drops 34.49 mV, puts 2.09 A through its busiest via against 0.40 A allowable, and reaches a modeled 193.6 °C rise at the tightest In3 window. [All power cases](layout/logic/d81-checks/power-cases.csv)

Verification passed **548/548**. Four owner items remain open, covering the accepted Orin fuse derating, Pi powered-host bench operation and the two camera connector margins. The upstream receptacle still has one open duplicate data contact. One camera CC lead and several supply and return paths also remain open. [Open endpoints](layout/logic/d81-checks/open-connections.csv) · [Layout and rebuild](layout/logic/NOTES.md)

## Power-plane trial · 2026-12-05

In1 and In4 are continuous ground planes. In3 carries separate 12 V, bank 1, bank 2, clean 3.3 V and Orin regions. The outer layers carry high-current collectors, with separate bottom pours for each protected USB-C output. The trial moved four wire taps and the RGB fuse to make room for pad-edge via arrays. The circuit and parts list are unchanged. [Stackup and fan-outs](layout/logic/NOTES.md) · [Trial PCB](layout/logic/plane-checks/logic.kicad_pcb)

| Check | Working PCB | Power-plane trial |
|---|---|---|
| KiCad rule errors, opens, parity discrepancies | 0, 100, 0 | 0, 238, 0 |
| KiCad warnings | 102 | 245 |
| `verify.py` | 548/548, five open items | 548/548, five open items |
| `pair_check.py` and reference-plane model | 4/4 in each | 4/4 in each |
| `power_check.py` | 5/39 | 11/39 |

All four Orin feed cases and the 12 V tap short pass on the trial. Ten power cases still have a disconnected path, including both buck VIN feeds, the two USB hub supplies and camera 1 VBUS. Eighteen connected cases exceed a limit. Bank 2 drives 2.06 A through one 0.30 mm via against the 0.40 A allowance. The switch nodes reach 42.6 °C and 45.5 °C modeled rise at 15.87 A against a 20 °C limit. The next placement revision needs wider shared copper at the eFuse and switch-node exits and a dedicated 12 V path past the regulator mounting hole. [Trial DRC](layout/logic/plane-checks/plane-drc.json) · [All power cases](layout/logic/plane-checks/plane-power.json)

Freerouting remained gated by power verification. The working PCB retains its previous copper. Both copies use project and rule files byte-identical to Git HEAD. The reference-plane model now repairs invalid KiCad fill outlines before measuring the original reference envelope. All eight USB traces show 0.000 mm unreferenced. The five verifier items cover the accepted Orin derating, the Orange Pi bench test, the two camera contact margins and the shared 12 V budget table discrepancy. [Working PCB DRC](layout/logic/plane-checks/current-drc.json) · [Reference model](layout/logic/plane-checks/plane-post.json) · [Verification log](layout/logic/plane-checks/plane-verify.log)
