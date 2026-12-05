# Logic board layout

The 110 × 112 mm board is fully routed. The two 5 V banks divide the camera loads. The bank-balance section records the earlier load transfer. The Neon review section records the current board and its remaining fault cases. [KiCad board](../../tools/out/logic/logic.kicad_pcb)

**Stackup and placement.** In1 and In4 provide ground reference. All four 480 Mbit/s pairs stay on F.Cu. In2 and B.Cu carry 12 V from the north XT60 around the mounting hole to the bucks. In3 distributes the two 5 V rails and clean 3.3 V. Outer-layer pours carry the Orin and USB-C currents. Copper is 70 µm outside and 35 µm inside. Bank 2 moved toward the three west USB-C ports and bank 1 toward the south tap. The regulators are 17.88 mm apart. Each has two 100 nF capacitors within 1.5 mm of VIN and ground, and a top-only switch node. In total, 94 footprints moved or rotated. The 304-footprint design retains the Orin fault and re-arm circuit. No BOM parts changed. [Assembly view](../../tools/out/logic/assembly.png)

| Check | PCB before bank balance |
|---|---|
| KiCad DRC | **0 errors, 0 unconnected, 0 parity differences** under the byte-identical committed project and rules. There are 300 warnings covering dangling copper, slivers, isolated copper and silkscreen. [DRC](acceptance/drc.json) |
| Board verification | **558 of 558 pass**, with seven recorded owner or bench items open. [Verification log](acceptance/verify.log) |
| Power copper | **39 of 39 pass**, including every via-current margin. Maximum steady drop is 18.87 mV against 50 mV allowed. Worst copper rise by IPC-2221 is 19.3 °C against 20 °C allowed. [Power cases](acceptance/power.json) |
| USB | **4 of 4 pass** both checks. All eight traces have 0 mm unreferenced and zero vias. Maximum pair skew is 0.692 mm. [Pair check](acceptance/pair-check.log) · [Reference model](acceptance/usb-reference.json) |
| Placement | **125 of 146** additional geometry checks pass. All grip checks pass. The exceptions cover component distances, the supervisor antenna and limb 4 plug access. The register also documents the supervisor USB switches, connector-side routing and chassis clearances. [Measurements and reasons](acceptance/placement-exceptions.md) |

**Buck temperatures before bank balance.** The budget loads were **2.1232 A and 9.012 A**. At 50 °C ambient and 10 W/m²K convection per face with radiation to the enclosure, the modeled junctions reached **102.0 °C and 131.3 °C** at 93% efficiency and **111.8 °C and 151.5 °C** at 91%. [Thermal results](acceptance/thermal.json) · [Operating limits](https://www.ti.com/lit/ds/symlink/tps56c215.pdf)

## Bank balance

Camera port 1 moves to bank 1 because its input is closest to that bank's copper. The eFuse input, CC controller, bias and bypass capacitors all use the same rail. Camera port 2 and the Orange Pi stay on bank 2. Loads are **5.1232 A and 6.012 A**, with both cameras retaining 5 V at 3 A. The banks use the same 5.07–5.22 V settings. [L67 and L35](../../logic/DECISIONS.md)

The camera input reuses its In3 landing and ten power vias. A 6 mm B.Cu pour joins it to the existing bank-1 plane across the In3 signal channels and clean 3.3 V feed. Two enlarged ground barrels carry the increased bank-1 return. A 0.44 mm offset in one In3 bootstrap segment makes room for the 0.70 mm barrel beside the buck. The bank-1 output collector gains a parallel via for the RGB overload case. The layout reuses the accepted parts and component positions.

The published board has zero DRC errors, opens or parity differences, with 296 warnings. The committed project and rule files match byte for byte. Verification passes all 558 checks, and all four USB pairs pass the trace and reference-plane checks. All 39 power cases pass. The largest steady voltage drop is 21.85 mV against 50 mV allowed. The largest IPC-2221 copper rise is 19.4 °C against 20 °C allowed. [DRC](bank-balance/confirmed/drc.json) · [Circuit verification](bank-balance/confirmed/verify.log) · [USB reference coverage](bank-balance/confirmed/usb-reference.json) · [Power cases](bank-balance/confirmed/power.json)

| Efficiency | Bank 1 junction | Bank 2 junction |
|---|---:|---:|
| 93% | 115.7 °C | 120.3 °C |
| 91% | 130.5 °C | 135.9 °C |

The thermal model uses 50 °C ambient, 10 W/(m²·K) convection per face and both faces radiating to the enclosure at 0.9 emissivity. Both bucks exceed the 125 °C target at 91% efficiency. Even with full copper coverage on all six layers in the model, they reach 125.6 °C and 130.3 °C. Installed airflow remains unmeasured. [Thermal cases](bank-balance/confirmed/thermal.json)

## Neon review fixes

| Review finding | Evidence and disposition |
|---|---|
| 1. XIAO socket assembly | D64 calls for ten assembled socket rows. The ten populated `J_SOCKET_*` references use the existing plated holes in the five module footprints. Each assembly reference sits at its row center. The BOM and position export contain all ten rows. [D64](../../DECISIONS.md) · [BOM](neon-review/logic-bom.csv) · [CPL](neon-review/logic-cpl.csv) |
| 2. Supervisor battery | The 22 µF capacitor connects to supervisor VBAT and sits 7.7 mm from the pogo center. At 0.60 A it supplies a 0.3 V drop for at most 11 µs at nominal capacitance. The proposed 1.5 A hold PTC requires a 3 A copper check. The trial under the committed rules reached a 50.6 °C rise against 20 °C allowed and exceeded three via limits. The busiest via carried 1.76 A against its 1.467 A limit before applying the 1.25× imbalance allowance. The fitted 0.75 A hold PTC stays. Its 0.49 A hold rating at 60 °C falls below the 0.594 A burst budget. Hot backup operation remains open. [BHFUSE derating](https://file.elecfans.com/web2/M00/2B/7A/poYBAGHTw1iAL_4DAAZebH4RYPQ382.pdf#page=3) · [Seeed power circuit](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/XIAO_ESP32S3_V1.3_SCH_260115.pdf#page=4) · [3 A copper trial](neon-review/lipo-preview.json) |
| 3. Motor CAN battery fault | TCAN1042HGV specifies ±70 V absolute bus-pin voltage, which covers 58.8 V relative to local ground. If the fault applies 58.8 V across the D74 terminators, 120 Ω dissipates 28.81 W and 220 Ω dissipates 15.72 W. They absorb 0.288 J and 0.157 J in 10 ms or 2.88 J and 1.57 J in 100 ms. The 30 A motor fuse cannot guarantee clearing the 0.76 A logic termination path. Transceiver thermal shutdown does not disconnect the resistors. No clearing time is specified, so pulse-rated packages alone cannot establish survival. The termination and 50 V GH connector remain as specified. [TI TCAN1042HGV §§7.1, 7.9, 8.3](https://www.ti.com/lit/ds/symlink/tcan1042hgv.pdf) · [JST GH ratings](https://jst.de/product-family/show/89/gh) |
| 4. Back-feed | Four 1 kΩ ±1% resistors limit CAN RX pin current to at most 3.64 mA at a 3.6 V driver output. Switch logic power off before removing a limb. Power the Orange Pi only from the D14 cable. The TPS259814L does allow reverse current through its body diode on a hard 12 V input short. The onboard 1 µF stores 72 µJ at 12 V. Carrier capacitance of 1–10 mF would store 0.072–0.72 J and could discharge into that fault. The actual Orin carrier input's reverse blocking is unverified. [Carrier scope](../../CAPABILITIES.md) · [TI TPS25981 §7.3.11](https://www.ti.com/lit/ds/symlink/tps25981.pdf) · [STM32C5 I/O limits](https://www.st.com/resource/en/datasheet/stm32c5a3cg.pdf#page=65) |
| 5. Buck geometry and input capacitors | Bank 1 uses four 10 µF bulk input capacitors, plus the two local 100 nF bypass capacitors. The 40 µF figure is nominal before DC-bias derating. Bank 2 gains a 0.40 mm VIN drill. The proposed PGND sites either cut too far into the switch copper or exceeded barrel-current limits. Both banks keep their existing PGND layout. The upstream USB-C ESD return drill grows to 0.40 mm for the ground-tap short case. TI shows the bootstrap capacitor on the back. The top-only switch pours and feedback and bootstrap placement remain. The feedback and boot component centers are 4.58–11.64 mm from their pins, beyond the requested 4 mm. At 15.87 A a 20 °C copper-rise budget calls for roughly 4.46 mm of 2 oz outer copper. The inductor and switch-pin spacing limits how much area can be removed without re-placing the loop. [TI TPS56C215 §7.4.1](https://www.ti.com/lit/ds/symlink/tps56c215.pdf#page=25) |
| 6. Spring contacts | C54799669 is Extended with 330 in stock. The Extended C5157356 has 5,515 in JLC stock and a 2 mm envelope. Its 7 mm free and 4.7 mm operating heights miss the 12.5 mm free and 11 mm installed stack. The Extended C54799672 has 250 and lists an 11 mm operating height with a 3.5 mm body that cannot fit the staggered contacts. The Extended C5157335 has 2,920 and a 16.5 mm free height with a 12.5 mm operating height, above the installed stack. A locating peg or plated tail reduces side load on the solder joint and requires board holes and requalification of preload and clearance. No drop-in is established. [Xinyangze solder-tail range](https://www.lcsc.com/brand/742-13320.html) · [YZ101725132P-02 dimensions](https://item.szlcsc.com/58244187.html) · [Harwin locating pegs](https://www.harwin.com/connectors-hardware/spring-contacts/) |
| 7. USB copper | Camera port 2 connector skew is 0.404 mm in orientation A and 0.033 mm in orientation B. Both are below 0.5 mm. Its ESD return via moved 0.45 mm. Cleanup removed 130 flagged items. Compared with the original board, 46 fewer vias and 16 fewer tracks are flagged. There are 24 dangling-via, 116 dangling-track and 70 sliver warnings. KiCad supplies no coordinates for the slivers. Y_USB_HUB2 stays at its verified location after a closer placement collided with neighboring copper or blocked the XI route. [WCH CH334 clock input](https://cdn-learn.adafruit.com/assets/assets/000/131/435/original/CH334DS1.PDF#page=28) |
| 8. Supervisor antenna | The module uses its U.FL jack. Fit the Seeed A-02 2.4 GHz FPC antenna on the inside of the nonconductive cover over the expansion edge. Keep it 10 mm from metal and wiring. The module stays in place. Measure coverage with the closed cover. [Seeed A-02](https://www.seeedstudio.com/2-4GHz-FPC-Antenna-1-16dBi-for-XIAO-ESP32S3-p-6440.html) |
| 9. Qwiic and bank 1 setpoint | Logic-side telemetry pin 1 connects directly to ground. Power-board pin 1 is open, so XT60 still provides the sole power return. The 46.4 kΩ/6.2 kΩ divider gives 5.090 V nominal and about 5.017–5.164 V across tolerances. Dropping to 5.05 V nominal would put the worst-case camera load below 4.75 V after the existing 0.255 V cable and path allowance. [Qwiic pinout](https://www.sparkfun.com/qwiic) |
| 10. Efficiency and idle mode | Figure 5-16 indicates about 97.2% in the reference circuit at these loads. Allow for the board's larger hot inductor resistance and estimate at 96%. Retain FCCM until load-step behavior in DCM can be checked. Changing all three bleeders to 10 kΩ reduces their combined loss from about 78 mW to 8 mW at 5.1 V. Fitting 4.7 µF gives a nominal three-time-constant discharge of 141 ms, below the 300 ms board constraint. [TI TPS56C215 Fig. 5-16 and frequency selection](https://www.ti.com/lit/ds/symlink/tps56c215.pdf) · [Bourns inductor data](https://www.bourns.com/docs/product-datasheets/srp1265a.pdf) |
| 11. Mounting and catalog | GH anchors connect to logic ground. The availability audit lists the fitted Orin TPS259814LRPWR. The D83 internal bus stays at 1 Mbit/s with its existing termination. [D83](../../DECISIONS.md) · [Part audit](availability-dec05/AUDIT.md) |

### JLC assembly stock on 2026-12-05

| Parts | LCSC | Class | Pieces |
|---|---|---|---:|
| Ten SHOU HAN PM2.54-1x7PZZ-H8.5 rows | C54876729 | Extended | 11,488 |
| Retained BHFUSE BSMD1812-075-33V | C883146 | Extended | 17,294 |
| Evaluated BHFUSE BSMD1812-150-24V | C883153 | Extended | 41,457 |
| Supervisor 22 µF capacitor | C45783 | Basic | 4,386,457 |
| Four 1 kΩ CAN RX resistors | C21190 | Basic | 31,066,981 |
| Bank 1 fourth 10 µF capacitor | C13585 | Basic | 4,058,114 |
| Bank 1 precision 46.4 kΩ divider | C861420 | Extended | 15,740 |
| Three 10 kΩ bleeders | C25804 | Basic | 49,961,875 |
| Three 4.7 µF USB-C capacitors | C1779 | Basic | 2,126,402 |

The Basic catalog did not provide the specified 8.5 mm socket, the 1812 1.5 A hold PTC or a matching 0.1%, 25 ppm feedback resistor. [Catalog snapshot](neon-review/catalog.json)

The optional mutation harness stops at the retired `J_CAN5V_IN` fixture and also reports an older upstream eFuse check-name mismatch. The acceptance circuit check runs on the released board directly. [Mutation harness log](neon-review/test-verify.log)

### Released board checks

The PCB contains 320 footprints and 201 nets. The verified schematic export has 994 pin records. The local BOM lists 293 fitted parts. The released PCB has the same SHA-256 as the board used for the copper and USB models.

| Check | Result |
|---|---|
| DRC and schematic parity | Zero errors, zero unconnected items and zero parity differences. There are 233 warnings, down from 296. The project and rule files match git HEAD byte for byte. [DRC](neon-review/release-drc.json) |
| Circuit and PCB verification | All 573 checks pass. Seven previously recorded owner or bench items remain open. [Verification](neon-review/verify.log) · [Schematic export](neon-review/schematic-check.json) |
| Power copper | All 39 cases pass. The largest steady drop is 21.42 mV and the maximum IPC-2221 rise is 19.4 °C. Fifteen cases were recomputed after removing the trial ground vias. The other 24 have identical conductor grids, barrel models and terminal geometry. [Power cases](neon-review/release-power.json) · [Model comparison](neon-review/power-model-inputs.json) |
| USB | All four hub-side pairs pass both checks with zero unreferenced length. Camera port 2 measured 0.404 and 0.033 mm skew ahead of its ESD chip. [Pair check](neon-review/pair.log) · [Reference model](neon-review/usb-reference.json) |
| Buck temperature | The model gives 93.53 °C for bank 1 and 97.14 °C for bank 2 at 96% efficiency. It uses 9.61 mΩ winding resistance at 120 °C, 50 °C ambient, 10 W/(m²·K) convection per face and enclosure radiation. These are model estimates pending installed measurements. [Thermal model](neon-review/thermal.json) |
