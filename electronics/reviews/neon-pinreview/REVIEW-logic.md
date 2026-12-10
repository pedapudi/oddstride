# Independent Engineering Review — `electronics/logic` PCB

- **Board reviewed:** `electronics/logic` (`parts.csv`: 293 entries — 258 JLC-populated, 6 owner hand-fitted THT per `HAND-FIT.md`, 3 DNP-by-design, 5 XIAO module footprints, 7 M3 mounting holes, 14 test/wire-tap pads; 52 unique LCSC codes verified against live LCSC catalog metadata and manufacturer datasheets).
- **Review method:** Pin-by-pin netlist audit (`electronics/logic/netlist.csv`), custom & stock footprint audit (`electronics/logic/lib.pretty/`, `electronics/pdn2/lib.pretty/`, KiCad 9 stock library), placement & pogo-pin coordinate verification (`electronics/logic/positions.csv`, `electronics/tools/out/logic/logic.kicad_pcb`, official Seeed `XIAO STM32C5.kicad_pcb` v1.0), cross-board interface check (`electronics/pdn2/`, `electronics/pdn/`), and independent first-principles recomputation of all thresholds, loads, power dissipations, tolerances, and margins from manufacturer datasheets.
- **Summary counts:** **293** parts checked (**52** logic LCSC codes + **1** mating `pdn2` XT30 verified) | **1 Error** | **10 Risks** | **7 Notes** | **6 Unverified items**.

---

## 1. Findings Table (Ordered Most Severe First)

| ID | Severity | Part Ref(s) | Pin(s) / Net(s) | What Is Wrong | Evidence (Maker Datasheet / Drawing) | Fix | Confidence |
|---|---|---|---|---|---|---|---|
| **E1** | **Error** | `J_UMBILICAL_LOGIC` (`XT30PW-M30.G.Y`, `C431092`), mating `pdn2:J_UMBILICAL_PDN` (`XT30PW-F20.G.Y`, `C2913282`) | Pad `1` (`+12V_LOGIC`), Pad `2` (`LOGIC_GND`) in `logic/lib.pretty/XT30PW-M.kicad_mod` & `pdn2/lib.pretty/XT30PW-F.kicad_mod` | **Reversed XT30 polarity on both boards.** In `XT30PW-M.kicad_mod` (mating face toward `-Y`), Pad `1` (`+12V_LOGIC`, silkscreen `+`) is placed at `x = +2.5 mm` (right) and Pad `2` (`LOGIC_GND`, silkscreen `-`) at `x = -2.5 mm` (left). On an Amass `XT30PW-M`, the **left (`-X`) pin is the square-cornered `+` terminal** and the **right (`+X`) pin is the 45°-chamfered `-` terminal**. The footprint author copied KiCad's `AMASS_XT30PW-F/M` pad numbers assuming Pad 1 = `+`, Pad 2 = `-`, whereas KiCad assigns Pad 1 = `-` (chamfered) and Pad 2 = `+` (square). `pdn2`'s `XT30PW-F.kicad_mod` has the mirror-image swap (Pad 1 `+12V_LOGIC` on the chamfered `-` snout at `-2.5 mm`, Pad 2 `GND` on the square `+` snout at `+2.5 mm`). While a straight-through XT30 umbilical between `pdn2` and `logic` would accidentally cancel the double inversion (carrying +12 V on the black/`-` wire), **plugging any standard bench XT30 supply lead into `J_UMBILICAL_LOGIC` applies `-12 V` directly to `+12V_LOGIC`**, which has **no reverse-polarity protection** and instantly destroys `U_BUCK_5V_BANK1/2` (`VIN` abs max `-0.3 V`) and `U_EFUSE_FAN_1/2` (`IN` abs max `-0.3 V`). Physical molded `+`/`-` marks on the Amass housings also contradict the PCB silkscreen. | Amass `XT30PW-M30.G.Y` Product Specification (`C431092`) pp. 2–3 (product photo, First-Angle mating-face drawing, 3D render: left = square `+`, right = 45° chamfer `-`); Amass `XT30PW-F` Spec V1.2 (`C2913282`) p. 2 (drawing & photo: left = chamfered `-`, right = square `+`); KiCad 9 `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal.kicad_mod` L341–406 & `AMASS_XT30PW-F_1x02_P2.50mm_Horizontal.kicad_mod` L371–436; Richtek `DS6243A/B-01` (June 2019) p. 8 (`VIN` min `-0.3 V`); TI `SLVSFC9C` (Rev May 2026) §6.1 p. 5 (`IN` min `-0.3 V`). | Swap Pad `1`/`2` coordinates and silkscreen `+`/`-` in `logic/lib.pretty/XT30PW-M.kicad_mod` so Pad `1` (`+12V_LOGIC`, `+`) is at `(-2.5, 0)` (square side) and Pad `2` (`LOGIC_GND`, `-`) is at `(+2.5, 0)` (chamfered side). Apply the matching fix in `pdn2/lib.pretty/XT30PW-F.kicad_mod` (Pad `1` `+` at `(+2.5, 0)`, Pad `2` `-` at `(-2.5, 0)`) and any `XT30PW-F_EXT` copy. Re-route both pours and verify against a physical Amass connector before fab. | **High** |
| **R1** | **Risk** | `POGO_XIAO1..4_CANH`, `POGO_XIAO1..4_CANL` (`YZ02615125R-01`, `C54799669`) | Pad `1` (`XIAO_INTERNAL_CANFD2_H`, `XIAO_INTERNAL_CANFD2_L`) mating XIAO STM32C5 `TP19`/`TP20` | **Only `0.28 mm` nominal lateral margin to copper pad edge on internal CAN-FD pogo pins.** Against Seeed's official `XIAO STM32C5.kicad_pcb` v1.0, the other 6 pogo pins per module (`TP4`, `TP14`, `TP12`, `TP13`, `TP5`, `TP6`) align to `0.000 mm`. Because `TP19` (`CANH`) and `TP20` (`CANL`) are `2.032 × 1.016 mm` pads on `1.502 mm` Y-pitch while `YZ02615125R-01` has a `2.0 mm` base (`2.1 mm` pad), the board staggers `CANH` (`+0.735 mm` X, `+0.229 mm` Y) and `CANL` (`-0.735 mm` X, `-0.102 mm` Y) diagonally. That leaves only **`0.281 mm`** from pogo center to the `+X` edge and **`0.279 mm`** to the `+Y` edge of `TP19`, and **`0.281 mm`** to the `-X` edge of `TP20`. Realistic lateral stack-up of a pluggable 2.54 mm female socket (`PM2.54-1x7PZZ-H8.5`) + hand-fitted XIAO pin header + SMD pogo tilt is `±0.35–0.50 mm`, risking open circuits on `CANH`/`CANL`. | Seeed Studio `XIAO_STM32C5_v1.0_SCH&PCB` (`XIAO STM32C5.kicad_pcb`: `U10` origin `(108.3477, 72.836)`, `TP19` `(-9.248, -4.276)` `2.032×1.016 mm`, `TP20` `(-9.248, -5.778)` `2.032×1.016 mm`); Xinyangze `YZ02615125R-01` Ver A.0 (2025.09.23, `Ø2.0 mm` base, `Ø0.90 mm` plunger); `electronics/tools/out/logic/logic.kicad_pcb`. | Use narrower-body pogo pins (`Ø1.0–1.3 mm` base) on `CANH`/`CANL` so both center on `x = -9.248 mm` (`1.016 mm` X-margin, `0.508 mm` Y-margin), or tighten the stagger so `CANH` moves back toward `y = -4.276 mm` with `≥ 0.45 mm` edge margin, and test contact across multiple seated modules. | **High** |
| **R2** | **Risk** | `U_EFUSE_FAN_1`, `U_EFUSE_FAN_2` (`TPS259470ARPWR`, `C2847910`) | Pin `5` (`IN` / `+12V_LOGIC`), Pin `6` (`OUT` / `FAN1_12V`, `FAN2_12V`) | **Missing local `IN` bypass capacitors (61–65 mm from nearest `+12V_LOGIC` cap) and no inductive-load clamp on `OUT`.** Neither fan eFuse has a local ceramic cap at pin `5` (`IN`); the nearest `+12V_LOGIC` cap (`C_BUCK5_B2_IN4`) is **61.1 mm** from `U_EFUSE_FAN_1` and **64.6 mm** from `U_EFUSE_FAN_2`, with XT30 umbilical inductance upstream. TI recommends `≥ 0.1 µF` ceramic closest to `IN`/`GND` for all applications; during a fast-trip short-circuit turn-off (`~5.6 A` in `< 1 µs`), unbypassed input inductance rings `+12V_LOGIC` upward (threatening `RT6243B` `20 V` abs max and `TPS259470A` internal bias stability). On `OUT`, `C_FAN1/2_OUT` (`10 µF 25 V X5R 0805`, `~3–4 µF` effective at 12 V) has no freewheeling Schottky diode against negative inductive flyback when shutting off a fan harness. | TI `TPS25947` Datasheet `SLVSFC9C` (Rev May 2026) §8.4.1 p. 62 (*"For all applications, TI recommends a ceramic decoupling capacitor of 0.1 µF or greater between the IN terminal and GND terminal... closest to IN and GND"*; TVS/Schottky guidance for inductive loads); Richtek `DS6243A/B-01` p. 8 (`VIN` max `20 V`). | Add a `100 nF 50 V X7R` (plus `1–10 µF 50 V` bulk) directly at pin `5` (`IN`) and pin `8` (`GND`) of both `U_EFUSE_FAN_1` and `U_EFUSE_FAN_2`. Optionally add a `B5819W` (already on BOM) freewheeling Schottky from `GND` to `FAN1_12V`/`FAN2_12V`. | **High** |
| **R3** | **Risk** | `U_USBC_UP_CC` (`TPS25810RVCR`), `J_USBC_UPSTREAM_DATA`, `U_USB_HUB_1` (`CH334R`), `Q_USB_VBUS_SENSE`, `Q_USB_RESET` | `USB_UP_CC1`/`CC2`, `USB_HOST_VBUS_RAW`, `USB_HUB_TREE_RST_N`, `HUB1_UP_DM`/`DP` | **USB-C power/data role conflict on `USB_UP`.** `U_USBC_UP_CC` is a DFP-only source controller (`CHG=H`, `CHG_HI=H` -> 3 A `Rp` advertisement; cold-socket VBUS until a sink `Rd` attaches), while `J_USBC_UPSTREAM_DATA` wires D+/D- to `U_USB_HUB_1` **upstream** (USB Device/UFP). Per USB Type-C spec, a standard DRP host seeing `Rp` becomes a Sink + USB Device — not a Host — unless forced into host mode in device-tree (`dr_mode = "host"`), which has **not been bench-verified** (`COMPUTE.md` Open Item #1). Moreover, plugging a laptop or unconfigured host (no `Rd`) leaves `USB_HOST_VBUS_RAW = 0 V`, so `Q_USB_VBUS_SENSE` stays OFF -> `Q_USB_RESET` stays ON -> both CH334R hubs are held permanently in reset. | TI `TPS25810` Datasheet `SLVSCR1C` (Rev July 2017) §8.3.1–8.3.5 pp. 13–15 (DFP-only `Rp` source, cold-socket VBUS); WCH `CH334/CH335` V2.91 §3.2.2 p. 11 (`RESET#` active-low); `electronics/COMPUTE.md` Open Item #1. | Bench-verify Orange Pi Zero 3W forced-host (`dr_mode = "host"`) behind a Type-C 3 A `Rp` source before ordering. If unreliable (or if bench laptop access is needed), separate SBC 5 V power from USB data or use a USB-PD controller supporting `DR_SWAP`. | **High** |
| **R4** | **Risk** | `U_BUCK_5V_BANK1/2` (`RT6243BGQVF`), `C_BUCK5_B1/B2_OUT1..8`, `L_BUCK5_B1/B2`, `U_USBC_UP_CC`/`PORT_1`/`PORT_2`, `U_USB_ESD`/`U_USBC_15W_ESD_1/2` | `+5V_SYS`, `+5V_USBC_BANK2` | **Effective `COUT` can fall below Richtek `88 µF` minimum; Bank 2 load-dump overshoot exceeds `TPS25810` rec max & `USBLC6-2` `VRM`.** Richtek `DS6243A/B-01` Table 2 Note 1 requires `COUT_MIN = 88 µF` **effective** at 400 kHz / 5 V (with `3.3 µH`). Each bank uses `8 × CL21A226MAQNNNE` (22 µF 25 V X5R 0805 ±20%); accounting for ~35–45% DC-bias loss at `5.15 V`, `-20%` tolerance, and `-10%` at `70°C` X5R gives `~72–88 µF` effective. With `L = 4.7 µH`, a `9 A -> 0 A` Bank 2 load dump yields `ΔV = L·I²/(2·C_eff·VOUT) ≈ 0.49 V` (`Vpeak ≈ 5.64–5.70 V` at `C_eff = 75 µF`), momentarily exceeding `TPS25810` recommended max `5.5 V` (`7 V` abs max) and `USBLC6-2SC6Y` standoff `VRM = 5.25 V` (Bank 2 steady-state max `5.209 V` is already `41 mV` below `VRM`, though `VBR(min) = 6.0 V`). Also, each `TPS25810` has only `10 µF` local `IN1` cap vs TI's `120 µF` recommendation near `IN1` for cold-socket hot-plugs. | Richtek `DS6243A/B-01` (June 2019) Table 2 Note 1 p. 12 (`COUT_MIN = 88 µF` effective); ST `USBLC6-2` `DS4260` Rev 7 Table 2 p. 2 (`VRM = 5.25 V`, `VBR(min) = 6.0 V`); TI `TPS25810` `SLVSCR1C` §6.3 p. 5 (`5.5 V` rec max), §9.2.2 p. 27 & §10.1 p. 33 (`120 µF` near `IN1`). | Add 2–4 more `22 µF` MLCCs or a `100–150 µF` low-ESR polymer capacitor on `+5V_USBC_BANK2` (near the three `TPS25810` `IN1` pins) and `+5V_SYS` so effective `COUT ≥ 120 µF` per bank. | **High** (exact Samsung DC-bias curve unverified; `88 µF` spec & soar physics exact) |
| **R5** | **Risk** | `POGO_XIAO1..4_*` (32× `YZ02615125R-01`), `J_USBC_DATA_15W_1/2`, `J_USBC_UPSTREAM_DATA` (`TYPE-C-31-M-12`), `U_USB_HUB_2` (`CH334R`) | Board thermal envelope (`airflow.json`) | **Component temperature limits overstated in `airflow.json`.** The thermal model assumes `85°C` for all 32 pogo pins (`"assumed 85 C"`) and all 3 USB-C receptacles (`"85 C"`). Actual maker ratings are **`+70°C`** for `YZ02615125R-01` and **`+80°C`** for `TYPE-C-31-M-12`. Using the model's `h = 40 W/m²K` rises (`+16.9°C` at `POGO_XIAO4_NRST`, `+29.7°C` at `J_USBC_DATA_15W_1`), at `40°C` bay air they are `56.9°C` and `69.7°C` (OK), **but at the `55.5°C` inlet ceiling they reach `72.4°C` (> 70°C) and `85.2°C` (> 80°C)**. `U_USB_HUB_2` (`CH334R`, `TA max = 85°C` on internal 5 V LDO) reaches `78.5°C` board + die rise at `55.5°C` air. Additionally, `airflow.json` still cites `"TI TPS56C215"` for the bucks and only `1.5 K` quiescent self-heating for `TPS25810` (ignoring `~0.31–0.47 W` switch conduction loss at `3 A`). | Xinyangze `YZ02615125R-01` Ver A.0 Note 5 (`-20°C ~ +70°C`); HRO `TYPE-C-31-M-12` Rev A Note 5 (`-30°C ~ +80°C`); WCH `CH334/CH335` V2.91 §5.1 p. 20 & §6.1 p. 26 (`TA = 85°C` max on internal LDO); `electronics/layout/logic/airflow.json`. | Update `airflow.json` limits (`70°C` pogo, `80°C` USB-C, `105°C` JST GH, `RT6243B` thermal model, `TPS25810` `3 A` loss) and verify bay airflow keeps `J_USBC_DATA_15W_1 < 80°C` and `POGO_XIAO4_* < 70°C` at maximum inlet temperature. | **High** |
| **R6** | **Risk** | `U_RGB_BUF` (`SN74LV1T34DCKR`), `J_ARGB`, `F_AUX_5V` | Pin `5` (`+5V_SYS`), Pin `4` (`Y` -> `SUP_WS2812_EXT_CHAIN`), `J_ARGB` pins `1` (`+5V_AUX`) & `2` (`DATA`) | **Cross-domain back-powering & unguarded external output on `U_RGB_BUF`.** `U_RGB_BUF` is supplied from `+5V_SYS` while the ARGB strip is powered from `+5V_AUX` (behind `F_AUX_5V`), with **no series resistor** on `SUP_WS2812_EXT_CHAIN`. If `F_AUX_5V` trips, `U_RGB_BUF` drives `5.09 V` directly into the unpowered WS2812B `DIN` pin (violating `VDD + 0.5 V` abs max). A cable short on the exposed `J_ARGB` `DATA` pin to `GND` or `5 V` directly shorts `U_RGB_BUF` output `Y` (abs max `±25 mA`). | TI `SN74LV1T34` Datasheet `SCLS743E` (Rev Feb 2024) §6.1 p. 4 (`IO` abs max `±25 mA`), §6.3 p. 5 (`Ioff` supported when `VCC = 0`); Worldsemi WS2812B spec (`VI ≤ VDD + 0.5 V`). | Insert a `330–470 Ω` 0603 series resistor between `U_RGB_BUF.4` and `J_ARGB.2` (limits fault/back-power current to `≤ 11–15 mA`). Optionally power `U_RGB_BUF` from `+5V_AUX` (`SN74LV1T34` `Ioff` protects input `A` when `+5V_AUX` is off). | **High** |
| **R7** | **Risk** | `U_XIAO_1..4` (`XIAO STM32C5`), `R_INT_CANFD_TERM_1/2`, `U_SUP_CANFD_PHY` | `XIAO_INTERNAL_CANFD2_H`/`L`, XIAO STM32C5 solder jumper `JP1` | **`HAND-FIT.md` omits mandatory cutting of `JP1` on all four XIAO STM32C5 modules.** `logic` already fits two fixed `120 Ω` resistors (`60 Ω` parallel). Each stock XIAO STM32C5 ships with **`JP1` shorted by default**, placing `120 Ω` (`3 × 360 Ω`) across `TP19`/`TP20`. Although `CHANGES.md` L9 notes cutting `JP1`, the owner's assembly checklist (`HAND-FIT.md`) omits it. Four uncut modules collapse the bus to **`20 Ω`** (even one uncut module drops it to **`40 Ω`**), below `TCAN1042HGV` and `TCAN3403` minimum `RL = 45 Ω`. | Seeed Studio `XIAO STM32C5` Schematic v1.0 p. 4 (`JP1 JP-2P-SHORT_Larger`, `R34/R35/R36 = 360 Ω`, manual cut note); TI `TCAN1042-Q1` `SLLSES9D` §7.7 p. 10 (`45 Ω ≤ RL ≤ 65 Ω`); `electronics/logic/HAND-FIT.md`. | Add explicit `JP1` cutting instructions and a post-seating `60 Ω` ohmmeter check across `XIAO_INTERNAL_CANFD2_H`/`L` to `HAND-FIT.md`. | **High** |
| **R8** | **Risk** | `R_CAN_TERM_1..4` (`120 Ω 1206`), `R_CAN_TERMB_1..4` (`220 Ω 0603`), `R_CAN_RX_SER_1..4` (`1 kΩ`), `U_CAN_PHY_1..4` | `CAN1..4_H_OUT`/`L_OUT`, `CAN1..4_PHY_RXD`/`MCU_RXD` | **Tight external CAN termination & fault-power margin; `1 kΩ` RX series R constrains 5 Mbps CAN-FD.** (1) Board permanently parallels `120 Ω || 220 Ω = 77.6 Ω` to match one `240 Ω` far-end resistor (`58.7 Ω`); attaching an early RobStride motor with internal `240 Ω` (or a `120 Ω` test dongle) drops `RL` to **`47.1 Ω`** (just above `45 Ω` min). (2) Under a `12 V` bus-to-bus fault, `R_CAN_TERMB_k` (`220 Ω 0603 0.1 W`) dissipates `0.65 W` (6.5× rating) and `R_CAN_TERM_k` (`120 Ω 1206 0.25 W`) dissipates `1.20 W` (4.8× rating); fine in normal CAN (`28 mW` / `52 mW`), but `0603` opens quickly on a fault. (3) `R_CAN_RX_SER_k` (`1 kΩ`) + `~15 pF` adds `~10–17 ns` delay (`t_r ≈ 33–55 ns`) — fine at **1 Mbps** RobStride CAN, but tight if ever pushed to **5 Mbps** CAN-FD (`200 ns` bit, `tPROP(LOOP2) max = 175 ns`). | TI `TCAN1042-Q1` `SLLSES9D` (Rev Oct 2021) §7.7–7.8 pp. 10–12 (`RL ≥ 45 Ω`, `tPROP(LOOP2) = 175 ns max`, `RXD tR/tF = 10 ns`), §9.3.6 p. 21 (fault power note). | Verify attached motors lack extra internal termination; if `5 Mbps` CAN-FD is ever required on `CAN1..4`, drop `R_CAN_RX_SER_1..4` to `100–220 Ω`. | **High** |
| **R9** | **Risk** | `F_AUX_5V` (`BSMD1812-150-24V`, `C883153`) | `+5V_SYS` -> `+5V_AUX` -> `J_ARGB.1` | **Thin PTC thermal hold-current margin at elevated bay temperature.** `BSMD1812-150-24V` (`Ihold = 1.50 A` at `25°C`) derates to **`0.95 A` at `60°C`**, **`0.82 A` at `70°C`**, and **`0.61 A` at `85°C`** (1-hour hold spec after single reflow, not continuous long-term rating). With `airflow.json` `rise40 = 12.3°C`, at `55.5°C` inlet air `F_AUX_5V` sits near `68°C` (`Ihold ≈ 0.85 A`), leaving minimal margin for the `0.8 A` ARGB budget. | BHFUSE `BSMD1812 Series` Rev 2025 p. 2, p. 5 (`Thermal Derating Chart`: `60°C = 0.95 A`, `70°C = 0.82 A`), p. 10 Warning #4. | Cap ARGB firmware brightness to `≤ 0.6 A` in warm bays, or change `F_AUX_5V` to `BSMD1812-200-24V` (`Ihold = 1.09 A` at `70°C`). | **High** |
| **R10** | **Risk** | `R_SUP_I2C_SDA_PU`, `R_SUP_I2C_SCL_PU` (`2.2 kΩ`), `U_RECOVERY` (`TCA9534PWR`), `J_LOGIC_OLED_I2C`, `J_QWIIC_SUP_PDN`, `pdn:R_PDN_PRI_SDA/SCL_PU` (`4.7 kΩ`) | `SUP_I2C_SDA`, `SUP_I2C_SCL` (bridged to `pdn` `+5V_LINK` via `pdn2:Q_I2C_SDA/SCL`) | **Narrow `TCA9534` `IOL` margin if external OLED module has on-board pull-ups.** Across `pdn2`'s `BSS138` level shifters, `logic`'s `2.2 kΩ` (to `+3V3_CLEAN`) and `pdn`'s `4.7 kΩ` (to `+5V_LINK`) sink **`2.30 mA` nom (`2.45 mA` max)** at `VOL = 0.4 V`. `TCA9534` guarantees `IOL = 3.0 mA min` at `VOL = 0.4 V` (`Tj ≤ 105°C`). Plugging a standard OLED breakout with built-in `4.7 kΩ` pull-ups pushes sink current to **`3.07 mA`**, exceeding `TCA9534` spec. | TI `TCA9534` `SCPS197D` (Rev Oct 2017) §6.3 p. 5 & §6.5 p. 6 (`SDA IOL = 3 mA min` at `0.4 V`, `Tj ≤ 105°C`); `pdn2/netlist.csv`; `pdn/netlist.csv`. | Ensure any OLED on `J_LOGIC_OLED_I2C` has its on-board I2C pull-ups removed, or raise `R_SUP_I2C_SDA_PU`/`SCL_PU` to `3.3–4.7 kΩ` (baseline sink `1.88–1.60 mA`). | **High** |
| **N1** | **Note** | `U_BUCK_5V_BANK1/2`, `C_BUCK5_B1/B2_BOOT`, `C_BUCK5_B1/B2_IN1..4` | `BUCK5_B1/B2_BOOT`, `+12V_LOGIC` | `BOOT` trace width is `0.16 mm` (`6.3 mil`, per `CHANGES.md`) vs Richtek's `≥ 20 mil` (`0.51 mm`) guideline; pure ceramic `CIN` on `+12V_LOGIC` would ring `> 20 V` if hot-plugged live (safe during normal `pdn2` eFuse soft-start; never hot-plug XT30 live). | Richtek `DS6243A/B-01` §Layout p. 28 (`≥ 20 mil` BOOT) & p. 24 (ceramic hot-plug ringing); Amass `XT30PW-M` p. 3 warning. | Widen `BOOT` traces if revising layout; always power off before mating XT30. | **High** |
| **N2** | **Note** | `R_BUCK5_EN_T` (`100 kΩ`), `R_BUCK5_EN_B` (`22 kΩ`), `U_BUCK_5V_BANK1/2` | `BUCK5_EN` | `parts.csv` notes quote `2.16 V` at `12 V`, omitting the `IENDN = 2.5 µA typ` internal pull-down on each of the two `RT6243B` `EN` pins (`-90 mV` shift -> `2.07 V` at `12 V`; actual `VIN_on ≈ 7.21 V` typ vs `6.71 V` ideal). Functionally fine. | Richtek `DS6243A/B-01` §Electrical Characteristics p. 9 (`IENDN = 2.5 µA typ`, `VEN_R = 1.21 V`, `VEN_F = 1.10 V`). | Update BOM note if desired; no hardware change needed. | **High** |
| **N3** | **Note** | `U_USB_HUB_1/2` (`CH334R`), `C_USB_HUB1/2_DEC`, `Y_USB_HUB1/2` (`X322512MSB4SI`) | `HUB1/2_VDD33_LOCAL`, `HUB1/2_XI/XO`, `USB_HUB_TREE_RST_N` | **Resolves earlier readiness open item V1:** Official WCH `CH334/CH335` V2.91 confirms all 16 pins, active-low `RESET#/CDP` with internal `~25 kΩ` pull-up (open-drain `Q_USB_RESET` is exact datasheet-compliant), and internal `~16 pF` crystal load caps (no external caps recommended). Minor margins: `1 µF` on `VDD33` meets minimum spec (WCH notes `10–22 µF` improves hot-plug brownout immunity), and `20 pF` crystal on `~16 pF` internal load pulls slightly high (~+30–100 ppm, well inside USB 2.0 `±500 ppm`). | WCH `CH334/CH335` Datasheet V2.91 p. 2 Fig 1-1, p. 4 Table 1-3, p. 11 §3.2.2, p. 19 §4.2, p. 26 §6.1; YXC `YSX321SL` (`C9002`, `CL = 20 pF`). | Optional: upgrade `C_USB_HUB1/2_DEC` to `10 µF` (`CL21A106KAYNNNE` already on BOM) on a future spin. | **High** |
| **N4** | **Note** | `U_EFUSE_FAN_1/2` (`VQFN-HR-10_RPW0010A_2x2mm.kicad_mod`) | Pads `5` (`IN`) & `6` (`OUT`) | Custom footprint places `100%` solid paste (`0.30 × 2.40 mm`) on pads `5` and `6` across a `0.20 mm` gap, whereas TI recommends `0.28 mm` wide, 2-segment `82%`-area paste apertures to prevent `IN`-to-`OUT` solder bridging. | TI `SLVSFC9C` p. 74 (`RPW0010A` Example Stencil Design: `82%` split paste); `logic/lib.pretty/VQFN-HR-10_RPW0010A_2x2mm.kicad_mod`. | Split paste aperture on pads `5`/`6` to match TI p. 74 on next layout edit, or confirm JLC stencil reduction. | **High** |
| **N5** | **Note** | `J_QWIIC_SUP_PDN`, `Q_REC_BOOT` (`AO3401A`), `R_REC_BOOT_1..4` | `J_QWIIC_SUP_PDN.1` (`LOGIC_GND`), `SUP_REC_BOOT`, `XIAO1..4_BOOT0_PAD` | Two bench-operation quirks: (1) `pdn2:J_PDN_TELEM_QWIIC` pin `1` is `NC` (intentional ground-loop break when XT30 is mated), so bench-testing `logic` + `pdn2` I2C without the XT30 leaves no ground return. (2) Pressing the physical `BOOT` button (`K2`) on a seated XIAO STM32C5 drives `SUP_REC_BOOT` via `R_REC_BOOT_k` (`1 kΩ`), holding the other three modules' `BOOT0` pins at `~1.71 V` (undefined logic region). | `pdn2/netlist.csv` (`J_PDN_TELEM_QWIIC.1 = NC`); Seeed `XIAO STM32C5` v1.0 p. 6 (`K2`, `R30 = 1 kΩ`, `R27 = 100 kΩ`). | Always mate XT30 (or add a bench GND jumper) before `pdn2` I2C testing; use `U_RECOVERY` (not physical `K2`) for in-socket DFU recovery. | **High** |
| **N6** | **Note** | `REVIEW-CONTEXT.md`, `parts.csv`, `U_RGB_BUF`, `U_SYNC_STAR_BUF` | Doc accuracy & `NC` pin consistency | Documentation drift: (a) `REVIEW-CONTEXT.md` `FANS` goal still mentions *"PTC (D106)"* (replaced by `TPS259470A` eFuses); (b) `SUPERVISOR` goal still lists *"buttons"* (removed L52/L72) and omits `populate=0` DNP status on `J_USBC_SUP`/`Q_SUP_USB_DM/DP`; (c) `parts.csv` notes on `R_CAN_TERM_1..4` still reference a removed jumper shunt (*"In circuit while the H shunt sits on TERM-BUS"*); (d) `U_RGB_BUF.1` (`NC`) ties to `LOGIC_GND` while `U_SYNC_STAR_BUF.1` (`NC`) floats (both valid per TI `SCLS743E` Table 5-1). | `REVIEW-CONTEXT.md`; `electronics/logic/parts.csv`; TI `SCLS743E` Table 5-1 p. 3. | Clean up stale prose notes so bring-up documentation matches assembled hardware. | **High** |
| **N7** | **Note** | `D_XIAO_VBUS_1..4`, `D_XIAO_SUP_VBUS` (`B5819W SL`) | `XIAO1..4_VBUS_5V_IN`, `XIAO_SUP_VBUS_5V_IN` | Both XIAO STM32C5 (p. 4) and XIAO ESP32-C5 (p. 4) set their onboard `TPS2116` priority supervisor `PR1` to `4.33 V` (`100k/30k`), while `SGM40567` drives floating `VBAT` (`1 µF`) to `4.2 V`. With Bank 1 `5.09 V` (`5.03 V` min) minus `B5819W` `VF` (`0.31–0.45 V` at `0.15–0.30 A`, `0.60 V` max at `1 A`), `VBUS` sits at `4.58–4.78 V` (`0.25–0.45 V` above `4.33 V`). Adequate at normal `~150–250 mA` XIAO draw, but heavy `5 V` droop or `> 0.6 A` load on a XIAO could trigger `TPS2116` switchover chatter onto the unbacked `VBAT` cap. | Seeed `XIAO STM32C5` v1.0 p. 4 (`U5 TPS2116`, `PR1 = 4.33 V`); Seeed `XIAO ESP32-C5` V1.1 p. 4 (`U8 TPS2116`, `PR1 = 4.33 V`); JCET `B5819W` Rev D Mar 2015 pp. 1–2 (`VF = 0.6 V max @ 1 A`, `~0.31 V typ @ 0.15 A`). | Keep per-XIAO 3.3 V external expansion loads (`J_EXP_B_1..4`) light (`< 250 mA`); Bank 1 `5.09 V` setpoint is well chosen. | **High** |

---

## 2. Per-Subsystem Audits (All 18 Subsystems)

> **Notation:** All pad numbers and nets match `electronics/logic/netlist.csv` and `electronics/logic/parts.csv`. All 52 logic LCSC codes were verified against LCSC catalog metadata (MPN, package, voltage/tolerance/power ratings match; only trivial catalog suffix `2.54-1*1P` vs `2.54-1*1PPin` on `C81276`). KiCad `D_SOD-123` and `LED_0603_1608Metric` assign Pad `1 = K` (cathode, `x < 0`) and Pad `2 = A` (anode, `x > 0`), consistent with `rotation_offsets.csv` JLC CPL verification (`KT-0603R` and `B5819W SL` at `0°`).

---

### 2.1 `POWER_IN` (20 parts)

**Multi-pin & polarized 2-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name | Net | Status / Finding |
|---|---|---|---|---|
| `J_UMBILICAL_LOGIC` (`XT30PW-M30.G.Y` / `C431092`, user-fitted) | 1 | `+` (square corner, left `-X` per Amass) | `+12V_LOGIC` | **ERROR (E1):** Footprint puts Pad 1 at `+2.5 mm` (chamfered `-` side) |
| `J_UMBILICAL_LOGIC` | 2 | `-` (chamfered corner, right `+X` per Amass) | `LOGIC_GND` | **ERROR (E1):** Footprint puts Pad 2 at `-2.5 mm` (square `+` side) |
| `J_UMBILICAL_LOGIC` | MP | Metal mounting pegs (2× `Ø1.0 mm`) | *(NC)* | OK (isolated mechanical pegs) |
| `LED_LOGIC_12V` (`KT-0603R` / `C2286`) | 1 | Cathode (K) | `LOGIC_GND` | OK |
| `LED_LOGIC_12V` | 2 | Anode (A) | `LED_LOGIC_12V_A` | OK |
| `LED_LOGIC_5V` (`KT-0603R` / `C2286`) | 1 | Cathode (K) | `LOGIC_GND` | OK |
| `LED_LOGIC_5V` | 2 | Anode (A) | `LED_LOGIC_5V_A` | OK |

*(Other parts in `POWER_IN`: `F_AUX_5V` non-polarized PTC, `R_LED_LOGIC_12V`, `R_LED_LOGIC_5V`, `H_LOGIC_HS_M3_1..7` M3 holes, `TP_12V_LOGIC`, `TP_TAP_12V`, `TP_TAP_5V`, `TP_TAP_3V3`, `TP_TAP_GND_1/2`.)*

**Passives & protection:**
- `F_AUX_5V` (`BSMD1812-150-24V`, `C883153`): `Vmax = 24 V` (on `5.09 V`, OK), `Imax = 40 A`, `Ihold(25°C) = 1.50 A`, `Itrip(25°C) = 3.00 A`, `R1max = 0.160 Ω` (`0.128 V` drop / `0.102 W` at `0.8 A`). **Risk (R9):** Derates to `0.95 A` at `60°C` and `0.82 A` at `70°C` (BHFUSE Rev 2025 p. 5).
- `R_LED_LOGIC_12V` (`4.7 kΩ 1% 0603 0.1 W`): at `12 V` (`12.6 V` max), `I_LED = (12.0 - 2.0)/4.7k = 2.13 mA` (`2.32 mA` max at `VF = 1.8 V`), `P_R = 25.1 mW max` (25% of 0.1 W). OK.
- `R_LED_LOGIC_5V` (`1 kΩ 1% 0603 0.1 W`): at `5.09 V` (`5.15 V` max), `I_LED = 3.09 mA` (`3.58 mA` max), `P_R = 12.7 mW max`. OK.

**Verdict:** **Fails** until **E1** (reversed `XT30PW-M` footprint polarity) is fixed. `XT30PW-M` current rating (`15 A` UL1977) adequately covers the `7.49 A`–`10.81 A` `pdn2` eFuse-limited load. `F_AUX_5V` meets the `0.8 A` ARGB budget at `40°C` bay air (`~52°C` PTC -> `Ihold ≈ 1.06 A`), but margin disappears near the `55.5°C` bay ceiling (**R9**).

---

### 2.2 `BUCK1` (`+5V_SYS`, 30 parts)

**Multi-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name (`DS6243A/B-01` p. 2) | Net | Status / Finding |
|---|---|---|---|---|
| `U_BUCK_5V_BANK1` (`RT6243BGQVF` / `C47805975`) | 1 | `BOOT` | `BUCK5_B1_BOOT` | OK (Note **N1**: `0.16 mm` trace vs `≥ 20 mil` rec) |
| `U_BUCK_5V_BANK1` | 2, 11 | `VIN` | `+12V_LOGIC` | OK (`12 V` vs `4.5–17 V` rec, `20 V` abs max; Note **N1** ceramic hot-plug) |
| `U_BUCK_5V_BANK1` | 3, 4, 5, 8, 9, 10 | `PGND` | `LOGIC_GND` | OK |
| `U_BUCK_5V_BANK1` | 6, 7 | `SW` | `BUCK5_B1_SW` | OK |
| `U_BUCK_5V_BANK1` | 12 | `AGND` | `LOGIC_GND` | OK |
| `U_BUCK_5V_BANK1` | 13 | `FB` | `BUCK5_B1_FB` | OK |
| `U_BUCK_5V_BANK1` | 14 | `SS` | `BUCK5_B1_SS` | OK |
| `U_BUCK_5V_BANK1` | 15 | `EN` | `BUCK5_EN` | OK (Note **N2**) |
| `U_BUCK_5V_BANK1` | 16 | `PGOOD` | `LOGIC_5V_PGOOD` | OK (wired-AND open-drain with `BUCK2` + `10 kΩ` pull-up to `+3V3_CLEAN`) |
| `U_BUCK_5V_BANK1` | 17 | `VREG5` | `BUCK5_B1_VREG5` | OK (`10 µF 25 V` bypass, ≥ `1 µF` min) |
| `U_BUCK_5V_BANK1` | 18 | `MODE` | `BUCK5_B1_MODE` | OK (`200k/10k` = `10k` to GND, `200k` to VREG5 -> Mode 2: FCCM, `ILIM_1`, `400 kHz`, `DS6243A/B-01` Table 1 p. 11) |
| `L_BUCK5_B1` (`SRP1265A-4R7M` / `C2041465`) | 1, 2 | Winding | `BUCK5_B1_SW`, `+5V_SYS` | OK (`Irms = 13.5 A`, `Isat = 28 A`, `DCR = 7.4 mΩ max`, `-40..+150°C`) |

*(Footprint check: KiCad `Texas_RNN0018A` matches Richtek `VQFN-18L 3.5x3.5 (FC)` `DS6243A/B-01` pp. 30–31 to `0.000 mm` on all 18 pin centers.)*

**Passives & recomputed numbers:**
- **Output voltage:** `R_BUCK5_B1_FB_TOP = 46.4 kΩ 0.1%`, `R_BUCK5_B1_FB_BOT = 6.2 kΩ 0.1%`, `VFB = 0.600 V ±1%` (at `25°C`, `DS6243A/B-01` p. 9):
  `VOUT = 0.600 × (1 + 46.4/6.2) = 5.0903 V` nom (`5.0305–5.1503 V` at `25°C`; additional temp drift applies over `-40..125°C`). `R_BUCK5_B1_FB_RT = 100 Ω 1%` + `C_BUCK5_B1_FF = 100 pF 50 V C0G` matches Table 2 Note 2 p. 12.
- **Shared EN divider (`R_BUCK5_EN_T = 100 kΩ`, `R_BUCK5_EN_B = 22 kΩ`):** Feeds **two** `RT6243B` EN pins (`IENDN = 2.5 µA typ` each). Ideal `V_EN(12 V) = 2.164 V`; actual `V_EN(12 V) = 2.074 V`. Turn-on `VIN_on = 7.21 V` typ (`6.82–7.61 V`), turn-off `VIN_off = 6.60 V` typ (**N2**).
- **Soft-start (`C_BUCK5_B1_SS = 100 nF 50 V X7R`):** `tSS = 100 nF × 0.6 V / 6 µA = 10.0 ms` typ (`7.64–13.33 ms`).
- **Inductor ripple (`4.7 µH ±20%`, `400 kHz ±15%`):** `ΔIL = 1.56 A` nom (`2.49 A` worst-case at `13.5 V`, `3.76 µH`, `340 kHz`). Peak current at `6 A` load = `7.25 A` (`<< 28 A` `Isat`). Valley current limit `ILIM_1 = 11.73–15.87 A` (min peak `~12.5 A`, safely above `6 A` rail load).
- **Input/output capacitors:** `C_BUCK5_B1_IN1..4` (`4 × 10 µF 50 V X5R 1206`) + `2 × 100 nF 50 V X7R` (`50 V >> 12 V`, OK; watch `85°C` X5R temp rating near buck); `C_BUCK5_B1_BOOT` (`100 nF 50 V X7R`, OK); `C_BUCK5_B1_OUT1..8` (`8 × 22 µF 25 V X5R 0805`): **Risk (R4)** — effective capacitance after DC bias + tolerance + temperature is `~72–88 µF`, right on/below Richtek's `88 µF` effective minimum.
- `R_5V_PGOOD_PU` (`10 kΩ 1%` to `+3V3_CLEAN`): `0.33 mA` sink (vs `1 mA` PGOOD spec). OK.

**Verdict:** Meets `5.09 V / ~3–6 A` system rail goal electrically with healthy inductor and current-limit margins, subject to **R4** (marginal effective `COUT`) and **N1/N2**.

---

### 2.3 `BUCK2` (`+5V_USBC_BANK2`, 26 parts)

**Multi-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name | Net | Status / Finding |
|---|---|---|---|---|
| `U_BUCK_5V_BANK2` (`RT6243BGQVF` / `C47805975`) | 1 | `BOOT` | `BUCK5_B2_BOOT` | OK (Note **N1**) |
| `U_BUCK_5V_BANK2` | 2, 11 | `VIN` | `+12V_LOGIC` | OK |
| `U_BUCK_5V_BANK2` | 3–5, 8–10, 12 | `PGND` / `AGND` | `LOGIC_GND` | OK |
| `U_BUCK_5V_BANK2` | 6, 7 | `SW` | `BUCK5_B2_SW` | OK |
| `U_BUCK_5V_BANK2` | 13 | `FB` | `BUCK5_B2_FB` | OK |
| `U_BUCK_5V_BANK2` | 14 | `SS` | `BUCK5_B2_SS` | OK |
| `U_BUCK_5V_BANK2` | 15 | `EN` | `BUCK5_EN` | OK (Note **N2**) |
| `U_BUCK_5V_BANK2` | 16 | `PGOOD` | `LOGIC_5V_PGOOD` | OK |
| `U_BUCK_5V_BANK2` | 17 | `VREG5` | `BUCK5_B2_VREG5` | OK |
| `U_BUCK_5V_BANK2` | 18 | `MODE` | `BUCK5_B2_MODE` | OK (Mode 2: FCCM, `ILIM_1`, `400 kHz`) |
| `L_BUCK5_B2` (`SRP1265A-4R7M` / `C2041465`) | 1, 2 | Winding | `BUCK5_B2_SW`, `+5V_USBC_BANK2` | OK |

**Passives & recomputed numbers:**
- **Output voltage:** `R_BUCK5_B2_FB_TOP = 47.0 kΩ 0.1%`, `R_BUCK5_B2_FB_BOT = 6.2 kΩ 0.1%`:
  `VOUT = 0.600 × (1 + 47.0/6.2) = 5.1484 V` nom (`5.0879–5.2091 V` at `25°C`). Compensates `TPS25810` `34–52 mΩ` drop (`0.10–0.16 V` at `3 A`) cleanly so downstream USB-C ports stay `> 4.90 V`.
- **Current & thermal margin:** Three `3 A` USB-C ports = `9.0 A` max sustained (`< 11.73 A` min valley limit -> `I_valley = 9.0 - 0.78 = 8.22 A`, OK; peak `= 9.78 A`, `<< 28 A` `Isat`). `P_inductor = 9² × 7.4 mΩ = 0.60 W`.
- **Capacitors:** Same `4 × 10 µF 50 V X5R` input + `8 × 22 µF 25 V X5R` output. **Risk (R4):** Effective `COUT ≈ 72–88 µF` (`< 88 µF` min) gives `0.49 V` load-dump soar on `9 A -> 0 A` (`Vpeak ≈ 5.64–5.70 V` > `TPS25810` `5.5 V` rec max and `USBLC6-2` `5.25 V` `VRM`). Input caps `C_BUCK5_B2_IN1..4` are among the hottest X5R (`85°C`) parts on the board (`airflow.json` `rise40 = 34.3°C` -> `74.3°C` at `40°C` air, `89.8°C` at `55.5°C` ceiling!).

**Verdict:** Meets `5.15 V / 9 A` steady-state USB-C bank goal, but carries **R4** (add output bulk capacitance) and tight X5R thermal margin at `55.5°C` ceiling (**R5**).

---

### 2.4 `LDO` (`+3V3_CLEAN`, 5 parts)

**Multi-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name (`SBVS160C` p. 3) | Net | Status / Finding |
|---|---|---|---|---|
| `U_LDO_3V3_CLEAN` (`TLV1117LV33DCYR` / `C138800`) | 1 | `GND` | `LOGIC_GND` | OK |
| `U_LDO_3V3_CLEAN` | 2 (incl. tab) | `OUT` | `+3V3_CLEAN` | OK (`SOT-223-3_TabPin2` ties tab to pin 2) |
| `U_LDO_3V3_CLEAN` | 3 | `IN` | `+5V_SYS` | OK (`5.09 V` vs `5.5 V` rec max, `6.0 V` abs max) |

*(Other parts: `C_LDO3V3_IN`, `C_LDO3V3_OUT`, `TP_3V3_CLEAN`, `TP_LOGIC_GND`.)*

**Passives & recomputed numbers:**
- `C_LDO3V3_IN` (`10 µF 25 V X5R 0805`), `C_LDO3V3_OUT` (`22 µF 25 V X5R 0805`): TI `SBVS160C` §8.2.2.1 p. 13 specifies `≥ 0.5 µF` effective ceramic `COUT` and stability with **0 Ω ESR** (`~12–16 µF` effective at `3.3 V` -> ample margin).
- **Load & thermal budget:** On-board loads (`5× TCAN1042 VIO` `1.5 mA`, `U_RECOVERY` + `BOOT0` `~1.5 mA`, `U_SYNC_STAR_BUF` + `LED_SYNC_1KHZ` `3 mA`, `LED_LOGIC_3V3` `3 mA`, `LED_CANFD1_ACT` `3 mA`, pull-ups `~5 mA`, `pdn2 TMP1075` `0.5 mA`) = **`~18 mA`**, plus OLED (`~20–50 mA`) = **`~40–70 mA` typical** (leaves `> 900 mA` of the `1 A` rating for `J_EXP_A_1..4`/`J_EXP_SUP`). At `150 mA`, `PD = (5.09 - 3.30) × 0.15 = 0.269 W` (`ΔTJ ≈ 18°C` at `RθJA = 67.3°C/W`); even at `500 mA`, `PD = 0.895 W` (`ΔTJ ≈ 60°C`, `TJ < 125°C` at `40°C` bay air). Dropout `VDO = 0.455 V` max at `1 A` vs `1.79 V` headroom.

**Verdict:** **Meets goal cleanly** with wide electrical, stability, and thermal margins.

---

### 2.5 `USB_UP` (12 parts)

**Multi-pin & polarized parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name | Net | Status / Finding |
|---|---|---|---|---|
| `U_USBC_UP_CC` (`TPS25810RVCR` / `C133131`) | 1 | `FAULT#` | *(NC)* | OK (open-drain output) |
| `U_USBC_UP_CC` | 2, 3, 4 | `IN1`, `IN1`, `IN2` | `+5V_USBC_BANK2` | OK (**R4**: `10 µF` local vs `120 µF` rec) |
| `U_USBC_UP_CC` | 5, 6, 7, 8 | `AUX`, `EN`, `CHG`, `CHG_HI` | `+5V_USBC_BANK2` | OK (3 A Type-C DFP `Rp` enabled; **R3** role conflict) |
| `U_USBC_UP_CC` | 9, 10 | `REF_RTN`, `REF` | `USBUP_REF_RTN`, `USBUP_REF` | OK (`100 kΩ 1% ±100 ppm` Kelvin pair, `SLVSCR1C` p. 5) |
| `U_USBC_UP_CC` | 11, 13 | `CC1`, `CC2` | `USB_UP_CC1`, `USB_UP_CC2` | **Risk (R3):** Presents 3 A `Rp` (DFP) to SBC host |
| `U_USBC_UP_CC` | 12, 21 | `GND`, `EP` | `LOGIC_GND` | OK |
| `U_USBC_UP_CC` | 14, 15 | `OUT` | `USB_HOST_VBUS_RAW` | OK (cold-socket VBUS; **R3** keeps hubs in reset if no `Rd`) |
| `U_USBC_UP_CC` | 16–20 | `DEBUG#`, `AUDIO#`, `POL#`, `UFP#`, `LD_DET#` | *(NC)* | OK (open-drain status outputs) |
| `J_USBC_UPSTREAM_DATA` (`TYPE-C-31-M-12` / `C165948`) | A1/B1/A12/B12/S1 | `GND` / Shell | `LOGIC_GND` | OK |
| `J_USBC_UPSTREAM_DATA` | A4/B4/A9/B9 | `VBUS` | `USB_HOST_VBUS_RAW` | OK (`5 A` rated; **R5** `80°C` temp limit) |
| `J_USBC_UPSTREAM_DATA` | A5, B5 | `CC1`, `CC2` | `USB_UP_CC1`, `USB_UP_CC2` | OK (**R3**) |
| `J_USBC_UPSTREAM_DATA` | A6/B6, A7/B7 | `DP1/2`, `DN1/2` | `USB_UP_DP_CONN`, `USB_UP_DN_CONN` | OK (polarity verified end-to-end) |
| `J_USBC_UPSTREAM_DATA` | A8, B8 | `SBU1`, `SBU2` | *(NC)* | OK |
| `U_USB_ESD` (`USBLC6-2SC6Y` / `C7519`) | 1, 6 | `I/O1` (flow-through) | `USB_UP_DN_CONN`, `HUB1_UP_DM` | OK |
| `U_USB_ESD` | 2 | `GND` | `LOGIC_GND` | OK |
| `U_USB_ESD` | 3, 4 | `I/O2` (flow-through) | `USB_UP_DP_CONN`, `HUB1_UP_DP` | OK |
| `U_USB_ESD` | 5 | `VBUS` | `USB_HOST_VBUS_RAW` | OK (**R4**: thin `VRM = 5.25 V` margin on load dump) |
| `Q_USB_VBUS_SENSE` (`AO3400A` / `C20917`) | 1(G), 2(S), 3(D) | `G`, `S`, `D` | `USB_HOST_VBUS_RAW`, `LOGIC_GND`, `USB_NO_VBUS` | OK (`Vgs(th) = 0.65–1.45 V`; turns ON at `5 V` VBUS) |
| `Q_USB_RESET` (`AO3400A` / `C20917`) | 1(G), 2(S), 3(D) | `G`, `S`, `D` | `USB_NO_VBUS`, `LOGIC_GND`, `USB_HUB_TREE_RST_N` | OK (pulls `RESET#` low when VBUS absent; releases Hi-Z when VBUS present) |
| `J_SBC_SYNC` (`HX PZ2.54-1x2P ZZ` / `C32713268`, user-fitted) | 1, 2 | `GND`, `SYNC_IN` | `LOGIC_GND`, `SBC_SYNC_RAW` | OK (`3 A` rated) |

**Passives:** `R_USBUP_REF` (`100 kΩ 1% ±100 ppm` `C25803`, exact TI spec), `R_UP_VBUS_BLEED` (`10 kΩ`, bleeds `10 µF` in `τ = 100 ms`), `R_USB_RESET_BIAS` (`100 kΩ` to `+3V3_CLEAN`, pulls `USB_NO_VBUS` to `3.3 V` when `Q_USB_VBUS_SENSE` is OFF -> `VGS = 3.3 V >> 1.45 V`), `C_USBUP_IN` (`10 µF 25 V X5R`), `C_USBUP_IN_HF` (`100 nF 50 V X7R`), `C_SBCHDR_OUT` (`10 µF 25 V X5R`, matches TI `10 µF` `OUT` rec).

**Verdict:** Hardware wiring is internally consistent, but **carries major architectural Risk (R3)**: one-cable forced-host USB-C over a 3 A `Rp` DFP source is non-standard and unverified on Orange Pi Zero 3W hardware, and blocks bench laptop connection.

---

### 2.6 `USB_PORT1` (8 parts) & 2.7 `USB_PORT2` (7 parts)

**Multi-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name | Net (`PORT1` / `PORT2`) | Status / Finding |
|---|---|---|---|---|
| `U_USBC_PORT_1` / `U_USBC_PORT_2` (`TPS25810RVCR` / `C133131`) | 1, 16–20 | `FAULT#`, `DEBUG#`, `AUDIO#`, `POL#`, `UFP#`, `LD_DET#` | *(NC)* | OK (open-drain outputs) |
| `U_USBC_PORT_1` / `U_USBC_PORT_2` | 2–8 | `IN1`, `IN2`, `AUX`, `EN`, `CHG`, `CHG_HI` | `+5V_USBC_BANK2` | OK (3 A Type-C DFP; **R4** `10 µF` local `IN1` cap) |
| `U_USBC_PORT_1` / `U_USBC_PORT_2` | 9, 10 | `REF_RTN`, `REF` | `USBC1/2_REF_RTN`, `USBC1/2_REF` | OK (`100 kΩ 1% ±100 ppm`) |
| `U_USBC_PORT_1` / `U_USBC_PORT_2` | 11, 13 | `CC1`, `CC2` | `USBC_DATA_15W_1/2_CC1`, `_CC2` | OK |
| `U_USBC_PORT_1` / `U_USBC_PORT_2` | 12, 21 | `GND`, `EP` | `LOGIC_GND` | OK |
| `U_USBC_PORT_1` / `U_USBC_PORT_2` | 14, 15 | `OUT` | `USBC_DATA_15W_1/2_VBUS` | OK (`ILIM = 3.09–3.71 A` typ `3.4 A`, `SLVSCR1C` p. 7) |
| `J_USBC_DATA_15W_1` / `J_USBC_DATA_15W_2` (`TYPE-C-31-M-12` / `C165948`) | A1/B1/A12/B12/S1 | `GND` / Shell | `LOGIC_GND` | OK |
| `J_USBC_DATA_15W_1` / `J_USBC_DATA_15W_2` | A4/B4/A9/B9 | `VBUS` | `USBC_DATA_15W_1/2_VBUS` | OK (**R5**: `J_USBC_DATA_15W_1` reaches `85.2°C > 80°C` at `55.5°C` ceiling) |
| `J_USBC_DATA_15W_1` / `J_USBC_DATA_15W_2` | A5, B5 | `CC1`, `CC2` | `USBC_DATA_15W_1/2_CC1`, `_CC2` | OK |
| `J_USBC_DATA_15W_1` / `J_USBC_DATA_15W_2` | A6/B6, A7/B7 | `DP1/2`, `DN1/2` | `USBC_15W_1/2_DP_CONN`, `_DN_CONN` | OK |
| `J_USBC_DATA_15W_1` / `J_USBC_DATA_15W_2` | A8, B8 | `SBU1`, `SBU2` | *(NC)* | OK |
| `U_USBC_15W_ESD_1` / `U_USBC_15W_ESD_2` (`USBLC6-2SC6Y` / `C7519`) | 1, 6 | `I/O1` | `USBC_15W_1/2_DN_CONN`, `USB_EXP1/2_DM` | OK |
| `U_USBC_15W_ESD_1` / `U_USBC_15W_ESD_2` | 2 | `GND` | `LOGIC_GND` | OK |
| `U_USBC_15W_ESD_1` / `U_USBC_15W_ESD_2` | 3, 4 | `I/O2` | `USBC_15W_1/2_DP_CONN`, `USB_EXP1/2_DP` | OK |
| `U_USBC_15W_ESD_1` / `U_USBC_15W_ESD_2` | 5 | `VBUS` | `USBC_DATA_15W_1/2_VBUS` | OK (**R4** `VRM = 5.25 V`) |

**Passives:** `R_USBC1/2_REF` (`100 kΩ 1% ±100 ppm`), `C_USBC1/2_IN` (`10 µF 25 V X5R`), `C_USBC1/2_IN_HF` (`100 nF 50 V X7R`), `C_USBC_15W_VBUS_1/2` (`10 µF 25 V X5R`), plus `TP_USBC_DATA_15W_1_VBUS`. All rated with ample voltage margin.

**Verdict:** Both downstream 15 W (`5 V / 3 A`) USB-C ports are wired correctly per `TPS25810` `SLVSCR1C` Fig 20 and `USBLC6-2` `DS4260`. Watch **R4** (bulk `IN1` capacitance & load-dump soar) and **R5** (`J_USBC_DATA_15W_1` `80°C` limit near Bank 2 buck).

---

### 2.8 `USB_HUBS` (10 parts)

**Multi-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name (`CH334/CH335` V2.91 Table 1-3 p. 4) | Net (`HUB_1` / `HUB_2`) | Status / Finding |
|---|---|---|---|---|
| `U_USB_HUB_1` (`CH334R` / `C4154405`) | 1, 2 | `DM4`, `DP4` | `HUB_CASCADE2_DM`, `HUB_CASCADE2_DP` | OK (cascades to `U_USB_HUB_2` upstream) |
| `U_USB_HUB_1` | 3, 4 | `DM3`, `DP3` | `XIAO3_USB_DM`, `XIAO3_USB_DP` | OK |
| `U_USB_HUB_1` | 5, 6 | `DM2`, `DP2` | `XIAO2_USB_DM`, `XIAO2_USB_DP` | OK |
| `U_USB_HUB_1` | 7, 8 | `DM1`, `DP1` | `XIAO1_USB_DM`, `XIAO1_USB_DP` | OK |
| `U_USB_HUB_1` | 9 | `RESET#/CDP` | `USB_HUB_TREE_RST_N` | OK (**N3**: active-low, internal `~25 kΩ` PU; open-drain drive compliant) |
| `U_USB_HUB_1` | 10, 11 | `DMU`, `DPU` | `HUB1_UP_DM`, `HUB1_UP_DP` | OK |
| `U_USB_HUB_1` | 12 | `V5` | `+5V_SYS` | OK (`5.09 V` vs `5.5 V` max; **R5** `85°C` `TA` max on internal LDO) |
| `U_USB_HUB_1` | 13 | `VDD33` | `HUB1_VDD33_LOCAL` | OK (`1 µF` bypass; **N3**) |
| `U_USB_HUB_1` | 14 | `GND` | `LOGIC_GND` | OK |
| `U_USB_HUB_1` | 15, 16 | `XO`, `XI` | `HUB1_XO`, `HUB1_XI` | OK (internal `~16 pF` caps; **N3**) |
| `U_USB_HUB_2` (`CH334R` / `C4154405`) | 1, 2 | `DM4`, `DP4` | `USB_EXP2_DM`, `USB_EXP2_DP` | OK |
| `U_USB_HUB_2` | 3, 4 | `DM3`, `DP3` | `USB_EXP1_DM`, `USB_EXP1_DP` | OK |
| `U_USB_HUB_2` | 5, 6 | `DM2`, `DP2` | `HUB2_SUP_DM`, `HUB2_SUP_DP` | OK (terminates at DNP `Q_SUP_USB_DM/DP`; unused port safely floats with internal 15 kΩ PD) |
| `U_USB_HUB_2` | 7, 8 | `DM1`, `DP1` | `XIAO4_USB_DM`, `XIAO4_USB_DP` | OK |
| `U_USB_HUB_2` | 9 | `RESET#/CDP` | `USB_HUB_TREE_RST_N` | OK |
| `U_USB_HUB_2` | 10, 11 | `DMU`, `DPU` | `HUB_CASCADE2_DM`, `HUB_CASCADE2_DP` | OK |
| `U_USB_HUB_2` | 12 | `V5` | `+5V_SYS` | OK (**R5**: `U_USB_HUB_2` near Bank 2) |
| `U_USB_HUB_2` | 13 | `VDD33` | `HUB2_VDD33_LOCAL` | OK (`1 µF`; **N3**) |
| `U_USB_HUB_2` | 14 | `GND` | `LOGIC_GND` | OK |
| `U_USB_HUB_2` | 15, 16 | `XO`, `XI` | `HUB2_XO`, `HUB2_XI` | OK |
| `Y_USB_HUB1` / `Y_USB_HUB2` (`X322512MSB4SI` / `C9002`) | 1, 3 | Crystal (`X1`, `X2`) | `HUB1/2_XI`, `HUB1/2_XO` | OK (`12 MHz ±10 ppm`, `20 pF CL`, `-40..+85°C`; **N3**) |
| `Y_USB_HUB1` / `Y_USB_HUB2` | 2, 4 | `GND` | `LOGIC_GND` | OK (YXC `YSX321SL` p. 1 confirms 2 & 4 = GND) |

**Passives:** `C_USB_HUB1/2_V5` (`10 µF 25 V X5R`), `C_USB_HUB1/2_V5_HF` (`100 nF 50 V X7R`), `C_USB_HUB1/2_DEC` (`1 µF 50 V X5R`). All voltage ratings amply above 5 V / 3.3 V.

**Verdict:** **Meets goal** (resolves earlier V1 open item; all 16 pins, reset logic, crystal wiring, and D+/D- polarity verified against WCH `CH334/CH335` V2.91). Watch `U_USB_HUB_2` `85°C` thermal ceiling (**R5**) and optional `VDD33` cap upsize (**N3**).

---

### 2.9 `SUPERVISOR` (22 parts)

**Multi-pin & polarized parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name | Net | Status / Finding |
|---|---|---|---|---|
| `U_XIAO_SUP_5` (`XIAO ESP32-C5` Rev V1.1 schematic, pluggable) | 1 | `D0/A0/GPIO1` | `SUP_D0_WS2812_RGB` | OK (non-strapping) |
| `U_XIAO_SUP_5` | 2 | `D1/GPIO0` | `SYNC_SUP` | OK (non-strapping) |
| `U_XIAO_SUP_5` | 3 | `D2/GPIO25` | `SUP_D2_GPIO` | OK (ESP32-C5 SDIO strapping pin, left floating -> `J_EXP_SUP.5` only) |
| `U_XIAO_SUP_5` | 4 | `D3/GPIO7` | `SUP_D3_GPIO` | OK (ESP32-C5 JTAG strapping pin, left floating -> `J_EXP_SUP.6` only) |
| `U_XIAO_SUP_5` | 5, 6 | `D4/SDA/GPIO23`, `D5/SCL/GPIO24` | `SUP_I2C_SDA`, `SUP_I2C_SCL` | OK (non-strapping; **R10** I2C pull-up budget) |
| `U_XIAO_SUP_5` | 7 | `D6/U0TXD/GPIO11` | `SUP_FAN2_TACH` | OK (`10 kΩ` series limits ROM boot-log contention to `0.33 mA`) |
| `U_XIAO_SUP_5` | 8 | `D7/U0RXD/GPIO12` | `SUP_FAN_PWM` | OK (`2.2 kΩ` PD beats `~45 kΩ` weak reset PU -> `0.15 V` -> fans 100% at reset) |
| `U_XIAO_SUP_5` | 9, 10 | `D8/GPIO8`, `D9/GPIO9` | `SUP_TWAI1_RX_NET`, `SUP_TWAI1_TX_NET` | OK (non-strapping on ESP32-C5 v0.5 Table 3-1; verify if substituting C3/C6!) |
| `U_XIAO_SUP_5` | 11 | `D10/GPIO10` | `SUP_FAN1_TACH` | OK |
| `U_XIAO_SUP_5` | 12 | `3V3_OUT` | *(NC)* | OK (not tied to `+3V3_CLEAN` — avoids regulator fight!) |
| `U_XIAO_SUP_5` | 13, 14 | `GND`, `VBUS` | `LOGIC_GND`, `XIAO_SUP_VBUS_5V_IN` | OK (**N7** diode drop margin) |
| `D_XIAO_SUP_VBUS` (`B5819W SL` / `C8598`) | 1(K), 2(A) | `K`, `A` | `XIAO_SUP_VBUS_5V_IN`, `+5V_SYS` | OK (blocks USB backfeed; **N7**) |
| `U_RECOVERY` (`TCA9534PWR` / `C138504`) | 1, 2, 3 | `A0`, `A1`, `A2` | `LOGIC_GND`, `+3V3_CLEAN`, `LOGIC_GND` | OK (7-bit address **`0x22`**, `SCPS197D` Table 2 p. 19; no conflict with `0x21`/`0x40`/`0x4A`/`0x3C`) |
| `U_RECOVERY` | 4, 5, 6, 7 | `P0`, `P1`, `P2`, `P3` | `SUP_REC_RST1..4` | OK (Hi-Z inputs at POR, drives LOW through `1 kΩ` to reset limbs) |
| `U_RECOVERY` | 8, 16 | `GND`, `VCC` | `LOGIC_GND`, `+3V3_CLEAN` | OK (`100 nF` bypass `C_RECOVERY`) |
| `U_RECOVERY` | 9 | `P4` | `SUP_REC_BOOT_EN_N` | OK (pulled high by `10 kΩ` at POR -> `Q_REC_BOOT` OFF) |
| `U_RECOVERY` | 10, 11, 12 | `P5`, `P6`, `P7` | `SUP_REC_P5`, `LOGIC_5V_PGOOD`, `SUP_REC_P7` | OK (`P5` `10 kΩ` PD + `J_EXP_SUP.7`; `P6` reads `5V_PGOOD`; `P7` `10 kΩ` PU) |
| `U_RECOVERY` | 13 | `INT#` | *(NC)* | OK (unused open-drain output) |
| `U_RECOVERY` | 14, 15 | `SCL`, `SDA` | `SUP_I2C_SCL`, `SUP_I2C_SDA` | OK (**R10** I2C `IOL` margin) |
| `Q_REC_BOOT` (`AO3401A` / `C15127`) | 1(G), 2(S), 3(D) | `G`, `S`, `D` | `SUP_REC_BOOT_EN_N`, `+3V3_CLEAN`, `SUP_REC_BOOT` | OK (P-FET `Vgs(th) = -0.5 to -1.3 V`, `Rds(on) < 85 mΩ` at `-2.5 V`; **N5**) |
| `J_QWIIC_SUP_PDN` (`BM04B-GHS-TBT` / `C161692`) | 1–4, MP | `GND`, `3V3`, `SDA`, `SCL`, `MP` | `LOGIC_GND`, `+3V3_CLEAN`, `SUP_I2C_SDA`, `SUP_I2C_SCL`, `LOGIC_GND` | OK (matches `pdn2:J_PDN_TELEM_QWIIC` pins 2–4; **N5** pin 1 NC on `pdn2`) |
| `J_LOGIC_OLED_I2C` (`BM04B-GHS-TBT` / `C161692`) | 1–4, MP | `GND`, `3V3`, `SDA`, `SCL`, `MP` | `LOGIC_GND`, `+3V3_CLEAN`, `SUP_I2C_SDA`, `SUP_I2C_SCL`, `LOGIC_GND` | OK (**R10** check OLED pull-ups) |
| `J_EXP_SUP` (`BM08B-GHS-TBT` / `C133062`) | 1–8, MP | `GND, 3V3, SDA, SCL, D2, D3, P5, GND, MP` | `LOGIC_GND, +3V3_CLEAN, SUP_I2C_SDA/SCL, SUP_D2/D3_GPIO, SUP_REC_P5, LOGIC_GND` | OK |
| `J_ARGB` (`HX PZ2.54-1x2P ZZ`, user-fitted) + `J_ARGB_GND` (`2.54-1*1P`, user-fitted) | 1, 2 + 1 | `5V`, `DATA`, `[key]`, `GND` | `+5V_AUX`, `SUP_WS2812_EXT_CHAIN`, `LOGIC_GND` | OK (spacing verified `dy = 7.62 mm` = standard 3-in-4 5 V ARGB header; **R6**) |
| `J_USBC_SUP`, `Q_SUP_USB_DM/DP` | — | **DNP (`populate=0`)** | Unused mid-board pads | OK (intentionally unpopulated; **N6**) |

*(Also `J_SOCKET_SUP_5_A/B`, `TP_SUP_D7`, `TP_SUP_REC_P5`.)*

**Passives:** `R_SUP_I2C_SDA/SCL_PU` (`2.2 kΩ 1%`), `R_REC_BOOT_PU` / `R_REC_P5_PD` / `R_REC_P7_PU` (`10 kΩ 1%`), `C_RECOVERY` (`100 nF 50 V X7R`). All well within power/voltage ratings.

**Verdict:** **Meets goal** for `XIAO ESP32-C5` with clean POR states (all limb resets Hi-Z, `BOOT0` low, fans 100%, `0x22` address unique). Address **R10** (OLED pull-ups), **R6** (`J_ARGB` series R), and **N5/N6**.

---

### 2.10 `RGB` (3 parts)

**Multi-pin parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name (`SCLS743E` Table 5-1 p. 3) | Net | Status / Finding |
|---|---|---|---|---|
| `U_RGB_BUF` (`SN74LV1T34DCKR` / `C100024`) | 1 | `NC` | `LOGIC_GND` | OK (**N6**: inconsistent with `U_SYNC_STAR_BUF.1`, both valid) |
| `U_RGB_BUF` | 2 | `A` (input) | `SUP_D0_WS2812_RGB` | OK (`3.3 V -> 5 V` translation: `VIH = 2.0 V`, `VIL = 0.8 V` at `VCC = 5 V`, `SCLS743E` §6.5 p. 6) |
| `U_RGB_BUF` | 3 | `GND` | `LOGIC_GND` | OK |
| `U_RGB_BUF` | 4 | `Y` (output) | `SUP_WS2812_EXT_CHAIN` | **Risk (R6):** Direct drive to `J_ARGB.2` without series resistor across `+5V_SYS`/`+5V_AUX` boundary |
| `U_RGB_BUF` | 5 | `VCC` | `+5V_SYS` | **Risk (R6):** Powered from `+5V_SYS` while strip is on `+5V_AUX` |

**Passives:** `C_RGB_BUF` (`100 nF 50 V X7R`), `R_RGB_PD` (`100 kΩ 1%` pull-down on `A`, keeps LED DIN low at boot). OK.

**Verdict:** Level translation (`3.3 V -> 5.09 V`, `tpd < 10 ns`) meets WS2812B timing (`800 kHz`), but carries **Risk (R6)** (add `330–470 Ω` series output resistor).

---

### 2.11 `SUP_CAN` (8 parts)

**Multi-pin & polarized parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name (`SLLSES9D` Table 6-1 p. 5) | Net | Status / Finding |
|---|---|---|---|---|
| `U_SUP_CANFD_PHY` (`TCAN1042HGVDRQ1` / `C472740`) | 1 | `TXD` | `SUP_TWAI1_TX_NET` | OK (pulled high by `10 kΩ` + `LED_CANFD1_ACT` -> recessive at reset) |
| `U_SUP_CANFD_PHY` | 2 | `GND` | `LOGIC_GND` | OK |
| `U_SUP_CANFD_PHY` | 3 | `VCC` | `+5V_SYS` | OK (`5.09 V` within `4.5–5.5 V`) |
| `U_SUP_CANFD_PHY` | 4 | `RXD` | `SUP_TWAI1_RX_NET` | OK (level-shifted to `VIO = +3V3_CLEAN`) |
| `U_SUP_CANFD_PHY` | 5 | `VIO` | `+3V3_CLEAN` | OK (`3.3 V` within `3.0–5.5 V`) |
| `U_SUP_CANFD_PHY` | 6, 7 | `CANL`, `CANH` | `XIAO_INTERNAL_CANFD2_L`, `_H` | OK (**R1** pogo margin, **R7** cut XIAO `JP1`) |
| `U_SUP_CANFD_PHY` | 8 | `STB` | `LOGIC_GND` | OK (always Normal mode) |
| `LED_CANFD1_ACT` (`KT-0603R` / `C2286`) | 1(K), 2(A) | `K`, `A` | `SUP_TWAI1_TX_NET`, `SUP_TWAI_ACT_LED_A` | OK (`2.77 mA` typ / `3.58 mA` max when TXD low; ESP32-C5 GPIO sinks `~3.4 mA`) |

**Passives:** `R_INT_CANFD_TERM_1/2` (`2 × 120 Ω 1% 0.25 W 1206` = `60.0 Ω` parallel; `52 mW` each at `2.5 V`), `R_SUP_CANFD_TXD_PU` (`10 kΩ`), `R_LED_CANFD1_ACT` (`470 Ω`, `6 mW` max), `C_SUP_PHY_VCC` (`1 µF 50 V X5R`), `C_SUP_PHY_VIO` (`100 nF 50 V X7R`).

**Verdict:** Transceiver and fixed `60 Ω` termination meet 5 Mbps CAN-FD requirements (`G` variant, `tPROP(LOOP2) = 175 ns max`, `tBIT(RXD) = 120–220 ns`), **contingent on R7** (cutting `JP1` on all four XIAO STM32C5 modules) and **R1** (pogo contact margin on `TP19`/`TP20`).

---

### 2.12 `SYNC` (11 parts)

**Multi-pin & polarized parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name | Net | Status / Finding |
|---|---|---|---|---|
| `U_SYNC_STAR_BUF` (`SN74LV1T34DCKR` / `C100024`) | 1 | `NC` | *(NC)* | OK (**N6**) |
| `U_SYNC_STAR_BUF` | 2 | `A` | `SBC_SYNC_RAW` | OK (`VIH = 1.4 V`, `VIL = 0.7 V` at `VCC = 3.3 V` -> accepts both `1.8 V` and `3.3 V` SBC GPIO!) |
| `U_SYNC_STAR_BUF` | 3 | `GND` | `LOGIC_GND` | OK |
| `U_SYNC_STAR_BUF` | 4 | `Y` | `SYNC_BUF_OUT` | OK (drives 5× `100 Ω` series star + `LED_SYNC_1KHZ`: DC load `2.77–3.58 mA` `< 7 mA` `IOH` at `3.3 V`, `VOH ≥ 2.9 V`) |
| `U_SYNC_STAR_BUF` | 5 | `VCC` | `+3V3_CLEAN` | OK |
| `LED_SYNC_1KHZ` (`KT-0603R`) | 1(K), 2(A) | `K`, `A` | `LOGIC_GND`, `LED_SYNC_1KHZ_A` | OK (`2.77 mA` typ) |
| `LED_LOGIC_3V3` (`KT-0603R`) | 1(K), 2(A) | `K`, `A` | `LOGIC_GND`, `LED_LOGIC_3V3_A` | OK (`2.77 mA` typ) |

**Passives:** `R_SYNC_PULLDOWN` (`10 kΩ`), `R_SYNC_1..4`, `R_SYNC_SUP` (`5 × 100 Ω 1%` source-damping resistors -> `~33 ns` max skew? No, `100 Ω × 15 pF = 1.5 ns` RC!), `R_LED_SYNC_1KHZ` (`470 Ω`), `R_LED_LOGIC_3V3` (`470 Ω`), `C_SYNC_BUF` (`100 nF 50 V X7R`).

**Verdict:** **Meets goal cleanly** — crisp 1 kHz star distribution to all 5 MCUs with sub-2 ns edge time, 1.8 V/3.3 V input compatibility, and safe LED drive.

---

### 2.13–2.16 `LIMB1`, `LIMB2`, `LIMB3`, `LIMB4` (25 parts each = 100 parts total)

All four limb subsystems (`k = 1, 2, 3, 4`) are verified identical in topology and pad mapping (`netlist.csv` checked for every instance `1..4`; `U_XIAO_1..3` USB goes to `U_USB_HUB_1` ports 1–3, `U_XIAO_4` USB goes to `U_USB_HUB_2` port 1).

**Multi-pin & polarized parts (verified for all `k ∈ {1, 2, 3, 4}`):**

| Ref (`k = 1..4`) | Pad | Datasheet Pin Name (`XIAO STM32C5` v1.0 / `TCAN1042` / `BM08B`) | Net (`k = 1..4`) | Status / Finding |
|---|---|---|---|---|
| `U_XIAO_{k}` (`XIAO STM32C5` v1.0, pluggable) | 1 | `D0/A0/PA0` | `XIAO{k}_D0_PA0_PWM` | OK (`J_EXP_B_{k}.7`) |
| `U_XIAO_{k}` | 2 | `D1/A1/PA1` | `SYNC_{k}` | OK (1 kHz sync input via `100 Ω`) |
| `U_XIAO_{k}` | 3, 4 | `D2/A2/PA2`, `D3/A3/PA3` | `XIAO{k}_D2_PA2_ADC_CS`, `_D3_PA3_GPIO` | OK (`J_EXP_B_{k}.6`, `.8`) |
| `U_XIAO_{k}` | 5, 6 | `D4/I2C1_SDA/PB7`, `D5/I2C1_SCL/PB6` | `XIAO{k}_I2C1_SDA`, `_SCL` | OK (`4.7 kΩ` PU to `+3V3_CLEAN`; `J_EXP_A_{k}.3–4`) |
| `U_XIAO_{k}` | 7, 8 | `D6/UART_TX/PA9`, `D7/UART_RX/PA10` | `UART{k}_FTDI_RX`, `UART{k}_FTDI_TX` | OK (TX->peer RX `J_EXP_A_{k}.6`, RX->peer TX `.5`) |
| `U_XIAO_{k}` | 9, 10, 11 | `D8/SPI_SCK/PE2`, `D9/MISO/PB0`, `D10/MOSI/PB15` | `XIAO{k}_D8_SPI3_SCK`, `_D9_SPI3_MISO`, `_D10_SPI3_MOSI` | OK (`J_EXP_B_{k}.3–5`) |
| `U_XIAO_{k}` | 12, 13, 14 | `3V3_OUT`, `GND`, `VBUS` | `XIAO{k}_3V3_LOCAL_OUT`, `LOGIC_GND`, `XIAO{k}_VBUS_5V_IN` | OK (`1 µF` bypass on `3V3_LOCAL_OUT`; **N7**) |
| `POGO_XIAO{k}_D11_RX` | 1 | `TP5` (`D11/FDCAN1_RX/PB8`) | `CAN{k}_MCU_RXD` | OK (`0.000 mm` alignment; **R8** `1 kΩ` RC; **R5** `70°C` limit) |
| `POGO_XIAO{k}_D12_TX` | 1 | `TP6` (`D12/FDCAN1_TX/PB9`) | `CAN{k}_MCU_TXD` | OK (`0.000 mm` alignment; `10 kΩ` PU to `+3V3_CLEAN`) |
| `POGO_XIAO{k}_NRST` | 1 | `TP12` (`STM32C5_RESET`) | `XIAO{k}_NRST_PAD` | OK (`0.000 mm` alignment; `1 kΩ` vs `100k\|\|40k` -> `0.11 V` low!) |
| `POGO_XIAO{k}_BOOT` | 1 | `TP13` (`STM32C5_BOOT`) | `XIAO{k}_BOOT0_PAD` | OK (`0.000 mm` alignment; `1 kΩ` vs `10k\|\|100k` -> `2.97 V` high; **N5**) |
| `POGO_XIAO{k}_USB_DM` | 1 | `TP14` (`USB_D-`) | `XIAO{k}_USB_DM` | OK (`0.000 mm` alignment; polarity matches `CH334R`) |
| `POGO_XIAO{k}_USB_DP` | 1 | `TP4` (`USB_D+`) | `XIAO{k}_USB_DP` | OK (`0.000 mm` alignment; polarity matches `CH334R`) |
| `POGO_XIAO{k}_CANH` | 1 | `TP19` (`CANH`, `TCAN3403`) | `XIAO_INTERNAL_CANFD2_H` | **Risk (R1):** `0.281 mm` X / `0.279 mm` Y margin to pad edge; **R7** cut `JP1` |
| `POGO_XIAO{k}_CANL` | 1 | `TP20` (`CANL`, `TCAN3403`) | `XIAO_INTERNAL_CANFD2_L` | **Risk (R1):** `0.281 mm` X margin to pad edge; **R7** cut `JP1` |
| `D_XIAO_VBUS_{k}` (`B5819W SL`) | 1(K), 2(A) | `K`, `A` | `XIAO{k}_VBUS_5V_IN`, `+5V_SYS` | OK (**N7**) |
| `U_CAN_PHY_{k}` (`TCAN1042HGVDRQ1`) | 1, 4 | `TXD`, `RXD` | `CAN{k}_MCU_TXD`, `CAN{k}_PHY_RXD` | OK (**R8** `1 kΩ` series R on RXD) |
| `U_CAN_PHY_{k}` | 2, 8 | `GND`, `STB` | `LOGIC_GND` | OK (Normal mode) |
| `U_CAN_PHY_{k}` | 3, 5 | `VCC`, `VIO` | `+5V_SYS`, `+3V3_CLEAN` | OK (`1 µF` / `100 nF` bypasses) |
| `U_CAN_PHY_{k}` | 6, 7 | `CANL`, `CANH` | `CAN{k}_L_OUT`, `CAN{k}_H_OUT` | OK |
| `J_EXP_A_{k}` (`BM08B-GHS-TBT`) | 1–8, MP | `GND, 3V3, SDA, SCL, RX, TX, NC, GND, MP` | `LOGIC_GND, +3V3_CLEAN, XIAO{k}_I2C1_SDA/SCL, UART{k}_FTDI_TX/RX, NC, LOGIC_GND` | OK (`1 A` / `50 V` / `105°C`) |
| `J_EXP_B_{k}` (`BM08B-GHS-TBT`) | 1–8, MP | `GND, 3V3, SCK, MISO, MOSI, D2, D0, D3, MP` | `LOGIC_GND, XIAO{k}_3V3_LOCAL_OUT, SPI3, D2, D0, D3, LOGIC_GND` | OK (`J_EXP_B` uses module local 3.3 V) |

*(Also `J_SOCKET_{k}_A/B` `PM2.54-1x7PZZ-H8.5`, `3 A` rated, `8.5 mm` height; `12.5 mm` free / `11.0 mm` working pogo compresses `1.5 mm` to match `8.5 mm` socket + `~2.5 mm` header plastic = `11.0 mm` — exact mechanical working height!)*

**Passives (per limb `k = 1..4`):** `R_CAN_TXD_PU_{k}` (`10 kΩ`), `R_CAN_RX_SER_{k}` (`1 kΩ`, **R8**), `R_REC_NRST_{k}` (`1 kΩ`), `R_REC_BOOT_{k}` (`1 kΩ`), `R_XIAO_BOOT0_PD_{k}` (`10 kΩ`), `R_QWIIC_SDA/SCL_{k}` (`4.7 kΩ`), `C_CAN_PHY_VCC_{k}` (`1 µF 50 V X5R`), `C_CAN_PHY_VIO_{k}` (`100 nF 50 V X7R`), `C_XIAO_3V3_{k}` (`1 µF 50 V X5R`). All within voltage and power ratings.

**Verdict:** All four limb channels are electrically sound (socket pinout, USB, FDCAN1, recovery reset/boot divider levels `0.11 V` / `2.97 V`, and 6 of 8 pogo coordinates verified to `0.000 mm`), **subject to R1** (`0.28 mm` pogo margin on `CANH`/`CANL`), **R5** (`70°C` pogo temp limit), **R7** (cutting `JP1`), and **R8**.

---

### 2.17 `CAN_OUT` (12 parts)

**Multi-pin parts:**

| Ref (`k = 1..4`, `BM03B-GHS-TBT` / `C161691`) | Pad | Datasheet Pin Name | Net | Status / Finding |
|---|---|---|---|---|
| `J_CAN_BUS_{k}` | 1 | Pin 1 (`CANH`) | `CAN{k}_H_OUT` | OK (matches RobStride GH-3 `H / NC / L`; JST top-entry pin 1 verified) |
| `J_CAN_BUS_{k}` | 2 | Pin 2 (`NC`) | *(NC)* | OK |
| `J_CAN_BUS_{k}` | 3 | Pin 3 (`CANL`) | `CAN{k}_L_OUT` | OK |
| `J_CAN_BUS_{k}` | MP | Reinforcement tabs | `LOGIC_GND` | OK |

**Passives:** `R_CAN_TERM_1..4` (`120 Ω 1% 0.25 W 1206`) in parallel with `R_CAN_TERMB_1..4` (`220 Ω 1% 0.1 W 0603`) -> `77.65 Ω` board-end termination (`58.67 Ω` with `240 Ω` far-end). **Risk (R8):** `47.1 Ω` if a motor also has internal `240 Ω`; `0603` `220 Ω` burns open on a `12 V` bus fault. **Note (N6):** `parts.csv` still references a removed shunt.

**Verdict:** Meets RobStride 1 Mbps motor bus goal with one `240 Ω` far-end terminator, subject to **R8** and **N6**.

---

### 2.18 `FANS` (19 parts)

**Multi-pin & polarized parts:**

| Ref (MPN / LCSC) | Pad | Datasheet Pin Name (`SLVSFC9C` Table 5-1 / Intel 4-wire) | Net (`1` / `2`) | Status / Finding |
|---|---|---|---|---|
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` (`TPS259470ARPWR` / `C2847910`) | 1 | `EN/UVLO` | `FAN1/2_EN` | OK (`470 kΩ` to `+12V_LOGIC` meets `≥ 350 kΩ` above `5 V`, `SLVSFC9C` §6.3 Note 2) |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 2 | `OVLO` | `LOGIC_GND` | OK (disables external OVLO; allowed per §6.5) |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 3, 4, 10 | `AUXOFF`, `FLT#`, `ITIMER` | *(NC)* | OK (`AUXOFF`/`FLT#` open-drain; `ITIMER` open = fastest blanking) |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 5 | `IN` | `+12V_LOGIC` | **Risk (R2):** No local `IN` bypass cap (`61–65 mm` away); **N4** 100% paste |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 6 | `OUT` | `FAN1/2_12V` | **Risk (R2):** No freewheeling Schottky for inductive fan turn-off; **N4** |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 7 | `dVdT` | `FAN1/2_DVDT` | OK (`10 nF 50 V X7R` -> `0.20 V/ms`, `60 ms` rise; right at `≤ 10 nF` no-series-R boundary, `SLVSFC9C` p. 30) |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 8 | `GND` | `LOGIC_GND` | OK |
| `U_EFUSE_FAN_1` / `U_EFUSE_FAN_2` | 9 | `ILM` | `FAN1/2_ILM` | OK (`1.2 kΩ 1%` -> `ILIM = 3334/1200 = 2.78 A` typ, `2.48–3.09 A` range) |
| `Q_FAN_1_PWM` / `Q_FAN_2_PWM` (`AO3400A` / `C20917`) | 1(G), 2(S), 3(D) | `G`, `S`, `D` | `SUP_FAN_PWM`, `LOGIC_GND`, `FAN1/2_PWM` | OK (open-drain `25 kHz` PWM; note **inverted** logic: MCU HIGH -> FET ON -> fan PWM LOW = 0% speed; MCU LOW/reset -> FET OFF -> fan 100% fail-safe!) |
| `J_FAN_1` / `J_FAN_2` (`470531000` / `C240840`, user-fitted) | 1, 2, 3, 4 | `GND`, `+12V`, `TACH`, `PWM` | `LOGIC_GND`, `FAN1/2_12V`, `FAN1/2_TACH`, `FAN1/2_PWM` | OK (matches Intel 4-wire spec; polarization tab spans pins 1–3) |

**Passives:** `R_FAN1/2_EN` (`470 kΩ`), `R_FAN1/2_ILM` (`1.2 kΩ 1%`), `C_FAN1/2_DVDT` (`10 nF 50 V X7R`, `≥ 17 V` req), `C_FAN1/2_OUT` (`10 µF 25 V X5R 0805`), `R_FAN_1/2_TACH_PU` (`2.2 kΩ` to `+3V3_CLEAN` on **fan side** of `R_FAN_1/2_TACH` `10 kΩ` -> fan open-collector pulls MCU cleanly to `0 V`, and `10 kΩ` protects MCU if a non-standard fan pulls TACH to `12 V`), `R_FAN_PWM_PD` (`2.2 kΩ` to `GND`).

**Verdict:** Fan protection (`2.78 A` auto-retry eFuse, `60 ms` soft-start, `104 mW` at `1.5 A`), fail-safe 100% reset speed, and TACH interface are well engineered, **subject to R2** (add local `IN` bypass capacitors at both eFuses) and **N4/N6**.

---

## 3. Cross-Board & External Interface Checks

| Interface | `logic` Side | Mate Side | Result |
|---|---|---|---|
| **12 V Umbilical** (`pdn2`) | `J_UMBILICAL_LOGIC` (`XT30PW-M30.G.Y`) | `pdn2:J_UMBILICAL_PDN` (`XT30PW-F20.G.Y`, behind `U_LOGIC_EFUSE` `10.81 A`) | **ERROR (E1):** Both custom XT30 footprints have `+`/`-` swapped relative to Amass keying. |
| **Telemetry I2C** (`pdn2` + `pdn` core) | `J_QWIIC_SUP_PDN` (`1=GND, 2=+3V3_CLEAN, 3=SDA, 4=SCL`, `2.2 kΩ` PU, `U_RECOVERY` `0x22`) | `pdn2:J_PDN_TELEM_QWIIC` (`1=NC, 2=+3V3_TELEM, 3=SDA, 4=SCL`, `TMP1075` `0x4A`, `BSS138` -> `pdn` `4.7 kΩ` to `+5V_LINK`, `INA237` `0x40`, `TCA9534` `0x21`) | **Risk (R10) & Note (N5):** Zero address conflicts; `2.45 mA` max sink leaves narrow margin below `TCA9534` `3.0 mA` if OLED adds pull-ups; pin 1 `NC` on `pdn2` requires XT30 mated for GND return. |
| **SBC Upstream** (Orange Pi Zero 3W) | `J_USBC_UPSTREAM_DATA` (3 A `Rp` DFP + HUB1 upstream), `J_SBC_SYNC` (`1=GND, 2=SYNC_IN`) | Single USB-C port + 1 kHz GPIO | **Risk (R3):** Forced-host over `Rp` unverified; `J_SBC_SYNC` accepts 1.8 V–3.3 V cleanly. |
| **Motor CAN** (RobStride) | `J_CAN_BUS_1..4` (`1=CANH, 2=NC, 3=CANL`, `77.6 Ω` on-board) | 3-pin JST GH + `240 Ω` far-end | **Risk (R8):** `58.7 Ω` nominal; drops to `47.1 Ω` if motor has internal `240 Ω`. |
| **4-Pin PWM Fans** | `J_FAN_1/2` (`1=GND, 2=12V, 3=TACH, 4=PWM`) | Intel 4-wire PWM fans | **Risk (R2):** Pinout & fail-safe 100% PWM OK; add local `IN` decoupling on eFuses. |
| **5 V ARGB Strip** | `J_ARGB` (`1=+5V_AUX, 2=DATA`) + `J_ARGB_GND` (`GND`, `7.62 mm` pitch) | Standard 3-in-4 5 V ARGB | **Risk (R6, R9):** Add `330–470 Ω` series `DATA` resistor; watch `F_AUX_5V` hot-bay derating. |
| **XIAO Modules** | `U_XIAO_1..4` (`STM32C5`), `U_XIAO_SUP_5` (`ESP32-C5`) | Seeed modules on `8.5 mm` sockets + `12.5 mm` pogos | **Risk (R1, R5, R7) & Note (N7):** Edge pins & 6/8 pogos exact; `CANH`/`CANL` pogo margin `0.28 mm`; must cut `JP1` on all 4 STM32C5s. |

---

## 4. Unverified Items

1. **Molex `47053-1000` (`C240840`) official sales drawing PDF:** Direct downloads from `molex.com` failed (`HTTP/2 INTERNAL_ERROR` / timeout). Pinout (`1=GND..4=PWM`) and polarization rib spanning pins 1–3 were verified via KiCad's standard `FanPinHeader_1x04_P2.54mm_Vertical` footprint, Intel 4-Wire PWM Fan spec, and distributor metadata, not directly from Molex's PDF.
2. **Samsung MLCC DC-bias curves (`CL21A226MAQNNNE`, `CL21A106KAYNNNE`, `CL31A106KBHNNNE`):** Voltage ratings, tolerances, and dielectrics were verified from LCSC catalog data, but Samsung's interactive CL-series DC-bias plots were not downloaded; effective `COUT` (`~72–88 µF`) uses standard 0805 22 µF 25 V X5R derating estimates.
3. **ST `STM32C5A3CG` datasheet (`stm32c5a3cg.pdf`):** ST's site blocked non-browser download; exact per-pin `FT` 5 V-tolerance / unpowered clamp limits (`PB6/PB7/PB8/PB9/PA1/NRST/BOOT0`) were not read directly from ST's PDF (XIAO STM32C5 board schematic and PCB v1.0 were fully verified).
4. **Full 6-layer copper routing / DRC / impedance audit:** Audited netlist, BOM, footprints, component positions, pogo coordinates, and `rotation_offsets.csv`, but did not run KiCad DRC or trace-width/impedance checks across all routed copper tracks.
5. **Orange Pi Zero 3W forced-host USB-C (`dr_mode = "host"`) under 3 A `Rp` source:** Requires physical bench verification (matches `COMPUTE.md` Open Item #1).
6. **Alternate supervisor XIAO modules (`ESP32-S3`, `ESP32-C6`, `ESP32-C3`):** Only `XIAO ESP32-C5` (Rev V1.1 schematic + ESP32-C5 datasheet v0.5) was audited pin-by-pin; strapping pins on `C3`/`C6`/`S3` were not separately checked against `D0..D10` pulls.
