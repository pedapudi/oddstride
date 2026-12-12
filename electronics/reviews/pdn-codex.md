> Local datasheet copies cited below (`ds/`, `evidence/`) were not kept. Their sources, and the revisions where known, are in [DATASHEETS.md](../DATASHEETS.md).

| ID | Severity | Refs / nets | Disproved claim |
|---|---|---|---|
| P01 | CRITICAL | D_TVS_IN; R_BUCK12_FB_TOP; BOM power parts | The purchasable BOM implements the described circuit. |
| P02 | CRITICAL | SW_ONBOARD_MASTER_PWR.2–3; J_MASTER_PWR_SCREW | Either master switch can enable power safely. |
| P03 | CRITICAL | J_BAT_EGO_1/2; VBAT_RAW; motor branches | Inputs support series packs and protected high-current distribution. |
| P04 | CRITICAL | U_HOTSWAP.UVLO/OVLO; divider resistors | Cutoffs are 15/28.75/55.17 V. |
| P05 | CRITICAL | U_HOTSWAP.PWR/TIMER; Q_HS_1/2 | Inrush is limited to 63.8 W for 2.88 ms with verified SOA. |
| P06 | CRITICAL | D_TVS_IN; U_BUCK_12V_PWR.3; SYS_PWR_EN | Surge and reverse-polarity protection cover the operating envelope. |
| P07 | CRITICAL | U_CHOP_COMP.1/6; Q_CHOP; J_BRAKE_DUMP_XT60 | Autonomous braking supports 12S–14S safely. |
| P08 | MAJOR | U_PDN_FAN_CTRL.4–16 | Four fans have correct PWM/tach connections and address 0x4D. |
| P09 | MAJOR | Q_ID_1/2; HS_UVLO_NODE; monitor ALERTs | Master-off draws <5 µA; all shutdowns act within 2 µs. |
| P10 | MAJOR | U_BUCK_24V_PDN; L_BUCK24; SW3526 pair; U_ISO_12V | Advertised USB and logic loads can operate together. |
| P11 | MINOR | LED_BI_HV_BUS; LED_BI_12V_CHOP | Indicators show battery, live bus and braking. |
| P12 | MINOR | U_ISO_12V; U_PDN_I2C_ISO | Isolation ratings are 3000 VDC and 5000 Vrms. |
| P13 | MINOR | Primary IC supplies; LM76005.6 | Required bypass provisions are complete. |

**Disposition: do not lay out this revision.** This review covers Board 1 and its Board 2 interfaces. VERIFIED means supported by the supplied connections and manufacturer/distributor evidence; it does not mean bench-tested. NOT VERIFIED identifies remaining uncertainty. Calculations below use stated component values unless explicitly identified as ordered values.

**P01 — VERIFIED: several catalog identities are wrong.** [LCSC audit](LCSC_AUDIT.csv) records every BOM line and source. Principal discrepancies:

| Code / affected refs | Actual catalog part | Consequence / concrete fix |
|---|---|---|
| [C2836932](https://www.lcsc.com/product-detail/C2836932.html), D_TVS_IN | Leiditech 5.0SMDJ36A, unidirectional; 36 V stand-off, 40–44.2 V breakdown, 58.1 V clamp | Sustained breakdown at 50.4/58.8 V; 42 V exceeds stand-off and may avalanche. Reverse battery forward-biases it. Replace with coordinated protection, P06. |
| [C17520](https://www.lcsc.com/product-detail/C17520.html), R_BUCK12_FB_TOP, R_HS_PWR, both PSETs, R_LED_12V_PWR | 2.2 kΩ, not 22 kΩ | Primary rail becomes 1×(1+2.2/5.1)=1.431 V. INA238 requires ≥2.7 V; isolator ≥3 V; driver ≥4.5 V. Logic supply control and braking cannot operate as specified. Correct all codes and recalculate. |
| [C128482](https://www.lcsc.com/product-detail/C128482.html), D_BRAKE_FREEWHEEL | Panasonic 16SEPC180M capacitor, through-hole, not a diode | No freewheel diode can be assembled from this line. Select a real rated diode and numbered pads. Claimed Yangjie MBR30100CT is TO-220AB, not the declared TO-263-2. |
| [C15850](https://www.lcsc.com/product-detail/C15850.html), six capacitors | 10 µF, 25 V, 0805, not 47 µF/35 V/1210 | Wrong lands and filtering. Select correct capacitance, bias performance and package. |
| [C106200](https://www.lcsc.com/product-detail/C106200.html), C_PE_YCAP, C_BRAKE_SNUB; Board 2 C_Y_ISO1 | 100 pF, 50 V, 0402, not 2.2 nF/2 kV/1206 | Wrong lands; brake snubber exceeds 50 V at 58.8 V. C_Y_ISO1 bridges LOGIC_GND/CAN_ISO_GND with a 50 V capacitor. Replace with appropriately rated parts. |
| [C17471](https://www.lcsc.com/product-detail/C17471.html), gate/filter/snubber resistors | 150 Ω, not 10 Ω | Gate discharge and filtering change. Correct code; INA differential pole becomes 1/(2π×300Ω×100nF)=5.31 kHz instead of 79.6 kHz. |

**P02 — VERIFIED, netlist proof.** With the onboard master OFF, COM pin 2 connects SYS_PWR_EN to grounded pin 3. Closing the external switch connects VBAT_RAW directly to that ground. Current is V/R_loop, bypassing the shunt and hot-swap. Remove the grounded throw or combine independent switch signals through a protected control circuit. Add source-side fusing.

**P03 — VERIFIED, netlist proof and connector datasheets.** Both battery connectors' pin 1 is VBAT_RAW and pin 2 is PWR_GND: they are parallel. Connecting a series midpoint to either return shorts one pack. Use one externally series-wired input, or isolated series connector wiring. Parallel unequal packs exchange ΔV/(R_pack1+R_pack2+R_harness) before any controller; 1 V/20 mΩ=50 A is an illustrative case. Add per-pack DC fuses and suitable combining protection. No Board 1 fuse exists, including before the TVS or on motor branches. A 110 A common limiter cannot protect a 15 A branch. Amass's C19268029 drawing p.2 rates XT30(2+2) at **15 A**, 30 A briefly. The drawing supplied for C19268037 specifies 20 A rated/40 A briefly, but names a PB30 variant: exact XT60 continuous qualification is **NOT VERIFIED**. Do not assume two inputs share equally. Size/fuse each connector and wire for its own worst-case current.

**P04 — VERIFIED:** [LM5069](ds/lm5069.pdf), pp.5,12, §§8.3.4–5: reference **2.5 V**, hysteresis **21 µA**. With closed arm/E-stop loop:

- Bench UVLO: falling 2.5×12=30 V; rising 30+21µA×110k=32.31 V.
- Flight: falling 57.50 V; rising 62.12 V. Tolerances make 58.8 V startup uncertain; lower requested voltages cannot start in flight mode.
- OVLO: rising 2.5×(1+220/5.1)=110.34 V; release approximately 105.72 V. It protects none of the 60–85 V devices.

Recalculate thresholds and tolerances: 50k/10k gives 15 V falling; 105k/10k gives 28.75 V falling; approximately 107.4k/5.1k gives 55.15 V OVLO. Include hysteresis. A corrected 55.17 V OVLO still rejects fully charged 14S: 14×4.2=58.8 V. Choose one qualified battery envelope. Even these corrected values cannot make 18 V suitable for RS02: its [manufacturer manual](https://robstride.com/assets/product_manual_robStride02-e7f9f7c4.pdf), voltage specification, requires 24–60 V.

**P05 — VERIFIED arithmetic; safe operation NOT VERIFIED.** LM5069 pp.20–22, equations 9–14:

`P_limit = R_PWR/(130000×R_SHUNT) + 0.00118×V_DS/R_SHUNT`.

For 22k/0.5mΩ this is **338.46+2.36V_DS W**, or **437.6 W at 42 V**, not 63.8 W. Ordered 2.2k gives approximately 133 W there, with poor accuracy: sensed voltage is only 1.58 mV versus TI's recommended ≥5 mV. Timer fault interval is 100nF×4V/85µA=**4.71 ms**, insertion delay **72.7 ms**, not 2.88 ms. Fault-time extrema including capacitor tolerance are approximately 2.82–8.97 ms. Current limit spans **96–124 A** including 1% shunt tolerance, so 100 A operation is not assured. Fast-breaker threshold is **105mV/0.5mΩ=210 A**, not 110 A.

At 42 V each equally sharing FET initially carries 5.21 A and dissipates 219 W. Equal sharing in linear operation is **NOT VERIFIED**; separate gate resistors do not enforce it. CSD19536KTT p.6, Fig.4-10 is a single-pulse SOA graph; hot-case derating, repeated faults and current hogging remain unqualified. At 100 A, two stages plus shunt dissipate up to 29 W using 25°C maximum RDS(on), approximately 48 W at 125°C. Specify cooling and a derated SOA calculation before claiming 100 A.

**Startup model:** after correcting UVLO and BOM, unloaded capacitors, 22k setting, nominal parameters, the power-limit model predicts these single-attempt boundaries. These are estimates, not guaranteed limits:

| Input V | Maximum total motor-bus C, mF | Per motor µF after 200 µF onboard, 12 motors |
|---:|---:|---:|
|18|10.32|843|
|36|2.84|220|
|42|2.14|161|
|50.4|1.53|111|
|58.8|1.16|80|

Integration uses `I=min(110,338.46/V_DS+2.36)` and `t=C∫dV_DS/I`. Above the boundary, initial timeout is expected; auto-retry may accumulate charge or fail indefinitely with loads. Accuracy degrades below 5 mV sensing, especially at higher voltages. Actual capacitance/leakage and motor startup loads are **NOT VERIFIED**. A qualified active hot-swap can replace discrete precharge; this design has not qualified it. A separate resistor precharge is a concrete alternative: at 42 V, 10Ω and 1mF gives 4.2 A initial, 30 ms to 95%, and 0.882 J resistor energy. Interlock bypass closure and rate for actual capacitance and repetition.

**P06 — VERIFIED:** even the *claimed* [Littelfuse 60CA](https://www.littelfuse.com/assetdocs/tvs-diodes-5?assetguid=2b2f4a8c-2e81-4894-8d41-3d748bb79e68), p.2, breaks down at 66.7–73.7 V and clamps at 96.8 V. LM74700 absolute maximum is 65 V; LMR36520 is 70 V; LM76005 is 65 V; INA238 is 85 V. Hot-plug/load-dump protection therefore fails rating coordination. The TVS is upstream of an ideal diode and cannot absorb downstream regeneration. Reverse battery also reaches LMR36520 EN pin 3 directly through SYS_PWR_EN when the master is ON, violating its −0.3 V minimum despite protected VIN. Use reverse-safe enable circuitry and coordinated surge limiting or higher-voltage devices, with local clamps/damping selected for measured wiring inductance.

A retained +58.8 V protected rail followed by −58.8 V input imposes 117.6 V across the 100 V ideal-diode FETs and exceeds the controller's 75 V CATHODE–ANODE limit. [SK12D07VG3](ds/C431547.pdf), p.2, is rated only 50 V; replace switches exposed to higher battery voltage or operate them in a protected low-voltage circuit.

**P07 — VERIFIED:** TPS3701 p.5 distinguishes OUTA rising **405.5 mV** from OUTB rising **400 mV**. Divider gain is 118.7447. Gate turns on at **48.15 V**, off at **47.50 V**; LED/readback changes at 47.50/46.84 V. Fix thresholds and readback. At 50.4/58.8 V the brake remains ON, drawing battery energy continuously. No dump resistor value, pulse energy, continuous rating, heatsink or thermal cutoff is specified. For 10Ω: 48.15²/10=232 W braking capacity, but 254/346 W continuous at those batteries. Absorbing 1 kW near 48 V requires R≤2.32Ω and ≥20.8 A; resistor energy must cover ∫Pdt. Select and fuse a resistor assembly, define mechanical braking energy, and restrict voltage range or change thresholds. Gate drive is only 5.31 V, below the FET's lowest guaranteed RDS(on) test voltage, 6 V. Master-off removes brake drive while rotating motors can regenerate. Provide a braking supply independent of master state and a FET rated at its actual gate voltage.

**P08 — VERIFIED:** [Microchip DS20006532A](https://ww1.microchip.com/downloads/aemDocuments/documents/MSLD/ProductDocuments/DataSheets/EMC2301-2-3-5-Data-Sheet-DS20006532A.pdf), p.11 Table 3-1. Actual pins: 4 ADDR_SEL; 6/8/10 TACH1/2/3; 11 CLK; 12 ALERT; 13 PWM4; 14 TACH4; 15 PWM5; 16 TACH5. Netlist instead grounds TACH3/4, routes CLK to fan4 PWM, and combines PWM4/5 with TACH5/address wiring. Rewire all channels. A 10k address strap selects **0x2C**, not 0x4D (Table 5-1); use the specified 33k option and CLK configuration for 0x4D.

**P09 — VERIFIED:** LM74700 §8: disabling its gate leaves Q_ID body diodes conducting forward. VBAT_PROT, its dividers, hot-swap and brick remain battery-connected. LM5069 alone draws 480 µA typical disabled; brick specifies 2 mA typical off. Neither <5 µA nor a true disconnect is achieved. Unpowered INA238 ALERT pin 3 remains tied to battery-derived HS_UVLO_NODE, violating VS+0.3 V maximum (INA238 §5.1). Isolate/level-shift ALERT and positively inhibit the hot-swap; use a genuine disconnect for low standby drain. LM5069 UVLO delay is 11 µs typical plus roughly 236nC/2mA=118 µs gate discharge, not <2 µs. INA238 conversion takes ≥50 µs; default overvoltage threshold is about 102.4 V. Program and latch limits before enabling motors. LM5069-2 retries after approximately 0.94 s; releasing shutdown automatically rearms. Specify deliberate reset and residual-energy discharge behavior.

**P10 — VERIFIED:** LM76005 §6.5 gives 1.006 V typical FB: output≈23.14 V, maximum rated power 115.7 W. Two 60 W ports require >120 W including losses. At 18 V a buck cannot produce 23 V or 20 V PD. [SW3526 DS058](ds/sw3526.pdf), §9.2 specifies **24k for 60 W, 33k for 65 W**; 22k and ordered 2.2k are unspecified. Correct settings and budget. §10 shows filtering at CSP before the shunt, absent here, and GATE.23 connected to CSN; restore the reference connections/filtering. Pins 8/9 are shorted on one NC-labelled net; leave unused signals independently unconnected. VDD.11 must remain floating. L_BUCK24 peak current at 58.8 V is 5+23.14(1−23.14/58.8)/(2×400k×22µH)=5.80 A. [Sunlord MWSA-S](ds/sunlord-mwsa.pdf), catalog p.136, lists 5.5 A typical saturation and 5 A typical thermal current: select a larger inductor. Board 2's advertised 120 W Orin plus 51.3 W converters already exceeds the 150 W brick, before losses/fans; its two 3 A ports also exceed their shared 5 A bank. Derate loads or enlarge supplies.

**P11 — VERIFIED:** [LED manufacturer drawing](ds/C273608.pdf), p.2: anodes 1/3, cathodes 2/4. Both LED packages are reversed. Swap each pair; do not use current indicators as proof of a dead bus.

**P12 — VERIFIED:** [Mornsun](ds/mornsun.pdf), p.2: **2250 VDC**, not 3000 VDC. [Chipanalog v1.02](ds/ca-is302x.pdf), p.1: narrow SOIC S variant **3750 Vrms**, not 5000 Vrms. Correct specifications or select appropriately rated parts; actual creepage/clearance remains **NOT VERIFIED**.

**P13 — VERIFIED omissions in component provisions:** no dedicated bypass capacitors are listed for INA238, TMP1075, PCA9536, TPS3701 or isolator VDD1; only shared bulk and C_DRV_DEC1 serve that rail. Add local provisions per INA238 §7.3, TMP1075 §8.3 and Chipanalog §10. LM74700 §6.3 specifies ≥22nF at ANODE; none is listed on VBAT_RAW. LM76005 §8.2.2.8 recommends 470nF BOOT; C_BUCK24_BST is 100nF. Correct and qualify filtering, effective capacitance and stability.

Mornsun p.4 recommends at least 220 µF input electrolytic capacitance; C_MORNSUN_IN is 100 µF. Its p.2 explicitly excludes hot-plug operation. Add the specified input network and qualify insertion independently of motor-side precharge.

**Checks that passed / limits.** [PIN_AUDIT.csv](PIN_AUDIT.csv) records all supplied pins and omitted IC pins. LM74700, LMR36520, INA238, PCA9536, TPS3701 and power-FET numbered functions otherwise agree. UCC27517 maps VDD/GND/IN+/IN−/OUT to 1/2/3/4/5; LM5069 named pins require numerical mapping recorded in the audit. TMP1075 A0/A2 labels are exchanged but all grounded, so address remains 0x48. INA238 address 0x40, GPIO 0x41; 4.7k I²C pullups on both sides exist across the two boards. INA238 ±163.84mV range covers 110 A×0.5mΩ=55mV; ±40.96mV mode would clip at 81.92 A. Calibration needs firmware, e.g. 4mA/LSB gives SHUNT_CAL=1638.4 before rounding.

Arm OFF, an open E-stop loop, and the software-disarm FET correctly pull UVLO low. The 100 V bulk capacitors and 100 V MOSFETs cover 58.8 V steady DC; transient qualification remains P06. The 0.5mΩ shunt dissipates 5 W at 100 A versus its 9 W rating at 70°C terminal temperature; actual terminal temperature is unqualified.

All three inter-board cable pinouts match: 12 V/LOGIC_GND; CAN1–4 H/L with pins 9/10 tying CAN_ISO_GND to PWR_GND; telemetry ground/3.3V/SDA/SCL. No direct internal ground short crosses the intended barrier. PDN USB grounds are primary; connecting their powered devices to logic-ground equipment can bypass isolation. Two hybrid outputs per CAN bus require harness branching/daisy chaining for three motors; termination and cable lengths are **NOT VERIFIED**.

At nominal values, flight mode stays off at 18/36/42/50.4 V; 58.8 V is tolerance-dependent. Bench mode starts at 36/42 V; at 50.4/58.8 V it additionally commands continuous braking. Literal ordered parts cannot provide the specified rails at any voltage, and high-voltage TVS stress applies regardless of arm/master state.

**Not determined:** motor capacitance, DC demand/regeneration, pack BMS/series suitability, prospective fault current, fuse coordination, harness sharing, hot-plug inductance, QS8 assembly/anti-spark implementation, cooling, drain-tab insulation, FET sharing and SOA margins. C268356, C397841 and C45787 catalog identities remain **NOT VERIFIED**. CSS2H is physically two-terminal; its manufacturer permits split Kelvin lands, but the declared four-terminal footprint is **NOT VERIFIED**. Footprint files, pad numbering, polarity orientation, mechanical fit, thermal-pad soldering, isolation spacing and every physical layout claim remain **NOT VERIFIED** because no CAD/layout exists. Catalog evidence and public datasheets are retained under `ds/`.
