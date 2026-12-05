# Board 1 (motor power) decisions

| ID | Decision | Source | Reopen if |
|---|---|---|---|
| P1 | (S1) LM5050 diode, TPS48111 switch controller and resistor precharge | evidence | a bench short test damages the FETs |
| P2 | Battery identity is one wire in the battery's adapter (`BAT_ID`): tied to minus for 10S, 12S and 13S, open for 14S. A middle wire counts only when tied | evidence (H6; simulated) | a battery with another cell count |
| P3 | Brake compares rail and battery, 0.1 % resistors, and a fixed level at 59.11 to 59.87 V. Cutoff 60.18 to 61.85 V (K2); 10S 46.1 to 47.6 V. A 58.8 V pack always works | D34 and evidence (J2) | the motors' own 60 V trip tolerance turns out larger |
| P5 | One IPB017N10N5LF and four 10 Ohm resistors for precharge | evidence | standby load drops enough for 10 Ohm |
| P7 | Brake heat limit is a thermostat contact in the E-stop loop | provisional | braking tests show it is too slow |
| P9 | Trip near 127 A (112 to 142 A), no jumper; overload wait 1.7 to 4.8 s, 6.2 s with a hot capacitor leak (D42, F3) | D32 and evidence (J1) | heat test fails |
| P11 | One keyed, latched 16-pin plug on each board for the link, with the same plug at both ends | evidence (D27) | contact heat test fails |
| P12 | The arm loop runs through the link, so pulling the plug disarms | evidence (simulated) | it trips falsely in use |
| P13 | 5 V to board 2 goes through four 100 ohm resistors; I2C pull-ups sit behind them; I2C runs at 100 kHz | evidence (arithmetic) | a faster bus is needed |
| P15 | The 12 V supply is disconnected when the master is off; software may cut it only while the motors are off | evidence (G6, G9) | the 4.6 mA drain matters |
| P16 | Fuses: one family, 58 V ATO blades (T508 C41355742 clips; Keystone 3557 second source). Motor outlets by motor, two ratings, from DC bus current (line resistance, hot, times 1.1) against the Littelfuse TAC 110 % row: RS02 20 A, RS03 40 A, RS06 40 A; RS04 40 A by owner decision (D68: its 53.7 A peak is 134 % of 40 A, where the sheet promises nothing; bench test). Breakout legend "58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A"; core link fuse F_AUX 20 A and brake fuse F_BRAKE 30 A (D72), legend "58 V ONLY. LINK 20 A, BRAKE 30 A". Main fuse 150 A MRBF (58 V) in the adapter. Link cable 16 AWG on the power pins | D45, D42, D68, D72, Round 13 reviews | fuse life test under the motor peaks fails |
| P14 | A 2N7002 pair pulls the motors off if the 5 V rail dies | evidence (simulated fault) | the comparators get their own supply |
| P17 | Hand space: 8 mm between XT30 bodies, 10 mm beside one side of each fuse, 20 mm above and below; in footprint outlines, `service.csv` and `verify.py` | D40, arbiter's numbers | a layout shows it cannot fit, or a hand cannot reach |
| P18 | Precharge resistors on the battery side, transistor source on the rail | B1-1 | rail wiring changes |
| P19 | Polymer rail capacitors, LM2903B brake comparator, SOT-223 supply transistor | B1-2 | stock of 2087 runs out |
| P20 | 10S limit is a start test only | B1-3 | D1a changes |
| P21 | 200 C silicone wire: 12 AWG behind a 40 A blade (RS03, RS06, RS04), 14 AWG behind 20 A (RS02); no 10 AWG (D71) | F01, D45, D71 | wire tests |
| P22 | DONE is read inverted, with 1M into the gate | C1 | a bit is needed that reads high when on |
| P24 | Board 1 is a core and one breakout board. The breakout has the 12 motor plugs and their fuses, all through-hole, and no CAN (D74). Each fuse, and F_BRAKE on the core, has a blown-fuse LED: 100k 1206, red 0805 LED (owner exception to the 1206 rule), 1N4148W reversed across it, all JLC Basic (D76); F_BRAKE also has a 100k pull-down to PWR_GND. Two M5 x 10 brass standoffs bolted to pads carry the motor rail and ground and hold the boards | D48, D49 | link joint test fails |
| P25 | The breakout joins the core on three M5 brass posts (plus and two grounds, D62, stacked) or on a twisted bundle of three wires with M5 ring lugs on standoff posts, 0.5 m or less: 8 AWG for agile robots (72 A steady), 6 AWG for load robots (100 A). One 220 uF through-hole polymer at the breakout holds the far end. M5 x 8 screws, 10 mm and 11 mm washers. The battery leads bolt to two more such posts on the core (D66) | D54, D62, D66, D50, D48 | lug post or wire too hot at the robot ceiling, or the far-end peak measured over 58 V |
| P26 | No CAN on board 1 (D74): the 12 breakout outlets are XT30(2+2) with pins 3 and 4 unconnected, power only. CAN chains through the motors from four XH 2 headers on the logic board, far end 240 ohm at the last motor; the XH 8 data cable and R_CAN_FAR are gone. The CAN 5 V still goes from the core to the logic board (D52) | D65, D67, D71, D74 | the logic board bus check fails with the motor lead lengths |
| P23 | The main transistors need a heatsink, 2.0 K/W or less each | C5, F6 | heat test |
| P27 | Main path 60 A continuous (copper rise 20 K or less, board thermal model) with 100 A bursts for 10 s; 2+2 IPT015N10N5 (Q_ID_3, Q_HS_3, R_ID_G3, R_HS_G3 removed) | owner via D79 (2026-12-04) | measured robot current exceeds 60 A sustained |
| P28 | J_CAN5V_OUT and logic J_CAN5V_IN use vertical JST GH4 BM04B-GHS-TBT(LF)(SN). Straight four-conductor cable with CAN 5 V on pins 1 and 3, return on pins 2 and 4, and open mounting tabs | owner, 2026-12-04 (D65) | the two boards no longer share the same keyed family or pin assignment |

## Rejected

- **P1:** TPS48111 alone, with no diode: braking current could enter the packs. LM5069: cannot guard 60 A, because its sense voltage is under 5 mV. The diode chip stays.
- **P2:** A switch on the board, or resistors in a loose cable: a person can set or swap them wrong. Identity lives in the adapter instead.
- **P3:** A fixed brake voltage. It is always on for some batteries or too late for others. 1 % resistors: the limit became 55 V and the low end could trigger at rest.
- **P5:** One 10 Ohm resistor. Standby current stops the rail near 84 %.
- **P7:** A timer. Time alone does not show resistor heat.
- **P11:** Screw terminals (can be reversed). XT60 or XT30 (other cables use them). Two separate plugs (one could be in and one out).
- **TVS distance accepted** (owner, 2026-12-04): D_TVS_IN_1/2 sit 9.96 mm from the P_BAT_PLUS pad and 11.95 mm from the P_BAT_MINUS pad against the 10 mm target in placement_notes.md. Both within 10 mm is geometrically impossible (posts 45 mm apart, part pad span about 10.1 mm). Accepted as laid out.
