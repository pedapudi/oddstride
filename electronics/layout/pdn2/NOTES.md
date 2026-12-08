# Computer power layout

## Copper weight: 1 oz outer, 0.5 oz inner (2026-12-07)

D6 moves this board from 2/1 oz to 1/0.5 oz to cut the order cost (owner: "continue driving PCB prices down"). `layout/copper_weight.py run pdn2 TAG` rebuilds the load spec from the buck analysis and the outlet loads with D3 margins, solves the copper with `tools/post.py` and runs the mounted plate model (d84_thermal, 1.9 K/W plate to bay air, about ±15 % on rises). Results are in [copper/](copper/): `2-1-*` the board at 2/1 oz, `1-05-*` the same copper at 1/0.5 oz, `1-05-vias-*` the adopted board.

Three 0.4/0.8 mm through vias were added: VBAT_AUX at (27.00, 40.55), the high-side drain beside the existing (26.30, 40.55) and now in the via-in-pad schedule; +12V_SUP at (68.05, 57.00), beside the busiest output via; BUCK_LS_SOURCE at (25.30, 53.05). There is no room beside the +12V_SUP via at (88.45, 20.80). The five +12V_SUP vias still over the 2 A screen carry 2.03–2.31 A; each barrel rises at most 0.21 K above board copper at 86–91 °C, so the screen is not a limit here.

| 12.5 A at 58.8 V | 2/1 oz | 1/0.5 oz | 1/0.5 oz + 3 vias |
|---|---|---|---|
| Copper loss (margin load) | 0.76 W | 1.41 W | 1.38 W |
| High-side junction, 40 °C bay | 104.3 °C | 119.1 °C | 118.1 °C |
| High-side junction, 50.3 °C bay ceiling | 114.6 °C | 129.4 °C | 128.4 °C |
| Board surface, 40 °C bay / ceiling | 98.0 / 108.3 °C | 112.8 / 123.1 °C | 111.8 / 122.1 °C |
| Winding, 40 °C bay | 95.4 °C | 100.4 °C | 100.2 °C |
| Disconnect to logic eFuse | 25.0 mV | 46.8 mV | 45.7 mV |
| Busiest via | 2.82 A | 2.89 A | 2.31 A |

At 40 °C bay air the high-side junction stays under P38's 125 °C. At the 50.3 °C bay ceiling it reaches 128.4 °C, 21.6 K under the device's 150 °C maximum; P38's 125 °C target is ours and is passed only in that corner. The surface stays under 130 °C in every case (125.2 °C at the margin load). The TMP1075 land reads 86.8 °C at the ceiling (84.0 °C at 2/1 oz), which leaves the D84 power-up item failing by 7.8 K instead of 3.4 K; that item is still to be settled by measurement.

### Four-layer estimate (not adopted)

Estimate only; no board change. A copy of the adopted board with In1 and In4 removed (both are ground planes; In1 also carries two BUCK_VCC tracks and one ground track), 1 oz outer / 0.5 oz inner and an assumed 0.105 + 0.105 mm outer dielectric over a 1.05 mm core (JLC's four-layer build not confirmed), solved as above. The copper does not cool the board much: the buck heat leaves through the plate contacts.

| 12.5 A at 58.8 V | Six layers, adopted | Four layers, estimate |
|---|---|---|
| High-side junction, 40 °C / 50.3 °C bay | 118.1 / 128.4 °C | 120.1 / 130.4 °C |
| Board surface, 40 °C / 50.3 °C bay | 111.8 / 122.1 °C | 113.8 / 124.1 °C |
| Disconnect to logic eFuse | 45.7 mV | 47.3 mV |
| Logic and 12V EXT outlet returns | 9.9 / 8.3 mV | 32.2 / 29.4 mV |

Routing would change: the BUCK_VCC tracks leave In1; the buck loop's nearest ground reference becomes In2, which now carries 35 signal tracks and the 1054 mm² BUCK_RAW pour, so those move to In3 or the outer layers or the loop loses its unbroken return; the ground return currents lose two planes (the outlet return drops triple). The 107 vias in pads (13 of them high-side drain vias) keep the filled and capped vias, the $17–18 four-layer option, so the four-layer 1/0.5 oz board (about $33.93, `JLC-PRICES.md`) costs about the same as the six-layer one ($32.00). Six layers stay.

## Re-placed at 100 × 64 mm (2026-12-07)

`replace_150w.py` re-places the board for the 2026-12-07 circuit; the summary, heat figures and parts changes are in `../../pdn2/CHANGES.md` ("Re-placed at 100 × 64 mm"). Stages: `stage1` (parts, outline, the buck core moved as one block with its reviewed copper), `stage2` (power pours, ground fills, keep-outs), `finish` (board finisher), `fix` and `refinish` (hand corrections where the finisher found no path or the 0.6 mm battery spacing), `tidy` (stubs, labels, plate windows), `vias` (12 V via budget), `swap` (Basic-part footprints), `final`, `adopt`. The input board is `ref-before-replace/`; the planner output is `replace-plan.json`. Renders: `renders/replace-150w/`.

Floor plan (y down from the top edge): the link plugs, telemetry GH and the two XT30PW-F outlets along the top edge; the input reservoir and dampers under the link plug; the buck core below the link signals; the MTP2915 in the middle with both terminals on its west face (switch node level with the MOSFETs, raw terminal below), the raw pour running east under its body to the disconnect MOSFET, which shares the buck's plate spreader; the raw bank, protected-rail capacitors and the two eFuses on the right beneath their plugs. The protected rail is the In3 plane over the right half.

The sections below describe earlier layouts. `bay_thermal.py` (the 240 W scenarios) imported the removed brake-threshold function and did not run; it moved to `superseded/before-review-adopt/` on 2026-12-07 with `check_power.py`, which imported it and read a `post.json` format the solver no longer writes; the 2026-12-07 thermal figures come from the plate model used for the item studies (6 layers, 50.3 °C bay ceiling).

## 150 W supply, no fan feeds, no total-current shed (2026-12-06)

`outlets_no_fans.py` edits the adopted board in place, starting from `../../pdn2/superseded/before-140w/pdn2.kicad_pcb`. It removes the fan section, the total-current monitor, R_LOGIC_ILM_B, eight input ceramics (C_BUCK_HF_8 to _15) and one raw polymer (C_RAW_4) with their copper, zones and rule areas. It parks the spare comparator half and sets the new values. Then it lets the board's finisher join the two re-assigned comparator pins and removes the stubs left dangling. No other part moved. DRC with schematic parity: 0 errors, 0 unconnected, 0 parity, 15 warnings (16 before; the fan label overlap went). Each outlet label sits under its own plug: "12V EXT 5.7A" and "12V LOGIC 8.5A"; the link reads "LINK PWR 5.2A". The design and the numbers are in [the change record](../../pdn2/CHANGES.md#150-w-supply-two-outlets-no-fan-feeds-and-no-total-current-shed-2026-12-06).

The deletions free 825 mm² of courtyard area (occupancy 66 % to 57 %), scattered, mostly a 32 × 16 mm band at the top centre and the old input-ceramic column. No full-width strip is free, so the outline cannot shrink without moving parts. A 124 × 68 mm outline would hold the same parts at the old density if these move up into the freed area: both mounting holes and H_THERM_2 on the bottom edge, C_12V_B, C_12V_C, C_RAW_3, the gate-bias regulator group (U_GATE_BIAS, C_GATE_BIAS_OUT, D_GATE_BIAS, R_GATE_BIAS_TOP/BOTTOM) and R_BUCK_CS. The shunt sits in the buck's switching loop, so moving it is the costly part. Proposal only; render `tools/out/pdn2/outlets-work/shrink-proposal.png`.

**Thermal at 150 W (rescaled, not re-solved).** `bay_thermal.py` still holds the 240 W scenarios; its current-trip cases no longer exist, so it does not run against the 150 W sources. Rescaling its 42 V, 20 A result instead: 11.97 W of buck loss gave 118.65 °C board surface and 115.46 °C hottest junction at a 40 °C inlet, about 6.6 and 6.3 K/W above inlet. The board's linear heat paths are unchanged, so the rises scale with loss:

| 12.5 A, 40 °C inlet | Buck loss | Surface | Hottest junction | Inductor loss | Winding, terminals only |
|---|---|---|---|---|---|
| 42 V | 5.67 W | 77 °C | 76 °C | 0.90 W | ≤ 94 °C |
| 58.8 V | 6.50 W | 83 °C | 81 °C | 0.95 W | ≤ 100 °C |

The winding figure takes the land at the hottest surface temperature and adds the inductor loss through the 18 K/W terminal path. The P41 copper strap was sized for 2.2 W at 20 A. At 150 W the winding stays at or below 100 °C without it, against 115 °C (125 °C less the 10 K margin), so the strap is not needed at a 40 °C inlet. At a 55 °C inlet the same estimate gives about 115 °C, at the limit. Keep the strap's anchor hole and decide after a winding-temperature measurement at 58.8 V and 12.5 A. These are scaled estimates, about ±15 % (the old solve's other heat sources are scaled with the buck).

The sections below that give 20 A, 110 kHz, the Coilcraft inductor, fans or the total-current shed describe the 240 W design and are superseded by this section; they stay as the record.

## D102 link and logic XT30 (2026-12-06)

`link_xt30.py pdn2` (and `pdn` for the core) replaces the Mini-Fit link with J_LINK_PWR (XT30(2+2), west edge, face 0.5 mm past the edge) and J_LINK_SIG (GH 5, face 0.6 mm inside the edge, north of it). It also replaces the east-edge XT60PW-F with an XT30PW-F on the same pin row. The script keeps the cut route stubs until the finisher has joined the new pads to them, then removes what is left dangling. It adds a via where a cut inner-layer route used to end on a Mini-Fit pin, and a ground via for any fill island left without one. Results, pinout and cable are in [the change record](../../pdn2/CHANGES.md). Renders: `renders/link/`.

## Power and interfaces

The board fits a 124 × 76 mm outline (146 × 76 before 2026-12-06; see [Outline shrink](#outline-shrink-2026-12-06)). The power stage occupies the former isolated-supply area. The former USB-C port area holds the 12V EXT XT30PW-F outlet (`ext_outlet.py`); the PD ports moved to the usbpd board. IPC-4761 Type VII filled and capped vias are required at every drill that intersects an SMD land under L1.

Place all surface-mount components on the front. The rear copper openings sit against the dielectric thermal pads. Keep the area beneath the spreader free of components. Expander P3 reads the active-low LTC4368 fault indication. A TMP1075 at 0x4A (U_BUCK_TEMP) on the ground pour north of the buck input bank reports board temperature for fan control; its ALERT is open. [Changes](../../pdn2/CHANGES.md#board-temperature-sensor-for-fan-control-2026-12-05)

The board uses one ground plane system. The link returns (D102: J_LINK_PWR pin 2, the power return, and J_LINK_SIG pin 2, the signal ground) lead to the motor-core star connection. The two inner ground planes carry returns across the area previously occupied by the isolation keepout. The logic board grounds pin 1 of its telemetry connector locally. The computer power board leaves pin 1 open. Use a three-conductor telemetry cable and the return through the XT60 harness. Connect battery and logic loads to the board at J_LINK and the protected 12 V outlet respectively.

(240 W design, before 2026-12-06; the 150 W buck runs at 133.3 kHz from 75 kΩ with a 10 µH FC-SE2918-100M and a 649 Ω current-limit resistor.) The LM5146-Q1 drives 100 V MOSFETs at 110 kHz, set by the 90.9 kΩ timing resistor. The Coilcraft SER2918H-682KL supplies 6.8 µH with 2.86 mΩ maximum DCR at room temperature. The 976 Ω current-limit resistor and 5 mΩ Kelvin shunt give a modeled 20.22 A minimum average trip at 30 V and a 45.14 A coincident first-pulse peak using the 25 °C inductance data. Coilcraft gives a typical 45.9 A threshold for 30% inductance loss. Confirm hot saturation and switch-node ringing on the first assembly. An LP2951 derives the external gate-bias rail from the protected 12 V output. The LM5146 starts from its internal regulator. [Controller datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [Inductor datasheet](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf)

The 0.1% feedback divider sets the nominal raw output to 12 V. The 100 nF soft-start capacitor gives an 8 ms nominal ramp and up to 2.80 A raw-bank charging current. The Type III compensation sets the loop response with the LTC4368 open and closed, including the −20 °C and 85 °C ESR cases. Verify loop gain and overshoot on the first assembly. [Design margins](report-noiso.md#inductor-and-cold-loop-margins)

## Overvoltage protection

A separate LTC4368-2 monitors the raw output through the 124 kΩ and 4.99 kΩ divider. At about 12.9 V it discharges the shared gate of the 100 V forward-blocking switch and the protected-side 40 V reverse-blocking switch. Their body diodes oppose each other, so the off switch isolates the raw and protected rails in both directions. A Schottky diode returns raw-rail overshoot to the input bus. The normal current path includes a 1 mΩ series shunt. AUX_EN authorizes the buck and output switch. The motor core must hold it through normal shutdown until the supervisor releases it or the core timeout expires. [Protection controller datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf)

The first-order calculation with an 80 V input, 792 µF raw capacitance at initial minimum tolerance and 10.46 µs to disconnect gives 16.94 V on the protected rail. The model assumes fixed inductance during the fault and omits ESR and ringing. Verify the rail peak and switch safe operating area with a shorted high-side FET. The series switch opens independently of upstream fuse clearing. The 58 V upstream link fuse still limits full-pack fault qualification to its own voltage rating. [Fault screen](report-noiso.md#inductor-and-cold-loop-margins)

## Motor-core feed requirements

Enable VBAT_AUX after both link plugs (J_LINK_PWR and J_LINK_SIG) are fully mated. Ramp the computer input from zero at no more than **2.0 V/ms**. Hold AUX_EN low throughout the ramp and for at least 1 ms after the rail settles. A 42 V ramp takes at least 21 ms and a 58.8 V ramp takes at least 29.4 ms.

The computer board presents 253 µF nominal at zero bias and **306 µF maximum**. The model gives **0.612 A** maximum total charging current and **0.528 A** into the 220 µF reservoir. The total input peaks at 58.82 V for a 58.8 V source. The two 220 mΩ resistors are in series with the reservoir and dissipate at most 0.123 W combined during the ramp. [Ramp calculation](../../tools/out/pdn2/ramped/check_ramp.json)

Provide **0.50–2.30 µH total series inductance** from the motor-core low-impedance feed to the pdn2 input. Count the cable, board paths and any series choke. The minimum keeps the link resonance below the buck switching band. If the cable falls below it, put series inductance after the motor-side bypass capacitance. Confirm incremental inductance at the operating feed current and check ripple on the assembled link. At 42 V and 20 A output, the modeled ripple is 2.53 A in the 3.5 A reservoir, 12.09 A in the ceramic bank and 3.53 A in the link. [Switching calculation](../../tools/out/pdn2/ramped/check_ramp.json)

## Link I²C

Two BSS138 (gate on +3V3_TELEM, source on the 3.3 V side, drain on the 5 V side) translate between the supervisor's 3.3 V segment and the motor core's 5 V segment; they replaced a TCA9517DR on 2026-12-07 (CHANGES.md). The segments are joined, not buffered: a driver sinks every pull-up (3.25 mA at 0.4 V, checked as a low level in verify.py), and with +5V_LINK down and +3V3_TELEM up the dead core's pull-ups would drag the telemetry bus, a state the power order does not produce. Before 2026-12-07: a TCA9517DR, which presented high-impedance bus pins when powered off. The adjacent boards provide one 2.2 kΩ and one 4.7 kΩ pull-up per signal on the 3.3 V and 5 V segments respectively. At 100 kHz, the 30–70% RC estimates are 471 ns at 250 pF and 905 ns at 225 pF with 1% pull-ups. Both meet the 1 µs standard-mode limit. Measure the bus capacitance and confirm the low level during acknowledgment on the 5 V side. [Translator datasheet](https://www.ti.com/lit/ds/symlink/tca9517.pdf)

## Floor plate interface

**Heatsink unit (2026-12-07).** PDN2 now mounts on its own machined 6061 heatsink with a 60 mm fan blowing along the fins, and the three come out of the robot as one unit: [heatsink/README.md](heatsink/README.md). The sink measures 1.50 K/W against the 1.9 K/W budget below; at full load the high-side junction is 109.6 °C at 40 °C and 119.9 °C at the 50.3 °C ceiling, on the board after merge 0b106e5. The board needs no hole or copper changes; the rule areas and the notes it retires are in [heatsink/board-changes.md](heatsink/board-changes.md). The spreader, bondline, shoulder washers, contact and clamp tables and the 1.9 K/W budget in this section are superseded; the pad and the material limits stand.

Specify the JLCPCB 1.6 mm six-layer 7628 stack with 1 oz finished outer copper, 0.5 oz inner copper (D6, 2026-12-07; the dielectric thicknesses in the board file are an estimate for the fabricator to confirm) and Tg155 FR-4. The board-surface limit is 130 °C, 25 K below Tg. The power MOSFET junction limit is 125 °C (P38, our target) against the BSC070N10NS5's 150 °C maximum (Infineon Rev. 2.3, Table 2). [Fabrication capabilities](https://jlcpcb.com/6-layer-pcb/), [MOSFET datasheet](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bsc070n10ns5-datasheet-en.pdf)

Keep each thermal contact electrically insulated from the chassis. The backside openings expose ENIG copper and copper-capped barrels. Apply Bergquist TGP 10000ULM silicone at 1.016 mm nominal thickness and 10% compression. Use hard stops at 0.914 mm compressed thickness and insulated shoulder washers at the four M2 holes. The 173 kPa datasheet modulus gives about 30 N total over the contact rectangles at 10% strain. Confirm contact pressure and dielectric integrity on the assembly. The pad has a published 3.2 kV dielectric breakdown on a 40 mil sample. [Pad datasheet](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-10000ULM-en_GL.pdf)

Use a 60 × 50 × 2.2 mm buck spreader with its 60 mm edge along the PCB length. The three buck windows span 51.5 × 29.5 mm. Add two 2.2 mm raised 6061 faces at the output window and the 12V EXT eFuse. The model allows a 0.10 mm, 2 W/(m·K) bondline under each added face. Relieve the spreaders for through-hole tails and mounting holes. The UVLO resistor and brake comparator mount on the component face. Check through-hole tail clearance and plug access in the bay. The airflow model requires 1.68 L/s through the duct with the cover installed.

Coordinates are in millimetres from the PCB outline's upper-left corner. Use B.Mask to locate the copper apertures. The insulating pad covers each rectangle and the gaps between adjacent nets.

| Contact region | x minimum | y minimum | x maximum | y maximum |
|---|---:|---:|---:|---:|
| Controller and buck switches | 31.5 | 53.0 | 53.6 | 69.5 |
| High-side drain and input copper | 40.2 | 45.0 | 53.6 | 53.0 |
| Inductor terminations | 53.2 | 40.0 | 83.0 | 62.35 |
| Output switches and shunt | 95.7 | 51.0 | 119.4 | 63.0 |

| M2 clamp axis | x | y |
|---|---:|---:|
| H_THERM_1 | 60.2425 | 30.4387 |
| H_THERM_2 | 42.0000 | 72.6000 |
| H_THERM_3 | 91.4000 | 63.3113 |
| H_THERM_4 | 112.5361 | 60.8387 |

*240 W design: at 150 W the strap is probably not needed; see the 150 W section at the top.* Fit a spring-loaded, insulated C110 copper strap between the exposed winding on the terminal side of L_BUCK and the 6061 plate. Use H_THERM_3 for the plate anchor and keep its insulated shoulder. The winding recess faces +x near x = 73.2 mm and y = 53.6 mm. Centre a 4 × 8 mm copper finger on the exposed turns. A 6 × 10 mm piece of TGP 10000ULM fits the 6.12 mm minimum gap between terminals and overhangs each copper edge by 1 mm. Require at least 24 mm² of wetted contact and set a 0.914 mm compression stop. The pad modulus gives about 1 N spring preload at 10% compression over 60 mm². Keep the strap above z = 20.5 mm where it crosses C_RAW_2, which is 17 mm tall. Keep the metal clear of terminals and open on one side of the winding. [Inductor outline](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf#page=2), [Pad datasheet](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-10000ULM-en_GL.pdf)

Use a 1.5 × 12 mm minimum section for the strap and a 1.5 × 4 mm section over at most 8 mm at the finger. The total developed heat-flow length is at most 60 mm, giving at most 11.0 K/W at 385 W/(m·K). Use a C145 copper anchor with at least 2 mm² effective section over at most 5 mm at the insulated bore, giving at most 7.1 K/W at 355 W/(m·K). The pad and its interfaces use 7.2 K/W at 24 mm², with the same interface allowance as the bottom pads. The complete path from the winding to the plate must measure at most 35 K/W, leaving about 9.7 K/W for spreading and joints. Confirm fit, insulation and winding temperature with the production cover installed. [C110 data](https://trianglealloy.com/wp-content/uploads/2024/03/DATASHEET_C11000_Cu-ETP_2.0065_E-Cu58_CW004A_C1100_ASTM-B152_2024V1.pdf), [C145 data](https://www.concast.com/c14500.php)

## Full-load checks

*Superseded: 240 W design at 20 A. See the 150 W section at the top.*

The copper limits use 20 A on the buck output, 9.5 A RMS at the battery link and 18 µm minimum barrel plating. The mounted thermal model uses the copper loss at each case, the actual heat lands and the 1.9 K/W floor-to-inlet resistance from the chassis study. The inlet air is 40 °C. The buck thermistor sheds USB-C at 75.4–83.7 °C and turns off the output at 88.83–97.68 °C. Each USB-C thermistor sheds the common USB-C branch at approximately 95 °C and restores it near 91 °C. Measure junction tracking before release. The 220 µF reservoir remains below its 3.5 A rating with the specified feed inductance. The mounted temperature limits also apply to the damper, reservoir and inductor. [Mounted thermal results](report-noiso.md#mounted-thermal-results)

## Verification results

KiCad 9.0.8 checks the populated board against the original project and rule files. The L4 pad geometry retains 0.20009 mm clearance at each of the eight trimmed lands. Filled and capped barrels extend the via-in-pad schedule under L1. The service checks include the existing connectors and the board retains its 76 mm width. [DRC](../../tools/out/pdn2/routing-drc.json), [L4 measurements](../../tools/out/pdn2/l4-clearance.json), [via-in-pad schedule](via-in-pad.csv)

## Stock qualification

*Superseded: 240 W design at 20 A. See the 150 W section at the top.*

The fitted board retains the Coilcraft inductor and LTC4368-2 under D87. The TPS48111 alternative needs protection timing, temperature and routing qualification. [Swap report](report-noiso.md#first-pulse-fault-current-and-swaps), [Fitted parts and stock](report-noiso.md#inductor-and-cold-loop-margins)

## Buck acceptance

*Superseded: 240 W design at 20 A. See the 150 W section at the top.*

The 42 V, 20 A model gives 118.65 °C board surface, 115.46 °C hottest MOSFET junction and 106.65 °C winding. The 20 A copper solve gives 12.61 K maximum rise and zero overloaded vias. The mixed raw capacitor bank gives 792 µF at initial minimum tolerance and at least 52.06° modeled phase margin across the temperature and output switch cases. Cold-start the assembled board at −20 °C and check step response and loop gain at −20 °C and 85 °C with the LTC4368 open and closed. Measure winding temperature at 42 V and 20 A and verify the hot fault pulse and aged bank capacitance. [Design margins](report-noiso.md#inductor-and-cold-loop-margins), [Copper acceptance](../../tools/out/pdn2/copper.json)

**Shared bay air at 55 °C (2026-12-05).** The 42 V, 20 A case needs plate-to-inlet ≤ 1.59 K/W, against 1.9 K/W at 40 °C. That is hA ≥ 0.73 W/K at 2.1 L/s, within one 60 × 25 mm fan. [Airflow](../logic/airflow.md)

**Bay air (2026-12-05).** The plate needs 2.1 L/s. The bay as a whole needs at least 4.9 L/s for its 56 W with a 45 °C inlet. The 10 L/s, 3 m/s logic stream from one 60 × 25 mm fan covers both. [Airflow](../logic/airflow.md#bay-total)

**Bay air re-based on a 35 °C inlet; 45 W Jetson cap (2026-12-05).**
- **Plate cooling.** At 40.0 °C bay air (9.9 L/s), the 42 V, 20 A case needs plate-to-air ≤ 2.44 K/W, which is 1.24 L/s. At the specified 2.1 L/s the hottest MOSFET reaches 125 °C at a 50.3 °C inlet. [Airflow](../logic/airflow.md#re-base-at-a-35-c-inlet-2026-12-05)
- **Shed threshold** (removed with the total-current shed, 2026-12-06). The USB-C shed falls to 14.75–16.17 A. R_TOTAL_GND changes to 8.2k (C25981) and R_TOTAL_HYS to 5.6k (C23189), both Basic.
- **Guaranteed load.** It falls from 16.63 A to 14.65 A, because the Orin eFuse maximum is now 5.04 A.
- **Checks.** `verify.py` passes, and DRC is 0/0/0. [Changes](../../pdn2/CHANGES.md#45-w-jetson-cap-usb-c-shed-threshold-2026-12-05)

## Outline shrink (2026-12-06)

Owner: "PDN2: yes shrink the space." The outline goes from 146 × 76 mm to 124 × 76 mm. `shrink.py` rebuilds the board from `ref-before-shrink/` and records the derivation. Everything west of x 92.5 is unchanged.

- **What set the length.** The XT30 and XT60 keep their east-facing mating and stack along the new east edge, north of the output cluster. That cluster (output switches, shunt, clamp window, H_THERM_3/4) does not move. The XT60's 23.5 mm service courtyard is 18.6 mm deep and must clear U_OVP, whose courtyard ends at x 105.12. That gives x_E ≥ 123.76, so the edge goes at 124.0.
- **What moved.**
  - The plugs went to x 109.45 and 108.15.
  - The 12V EXT eFuse group moved to x 97–106, y 3–22.
  - The logic eFuse moved 1.5 mm west. Its 17.5 A output runs north in a 4.7 mm F/B/In3 strip east of the shunt, then through 21 vias to XT60 pin 1.
  - LED_12V, TP_12V_LOGIC, TP_GND and two fiducials also moved.
  - The 12V EXT input is fed from the In3 +12V_SUP band through a new In3 pour at x 91–106. The +12V_EXT pour on F.Cu lies north of the eFuse, so pad 5 can only be fed from its south end, through four 0.8/0.4 vias.
- **Holes.** All six M3 holes stay inside the outline.
  - H5 moved from (114.0, 4.0) to (97.0, 4.5).
  - H6 moved from (142.0, 46.8) to (98.5, 29.5).
  - H1 (4, 4), H2 (4, 72), H3 (84, 3.5) and H4 (119, 72.5) are unchanged.
- **Checks.**
  - KiCad DRC with schematic parity: 0 errors, 0 unconnected, 0 parity, 22 warnings (25 before).
  - `verify.py` M4 hand space passes.
  - post (`tools/out/pdn2/shrink-work/post/post.json`): 0 errors and 0 over-limit vias. Logic fuse to XT60 measures 0.64 mΩ, previously 0.29 mΩ, so the drop at 17.5 A rises from 5.1 mV to 11.1 mV. Supply to the 12V EXT fuse measures 6.5 mΩ, previously 1.4 mΩ, a 54 mV drop at 5.17 A, because the eFuse now sits about 40 mm from the shunt. Supply to the fan fuses improves from 34 and 29 mΩ to 21 and 17 mΩ.
  - Mounted thermal check with `bay_thermal.py` at a 35 °C inlet (`tools/out/pdn2/thermal.json`, board 87f701b4): all checks pass. The governing case is rated load before the 12V EXT shed, with the maximum-Miller-charge corner:
    - Board hot spot: 111.45 °C, previously 110.47 °C.
    - Q_BUCK_HS: 107.72 °C, previously 106.83 °C.
    - Plate: 65.60 °C, previously 64.82 °C.
    - The 58.8 V brake upper bound reaches 139.4 °C, previously 138.3 °C. It is still excluded from the steady-state checks.
  - Renders are in `tools/out/pdn2/shrink-work/renders/final-{top,bottom,iso}.png`. The previous board and its outputs are in `tools/out/pdn2/superseded/before-shrink/`.
