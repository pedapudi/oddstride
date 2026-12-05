# Board 2 (computer power) decisions

| ID | Decision | Source | Reopen if |
|---|---|---|---|
| P4 | USB-C power comes from the isolated 12 V, on logic ground. Two ports share one 5.97 A limit: 45 W alone, 24 W each together, with PPS | D28 (owner: more power, PPS) and arithmetic | the budget changes |
| P6 | MAX31790 (two of six channels used) with two transistors per fan | D47 (stock) | the chip is unavailable |
| P10 | MPQ4242B for USB-C | evidence | stock runs out |
| P8 | 12 V: one 300 W supply; each fan and the USB-C branch has its own electronic fuse. The logic outlet has a limiter too (G18). USB-C turns off if the logic outlet passes 12.88 to 14.01 A (J7) | D16 (owner) and evidence | the seller check fails |
| P11 | MPQ4242B with settings written at every startup. CC lines open unless a 5 ms software heartbeat runs | evidence (F4) | a stocked chip that needs no writing has a published power cap |
| P12 | The 12 V budget is one table in both boards files | D28, F5 | a load changes |
| P18 | USB-C current is sensed on the positive wire through INA240A1 | F05 | bench test of the sense pins |
| P19 | Four dual transistors disconnect CC, not a 5.5 V switch | F04 | CC bench test |
| P20 | Plain USB-C starts at 3 A; software holds an empty port to 1.5 A over 37 W | X-1 | software timing test |

## Rejected

- **P6:** EMC2302: 198 in stock. Driving the fan straight from the chip: its pin is only promised to sink 3 mA and a fan may need 5 mA.
- **P8:** Sensor that drops the fans. Removes cooling at full load.

## Layout decisions (2026-12-04, owner, relayed by the coordinator)

- **L1: via-in-pad approved on this board.** Filled and capped vias (POFV) may sit in pads. Used to join the LOGIC_GND fill islands that have no room for a via beside the pad. The fab order must ask for filled, plated-over vias.
- **L2: C_PD*_IN2 at 5.34 mm and C_PD*_OB at 8.19 mm from the MPQ4242B are accepted** (the notes rule asks for 3 mm). Reason: the switching-edge loop is carried by C_PD*_HF and C_PD*_IN1 on the input and by C_PD*_O3 and C_PD*_O2 on the output, which all meet 3 mm. IN2 (a second 10 uF) and OB (220 uF bulk) store energy at lower frequency, where a few mm of extra trace inductance does not matter. BENCH: ripple and ringing at the USB-C outputs and at the switch node.
- **L3: outline 76 mm wide** (was 115 x 90), so the board fits under the one top cover; the 76 mm is set by the plug row (XT60 and two USB-C). Length as laid out (142 mm at present).
- **L4: USB4105 footprint corner trim** (owner, 2026-12-04; an owner-approved exception to the frozen-footprint rule). The four pad corners nearest the two locating holes (pads A1, A12, B1, B12 of J_PDN_USBC_PD_1 and _2) are trimmed by 0.025 mm so the holes clear copper by 0.20 mm, JLCPCB's minimum for unplated holes (it was 0.175 mm; layout review finding P3).

