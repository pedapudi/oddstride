# Computer power board after D81

The 76 mm wide × 142 mm long D81 board was designed for 25 A (300 W). The Thermal section records the 240 W rating and current mounted-board results.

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

The overvoltage controller opens the series switch at about 12.9 V, leaving the raw-rail capacitors upstream. It operates independently of the buck and upstream fuse. The link's ground contacts (D102: XT30(2+2) pin 2 for power, GH pin 2 for signals) share one return to the motor-core star point. At 100 kHz, the modeled I²C rise times are 471 ns and 905 ns against a 1,000 ns limit.

The D81 verifier passed. KiCad reported **0 errors, 0 unconnected items and 0 parity issues** under the original project and rule files. L1 had 95 same-net via-in-pad entries. L4 measured 0.200095 mm at all eight trimmed lands. At 25 A, the copper model found all power paths connected, no via overloads and a 13.7 °C copper-only rise. [D81 schematic](../../tools/out/pdn2/superseded/d81-before-d84/previous-artifacts/pdn2-schematic.pdf), [D81 power results](../../tools/out/pdn2/superseded/d81-before-d84/previous-artifacts/post.json)

At 58.8 V and 25 A, supply loss is estimated at 18.8 W. With component losses included, the board model reaches **167 °C**, above the 100 °C model limit. Full-load acceptance requires a verified heat-removal path. Fault-injection testing also remains open. The estimated 16 V fault peak excludes deeper inductor saturation and parasitic ringing.

## Thermal

The 240 W supply fits a 146 × 76 mm board. The pack runs at 30–42 V in normal use. D1a retains 58.8 V as an electrical overvoltage envelope. The buck and its forward disconnect retain 100 V parts for the approximate 80 V design transient.

The model couples the PCB to the 3 mm 6061 floor from the bay study. With 40 °C inlet air and 1.68 L/s flow, the study predicts about 55 °C at 8 W and 74 °C at 19 W. The model uses 1.9 K/W to the inlet. It allocates 0.262 K/W to mean duct-air heating and 1.638 K/W from the plate to that air. The finite-element network solves the heat split between the plate and convection. It maps the copper I²R loss for each load, using the actual copper layers and barrels and 100 °C copper resistivity. [Chassis calculation](../../../tinfox/solidcraft/scratch/delegate/top/report-7.md), [Plate interface](NOTES.md#floor-plate-interface)

The buck now switches at 110 kHz. The LP2951 takes power from the protected 12 V rail to drive LM5146 VCC through a Schottky diode. This reduces internal regulator loss and shortens the high-side Miller interval. The input bias diode blocks DC feedback into the pack. The 40 V BSC010N04LS reduces the reverse-blocking switch resistance to 1 mΩ at 10 V gate drive. The opposing 100 V forward switch still interrupts a raw-rail overvoltage. The source calculation uses the 6 V on-resistance bounds for both buck MOSFETs, a 1.5 hot-resistance factor, 100 °C copper winding resistance and 0.65 W inductor AC loss allowance. The upper loss estimate uses maximum Miller charge and the datasheet 50 A diode recovery charge scaled to modeled peak current. Check the switching and core loss on hardware. [LM5146](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [High-side MOSFET](https://www.infineon.com/dgdl/Infineon-BSC070N10NS5-DS-v02_01-EN.pdf?fileId=5546d4624a0bf290014a0fc62d9d6b3c), [LP2951](https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf)

| Load | Battery | 12 V output | Supply loss | Floor | PCB hot spot | Hottest power MOSFET | Hottest USB-C IC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Orange Pi, both USB-C ports | 42.00 V | 8.60 A | 3.75 W | 54.2 °C | 86.2 °C | 68.8 °C | 105.6 °C |
| Jetson, both USB-C ports | 42.00 V | 12.60 A | 5.67 W | 57.9 °C | 90.1 °C | 79.2 °C | 109.5 °C |
| Normal-line current cutoff, 240 W supply | 42.00 V | 18.17 A | 9.40 W | 61.9 °C | 90.4 °C | 95.3 °C | 107.6 °C |
| Normal line after USB-C cutoff | 42.00 V | 16.63 A | 8.25 W | 56.5 °C | 82.0 °C | 86.3 °C | Off |
| Highest battery cutoff corner | 46.63 V | 18.17 A | 9.64 W | 62.3 °C | 92.1 °C | 97.3 °C | 108.0 °C |
| Braking after USB-C cutoff | 58.80 V | 16.63 A | 9.26 W | 58.1 °C | 90.4 °C | 96.0 °C | Off |

The table uses the high-side maximum Miller-charge case at 110 kHz. The 42 V row at the current cutoff sets continuous operation in the normal pack range. A separate bound combines the oscillator extremes and a 125 °C winding. It gives a highest modeled power MOSFET junction of **98.8 °C** just before the highest battery cutoff. Both computer configurations retain USB-C at the high-loss corner. The modeled junction-to-plate resistances are 10.15 K/W for the high-side switch, 8.27 K/W for the low-side switch and 7.85/8.53 K/W for the forward and reverse series switches. The USB-C estimates include the package's 9 K/W junction-to-case resistance. The IC is rated for 150 °C junction temperature. [Temperature bounds](../../tools/out/pdn2/bay-work/final/qualification.json)

Holding the initial 20 A with USB-C still on until equilibrium would put the floor at 68.3 °C and the hottest power MOSFET at 106.2 °C at 42 V. At 58.8 V those figures would be 70.0 °C and 115.9 °C. The hardware sheds USB-C before either equilibrium can occur. The conservative transition calculation starts at the 42 V current cutoff, applies the full incremental junction-to-land drop immediately and stores all extra heat in the outer drain copper. That gives 1.22 ms before reaching 100 °C. The eFuse datasheet quotes an 18.9 µs typical turn-off delay at 12 V. Scope the full USB-C input-current turn-off on the board. [TPS25970](https://www.ti.com/lit/ds/symlink/tps2597.pdf)

The full-rated 20 A load with USB-C on is a short pre-shed condition. The total-current cutoff opens USB-C at 16.67–18.17 A. Both normal computer cases keep their full budget. The LMV331 also holds USB-C off at 42.94–46.63 V rising and releases at 42.22–45.98 V falling. Hardware temperature cutoffs operate at 72.1–80.1 °C for USB-C and 81.4–91.5 °C for the whole rail at the thermistor, with at least 6.6 °C and 5.9 °C hysteresis. The braking result holds 58.8 V after the hardware opens USB-C. The simulation gives no maximum braking duration. That steady result bounds the remainder of the excursion once USB-C turns off.

Model conditions include 1.016 mm electrically insulating 10 W/(m·K) silicone at 10% compression, the local buck spreader, and two added raised 6061 contacts at the output switch and USB-C. Confirm the 146 mm keep-in, contact compression, dielectric integrity and installed duct flow with the chassis team. Measure high-side short cutoff, hot inductor saturation, the braking cutoff delay and the single-port 45 W USB-C case on the assembled board. [Mounting dimensions](NOTES.md#floor-plate-interface), [MPQ4242B](https://www.monolithicpower.com/jp/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MPQ4242BGVE-AEC1/document_id/11112/#page=7)

The 20 A copper check connects all modeled paths and finds zero via overloads. Copper-only rise is 10.84 °C against the 20 °C limit. KiCad reports 0 errors, 0 unconnected items and 0 parity differences under the original project and rule files. It reports 28 silkscreen and track-end warnings. The L1 schedule records 171 filled-and-capped via-in-pad sites with matching nets. The schematic export matches 138 nets and 779 pins. ERC reports zero errors and 480 generated-symbol and endpoint warnings. [Copper check](../../tools/out/pdn2/copper.json), [Thermal results](../../tools/out/pdn2/thermal.json), [Schematic PDF](../../tools/out/pdn2/pdn2-schematic.pdf)

### Bay revision parts

| Parts | LCSC | JLCPCB class | JLCPCB stock, 2026-12-05 |
|---|---|---|---:|
| Buck inductor | [C3911802](https://jlcpcb.com/partdetail/C3911802) | Extended | 20 |
| Reverse-blocking MOSFET | [C501508](https://jlcpcb.com/partdetail/C501508) | Extended | 4,211 |
| Switching frequency and USB thermostat | [C185305](https://jlcpcb.com/partdetail/C185305) | Extended | 19,702 |
| Buck high-side gate resistor | [C22936](https://jlcpcb.com/partdetail/C22936) | Basic | 307,720 |
| Buck current limit | [C666875](https://jlcpcb.com/partdetail/C666875) | Extended | 2,559 |
| Gate-bias regulator | [C7987](https://jlcpcb.com/partdetail/C7987) | Extended | 3,756 |
| Battery bias diode | [C108807](https://jlcpcb.com/partdetail/C108807) | Extended | 34,013 |
| Gate-bias Schottky | [C8598](https://jlcpcb.com/partdetail/C8598) | Basic | 1,849,875 |
| Gate-bias divider top | [C25981](https://jlcpcb.com/partdetail/C25981) | Basic | 465,686 |
| Gate-bias divider bottom | [C21190](https://jlcpcb.com/partdetail/C21190) | Basic | 31,085,605 |
| Gate-bias output capacitor | [C13585](https://jlcpcb.com/partdetail/C13585) | Basic | 4,061,585 |
| Gate and brake supply bypass | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | 33,897,027 |
| Current and brake reference resistors | [C95204](https://jlcpcb.com/partdetail/C95204) | Extended | 1,985,867 |
| Current cutoff lower resistor | [C22803](https://jlcpcb.com/partdetail/C22803) | Extended | 112,779 |
| Current cutoff feedback | [C25950](https://jlcpcb.com/partdetail/C25950) | Extended | 134,214 |
| Brake comparator | [C34731](https://jlcpcb.com/partdetail/C34731) | Extended | 197,373 |
| Brake battery divider top | [C17436](https://jlcpcb.com/partdetail/C17436) | Extended | 133,568 |
| Brake battery divider lower pair | [C728590](https://jlcpcb.com/partdetail/C728590) | Extended | 117,901 |
| Brake battery divider lower pair | [C122538](https://jlcpcb.com/partdetail/C122538) | Extended | 1,152,552 |
| Brake comparator feedback | [C23178](https://jlcpcb.com/partdetail/C23178) | Basic | 1,020,271 |
| Disconnect controller, retained | [C688402](https://jlcpcb.com/partdetail/C688402) | Extended | 60 |

The fitted inductor and protection controller are below the 1,000-unit assembly requirement. Their replacement status is in the [stock follow-up](#jlcpcb-stock-follow-up).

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

The logic and fan enables wait at least 148 ms from the beginning of the protected-rail rise. The pass MOSFET gate calculation gives 87.65 ms to charge at the specified minimum gate current. The switch and USB-C eFuse can overlap for up to 2.18 A of capacitor current. Both fans stay below the 2.066 A lowest eFuse limit with 2 A of load and the stated charging current. The total after the main ramp is at most 16.85 A with the guaranteed loads and capacitor currents. The Orin limiter includes downstream charging and running current in its own branch limit. Verify the USB-C converters' internal startup pulse and the loaded ramps on the bench. [LM5146](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [LTC4368](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf), [TPS25947](https://www.ti.com/lit/ds/symlink/tps25947.pdf), [TPS2597](https://www.ti.com/lit/ds/symlink/tps2597.pdf), [TPS25982](https://www.ti.com/lit/ds/symlink/tps25982.pdf), [TPS25981](https://www.ti.com/lit/ds/symlink/tps25981.pdf)

At a normal off request the supervisor asserts P2 at 0x20 and stops the heartbeat. The USB-C eFuse opens while the logic and fan branches remain enabled. The motor core must hold VBAT_AUX, +5V_LINK and AUX_EN through supervisor release or the hardware timeout of about 30 s. The fitted motor core still drops AUX_EN at master-off. Verify the upstream hold and the supervisor command together. Pulling the cable removes the computer feed immediately.

The battery UVLO opens the buck at 24.0 V falling and rearms at 25.0 V rising nominal. The minimum calculated hysteresis is 0.42 V across the component and enable-source corners. The raw-rail switch opens at 10.52 V and rearms at 11.05 V nominal after 22–45 ms of valid supply. The two MOSFETs with opposing body diodes block reverse flow from the protected rail after cutoff. The LTC4368-2 also trips on reverse current while the pair is on. The raw capacitor bank can still discharge into the input node through the fault clamp. The motor core's upstream ideal diode blocks that discharge from reaching a removed pack. The 22 kΩ resistor isolates the gate slew capacitor during hard faults. The gate-charge estimate gives 10.46 µs for turn-off at the specified MOSFET test point. Scope the protected-rail peak with the high-side buck MOSFET shorted. [LM2903B](https://www.ti.com/lit/ds/symlink/lm2903b.pdf), [BSC027N10NS5](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bsc027n10ns5-datasheet-en.pdf)

## JLCPCB stock follow-up

JLCPCB assembly inventory on 2026-12-05 sets the counts below. The inductor and protection controller remain open against the 1,000-unit minimum.

| Part | LCSC | Class | JLCPCB stock | Status |
|---|---|---|---:|---|
| SER2918H-682KL buck inductor | [C3911802](https://jlcpcb.com/partdetail/C3911802) | Extended | 20 | Fitted |
| LTC4368IMS-2#PBF protection controller | [C688402](https://jlcpcb.com/partdetail/C688402) | Extended | 60 | Fitted |
| TD03G4020BT current-limit resistor | [C666875](https://jlcpcb.com/partdetail/C666875) | Extended | 2,559 | Fitted in the existing 0603 footprint |
| MTP2915-6R8MC buck inductor | [C881788](https://jlcpcb.com/partdetail/C881788) | Extended | 1,187 | Its saturation point is too low |
| FC-SE2918-100M-28A buck inductor pair | [C3037600](https://jlcpcb.com/partdetail/C3037600) | Extended | 2,504 | Parallel current sharing and new layout need qualification |
| TPS48111LQDGXRQ1 high-side driver | [C17558994](https://jlcpcb.com/partdetail/C17558994) | Extended | 7,371 | Needs independent overvoltage and reverse-current circuitry |

The LM5146-Q1 senses a more negative voltage as current increases. Its −8 mV comparator endpoint permits the highest valley current. The +3.5 mV endpoint gives the lowest current limit. The initial resistor tolerance and drift through 100 °C give a combined 0.2875% allowance for the 402 Ω resistor. Including the buck feedback corners gives an allowable nominal range of 399.3–405.6 Ω for the 20 A and 45.9 A limits. The selected E96 value gives 20.12 A minimum average at 30 V and a 45.64 A peak in the 80 V model. Hot inductor saturation still requires a hardware check. [LM5146-Q1 datasheet, table 7.5](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [Coilcraft saturation data](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf)

The 6.8 µH MTP2915 has 2.0 mΩ maximum DCR and gives 11.46 A peak-to-peak ripple at 42 V and 110 kHz. Its 40 A saturation point marks a typical 20% inductance loss at 25 °C. At the 80 V corner the available volt-seconds reach that point before the switching pulse ends. In a loss screening calculation that holds the present board geometry and AC-loss allowance, the lower DCR saves 0.41 W at the 46.63 V brake-shed edge and gives a 98.15 °C high-side MOSFET junction. [COILMX datasheet](https://atta.szlcsc.com/upload/public/pdf/source/20201014/C881735_9FDE704A2C2C145CF09C087CB495C843.pdf#page=3)

Two 10 µH FC-SE2918 inductors in parallel would give 5.0 µH, at most 1.30 mΩ combined DCR and 15.58 A peak-to-peak ripple at 42 V. Each datasheet lists a typical 32.1 A saturation point at 30% inductance loss. With equal valley currents, the 80 V pulse gives 31.24 A per winding. The same lower-inductance bound requires each winding to stay below 53.2% of total valley current. The ±20% inductance tolerance alone permits a 60/40 split of the initial ripple, and the datasheet gives no DCR lower limit for bounding DC sharing. With unchanged geometry and the original total AC-loss allowance, the pair saves 0.58 W at the brake-shed edge and gives a 98.92 °C high-side MOSFET junction. Both windings and their copper need a new layout and a hot current-sharing check before release. [Fangcheng datasheet](https://www.fangcheng-one.com/products/122.html), [Loss screen](../../tools/out/pdn2/stock-work/inductor-screen.json)

The TPS48111-Q1 provides 100 V absolute maximum on the power pins and drives opposing N-channel MOSFETs. The stocked 48111 variant requires an external raw-rail overvoltage detector and an on-state reverse-current detector. A replacement must also keep the 22–45 ms valid-rail recovery delay, the 2.15 A main-rail charging limit, and enable the existing 24/25 V battery UVLO to shut off the pair. The 70 V absolute maximum of the stocked LM74930-Q1 falls below the specified surge rating. The LTC4368-2 still provides the fitted protection and startup timing. [TPS4811-Q1 datasheet](https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf), [LM74930-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm74930-q1.pdf)

The fitted board passes `verify.py`. The revised schematic matches the board, with zero electrical-rule errors and 480 generated-symbol and endpoint warnings. KiCad reports zero DRC errors, zero unconnected items and zero parity differences under the byte-identical project and rule files. The 20 A copper check connects all 29 modeled paths with zero via overloads and a 10.84 °C copper-only rise. The bay thermal cases pass at 40 °C inlet air. The clock and winding-temperature corners give a maximum power MOSFET junction of 98.82 °C, rounded to 98.8 °C. [Verification](../../tools/out/pdn2/verify.log), [DRC](../../tools/out/pdn2/routing-drc.json), [Copper](../../tools/out/pdn2/copper.json), [Thermal qualification](../../tools/out/pdn2/stock-work/final/qualification.json)

The [D85 archive](superseded/d85-before-bay/report-noiso.md#assembly-stock) records the historical startup parts and checks. The bay revision stock table and thermal checks apply to the current board.

## First-pulse fault current and swaps

Two tool packs provide 30–42 V in use. D1a requires the board to accept 58.8 V. The computer board sheds USB-C by 46.63 V, and the buck stays connected to the auxiliary fuse. The motor-core chopper and its 60.18–61.85 V backup cutoff act on the motor rail. The link takes its feed upstream of the motor disconnect. In the motor-core short model, the auxiliary feed peaks at 64.40 V for the 58.8 V case. The 100 V component requirement remains. The model uses the core feed node as the buck input because the link's installed impedance is unmeasured. [Motor-core simulation](../../pdn/sim.py), [Switching-pulse calculation](../../tools/out/pdn2/swaps/input_pulse.json)

At 102.71 kHz, the 58.8 V regulated pulse uses 94.05 µV·s at the high feedback corner. Adding the highest positive voltage integral over the 2.02 µs pulse gives 105.36 µV·s. The 30 V corner has a 3.95 µs pulse and sets the coincident-surge bound at 112.05 µV·s. The calculation holds the pre-event pulse width and assumes the buck may already be in current limit when the motor fault occurs.

The shunt tolerance, hot current-set resistor tolerance, comparator offset and source-current limits give a 26.57 A maximum valley. C881788's 40 A figure is a typical 20% inductance loss at 25 °C. Applying its ±20% inductance tolerance and that 20% drop gives a 4.35 µH differential-inductance floor up to the stated point for screening. The available flux from the maximum valley to 40 A is 58.44 µV·s. At 58.8 V the pulse reaches that budget in 1.25 µs. The published curve and table give no guaranteed hot inductance beyond the point. The LM5146 waits up to 1.25 ms to enter hiccup at the low clock corner with 128 consecutive limiting cycles. Its proprietary duty clamp has no first-pulse upper specification. Hiccup cannot establish a peak-current bound within a single pulse. [COILMX data](https://atta.szlcsc.com/upload/public/pdf/source/20201014/C881735_9FDE704A2C2C145CF09C087CB495C843.pdf#page=3), [LM5146-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf)

C881788 gives 11.46 A peak-to-peak ripple at 42 V and 110 kHz using nominal inductance. Its 2.0 mΩ maximum DCR saves an estimated 0.41 W and gives a 98.15 °C high-side junction in the prior thermal screen at the brake-shed edge. Those estimates hold AC winding loss and copper geometry constant. The 112.05 µV·s fault screen also exceeds the fitted coil's 101.68 µV·s conservative allowance to 45.9 A when the faults coincide. The board's original 45.64 A figure applies to a regulated-width pulse at a steady 80 V. Two C3037600 coils in parallel still need a guaranteed current-sharing bound. A separate check establishes rated-load temperatures. [Thermal screen](../../tools/out/pdn2/stock-work/inductor-screen.json), [Fangcheng data](https://www.fangcheng-one.com/products/122.html)

| Part | LCSC | Catalog | JLCPCB stock | State |
| --- | --- | --- | ---: | --- |
| TPS48111LQDGXRQ1 | [C17558994](https://jlcpcb.com/partdetail/C17558994) | Extended | 7,371 | Staged |
| LM393DR2G, two dual comparators | [C7955](https://jlcpcb.com/partdetail/C7955) | Basic | 226,097 | Staged |
| INA190A3IDCKR, reverse sensing | [C2058578](https://jlcpcb.com/partdetail/C2058578) | Extended | 10,967 | Staged |
| MTP2915-6R8MC | [C881788](https://jlcpcb.com/partdetail/C881788) | Extended | 1,187 | Fault current unqualified |
| FC-SE2918-100M-28A | [C3037600](https://jlcpcb.com/partdetail/C3037600) | Extended | 2,504 | Parallel current sharing unqualified |

The TPS48111 candidate adds 24 fitted positions, including two Basic comparator packages. An additional current-sense amplifier reads the fitted 1 mΩ shunt with reversed inputs. A second comparator prevents reconnection into an energized protected rail. The four open-collector outputs can pull INP low directly. The nominal ramp is 0.749 V/ms, with a 2.56 V/ms upper charging slope and 2.15 A into 840.4 µF. Static corners give raw overvoltage at 12.41–13.39 V and reverse trip at 2.45–3.00 A. The battery UVLO remains 24.0/25.0 V nominal in the fitted circuit. The first cold start has a 167 ms nominal charge-pump delay from the 2.2 µF bootstrap capacitor, its 7.6 V wakeup threshold and 100 µA pump current. The original LTC4368 releases after 22–45 ms of a valid raw rail. The gate ramp calculation leaves this timing difference open. Release also needs closed routing and fault-response and comparator temperature checks. The fitted circuit retains the LTC4368-2. [Candidate schematic](../../tools/out/pdn2/swaps/cad/pdn2-schematic.pdf), [Candidate corner calculations](../../tools/out/pdn2/swaps/circuit-corners.json), [TPS48111 datasheet](https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf)

A capacitor timing screen gives a 0.740 V/ms nominal ramp and 1.12 A maximum charging current. It uses Basic 1 MΩ and 47 kΩ series resistors, a 10 nF C0G slew capacitor and 422 nF of C0G bootstrap capacitance. The cold-start calculation gives 22.2–45.0 ms using the TPS48111 pump-current bounds characterized with 48 V at VS. The pump current at the board's 12 V VS input and the warm-rearm delay remain unverified. [Timing screen](../../tools/out/pdn2/swaps/timing_screen.json), [Capacitor stock](../../tools/out/pdn2/swaps/catalog/startup-capacitors.json)

The fitted board passed verify and KiCad DRC with 0 errors, 0 unconnected items and 0 schematic-parity differences. The 20 A copper check passed all 29 paths with zero via overloads and a 10.84 °C rise. The thermal rerun retained the 98.82 °C maximum. The staged controller schematic matched its contract and reported zero ERC errors with 528 warnings. Its best saved layout has 14 unconnected items. The 20 A post check shows three open USB-C power paths. The provisional thermal solution puts the warmer LM393 land at 69.24 °C at the brake-shed edge, before comparator self-heating and copper repairs. The LM393 is specified through 70 °C. The candidate needs a new thermal solve after all power paths are connected. [Fitted board DRC](../../tools/out/pdn2/swaps/baseline-final/drc.json), [20 A copper result](../../tools/out/pdn2/swaps/baseline-final/post.json), [Fitted board temperature bounds](../../tools/out/pdn2/swaps/baseline-final/qualification.json), [Candidate DRC](../../tools/out/pdn2/swaps/cad/routing-drc.json), [Candidate power check](../../tools/out/pdn2/swaps/candidate-best-thermal/copper.json), [Candidate temperature screen](../../tools/out/pdn2/swaps/candidate-best-thermal/thermal.json), [Candidate stock by reference](../../tools/out/pdn2/swaps/candidate-stock.csv)

## Neon review fixes

The 45 W single-port offer is preserved, including the 20 V, 2.26 A fixed profile. The fitted revision adds the USB-C heat path, hardware temperature shed, quiet I²C routing and J_LINK markings. All surface-mount assembly is on the front, and the telemetry expander reads the protection fault. Operation requires the controlled motor-core feed in the layout notes. [Review](../reviews/review-pdn2-neon.md), [USB-C profiles](../../pdn2/usb_settings.csv)

| Finding | Verification and disposition |
|---|---|
| 1. Input capacitor ripple | The fitted 0.44 Ω and 220 µF series branch damps 15 input ceramics. A 2.0 V/ms ramp gives 0.612 A total peak current. The reservoir carries at most 2.64 A RMS in the steady load cases, against 3.5 A rated. The motor-core feed requires 0.50–2.30 µH total series inductance. [Ramp and ripple envelope](../../tools/out/pdn2/ramped/check_ramp.json) |
| 2. USB-C temperature | The wider dielectric contact and quiet-net via arrays are fitted. On the previous assembly revision at 40 °C inlet, the warmer port reached 103.7 °C at 15 V and 3 A and 117.0 °C at 20 V and 2.25 A with input ripple heating. The configured 20 V and 2.26 A endpoint reached 117.2 °C. Each hardware temperature channel sheds at 95.1 °C nominal and resets at 91.3 °C. Measure the thermistor-to-junction response on the installed plate. [Converter data](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MPQ4242BGVE-AEC1/#page=13), [Fitted loss model](../../tools/out/pdn2/neon/finish/front-final-checks/usb-45w.json), [Hardware verification](../../tools/out/pdn2/verify.log) |
| 3. Bottom assembly | All eight underside parts moved to the component face, and all seven reported connections are closed. The shared 4 A fan feed uses an inner-layer bridge. The protected-rail check gives 2.05 A maximum via current against a 3 A limit. KiCad reports zero errors, unconnected items and schematic-parity differences. [Fitted board DRC](../../tools/out/pdn2/neon/finish/front-final-checks/drc.json), [Protected-rail check](../../tools/out/pdn2/neon/finish/front-reinforced/rail.json) |
| 4. Kelvin sensing | The LM5146 ILIM and PGND routes pick up the inner corners of the 5 mΩ current shunt. LTC4368 SENSE has its own inner-corner pickup. With separate pickup copper, the modeled 30 V minimum average current limit is 20.22 A. [Board verification](../../tools/out/pdn2/verify.log), [LM5146 datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) |
| 5. Switching and return paths | The positive pad of C_BUCK_HOT now has a 2.15 mm, 1.75 mm-wide connection to the high-side drain. A third ground stitch connects the bypass return to the planes. The gate and protected-rail routes use In3 and In2. In1 and In4 each retain a connected ground fill under the switch node, with no signal traces crossing its projection. [Routing rules and checks](../../tools/out/pdn2/routing-drc.json), [LM5146 layout guide](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) |
| 6. Cold compensation | Three raw-bank polymers and revised Type III compensation give modeled phase margins of at least 56.30° open and 52.06° closed at −20 °C and 85 °C. The cold calculation allows five times the liquid capacitor's room ESR estimate. [Design margins](#inductor-and-cold-loop-margins) |
| 7. Fault visibility and thermal reset | The LTC4368 open-drain FAULT output goes to expander P3 and has a 10 kΩ pull-up to 3.3 V. Configure P3 as an input. The LM2903B retains the brake threshold bounds. D10 and Round 1 A4 specify the motor-board heatsink trip. The computer thermostat's precision divider gives an 88.83–97.68 °C whole-output trip with the existing reset behavior. [Board verification](../../tools/out/pdn2/verify.log), [LTC4368 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf), [LM2903B datasheet](https://www.ti.com/lit/ds/symlink/lm2903b.pdf), [A4](../../ROUND1.md) |
| 8. Sourcing and assembly | MPQ4242B C43393306 remains at 100 in the recorded JLCPCB inventory. Its D87 exception needs recording in the shared decision file. The last catalog check found no equivalent Basic drop-in with the same footprint, ratings and tolerances. [Assembly stock](../../tools/out/pdn2/neon/catalog/review-stock.json), [D87](../../DECISIONS.md) |
| 9. Bias and series-switch loss | The 6.8 kΩ trim gives at least 1.15 V LP2951 headroom at 20 A and 8.29 V at LM5146 VCC. The protected-rail supply saves about 0.40 W at 42 V relative to internal bias. The 220 mΩ high-side gate resistor offsets the extra switching loss from reduced gate voltage. [Bias check](../../tools/out/pdn2/verify.log), [LP2951 data](https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf) |
| 10. Link polarity | D102 replaced the Mini-Fit link: the XT30(2+2) body is keyed and its contacts are fixed by the part (pin 1 VBAT_AUX, pin 2 GND), so the silkscreen now reads "LINK PWR  20 A" beside J_LINK_PWR and "LINK SIG" beside J_LINK_SIG. [Routed board](../../tools/out/pdn2/pdn2.kicad_pcb) |

The fitted input bank has fifteen 2.2 µF, 100 V X7R ceramics. The minimum reservoir capacitance is 176 µF, against 41.75 µF maximum ceramic capacitance. Two 220 mΩ resistors give 0.44 Ω in series with the reservoir. The characteristic impedance at 58.8 V and the upper 2.30 µH source inductance is 0.42 Ω at the nominal biased ceramic capacitance. Each resistor is rated 3 W at 70 °C, with linear derating to zero at 170 °C. [Murata DC-bias data](https://datasheets.b-cdn.net/files/GRM32ER72A225KA35L-Murata-datasheet-140709649.pdf#page=3), [Resistor data](https://datasheet.lcsc.com/datasheet/pdf/45d2d00ee6c46d6730fc86e8fc09edd1.pdf?productCode=C2924540)

The 253 µF nominal input reaches 306 µF at the high tolerance corner. At 2.0 V/ms, the calculated peak inrush is 0.612 A and the input reaches 58.82 V from a 58.8 V source. The reservoir carries up to 0.528 A during the ramp. The motor core holds AUX_EN low until 1 ms after the rail settles. [Motor-core feed requirements](NOTES.md#motor-core-feed-requirements), [Ramp calculation](../../tools/out/pdn2/ramped/check_ramp.json)

The lowest biased ceramic capacitance is 10.1 µF. At the 0.50 µH minimum feed inductance, the undamped link resonance is at most 71 kHz, below the buck's 102.7 kHz minimum clock. The ripple calculation bounds current division at each harmonic over the specified inductance range. The worst screened source impedance is 0.46 Ω, below the 3.46 Ω incremental magnitude of a 260 W constant-power input at 30 V. The D102 link cable has one 16 AWG feed and one 16 AWG return wire (XT30(2+2) pins 1 and 2); its loop resistance, 26.4 mΩ per metre plus the plugs and fuse, stays inside the 8–77 mΩ range screened here for cables up to about 2.5 m. A short cable alone need not meet the minimum inductance. [Cable definition](../../pdn/placement_notes.md), [Impedance calculation](../../pdn2/ramped_input.py)

| Input and output load | Reservoir RMS | Ceramic bank RMS | Link AC RMS |
|---|---:|---:|---:|
| 30 V, 20 A | 2.32 A | 12.83 A | 3.27 A |
| 42 V, 20 A | 2.53 A | 12.09 A | 3.53 A |
| 46.63 V, 18.17 A | 2.42 A | 10.80 A | 3.36 A |
| 58.8 V, 16.63 A | 2.64 A | 9.48 A | 3.63 A |

The vendor 12 V efficiency curves give about 97% at 15 V and 3 A and 96% at 20 V and 2.25 A. The corresponding measured converter losses on the reference board are about 1.39 and 1.88 W. These are typical 25 °C curve readings. The model corrects switch conduction for junction temperature and uses 11.6 V after the branch eFuse and copper drop. It subtracts winding, sense resistor and stage copper loss from the estimated hot stage loss and puts those losses at their actual locations.

The 20 V fixed profile puts about 0.17 W in the winding, 0.05 W in the sense resistor and 0.09 W in copper. Treating the inductor’s published small-signal Q as constant gives about 0.31 W of additional AC loss at 420 kHz. The junction check also assigns that uncertain AC loss to the package. This gives 1.91 W in the package at 20 V and 2.25 A and 1.33 W at 15 V and 3 A. The previous model included 6.76 W in its original input reservoir. The real bay model uses 1.9 K/W to the 40 °C inlet air. [Inductor data](https://www.bourns.com/docs/Product-Datasheets/SRP1265A.pdf), [Fitted loss model](../../tools/out/pdn2/neon/finish/front-final-checks/usb-45w.json)

| Load case | Bay plate | Board surface | Hottest MOSFET junction | Inductor winding |
|---|---:|---:|---:|---:|
| Orange Pi | 53.01 °C | 70.19 °C | 68.22 °C | 75.64 °C |
| Jetson | 58.07 °C | 77.41 °C | 80.73 °C | 88.59 °C |
| 30 V and 20 A before shed | 70.56 °C | 108.75 °C | 112.55 °C | 123.44 °C |
| 42 V and 20 A before shed | 71.74 °C | 116.70 °C | 113.47 °C | 124.94 °C |
| 42 V current-shed edge | 65.81 °C | 103.49 °C | 102.31 °C | 112.32 °C |
| 46.63 V brake-shed edge | 66.54 °C | 107.88 °C | 104.57 °C | 113.15 °C |
| 42 V with USB-C off | 61.14 °C | 93.25 °C | 93.54 °C | 102.51 °C |
| 58.8 V with USB-C off | 64.35 °C | 112.93 °C | 104.80 °C | 106.09 °C |

The 20 A copper solve passes all 29 paths with zero via overloads. Copper alone rises 12.67 °C against a 20 °C limit. At 42 V and 20 A, the thermal model gives 116.70 °C at the board surface and 113.47 °C at the hottest MOSFET junction. The limits are 130 °C for Tg155 laminate and 125 °C for the MOSFETs. The inductor winding has 0.06 °C of modeled margin to its 125 °C limit. Confirm winding temperature on the installed bay plate. [Copper results](../../tools/out/pdn2/copper.json), [Mounted thermal model](../../tools/out/pdn2/thermal.json), [Inductor rating](https://www.coilcraft.com/en-us/products/power/shielded-inductors/high-current-flat-wire/ser/ser29xx/ser2918h-682/)

The 58.8 V case at full output lasts only until brake shedding. The adiabatic drain-land calculation gives a 17.14 ms thermal delay budget from the brake-shed edge. The converter operates continuously at the specified post-shed load in the model. Measure the actual cutoff delay, thermistor tracking and winding temperature on hardware. [Braking bound](../../tools/out/pdn2/thermal.json)

| Fitted, staged or flagged part | LCSC | JLCPCB class | JLCPCB stock on 2026-12-05 |
|---|---|---|---:|
| 100 V 2.2 µF ceramic bank | [C86054](https://jlcpcb.com/partdetail/C86054) | Extended | 26,327 |
| 100 V 220 µF polymer | [C54915544](https://jlcpcb.com/partdetail/C54915544) | Extended | 2,081 |
| 220 mΩ damping resistors | [C2903478](https://jlcpcb.com/partdetail/C2903478) | Extended | 9,495 |
| USB-C 10 kΩ thermistor | [C77131](https://jlcpcb.com/partdetail/C77131) | Extended | 297,584 |
| USB-C and brake comparators | [C2869804](https://jlcpcb.com/partdetail/C2869804) | Extended | 191,121 |
| USB-C wired-OR diode | [C2826572](https://jlcpcb.com/partdetail/C2826572) | Extended | 3,143 |
| Comparator bypass capacitor | [C14663](https://jlcpcb.com/partdetail/C14663) | Basic | 33,698,184 |
| Comparator threshold top resistor | [C23254](https://jlcpcb.com/partdetail/C23254) | Basic | 795,340 |
| Comparator 100 kΩ resistors | [C25803](https://jlcpcb.com/partdetail/C25803) | Basic | 15,431,072 |
| Shutdown 33 kΩ resistor | [C4216](https://jlcpcb.com/partdetail/C4216) | Basic | 2,320,007 |
| Comparator and FAULT 10 kΩ pull-ups | [C25804](https://jlcpcb.com/partdetail/C25804) | Basic | 49,991,023 |
| Fitted USB-C converter | [C43393306](https://jlcpcb.com/partdetail/C43393306) | Extended | 100 |
| Fitted output protection | [C688402](https://jlcpcb.com/partdetail/C688402) | Extended | 60 |
| Fitted buck inductor | [C3911802](https://jlcpcb.com/partdetail/C3911802) | Extended | 20 |
| Screened 7.5 kΩ bias resistor | [C23234](https://jlcpcb.com/partdetail/C23234) | Basic | 593,346 |

The reservoir and ceramic bank require Extended parts to meet voltage, bias and ripple. The damping resistors require the 3 W rating. The sensor circuit uses the stocked LM2903B and BAT54A part types already on the board. [Exact part inventory](../../tools/out/pdn2/neon/catalog/review-stock.json)

The fitted board passes `verify.py` with 34 open validation items. KiCad DRC finds zero errors, zero unconnected items and zero schematic parity differences. The schematic export matches the board contract. The project and rule files match the preserved originals byte for byte. [Verification](../../tools/out/pdn2/ramped/combined/checks/installed-verify.log), [DRC](../../tools/out/pdn2/ramped/combined/checks/installed-drc.json), [Schematic](../../tools/out/pdn2/pdn2-schematic.pdf)

## Last review items

The fitted input reservoir is C54915544, Extended, with 2,081 units at JLCPCB. Its data give 30 mΩ at 100 kHz. The four C_RAW capacitors are C443153, Extended, with 25,944 units. The YMIN LKM data give a 3:1 maximum ratio of impedance at −40 °C to impedance at 20 °C, measured at 120 Hz for 100 V. That ratio bounds neither ESR at −20 °C nor its frequency dependence near crossover. The source-impedance calculation allows any reservoir ESR and gives at most 0.452 Ω over the 10 Hz–11 kHz modeled band, against 3.46 Ω incremental input impedance at 30 V and 260 W. With the motor-core switch open, the buck is disabled. [Cold analysis](../../tools/out/pdn2/last-review/cold_stability.json)

| Raw-capacitor ESR sensitivity | LTC4368 open | LTC4368 closed |
|---|---:|---:|
| 47 mΩ per capacitor | 41.66° | 40.96° |
| 141 mΩ per capacitor | 24.86° | 36.42° |
| 188 mΩ per capacitor | 6.93° among crossings in band, 28 outside the band | 29.63° |

These are model sensitivities. The release test is cold-soaked impedance and loop injection at −20 °C, with the output switch held open and then closed. Check startup and the raw-rail ripple against the OV trip in both states.

The 42 V, 20 A case gives 116.65 °C board surface, 113.41 °C hottest MOSFET junction and 124.91 °C winding. The 20 A copper solve gives 12.61 K maximum rise and zero overloaded vias. The winding remains a bench item. No single low-cost change had evidence for a 10 K reduction. Measure its resistance rise at 42 V and 20 A with 40 °C inlet air and the specified plate and airflow. [Mounted solve](../../tools/out/pdn2/thermal.json), [Copper acceptance](../../tools/out/pdn2/copper.json)

At the 110 kHz nominal clock, 149 nC of gate charge each cycle plus 2.3 mA controller bias gives 18.69 mA. Moving that current from 42 V to 12 V saves 0.56 W before the LP2951 bias and divider allowance of 0.16 W. The 0.40 W calculation holds gate charge constant. The revised switching-energy calculation uses the inductor valley current at turn-on and peak current at turn-off. At 42 V and 20 A it changes the modeled high-side switching loss by about 0.01 W relative to the previous gate setting, using the same calculation for both. Check the faster turn-off edge on the installed layout. [LM5146 switching-loss equations](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [LP2951 data](https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf)

| Fitted change | LCSC | JLC catalog | JLC stock |
|---|---|---|---:|
| LP2951 top resistor, 6.8 kΩ | C23212 | Basic | 1,198,590 |
| High-side gate resistor, 220 mΩ | C247020 | Extended | 3,700 |

The Basic catalog has no 220 mΩ drop-in for the 0603 gate resistor. [6.8 kΩ listing](https://jlcpcb.com/partdetail/0603WAF6801T5E/C23212), [220 mΩ listing](https://jlcpcb.com/partdetail/244228-0603WAJ022KT5E/C247020)

## 100 V polymer qualification

Four PA100V220M12X17 parts fit the existing 12.5 mm bodies and 5 mm lead pitch. C54915544 is Extended with 2,081 units in JLCPCB stock. Its datasheet gives 30 mΩ at 100 kHz. The four parts give 704 µF at −20% tolerance. The maximum D85 charging current falls from 3.73 A to 2.49 A, below the 20 A limit. [Part listing](https://jlcpcb.com/partdetail/C54915544), [D85 calculation](../../tools/out/pdn2/cold-polymer/qualification.json)

The D81 high-side short screen gives 17.23 V at 80 V input and 16.40 V at 58.8 V input. The fitted 1,056 µF minimum gives 16.33 V and 15.71 V respectively. These estimates use the 13.38 V upper trip, the D85 10.46 µs discharge estimate and the existing fixed-inductance fault approximation. The calculation ignores ESR and ringing and gives no credit for downstream capacitance. Keeping the 80 V screening case below the logic TPS56C215's 17 V recommended input maximum requires at least 771 µF in this model. The 220 µF part does not meet that screen. [Fault calculation](../../tools/out/pdn2/cold-polymer/qualification.py), [TPS56C215 datasheet](https://www.ti.com/lit/ds/symlink/tps56c215.pdf)

The 330 µF Econd C56131625 fits the 12.5 mm by 5 mm footprint. It is Extended and only 841 units were in JLCPCB stock. The 100 V polymer catalog screen yielded no fitting part that could populate all four positions and meet both limits. The mixed bank below supersedes the all-liquid assembly. [Econd dimensions](https://www.lcsc.com/product-detail/C56131625.html), [JLCPCB stock snapshot](../../tools/out/pdn2/cold-polymer/catalog.json)

## Inductor and cold-loop margins

C_RAW_2 through C_RAW_4 use the same 100 V, 220 µF polymer as the input reservoir. C_RAW_1 retains its 100 V, 330 µF liquid capacitor. The existing 12.5 mm, 5 mm pitch footprints fit both bodies. The 990 µF nominal bank gives 792 µF at −20% initial tolerance, against the D81 minimum of 771 µF. The fixed-inductance screen with the 13.38 V upper trip and 10.46 µs gate discharge gives 16.94 V at 80 V and 16.18 V at 58.8 V. This initial capacitance margin allows 2.65% further loss at the worst initial corner. The published polymer endurance allowance alone can consume that margin. Verify bank capacitance over service life and the shorted-high-side rail peak on hardware, including ESR and ringing. [Polymer data](https://atta.szlcsc.com/upload/public/pdf/source/20251215/8794AA5B1C0987C98AD029BCC5835787.pdf), [D81 fault calculation](../../tools/out/pdn2/cold-polymer/qualification.py)

The Type III feedback uses a 1.2 kΩ and 220 nF series branch in parallel with 1.2 nF, and a 220 Ω and 8.2 nF feed-forward branch. The zeros at 603 and 688 Hz add phase below the LC resonance. The two C0G capacitors set poles at 111 and 88 kHz near the 103 kHz minimum switching clock. The averaged model includes a half-cycle PWM delay, component tolerances and the protected-bank and load impedances with the LTC4368 closed. The liquid ESR estimate is 47 mΩ from its 100 kHz impedance specification, bounded between zero and 235 mΩ at −20 °C and between zero and 47 mΩ at 85 °C. The polymer specifies 30 mΩ at 100 kHz and publishes no ESR-versus-temperature curve. The model allows zero to 45 mΩ per polymer at both temperatures, including its 150% endurance limit. [Loop model](../../pdn2/buck_loop.py), [YMIN data](https://www.lcsc.com/product-detail/Aluminum-Electrolytic-Capacitors-Leaded_Ymin-LKML2502A331MF_C443153.html), [LM5146 loop guide](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf)

| Modeled condition | LTC4368 open | LTC4368 closed |
|---|---:|---:|
| −20 °C with up to 5× liquid ESR | 56.30° | 52.06° |
| 85 °C | 56.30° | 52.06° |
| Liquid branch disconnected | 55.21° | 56.51° |

Each modeled case has a single unity crossing. Opening the upstream motor-core feed disables PWM and leaves no active loop. Measure loop gain and load steps with the output switch open and closed at both temperatures. [Verification log](../../tools/out/pdn2/verify.log)

The 5 mΩ Kelvin shunt and 976 Ω trip resistor give a 20.22 A minimum average trip at 30 V and a 24.10 A maximum valley. The bounds include initial tolerance, drift to 125 °C and the published load-life resistance changes. Integrating the tolerance-adjusted 25 °C inductance through the published knees gives 45.14 A for the 112.05 µV·s coincident first pulse. The 45.9 A knee is typical, so confirm the hot inductance integral from 24.10 A to 45.9 A is at least 112.05 µV·s, equivalent to 5.14 µH average over that interval. Use the assembled winding limit of 115 °C for that check. [Inductor data](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf), [Shunt data](https://atta.szlcsc.com/upload/public/pdf/source/20230410/281FB57F2A31C64FD07DBC5FCC932F0E.pdf), [Trim resistor data](https://datasheet.lcsc.com/datasheet/pdf/46d7760c582640714d605308a25a220a.pdf), [Trip calculation](../../pdn2/verify.py), [Coincident-pulse derivation](#first-pulse-fault-current-and-swaps)

| Circuit part | LCSC | JLCPCB class | Observed stock |
|---|---|---|---:|
| C_RAW_2–4, 220 µF 100 V polymer | [C54915544](https://jlcpcb.com/partdetail/jieerrui-PA100V220M12X17/C54915544) | Extended | 2,081 |
| C_RAW_1, retained 330 µF 100 V | [C443153](https://jlcpcb.com/partdetail/C443153) | Extended | 25,944 |
| R_BUCK_COMP, 1.2 kΩ | [C22765](https://jlcpcb.com/partdetail/C22765) | Basic | 1,698,187 |
| C_BUCK_COMP_Z, 220 nF X7R | [C21120](https://jlcpcb.com/partdetail/21832-CL10B224KA8NNNC/C21120) | Basic | 847,284 |
| C_BUCK_COMP_P, 1.2 nF C0G | [C97876](https://jlcpcb.com/partdetail/C97876) | Extended | 7,823 |
| R_BUCK_FF, 220 Ω 0603 | [C22962](https://jlcpcb.com/partdetail/C22962) | Basic | 3,602,855 |
| C_BUCK_FF, 8.2 nF C0G | [C162249](https://jlcpcb.com/partdetail/C162249) | Extended | 36,715 |
| R_BUCK_CS, 5 mΩ 3 W | [C5375461](https://jlcpcb.com/partdetail/Milliohm-HoYLR2512_3W_5mR_1/C5375461) | Extended | 48,448 |
| R_BUCK_ILIM, 976 Ω 0.1% 25 ppm/K | [C861607](https://jlcpcb.com/partdetail/YAGEO-RT0603BRD07976RL/C861607) | Extended | 3,658 |
| R_STOP_REF, 33 kΩ 0.1% 25 ppm/K | [C2828650](https://jlcpcb.com/partdetail/VikingTech-AR03BTCX3302/C2828650) | Extended | 17,134 |
| R_STOP_GND, 120 kΩ 0.1% 25 ppm/K | [C473256](https://jlcpcb.com/partdetail/PANASONIC-ERA3AEB124V/C473256) | Extended | 1,305 |
| L_BUCK, retained SER2918H-682KL | [C3911802](https://jlcpcb.com/partdetail/Coilcraft-SER2918H682KL/C3911802) | Extended | 20 |

The stock figures are from the JLCPCB catalog on 2026-12-05. The low-stock inductor retains its D87 exception. C881788 reaches its 40 A saturation knee before the 112.05 µV·s pulse ends. The tighter valley limit lets the fitted inductor meet the room-temperature screen. The Extended feedback and sense parts preserve the required dielectric stability, thermal rating or sense accuracy in the existing footprints. [Catalog snapshot](../../tools/out/pdn2/design-margin/jlc-stock.json), [D87](../../DECISIONS.md), [Inductor comparison](#first-pulse-fault-current-and-swaps)

For POWER-SEQUENCE.md turn-on step 2, change the last sentence to “Up to 2.80 A charges the raw capacitors.” The 8.0 ms nominal and 4.95–12.25 ms calculated ramp and the downstream slew figures still apply. [Startup checks](../../tools/out/pdn2/verify.log)

### Mounted thermal results

The insulated winding strap to H_THERM_3 needs at most 35 K/W from the winding to the plate. The model uses the existing 6061 floor path of 1.9 K/W to the 40 °C inlet and 1.68 L/s duct flow. At 42 V and 20 A, the 2.29 W inductor loss includes 1.64 W of copper loss at the 125 °C DCR bound and a 0.65 W AC-loss allowance. The strap carries 0.94 W. The modeled winding falls from 124.91 °C to 106.65 °C and has 18.35 K margin to its 125 °C rating. The 5 mΩ shunt dissipates 1.47 W and its land is 92.70 °C. [Mounting specification](NOTES.md#floor-plate-interface), [Mounted solve](../../tools/out/pdn2/thermal.json)

| Load case | Plate | Board surface | Hottest MOSFET | Winding | Inductor loss |
|---|---:|---:|---:|---:|---:|
| Orange Pi, 42 V, 8.6 A | 53.70 °C | 70.92 °C | 68.44 °C | 67.92 °C | 0.99 W |
| Jetson, 42 V, 12.6 A | 59.09 °C | 78.19 °C | 81.44 °C | 78.15 °C | 1.33 W |
| 30 V, 20 A before shed | 72.10 °C | 110.33 °C | 114.26 °C | 104.82 °C | 2.27 W |
| 42 V, 20 A before shed | 73.63 °C | 118.65 °C | 115.46 °C | 106.65 °C | 2.29 W |
| 42 V current-shed edge, 18.17 A | 67.45 °C | 105.16 °C | 103.94 °C | 96.34 °C | 2.01 W |
| 46.63 V brake-shed edge, 18.17 A | 68.25 °C | 109.62 °C | 106.20 °C | 97.23 °C | 2.01 W |
| 42 V after shed, 16.63 A | 62.58 °C | 94.70 °C | 94.89 °C | 88.30 °C | 1.80 W |
| 58.8 V after shed, 16.63 A | 65.97 °C | 114.54 °C | 105.94 °C | 91.99 °C | 1.81 W |

The brake-shed edge puts the buck thermistor at 88.08 °C. Tighter 33 kΩ and 120 kΩ divider resistors raise the earliest whole-output trip to 88.83 °C and lower its latest trip to 97.68 °C. The nominal setpoint and the 75.38–83.67 °C USB-C shed window still apply. The maximum Miller-charge solve gives 118.05 °C at the warmer USB-C stage across the listed load allocations. The 58.8 V step before braking sheds USB-C has a 15.05 ms thermal timing allowance. Measure cutoff timing, thermistor tracking and winding temperature in the installed bay. [Thermostat and transient checks](../../tools/out/pdn2/thermal.json)

The 20 A copper solve passes 29 paths with zero overloaded vias and a 12.61 K copper-only rise. The thermostat acceptance was recomputed after the two same-value resistor substitutions. Only the two fabrication labels change in the PCB file, and the modeled heat and current cases match exactly. The fitted schematic exports cleanly. KiCad reports zero errors, zero unconnected items and zero parity differences under the original rules, with 36 warnings. [Copper](../../tools/out/pdn2/copper.json), [Thermostat recheck](../../tools/out/pdn2/design-margin/check_precision_otp.py), [Schematic export](../../tools/out/pdn2/pdn2-schematic.pdf), [Installed DRC](../../tools/out/pdn2/design-margin/release/installed-drc.json)

Cold-soak the fitted assembly at −20 °C. Start at 30 V and 42 V using the specified input ramp. Capture BUCK_RAW and the protected 12 V rail through startup. Hold the LTC4368 open with the buck enabled and step a dummy load on BUCK_RAW. Close the disconnect and repeat on the protected rail up to 20 A with USB-C shed. Check for ringing, overvoltage trips and restarts. Measure loop gain in both switch states at −20 °C and 85 °C. The acceptance criterion is at least 45° phase margin in each case. With the upstream battery switch open, verify the buck is disabled.

KiCad DRC gives 0 errors, 0 opens and 0 schematic-parity issues. The verifier passes. The saved 20 A copper and mounted thermal checks match the fitted board hash and pass. [DRC](../../tools/out/pdn2/cold-polymer/routing-drc.json), [Verifier](../../tools/out/pdn2/cold-polymer/verify.log), [Power checks](../../tools/out/pdn2/cold-polymer/power-check.json)
