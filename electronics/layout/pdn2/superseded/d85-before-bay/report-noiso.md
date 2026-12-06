# Computer power board after D81

The 76 mm wide × 142 mm long D81 board was designed for 25 A (300 W). The Thermal section records the current D84 rating and mounted-board results.

| Removed | Added |
|---|---|
| MPQ0125V3NBC isolated supply | LM5146QRGYRQ1, BSC070N10NS5 high-side MOSFET, BSC027N10NS5 low-side MOSFET and CSBX2212-6R8M inductor |
| Q_BRICK and its return-gate pull-down | High-side enable from AUX_EN, LTC4368IMS-2, a 100 V BSC027N10NS5 series switch and a 1 mΩ shunt |
| Two CA-IS3020S devices and their buffer components | TCA9517DR between the 3.3 V supervisor bus and the 5 V link |

The 200 kHz synchronous buck uses a 100 V controller and 100 V MOSFETs for the 30–58.8 V pack and approximately 80 V braking transients. The parts audit selected the pin-compatible LM5146-Q1, C1850329. At 48 V input, the estimated losses include the series switch and its shunt. Board temperature rise assumes 40 °C ambient and 20 W/m²K convection on each face. [Controller listing](https://jlcpcb.com/partdetail/C1850329), [parts availability audit](parts-availability.md)

| Operating load | 12 V current | Efficiency | Supply loss | Peak board rise |
|---|---:|---:|---:|---:|
| Orange Pi | 8.6 A | 94.7% | 5.80 W | 40 °C |
| Jetson | 12.6 A | 95.1% | 7.80 W | 52 °C |

The overvoltage controller opens the series switch at about 12.9 V, leaving the raw-rail capacitors upstream. It operates independently of the buck and upstream fuse. J_LINK’s five ground contacts share one return to the motor-core star point. At 100 kHz, the modeled I²C rise times are 471 ns and 905 ns against a 1,000 ns limit.

The D81 verifier passed. KiCad reported **0 errors, 0 unconnected items and 0 parity issues** under the original project and rule files. L1 had 95 same-net via-in-pad entries. L4 measured 0.200095 mm at all eight trimmed lands. At 25 A, the copper model found all power paths connected, no via overloads and a 13.7 °C copper-only rise. [D81 schematic](../../tools/out/pdn2/superseded/d81-before-d84/previous-artifacts/pdn2-schematic.pdf), [D81 power results](../../tools/out/pdn2/superseded/d81-before-d84/previous-artifacts/post.json)

At 58.8 V and 25 A, supply loss is estimated at 18.8 W. With component losses included, the board model reaches **167 °C**, above the 100 °C model limit. Full-load acceptance requires a verified heat-removal path. Fault-injection testing also remains open. The estimated 16 V fault peak excludes deeper inductor saturation and parasitic ringing.

## Thermal

D84 rates the supply at **240 W (20 A)**. The two fan headers supply 2 A each. The computers and fans have 16.63 A of guaranteed capacity. The USB-C branch can deliver 45 W when the other loads leave enough headroom. The total-current comparator sheds USB-C at 18.24–19.88 A and rearms at 10.11–12.79 A. Its minimum hysteresis exceeds the full USB-C branch limit.

The 10S tool-pack pair runs at 30–42 V. D1a retains 58.8 V in the electrical envelope. The braking simulation gives a peak near 58.8 V for a high-return case at a full 42 V pack. It provides no maximum event duration, so the last row bounds the temperature at any duration by holding the same dissipation to equilibrium. The 42 V, 20 A case sets the normal floor limit because it must run continuously up to the current-shedding threshold with USB-C available.

| Load | Battery | 12 V output | Buck loss | Peak PCB | Hottest MOSFET junction |
|---|---:|---:|---:|---:|---:|
| Orange Pi | 42 V | 8.6 A | 4.10 W | 71.7 °C | 62.2 °C |
| Jetson | 42 V | 12.6 A | 5.89 W | 72.0 °C | 69.0 °C |
| Rated before USB-C shed | 42 V | 20 A | 10.70 W | 93.1 °C | 86.1 °C |
| Braking, steady upper bound | 58.8 V | 20 A | 11.74 W | 93.1 °C | 90.9 °C |

The table uses 40 °C ambient and a 44 °C floor. It includes the full-rated PCB copper loss in every temperature case. The model permits **44.83 °C** at the floor under the contact lands at continuous 42 V and 20 A. Specify **44 °C maximum** for chassis design. At that floor temperature, the plate receives 16.5 W continuously and up to 17.5 W in the braking bound. The corresponding normal floor-to-ambient allowance is about 0.24 K/W for this board's heat.

The exposed copper lands conduct through filled and capped vias and 0.508 mm silicone-fibreglass pads rated 5 W/(m·K). Four insulated M2 clamps compress the pads onto the 6061 floor. Modeled junction-to-plate resistances are 9.82 K/W for the high-side MOSFET, 7.91 K/W for the low-side MOSFET and 8.35 K/W for the series switch. The inductor, buck shunt and output shunt have modeled terminal-to-plate resistances of 4.80, 7.70 and 9.75 K/W. [Floor interface](NOTES.md#floor-plate-interface), [D84 thermal results](../../tools/out/pdn2/superseded/d84-before-d85/thermal.json)

The hardware thermostat sheds USB-C at a sensed board temperature of **68.6–76.3 °C** and shuts off the 12 V output at **81.4–91.5 °C**. Minimum hysteresis is 6.0 °C and 5.9 °C respectively. A sustained braking excursion can reach the USB-C thermal-shedding range while the 12 V output stays within the thermal limit.

The model passes the original 100 °C board limit and the 25 °C to 100 °C component tolerance checks. The 20 A copper solve finds all modeled paths connected, zero via overloads and 13.62 °C copper-only rise against 20 °C allowed. `verify.py` passes, the schematic export matches the netlist, and KiCad reports **0 errors, 0 unconnected items and 0 parity issues** under the original project and rule files. The chassis team still needs to verify contact compression and floor temperature on hardware. The logic coordinator can copy the revised [budget table](../../pdn2/CHANGES.md#12-v-load-budget). [Copper results](../../tools/out/pdn2/copper.json), [DRC](../../tools/out/pdn2/routing-drc.json), [LCSC classes and stock](thermal-parts.md)

## Soft on and soft off

The values below bound capacitor charging current. The calculation multiplies the largest allowed load capacitance by the fastest slew from the datasheet current and the smallest effective timing capacitor. It gives the pass-switch gate capacitor and the fan and logic enable-delay capacitor a 50% capacitance allowance for bias, temperature and tolerance. The fan and Orin allowances require measurement with the intended loads.

| Stage | Timing component | Capacitance charged | Nominal / maximum slew | Maximum charging current |
|---|---:|---:|---:|---:|
| LM5146 raw rail | 100 nF | 1,587 µF | 8.0 ms nominal, 4.95–12.25 ms | 3.73 A |
| LTC4368 protected rail | 47 nF with 22 kΩ | 840.4 µF | 0.745 / 2.55 V/ms | 2.15 A |
| Each fan eFuse | 10 nF | 111 µF, including 100 µF external | 0.200 / 0.499 V/ms | 55 mA |
| Logic eFuse | 10 nF | 88.4 µF, including the Orin eFuse input capacitor | 0.460 / 0.827 V/ms | 73 mA |
| USB-C eFuse | 10 nF | 44.2 µF | 0.330 / 0.745 V/ms | 33 mA |
| Orin eFuse on the logic board | 3.3 nF | 1,001.1 µF, including 1,000 µF external | 1.00 / 2.26 V/ms | 2.26 A |

The logic and fan enables wait at least 148 ms from the beginning of the protected-rail rise. The pass MOSFET gate calculation gives 86.5 ms to charge at the specified minimum gate current. The switch and USB-C eFuse can overlap for up to 2.18 A of capacitor current. Both fans stay below the 2.066 A lowest eFuse limit with 2 A of load and the stated charging current. The total after the main ramp is at most 16.85 A with the guaranteed loads and capacitor currents. The Orin limiter includes downstream charging and running current in its own branch limit. Verify the USB-C converters' internal startup pulse and the loaded ramps on the bench. [LM5146](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [LTC4368](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf), [TPS25947](https://www.ti.com/lit/ds/symlink/tps25947.pdf), [TPS2597](https://www.ti.com/lit/ds/symlink/tps2597.pdf), [TPS25982](https://www.ti.com/lit/ds/symlink/tps25982.pdf), [TPS25981](https://www.ti.com/lit/ds/symlink/tps25981.pdf)

At a normal off request the supervisor asserts P2 at 0x20 and stops the heartbeat. The USB-C eFuse opens while the logic and fan branches remain enabled. The motor core must hold VBAT_AUX, +5V_LINK and AUX_EN through supervisor release or the hardware timeout of about 30 s. The fitted motor core still drops AUX_EN at master-off. Verify the upstream hold and the supervisor command together. Pulling the cable removes the computer feed immediately.

The battery UVLO opens the buck at 24.0 V falling and rearms at 25.0 V rising nominal. The minimum calculated hysteresis is 0.42 V across the component and enable-source corners. The raw-rail switch opens at 10.52 V and rearms at 11.05 V nominal after 22–45 ms of valid supply. Two 100 V MOSFETs with opposing body diodes block reverse flow from the protected rail after cutoff. The LTC4368-2 also trips on reverse current while the pair is on. The raw capacitor bank can still discharge into the input node through the fault clamp. The motor core's upstream ideal diode blocks that discharge from reaching a removed pack. The 22 kΩ resistor isolates the gate slew capacitor during hard faults. The gate-charge estimate gives 9.7 µs for turn-off at the specified MOSFET test point. Scope the protected-rail peak with the high-side buck MOSFET shorted. [LM2903B](https://www.ti.com/lit/ds/symlink/lm2903b.pdf), [BSC027N10NS5](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bsc027n10ns5-datasheet-en.pdf)

### Assembly stock

| Parts | LCSC | JLCPCB class | Stock on 2026-12-05 |
|---|---|---|---:|
| Fan and logic 10 nF slew capacitors | C57112 | Basic | 3,189,751 |
| Pass-switch 47 nF slew capacitor | C1622 | Basic | 1,911,325 |
| Group-enable delay capacitor | C12891 | Basic | 3,185,022 |
| UVLO high-side 150 V resistor | C17436 | Extended | 133,568 |
| UVLO divider and USB-C shutdown pull-down | C25804 | Basic | 50,003,321 |
| UVLO feedback resistor | C23178 | Basic | 1,020,245 |
| USB-C shutdown MOSFET | C20917 | Basic | 1,053,505 |
| Series MOSFET | C534315 | Extended | 550 |
| Buck feed-forward capacitor | C53987 | Basic | 1,086,964 |
| Buck inductor | C6157700 | Extended | 1 |
| LTC4368-2 | C688402 | Extended | 60 |

The 150 V resistor fits the divider and carries the battery surge with voltage and power margin. The series MOSFET needs 100 V, low resistance and a published linear safe operating area. Both are Extended. The 220-unit C32712981 inductor uses a 27.9 × 22.7 mm body and a different land pattern. The fitted 22.5 × 22 mm inductor keeps its 48 A typical saturation rating and clears the raw bulk capacitor. Same-footprint Basic or higher-stock JLC substitutes for the inductor and LTC4368-2 remain open. DigiKey lists the exact inductor with 289 units. Mouser lists 5,487 of the exact disconnect controller and indicates that it will stop carrying the part after this inventory is depleted. [Inductor](https://www.digikey.com/en/products/detail/codaca/CSBX2212-6R8M/16516441), [Disconnect controller](https://www.mouser.com/en/ProductDetail/Analog-Devices/LTC4368IMS-2PBF?qs=5aG0NVq1C4yQGBsRaTKLEg%3D%3D)

### D85 checks

The verifier passes. KiCad reports zero DRC errors, zero unconnected items and zero schematic parity findings with the original project and rule files. The schematic exports all 134 nets and 741 pins with no contract errors. ERC reports zero errors and 452 warnings from generated symbol entries and off-grid endpoints. The board retains the 142 × 76 mm outline and the USB4105 trim. Its 149 via-in-pad entries have matching nets. [Schematic](../../tools/out/pdn2/pdn2-schematic.pdf), [DRC](../../tools/out/pdn2/routing-drc.json), [ERC](../../tools/out/pdn2/sequence-work/erc.json)

The revised plate model passes at the 20 A rating. All copper paths are connected and all via currents meet their limits. Copper alone adds 13.49 °C. The continuous floor limit at the contact lands is 44.39 °C with 40 °C ambient. Specify a 44 °C floor. At that temperature the second series MOSFET adds 1.62 W in the modeled 20 A cases. The continuous case sends 18.07 W to the floor. The two series MOSFETs have modeled junction-to-plate resistances of 7.47 and 7.91 K/W. [Copper checks](../../tools/out/pdn2/copper.json), [Thermal results](../../tools/out/pdn2/thermal.json)

| Load | Battery | Output | Supply loss | Peak board temperature | Peak MOSFET junction |
|---|---:|---:|---:|---:|---:|
| Orange Pi | 42 V | 8.6 A | 4.40 W | 71.6 °C | 62.5 °C |
| Jetson | 42 V | 12.6 A | 6.53 W | 71.9 °C | 69.4 °C |
| Rated before USB-C shed | 42 V | 20 A | 12.32 W | 93.4 °C | 86.8 °C |
| Braking, steady upper bound | 58.8 V | 20 A | 13.36 W | 93.4 °C | 91.6 °C |
