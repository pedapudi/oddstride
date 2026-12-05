# Chassis D board and harness study

The raised front bay clears the checked leg motions. The motor harness shown in the render fails bend and clearance requirements. Its lead lengths describe the candidate geometry for packaging comparison.

## Front bay

The outer plan remains 121.05 × 194.8 mm. The bay keeps the 22 mm pack lane and the same neck clearance. The full-length outboard shelf starts at Z98, above the tuck sweep. A 66 × 146 mm hollow saddle reaches down to the original deck at Z47.225. Its outer shelf uses R4.5 rounds. R9 forms the crowned lid perimeter and the lid reveal is 0.8 mm. The apex at Z138.79 is 2 mm below the packs and 4 mm below the horizontal lidar ray.

The highest triangle bound entering the full-width bay footprint is Z95.75. The lower saddle footprint follows the projected leg envelope and includes room for the root rounds. The native mesh proof gives 6.68 mm minimum clearance at full-roll level tuck, at the right front outer thigh. Stand and sit have at least 64.1 mm and the cached sit and self-right poses at least 68.9 mm. CAD pocket volume is 0.698 L before electronics. The hollow saddle's harness space is outside that volume.

## Board placement and service

The four source files are the respective `pdn`, `breakout6`, `logic`, and `pdn2` KiCad boards in `electronics/tools/out`. The mechanical export `WorkingBoardCoordinates.json` records their Edge.Cuts outlines, hole drills and footprints in chassis coordinates. The logic layout is in progress. Its current file has three-position vertical headers at the four leg CAN locations, while D74 specifies a two-position header. The model reserves the current footprint and routes a twisted pair per leg.

| Board | Outline in KiCad axes | PCB bottom Z | Service and keep-in |
| --- | --- | ---: | --- |
| Front and rear breakout6 | 91 × 69 mm | −31 mm | Each board feeds both legs at its end. The right-angle XT30 rows face ±Y. The fuse top is 20.6 mm above the PCB bottom. The mated boot projects about 10 mm beyond the board. The target is 20 mm for grip and 15 mm beyond the boot for cable departure. |
| Motor core | 130 × 116 mm | −5 mm | The battery studs sit near the rear cable entries. The output studs face the lower harness. A 61 × 58 × 25 mm sink over the FET row bounds the top at Z21.6. |
| Logic | 110 × 112 mm | 22.8 mm | USB exits toward −X, with 37 mm to the nominal tube end. The leg headers lift toward +Z. The 20 mm height allowance leaves 1.25 mm below the machined crown. |
| Computer power | 142 × 76 mm | 104.2 mm | The long axis runs across the bay. The 25 mm capacitor allowance ends at Z130.8. USB exits toward −Y and uses right-angle plugs in the 23.4 mm wall allowance. |

Breakout fuse service requires lifting the crown and removing the upper trays to provide 40 mm along +Z. Both breakouts retain the same six-hole pattern. The native standing check found zero board-to-chassis overlaps. The tray releases, driver access and connector extraction with a fitted harness remain open. The nominal component cylinders and boxes show mounting footprints and height keep-ins. The connector housings and strain relief need vendor samples.

## Cooling

The 3 mm 6061 bay floor carries a 50 × 60 × 2.2 mm local spreader under the buck switches. A 1 mm electrically insulating pad connects the bottom of the board to the spreader. The estimate starts at the plate. It assumes that the board conducts the switch losses to the pad.

Bay cooling uses low intake and opposite high exhaust across the board. Each opening needs at least 840 mm² of net area. A blower must deliver 1.68 L/s at duct pressure to give a 10 K exhaust rise at 19 W, using air density 1.13 kg/m³ and specific heat 1007 J/(kg·K). For effective area 0.040 m², film coefficient 20 W/(m²·K), and 0.30 K/W spreading resistance, plate temperature is ambient + P × (0.30 + 1/(20 × 0.040)) + P/(2ρ cₚQ). This gives about 55 °C at 8 W and 74 °C at 19 W, with 40 °C intake. The electronics team has yet to supply the maximum plate temperature. The openings and the flow rate are design assumptions.

The motor core sink has 12 longitudinal fins in the 61 × 58 × 25 mm envelope. An intake duct feeds the fin ends and a separate exhaust duct exits at the opposite end. At 1.7 L/s the nominal passage velocity is 2.8 m/s. Approximately 0.030 m² of effective fin area at 25 W/(m²·K) gives about 1.33 K/W. Adding 0.19 K/W for the base and 0.26 K/W for mean air warming gives about 1.78 K/W. The 60 A electronics model requires about 1.8 K/W. The duct pressure drop and the narrow 1.2 mm space above the sink require measurement.

## Harness

Each leg has six 14 AWG power conductors and a 26 AWG twisted pair to the first motor. The logic board sends the pair directly. Each breakout supplies an independent fused pair to each motor. The roll motor is body-fixed. Its second port feeds the hip CAN input. Separate CAN links and two Y terminations send CAN through hip and then knee, with 240 Ω at the knee. Hip and knee power and the roll-to-hip CAN pair cross the roll joint. Knee wiring crosses hip pitch at the fork. Each chassis end serves six power pairs and two logic pairs. Current source positions and cable diameters are in `WorkingHarnessRoutes.json`.

The silicone ODs used are 3.6, 2.1, and 6.2 mm for 14, 26 and 8 AWG respectively. The 72% fill rule gives 11.0 mm per leg before the split, 6.0 mm per motor pair, 3.5 mm for a CAN pair, 9.2 mm across roll and 10.3 mm for the main battery pair. Each receiver provides one outer series conductor to the core and one to the series jumper. The nominal battery feeds are 81 and 98 mm and the jumper 134 mm. The candidate breakout/core and computer-power links are 156, 218 and 164 mm. The 8 AWG cut lengths and allowable temperatures need bench verification.

The fixed-feed raceway can occupy the inboard pan floor with centerlines near |Y| 20 and Z−56. A full Ø11 mm trunk leaves about 4.6 mm to the pan's inner floor and 7 mm vertically to the nominal roll-barrel bottom. Geometric routing from the sockets to this corridor still has interference. The candidate 14 mm ID split grommets would sit by the lower end-frame gates at X ±148, Y ±42 and Z−41. The bolt-on fixture and through-pan passages have not been released. The occupied Ø60 bearing passage has no useful trunk area. The cable path stays outside it.

The moving clamp at the lower carrier window is 57.3 mm from the roll axis. Over 124°, its circumferential displacement is 124 mm. The illustrated loop allows 144 mm including 20 mm for entry and exit. The provisional chassis fixed bend requirement is at least five wire ODs. The published silicone flex requirement is 15 ODs, or 54 mm at the inner 14 AWG conductor and 56.8 mm at the bundle center. A bound U turn occupies at least 123 mm across the cable and requires more room than the 20.6 mm high under-barrel channel. The trial circular bow reaches a 29.6 mm neutral radius and hits the pan. A shallow fixed raceway is viable as an envelope allocation. The trial loop reaches about Z−104 at full roll, around 35 mm below the pan. Extending the pan to contain it would occupy the leg and ground clearance.

| Leg | Roll lead | Hip lead | Knee lead |
| --- | ---: | ---: | ---: |
| Front left | 167 mm | 308 mm | 365 mm |
| Front right | 246 mm | 308 mm | 365 mm |
| Rear left | 246 mm | 308 mm | 365 mm |
| Rear right | 167 mm | 308 mm | 365 mm |

The candidate lengths include the trial roll loop and service allowance. They include a neutral knee route through the hip area and lack a qualified pitch flex loop. The 400 mm requirement remains open for a routable harness. The nominal CAN chains range from 0.59 to 0.74 m, within the 4 m electrical limit.

## References

- [14 AWG silicone dimensions and flex radius](https://www.helukabel.pl/public/admin/karty/en/47021.pdf?t=1764397757#page=1)
- [26 AWG silicone dimensions](https://www.silvertincable.com/uploads/pdf/Silicone-wire-UL3135.pdf#page=1)
- [8 AWG silicone dimensions](https://www.ukrctech.co.uk/products/wire-001-8-awg-silicone-wire-rc-8awg)
