# Computer power layout

## Power and interfaces

The board fits a 142 × 76 mm outline. The power stage occupies the former isolated-supply area. Both USB-C port placements retain the USB4105 locating-hole trim from L4. IPC-4761 Type VII filled and capped vias are required at every drill that intersects an SMD land under L1.

The board uses one ground plane system. The five J_LINK returns lead to the motor-core star connection. The two inner ground planes carry returns across the area previously occupied by the isolation keepout. The telemetry cable omits its ground conductor and uses the return through the XT60 harness. Connect battery and logic loads to the board at J_LINK and the protected 12 V outlet respectively.

The 100 V LM5146-Q1 runs a single 12 V, 20 A phase with a BSC070N10NS5 high-side MOSFET and a BSC027N10NS5 low-side MOSFET. The 82 kΩ timing resistor sets 122 kHz. The lower frequency reduces turn-on, recovery and gate-drive losses while keeping the calculated high-corner peak below the 48 A typical saturation rating of the 6.8 µH CSBX2212-6R8M. The nominal full-load inductor current at 58.8 V is approximately 20.3 A RMS against the 26 A temperature-rise rating. [Controller datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [inductor datasheet](https://www.codaca.com/Private/pdf/CSBX2212.pdf), [D84 parts availability](thermal-parts.md)

The 0.1% feedback divider sets the nominal raw output to 12 V from the 0.8 V reference. The 100 nF soft-start capacitor gives an 8 ms nominal ramp at 10 µA. The 470 Ω current-limit resistor and 2 mΩ low-side shunt set a 23.5 A nominal valley limit. The Type III network puts the highest calculated crossover near one tenth of switching frequency. The averaged model checks both capacitance states across the series switch. Verify loop gain, overshoot and ringing on the first assembly.

## Overvoltage protection

A separate LTC4368-2 monitors the raw output through the 124 kΩ and 4.99 kΩ divider. At about 12.9 V it discharges the shared gate of two 100 V output MOSFETs. Their body diodes oppose each other, so the off switch isolates the raw and protected rails in both directions. A Schottky diode returns raw-rail overshoot to the input bus. The normal current path includes a 1 mΩ series shunt. AUX_EN authorizes the buck and output switch. The motor core must hold it through normal shutdown until the supervisor releases it or the core timeout expires. [Protection controller datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf)

The first-order calculation with an 80 V input, four 330 µF raw capacitors at their minimum tolerance, and 10 µs to disconnect gives about 16 V on the protected rail. The model assumes fixed inductance during the fault and omits parasitic ringing. Verify the rail peak and switch safe operating area with a shorted high-side FET. The series switch opens independently of upstream fuse clearing. The 58 V upstream link fuse still limits full-pack fault qualification to its own voltage rating.

## Link I²C

A TCA9517DR translates between the supervisor's 3.3 V segment and the motor core's 5 V segment. It presents high-impedance bus pins when powered off. The adjacent boards provide one 2.2 kΩ and one 4.7 kΩ pull-up per signal on the 3.3 V and 5 V segments respectively. At 100 kHz, the 30–70% RC estimates are 471 ns at 250 pF and 905 ns at 225 pF with 1% pull-ups. Both meet the 1 µs standard-mode limit. Measure the bus capacitance and confirm the low level during acknowledgment on the 5 V side. [Translator datasheet](https://www.ti.com/lit/ds/symlink/tca9517.pdf)

## Floor plate interface

Machine reliefs in the 6061 floor for the through-hole solder tails, connector locating features and the rear UVLO resistor at x 47.2 mm, y 42.9 mm. The five contact regions below use exposed ENIG copper over filled and copper-capped barrels. Keep an intact dielectric pad over each region, including the edges of electrically distinct lands. Insulate the four M2 clamp screws with shoulder washers. Use supported hard stops to compress the 0.508 mm pad to 0.406–0.457 mm after clamping.

The coordinates are millimetres from the PCB outline's upper-left corner in KiCad. Use the PCB's B.Mask artwork for the individual copper apertures. Each pad covers the whole rectangular region, including the masked gaps between nets.

| Contact region | x minimum | y minimum | x maximum | y maximum |
|---|---:|---:|---:|---:|
| Controller and buck switches | 31.5 | 53.0 | 53.6 | 69.5 |
| High-side drain and input copper | 40.2 | 45.0 | 53.6 | 53.0 |
| Inductor terminations | 55.0 | 43.0 | 76.3 | 61.9 |
| Output switches and shunt | 91.7 | 51.0 | 115.4 | 63.0 |
| USB-C power stages | 101.0 | 12.0 | 111.4 | 40.7 |

| M2 clamp axis | x | y |
|---|---:|---:|
| H_THERM_1 | 60.2425 | 30.4387 |
| H_THERM_2 | 42.0000 | 72.6000 |
| H_THERM_3 | 87.4000 | 63.3113 |
| H_THERM_4 | 108.5361 | 60.8387 |

The thermal interface is Bergquist TGP 5000, a 5 W/(m·K) silicone pad reinforced with fibreglass. The model uses 0.268 °C·in²/W at 10% compression. This follows from the published 0.41 °C·in²/W measurement on the 1.016 mm pad after subtracting the bulk conduction difference between the two compressed thicknesses. With a 310 kPa bulk modulus, 10% compression across the five pads corresponds to about 45 N total clamp load. Verify the compressed gaps across all five contacts. The floor temperature limit applies at the pad contact surfaces. [Pad datasheet](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-5000-en_GL.pdf)

## Full-load checks

The electrical solve uses 20 A on the buck output, 9 A at the battery link and 18 µm minimum via plating. The thermal model resolves each copper layer, FR-4 between layers, via barrels and the exposed bottom copper. It uses 40 °C ambient and 10 W/(m²·K) convection on the top face. The metal floor is a specified surface temperature. The body design must achieve that temperature in the mounted bay.

See the [thermal acceptance results](report-noiso.md#thermal) and the [D85 recheck](report-noiso.md#d85-checks). The [isolated board notes](superseded/notes-isolated.md) describe the earlier circuit and layout.

## Verification results

KiCad 9.0.8 checks the populated board against the original project and rule files. The L4 pad geometry retains 0.200095 mm clearance at each of the eight trimmed lands. Filled and capped barrels extend the via-in-pad schedule under L1. The service checks include the existing connectors and the board retains its 76 mm width. [DRC](../../tools/out/pdn2/routing-drc.json), [L4 measurements](../../tools/out/pdn2/l4-clearance.json), [via-in-pad schedule](via-in-pad.csv)
