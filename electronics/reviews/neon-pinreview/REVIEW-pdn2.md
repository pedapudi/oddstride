# Critical Pin-by-Pin Review: `pdn2` (Computer Power Board)

**Scope:** All 105 parts (56 unique MPNs / LCSC codes, 56 nets, 329 pad entries) in `electronics/pdn2/parts.csv`, `electronics/pdn2/netlist.csv`, `electronics/pdn2/subsystems.csv`, and `electronics/pdn2/lib.pretty/`, cross-checked against `electronics/pdn/` (motor core) and `electronics/logic/` (logic board). Every IC, transistor, diode, inductor, shunt, polarized capacitor, and connector was verified directly against its manufacturer's datasheet (or LCSC-hosted manufacturer PDF and product photos) and all 56 LCSC numbers were queried against LCSC's live catalog.

---

## 1. Findings Summary

Severity definitions: **Error** (board will not work or will be damaged — must fix before ordering), **Risk** (works only under some conditions, or operating margin/rating is thin or exceeded at design corners), **Note** (documentation mismatch, hygiene, or minor improvement).

| ID | Severity | Part Ref(s) | Pin(s) / Net(s) | What Is Wrong | Evidence | Fix | Sureness |
|---|---|---|---|---|---|---|---|
| **E1** | **Error** | `J_UMBILICAL_PDN` (and `logic:J_UMBILICAL_LOGIC`) | Pads 1 (`+12V_LOGIC`), 2 (`GND`) on `board:XT30PW-F` (and `logic` `board:XT30PW-M`) | **Inverted XT30 polarity on the logic umbilical, opposite to `J_PDN_EXT_XT30` beside it.** On `XT30PW-F20.G.Y` (top view, mating face toward `-y`), the moulded `+` (square side) is at `+x` (`+2.5, 0`) and `-` (chamfered side) is at `-x` (`-2.5, 0`). `J_PDN_EXT_XT30` (`board:XT30PW-F_EXT`) wires `+12V_EXT` to `+x` (correct), but `J_UMBILICAL_PDN` (`board:XT30PW-F`) wires `+12V_LOGIC` to `-x` (moulded `-`) and `GND` to `+x` (moulded `+`). Likewise, `logic:J_UMBILICAL_LOGIC` (`board:XT30PW-M`) wires `+12V_LOGIC` to `+x` (moulded `-` on `XT30PW-M`) and `LOGIC_GND` to `-x` (moulded `+`). Two physically identical yellow `XT30PW-F` outlets on `pdn2` therefore have opposite polarity: swapping the two plugs on `pdn2`, plugging a standard XT30 load into `J_UMBILICAL_PDN`, or plugging a standard XT30 bench supply into `logic:J_UMBILICAL_LOGIC` applies `-12 V` reverse polarity and dead-shorts `+12 V` through the shared Qwiic/USB ground. | Amass `XT30PW-F` Spec V1.2 p. 2 end-view drawing + LCSC C2913282 underside photos; Amass `XT30PW-M` Spec (C431092) p. 3 + LCSC C431092 underside/shroud photos; `electronics/pdn2/lib.pretty/XT30PW-F.kicad_mod` vs `XT30PW-F_EXT.kicad_mod`; `electronics/logic/lib.pretty/XT30PW-M.kicad_mod`. | Change `J_UMBILICAL_PDN` to `board:XT30PW-F_EXT` (or swap pads 1/2 and silk `+`/`-` in `XT30PW-F.kicad_mod` so Pad 1 `+` is at `+2.5, 0`) **and** swap pads 1/2 and silk `+`/`-` in `logic/lib.pretty/XT30PW-M.kicad_mod` so Pad 1 `+` is at `-2.5, 0`. | High |
| **R1** | **Risk** | `Q_I2C_SDA`, `Q_I2C_SCL`, `J_PDN_TELEM_QWIIC`, `J_LINK_SIG`, `U_BUCK_TEMP` (with `pdn:U_PDN_INA238`) | `PDN_I2C_SDA/SCL`, `PDN_PRI_I2C_SDA/SCL`, `J_PDN_TELEM_QWIIC.1` (NC) | **I2C low level at motor-core `INA237` (`0x40`) can exceed `V_IL(max) = 0.40 V`.** Through passive `BSS138` shifters, any driver sinking the bus pulls all three boards' pull-ups in parallel: `2.2 kΩ` (`logic`) + optional `4.7 kΩ` (OLED) + `4.7 kΩ` (`pdn`) = `2.91 mA` nom / `3.25 mA` max (`2.30–2.53 mA` without OLED). At `3.25 mA`, a 3 mA-rated driver (`TMP1075`, `TCA9534`) already sits near `0.40–0.43 V`. Because `J_PDN_TELEM_QWIIC` pin 1 (`GND`) is open on `pdn2`, the `logic` return current (up to `7.5 A`) flows only through the XT30 umbilical (`~20–40 mΩ`), raising `LOGIC_GND` by `+0.15–0.30 V` above `pdn2` `GND`; `pdn2`'s input return (`5.7 A` at `30 V` over `~15 mΩ`) adds `+0.08 V` above `pdn` `PWR_GND`. Total `V_LOW` seen at `INA237` when `XIAO` drives low reaches `0.39–0.59 V`, exceeding `INA237`'s fixed `0.40 V` `V_IL` limit. `pdn2/verify.py` (line 364) checked only against `0.3 × 3.3 V = 0.99 V`. Because firmware requires `INA237` readback to arm and during operation, I2C failures under load can block arming or trigger spurious disarms. | TI `INA237` `SBOSA20A` (May 2022) Section 6.5 p. 6 (`V_IL = 0.4 V` max, `V_IH = 1.2 V` min); TI `TMP1075` `SBOS854F` (Jun 2024) Section 6.5 p. 6 (`V_OL = 0.4 V` @ `3 mA`); R+O `BSS138` Rev 2.1 p. 2. | Increase pull-ups (e.g., `4.7 kΩ` on `logic`, `10 kΩ` on `pdn`, halving sink current while keeping 100 kHz rise time < 1000 ns), minimize XT30 umbilical return resistance, and scope `INA237` `SDA`/`SCL` relative to `pdn` `PWR_GND` at full load; if ground shift still pushes `V_LOW > 0.35 V`, use an active buffer/isolator. | High on `INA237` limit & sink current; medium-high on cable drop |
| **R2** | **Risk** | `U_USBC_EFUSE`, `C_USBC_EN`, `R_USBC_EN_T`, `R_USBC_EN_B`, `Q_OVP_FWD`, `Q_OVP_FWD_2` | `U_USBC_EFUSE.6` (`EN`), net `USBC_EN` | **`12V EXT` eFuse turns on mid-ramp while `Q_OVP_FWD` is still in linear mode.** Unlike `U_LOGIC_EFUSE` (`C_FAN_EN = 22 µF`, delaying enable `142–321 ms` until after `Q_OVP_FWD` finishes ramping), `C_USBC_EN = 10 nF` gives `τ = 0.18 ms`. Because `TMP1075` (non-N) `ALERT` is high-Z when `+3V3_TELEM = 0 V`, `USBC_EN` crosses `V_UVLO(R)` (`1.18–1.23 V`) as soon as `+12V_SUP` hits `6.36–6.65 V`. At the slow gate-ramp corner (`0.482 V/ms`, `24.9 ms` total), `U_USBC_EFUSE` activates at `+12V_SUP ≈ 7.0 V` (`V_DS ≈ 5.0 V`) with `10.3 ms` of linear ramp remaining. `verify.py` (line 509) only checked `Q_OVP_FWD` SOA with `48.4 µF` (`0.105 A`), omitting `12V EXT`. Paralleled OptiMOS 5 FETs do not share in linear mode: pure capacitive charge (`0.84 A`) fits SOA, but a Jetson/L2 boot load (`4.8 A`) or partial fault below `I_LIM` (`7.0 A`) during a warm restart (`T_C = 90 °C`, derated 10 ms SOA at `5 V` ≈ `6.2 A`) exceeds single-FET SOA (`35 W` peak, `179 mJ`). | TI `TPS25982` `SLVSEI3D` (May 2026) Section 6.5 p. 9 (`V_UVLO(R) = 1.18–1.23 V`), Section 6.7 p. 10 (`t_D,ON = 1.24–2.1 ms`); TI `TMP1075` `SBOS854F` p. 25; Infineon `BSC070N10NS5` Rev 2.3 p. 6 Diagram 3 (SOA). | Insert a `1 kΩ` series resistor between `U_BUCK_TEMP.3` (`ALERT`) and `USBC_EN` (limits `ALERT` discharge current to `≤ 2.2 mA < 3 mA` rated `I_OL`, while keeping `V_OL ≤ 0.52 V < 1.08 V` `V_UVLO(F)`), and increase `C_USBC_EN` to `4.7–10 µF` (`125 °C` X7R) so `12V EXT` waits `> 60–140 ms` until `Q_OVP_FWD` is fully enhanced. | High |
| **R3** | **Risk** | `U_CUT_REF`, `C_12V_1`, `C_12V_2`, `C_FAN_EN`, `LED_12V` | `CUT_REF`, `+12V_SUP`, `FAN_EN`, `LED_12V_A` | **Three BOM types are rated only to `+85 °C` on a board modeled at `82.8 °C` (`87.7 °C` at +15% uncertainty, `92 °C` thermal shed, `120.5 °C` peak surface).** `U_CUT_REF` (`LM4040AIM3X-2.5/NOPB`) is Industrial grade `I` (`-40 °C to +85 °C`), yet `verify.py` (line 150) evaluates the OVP stack at `100 °C` and sets `TMP_THIGH = 92 °C`. `C_12V_1`, `C_12V_2`, and `C_FAN_EN` (`CL31A226KAHNNNE`) are X5R (`+85 °C` max) sitting next to the eFuses and `Q_OVP_FWD_2`. `LED_12V` (`KT-0603R`) is rated to `+85 °C`. Exceeding `85 °C` voids `U_CUT_REF`'s `±0.75%` tolerance (which sets both OVP and UVLO) and accelerates X5R capacitance roll-off on the only protected-rail bulk ceramics. | TI `LM4040-N` `SNOS633N` (Aug 2025) Section 5.3 p. 6 (Grade I: `-40 °C to +85 °C`); Samsung `CL31A226KAHNNNE` X5R (`+85 °C`); Kento `KT-0603R` Rev A.0 (`-40 °C to +85 °C`); `pdn2/verify.py` lines 565–577 & `DECISIONS.md` P38. | Replace `U_CUT_REF` with a `125 °C`-rated 2.5 V reference (e.g., `LM4040A25QDBZRQ1` or `REF3425` already on `pdn`; verify SOT-23 pinout and re-run OVP/UVLO stack). Replace `C_12V_1`, `C_12V_2`, `C_FAN_EN` with `125 °C` X7R/X7S capacitors. | High |
| **R4** | **Risk** | `U_OVP` (`TPS48111LQDGXRQ1`) | Pin 18 (`CS+`), Pin 17 (`CS-`), Pin 20 (`VS`) on `BUCK_RAW` | **`CS+` is shorted directly to `CS-` and `VS` without the 50–100 Ω `R_SET` resistor.** In `TPS48111-Q1`'s internal current-sense loop, an op-amp (`-` on `CS+`, `+` on `CS-`) drives an internal NFET sinking current from `CS+` to mirror into `IMON` and `IWRN` (both grounded here). With `R_SET = 0 Ω`, a negative input offset (`V_OS_SET` down to `-200 µV`) drives the NFET open-loop into saturation because sinking current from `CS+` cannot reduce `V(CS+) - V(CS-)`, risking excess idle current/dissipation from `BUCK_RAW` to `GND`. | TI `TPS4811-Q1` `SLUSEE5E` (Apr 2026) Table 5-1 p. 6 ("Connect a 50 - 100Ω resistor across CS+ to the external current sense resistor"), Figure 8-1 p. 16, Section 6.5 p. 9 (`V_OS_SET = ±200 µV`). | Insert a single Basic `100 Ω` 0603 resistor between `BUCK_RAW` and `U_OVP` pin 18 (`CS+`), bounding offset current to `≤ 2 µA`. | Medium-high (internal clamp not published) |
| **R5** | **Risk** | `D_EXT_CLAMP` (and `D_LOGIC_OUT`) | `D_EXT_CLAMP.1` (`+12V_EXT`), `.2` (`GND`); `U_USBC_EFUSE.17–24` (`OUT`) | **`D_EXT_CLAMP` (`B5819W SL`, 1 A SOD-123, `I_FSM = 9 A`) is undersized for `U_USBC_EFUSE` fast-trip inductive spikes.** `U_USBC_EFUSE` fast-trips at `I_SC = 12.3–16.2 A` (peak fault current during the `~1 µs` turn-off can reach `20–30 A` into a shorted cable). `B5819W SL` is rated only `9 A` `I_FSM` (8.3 ms) and `V_F = 0.9 V` already at `3 A`; at `15–25 A` its forward drop can reach `1.5–2.5 V`, pulling `U_USBC_EFUSE` `OUT` below its `-0.8 V` absolute minimum rating. (`D_LOGIC_OUT`, `SS210` 100 V 2 A `I_FSM = 50 A`, survives surge current but as a 100 V Schottky has `V_F = 0.85 V` at `2 A`.) | JSCJ `B5819W SL` datasheet p. 1 (`I_O = 1 A`, `I_FSM = 9 A`, `V_F = 0.6 V @ 1 A`, `0.9 V @ 3 A`); TI `TPS25982` `SLVSEI3D` Section 6.1 p. 7 (`V_OUT` min `-0.8 V`), Section 6.5 p. 9 (`I_SC = 210% I_LIM`); MDD `SS210` datasheet p. 1 (`V_F = 0.85 V @ 2 A`). | Replace `D_EXT_CLAMP` (and preferably `D_LOGIC_OUT`) with a low-`V_F`, high-surge 40 V 3–5 A Schottky in SMA/SMB (e.g., `SS34` or `SS54`, `I_FSM = 80–100 A`, `V_F ≈ 0.50 V @ 3 A`). | High |
| **R6** | **Risk** | `Q_I2C_SDA`, `Q_I2C_SCL` | `+3V3_TELEM`, `PDN_I2C_SDA/SCL`, `PDN_PRI_I2C_SDA/SCL` | **Bench back-feed locks the 3.3 V telemetry bus low when `logic` is USB-powered with `pdn` off.** With `+3V3_TELEM = 3.3 V` and `+5V_LINK = 0 V`, each `BSS138` body diode conducts from Source to Drain (`V_GS` then turns the channel on), clamping `SUP_I2C` low and leaking `~1 mA`/line into `pdn`'s unpowered 5 V rail. Cannot occur in normal robot operation (logic is powered from `pdn2`), only during bench USB power. | R+O `BSS138` Rev 2.1 p. 1 (Source-to-Drain body diode); `pdn` `R_PDN_PRI_SDA_PU`/`SCL_PU` (`4.7 kΩ` to `+5V_LINK`). | Document in bring-up guide: disconnect `J_QWIIC_SUP_PDN` or `J_LINK_SIG` whenever powering `logic` from USB with `pdn` off. | High |
| **R7** | **Risk** | `R_VBAT_UV_H`, `R_BUCK_EN_PD`, `U_BUCK` | `U_BUCK.1` (`EN/UVLO`), net `BUCK_EN` | **Unplugging `J_LINK_SIG` on a 14S pack (`58.8 V`) lifts `BUCK_EN` into `LM5146` standby mode.** With `AUX_EN` open and `VBAT_AUX = 58.8 V`, `VBAT_UV_SENSE` (`4.69–4.84 V`) divides through `R_VBAT_UV_H` (`470 kΩ`) and `R_BUCK_EN_PD` (`47 kΩ`) to `0.426 V` nom / `0.453 V` max, crossing `LM5146` `V_SHDN` (`0.42 V` typ). Switching stays off (well below `V_EN = 1.164 V`), but the internal 7.5 V LDO runs at `~2 mA` (`~118 mW`) instead of `13.5 µA` shutdown. With `J_LINK_SIG` plugged in and `pdn` off, `BUCK_EN` stays at `0.316–0.335 V` (safe). | TI `LM5146-Q1` `SNVSB32B` (Jun 2021) Table 6-1 p. 4, Section 7.5 p. 8 (`V_SHDN = 0.42 V` typ, `I_Q-STBY = 2.0 mA` max). | Acceptable if battery is always unplugged before pulling link cables (as `POWER-SEQUENCE.md` requires); otherwise slightly lower `R_BUCK_EN_PD` (re-checking `AUX_EN` min drive and UVLO hysteresis). | High |
| **R8** | **Risk** | `U_BUCK`, `Q_BUCK_HS`, `Q_BUCK_LS`, `Q_OVP_FWD`, `Q_OVP_FWD_2`, `U_OVP`, `D_RAW_CLAMP`, `C_BUCK_FF`, `C_BUCK_FF_2` | `VBAT_AUX`, `BUCK_RAW` | **Thin 3% voltage margin against the `96.8 V` core TVS clamp ceiling (and 50 V feed-forward capacitors on `BUCK_RAW`).** All 100 V power parts have only `3.2 V` headroom under `96.8 V` (already open in `verify.py` line 194). `C_BUCK_FF` (`6.8 nF`) and `C_BUCK_FF_2` (`2.2 nF`) are rated `50 V`, so a 14S welded-switch fault (`58.8 V` on `BUCK_RAW`) exceeds their rating (acceptable only because the buck is already destroyed in that fault and `+12V_SUP` is disconnected). | `LM5146-Q1` `SNVSB32B` p. 6; `TPS4811-Q1` `SLUSEE5E` p. 7; `BSC070N10NS5` Rev 2.3 p. 3; `MBRB20100CT` Rev 1.0 p. 1; `pdn2/verify.py` line 194. | Measure actual `VBAT_AUX` plug-in/regen peak on the motor core before 14S operation; optionally upgrade `C_BUCK_FF`/`C_BUCK_FF_2` to `100 V` if welded-switch containment of the FB node is desired. | High |
| **N1** | **Note** | `U_BUCK` (`LM5146QRGYRQ1`) | Footprint `board:VQFN-20_RGY0020G` | **Footprint land pattern is now fixed to TI `RGY0020E`, but contains no `F.SilkS` Pin-1 dot.** The current `electronics/pdn2/lib.pretty/VQFN-20_RGY0020G.kicad_mod` correctly places 8 pads per long side, pins 1/20 at `(±0.75, -2.15)`, pins 10/11 at `(∓0.75, +2.15)`, and EP `1.7 × 2.7` (resolving the earlier readiness-review Finding #1), but has no silkscreen pin-1 mark in the footprint file. | TI `LM5146-Q1` `SNVSB32B` p. 56 (`RGY0020E`); `electronics/pdn2/lib.pretty/VQFN-20_RGY0020G.kicad_mod`. | Confirm the manufacturing PCB was regenerated from this fixed footprint, add a silkscreen pin-1 dot in the footprint (or confirm `pin1_buck.py` placed it), and check pin-1 rotation in JLCPCB's placement preview. | High |
| **N2** | **Note** | `U_LOGIC_EFUSE`, `U_USBC_EFUSE` | Pin 9 (`IMON`) | **`IMON` left floating on both `TPS259827O` eFuses.** Datasheet does not forbid floating `IMON` (unlike `EN/UVLO`, `ILIM`, `LDSTRT`), nor explicitly instruct leaving it open. | TI `TPS25982` `SLVSEI3D` Table 5-1 p. 5, Section 7.3.5 p. 27. | Low concern; optionally add a dummy `1 kΩ` resistor to `GND` on a future spin or verify no quiescent-current quirk on bring-up. | Medium-high |
| **N3** | **Note** | `U_CUT_REF` (`LM4040AIM3X-2.5/NOPB`) | Pin 3 (`*`) | **Pin 3 (`*`) left floating near a 240 kHz buck.** Floating is permitted, but TI recommends connecting pin 3 to pin 2 (`GND`) in high-EMI/switching-noise environments. | TI `LM4040-N` `SNOS633N` Table 4-1 Footnote (2) p. 4. | Tie pin 3 to `GND` if layout permits (note: check pinout first if changing part under R3). | High |
| **N4** | **Note** | `R_BUCK_CS` (`HoYLR2512-3W-5mR-1%`) | Footprint `board:R_2512_Kelvin_Dual` | **Shunt footprint uses IPC standard pads (`1.225 mm` long, `4.70 mm` inner gap) instead of Milliohm's recommended 5 mΩ land (`2.1 mm` long, `4.1 mm` inner gap).** Power dissipation is only `~0.63 W` (vs `3 W` rating) and `0.9 ± 0.2 mm` electrodes still overlap the pads, but the wider `4.70 mm` Kelvin span can read slightly above `5.00 mΩ` (making the buck valley limit slightly conservative). | Milliohm `HoYLR2512-3W-5mR-1%` (`HoS20260624-56` vA0) p. 3–4. | Acceptable for first build; verify actual valley current limit on the bench, or adopt Milliohm's `4.1 mm` inner gap on a future spin. | High |
| **N5** | **Note** | `J_LINK_SIG` (`SM05B-GHS-TB`) | Pins 1–5 (`AUX_EN`, `GND`, `SDA`, `SCL`, `+5V_LINK`) | **Requires a straight pin-1-to-pin-1 (same-direction) 30 AWG cable.** Many off-the-shelf JST GH cables are crossover (pin 1 to pin 5), which would connect `+5V_LINK` to `AUX_EN` (forcing the buck on) and swap `SDA`/`SCL`. | `pdn` and `pdn2` `netlist.csv`; JST GH spec (`C189896`). | Verify pin-1-to-pin-1 continuity before connecting; use 30 AWG wire so the GH ground pin stays under its `1 A` rating in parallel with `J_LINK_PWR`. | High |
| **N6** | **Note** | Documentation & scripts | `DECISIONS.md`, `POWER-SEQUENCE.md`, `verify.py`, `HAND-FIT.md`, `REVIEW-CONTEXT.md` | **Stale or slightly mismatched numbers in repository notes:** (1) `DECISIONS.md` P22/P29/P33/P37 still name retired parts (`LTC4368-2`, `SER2918H`, `976 Ω`, `TCA9534`), and P28 lists `24.0 V / 25.0 V` UVLO while the fitted parts give `25.91 V / 27.16 V` nominal (`24.34–27.59 V` off, `25.84–28.44 V` on). (2) `POWER-SEQUENCE.md` Step 3 states `2.15 A` main-switch inrush and `33 mA` USB-C eFuse inrush; current parts give `0.105 A` main switch (`48.4 µF`) and `0.84 A` `12V EXT` (`1330 µF`). (3) `verify.py` (line 155) and `power_sequence.py` (line 108) use `±0.70%` for `LM4040A` overtemperature tolerance (datasheet `SNOS633N` p. 7 is `±0.75%`) and `±5 mV` `LM2903B` `V_IO` (SOIC-8 `D` is `±4 mV`, `DGK` is `±5 mV`); exact OVP trip stays `12.89–14.01 V` with load-life (`13.05–13.85 V` without). (4) `REVIEW-CONTEXT.md` cites `U_LOGIC_EFUSE` max `10.81 A` and `U_USBC_EFUSE` nom `6.81 A` / `~0.4 s` retry; exact `SLVSEI3D` interpolation gives `8.57–11.10 A` (`9.84 A` nom) for `150 Ω`, `5.86–7.72 A` (`6.75 A` nom) for `220 Ω`, and `468 ms` nominal retry (`255–810 ms`). (5) `HAND-FIT.md` line 24 says XT30 polarity is unchecked (now resolved in E1). | Recomputed from `SNOS633N`, `SLCS005AH`, `SLVSEI3D`, `parts.csv`. | Update documentation and `verify.py` constants to match the installed parts and datasheets. | High |

---

## 2. Subsystem Reviews & Pin-by-Pin Audits

### 2.1 Subsystem `POWER`: Battery Buck, Overvoltage Protection, Logic eFuse, Thermal Sensor & Links (89 parts)

**Goal (from `REVIEW-CONTEXT.md`):** From the link input (battery voltage, up to `58.8 V`) make `12 V` with the `LM5146` buck; overvoltage protection on `12 V`; high-side enable; the I2C level shifters and link connectors (`J_LINK_SIG`, `J_PDN_TELEM_QWIIC`). Also contains `U_LOGIC_EFUSE`, `J_UMBILICAL_PDN`, `U_OV_CMP`, `U_BUCK_TEMP`, and `LED_12V`.

#### Multi-Pin Parts & Polarized Two-Pin Parts (Pin-by-Pin)

##### `U_BUCK` — `LM5146QRGYRQ1` (TI, LCSC `C1850329`, `board:VQFN-20_RGY0020G`)
*Datasheet:* TI `SNVSB32B` (Rev Jun 2021), Figure 6-1 & Table 6-1 (p. 4–5), Sections 7.1–7.5 (p. 6–10), `RGY0020E` land pattern (p. 56). Package `VQFN-20` (3.5 × 4.5 mm) matches `board:VQFN-20_RGY0020G` (see N1 for missing silkscreen Pin-1 dot).

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1 | `EN/UVLO` | `BUCK_EN` | **OK** (see R7 for `0.43–0.45 V` standby lift when `J_LINK_SIG` unplugged at `58.8 V`) |
| 2 | `RT` | `BUCK_RT` | **OK** (`39 kΩ + 2.7 kΩ = 41.7 kΩ` to `GND` -> `239.8 kHz`) |
| 3 | `SS/TRK` | `BUCK_SS` | **OK** (`100 nF` 50 V X7R to `GND` -> `8.0 ms` nom soft start) |
| 4 | `COMP` | `BUCK_COMP` | **OK** (Type III compensation `R_BUCK_COMP`/`C_BUCK_COMP_Z`/`C_BUCK_COMP_P`) |
| 5 | `FB` | `BUCK_FB` | **OK** (`28 kΩ` / `2 kΩ` 0.1% divider + feed-forward network -> `12.00 V` nom) |
| 6 | `AGND` | `GND` | **OK** |
| 7 | `SYNCOUT` | *(NC)* | **OK** (unused logic output; open allowed) |
| 8 | `SYNCIN` | `GND` | **OK** (continuous logic low enables diode emulation / DCM at light load, p. 5) |
| 9 | `NC` | *(NC)* | **OK** (no electrical connection) |
| 10 | `PGOOD` | *(NC)* | **OK** (unused open-drain output; open allowed) |
| 11 | `ILIM` | `BUCK_ILIM` | **OK** (`680 Ω` to shunt Kelvin tap `BUCK_ILIM_K`, LS-source sense option, p. 5) |
| 12 | `PGND` | `BUCK_PGND_K` | **OK** (to shunt ground-side Kelvin tap `R_BUCK_CS.4` and `C_BUCK_VCC.2`) |
| 13 | `LO` | `BUCK_LO` | **OK** (via `2.2 Ω` `R_BUCK_LG` to `Q_BUCK_LS` gate) |
| 14 | `VCC` | `BUCK_VCC` | **OK** (`4.7 µF` 50 V X7R to `BUCK_PGND_K`, within `1–5 µF`; external bias via `D_GATE_BIAS`, Fig. 8-2) |
| 15 | `EP` | `GND` | **OK** (internally connected to electrically isolated exposed pad, p. 5; grounded to plane) |
| 16 | `NC` | *(NC)* | **OK** (no electrical connection) |
| 17 | `BST` | `BUCK_BST` | **OK** (`100 nF` 50 V X7R `C_BUCK_BST` to `BUCK_SW`) |
| 18 | `HO` | `BUCK_HO` | **OK** (via `0 Ω` `R_BUCK_HG` to `Q_BUCK_HS` gate) |
| 19 | `SW` | `BUCK_SW` | **OK** (half-bridge switch node & `L_BUCK.1`) |
| 20 | `VIN` | `BUCK_VIN_BIAS` | **OK** (`D_BUCK_VIN` blocking diode from `VBAT_AUX` + `100 nF` 100 V `C_BUCK_VIN`, Fig. 8-2) |
| 21 | `EP` | `GND` | **OK** (exposed thermal pad `1.7 × 2.7 mm` soldered to `GND`, matches `RGY0020E` p. 56) |

##### `U_OVP` — `TPS48111LQDGXRQ1` (TI, LCSC `C17558994`, `board:VSSOP-19_DGX0019A`)
*Datasheet:* TI `SLUSEE5E` (Rev Apr 2026), Table 4-1 & Table 5-1 (p. 4–6), Sections 6.1–6.6 (p. 7–10), Figure 8-1 (p. 16), `DGX0019A` land pattern (p. 48). Package `VSSOP-19` (pin 16 omitted for HV clearance) matches `board:VSSOP-19_DGX0019A` exactly (`4.4 mm` row span, `1.45 × 0.3 mm` pads, `0.5 mm` pitch).

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1 | `EN/UVLO` | `BUCK_EN` | **OK** (shared enable with `U_BUCK`; `V_UVLOR = 1.18 V` typ, `1.20 V` max) |
| 2 | `INP_G` | `GND` | **OK** (pre-charge driver unused; Table 5-1 mandates tie to `GND`) |
| 3 | `INP` | `OVP_INP` | **OK** (pulled up to `PROT_5V` via `10 kΩ`; pulled low by `U_OV_CMP.1` on OV) |
| 4 | `FLT_T` | *(NC)* | **OK** (unused open-drain output) |
| 5 | `FLT_I` | *(NC)* | **OK** (unused open-drain output) |
| 6 | `GND` | `GND` | **OK** |
| 7 | `IMON` | `GND` | **OK** (Table 5-1: connect to `GND` if unused) |
| 8 | `IWRN` | `GND` | **OK** (Table 5-1: connect to `GND` if OCP unused) |
| 9 | `TMR` | `GND` | **OK** (Table 5-1: connect to `GND` to disable OCP) |
| 10 | `DIODE` | `GND` | **OK** (Table 5-1: connect to `GND` if remote OTP unused) |
| 11 | `G` | *(NC)* | **OK** (Table 5-1: leave floating if G drive unused) |
| 12 | `BST` | `OVP_BST` | **OK** (`470 nF` 25 V X7R `C_OVP_BST` to `+12V_SUP`; derated `≥ 198 nF > 176 nF` Eq. 4 min) |
| 13 | `SRC` | `+12V_SUP` | **OK** (sources of `Q_OVP_FWD` & `Q_OVP_FWD_2`) |
| 14 | `PD` | `OVP_GATE` | **OK** (direct fast pull-down to `Q_OVP_FWD` gate and via `10 Ω` `R_OVP_G2` to `Q_OVP_FWD_2`) |
| 15 | `PU` | `OVP_PU` | **OK** (via `1 MΩ` `R_OVP_SLEW` to `OVP_GATE` for controlled turn-on slew) |
| 17 | `CS-` | `BUCK_RAW` | **OK** (current sensing unused) |
| 18 | `CS+` | `BUCK_RAW` | **Risk (R4)** — shorted directly to `CS-`/`VS` without `50–100 Ω` `R_SET` (Table 5-1 p. 6 & Fig. 8-1 p. 16) |
| 19 | `ISCP` | `BUCK_RAW` | **OK** (Table 5-1: connect `ISCP` to `CS-` if SCP unused) |
| 20 | `VS` | `BUCK_RAW` | **OK** (supply `12 V` nom, `3.5–80 V` rec op, `100 V` abs max; bypassed by `100 nF` `C_OVP_IN`) |

##### `U_LOGIC_EFUSE` — `TPS259827ONRGER` (TI, LCSC `C2155761`, `board:VQFN-24_RGE0024M`)
*Datasheet:* TI `SLVSEI3D` (Rev May 2026), Section 4 Device Comparison (p. 4: `7O` = No OVLO, Circuit Breaker), Figure 5-1 & Table 5-1 (p. 5–6), Sections 6.1–6.7 (p. 7–10), `RGE0024M` land pattern (p. 56). Package `VQFN-24` (4 × 4 mm, dual thermal pads) matches `board:VQFN-24_RGE0024M` exactly.

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1, 2, 3, 16, 25 (TP1) | `IN` | `+12V_SUP` | **OK** (`12 V` nom vs `2.7–24 V` rec op, `30 V` abs max) |
| 4, 5, 14, 26 (TP2) | `GND` | `GND` | **OK** |
| 6 | `EN/UVLO` | `FAN_EN` | **OK** (`100 kΩ`/`22 kΩ` divider + `22 µF` `C_FAN_EN` -> `2.16 V` @ `12 V`, `3.07 V` @ `17 V` vs `6 V` rec / `7 V` abs max; `321 ms` nom / `142 ms` min delay) |
| 7 | `ITIMER` | *(NC)* | **OK** (Table 5-1 & Table 7-1: open = fastest overcurrent response) |
| 8 | `ILIM` | `LOGIC_ILM` | **OK** (`150 Ω` 1% to `GND`, inside `82–1650 Ω`; `9.84 A` nom, `8.57–11.10 A`) |
| 9 | `IMON` | *(NC)* | **Note (N2)** — analog current-monitor output left open (not prohibited in Table 5-1) |
| 10 | `RETRY_DLY` | `LOGIC_RTRY` | **OK** (`10 nF` 50 V X7R to `GND` -> `468 ms` nom, `255–810 ms`) |
| 11 | `NRETRY` | `GND` | **OK** (Table 5-1 & Table 7-3: tie to `GND` for indefinite auto-retry) |
| 12 | `LDSTRT` | `GND` | **OK** (Table 5-1: tie to `GND` when load-detect handshake unused) |
| 13 | `PG` | *(NC)* | **OK** (unused open-drain output) |
| 15 | `dVdt` | `LOGIC_DVDT` | **OK** (`10 nF` 50 V X7R to `GND`, `50 V > V_IN + 4 V` min; `0.46 V/ms` nom) |
| 17–24 | `OUT` | `+12V_LOGIC` | **OK** (feeds `J_UMBILICAL_PDN` and `D_LOGIC_OUT`) |

##### `U_OV_CMP` — `LM2903BIDR` (TI, LCSC `C2869804`, `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm`)
*Datasheet:* TI `SLCS005AH` (Rev Apr 2025), Figure 4-1 & Table 4-1 (p. 3), Sections 5.1–5.7 (p. 4–7). `SOIC-8` (`D` package, `-40 °C to +125 °C`) matches `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm`.

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1 | `1OUT` | `OVP_INP` | **OK** (open-collector output pulls `U_OVP.INP` low when `OVP_OV > CMP_THRESHOLD`) |
| 2 | `1IN-` | `OVP_OV` | **OK** (divided `BUCK_RAW`; max `15.23 V` at `96.8 V` welded switch vs `38 V` abs max) |
| 3 | `1IN+` | `CMP_THRESHOLD` | **OK** (`2.115 V` nom, `2.141 V` max vs `V_CM(max) = PROT_5V - 2.0 V = 2.285 V` at `V5_PRI = 4.75 V`) |
| 4 | `GND` | `GND` | **OK** |
| 5 | `2IN+` | `VBAT_UV_SENSE` | **OK** (divided `VBAT_AUX` + positive feedback `R_VBAT_UV_H`; `7.72 V` at `96.8 V` vs `38 V` abs max) |
| 6 | `2IN-` | `CMP_THRESHOLD` | **OK** (shared `2.115 V` reference; pulls `BUCK_EN` low when `VBAT_UV_SENSE < CMP_THRESHOLD`) |
| 7 | `2OUT` | `BUCK_EN` | **OK** (open-collector inhibit on `BUCK_EN`; `I_SINK < 0.2 mA` vs `6 mA` min `I_OL`) |
| 8 | `VCC` | `PROT_5V` | **OK** (`4.29–4.72 V` under worst load, within `2–36 V` rec op; bypassed by `100 nF` `C_OV_CMP`) |

##### `U_BUCK_TEMP` — `TMP1075DGKR` (TI, LCSC `C2864807`, `board:VSSOP-8_3x3mm_P0.65mm_DGK`)
*Datasheet:* TI `SBOS854F` (Rev Jun 2024), Figure 5-2 & Table 5-1 (p. 4), Sections 6.1–6.5 (p. 5–6), Table 7-2 (p. 14), Section 7.4.4.1 (p. 19), Section 8.2.2 (p. 25), `DGK0008A` land pattern (p. 47). Package `VSSOP-8` (`DGK`, `-55 °C to +125 °C`) matches `board:VSSOP-8_3x3mm_P0.65mm_DGK`.

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1 | `SDA` | `PDN_I2C_SDA` | **OK** (open-drain I2C data; pull-up on `logic` via `J_PDN_TELEM_QWIIC`; see R1 for cross-bus low margin) |
| 2 | `SCL` | `PDN_I2C_SCL` | **OK** (I2C clock; see R1) |
| 3 | `ALERT` | `USBC_EN` | **OK** for pin rating (non-N `TMP1075` `ALERT` tolerates pull-up above `V+` up to `6.5 V` even with `V+ = 0 V`, p. 25; `I_SINK ≤ 0.14 mA` vs `3 mA` rated); **Risk (R2)** for lack of startup delay on `USBC_EN` |
| 4 | `GND` | `GND` | **OK** |
| 5 | `A2` | `GND` | **OK** (`A2 = 0`; valid per Table 5-1, `GND` or `V+` only) |
| 6 | `A1` | `+3V3_TELEM` | **OK** (`A1 = 1`) |
| 7 | `A0` | `GND` | **OK** (`A0 = 0`; combined `A2:A1:A0 = 010` -> 7-bit address **`0x4A`**, Table 7-2 p. 14) |
| 8 | `V+` | `+3V3_TELEM` | **OK** (`3.3 V`, within `1.7–5.5 V`; bypassed by `100 nF` `C_BUCK_TEMP`, exceeding `0.01 µF` min) |

##### Power MOSFETs `Q_BUCK_HS`, `Q_BUCK_LS`, `Q_OVP_FWD`, `Q_OVP_FWD_2` — `BSC070N10NS5` (Infineon, LCSC `C534364`, `Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm`)
*Datasheet:* Infineon `BSC070N10NS5` Final Data Sheet Rev 2.3 (2019-11-13), p. 1 (pinout: 1–3 = Source, 4 = Gate, 5–8 & tab = Drain), Tables 1–7 (p. 1–5: `V_DSS = 100 V`, `V_GS = ±20 V`, `R_DS(on) ≤ 7.0 mΩ @ 10 V`, `I_D = 80 A @ 25 °C`, `I_D,pulse = 320 A`, `Q_G ≤ 38 nC`), Diagram 3 SOA (p. 6). Package `PG-TDSON-8` (SuperSO8) matches KiCad `Infineon_PG-TDSON-8_6.15x5.15mm` (pins 5–8 + tab mapped to Pad 5).

| Ref | Pad 1–3 (`S`) | Pad 4 (`G`) | Pad 5 (`D`) | Verdict |
|---|---|---|---|---|
| `Q_BUCK_HS` | `BUCK_SW` | `BUCK_HG` | `VBAT_AUX` | **OK** (`V_GS` driven `10.2–11.5 V` via bootstrap vs `±20 V`; see R8 for `96.8 V` margin) |
| `Q_BUCK_LS` | `BUCK_LS_SOURCE` | `BUCK_LG` | `BUCK_SW` | **OK** (source to `R_BUCK_CS.1`; `V_GS` driven `11.0–12.2 V` vs `±20 V`; see R8) |
| `Q_OVP_FWD` | `+12V_SUP` | `OVP_GATE` | `BUCK_RAW` | **OK** (forward-blocking orientation: body diode points `+12V_SUP -> BUCK_RAW`, blocks raw OV when off; `V_GS ≈ 11–13 V`; see R2 & R8) |
| `Q_OVP_FWD_2` | `+12V_SUP` | `OVP_GATE_2` | `BUCK_RAW` | **OK** (parallel disconnect FET, gate damped via `10 Ω` `R_OVP_G2`; see R2 & R8) |

##### I2C Level-Shifter MOSFETs `Q_I2C_SDA`, `Q_I2C_SCL` — `BSS138` (R+O, LCSC `C7420339`, `Package_TO_SOT_SMD:SOT-23`)
*Datasheet:* Zhuhai Hongjiacheng (R+O) `BSS138` Rev 2.1, p. 1–2 (`SOT-23`: Pin 1 = Gate, Pin 2 = Source, Pin 3 = Drain; `V_DS = 50 V`, `V_GS = ±20 V`, `I_D = 340 mA`, `V_GS(th) = 0.8–1.6 V`, `R_DS(on) < 3.0 Ω @ 4.5 V`). Matches KiCad `SOT-23`.

| Ref | Pad 1 (`G`) | Pad 2 (`S`) | Pad 3 (`D`) | Verdict |
|---|---|---|---|---|
| `Q_I2C_SDA` | `+3V3_TELEM` | `PDN_I2C_SDA` | `PDN_PRI_I2C_SDA` | **OK** for pinout & standard bidirectional shifter topology; **Risk (R1, R6)** |
| `Q_I2C_SCL` | `+3V3_TELEM` | `PDN_I2C_SCL` | `PDN_PRI_I2C_SCL` | **OK** for pinout & standard bidirectional shifter topology; **Risk (R1, R6)** |

##### Diodes, LED, Inductor, Kelvin Shunt & Polarized Capacitors in `POWER`

| Ref | MPN / LCSC | Datasheet Citation | Pad Mapping -> Net | Verdict |
|---|---|---|---|---|
| `D_RAW_CLAMP` | `MBRB20100CT` / `C7502751` (R+O) | R+O `MBRB20100CT` Rev 1.0 p. 1 (`TO-263-2L`: 1=A1, 2/Tab=K, 3=A2; `100 V`, `20 A`, `I_FSM = 150 A`) | 1=`BUCK_RAW`, 2/Tab=`VBAT_AUX`, 3=`BUCK_RAW` | **OK** (clamps raw-rail overshoot to `VBAT_AUX`; both anodes paralleled; see R8 for `96.8 V` margin) |
| `D_LOGIC_OUT` | `SS210` / `C14996` (MDD) | MDD `SS22–SS2200` p. 1 (`SMA`: band=K=pad 1; `100 V`, `2 A`, `I_FSM = 50 A`, `V_F = 0.85 V @ 2 A`) | 1(K)=`+12V_LOGIC`, 2(A)=`GND` | **OK** (clamps negative spike on fast-trip; see R5 note on high `V_F` of 100 V Schottky) |
| `D_BUCK_VIN` | `SM4007PL` / `C64898` (MDD) | MDD `SM4001PL–SM4007PL` Rev 2025A4 p. 1 (`SOD-123FL` matches `D_SOD-123F`; `1000 V`, `1 A`, `I_R ≤ 50 µA @ 125 °C`) | 1(K)=`BUCK_VIN_BIAS`, 2(A)=`VBAT_AUX` | **OK** (blocks `BUCK_VCC` back-feed to `VBAT_AUX`, `LM5146` Fig. 8-2) |
| `D_GATE_BIAS` | `B5819W SL` / `C8598` (JSCJ) | JSCJ `B5817W–B5819W` p. 1 (`SOD-123`: bar=K=pad 1; `40 V`, `1 A`, `V_F ≤ 0.6 V @ 1 A`) | 1(K)=`BUCK_VCC`, 2(A)=`+12V_SUP` | **OK** (external `VCC` bias from `+12V_SUP`, `LM5146` Fig. 8-2; max `V_R = 7.7 V`) |
| `LED_12V` | `KT-0603R` / `C2286` (Kento) | Kento `KT-0603R` Rev A.0 (`0603`: K=pad 1; `V_F = 1.8–2.4 V`, `I_Fmax = 25 mA`, `-40..+85 °C`) | 1(K)=`GND`, 2(A)=`LED_12V_A` | **OK** electrically (`I_F = 2.13 mA` via `4.7 kΩ`); **Risk (R3)** (`85 °C` max) |
| `L_BUCK` | `MTP2915-6R8MC` / `C881788` (COILMX) | COILMX `MTP2915` Rev A/0 p. 3 (`6.8 µH ±20%`, `2.0 mΩ` max, `I_sat = 40 A` typ 25 °C, `I_rms = 30 A`, pads match `board:IND_MTP2915`) | 1=`BUCK_SW`, 2=`BUCK_RAW`, 3=`(NC)` | **OK** (unconnected mechanical pad 3 matches sheet) |
| `R_BUCK_CS` | `HoYLR2512-3W-5mR-1%` / `C5375461` (Milliohm) | Milliohm `HoS20260624-56` vA0 p. 3–4 (`5 mΩ ±1%`, `3 W`, `±50 ppm/°C`) | 1=`BUCK_LS_SOURCE`, 2=`GND`, 3=`BUCK_ILIM_K`, 4=`BUCK_PGND_K` | **OK** (net-tie Kelvin tabs `1,3` and `2,4` correct; see N4 for `4.70 mm` vs `4.10 mm` gap) |
| `C_BUCK_IN` | `PA100V220M12X17` / `C54915544` (JIERR) | JIERR `PA` series (`220 µF 100 V` polymer, `30 mΩ`, `3.5 A` @ 105 °C, `Ø12.5 × 17 mm`, `P = 5.0 mm`) | 1(+)=`VBAT_AUX`, 2(-)=`BUCK_DAMP_LOW` | **OK** (damped input reservoir; footprint `CP_Radial_D12.5mm_P5.00mm` matches) |
| `C_RAW_1` | `LKML2502A331MF` / `C443153` (Ymin) | Ymin / LCSC C443153 (`330 µF 100 V` electrolytic, `47 mΩ`, `2.14 A` @ 105 °C, `Ø12.5 × 25 mm`, `P = 5.0 mm`) | 1(+)=`BUCK_RAW`, 2(-)=`GND` | **OK** (footprint matches; `100 V` covers welded-switch fault) |
| `C_RAW_2`, `C_RAW_3` | `PA100V220M12X17` / `C54915544` (JIERR) | JIERR `PA` series (`220 µF 100 V` polymer, `30 mΩ`, `3.5 A` @ 105 °C, `Ø12.5 × 17 mm`, `P = 5.0 mm`) | 1(+)=`BUCK_RAW`, 2(-)=`GND` | **OK** |

##### Connectors in `POWER`

| Ref | MPN / LCSC | Datasheet Citation | Pad Mapping -> Net | Verdict |
|---|---|---|---|---|
| `J_LINK_PWR` | `XT30PW(2+2)-M.G.B` / `C19268030` (Amass) | Amass Spec p. 2–3 (`500 V`, `15 A` UL1977 / `20 A` 16 AWG, `30 A` inst.; hole pattern matches `board:XT30PW-2P2-M`) + LCSC photos | 1(`+` square, `-4.42,0`)=`VBAT_AUX`, 2(`-` chamfer, `+0.58,0`)=`GND`, 3/4=`LINK_LOOP` | **OK** (verified 3D polarity & holes against Amass drawing & photos; matches `pdn:J_LINK_PWR`) |
| `J_LINK_SIG` | `SM05B-GHS-TB(LF)(SN)` / `C189896` (JST) | JST GH spec (`1.0 A` @ 26 AWG, `50 V`, `-40..+105 °C`); KiCad stock footprint | 1=`AUX_EN`, 2=`GND`, 3=`PDN_PRI_I2C_SDA`, 4=`PDN_PRI_I2C_SCL`, 5=`+5V_LINK`, MP=`(NC)` | **OK** (matches `pdn:J_LINK_SIG` 1:1; see N5) |
| `J_PDN_TELEM_QWIIC` | `BM04B-GHS-TBT(LF)(SN)` / `C161692` (JST) | JST GH spec (`1.0 A`, `50 V`, `-40..+105 °C`); KiCad stock footprint | 1=`(NC)`, 2=`+3V3_TELEM`, 3=`PDN_I2C_SDA`, 4=`PDN_I2C_SCL`, MP=`(NC)` | **OK** mechanically & matches `logic:J_QWIIC_SUP_PDN`; **Risk (R1)** due to open pin 1 ground shift |
| `J_UMBILICAL_PDN` | `XT30PW-F20.G.Y` / `C2913282` (Amass) | Amass `XT30PW-F` V1.2 p. 2 (`500 V`, `15 A`, `30 A` inst.) + LCSC C2913282 photos | 1(`-2.5,0`)=`+12V_LOGIC`, 2(`+2.5,0`)=`GND`, MP=`(NC)` | **Error (E1)** — inverted polarity on `board:XT30PW-F` (Pad 1 is on moulded `-` side, opposite to `J_PDN_EXT_XT30`) |

##### Remaining Two-Pin Passives, Test Pads & Mechanical Holes in `POWER` (63 parts)
- **Resistors (29 parts — all verified on LCSC for MPN, value, package, voltage & power rating):** `R_FAN_EN_T` (`100 kΩ`), `R_FAN_EN_B` (`22 kΩ`), `R_LOGIC_ILM` (`150 Ω`), `R_LED_12V` (`4.7 kΩ`), `R_BUCK_EN` (`1 kΩ`), `R_BUCK_EN_PD` (`47 kΩ`), `R_BUCK_RT` (`39 kΩ`), `R_BUCK_RT_2` (`2.7 kΩ`), `R_BUCK_FB_T` (`28 kΩ` 0.1%), `R_BUCK_FB_B` (`2 kΩ` 0.1%), `R_BUCK_COMP` (`1.2 kΩ`), `R_BUCK_FF` (`220 Ω`), `R_BUCK_ILIM` (`680 Ω`), `R_BUCK_HG` (`0 Ω`), `R_BUCK_LG` (`2.2 Ω`), `R_OVP_OV_T` (`150 kΩ` 0805 `150 V` — `62.5 mW` max at `96.8 V` vs `125 mW`), `R_OVP_OV_B` (`28 kΩ` 0.1%), `R_OVP_SLEW` (`1 MΩ`), `R_OVP_DAMP` (`10 Ω`), `R_OVP_G2` (`10 Ω`), `R_PROT_FEED` (`10 Ω`), `R_STOP_REF` (`5.1 kΩ`), `R_STOP_GND` (`28 kΩ` 0.1%), `R_VBAT_UV_T` (`150 kΩ` 0805 `150 V` — `62.5 mW` max at `96.8 V` vs `125 mW`), `R_VBAT_UV_B` (`13 kΩ`), `R_VBAT_UV_H` (`470 kΩ`), `R_OVP_INP_PU` (`10 kΩ`), `R_BUCK_DAMP_1` & `R_BUCK_DAMP_2` (`0.22 Ω` 3 W 2512, `C2903478` — `5×` 5 s overload rating, `-50..+170 °C`). All values, nets, power and voltage ratings are appropriate (see R7 regarding `R_BUCK_EN_PD`/`R_VBAT_UV_H`).
- **MLCCs (26 parts — all verified on LCSC):**
  - `C_BUCK_HF_1..7` & `C_RAW_HF` (8× `GRM32ER72A225KA35L`, `2.2 µF 100 V X7R` 1210) — **OK** (`100 V` rating covers `58.8 V` 14S and `96.8 V` clamp).
  - `C_BUCK_VIN`, `C_OVP_IN`, `C_BUCK_HOT` (3× `CL21B104KCFNNNE`, `100 nF 100 V X7R` 0805) — **OK**.
  - `C_BUCK_VCC` (`1206B475K500NT`, `4.7 µF 50 V X7R` 1206) — **OK** (`3.5–4.0 µF` effective at `12 V`, inside `LM5146` `1–5 µF`).
  - `C_BUCK_SS`, `C_BUCK_BST`, `C_BUCK_TEMP` (3× `CC0603KRX7R9BB104`, `100 nF 50 V X7R` 0603) — **OK**.
  - `C_LOGIC_DVDT`, `C_LOGIC_RTRY`, `C_OVP_SLEW` (3× `0603B103K500NT`, `10 nF 50 V X7R` 0603) — **OK** (`C_OVP_SLEW` sees `≤ 24 V` normal, `≤ 17 V` fault).
  - `C_BUCK_COMP_Z` (`CL10B224KA8NNNC`, `220 nF 25 V X7R` 0603) & `C_BUCK_COMP_P` (`CL10B102KB8NNNC`, `1 nF 50 V X7R` 0603) — **OK**.
  - `C_BUCK_FF` (`0603B682K500NT`, `6.8 nF 50 V X7R` 0603) & `C_BUCK_FF_2` (`CL21C222JBFNNNE`, `2.2 nF 50 V C0G` 0805) — **OK** in normal operation (`12 V`); see R8 for 14S welded-switch fault.
  - `C_OVP_BST` (`CL10B474KA8NNNC`, `470 nF 25 V X7R` 0603) — **OK** (sees `≤ 13 V`; even with 45% bias + tol/temp loss, `198 nF > 176 nF` Eq. 4 min).
  - `C_12V_1`, `C_12V_2`, `C_FAN_EN` (3× `CL31A226KAHNNNE`, `22 µF 25 V X5R` 1206) — **Risk (R3)** (`+85 °C` X5R limit).
- **Test Pads & Thermal Clamp Holes (8 parts):** `TP_12V_LOGIC`, `TP_GND`, `TP_BUCK_EN`, `TP_OVP_INP` (`TestPoint_Pad_D1.5mm`); `H_THERM_1..4` (`MountingHole_2.2mm_M2`, non-plated, unconnected) — **OK**.

#### `POWER` Subsystem Verdict (Recomputed Numbers)
- **Buck regulation & frequency:** `V_OUT = 12.000 V` nom (`11.81–12.19 V` at 100 °C drift; `11.76–12.25 V` with 0.2% life + `I_FB`). `f_SW = 239.8 kHz` nom (`223.4–256.9 kHz` over `±5%` osc + `±2%` R).
- **Soft start:** `8.00 ms` nom (`4.95–12.25 ms`); worst-case raw-bank charging current `2.26 A` into `926 µF` max.
- **Current limit & ripple:** Valley limit `14.00 A` nom (`10.79–17.63 A`). Minimum average output current limit at `30 V` is `12.50 A` (`12.82 A` at `42 V`, `13.05 A` at `58.8 V`), matching the `12.5 A` (`150 W`) rating. `ILIM` pin reaches its `-1 V` abs min at `204.7 A`.
- **Control loop stability:** Independently recomputed open-loop Bode response gives `f_c = 6.08 kHz`, `PM = 93.1°` nominal; `f_c = 10.23 kHz`, `PM = 102.2°` cold (-20 °C, 5× liquid ESR); `f_c = 3.44 kHz`, `PM = 60.7°` hot (85 °C, low ESR); `f_c = 3.62 kHz`, `PM = 61.7°` with disconnect open — all well above `45°` and below `f_SW/8 = 30 kHz`.
- **OVP & UVLO (`PROT_5V` & `U_OV_CMP`):** From `pdn`'s `LM5017` (`+5V_PRI = 5.06 V` nom, `≥ 4.75 V` min) through `100 Ω` (`R_LINK5_1..4`) + `10 Ω` (`R_PROT_FEED`), worst-case `PROT_5V = 4.285 V` (simultaneous I2C-low + OVP-tripped + max `LM2903B` `I_Q`), giving `LM2903B` `V_CM(max) = 2.285 V` against `CMP_THRESHOLD_max = 2.141 V` (`144 mV` margin; `LM4040A` cathode current `1.41–1.78 mA`, well within `0.065–15 mA`). Exact OVP trip is **`13.44 V` nom** (`13.05–13.85 V` without load-life; `12.89–14.01 V` with load-life). Battery UVLO is **`27.16 V` ON / `25.91 V` OFF** nom (`1.24 V` hysteresis; corners `25.84–28.44 V` ON, `24.34–27.59 V` OFF, `0.63–1.76 V` hys) — clear of 10S `30 V` empty voltage, though a heavy pack sag below `27.6 V` on a near-empty 10S pack could trip UVLO.
- **Logic eFuse (`U_LOGIC_EFUSE`):** `I_LIM = 9.84 A` nom (`8.57–11.10 A`), `I_SC = 20.7 A` nom (`18.0–23.3 A`), covers the `7.7 A` logic+4-fan load (`6.04 A` logic + `1.67 A` fans). `EN` delay is `321 ms` nom (`142 ms` min), safely after `Q_OVP_FWD`'s `15.0 ms` nom (`24.9 ms` max) ramp. Slew rate `0.46 V/ms` nom (`0.16–0.83 V/ms`); auto-retry delay `468 ms` nom (`255–810 ms`), infinite retries.
- **Verdict:** **Does not fully meet its goal as drawn** because of **E1** (reversed polarity on `J_UMBILICAL_PDN`), plus **R1** (I2C low-level margin at `INA237`), **R3** (`85 °C` parts), and **R4** (missing `R_SET` on `U_OVP` `CS+`). Core buck conversion, OVP threshold/cutoff logic, UVLO, and logic eFuse sequencing are otherwise sound.

---

### 2.2 Subsystem `EXT12`: 12 V Electronic Fuse & 12V EXT Computer Outlet (12 parts)

**Goal (from `REVIEW-CONTEXT.md`):** Electronic fuse and the `12V EXT` computer outlet (`XT30PW-F`): current limit, fault behaviour, polarity. (Note: `U_CUT_REF`, `R_CUT_REF`, and `C_OV_CMP` are assigned to `EXT12` in `parts.csv` although they serve `U_OV_CMP` in `POWER`.)

#### Multi-Pin Parts & Polarized Two-Pin Parts (Pin-by-Pin)

##### `U_USBC_EFUSE` — `TPS259827ONRGER` (TI, LCSC `C2155761`, `board:VQFN-24_RGE0024M`)
*Datasheet:* TI `SLVSEI3D` (Rev May 2026), same package/variant verification as `U_LOGIC_EFUSE`.

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1, 2, 3, 16, 25 (TP1) | `IN` | `+12V_SUP` | **OK** |
| 4, 5, 14, 26 (TP2) | `GND` | `GND` | **OK** |
| 6 | `EN/UVLO` | `USBC_EN` | **Risk (R2)** — `100 kΩ`/`22 kΩ` + `10 nF` (`τ = 0.18 ms`) enables mid-ramp of `Q_OVP_FWD`; `U_BUCK_TEMP.ALERT` soft-off/thermal pull-down works properly (`V_OL ≤ 0.4 V < 1.08 V`) |
| 7 | `ITIMER` | *(NC)* | **OK** (fastest overcurrent circuit-breaker trip) |
| 8 | `ILIM` | `USBC_ILM` | **OK** (`220 Ω` 1% to `GND`, inside `82–1650 Ω`; `6.75 A` nom, `5.86–7.72 A`) |
| 9 | `IMON` | *(NC)* | **Note (N2)** — open |
| 10 | `RETRY_DLY` | `USBC_RTRY` | **OK** (`10 nF` 50 V X7R to `GND` -> `468 ms` nom, `255–810 ms`) |
| 11 | `NRETRY` | `GND` | **OK** (infinite retries) |
| 12 | `LDSTRT` | `GND` | **OK** (disabled per Table 5-1) |
| 13 | `PG` | *(NC)* | **OK** (unused open-drain output) |
| 15 | `dVdt` | `USBC_DVDT` | **OK** (`10 nF` 50 V X7R to `GND`, `50 V > V_IN + 4 V`; `0.46 V/ms` nom) |
| 17–24 | `OUT` | `+12V_EXT` | **OK** (feeds `J_PDN_EXT_XT30` and `D_EXT_CLAMP`) |

##### `U_CUT_REF` — `LM4040AIM3X-2.5/NOPB` (TI, LCSC `C111866`, `Package_TO_SOT_SMD:SOT-23`)
*Datasheet:* TI `SNOS633N` (Rev Aug 2025), Figure 4-1 & Table 4-1 (p. 3–4: `SOT-23` Pin 1 = Cathode `+`, Pin 2 = Anode `-`, Pin 3 = `*` must float or tie to Pin 2), Section 5.3 (p. 6: Grade `I` `-40 °C to +85 °C`, `60 µA–15 mA`), Section 5.5 (p. 7 Note 2: `±0.75%` = `±19 mV` over temp).

| Pad | Datasheet Pin | Net | Verdict |
|---|---|---|---|
| 1 | Cathode (`+`) | `CUT_REF` | **OK** electrically (`2.500 V`, `I_K = 1.41–1.78 mA` via `1.2 kΩ` `R_CUT_REF`); **Risk (R3)** (`+85 °C` max operating temp) |
| 2 | Anode (`-`) | `GND` | **OK** |
| 3 | `*` | *(NC)* | **Note (N3)** — floating permitted, but tying to Pin 2 (`GND`) is recommended for high EMI |

##### `J_PDN_EXT_XT30` & `D_EXT_CLAMP` in `EXT12`

| Ref | MPN / LCSC | Datasheet Citation | Pad Mapping -> Net | Verdict |
|---|---|---|---|---|
| `J_PDN_EXT_XT30` | `XT30PW-F20.G.Y` / `C2913282` (Amass) | Amass `XT30PW-F` V1.2 p. 2 + LCSC C2913282 photos; `board:XT30PW-F_EXT` | 1(`+2.5,0`, moulded `+`)=`+12V_EXT`, 2(`-2.5,0`, moulded `-`)=`GND`, MP=`(NC)` | **OK** (standard XT30 polarity verified on photos & drawing; `15 A` > `7.72 A` max limit) |
| `D_EXT_CLAMP` | `B5819W SL` / `C8598` (JSCJ) | JSCJ `B5819W` p. 1 (`SOD-123`: K=pad 1; `40 V`, `1 A`, `I_FSM = 9 A`, `V_F = 0.9 V @ 3 A`) | 1(K)=`+12V_EXT`, 2(A)=`GND` | **Risk (R5)** — `I_FSM = 9 A` undersized for `14–16+ A` fast-trip inductive spikes |

##### Remaining Two-Pin Passives in `EXT12` (8 parts)
- `R_USBC_ILM` (`220 Ω` 1% 0603), `R_USBC_EN_T` (`100 kΩ` 1% 0603), `R_USBC_EN_B` (`22 kΩ` 1% 0603), `R_CUT_REF` (`1.2 kΩ` 1% 0603), `C_USBC_DVDT` (`10 nF` 50 V X7R 0603), `C_USBC_EN` (`10 nF` 50 V X7R 0603), `C_USBC_RTRY` (`10 nF` 50 V X7R 0603), `C_OV_CMP` (`100 nF` 50 V X7R 0603) — all LCSC MPNs, footprints, and voltage/power ratings verified **OK** (see R2 on `C_USBC_EN` capacitance value).

#### `EXT12` Subsystem Verdict (Recomputed Numbers)
- **Current limit & load coverage:** `I_LIM = 6.75 A` nom (`5.86–7.72 A`), `I_SC = 14.2 A` nom (`12.3–16.2 A`). Minimum limit (`5.86 A`) exceeds the `5.7 A` outlet rating and the `4.77 A` combined Jetson (`45 W`) + L2 (`10 W`) load at `11.53 V` (`1.23×` margin).
- **Fault & soft-off behaviour:** Circuit-breaker trip (`ITIMER` open) with `468 ms` nom (`255–810 ms`) auto-retry indefinitely (`NRETRY = GND`). `TMP1075` (`0x4A`) comparator-mode `ALERT` (`TM = 0`, `POL = 0`) cleanly pulls `USBC_EN` below `0.4 V` (vs `V_UVLO(F) = 1.08 V` min) both on overtemperature (`80 °C` default / `92 °C` firmware `THIGH`) and on supervisor soft-off (`THIGH = TLOW = -128 °C`, `0x8000`, holding `ALERT` low within `27.5 ms`).
- **Polarity:** `J_PDN_EXT_XT30` (`board:XT30PW-F_EXT`) has verified standard XT30 polarity (`+` square on `+12V_EXT`, `-` chamfer on `GND`).
- **Verdict:** **Meets its nominal outlet polarity, current-limit, and soft-off goals**, but carries **R2** (mid-ramp turn-on SOA stress on `Q_OVP_FWD`), **R3** (`U_CUT_REF` `+85 °C` limit), and **R5** (undersized `D_EXT_CLAMP` fast-trip clamp).

---

### 2.3 Subsystem `MOUNT`: Board Mounting Holes (4 parts)

- `H_MOUNT_1..4`: `MountingHole:MountingHole_3.2mm_M3` (unplated, no net). **OK** — meets goal.

---

## 3. Cross-Board Interfaces & Whole-Netlist Verification

| Interface | `pdn2` Connector | Mating Connector | Pin-by-Pin Match | Signal Levels & Power/Return Verdict |
|---|---|---|---|---|
| **Core Power & Arm Loop** | `J_LINK_PWR` (`XT30PW(2+2)-M.G.B`) | `pdn:J_LINK_PWR` (`XT30PW(2+2)-M.G.B`) via pin-n-to-pin-n XT30(2+2)-F cable | 1:`VBAT_AUX`, 2:`GND`/`PWR_GND`, 3–4:`LINK_LOOP` <-> `ESTOP_LOOP_L`/`A` | **OK.** `VBAT_AUX` (`30–58.8 V`, `5.7 A` max @ `150 W`) within `15 A` contact rating; pulling plug breaks arm loop. |
| **Core Signals & 5 V Link** | `J_LINK_SIG` (`SM05B-GHS-TB`) | `pdn:J_LINK_SIG` (`SM05B-GHS-TB`) via straight pin-n-to-pin-n 30 AWG GH cable | 1:`AUX_EN`, 2:`GND`/`PWR_GND`, 3:`PDN_PRI_I2C_SDA`, 4:`PDN_PRI_I2C_SCL`, 5:`+5V_LINK` | **OK** pinout (see N5 for cable direction). `AUX_EN` (`8–15.75 V` via `100 kΩ` on `pdn` + `1 kΩ` / `47 kΩ` on `pdn2` -> `2.45–5.00 V` on `BUCK_EN`) safely drives `U_BUCK` & `U_OVP`. `+5V_LINK` delivers `4.29–4.72 V` to `PROT_5V`. See **R1** for `INA237` I2C `V_IL`. |
| **Logic 12 V Umbilical** | `J_UMBILICAL_PDN` (`XT30PW-F20.G.Y`, `board:XT30PW-F`) | `logic:J_UMBILICAL_LOGIC` (`XT30PW-M30.G.Y`, `board:XT30PW-M`) | 1:`+12V_LOGIC`, 2:`GND`/`LOGIC_GND` | **Error (E1):** Both footprints invert physical moulded `+`/`-` polarity, making `J_UMBILICAL_PDN` opposite to `J_PDN_EXT_XT30` right beside it and incompatible with standard XT30 bench leads. |
| **Supervisor Telemetry I2C** | `J_PDN_TELEM_QWIIC` (`BM04B-GHS-TBT`) | `logic:J_QWIIC_SUP_PDN` (`BM04B-GHS-TBT`) via standard 1:1 Qwiic GH cable | 1:`(NC)` <-> `LOGIC_GND`, 2:`+3V3_TELEM` <-> `+3V3_CLEAN`, 3:`SDA`, 4:`SCL` | Pinout matches standard Qwiic; I2C addresses across the joined bus are unique (`0x21` `pdn` `TCA9534`, `0x22` `logic` `TCA9534`, `0x3C` OLED, `0x40` `pdn` `INA237`, `0x4A` `pdn2` `TMP1075`). **Risk (R1, R6)** on open pin-1 ground shift vs `INA237` `V_IL` and bench USB back-feed. |
| **12V EXT Computer Outlet** | `J_PDN_EXT_XT30` (`XT30PW-F20.G.Y`, `board:XT30PW-F_EXT`) | External Jetson + Unitree L2 Y-cable (standard XT30-M) | 1(`+` square):`+12V_EXT`, 2(`-` chamfer):`GND` | **OK** polarity & current rating (`15 A` vs `7.72 A` max eFuse limit). See **R2**, **R5**. |

**Whole-Netlist Checks (all 56 nets, 329 pads):**
- **Single-pin nets:** None (`0`).
- **Power nets without a source:** None (all 12 power/ground rails traced to valid sources and returns).
- **Fighting outputs:** None (all multi-driver nodes — `OVP_INP`, `BUCK_EN`, `USBC_EN`, `PDN_I2C_*`, `PDN_PRI_I2C_*` — are open-drain/open-collector with resistive pull-ups).
- **Swapped SDA/SCL or differential pairs:** None (SDA = pin 3, SCL = pin 4 consistently across `J_PDN_TELEM_QWIIC`, `Q_I2C_SDA/SCL`, `J_LINK_SIG`, `pdn`, and `logic`; no CAN or differential pairs on `pdn2`).
- **LCSC catalog verification:** All 56 unique LCSC codes in `electronics/pdn2/parts.csv` match their BOM MPN, value, and package in LCSC's catalog.

---

## 4. Items Not Verified from Datasheets Alone (Still Open)

1. **Final Gerber/PCB check for `U_BUCK` (`VQFN-20_RGY0020G`) & JLCPCB CPL rotations:** This review audited `electronics/pdn2/lib.pretty/` and `parts.csv`/`netlist.csv` (the design sources), not a generated `.kicad_pcb` or JLC CPL preview. Confirm the board layout was regenerated from the fixed `VQFN-20_RGY0020G` footprint and check pin-1 orientation on every IC, MOSFET, diode, LED, and inductor in JLCPCB's DFM preview before paying.
2. **`MTP2915-6R8MC` (`L_BUCK`) hot saturation curve above 30 A:** COILMX Rev A/0 publishes only a `25 °C` curve stopping at `30 A` and a typical `20%` drop at `40 A`. Hot saturation (`~31.2 A`) and post-knee collapse remain estimates requiring bench measurement.
3. **`LM5146-Q1` duty-cycle clamp bounds & fold rate:** `SNVSB32B` publishes only a typical offset (`0.2 + V_IN/75 V`) with no min/max or fold-down rate; scope a hard output short at `58.8 V` on bring-up.
4. **`TPS48111-Q1` internal `CS+` current limit without `R_SET` (R4)** and **`TPS25982` `IMON` floating behavior (N2):** Neither datasheet publishes the internal behavior for these non-standard terminations (installing `R_SET = 100 Ω` removes the `CS+` uncertainty).
5. **`XT30PW(2+2)-M.G.B` signal hole 3 vs 4 assignment:** Amass's drawing does not label which signal hole is contact 3 vs 4; harmless on `pdn2` because pads 3 and 4 are shorted together on `LINK_LOOP`.
6. **Downstream peripheral continuous OV tolerance (`Unitree L2` & 12 V fans):** Verify that the chosen fans and Unitree L2 tolerate `14.01 V` continuously (worst-case held regulation fault just below OVP trip).
