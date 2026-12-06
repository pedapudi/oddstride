# Computer power board changes

D81 replaces the isolated supply with a 100 V synchronous buck, an independent high-side overvoltage disconnect and a power-off high-impedance I²C translator. J_LINK retains its existing pinout. Five ground contacts connect the board return to the motor-core star point. AUX_EN enables the buck and the output switch. The MPQ4242B USB-C converters and the downstream branch limiters remain in the design.

The prior isolated design is recorded in [the archived changes](superseded/changes-isolated.md). The active design calculations and layout status are in [layout notes](../layout/pdn2/NOTES.md).

## D81 parts availability before the 240 W revision

The board now uses the pin-compatible LM5146-Q1, a stocked listing for the identical low-side and disconnect MOSFETs, and the exact MSOP-10 LTC4368-2 assembly listing. The BOM corrects the catalog codes for the buck timing, gate, feed-forward and bypass parts and the protection dividers. The buck current limit remains at least 26.07 A at 30 V input. The maximum calculated overvoltage threshold is 13.38 V with resistor drift included.

The fan PWM transistors, USB-C bootstrap capacitors and USB-C cutoff trim now use Basic parts. The 4.7 Ω cutoff trim yields a 12.95–14.01 A threshold. The [parts availability audit](../layout/pdn2/parts-availability.md) records the part codes, observed stock and remaining sourcing constraints.

## 12 V load budget

The supply is rated 240 W at 12 V. D84 guarantees 16.63 A for the computers and daisy-chained fans. The USB-C fast-charge branch can supply 45 W while the other loads leave enough headroom. A comparator senses total current across the 1 mΩ output shunt and sheds USB-C within the supply rating.

<!-- 12V-BUDGET START -->
| Load | A |
|---|---|
| Logic board with both 15 W camera ports | 5.61 |
| Orin eFuse maximum | 7.02 |
| Two daisy-chained fan headers, 2 A each | 4.00 |
| Guaranteed load | 16.63 |
| USB-C headroom at guaranteed load | 3.37 |
| Supply rating | 20.00 |
<!-- 12V-BUDGET END -->

The logic-board coordinator should copy this table into the marked 12 V budget in `logic/CHANGES.md` and update references to the computer-board supply rating in the logic layout notes. Keep the 5.61 A computer reservation and 7.02 A Orin limit in both tables.

The buck switching frequency falls from 200 kHz to 122 kHz to reduce switching and gate-drive heat. The feedback resistors hold the worst calculated raw voltage including ripple to 12.28 V. The lower overvoltage trip is 12.49 V. The Type III compensation model gives a crossover no higher than 11.95 kHz and a phase margin of at least 53.7° across the modeled corners.

The INA190A3 senses total output current across the existing high-side shunt. Its Kelvin pickups add a modeled 28 µV to the 20 mV shunt signal at 20 A. The comparator sheds USB-C at 18.24–19.88 A and restores it at 10.11–12.79 A. Hysteresis exceeds the maximum USB-C branch current, so shedding alone cannot trigger restart.

Two NTC comparators shed USB-C and then turn off both the buck and the series disconnect. The thermostat remains powered from the link while the output is off. The [floor plate interface](../layout/pdn2/NOTES.md#floor-plate-interface) and [thermal acceptance results](../layout/pdn2/report-noiso.md#thermal) specify the mounting and cooling conditions.

## Operating loads

The operating estimates include cameras, fans and USB-C charging. The Orange Pi and Jetson columns describe alternative computer configurations.

| Amps at 12 V | Orange Pi only | Jetson |
|---|---|---|
| Orange Pi 3 A at 5 V | 1.4 | 0 |
| Rest of logic, guess | 1.4 | 1.4 |
| Two cameras, 5 W each, guess | 0.9 | 0.9 |
| Jetson at 65 W | 0 | 5.4 |
| Two fans, 0.3 A each, guess | 0.6 | 0.6 |
| USB-C, both ports at 23.5 W, 92 % | 4.3 | 4.3 |
| **Total** | **8.6** | **12.6** |

## D85 soft start and power release

The LM5146 charges the raw rail in 8.0 ms nominal. Its 100 nF soft-start capacitor and the fitted raw capacitance bound the charging current at 3.73 A. A Basic 47 nF gate capacitor and the existing 22 kΩ series resistor limit the LTC4368 output turn-on. The two 100 V pass MOSFETs share sources and oppose each other's body diodes. The added MOSFET blocks charge from the protected rail into the buck when the gate is off.

A 22 µF capacitor delays the logic and fan enables at least 148 ms from the start of the protected-rail rise. The three branches use 10 nF slew capacitors. The USB-C eFuse retains its 10 nF capacitor. The logic-board Orin eFuse retains its own slew capacitor. P27 sets the connection capacitance allowance.

At a normal off request the supervisor asserts P2 on the 0x20 expander and stops the USB-C heartbeat. An AO3400A pulls the fast-charge eFuse enable low independent of the current and temperature cutoffs. P2 defaults inactive at reset so the supervisor can program the charging controllers. This board keeps the computers and fans powered while the motor core maintains the link feed, 5 V reference supply and AUX_EN. The motor core must implement its own timeout and release. P28 records the interface and undervoltage limits.

The spare LM2903B channel compares a divided battery voltage with the thermostat reference. Positive feedback sets 24.0 V falling and 25.0 V rising nominal. The LTC4368 opens at 10.52 V falling on the raw rail. It rearms at 11.05 V nominal after 22–45 ms of valid supply. The output switch blocks reverse flow into the raw rail after cutoff.

The schematic and board contract retain the Basic 4.7 nF feed-forward capacitor. See the startup calculation, assembly stock and pending bench checks in the [D85 report](../layout/pdn2/report-noiso.md#soft-on-and-soft-off).
