# Board 2 (computer power) decisions

| ID | Decision | Source | Reopen if |
|---|---|---|---|
| P4 | USB-C power comes from the protected 12 V rail. Two ports share one 5.97 A limit: 45 W alone, 24 W each together, with PPS | D28 (owner: more power, PPS) and arithmetic | the budget changes |
| P6 | MAX31790 (two of six channels used) with two transistors per fan | D47 (stock) | the chip is unavailable |
| P10 | MPQ4242B for USB-C | evidence | stock runs out |
| P8 | One 240 W supply with independent branch limiters for the logic outlet, each fan header and USB-C. Each fan header supplies 2 A continuously | D84 | The budget or fan chain changes |
| P11 | MPQ4242B with settings written at every startup. CC lines open unless a 5 ms software heartbeat runs | evidence (F4) | a stocked chip that needs no writing has a published power cap |
| P12 | The 12 V budget is one table in both boards files | D28, F5 | a load changes |
| P18 | USB-C current is sensed on the positive wire through INA240A1 | F05 | bench test of the sense pins |
| P19 | Four dual transistors disconnect CC, not a 5.5 V switch | F04 | CC bench test |
| P20 | Plain USB-C starts at 3 A; software holds an empty port to 1.5 A over 37 W | X-1 | software timing test |
| P21 | Single-phase 100 V synchronous buck at 12 V and 20 A. Two tool packs give 30–42 V in normal operation. Keep the 58.8 V 14S electrical envelope and the five J_LINK ground contacts on one plane | D1a, D81, D84 | Load, line or thermal qualification fails |
| P22 | Put two 100 V MOSFETs with opposing body diodes in series with the buck output. The LTC4368-2 opens them on raw-rail overvoltage, undervoltage or reverse current. AUX_EN controls the buck and the output switch. | D81, D85 | Fault injection exceeds a load rating or the switch conducts back into the buck. |
| P23 | Translate the 3.3 V supervisor bus to the 5 V link with a TCA9517 at 100 kHz. P02 is retired | D81, motor-core P13 | Either segment fails rise-time or low-level tests |
| P24 | Prefer JLCPCB Basic parts. Use higher-stock Extended parts when the Basic catalog lacks a part meeting the circuit and footprint requirements | D47, owner stock rule (2026-12-05), [parts audit](../layout/pdn2/parts-availability.md) | A stocked compatible Basic part becomes available |
| P25 | Use the series disconnect shunt and INA190A3 to sense total output current. A comparator sheds USB-C within the 20 A supply rating and waits for enough headroom before restoring it | D84, replaces J7 | Branch current or cutoff timing changes |
| P26 | Couple the buck and series-switch copper to the 6061 floor with insulated compression pads. A hardware thermostat sheds USB-C first and then disables the buck and opens the series switch | D84 | Floor temperature, contact impedance or measured thermostat tracking exceeds the design budget |
| P27 | Set the buck soft start to 8 ms nominal. Limit the output switch and every eFuse with a slew capacitor. Delay the fan and logic eFuses until the protected rail is up. Each fan chain may add up to 100 µF. | D85 | A connected load exceeds its capacitance allowance or its measured ramp current exceeds the limit. |
| P28 | On a normal off request the supervisor stops USB-C charging at 0x20 P2 and stops the heartbeat. Keep the 12 V output enabled while the motor core supplies VBAT_AUX, +5V_LINK and AUX_EN. The battery UVLO opens at 24.0 V nominal and rearms at 25.0 V. | D85 | A master-off, release or timeout test interrupts the hold or permits a second start. |

## Rejected

- **P6:** EMC2302: 198 in stock. Driving the fan straight from the chip: its pin is only promised to sink 3 mA and a fan may need 5 mA.
- **P8:** Sensor that drops the fans. Removes cooling at full load.

## Layout decisions (2026-12-04, owner, relayed by the coordinator)

- **L1: via-in-pad approved on this board.** Filled and capped vias (POFV) may sit in pads. Use where the component land needs an electrical or thermal connection to an inner layer. The fab order must ask for filled, plated-over vias.
- **L2: C_PD*_IN2 at 5.34 mm and C_PD*_OB at 8.19 mm from the MPQ4242B are accepted** (the notes rule asks for 3 mm). Reason: the switching-edge loop is carried by C_PD*_HF and C_PD*_IN1 on the input and by C_PD*_O3 and C_PD*_O2 on the output, which all meet 3 mm. IN2 (a second 10 uF) and OB (220 uF bulk) store energy at lower frequency, where a few mm of extra trace inductance does not matter. BENCH: ripple and ringing at the USB-C outputs and at the switch node.
- **L3: outline 76 mm wide** (was 115 x 90), so the board fits under the one top cover; the 76 mm is set by the plug row (XT60 and two USB-C). Length as laid out (142 mm at present).
- **L4: USB4105 footprint corner trim** (owner, 2026-12-04; an owner-approved exception to the frozen-footprint rule). The four pad corners nearest the two locating holes (pads A1, A12, B1, B12 of J_PDN_USBC_PD_1 and _2) are trimmed by 0.025 mm so the holes clear copper by 0.20 mm, JLCPCB's minimum for unplated holes (it was 0.175 mm; layout review finding P3).

