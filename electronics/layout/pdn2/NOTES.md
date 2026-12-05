# Computer power layout

## Power and interfaces

The board fits a 146 × 76 mm outline. The power stage occupies the former isolated-supply area. Both USB-C port placements retain the USB4105 locating-hole trim from L4. IPC-4761 Type VII filled and capped vias are required at every drill that intersects an SMD land under L1.

Place all surface-mount components on the front. The rear copper openings sit against the dielectric thermal pads. Keep the area beneath the spreader free of components. Expander P3 reads the active-low LTC4368 fault indication.

The board uses one ground plane system. The five J_LINK returns lead to the motor-core star connection. The two inner ground planes carry returns across the area previously occupied by the isolation keepout. The logic board grounds pin 1 of its telemetry connector locally. The computer power board leaves pin 1 open. Use a three-conductor telemetry cable and the return through the XT60 harness. Connect battery and logic loads to the board at J_LINK and the protected 12 V outlet respectively.

The LM5146-Q1 drives 100 V MOSFETs at 110 kHz, set by the 90.9 kΩ timing resistor. The Coilcraft SER2918H-682KL supplies 6.8 µH with 2.86 mΩ maximum DCR at room temperature. The 402 Ω current-limit resistor and 2 mΩ shunt give a modeled 20.12 A minimum average current limit at 30 V and a 45.64 A peak at the 80 V design transient. Coilcraft gives a typical 45.9 A threshold for 30% inductance loss. Confirm hot saturation and switch-node ringing on the first assembly. An LP2951 derives the external gate-bias rail from the protected 12 V output. The LM5146 starts from its internal regulator. [Controller datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [Inductor datasheet](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf)

The 0.1% feedback divider sets the nominal raw output to 12 V. The 100 nF soft-start capacitor gives an 8 ms nominal ramp. The averaged Type III compensation model includes both capacitance states across the disconnect. Verify loop gain and overshoot on the first assembly.

## Overvoltage protection

A separate LTC4368-2 monitors the raw output through the 124 kΩ and 4.99 kΩ divider. At about 12.9 V it discharges the shared gate of the 100 V forward-blocking switch and the protected-side 40 V reverse-blocking switch. Their body diodes oppose each other, so the off switch isolates the raw and protected rails in both directions. A Schottky diode returns raw-rail overshoot to the input bus. The normal current path includes a 1 mΩ series shunt. AUX_EN authorizes the buck and output switch. The motor core must hold it through normal shutdown until the supervisor releases it or the core timeout expires. [Protection controller datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf)

The first-order calculation with an 80 V input, four 330 µF raw capacitors at their minimum tolerance, and 10 µs to disconnect gives about 16 V on the protected rail. The model assumes fixed inductance during the fault and omits parasitic ringing. Verify the rail peak and switch safe operating area with a shorted high-side FET. The series switch opens independently of upstream fuse clearing. The 58 V upstream link fuse still limits full-pack fault qualification to its own voltage rating.

## Motor-core feed requirements

Enable VBAT_AUX after J_LINK is fully mated. Ramp the computer input from zero at no more than **2.0 V/ms**. Hold AUX_EN low throughout the ramp and for at least 1 ms after the rail settles. A 42 V ramp takes at least 21 ms and a 58.8 V ramp takes at least 29.4 ms.

The computer board presents 253 µF nominal at zero bias and **306 µF maximum**. The model gives **0.612 A** maximum total charging current and **0.528 A** into the 220 µF reservoir. The total input peaks at 58.82 V for a 58.8 V source. The two 220 mΩ resistors are in series with the reservoir and dissipate at most 0.123 W combined during the ramp. [Ramp calculation](../../tools/out/pdn2/ramped/check_ramp.json)

Provide **0.50–2.30 µH total series inductance** from the motor-core low-impedance feed to the pdn2 input. Count the cable, board paths and any series choke. The minimum keeps the link resonance below the buck switching band. If the cable falls below it, put series inductance after the motor-side bypass capacitance. Confirm incremental inductance at the operating feed current and check ripple on the assembled link. At 42 V and 20 A output, the modeled ripple is 2.53 A in the 3.5 A reservoir, 12.09 A in the ceramic bank and 3.53 A in the link. [Switching calculation](../../tools/out/pdn2/ramped/check_ramp.json)

## Link I²C

A TCA9517DR translates between the supervisor's 3.3 V segment and the motor core's 5 V segment. It presents high-impedance bus pins when powered off. The adjacent boards provide one 2.2 kΩ and one 4.7 kΩ pull-up per signal on the 3.3 V and 5 V segments respectively. At 100 kHz, the 30–70% RC estimates are 471 ns at 250 pF and 905 ns at 225 pF with 1% pull-ups. Both meet the 1 µs standard-mode limit. Measure the bus capacitance and confirm the low level during acknowledgment on the 5 V side. [Translator datasheet](https://www.ti.com/lit/ds/symlink/tca9517.pdf)

## Floor plate interface

Specify the JLCPCB 1.6 mm six-layer 7628 stack geometry with 2 oz finished outer copper, 1 oz inner copper and Tg155 FR-4. The board-surface limit is 130 °C, 25 K below Tg. The power MOSFET junction limit is 125 °C against a 175 °C rating. [Fabrication capabilities](https://jlcpcb.com/6-layer-pcb/), [MOSFET datasheet](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bsc070n10ns5-datasheet-en.pdf)

Keep each thermal contact electrically insulated from the chassis. The backside openings expose ENIG copper and copper-capped barrels. Apply Bergquist TGP 10000ULM silicone at 1.016 mm nominal thickness and 10% compression. Use hard stops at 0.914 mm compressed thickness and insulated shoulder washers at the four M2 holes. The 173 kPa datasheet modulus gives about 30 N total over the contact rectangles at 10% strain. Confirm contact pressure and dielectric integrity on the assembly. The pad has a published 3.2 kV dielectric breakdown on a 40 mil sample. [Pad datasheet](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-10000ULM-en_GL.pdf)

Use a 60 × 50 × 2.2 mm buck spreader with its 60 mm edge along the PCB length. The three buck windows span 51.5 × 29.5 mm. Add two 2.2 mm raised 6061 faces at the output and USB-C windows. The model allows a 0.10 mm, 2 W/(m·K) bondline under each added face. Relieve the spreaders for through-hole tails and mounting holes. The UVLO resistor and brake comparator mount on the component face. Check through-hole tail clearance and plug access in the bay. The airflow model requires 1.68 L/s through the duct with the cover installed.

Coordinates are in millimetres from the PCB outline's upper-left corner. Use B.Mask to locate the copper apertures. The insulating pad covers each rectangle and the gaps between adjacent nets.

| Contact region | x minimum | y minimum | x maximum | y maximum |
|---|---:|---:|---:|---:|
| Controller and buck switches | 31.5 | 53.0 | 53.6 | 69.5 |
| High-side drain and input copper | 40.2 | 45.0 | 53.6 | 53.0 |
| Inductor terminations | 53.2 | 40.0 | 83.0 | 62.35 |
| Output switches and shunt | 95.7 | 51.0 | 119.4 | 63.0 |
| USB-C power stages | 104.0 | 11.8 | 118.0 | 41.6 |

| M2 clamp axis | x | y |
|---|---:|---:|
| H_THERM_1 | 60.2425 | 30.4387 |
| H_THERM_2 | 42.0000 | 72.6000 |
| H_THERM_3 | 91.4000 | 63.3113 |
| H_THERM_4 | 112.5361 | 60.8387 |

## Full-load checks

The copper limits use 20 A on the buck output, 9.5 A RMS at the battery link and 18 µm minimum barrel plating. The mounted thermal model uses the copper loss at each case, the actual heat lands and the 1.9 K/W floor-to-inlet resistance from the chassis study. The inlet air is 40 °C. The buck thermistor sheds USB-C at 75.4–83.7 °C and turns off the output at 87.8–98.8 °C. Each USB-C thermistor sheds the common USB-C branch at approximately 95 °C and restores it near 91 °C. Measure junction tracking before release. The 220 µF reservoir remains below its 3.5 A rating with the specified feed inductance. The mounted temperature limits also apply to the damper, reservoir and inductor. [Layout review results](report-noiso.md#neon-review-fixes)

## Verification results

KiCad 9.0.8 checks the populated board against the original project and rule files. The L4 pad geometry retains 0.20009 mm clearance at each of the eight trimmed lands. Filled and capped barrels extend the via-in-pad schedule under L1. The service checks include the existing connectors and the board retains its 76 mm width. [DRC](../../tools/out/pdn2/routing-drc.json), [L4 measurements](../../tools/out/pdn2/l4-clearance.json), [via-in-pad schedule](via-in-pad.csv)

## Stock qualification

The fitted board retains the Coilcraft inductor and LTC4368-2. The auxiliary feed short-pulse analysis and TPS48111 candidate are in the [swap report](report-noiso.md#first-pulse-fault-current-and-swaps). The staged layout still has open routes and needs protection timing and temperature qualification before release.

## Buck acceptance

The 42 V, 20 A case gives 116.65 °C board surface, 113.41 °C hottest MOSFET junction and 124.91 °C winding. The 20 A copper solve gives 12.61 K maximum rise and zero overloaded vias. Cold-start the fitted board at −20 °C and check step response with the LTC4368 open and closed. Measure at least 45° of phase margin in both states at −20 °C and 85 °C. Report the installed winding temperature at 42 V and 20 A. [Last review](report-noiso.md#last-review-items)

A bank of four 220 µF polymers fits the pads, but its 704 µF minimum falls below the 771 µF needed in the D81 fault screen. The fitting 330 µF polymer is below the assembly stock threshold. [Capacitor qualification](report-noiso.md#100-v-polymer-qualification)
