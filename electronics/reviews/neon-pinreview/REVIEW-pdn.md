# Critical Pin-by-Pin Review: `pdn` (Motor Core, Rev B)

Independent pre-order review of `electronics/pdn` (`parts.csv`: 336 parts, 105 unique LCSC codes, 47 footprints; `netlist.csv`: 825 pin rows across 157 nets; `subsystems.csv`: 11 subsystems, 10 populated). Every multi-pin part (60 components) and every polarized or connector two-pin part (45 components) was checked pin by pin against the manufacturer's datasheet for its exact MPN and package, and every passive (203 resistors, capacitors, and inductors) and mechanical/unpopulated item (28 posts, test pads, mounting holes, and user-fitted fuses) was checked for value, rating, dielectric, footprint, and LCSC match.

**Summary verdict:** **0 Errors** that unconditionally prevent the board from working in normal forward operation, **10 Risks** (including missing `LM5050-1` reverse-polarity protection diode `D1` and wrong `C_ID_VS` return relative to TI Figure 31, `REF3425` output capacitance below `0.1 µF` minimum over tolerance and temperature, `+5V_PRI` worst-case high rail at `5.55 V` above the `5.50 V` recommended maximum of `INA237` and `TCA9534`, `BCP56-16` `V_CEO`/`V_EBO` overstress on transients, `LM358B` supply above `36 V` hot, and a `0.10 V` modeling error in `revb.py` that puts the running 10S/13S UVLO floor slightly below `2.50 V/cell`), and **7 Notes**. Addressing Risks **R1**, **R2**, **R3**, **R4**, **R6**, **R8**, and **R10** before ordering eliminates thin margins at minimal cost.

## Findings

| ID | Severity | Part Ref(s) | Pin(s) / Net(s) | What Is Wrong | Evidence (Datasheet / Netlist) | Fix | Confidence |
|---|---|---|---|---|---|---|---|
| R1 | **Risk** | `U_IDEAL_DIODE`, `C_ID_VS`, `D_ID_GND` | `U_IDEAL_DIODE` pins 1 (`VS`), 2 (`GND`/`ID_GND`), 4 (`IN`/`VBAT_RAW`), 6 (`OUT`/`VBAT_PROT`) | Reverse-polarity protection omits TI's Schottky diode `D1` (`ID_GND` anode to `VBAT_RAW` cathode), ties `C_ID_VS` (100 nF) to `ID_GND` instead of `PWR_GND`, and puts no unidirectional clamp on `VBAT_PROT`. On a reversed `-58.8 V` battery plug-in, `C_ID_VS` and `Q_ID` gate capacitance discharge up to `0.59 A` peak—and `LM5050-1` draws `130–288 µA` steady `IVS`—through `LM5050-1`'s internal `GND`-to-`IN` ESD structure, pulling `IN` below `ID_GND` past its `-0.3 V` abs max. With `pdn2` unplugged (standalone bring-up) or `F_AUX` open, that `130–288 µA` pulls `VBAT_PROT` negative to `-0.6` to `-0.8 V` through the ESD diodes of `INA237`, `TPS48111`, `TPS2490`, and `LM5017` (all `-0.3 V` min) and reverse-biases `C_PROT_BULK`. | TI `LM5050-1` (`SNVS629F`, Rev F, Dec 2019): §6.1 p.4 (`IN` to `GND` min `-0.3 V`), §6.6 p.5 (`IVS` `130 µA` typ / `288 µA` max at `75 V`), §8.2.6 Fig. 31 p.20 (shows `D1` Schottky `ID_GND`→`IN`, `C1` `VS`→system `GND`, unidirectional `D2` on `VOUT`). | Add a 100 V Schottky (`BAT46W` or `SS210`, already on BOM) with anode on `ID_GND` and cathode on `VBAT_RAW`, return `C_ID_VS` pad 2 to `PWR_GND`, and add an `SS210` clamp (anode `PWR_GND`, cathode `VBAT_PROT`). | High |
| R2 | **Risk** | `U_REF`, `C_REF` | `U_REF` pins 5–6 (`OUT_S`, `OUT_F`) / `REF25` | `C_REF` is `100 nF ±10%` 50 V X7R (`CC0603KRX7R9BB104`). Over `-40` to `+85 °C` (`±15%` X7R) with `-10%` tolerance and ~`2%` DC bias at `2.5 V`, effective capacitance drops to ~`75 nF`, below `REF3425`'s `0.1 µF` minimum stable load capacitance. Oscillation on `REF25` destabilizes `U_CMP_A`, `U_CMP_B`, `U_CMP_C`, and `U_CMP_MID`. | TI `REF34` (`SBAS804G`, Rev G, Apr 2026): §6.5 p.6 (`C_L` stable output capacitor `0.1 µF` min to `10 µF` max over `-40..125 °C`), §9.2.2.1 p.19 ('at least a `0.1 µF` must be connected to the output'). | Change `C_REF` to the board's existing Basic `1 µF 50 V X5R` 0603 (`CL10A105KB8NNNC`, `C15849`, same footprint, zero added BOM types; ~`0.6–0.9 µF` effective at `2.5 V`). | High (cap drops below 0.1 µF); medium (actual oscillation) |
| R3 | **Risk** | `U_BUCK_5V`, `R_B5_T`, `R_B5_B`, `U_PDN_INA238`, `U_PDN_IO_EXP` | `BUCK5_FB` / `+5V_PRI` (`INA237` pin 6 `VS`, `TCA9534` pin 16 `VCC`) | `LM5017` regulates the FB *valley* to `1.20–1.25 V` (`1.225 V` typ), so average `V_FB` sits half of the ~`40 mV` Type-3 ripple higher (`~1.245 V` typ, `1.27 V` max). With `47 kΩ / 15 kΩ` 1% thick-film resistors (`±3.65%` each on P59's stability basis), `+5V_PRI` is `5.15 V` nominal and spans `4.76–5.55 V` (and `4.85–5.38 V` on tolerance + TCR alone), exceeding the `5.50 V` recommended maximum of `INA237` and `TCA9534` (abs max `6.0 V`) and exceeding the `5.35 V` ceiling assumed in rev B notes. | TI `LM5017` (`SNVS783K`, Rev K, Aug 2021): §6.5 p.5 (`V_FB` `1.20–1.25 V`), §7.3.3 p.11 (valley regulation). TI `INA237` (`SBOSA20A`, §6.3 p.4: `VS` max `5.5 V`). TI `TCA9534` (`SCPS197D`, §6.3 p.5: `VCC` max `5.5 V`). | Replace `R_B5_T`/`R_B5_B` with thin-film 0.1% resistors (or adjust ratio to ~`44.2 kΩ / 15 kΩ` so average `+5V_PRI` centers near `5.00 V` and stays inside `4.85–5.25 V`). | High |
| R4 | **Risk** | `Q_VCHOP`, `C_VCHOP`, `R_VZ`, `R_VZ2` | `Q_VCHOP` pins 1 (`VCHOP_Z`), 2 (`VBUS_MOTOR`), 3 (`VCHOP`) | Two rating exceedances on `BCP56-16`: (1) `D_TVS_VBUS_1/2` (`SMDJ60CA`) clamp up to `96.8 V`, giving `V_CE = 82.5 V` with `VCHOP = 14.3 V` (up to `96.8 V` if a transient arrives before `C_VCHOP` charges), exceeding `V_CEO = 80 V`; (2) when `VBUS_MOTOR` collapses rapidly (short or heavy-load disarm), `C_VCHOP` (`10 µF`) holds emitter `VCHOP` at `14.3 V` while `R_VZ + R_VZ2` (`20 kΩ`) pull base `VCHOP_Z` to `0 V`, forcing `V_EB = 14.3 V` (nearly `3×` the `5.0 V` `V_EBO` max) and reverse-avalanching the E–B junction at ~`0.35 mA` for ~`20 ms`, which degrades `hFE` over cycles. | R+O `BCP56-16` (`Rev 2.0`, p.1: `V_CEO = 80 V`, `V_EBO = 5.0 V`). R+O `SMDJ60CA` (`V_C = 96.8 V` at `31 A`). | Add a `1N4148W` or `1N4148WS` (Basic, on BOM) with anode on `VCHOP` (emitter) and cathode on `VCHOP_Z` (base) to clamp `V_EB <= 0.7 V`. Use a `>= 100 V` SOT-223 NPN (e.g., `PZTA42`, `300 V`) if `VBUS_MOTOR` surges can exceed `94 V`. | High |
| R5 | **Risk** | `U_PDN_INA238`, `D_TVS_IN_1`, `D_TVS_IN_2` | `U_PDN_INA238` pins 8 (`VBUS`), 9 (`IN-`), 10 (`IN+`) / `VBAT_PROT` | Known open item P08 (independently confirmed): `INA237` `VBUS`, `IN+`, and `IN-` common-mode abs max is `85 V`, while `D_TVS_IN_1/2` (`SMDJ60CA`) clamp up to `96.8 V` at `31 A`. Plug-in surge height depends on unmeasured pack and lead inductance. | TI `INA237` (`SBOSA20A`, Rev A, May 2022, §6.1 p.3: `VBUS`, `IN+`, `IN-` max `85 V`). R+O `SMDJ60CA` (`V_C = 96.8 V` at `31 A`). | Measure actual hot-plug peak on `TP_VBAT_PROT` during bring-up before 14S hot-plug use; if peak exceeds `80 V`, lower clamp voltage or add pre-plug/inrush control. | High (rating gap); medium (actual peak >85 V) |
| R6 | **Risk** | `U_TOP`, `D_TOP`, `Q_TOPN` | `U_TOP` pin 8 (`V+`) / `TOP_VCC`, `TOP_VB` | `BZT52C33` has `V_Z = 31.35–34.65 V` at `25 °C` (`2 mA`) plus a positive temperature coefficient of `+27.4` to `+33.4 mV/°C`. At `85 °C` on a 14S pack (`58.8 V`), a top-bin `D_TOP` reaches `36.5 V` (`37.2 V` at `105 °C` board temperature near the heatsink/chopper). Subtracting hot `V_BE(Q_TOPN) ≈ 0.45–0.50 V` puts `TOP_VCC` at `36.0–36.7 V`, exceeding `LM358B`'s `36.0 V` recommended maximum (abs max `40 V`). | R+O `BZT52C33` (p.2: `V_Z = 31.35–34.65 V`, `θ_VZ = 27.4–33.4 mV/°C`). TI `LM358B` (`SLOS068AB`, Rev AB, Oct 2024, §6.3 p.5: `V+` rec max `36 V`; §6.1 p.4: abs max `40 V`). | Replace `D_TOP` with a `30 V` zener (`BZT52C30`, max `31.5 V` at `25 °C`, giving `TOP_VCC <= 33.0 V` at `105 °C` while preserving `V_CM_max >= 25.0 V` for the `21 V` max lower pack). | High |
| R7 | **Risk** | `U_CMP_A`, `R_LOOP_1/2`, `R_LOOP_WET`, `R_UV_SER*`, `R_UV_BOT`, `R_UV_14S*`, `R_DONE`, `R_LATCH`, `D_LOOP` | `HS_UVLO_NODE`, `LOOP_SENSE`, `LATCH_X`, `ESTOP_LOOP_A` | Two modeling errors in `revb.py` (L726–728, L738) overstated the running UVLO threshold by `+0.10 V`: (1) when running (`DONE` high), `R_LATCH` (`1 MΩ`) terminates into `LATCH_X` clamped at `FAULT_N + V_F(D_CLR) ≈ 5.66 V` (`5.2–6.2 V`), not `0 V`; (2) `LM2903B` PNP inputs source `I_B = -50 nA` max *out* of `IN1+` at all corners (lowering trip by `-3.5 mV`), which `revb.py` omitted at the low corner (`s['vio'] < 0`), along with `R_ARM_PD` tolerance. Recomputed running bands are **`24.96–25.73 V`** (10S) and **`32.47–33.46 V`** (13S)—dipping `42 mV` and `27 mV` below the `2.50 V/cell` floor (`25.00 V` / `32.50 V`). In addition, `D_LOOP` (`1SMA4744A`) `5 µA` leakage is specified at `25 °C` only; hot `85 °C` leakage adds `+0.20 V` per `10 µA`, which could push the 10S high corner above `INA237`'s `25.83 V` (`2.60 V/cell`) floor. | TI `LM2903B` (`SLCS005AH`, Rev AH, Apr 2025, §5.6 p.7: `I_B = -3.5 nA` typ / `-50 nA` max). R+O `1SMA4744A` (p.1: `I_R = 5 µA` at `11.4 V`, `25 °C`). `electronics/pdn/netlist.csv` (`D_CLR` `K→FAULT_N`, `A→LATCH_X`). | Increase `R_UV_SER` by ~`0.5%` if strict `>= 25.00 V` is required at the stacked cold corner, and measure `1SMA4744A` leakage at `85 °C` (`6.7–10.4 V`) on the bench. | High |
| R8 | **Risk** | `U_HOTSWAP`, `D_MSTR`, `D_LOOP` | `U_HOTSWAP` pin 1 (`EN/UVLO`/`SYS_PWR_EN`), pin 3 (`INP`/`DONE`) | `TPS48111-Q1` recommended operating maximum for `EN/UVLO` is `15.0 V` (abs max `20 V`). `D_MSTR` (`1SMA4744A`) has `V_Z = 13.8–15.8 V` at `25 °C` plus positive tempco (~`+11 mV/°C`), reaching `~16.4 V` at `85 °C`, so `SYS_PWR_EN` reaches `~15.5–16.2 V` on a 14S pack (and `D_LOOP` drives `DONE`/`INP` up to `~16.4 V`). | TI `TPS4811-Q1` (`SLUSEE5E`, Rev E, Apr 2026, §6.2 p.7: `EN/UVLO` rec max `15 V`; §6.1 p.7: `EN/UVLO`, `INP` abs max `20 V`). R+O `1SMA4744A` (p.1: `V_Z` max `15.8 V` at `25 °C`). | Replace `D_MSTR` with a `12 V` zener (`1SMA4742A`, `<= 13.2 V` hot; zero effect on `25 V` startup since `MASTER_SRC` is `6.8 V` unclamped there). Optionally replace `D_LOOP` with a `13 V` zener (`1SMA4743A`, stays above `10.7 V` 14S start while capping `DONE <= 14.5 V`). | High |
| R9 | **Risk** | `U_PDN_INA238`, `J_LINK_SIG`, `R_PDN_PRI_SDA_PU`, `R_PDN_PRI_SCL_PU` | `PDN_PRI_I2C_SDA`, `PDN_PRI_I2C_SCL`, `J_LINK_SIG` pin 2 (`PWR_GND`) | `INA237` specifies a fixed I2C `V_IL` maximum of **`0.40 V`** (not `0.3 × VS`). When the supervisor MCU on `logic` pulls `SDA`/`SCL` low through `pdn2`'s `Q_I2C_SDA/SCL` (`BSS138`) against `2.2 kΩ` (3.3 V) and `4.7 kΩ` (5 V) (~`2.5 mA` total sink), `V_OL` at `INA237` combines MCU `V_OL` (~`0.10–0.20 V`), `BSS138` drop (~`4 mV`), and `pdn`–`pdn2`–`logic` ground offset (~`55–75 mV` at `15–20 A` across the `16 AWG`/XT30 link return, with `J_LINK_SIG` pin 2 30 AWG carrying up to `0.56 A` parallel return), leaving only `~0.10–0.20 V` noise margin to `0.40 V`. | TI `INA237` (`SBOSA20A`, Rev A, May 2022, §6.5 p.6: `V_IL` max `0.4 V`). `pdn2` and `logic` netlists (`R_SUP_I2C_*_PU = 2.2 kΩ`, `Q_I2C_* = BSS138`). | Scope `SDA`/`SCL` `V_OL` at `U_PDN_INA238` pins 4–5 under full `15–20 A` `pdn2` load during bring-up; if margin is `< 100 mV`, raise `R_PDN_PRI_SDA_PU`/`SCL_PU` to `10 kΩ` (still meets 100 kHz rise time). | Medium-high |
| R10 | **Risk** | `C_PROT_1..4`, `C_AUX_1..2`, `C_BRAKE_HF_1..2`, `R_PCH_SENSE_TOP`, `C_B5_BST`, `C_PR` | BOM / LCSC stock (`C381466`, `C23182`, `C57112`) | Three BOM parts returned `0` stock on LCSC on 2026-12-09: `C381466` (`FS32X475K101EGG`, qty 8), `C23182` (`0603WAF470JT5E`, qty 1), and `C57112` (`0603B103K500NT`, qty 2). JLCPCB SMT stock can differ from LCSC retail stock, but an unstocked part blocks assembly. | Live LCSC product API query (`2026-12-09`): `C381466 stock=0`, `C23182 stock=0`, `C57112 stock=0`. | Check JLCPCB SMT stock at upload time and substitute the drop-in alternatives already listed in `parts.csv` (`C385986`, `C114623`, `C100042`) if unavailable. | High (as of 2026-12-09) |
| N1 | **Note** | `U_PDN_INA238` | Register `TEMP_LIMIT` (`0x10`) | `POWER-SEQUENCE.md` and `pdn/DECISIONS.md` P52 instruct firmware to detect an INA237 reset by reading `TEMP_LIMIT == 0x7FFF`. Table 7-18 defines bits `15:4` reset `0x7FF` and bits `3:0` Reserved (`always reads 0`), so actual reset readback is **`0x7FF0`** (TI's own Table 7-1 on p.16 also prints `0xFFFFh` inconsistently). | TI `INA237` (`SBOSA20A`, §7.6.1.14 Table 7-18 p.27 vs Table 7-1 p.16). | Compare readback against `!= 0x3580` (target value) rather than `== 0x7FFF`. | High |
| N2 | **Note** | `U_CMP_MID` | Pin 7 (`2OUT`) / `FAULT_N` | `parts.csv` notes still describe `U_CMP_MID` as 'open outputs wired to MID_OK (P59)', whereas `netlist.csv` (correctly per P62) wires pin 1 to `MID_OK` and pin 7 to `FAULT_N`. | `electronics/pdn/parts.csv` vs `electronics/pdn/netlist.csv` and `DECISIONS.md` P62. | Update the `parts.csv` notes string to match P62. | High |
| N3 | **Note** | `U_CHOP_REF` | Pin 3 (`*`) | Pin 3 of `LM4040AIM3X-2.5` is left unconnected. Floating is permitted, but TI explicitly recommends connecting pin 3 to the anode (`PWR_GND`) in high-switching-noise environments such as a braking chopper. | TI `LM4040-N` (`SNOS633N`, Rev N, Aug 2025, §4 Table 4-1 footnote 2 p.4). | Tie pin 3 to `PWR_GND` on the next layout edit. | High |
| N4 | **Note** | `R_FUSE_BRAKE`, `R_BRK_PD_1`, `LED_FUSE_BRAKE` | `BRAKE_FEED`, `FLED_BRAKE`, `BRAKE_POS` | `parts.csv` notes cite `0.57 mA` LED current at `58.86 V`; with `F_BRAKE` open and `Q_CHOP` off, `R_FUSE_BRAKE` (`100 kΩ`) and `R_BRK_PD_1` (`100 kΩ`) are in series (`200 kΩ`), giving `0.28 mA` at `58.8 V` (`0.13 mA` at `28 V`). Also `NCD0805R1` is rated `-30` to `+85 °C` vs the board's `-40 °C` survival spec. | NationStar `NCD0805R1` (`FGH/BD-0053.01-21B`, p.1: `T_OPR = -30..+85 °C`). `electronics/pdn/netlist.csv`. | Update the note; keep or switch to a `-40 °C`-rated 0805 LED if cold-soak survival matters. | High |
| N5 | **Note** | `U_PDN_IO_EXP` | Pin 7 (`P3`/`FAULT_N`), pin 12 (`P7`/`PWR_GND`), pin 13 (`INT`) | `TCA9534` P-ports are push-pull (inputs at POR). If firmware ever configures `P7` or `P3` as an output driven high, `P7` shorts `VCC` to `PWR_GND` (`> 50 mA` `I_OH` abs max) and `P3` fights `FAULT_N` open-drain safety fault drivers. Leaving open-drain `INT` (pin 13) unconnected is acceptable when unused. | TI `TCA9534` (`SCPS197D`, Rev D, Oct 2017, §5 p.4 and §6.1 p.5). | Keep configuration register bits for `P1, P2, P3, P5, P6, P7` permanently set to `1` (input) in firmware; optionally add a `10 kΩ` series resistor on `P7` or leave `P7` pulled to ground through `10 kΩ` in a future revision. | High |
| N6 | **Note** | `SW_ONBOARD_ARM`, `SW_ONBOARD_MASTER_PWR`, `J_ESTOP`, `J_MASTER_PWR` | `ESTOP_LOOP_L`, `ARM_LOOP_B`, `LOOP_SENSE`, `MASTER_CONTACT`, `BTN_LED` | `SK12D07VG3` is a make-before-break (shorting) switch; sliding `SW_ONBOARD_ARM` momentarily grounds `ESTOP_LOOP_L` through `20 kΩ` (`2.9 mA` max, harmless), and `SW_ONBOARD_MASTER_PWR` pin 1 is open (harmless). On D104 cross-plugging: pressing an illuminated power button plugged into `J_ESTOP` while armed applies ~`15 V` reverse across the external button's LED through `20 kΩ` (arming remains safely blocked, but the button's internal LED may be damaged). | Shou Han `SK12D07VG3` drawing p.4 (`SCHEMATIC (SHORTING)`). `electronics/pdn/netlist.csv`. | Document the illuminated-button cross-plug caveat in the wiring guide; no board change needed. | High |
| N7 | **Note** | `U_BUCK_5V`, `R_BLEED_1`, `R_BLEED_2` | `U_BUCK_5V` pad 9 (`EP`/`PWR_GND`), `VBUS_MOTOR` | Earlier readiness audit (`pdn-findings.md` S3) found zero thermal vias in `U_BUCK_5V` pad 9 on the rev A routed board; `pdn-pads.csv` predates rev B, so verify 4–6 filled ground vias in pad 9 on the rev B routed layout. Also `R_BLEED_1/2` (`FRC2512F6801TS`, `6.8 kΩ 1 W`) dissipate `0.51 W` each at `58.8 V` (`62%` of derated `0.82 W` at `85 °C`, `86%` at `105 °C`). | TI `LM5017` (`SNVS783K`, Table 5-1 p.3: 'Solder to the system ground plane'). Fojan `FRC` series (`1 W` at `70 °C`). | Confirm 4–6 thermal vias in `U_BUCK_5V` pad 9 before generating rev B fabrication files. | High |

## Per-Subsystem Pin-by-Pin Review

### BATIN — Battery input: fuse, clamp, ideal diode (22 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **D_TVS_IN_1** | `SMDJ60CA` (C42394438) | `D_SMC` | 1 | Terminal 1 (bidir) | `VBAT_RAW` | OK |
|  |  |  | 2 | Terminal 2 (bidir) | `PWR_GND` | OK |
| **D_TVS_IN_2** | `SMDJ60CA` (C42394438) | `D_SMC` | 1 | Terminal 1 (bidir) | `VBAT_RAW` | OK |
|  |  |  | 2 | Terminal 2 (bidir) | `PWR_GND` | OK |
| **J_BAT_MID** | `SM04B-GHS-TB(LF)(SN)` (C189895) | `JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal` | 1 | Pin 1 | `BAT_MID_IN` | OK |
|  |  |  | 2 | Pin 2 | `BAT_ID` | OK |
|  |  |  | 3 | Pin 3 | `(no connect)` | OK (unused pin 3 open by D104 keying) |
|  |  |  | 4 | Pin 4 | `(no connect)` | OK (unused pin 4 open by D104 keying) |
|  |  |  | MP | Solder tabs (x2) | `(no connect)` | OK |
| **U_IDEAL_DIODE** | `LM5050MKX-1/NOPB` (C473393) | `TSOT-23-6` | 1 | VS | `ID_VS` | OK (see R1: C_ID_VS returns to ID_GND instead of PWR_GND) |
|  |  |  | 2 | GND | `ID_GND` | Risk R1: missing D1 Schottky from ID_GND to IN for reverse polarity |
|  |  |  | 3 | OFF | `ID_GND` | OK |
|  |  |  | 4 | IN | `VBAT_RAW` | Risk R1: pulled below ID_GND (-0.3 V abs max) on reverse battery without D1 |
|  |  |  | 5 | GATE | `ID_GATE` | OK |
|  |  |  | 6 | OUT | `VBAT_PROT` | Risk R1: no unidirectional clamp on VBAT_PROT when pdn2 is unplugged |
| **D_ID_GND** | `SS210` (C14996) | `D_SMA` | 1 | Cathode | `PWR_GND` | OK |
|  |  |  | 2 | Anode | `ID_GND` | OK |
| **Q_ID_1** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `ID_GATE_Q1` | OK |
|  |  |  | 2 | Source (pins 2–8) | `VBAT_RAW` | OK |
|  |  |  | 3 | Drain (tab) | `VBAT_PROT` | OK |
| **Q_ID_2** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `ID_GATE_Q2` | OK |
|  |  |  | 2 | Source (pins 2–8) | `VBAT_RAW` | OK |
|  |  |  | 3 | Drain (tab) | `VBAT_PROT` | OK |
| **C_PROT_BULK** | `PA100V220M12X17` (C54915544) | `CP_Radial_D12.5mm_P5.00mm` | 1 | Anode (+) | `VBAT_PROT` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **Q_ID_3** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `ID_GATE_Q3` | OK |
|  |  |  | 2 | Source (pins 2–8) | `VBAT_RAW` | OK |
|  |  |  | 3 | Drain (tab) | `VBAT_PROT` | OK |

- **Non-polarized passives & posts (13 parts):** `P_BAT_PLUS`/`P_BAT_MINUS` (`board:LINK_M5_STANDOFF`, M5 posts, 12 stitch vias), `C_RAW_HF`, `C_ID_VS`, `C_PROT_HF` (`100 nF 100 V X7R` 0805 `CL21B104KCFNNNE` `C28233` — rated `100 V` > `96.8 V` TVS clamp), `C_PROT_1..4` (`4.7 µF 100 V X7R` 1210 `FS32X475K101EGG` `C381466` — rated `100 V`; LCSC stock `0`, see **R10**), `R_ID_VS` (`100 Ω 1%` 0603 `C22775`, `< 1 mW` normal), `R_ID_G1..3` (`10 Ω 1%` 0603 `C22859`, gate damping for `Q_ID_1..3`). All LCSC numbers and footprints match.

**Verdict: Partially meets goal (Risk R1, R5, R10).** Forward ideal-diode conduction and reverse-current blocking (`Q_ID_1..3` `HYG015N10NS1TA` source on `VBAT_RAW`, drain on `VBAT_PROT`, `0.5 mΩ` combined, `3.6 W` at `60 A` / `5.0 W` at `100 A`) and `J_BAT_MID` (4-pin keyed, normal `BAT_MID_IN <= 21 V` within JST GH `50 V` rating) are wired correctly. However, reverse-battery protection omits TI's `D1` Schottky across `LM5050-1` `ID_GND`→`IN`, returns `C_ID_VS` to `ID_GND` instead of `PWR_GND`, and lacks a unidirectional clamp on `VBAT_PROT` (**R1**). Input clamp `SMDJ60CA` (`96.8 V` at `31 A`) leaves the known `85 V` `INA237` gap open (**R5** / P08).

### HOTSWAP — Shunt and hot-swap FETs (25 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **R_SHUNT** | `ASR-M-5-0.2F` (C6075495) | `SHUNT_ASR5_KELVIN` | 1 | I+ (left main) | `VBAT_PROT` | OK |
|  |  |  | 2 | S+ (left Kelvin) | `HS_VIN_KELVIN` | OK |
|  |  |  | 3 | S- (right Kelvin) | `HS_SENSE_KELVIN` | OK |
|  |  |  | 4 | I- (right main) | `HS_DRAIN_NODE` | OK |
| **U_HOTSWAP** | `TPS48111LQDGXRQ1` (C17558994) | `VSSOP-19_DGX0019A` | 1 | EN/UVLO | `SYS_PWR_EN` | Risk R8: SYS_PWR_EN reaches ~15.5–16.2 V hot at 14S (>15 V rec max, <20 V abs max) |
|  |  |  | 2 | INP_G | `PWR_GND` | OK |
|  |  |  | 3 | INP | `DONE` | OK (DONE clamped <=16.4 V by D_LOOP, <20 V abs max; see R8) |
|  |  |  | 4 | FLT_T | `(no connect)` | OK (unused open-drain warning output left open) |
|  |  |  | 5 | FLT_I | `FAULT_N` | OK |
|  |  |  | 6 | GND | `PWR_GND` | OK |
|  |  |  | 7 | IMON | `PWR_GND` | OK |
|  |  |  | 8 | IWRN | `HS_IWRN` | OK |
|  |  |  | 9 | TMR | `HS_TMR` | OK |
|  |  |  | 10 | DIODE | `PWR_GND` | OK |
|  |  |  | 20 | VS | `HS_VS` | OK |
|  |  |  | 19 | ISCP | `HS_ISCP` | OK |
|  |  |  | 18 | CS+ | `HS_CSP` | OK |
|  |  |  | 17 | CS- | `HS_CSN` | OK |
|  |  |  | 15 | PU | `HS_GATE_COMMON` | OK |
|  |  |  | 14 | PD | `HS_GATE_COMMON` | OK |
|  |  |  | 13 | SRC | `VBUS_MOTOR` | OK |
|  |  |  | 12 | BST | `HS_BST` | OK |
|  |  |  | 11 | G | `(no connect)` | OK (unused precharge G output left open per SLUSEE5E Table 5-1) |
| **Q_HS_1** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `HS_GATE_Q1` | OK |
|  |  |  | 2 | Source (pins 2–8) | `VBUS_MOTOR` | OK |
|  |  |  | 3 | Drain (tab) | `HS_DRAIN_NODE` | OK |
| **Q_HS_2** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `HS_GATE_Q2` | OK |
|  |  |  | 2 | Source (pins 2–8) | `VBUS_MOTOR` | OK |
|  |  |  | 3 | Drain (tab) | `HS_DRAIN_NODE` | OK |
| **D_VBUS_NEG** | `MBRB30150CT` (C3874016) | `TO-263-3_TabPin2` | 1 | Anode 1 | `PWR_GND` | OK |
|  |  |  | 2 | Cathode (pin 2 & tab) | `VBUS_MOTOR` | OK |
|  |  |  | 3 | Anode 2 | `PWR_GND` | OK |
| **Q_HS_3** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `HS_GATE_Q3` | OK |
|  |  |  | 2 | Source (pins 2–8) | `VBUS_MOTOR` | OK |
|  |  |  | 3 | Drain (tab) | `HS_DRAIN_NODE` | OK |

- **Non-polarized passives (19 parts):** `C_HS_VIN`, `C_HS_KP`, `C_HS_KN` (`100 nF 100 V X7R` 0805 `C28233`), `R_HS_VS` (`100 Ω` 0603 `C22775`, `τ = 10 µs`), `R_HS_KP`/`R_HS_KN` (`4.7 Ω` 0603 `C23164`, `τ = 0.47 µs` nominal), `R_HS_SET` (`100 Ω 0.1%` RT0603 `C122970`), `R_HS_IWRN` (`47 kΩ 0.1%` RT0603 `C326725`), `R_HS_ISCP` (`2.0 kΩ 1%` 0603 `C22975`), `R_HS_TMR` (`39 kΩ 1%` 0603 `C23153`), `C_HS_TMR_1..4` (`4 × 47 µF 10 V X7R` 1210 `CL32B476KPJNNWE` `C2932479`, rated `10 V` on `<= 1.3 V` timer node), `C_HS_BST`/`C_HS_BST2` (`2 × 1 µF 50 V X5R` 0603 `C15849`, rated `50 V` on `11.6–13.0 V` bootstrap; total `~1.0–1.4 µF` effective covers `~0.7 µC` for 3× `HYG015` with `< 0.5 V` droop), `R_HS_G1..3` (`120 Ω 1%` 0603 `C22787`). All LCSC numbers and footprints match (note `board:Infineon_PG-HSOF-8-1` has 44 windowed `F.Paste` apertures, resolving earlier audit item S2).

**Verdict: Meets goal (with Risk R8 on `EN/UVLO` headroom).** Recomputed from `TPS48111-Q1` (`SLUSEE5E` §6.5, §8.3.3 Eq. 6 & Eq. 11):
- **Overcurrent threshold (`I_OC`):** Eq. 6 gives `V_SNS_WRN = 11.9 × 100 / 47000 = 25.32 mV` (`126.6 A` across `0.2 mΩ`; scaling Table 6.5 `30.6 mV` at `39.7 kΩ` gives `25.85 mV` / `129.2 A`). Bias drops across `R_HS_KP`/`R_HS_KN` (`4.7 Ω`: `~274 µA` on `KP` minus `183 µA` on `CS-` = `+0.43 mV`) shift `I_OC` up by `+2.1 A` to **`~129–131 A` nominal (`~113–145 A` worst case)**, matching P58.
- **Short-circuit threshold (`I_SC`):** Eq. 11 gives `V_SC = (2000 + 464) × 15.6 µA = 38.44 mV` (`192.2 A` nom, `160–229 A` before `R_KP`/`R_KN` bias; `+1.0 mV` / `+5 A` with `R_KP`/`R_KN` -> **`~165–234 A`**), clearing the overload band and staying below the `242 A` SOA budget.
- **Overload timer & latch (`t_OC`, `t_FLT`):** With `4 × 47 µF = 188 µF` and `R_HS_TMR = 39 kΩ`, `R × I_TMR_min = 2.85 V > 1.30 V` (`V_TMR_OC` max) so the timer always reaches trip, while `R × I_TMR_FLT_max = 0.129 V < 0.15 V` (`V_TMR_LOW` min) guaranteeing hardware latch-off even without the external latch. Typical time to `FLT_I` (`1.1 V`, which also clears `LATCH_X` via `FAULT_N`) is **`3.09 s`**, and to `V_TMR_OC` (`1.2 V`) is **`3.45 s`** (`~1.6–5.8 s` across tolerance/temp, matching P36).
- **Unused pins & ratings:** `INP_G`, `IMON`, `DIODE` grounded; `G`, `FLT_T` open; `PU` tied to `PD`; `D_VBUS_NEG` (`MBRB30150CT`) clamps negative `VBUS_MOTOR` transients. Only concern is `SYS_PWR_EN` exceeding `EN/UVLO`'s `15 V` recommended max when hot at 14S (**R8**).

### SEQ — Arm loop, precharge sequencer, undervoltage, midpoint check (94 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **D_LOOP** | `1SMA4744A` (C19077482) | `D_SMA` | 1 | Cathode | `ESTOP_LOOP_A` | Risk R7/R8: 15.8 V + tempco; 25 C leakage spec only (5 uA at 11.4 V) |
|  |  |  | 2 | Anode | `PWR_GND` | OK |
| **SW_ONBOARD_ARM** | `SK12D07VG3` (C431547) | `SK12D07VG3` | 1 | Throw 1 | `ESTOP_LOOP_L` | OK (Note N6: shorting switch briefly pulls ESTOP_LOOP_L to GND via 20 kOhm, harmless) |
|  |  |  | 2 | Common | `ARM_LOOP_B` | OK |
|  |  |  | 3 | Throw 2 | `PWR_GND` | OK |
|  |  |  | SH | Frame tabs (x2) | `PWR_GND` | OK |
| **J_ESTOP** | `SM03B-GHS-TB(LF)(SN)` (C514175) | `JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal` | 1 | Pin 1 | `ARM_LOOP_B` | OK |
|  |  |  | 2 | Pin 2 | `LOOP_SENSE` | OK |
|  |  |  | 3 | Pin 3 | `(no connect)` | OK (unused pin 3 open by D104; Note N6 on cross-plugged illuminated button) |
|  |  |  | MP | Solder tabs (x2) | `(no connect)` | OK |
| **Q_UV_14S** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `MODE14` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `UV_14S_SW` | OK |
| **U_CMP_MID** | `LM2903BIDR` (C2869804) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | 1OUT | `MID_OK` | OK |
|  |  |  | 2 | 1IN- | `REF25` | OK |
|  |  |  | 3 | 1IN+ | `MID_SNS` | OK |
|  |  |  | 4 | GND | `PWR_GND` | OK |
|  |  |  | 5 | 2IN+ | `TOP_SNS` | OK |
|  |  |  | 6 | 2IN- | `REF25` | OK |
|  |  |  | 7 | 2OUT | `FAULT_N` | OK (Note N2: parts.csv notes still say MID_OK; netlist correctly wires FAULT_N per P62) |
|  |  |  | 8 | VCC | `+5V_PRI` | OK |
| **U_REF** | `REF3425IDBVR` (C187836) | `SOT-23-6` | 1 | GND_F | `PWR_GND` | OK |
|  |  |  | 2 | GND_S | `PWR_GND` | OK |
|  |  |  | 3 | EN | `+5V_PRI` | OK |
|  |  |  | 4 | IN | `+5V_PRI` | OK |
|  |  |  | 5 | OUT_S | `REF25` | Risk R2: C_REF 100 nF X7R drops to ~75 nF over tol/temp (<0.1 uF min stable C_L) |
|  |  |  | 6 | OUT_F | `REF25` | Risk R2: see pin 5 |
| **Q_WIN_END** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `DONE_G` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `WIN_END` | OK |
| **Q_ARM** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `ARM_LOOP_B` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `CW_SW` | OK |
| **U_CMP_A** | `LM2903BIDR` (C2869804) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | 1OUT | `FAULT_N` | OK |
|  |  |  | 2 | 1IN- | `REF25` | OK |
|  |  |  | 3 | 1IN+ | `HS_UVLO_NODE` | Risk R7: true running low corner 24.96 V (10S) / 32.47 V (13S), below 2.50 V/cell |
|  |  |  | 4 | GND | `PWR_GND` | OK |
|  |  |  | 5 | 2IN+ | `VCW` | OK |
|  |  |  | 6 | 2IN- | `WIN_TH` | OK |
|  |  |  | 7 | 2OUT | `WIN` | OK |
|  |  |  | 8 | VCC | `+5V_PRI` | OK |
| **U_CMP_B** | `LM2903BIDR` (C2869804) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | 1OUT | `RUN_B` | OK |
|  |  |  | 2 | 1IN- | `PR_SNS` | OK |
|  |  |  | 3 | 1IN+ | `REF25` | OK |
|  |  |  | 4 | GND | `PWR_GND` | OK |
|  |  |  | 5 | 2IN+ | `LATCH_X` | OK |
|  |  |  | 6 | 2IN- | `REF25` | OK |
|  |  |  | 7 | 2OUT | `DONE` | OK |
|  |  |  | 8 | VCC | `+5V_PRI` | OK |
| **U_CMP_C** | `LM2903BIDR` (C2869804) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | 1OUT | `FAULT_N` | OK |
|  |  |  | 2 | 1IN- | `OV_DIV` | OK |
|  |  |  | 3 | 1IN+ | `REF25` | OK |
|  |  |  | 4 | GND | `PWR_GND` | OK |
|  |  |  | 5 | 2IN+ | `REF25` | OK |
|  |  |  | 6 | 2IN- | `MID_OK` | OK |
|  |  |  | 7 | 2OUT | `MODE14` | OK |
|  |  |  | 8 | VCC | `+5V_PRI` | OK |
| **D_SET** | `1N4148W` (C81598) | `D_SOD-123` | 1 | Cathode | `LATCH_X` | OK |
|  |  |  | 2 | Anode | `RUN_B` | OK |
| **D_CLR** | `1N4148W` (C81598) | `D_SOD-123` | 1 | Cathode | `FAULT_N` | OK |
|  |  |  | 2 | Anode | `LATCH_X` | OK |
| **Q_V5_OK** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `+5V_PRI` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `V5_KILL` | OK |
| **Q_V5_KILL** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `V5_KILL` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `DONE` | OK |
| **Q_OV_14S** | `2N7002DW-7-F` (C83571) | `SOT-363_SC-70-6` | 1 | S1 | `PWR_GND` | OK |
|  |  |  | 2 | G1 | `MODE14` | OK |
|  |  |  | 3 | D2 | `OV_LOW` | OK |
|  |  |  | 4 | S2 | `PWR_GND` | OK |
|  |  |  | 5 | G2 | `DONE` | OK |
|  |  |  | 6 | D1 | `OV_LOW` | OK |
| **D_IDZ** | `1SMA4744A` (C19077482) | `D_SMA` | 1 | Cathode | `ID_OPEN` | OK |
|  |  |  | 2 | Anode | `PWR_GND` | OK |
| **Q_UV_14SB** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `ID_OPEN` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `UV_14SB_SW` | OK |
| **Q_MID_OFF** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `ID_OPEN` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `MID_SNS` | OK |
| **Q_PR** | `MMBT5401` (C8326) | `SOT-23` | 1 | Base | `PR_B` | OK |
|  |  |  | 2 | Emitter | `PR_E` | OK |
|  |  |  | 3 | Collector | `PR_C` | OK |
| **Q_TOP** | `LBSS84LT1G` (C8492) | `SOT-23` | 1 | Gate | `TOP_G` | OK |
|  |  |  | 2 | Source | `TOP_X` | OK |
|  |  |  | 3 | Drain | `TOP_SNS` | OK |
| **D_TOP** | `BZT52C33` (C19077419) | `D_SOD-123` | 1 | Cathode | `TOP_VB` | Risk R6: +27.4 to +33.4 mV/C tempco pushes TOP_VCC past 36 V hot |
|  |  |  | 2 | Anode | `PWR_GND` | OK |
| **Q_TOPN** | `MMBT5551` (C2145) | `SOT-23` | 1 | Base | `TOP_VB` | OK |
|  |  |  | 2 | Emitter | `TOP_VCC` | OK |
|  |  |  | 3 | Collector | `VBAT_PROT` | OK |
| **Q_TOPS** | `MMBT5401` (C8326) | `SOT-23` | 1 | Base | `TOP_SWB` | OK |
|  |  |  | 2 | Emitter | `VBAT_PROT` | OK |
|  |  |  | 3 | Collector | `TOP_SWC` | OK |
| **Q_TOPG** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `SYS_PWR_EN` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `TOP_SWD` | OK |
| **U_TOP** | `LM358BIDR` (C1850238) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | OUT1 | `TOP_G` | OK |
|  |  |  | 2 | IN1- | `TOP_X` | OK |
|  |  |  | 3 | IN1+ | `TOP_INP` | OK |
|  |  |  | 4 | V- | `PWR_GND` | OK |
|  |  |  | 5 | IN2+ | `PWR_GND` | OK |
|  |  |  | 6 | IN2- | `TOP_SPARE` | OK |
|  |  |  | 7 | OUT2 | `TOP_SPARE` | OK |
|  |  |  | 8 | V+ | `TOP_VCC` | Risk R6: TOP_VCC reaches ~36.0–36.7 V at 85–105 C (>36 V rec max, <40 V abs max) |
| **Q_LWEAK** | `2N7002DW-7-F` (C83571) | `SOT-363_SC-70-6` | 1 | S1 | `LW_MID` | OK |
|  |  |  | 2 | G1 | `PRS_G` | OK |
|  |  |  | 3 | D2 | `LW_MID` | OK |
|  |  |  | 4 | S2 | `PWR_GND` | OK |
|  |  |  | 5 | G2 | `MODE14` | OK |
|  |  |  | 6 | D1 | `FAULT_N` | OK |

- **Non-polarized passives (67 parts):** 24× Vishay `TNPW0603` `0.1%` thin-film resistors (`10 kΩ` `C844890` ×15, `13.7 kΩ` `C2075559` ×3, `100 kΩ` `C844888` ×6; `125 mW`, `75 V`, `25 ppm/K`, `0.38%` stability basis verified against doc 28758); 5× Yageo `RT0603` `0.1%` (`R_OV_TOP` `100 kΩ`, `R_OV_BOT` `4.7 kΩ`, `R_CW_DIS` `300 kΩ`, `R_WTH_T` `240 kΩ`, `R_WTH_B` `150 kΩ`; `100 mW`, `75 V`, `1.26%` stability basis); 26× UNI-ROYAL `0603WAF` `1%` (`100 mW`, `75 V`, `3.65%` stability basis); 12× MLCCs (`C_CMP_MID`, `C_CMP_A`, `C_OV`, `C_ID`, `C_REF_IN`, `C_REF`, `C_TOP_V` `100 nF 50 V X7R` `C14663`; `C_PR` `10 nF 50 V X7R` `C57112` [stock 0, **R10**]; `C_MID` `1 µF 50 V X5R` `C15849`; `C_UV_FILT`, `C_TOP` `4.7 µF 25 V X5R` `C1779`; `C_WIN` `10 µF 50 V X5R` `C13585`). Voltage and power stresses are all within ratings (`R_LOOP_1/2` dissipate at most `50 mW` each at `58.8 V` vs `125 mW` rating—note `PRECISE.md` calls the divider dissipation 'microwatts', though `50 mW` is still under the `110 mW` endurance test load; `R_PR_E` dissipates `11 mW` because `Q_PR` saturates when `VBUS_MOTOR = 0 V`; `C_TOP` sees `9.6 V` at `58.8 V` open-mid and `15.8 V` at `96.8 V` clamp vs `25 V` rating; `C_TOP_V` sees `<= 36.7 V` vs `50 V`). **Exception:** `C_REF` (`100 nF`) drops below `REF3425`'s `0.1 µF` minimum (**R2**).

**Verdict: Meets functional logic; thin margins on R2, R6, R7, R8.** Independent recomputations from the exact netlist:
- **Whole-pack UVLO (`U_CMP_A` half 1, `REF3425 ±0.15%`, `LM2903B ±4 mV / -50 nA`, true `LATCH_X = 5.2–6.2 V`, `R_ARM_PD ±3.65%`):**
  - `10S running`: **`25.29 V` nom (`24.96–25.73 V`)** — `revb.py` reported `25.07–25.81 V` (**R7**).
  - `10S start`: **`26.61 V` nom (`26.23–27.11 V`)** (agrees closely with `26.28–27.05 V`).
  - `13S running`: **`32.92 V` nom (`32.47–33.46 V`)** — `revb.py` reported `32.59–33.55 V` (**R7**).
  - `13S start`: **`34.57 V` nom (`34.06–35.19 V`)**.
  - `14S running`: **`41.01 V` nom (`40.19–41.95 V`)**; `14S start`: **`43.01 V` nom (`42.10–44.06 V`)**, reliably blocking a full `42.0 V` 10S pair.
- **Per-pack weak guards (`U_CMP_MID`, `U_TOP`, `Q_TOP`, `Q_LWEAK`):**
  - Lower pack (`203.33 kΩ + 1 kΩ` adapter over `50 kΩ`): **`12.717 V` nom (`12.590–12.835 V`)**, inside `12.500–12.917 V` (`C_MID` `τ = 40 ms` nom).
  - Upper pack (`70 kΩ` over `13.7 kΩ`, `U_TOP` negative feedback verified: P-MOSFET source follower to `IN1-`): **`12.774 V` nom (`12.626–12.919 V`)**, at `2 mV` above `12.917 V` only at stacked extreme corners (`C_TOP` `τ = 64 ms` nom). `U_TOP` supply `TOP_VCC` has headroom (`>= 31.5 V` at `33.5 V` pack vs `V_CM_max = 29.5 V >> 21 V`), turns off completely in storage via `Q_TOPS`/`Q_TOPG`, but exceeds `36 V` recommended max at `85–105 °C` (**R6**). `Q_LWEAK` stops the motors on a weak lower pack with middle wire present (`PRS_G >= 5.0 V` at `MID = 12.5 V`) and stays off when open-wire (`TOP_G <= 0.1 V`).
- **Over-voltage cutoff (`U_CMP_C` half 1):** `12S–14S` **`63.67 V` nom (`61.70–65.56 V`)** (safely above `58.8 V` and below `66.7 V` TVS knee); `10S start` **`46.73 V` nom (`45.07–48.46 V`)** (accepts `42 V` 10S, rejects `50.4 V` 12S; bypassed once `DONE` turns on `Q_OV_14S` half 2).
- **555-form arm window (`U_CMP_A` half 2, `Q_ARM`, `Q_WIN_END`):** **`2.867 s` nom (`1.945–3.558 s`)**; minus `32 ms` `C_UV_FILT` delay gives **`1.913 s` min** (`1.20×` slowest `1.594 s` precharge) and **`3.56 s` max** (`< 3.66 s` `Q_PCH` shorted-rail SOA limit). Re-arm from empty: **`4.76 s` nom (`3.16–6.03 s`)**. `Q_WIN_END` terminates `VCW` in `~6–10 ms` after `DONE` rises (`>> 15 µs` `Q_HS` turn-on) so faults inside the window latch off immediately. `Q_V5_OK`/`Q_V5_KILL` pull `DONE` low whenever `+5V_PRI` dies.

### PRECHARGE — Precharge switch and resistors (12 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **Q_PCH** | `IPB017N10N5LFATMA1` (C3289286) | `TO-263-7_TabPin8` | 1 | Gate | `PCH_GATE_Q` | OK |
|  |  |  | 2 | Source | `VBUS_MOTOR` | OK |
|  |  |  | 3 | Source | `VBUS_MOTOR` | OK |
|  |  |  | 4 | Drain | `PCH_DRAIN` | OK |
|  |  |  | 5 | Source | `VBUS_MOTOR` | OK |
|  |  |  | 6 | Source | `VBUS_MOTOR` | OK |
|  |  |  | 7 | Source | `VBUS_MOTOR` | OK |
|  |  |  | 8 | Drain (tab) | `PCH_DRAIN` | OK |
| **U_PCH_LIMIT** | `TPS2490DGSR` (C139631) | `VSSOP-10_3x3mm_P0.5mm` | 1 | EN | `WIN` | OK |
|  |  |  | 2 | VREF | `PCH_REF` | OK |
|  |  |  | 3 | PROG | `PCH_PROG` | OK |
|  |  |  | 4 | TIMER | `PCH_TIMER` | OK |
|  |  |  | 5 | GND | `PWR_GND` | OK |
|  |  |  | 6 | PG | `(no connect)` | OK (unused open-drain PG left open) |
|  |  |  | 7 | OUT | `PCH_OUT` | OK |
|  |  |  | 8 | GATE | `PCH_GATE` | OK |
|  |  |  | 9 | SENSE | `PCH_SENSE` | OK |
|  |  |  | 10 | VCC | `VBAT_PROT` | OK |
| **D_PCH_OUT** | `BAT46W` (C7420332) | `D_SOD-123` | 1 | Cathode | `PCH_OUT` | OK |
|  |  |  | 2 | Anode | `PWR_GND` | OK |

- **Non-polarized passives (9 parts):** `R_PCH_CS` (`1.0 Ω 1% 5 W` wirewound pulse-rated `PAC500001008FAC000` `C1366639`, Vishay doc 28731), `R_PCH_SENSE` (`1 kΩ 1% 2 W` pulse-rated 2512 `CRGP2512F1K0` `C2075482`), `R_PCH_SENSE_TOP` (`47 Ω 1%` 0603 `C23182` — LCSC stock `0`, see **R10**; during a `Q_PCH` short it sees `56 mA` / `0.15 W` for `~5 ms`, and `VCC - SENSE` reaches `2.64 V`, within `TPS2490` `100 V` pin ratings), `R_PCH_PROG` (`47 kΩ 1%` 0603 `C25819` — matches `SLVS503F` §7.3.7 p.12 strap value), `R_PCH_G` (`10 Ω 1%` 0603 `C22859`), `R_PCH_OUT` (`560 Ω 1%` 0603 `C23204`), `C_PCH_IN` (`100 nF 100 V X7R` 0805 `C28233`), `C_PCH_TIMER`/`C_PCH_TIMER_2` (`2 × 22 µF 25 V X5R` 1206 `C12891`). All LCSC numbers and footprints match.

**Verdict: Meets goal (watch R10 stock on `R_PCH_SENSE_TOP`).** Recomputed from `TPS2490` (`SLVS503F` §6.5 p.6, §7.3.7 p.12):
- **Current limit (below ~40 V `V_DS`):** `47 / 1047 = 0.04489` attenuation, `V_SENSE = 45–55 mV` minus `I_SENSE × 44.9 Ω` (`0.34–0.90 mV`) gives **`1.11 A` nom (`0.91–1.33 A`)** (matches `0.92–1.30 A` in notes).
- **Power limit (above ~40 V `V_DS`):** `V_PROG = 3.9–4.1 V ± 5 µA × 47 kΩ`, `V_CL = 17–33 mV` (`±32%`); slow-corner ramp (`1.58 s` closed form / `1.45 s` SPICE) fits inside the `1.913 s` min effective arm window.
- **Fault timer (`44 µF`):** **`7.04 s` nom (`3.53–14.43 s` across `I_TMR = 15–34 µA`, `V_TMR = 3.9–4.1 V`, X5R `-30/+20%`)** (conservative `2.19 s` min if extra DC bias at `4 V` is applied), always backing up the `3.56 s` max arm window. `D_PCH_OUT` (`BAT46W`) + `R_PCH_OUT` (`560 Ω`) protect `OUT` (`-1 V` min rating) during negative `VBUS_MOTOR` kicks.

### MOTORBUS — Motor bus bulk capacitors, clamp, bleed (8 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **C_VBUS_BULK_1** | `PA100V47M8X11` (C49233039) | `CP_Radial_D8.0mm_P3.50mm` | 1 | Anode (+) | `CORE_CAP_DAMPED` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **D_TVS_VBUS_1** | `SMDJ60CA` (C42394438) | `D_SMC` | 1 | Terminal 1 (bidir) | `VBUS_MOTOR` | OK |
|  |  |  | 2 | Terminal 2 (bidir) | `PWR_GND` | OK |
| **C_VBUS_BULK_2** | `PA100V47M8X11` (C49233039) | `CP_Radial_D8.0mm_P3.50mm` | 1 | Anode (+) | `CORE_CAP_DAMPED` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_VBUS_BULK_3** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `CORE_CAP_DAMPED` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **D_TVS_VBUS_2** | `SMDJ60CA` (C42394438) | `D_SMC` | 1 | Terminal 1 (bidir) | `VBUS_MOTOR` | OK |
|  |  |  | 2 | Terminal 2 (bidir) | `PWR_GND` | OK |

- **Non-polarized passives (3 parts):** `R_BLEED_1`/`R_BLEED_2` (`6.8 kΩ 1% 1 W` 2512 `FRC2512F6801TS` `C7467344`; `3.4 kΩ` combined, `0.51 W` each at `58.8 V` — `62%` of derated `0.82 W` at `85 °C`, see **N7**), `R_CORE_DAMP` (`0.05 Ω 1% 1 W` 1206 `HoYH1206-1W-50mR-1%` `C601088`). All LCSC numbers and footprints match.

**Verdict: Meets goal (within known D88 distributed-bank assumptions).** Core reservoir is `47 + 47 + 22 = 116 µF` 100 V polymer (`30 mΩ` ESR each -> `10 mΩ` parallel) damped by `R_CORE_DAMP` (`50 mΩ`). Bleed time constant on the `5.32 mF` max full-robot capacitance is `3.4 kΩ × 5.32 mF = 18.1 s` (`58.8 V → 10 V` in **`32.0 s`**; on-board-only `~350 µF` bleeds in `< 2.1 s`). All three polarized polymer capacitors have `+` on `CORE_CAP_DAMPED` and `-` on `PWR_GND`, and `D_TVS_VBUS_1/2` clamp `VBUS_MOTOR` symmetrically.

### LIMB — Link to breakout6 (3 parts)

_No multi-pin or polarized two-pin parts in this subsystem._

- **Power link pads (3 parts):** `P_OUT_PLUS` (`VBUS_MOTOR`), `P_OUT_MINUS` (`PWR_GND`), `P_OUT_MINUS_2` (`PWR_GND`), all `board:LINK_M5_STANDOFF` (`5.3 mm` center drill, `14 mm` pad, 12× `0.6 mm` stitch vias). No CAN on this board (D74).

**Verdict: Meets goal.** Exact 1-to-1 match with `electronics/pdn/breakout6` (`P_IN_PLUS -> VBUS_MOTOR`, `P_IN_MINUS -> PWR_GND`, `P_IN_MINUS_2 -> PWR_GND`).

### CHOPPER — Braking chopper (66 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **U_CHOP_COMP** | `LM2903BIDR` (C2869804) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | 1OUT | `CHOP_N` | OK |
|  |  |  | 2 | 1IN- | `BK_OUT` | OK |
|  |  |  | 3 | 1IN+ | `REF_CHOP` | OK |
|  |  |  | 4 | GND | `PWR_GND` | OK |
|  |  |  | 5 | 2IN+ | `REF_CHOP` | OK |
|  |  |  | 6 | 2IN- | `VBUS_SNS` | OK |
|  |  |  | 7 | 2OUT | `CHOP_N` | OK |
|  |  |  | 8 | VCC | `VCHOP` | OK |
| **D_VCHOP** | `1SMA4744A` (C19077482) | `D_SMA` | 1 | Cathode | `VCHOP_Z` | OK |
|  |  |  | 2 | Anode | `PWR_GND` | OK |
| **Q_VCHOP** | `BCP56-16` (C41375109) | `SOT-223-3_TabPin2` | 1 | Base | `VCHOP_Z` | Risk R4: V_EB reaches ~14.3 V (>5.0 V V_EBO) when VBUS_MOTOR drops fast |
|  |  |  | 2 | Collector (pin 2 & tab 4) | `VBUS_MOTOR` | Risk R4: V_CE reaches 82.5–96.8 V (>80 V V_CEO) during SMDJ60CA clamp |
|  |  |  | 3 | Emitter | `VCHOP` | Risk R4: C_VCHOP 10 uF holds emitter at 14.3 V during VBUS collapse |
| **U_CHOP_DRV** | `UCC27517DBVR` (C99395) | `SOT-23-5` | 1 | VDD | `VCHOP` | OK |
|  |  |  | 2 | GND | `PWR_GND` | OK |
|  |  |  | 3 | IN+ | `VCHOP` | OK |
|  |  |  | 4 | IN- | `CHOP_N` | OK |
|  |  |  | 5 | OUT | `CHOP_DRV_OUT` | OK |
| **Q_CHOP** | `HYG015N10NS1TA` (C2979263) | `Infineon_PG-HSOF-8-1` | 1 | Gate (pin 1) | `CHOPPER_GATE` | OK |
|  |  |  | 2 | Source (pins 2–8) | `PWR_GND` | OK |
|  |  |  | 3 | Drain (tab) | `BRAKE_DRAIN` | OK |
| **D_BRAKE_FREEWHEEL** | `MBRB30150CT` (C3874016) | `TO-263-3_TabPin2` | 1 | Anode 1 | `BRAKE_DRAIN` | OK |
|  |  |  | 2 | Cathode (pin 2 & tab) | `BRAKE_POS` | OK |
|  |  |  | 3 | Anode 2 | `BRAKE_DRAIN` | OK |
| **J_BRAKE_DUMP** | `KF950-9.5-2P` (C475106) | `KF950-9.5-2P` | 1 | Terminal 1 | `BRAKE_POS` | OK |
|  |  |  | 2 | Terminal 2 | `BRAKE_DRAIN` | OK |
| **U_CHOP_REF** | `LM4040AIM3X-2.5/NOPB` (C111866) | `SOT-23` | 1 | Cathode (+) | `REF_CHOP` | OK |
|  |  |  | 2 | Anode (-) | `PWR_GND` | OK |
|  |  |  | 3 | * (float or anode) | `(no connect)` | OK (Note N3: allowed to float, but TI recommends tying to anode near switching noise) |
| **Q_LED_CHOP** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `CHOP_DRV_OUT` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `CHOP_LED_SINK` | OK |
| **XF_BRAKE_1** | `T508` (C41355742) | `FUSE_CLIP_ATO_L` | 1 | Leg 1 | `BRAKE_FEED` | OK |
|  |  |  | 2 | Leg 2 | `BRAKE_FEED` | OK |
| **XF_BRAKE_2** | `T508` (C41355742) | `FUSE_CLIP_ATO_R` | 1 | Leg 1 | `BRAKE_POS` | OK |
|  |  |  | 2 | Leg 2 | `BRAKE_POS` | OK |
| **LED_FUSE_BRAKE** | `NCD0805R1` (C84256) | `LED_0805_2012Metric` | 1 | Cathode | `BRAKE_POS` | OK (Note N4: 0.28 mA idle open-fuse current, not 0.57 mA; rated -30 to +85 C) |
|  |  |  | 2 | Anode | `FLED_BRAKE` | OK |
| **D_FUSE_BRAKE** | `1N4148W` (C81598) | `D_SOD-123` | 1 | Cathode | `FLED_BRAKE` | OK |
|  |  |  | 2 | Anode | `BRAKE_POS` | OK |
| **C_BRAKE_BULK_1** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_2** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_3** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_4** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_5** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_6** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_7** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_8** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_9** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **C_BRAKE_BULK_10** | `PA100V22M6X9` (C49233038) | `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (+) | `BRAKE_POS` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **Q_BK** | `DMMT5401-7-F` (C154733) | `SOT-23-6` | 1 | C1 | `BK_B` | OK |
|  |  |  | 2 | B1 | `BK_B` | OK |
|  |  |  | 3 | B2 | `BK_B` | OK |
|  |  |  | 4 | C2 | `BK_K` | OK |
|  |  |  | 5 | E2 | `BK_E2` | OK |
|  |  |  | 6 | E1 | `BK_E1` | OK |
| **Q_BKC** | `DMMT5401-7-F` (C154733) | `SOT-23-6` | 1 | C1 | `BK_X` | OK |
|  |  |  | 2 | B1 | `BK_X` | OK |
|  |  |  | 3 | B2 | `BK_X` | OK |
|  |  |  | 4 | C2 | `BK_C` | OK |
|  |  |  | 5 | E2 | `BK_K` | OK |
|  |  |  | 6 | E1 | `BK_B` | OK |
| **D_BK_RAW** | `1N4148W` (C81598) | `D_SOD-123` | 1 | Cathode | `BK_E1` | OK |
|  |  |  | 2 | Anode | `BK_RAWF` | OK |
| **D_BK_BUS** | `1N4148W` (C81598) | `D_SOD-123` | 1 | Cathode | `BK_N2` | OK |
|  |  |  | 2 | Anode | `BK_BUSF` | OK |
| **Q_BK_SINK** | `MMBT5551` (C2145) | `SOT-23` | 1 | Base | `REF_CHOP` | OK |
|  |  |  | 2 | Emitter | `BK_S` | OK |
|  |  |  | 3 | Collector | `BK_X` | OK |

- **Non-polarized passives & fuse body (38 parts):** `F_BRAKE` (user-fitted `30 A 58 V` ATO blade, no netlist pads); `L_BRAKE_FEED` (`1.5 µH 27 A / 45 A sat` `TMPC1265HP-1R5MG-D` `C357270`), `R_BRAKE_DAMP` (`0.15 Ω 2 W 1%` 2512 `C2924565`); `R_CB_T1` (`100 kΩ 0.1%` RT0603 `C122538`), `R_CB_T2` (`12 kΩ 1%` 0603 `C22790`), `R_CB_B` (`4.7 kΩ 0.1%` RT0603 `C513565`), `C_CB`/`C_CB_2` (`2 × 330 pF 50 V C0G 5%` `C1664`), `R_CHOP_HYS` (`5.1 MΩ 1%` `C13320`) + `R_CHOP_HYS_2` (`1 MΩ 1%` `C22935`); `R_VZ`/`R_VZ2` (`2 × 10 kΩ 1% 0.25 W` 1206 `C17902`, `51 mW` each at `60 V`), `R_CHOP_G` (`20 Ω 1% 0.25 W` 1206 `C17955`), `R_BRAKE_SNUB` (`10 Ω 1% 0.25 W` 1206 `C17903`), `C_BRAKE_SNUB` (`1 nF 2 kV X7R` 1206 `C9196`), `R_BK_C` (`10 kΩ 1% 0.25 W` 1206 `C17902`, `0.23 W` max pack-absent fault), `R_FUSE_BRAKE`/`R_BRK_PD_1` (`100 kΩ 1% 0.25 W` 1206 `C17900`); 14× 0603 `1%` resistors (`R_CHOP_PULLUP`, `R_CHOP_LEDPU`, `R_CHOP_REF`, `R_BK_E` `680 Ω`, `R_BK_K1/K2` `100 kΩ`, `R_BK_S` `1.8 kΩ`, `R_BK_L` `2.4 kΩ`, `R_BK_HYS` `33 kΩ`, `R_RAW_BLEED` `330 kΩ`, `R_BK_FR/FB` `22 Ω`); 7× MLCCs (`C_VCHOP` `10 µF 50 V X5R`, `C_DRV_DEC1`/`C_CHOP_REF` `100 nF 50 V X7R`, `C_BK` `1 nF 50 V X7R`, `C_BK_FR`/`C_BK_FB` `100 nF 100 V X7R`, `C_BRAKE_HF_1/2` `4.7 µF 100 V X7R` [stock 0, **R10**]). All LCSC numbers and footprints match.

**Verdict: Meets functional braking goal (with Risk R4 on `Q_VCHOP` and R10 on `C_BRAKE_HF_1/2`).** Recomputed from netlist and datasheets:
- **Relative trigger (`Q_BK`/`Q_BKC` `DMMT5401`, `Q_BK_SINK`, `R_BK_E = 680 Ω`, `R_BK_L = 2.4 kΩ`, `R_BK_HYS = 33 kΩ`):** Bias sink `I_1 = (2.5 - 0.65)/1.8 kΩ = 1.03 mA`. Trigger current (`CHOP_DRV_OUT = 0 V`) `I_trig = 2.5/2.4k + 2.5/33k = 1.117 mA` -> **`ΔV_trig = 0.762 V` nominal** above `VBAT_RAW`; release current (`CHOP_DRV_OUT = 14.3 V`) `I_rel = 2.5/2.4k - 11.8/33k = 0.684 mA` -> **`ΔV_rel = 0.455 V` nominal**, hysteresis **`0.307 V` nominal** (positive feedback verified; `U_CHOP_COMP` pulls `CHOP_N` low -> `UCC27517` inverting `IN-` drives `CHOP_DRV_OUT` high -> `Q_CHOP` on).
- **Fixed backup (`R_CB_T1 + R_CB_T2 = 112 kΩ` over `R_CB_B = 4.7 kΩ`, `LM4040A ±0.9%`, `6.1 MΩ` hysteresis):** Trigger **`62.07 V` nom (`59.84–64.47 V`)**, release **`59.59–64.20 V`** — safely above a full `58.8 V` 14S pack at every corner.
- **Blocking & startup:** `D_BK_RAW` and `D_BK_BUS` (`1N4148W`, `75 V` DC / `100 V` peak) with `R_BK_K1/K2` (`100 kΩ`) prevent reverse E–B breakdown on `Q_BK`; `VCHOP` stays off until `VBUS_MOTOR` rises, and `UCC27517` UVLO (`3.70–4.65 V`) holds `Q_CHOP` off during startup. **Watch R4** (`Q_VCHOP` `V_CEO`/`V_EBO`), **N3** (`U_CHOP_REF` pin 3), and **N4** (`LED_FUSE_BRAKE`).

### AUX — 5 V buck, master switch, link to board 2 (58 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **C_PROT_DAMP** | `ERE1KM331W25OT` (C383057) | `CP_Radial_D12.5mm_P5.00mm` | 1 | Anode (+) | `VBAT_AUX` | OK |
|  |  |  | 2 | Cathode (-) | `PWR_GND` | OK |
| **D_MSTR** | `1SMA4744A` (C19077482) | `D_SMA` | 1 | Cathode | `MASTER_SRC` | Risk R8: 15.8 V + tempco drives SYS_PWR_EN above TPS48111 15 V rec max |
|  |  |  | 2 | Anode | `PWR_GND` | OK |
| **SW_ONBOARD_MASTER_PWR** | `SK12D07VG3` (C431547) | `SK12D07VG3` | 1 | Throw 1 | `(no connect)` | OK (unused RUN throw open; LOCK throw grounds SYS_PWR_EN) |
|  |  |  | 2 | Common | `SYS_PWR_EN` | OK |
|  |  |  | 3 | Throw 2 | `PWR_GND` | OK |
|  |  |  | SH | Frame tabs (x2) | `PWR_GND` | OK |
| **J_MASTER_PWR** | `SM03B-GHS-TB(LF)(SN)` (C514175) | `JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal` | 1 | Pin 1 | `MASTER_CONTACT` | OK |
|  |  |  | 2 | Pin 2 | `BTN_LED` | OK |
|  |  |  | 3 | Pin 3 | `PWR_GND` | OK |
|  |  |  | MP | Solder tabs (x2) | `(no connect)` | OK |
| **U_BUCK_5V** | `LM5017MRX/NOPB` (C34355) | `SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm` | 1 | RTN | `PWR_GND` | OK |
|  |  |  | 2 | VIN | `VBAT_AUX` | OK |
|  |  |  | 3 | UVLO | `SYS_PWR_EN` | OK |
|  |  |  | 4 | RON | `BUCK5_RON` | OK |
|  |  |  | 5 | FB | `BUCK5_FB` | Risk R3: valley-regulated +5V_PRI reaches 5.55 V worst case (>5.5 V rec max of INA237/TCA9534) |
|  |  |  | 6 | VCC | `BUCK5_VCC` | OK |
|  |  |  | 7 | BST | `BUCK5_BST` | OK |
|  |  |  | 8 | SW | `BUCK5_SW` | OK |
|  |  |  | 9 | EP (RTN) | `PWR_GND` | OK (Note N7: verify 4–6 ground thermal vias in EP on rev B routed PCB) |
| **J_LINK_PWR** | `XT30PW(2+2)-M.G.B` (C19268030) | `XT30PW-2P2-M` | 1 | Power 1 | `VBAT_AUX` | OK |
|  |  |  | 2 | Power 2 | `PWR_GND` | OK |
|  |  |  | 3 | Signal 1 | `ESTOP_LOOP_L` | OK |
|  |  |  | 4 | Signal 2 | `ESTOP_LOOP_A` | OK |
| **J_LINK_SIG** | `SM05B-GHS-TB(LF)(SN)` (C189896) | `JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal` | 1 | Pin 1 | `AUX_EN` | OK |
|  |  |  | 2 | Pin 2 | `PWR_GND` | Risk R9: 30 AWG ground carries up to 0.56 A parallel return; check INA237 V_IL margin |
|  |  |  | 3 | Pin 3 | `PDN_PRI_I2C_SDA` | OK |
|  |  |  | 4 | Pin 4 | `PDN_PRI_I2C_SCL` | OK |
|  |  |  | 5 | Pin 5 | `+5V_LINK` | OK |
|  |  |  | MP | Solder tabs (x2) | `(no connect)` | OK |
| **Q_PCOFF** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `PC_OFF_G` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `SYS_PWR_EN` | OK |
| **Q_PCOFF_BLK** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `DONE` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `PC_OFF_G` | OK |
| **D_AUX_OFF** | `1N4148W` (C81598) | `D_SOD-123` | 1 | Cathode | `SYS_PWR_EN` | OK |
|  |  |  | 2 | Anode | `AUX_EN` | OK |
| **XF_AUX_1** | `T508` (C41355742) | `FUSE_CLIP_ATO_L` | 1 | Leg 1 | `VBAT_PROT` | OK |
|  |  |  | 2 | Leg 2 | `VBAT_PROT` | OK |
| **XF_AUX_2** | `T508` (C41355742) | `FUSE_CLIP_ATO_R` | 1 | Leg 1 | `VBAT_AUX` | OK |
|  |  |  | 2 | Leg 2 | `VBAT_AUX` | OK |
| **U_OFF_CMP** | `LM2903BIDR` (C2869804) | `SOIC-8_3.9x4.9mm_P1.27mm` | 1 | 1OUT | `BUTTON_FB` | OK |
|  |  |  | 2 | 1IN- | `BUTTON_RC` | OK |
|  |  |  | 3 | 1IN+ | `OFF_REF` | OK |
|  |  |  | 4 | GND | `PWR_GND` | OK |
|  |  |  | 5 | 2IN+ | `OFF_REF` | OK |
|  |  |  | 6 | 2IN- | `BUTTON_FB` | OK |
|  |  |  | 7 | 2OUT | `BUTTON_HOLD_N` | OK |
|  |  |  | 8 | VCC | `+5V_PRI` | OK |
| **Q_OFF_SENSE** | `2N7002DW-7-F` (C83571) | `SOT-363_SC-70-6` | 1 | S1 | `PWR_GND` | OK |
|  |  |  | 2 | G1 | `BUTTON_SENSE` | OK |
|  |  |  | 3 | D2 | `BUTTON_DIS` | OK |
|  |  |  | 4 | S2 | `PWR_GND` | OK |
|  |  |  | 5 | G2 | `BUTTON_SENSE` | OK |
|  |  |  | 6 | D1 | `BUTTON_PRESSED` | OK |
| **Q_OFF_HOLD** | `MMBT5401` (C8326) | `SOT-23` | 1 | Base | `OFF_HOLD_BASE` | OK |
|  |  |  | 2 | Emitter | `MASTER_SRC` | OK |
|  |  |  | 3 | Collector | `SYS_PWR_EN` | OK |
| **D_OFF_EDGE** | `1N4148WS` (C2128) | `D_SOD-323` | 1 | Cathode | `BUTTON_EDGE` | OK |
|  |  |  | 2 | Anode | `OFF_HOLD_GATE` | OK |
| **D_OFF_HELD** | `1N4148WS` (C2128) | `D_SOD-323` | 1 | Cathode | `BUTTON_HOLD_N` | OK |
|  |  |  | 2 | Anode | `OFF_HOLD_GATE` | OK |
| **D_BTN_LED** | `1N4148WS` (C2128) | `D_SOD-323` | 1 | Cathode | `BTN_LED` | OK |
|  |  |  | 2 | Anode | `BTN_LED_A` | OK |

- **Non-polarized passives & fuse body (40 parts):** `F_AUX` (user-fitted `20 A 58 V` ATO blade, no netlist pads); `L_BUCK5` (`100 µH 1.35 A / 1.5 A sat` `SMDRH105R-101MT` `C10168` on `board:IND_CDRH105`); 26× 0603 `1%` resistors (`R_MSTR` `39 kΩ` dissipates `51 mW` at `58.8 V` vs `82 mW` derated at `85 °C`; `R_RON` `220 kΩ` sees `58.8 V` < `75 V`; `R_LINK5_1..4` `100 Ω` form `200 || 200 = 100 Ω` current-limited feed); 12× MLCCs (`C_AUX_1/2` `4.7 µF 100 V X7R` [stock 0, **R10**], `C_AUX_HF` `100 nF 100 V X7R`, `C_B5_VCC`/`C_BTN_EDGE`/`C_BTN_FILTER` `1 µF 50 V X5R`, `C_B5_BST` `10 nF 50 V X7R` [stock 0, **R10**], `C_RIP` `3.3 nF 50 V X7R`, `C_RAC`/`C_OFF_BYP` `100 nF 50 V X7R`, `C_B5_OUT1/2` `2 × 22 µF 25 V X5R`, `C_BTN_TIME` `10 µF 50 V X5R`). All LCSC numbers and footprints match (note `board:XT30PW-2P2-M` already has `1.0 mm` drills on pads 3–4, resolving earlier audit item S1).

**Verdict: Meets functional goals (with Risk R3 on `+5V_PRI` high corner, R8 on `D_MSTR`, R9 on link I2C ground return, and R10 on stock).** Recomputed from netlist and datasheets:
- **5 V buck (`LM5017`, `SNVS783K`):** `f_SW = 5.06 / (9e-11 × 220 kΩ) = 256 kHz`; `t_ON(58.8 V) = 374 ns` (`>> 100 ns` min); `ΔI_L(58.8 V) = 0.20 A` p-p (far below `1.35 A` inductor rating and `0.7 A` min IC current limit); Type-3 ripple at `FB` is `35.4 mV` at `25 V` and `40.6 mV` at `58.8 V` (cleanly above `25 mV` min). However, valley regulation (`1.225 V + ~20 mV`) puts `+5V_PRI` at **`5.15 V` nom (`4.76–5.55 V` on stability basis)** (**R3**).
- **Master button & soft-off latch (`U_OFF_CMP`, `Q_OFF_HOLD`, `Q_OFF_SENSE`, `Q_PCOFF`, `Q_PCOFF_BLK`):** Falling-edge start via `C_BTN_EDGE` latches `Q_OFF_HOLD` on once `+5V_PRI` rises (`OFF_REF = 10/22 × 5V = 2.30 V`). Long-press hardware off charges `C_BTN_TIME` (`10 µF`) through `R_OFF_MOTOR` (`1 MΩ`) to `10/22` of `+5V_PRI` in **`6.06 s` nom (`~4.1–8.0 s` over tolerance/temp)**, pulls `BUTTON_FB` low, and drops `SYS_PWR_EN` even if software is frozen. Software off via `P4` (`PC_OFF`) is gated by `Q_PCOFF_BLK` (`DONE`), so software cannot kill master power while motors are armed. Service switch `SW_ONBOARD_MASTER_PWR` in `LOCK` hard-grounds `SYS_PWR_EN`.
- **Link to `pdn2` (`AUX_EN`, `+5V_LINK`):** At `25 V` battery, `MASTER_SRC` is `6.86 V` running (`6.07 V` pressed), and `R_AUX_EN` (`100 kΩ`) into `pdn2`'s `R_BUCK_EN + R_BUCK_EN_PD` (`1 kΩ + 47 kΩ`) delivers **`2.12 V` nom (`>= 1.66 V` worst case)** on `BUCK_EN` — safely above `LM5146` (`1.26 V` max) and `TPS48111` (`1.20 V` max) thresholds; `D_AUX_OFF` pulls `AUX_EN` down immediately on shutdown. `+5V_LINK` drops at most `~0.54 V` across `100 Ω` (`5.4 mA` max load on `pdn2` + I2C pull-ups), keeping I2C high (`>= 4.22 V`, idle `4.76 V`) well above `TCA9534` `0.7 × VCC` (`3.54–3.82 V`).

### MONITOR — Current, temperature, IO and indicators (35 parts)

| Ref | MPN (LCSC) | Footprint | Pad | Datasheet Pin | Net | Status |
|---|---|---|---|---|---|---|
| **U_PDN_INA238** | `INA237AIDGSR` (C2864837) | `VSSOP-10_3x3mm_P0.5mm` | 1 | A1 | `PWR_GND` | OK |
|  |  |  | 2 | A0 | `PWR_GND` | OK |
|  |  |  | 3 | ALERT | `FAULT_N` | OK (Note N1: TEMP_LIMIT reset readback is 0x7FF0, not 0x7FFF) |
|  |  |  | 4 | SDA | `PDN_PRI_I2C_SDA` | Risk R9: V_IL max 0.40 V tight across shared link ground return |
|  |  |  | 5 | SCL | `PDN_PRI_I2C_SCL` | Risk R9: V_IL max 0.40 V tight across shared link ground return |
|  |  |  | 6 | VS | `+5V_PRI` | Risk R3: +5V_PRI worst case 5.55 V vs 5.5 V rec max |
|  |  |  | 7 | GND | `PWR_GND` | OK |
|  |  |  | 8 | VBUS | `VBAT_PROT` | Risk R5: 85 V abs max vs 96.8 V SMDJ60CA clamp (open item P08) |
|  |  |  | 9 | IN- | `INA_IN_MINUS_FILT` | Risk R5: 85 V abs max vs 96.8 V SMDJ60CA clamp (open item P08) |
|  |  |  | 10 | IN+ | `INA_IN_PLUS_FILT` | Risk R5: 85 V abs max vs 96.8 V SMDJ60CA clamp (open item P08) |
| **Q_DONE_SNS** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `DONE_G` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `DONE_SNS` | OK |
| **Q_SOFT_DISARM** | `2N7002` (C8545) | `SOT-23` | 1 | Gate | `PDN_SOFT_DISARM_GATE` | OK |
|  |  |  | 2 | Source | `PWR_GND` | OK |
|  |  |  | 3 | Drain | `FAULT_N` | OK |
| **LED_VBUS** | `KT-0603R` (C2286) | `LED_0603_1608Metric` | 1 | Cathode | `PWR_GND` | OK |
|  |  |  | 2 | Anode | `LED_VBUS_A` | OK |
| **LED_CHOP** | `KT-0603R` (C2286) | `LED_0603_1608Metric` | 1 | Cathode | `CHOP_LED_SINK` | OK |
|  |  |  | 2 | Anode | `LED_CHOP_A` | OK |
| **LED_5V** | `KT-0603R` (C2286) | `LED_0603_1608Metric` | 1 | Cathode | `PWR_GND` | OK |
|  |  |  | 2 | Anode | `LED_5V_A` | OK |
| **LED_MASTER** | `KT-0603R` (C2286) | `LED_0603_1608Metric` | 1 | Cathode | `LED_M_K` | OK |
|  |  |  | 2 | Anode | `LED_M_A` | OK |
| **Q_LED_M** | `MMBT5551` (C2145) | `SOT-23` | 1 | Base | `LED_M_B` | OK |
|  |  |  | 2 | Emitter | `PWR_GND` | OK |
|  |  |  | 3 | Collector | `LED_M_K` | OK |
| **U_PDN_IO_EXP** | `TCA9534PWR` (C783615) | `TSSOP-16_4.4x5mm_P0.65mm` | 1 | A0 | `+5V_PRI` | OK |
|  |  |  | 2 | A1 | `PWR_GND` | OK |
|  |  |  | 3 | A2 | `PWR_GND` | OK |
|  |  |  | 4 | P0 | `PDN_SOFT_DISARM_GATE` | OK |
|  |  |  | 5 | P1 | `CHOP_LED_SINK` | OK |
|  |  |  | 6 | P2 | `DONE_SNS` | OK |
|  |  |  | 7 | P3 | `FAULT_N` | OK (Note N5: push-pull P3 on FAULT_N; firmware must keep as input) |
|  |  |  | 8 | GND | `PWR_GND` | OK |
|  |  |  | 9 | P4 | `PC_OFF` | OK |
|  |  |  | 10 | P5 | `MODE14` | OK |
|  |  |  | 11 | P6 | `BUTTON_PRESSED` | OK |
|  |  |  | 12 | P7 | `PWR_GND` | OK (Note N5: push-pull P7 tied to PWR_GND; firmware must keep as input) |
|  |  |  | 13 | INT | `(no connect)` | OK (unused open-drain INT left open) |
|  |  |  | 14 | SCL | `PDN_PRI_I2C_SCL` | OK |
|  |  |  | 15 | SDA | `PDN_PRI_I2C_SDA` | OK |
|  |  |  | 16 | VCC | `+5V_PRI` | Risk R3: +5V_PRI worst case 5.55 V vs 5.5 V rec max |

- **Non-polarized passives & test pads (26 parts):** 9× `TP_*` (`TestPoint_Pad_D1.5mm`); 14× 0603 `1%` resistors (`R_INA_FILT_P/N` `10 Ω`, `R_DONE_T` `1 MΩ`, `R_DONE_PU`/`R_SOFT_DISARM_PU` `10 kΩ`, `R_PDN_PRI_SDA_PU`/`SCL_PU` `4.7 kΩ`, `R_LED_VBUS_1/2` & `R_LED_M1/2` `22 kΩ` [`37 mW` each at `58.8 V`], `R_LED_CHOP` `2.2 kΩ`, `R_LED_5V` `4.7 kΩ`, `R_LED_MB` `220 kΩ`); 3× `100 nF 50 V X7R` 0603 MLCCs (`C_INA_DIFF`, `C_INA_VS`, `C_IOX`). All LCSC numbers and footprints match.

**Verdict: Meets goal (with Risk R3, R5, R9 and Notes N1, N5).** I2C addresses are confirmed conflict-free across the entire supervisor bus: `INA237` = **`0x40`** (`A1=A0=GND`), `TCA9534` = **`0x21`** (`A2=A1=GND, A0=+5V_PRI`), `pdn2` `TMP1075` = **`0x4A`**, and `logic` `U_RECOVERY` = **`0x22`** (`A1=+3V3, A0=A2=GND`). Power-up / MCU-off defaults are fail-safe: `TCA9534` POR sets all P-ports high-Z inputs, so `R_SOFT_DISARM_PU` pulls `P0` high -> `Q_SOFT_DISARM` pulls `FAULT_N` low (motors inhibited until supervisor explicitly drives `P0` low); `R_PCOFF_PD` pulls `P4` low (no spurious power-off); `Q_DONE_SNS` safely isolates `DONE` behind `1 MΩ` (`R_DONE_T`). Note `INA237` `VBUS`/`IN±` `85 V` gap (**R5**), `V_IL = 0.40 V` margin (**R9**), `TEMP_LIMIT` reset value `0x7FF0` (**N1**), and push-pull `P3`/`P7` firmware rule (**N5**).

### CAN — Retired on this board (0 parts)

_No multi-pin or polarized two-pin parts in this subsystem._

**Verdict: Meets goal.** Empty by design (D74, D81); motor CAN and its supply reside on the logic board.

### MOUNT — Mounting and heatsink holes (13 parts)

_No multi-pin or polarized two-pin parts in this subsystem._

- **Parts (13):** `C_PE_YCAP` (`1 nF 2 kV X7R` 1206 `1206B102K202NT` `C9196`, `PWR_GND` to `CHASSIS_PE`), `H_HEATSINK_M3_1..4` (`MountingHole_3.2mm_M3_Pad` on `CHASSIS_PE`), `H_MOUNT_1..8` (`MountingHole_3.2mm_M3`, unplated, no connect).

**Verdict: Meets goal.** Heatsink mounting pads share `CHASSIS_PE`, AC-coupled to `PWR_GND` via `1 nF 2 kV` `C_PE_YCAP`, keeping the heatsink isolated at DC from `PWR_GND` (SELV system `<= 60 V`).

## Interfaces and Whole-Netlist Audit

### Board-to-Board and Cable Interfaces

| Connector | Mating Target | Pin Mapping Check | Signal Levels & Pull-Ups | Power & Ground Return |
|---|---|---|---|---|
| `J_LINK_PWR` (`XT30PW(2+2)-M.G.B`) | `pdn2` `J_LINK_PWR` (pin-n-to-pin-n cable) | `1:VBAT_AUX`, `2:PWR_GND/GND`, `3:ESTOP_LOOP_L↔LINK_LOOP`, `4:ESTOP_LOOP_A↔LINK_LOOP` (`pdn2` shorts 3–4). **Exact match.** | Loop carries `~7–15 V` (`<= 3 mA`); unplugging opens arm loop immediately. | `16 AWG` (`20 A` `F_AUX`), `2-Ø2.0 mm` power drills and `2-Ø1.0 mm` signal drills (`S1` resolved). |
| `J_LINK_SIG` (`SM05B-GHS-TB`) | `pdn2` `J_LINK_SIG` (straight GH 5 cable, 30 AWG) | `1:AUX_EN`, `2:PWR_GND/GND`, `3:PDN_PRI_I2C_SDA`, `4:PDN_PRI_I2C_SCL`, `5:+5V_LINK`. **Exact match.** | `AUX_EN` `100 kΩ` into `pdn2` `1k+47k` gives `1.66–4.92 V` on `BUCK_EN` (OK). I2C: `4.7 kΩ` to `+5V_LINK` on `pdn`, `BSS138` level-shifter on `pdn2`, `2.2 kΩ` to `+3V3` on `logic`. `V_OH >= 4.22 V` (OK vs `TCA9534` `0.7×VCC`); `V_IL = 0.40 V` on `INA237` is tight (**R9**). | `30 AWG` ground parallels `16 AWG` XT30 return (`<= 0.56 A` at `15 A`, within `1 A` GH contact). `+5V_LINK` limited by `100 Ω` (`<= 50 mA` dead short). |
| `P_OUT_PLUS`, `P_OUT_MINUS`, `P_OUT_MINUS_2` | `breakout6` `P_IN_PLUS`, `P_IN_MINUS`, `P_IN_MINUS_2` | `VBUS_MOTOR` + 2× `PWR_GND` on `board:LINK_M5_STANDOFF`. **Exact match.** | Power only (no CAN, D74). | Dual ground return posts reduce loop inductance and ground bounce. |
| `J_BAT_MID` (`SM04B-GHS-TB`) | Battery adapter (`BAT_MID` via `1 kΩ 1 W`, `BAT_ID`) | `1:BAT_MID_IN`, `2:BAT_ID`, `3:NC`, `4:NC`. 4-pin keying prevents mating with 3-pin `J_ESTOP`/`J_MASTER_PWR`. | `BAT_MID_IN <= 21 V` normal (`<= 50 V` GH rating); `BAT_ID` pulled up to `+5V_PRI` via `100 kΩ` and clamped by `D_IDZ` (`15 V`) via `100 kΩ` (safe if shorted to `VBAT+`). | Return is `P_BAT_MINUS` (`PWR_GND`). |
| `J_ESTOP` & `J_MASTER_PWR` (`SM03B-GHS-TB`) | External E-stop loop / momentary power button + lamp | `J_ESTOP`: `1:ARM_LOOP_B`, `2:LOOP_SENSE`, `3:NC`. `J_MASTER_PWR`: `1:MASTER_CONTACT`, `2:BTN_LED`, `3:PWR_GND`. | Cross-plugging E-stop into `J_MASTER_PWR` blocked by `D_BTN_LED`; button in `J_ESTOP` stays disarmed (see **N6** on illuminated button LED). | Button ground on pin 3; E-stop loop floating dry contact. |
| `J_BRAKE_DUMP` (`KF950-9.5-2P`) | External brake resistor (`>= 2.2 Ω`) | `1:BRAKE_POS`, `2:BRAKE_DRAIN`. Screw terminal keyed by pitch/type from all plugs. | `0–65 V` PWM up to `~11.5 kHz`, `<= 30 A` (`F_BRAKE`). | Rated `300 V / 30 A` (Cixi Kefa Rev A), `2.0 mm` drills for `1.3 × 0.8 mm` pins. |

### Whole-Netlist Checks (157 Nets)

- **Single-pin nets:** `0` found (every named net has degree `>= 2`).

- **Power nets & sources:** All power rails (`VBAT_RAW`, `VBAT_PROT`, `VBAT_AUX`, `VBUS_MOTOR`, `BRAKE_FEED`, `BRAKE_POS`, `+5V_PRI`, `+5V_LINK`, `VCHOP`, `REF25`, `REF_CHOP`, `TOP_VCC`, `MASTER_SRC`) have valid, verified sources and ground returns.

- **Output contention:** None in hardware. All shared signal buses (`FAULT_N`, `CHOP_N`, `DONE`, `WIN`, `RUN_B`, `MID_OK`, `MODE14`, `PDN_PRI_I2C_SDA`, `PDN_PRI_I2C_SCL`) use open-drain/open-collector drivers with pull-ups to the proper voltage domains. **Caveat N5:** `TCA9534` `P3` (`FAULT_N`) and `P7` (`PWR_GND`) are push-pull pins that default to inputs at POR and must stay configured as inputs in firmware.

- **Floating inputs:** `0` found. Every IC input pin, comparator input, op-amp input (`U_TOP` spare half 2 tied as unity-gain follower to `PWR_GND`), and MOSFET gate has a defined DC bias path in all operating and unpowered states.

- **Unconnected pins:** All 21 unconnected rows in `netlist.csv` (`U_HOTSWAP` `FLT_T`, `G`; `U_PCH_LIMIT` `PG`; `U_PDN_IO_EXP` `INT`; `U_CHOP_REF` pin 3; connector `NC`/`MP` pins; `SW_ONBOARD_MASTER_PWR` pin 1; unplated mounting holes `H_MOUNT_1..8`) were verified permitted by their datasheets (see **N3** for `U_CHOP_REF` pin 3).

- **Differential pairs / bus polarity:** `R_SHUNT` Kelvin sense (`S+`/`S-`) polarity matches both `U_HOTSWAP` (`CS+`/`CS-`) and `U_PDN_INA238` (`IN+`/`IN-`); I2C `SDA`/`SCL` match pin-for-pin across `pdn`, `pdn2`, and `logic`.

## Unverified Items (Still Open for the Owner)

1. **Rev B routed PCB layout, vias, and JLCPCB CPL rotations:** `electronics/reviews/readiness/data/pdn-pads.csv` predates rev B (88 parts added or changed). This review verified `parts.csv`, `netlist.csv`, `subsystems.csv`, and `lib.pretty/*.kicad_mod`, not a post-rev-B `.kicad_pcb` or CPL file. Before ordering, confirm thermal vias in `U_BUCK_5V` exposed pad (**N7**), Kelvin trace isolation on `R_SHUNT`, and JLCPCB placement rotations for all rev B semiconductors (`U_REF`, `U_TOP`, `Q_TOP`, `Q_BK`, `Q_BKC`, `Q_LWEAK`, `Q_TOPN`, `Q_TOPS`, `Q_TOPG`, `Q_PR`, `Q_WIN_END`, `D_TOP`, `D_BK_RAW`, `D_BK_BUS`, `D_BTN_LED`).

2. **Physical connector polarity and switch throw vs silkscreen:** Amass's `XT30PW(2+2)-M.G.B` drawing does not mark `+`/`-` polarity (pin-n-to-pin-n cable preserves board-to-board polarity regardless, but check moulded `+`/`-` against silkscreen during hand-fit), and `SK12D07VG3` is symmetric end-to-end (verify knob throw direction against `ARMED`/`LOCK` silkscreen on the first part).

3. **Unpublished datasheet corners requiring bench confirmation:** `DMMT5401` `V_BE` matching is specified only at `10 mA` (circuit operates at `~1 mA`), `1SMA4744A` reverse leakage (`5 µA`) is specified only at `25 °C` (`85 °C` leakage shifts UVLO thresholds, **R7**), `TPS2490` power-limit accuracy (`±32%`) is specified only at `V_PROG = 0.9 V` and `2.4 V` (used at `4 V`), actuator total input capacitance (`<= 4 mF` assumed) is unpublished by RobStride, and actual hot-plug surge peak (`P08` / **R5**) depends on physical pack and cable impedance.
