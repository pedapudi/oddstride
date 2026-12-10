# Critical Pin-by-Pin Review: breakout6

**Board reviewed:** `electronics/pdn/breakout6` (`parts.csv`, `netlist.csv`, `subsystems.csv`) and committed order package `electronics/tools/out/breakout6/breakout6.kicad_pcb` (SHA256 `f73f718a33657f2828cd65060f380b1d6040cd9cc358068c60593c3b8de50ad2`), `fab/breakout6-bom.csv`, `fab/breakout6-cpl.csv`.  
**Scope:** Independent component-level, pin-by-pin, passive-rating, subsystem-behaviour, interface, and whole-netlist review against manufacturer datasheets. All 59 parts (44 populated by JLCPCB, 15 DNP/user-fitted mechanical or fuse outlines) and all 14 nets were checked.  
**Overall verdict:** **DO NOT ORDER AS-IS.** One **Error** in the JLCPCB assembly file (`breakout6-cpl.csv` / `rotation_offsets.csv`) will cause JLCPCB to assemble one fuse clip 180° backwards in every single fuse pair (6 of 12 clips), physically blocking ATO fuse insertion on all six motor outlets. The bare-board electrical wiring (netlist, copper connectivity, pad polarity, connector pinouts) is sound.

---

## 1. Findings Summary (Most Severe First)

| ID | Severity | Part Ref(s) | Pin(s) / Net(s) | What is Wrong | Evidence (Datasheet / Design File) | Sureness | Fix |
|---|---|---|---|---|---|---|---|
| **E1** | **Error** | `XF_X30_1_1`..`XF_X30_6_2` (12 pcs, `T508`, `C41355742`) | Pads 1–2 (`VBUS_MOTOR`, `VBUS_X30_1..6`), CPL rotation | **Every fuse clip pair has identical CPL rotation (`90°`/`90°` on outlets 1–3; `270°`/`270°` on outlets 4–6), guaranteeing 6 of 12 clips are assembled 180° backwards.** Because `T508` is asymmetric (closed brass end-stop wall `1.60 mm` behind leg centerline, open jaws `3.10 mm` ahead), the reversed clip's solid back wall lands `5.15 mm` from the fuse center, slicing directly through the ATO blade (`2.05–7.25 mm` from center). **No ATO fuse can be inserted into any of the six outlets.** On outlet 3 (`XF_X30_3_2`), a reversed clip also projects its live jaw to `x = 88.93 mm`, only `0.09 mm` from a `Ø7.0 mm` M3 washer at `H_BRK_3`. Root cause: `FUSE_CLIP_ATO_L` and `FUSE_CLIP_ATO_R` mirror only silk/fab outlines while keeping identical pad coordinates `(0, ±1.7)`, so `jlc_rotation.py` and `check_cpl.py` assigned the same `90°` offset to both. | XFCN `T508` drawing Rev A1 (2024.06.15, p. 1): closed back `1.60 mm`, open jaw `3.10 mm`, body `4.70 × 3.85 mm`, `W = 13.5 mm`; Keystone `3557` DWG Rev C (12.04.14, p. 1): leg edge `0.81 mm` + leg `1.57 mm` → center `1.595 mm` from back; `electronics/tools/out/breakout6/fab/breakout6-cpl.csv` lines 34–45; `electronics/pdn/breakout6/rotation_offsets.csv` lines 7–18. | **High (100%)** | Inspect `C41355742` (`CONN-TH_T508`) in JLCPCB's 3D placement preview to confirm which angle (`90°` vs `270°`) faces the closed back toward `-X` vs `+X`. Set 180°-opposite offsets (`90` vs `270`) for `XF_X30_*_1` (`FUSE_CLIP_ATO_L`) and `XF_X30_*_2` (`FUSE_CLIP_ATO_R`) in `rotation_offsets.csv` and regenerate `breakout6-cpl.csv` (cleanest permanent fix: use one single `FUSE_CLIP_ATO` footprint rotated `0°` and `180°` in KiCad). |
| **R1** | **Risk** | `F_X30_1`..`F_X30_6` (`ATO-58V-BYMOTOR`, user-fitted) | Bridges `VBUS_MOTOR` to `VBUS_X30_1..6` | **58 V DC fuse rating is exceeded by a full 14S pack (`58.8 V`) and braking/OVP transients (`59.1–66 V+`); `parts.csv` also permits "any brand".** Opening a DC fault above `58 V` risks sustained arcing across the ATO gap. Generic "58 V" blades often lack certified `1000 A @ 58 VDC` interrupting ratings (some are relabeled `32 V` fuses). | Littelfuse `TAC` 58 V ATO (`142.6185.xxxx`, ISO 8820-3 / UL 248): rated `58 VDC`, `1000 A @ 58 VDC` interrupting; `DECISIONS.md` D1a/D34/D45/D96 (`D45` explicitly warns 58.8 V exceeds 58 V fuse rating); `parts.csv` lines 8, 11, 14, 17, 20, 23. | **High** | Operate with 10S M18 (`≤42 V`), 13S (`≤54.6 V`, per D115), or 14S charged `≤56 V` (never `58.8 V` with 58 V blades). Specify a UL 248 / ISO 8820-3 certified fuse (e.g., Littelfuse `142.6185.520_` 20 A / `.540_` 40 A) instead of "any brand". |
| **R2** | **Risk** | `XF_X30_1_1`..`XF_X30_6_2` (`T508`), `J_LIMB_XT30_2P2_1..6` (`XT30PW(2+2)-M.G.B`), `F_X30_1..6` | `VBUS_MOTOR`, `VBUS_X30_1..6`, `PWR_GND` | **40 A fuse exceeds `T508` clip (`30 A`) and `XT30` connector (`15 A` cont / `30 A` 1 min) ratings; RS04 steady/peak currents exceed ratings.** A `40 A` Littelfuse TAC holds `44 A` (`110%`) for ≥100 h and up to `54 A` (`135%`) for `0.75–1800 s`, providing no sustained-overload protection for the `30 A` clip, `15 A` XT30, or `16 AWG` motor pigtail between `20 A` and `44 A`. On RS04, estimated steady DC is `19.2–21.1 A` (`1.41×` XT30 continuous rating, ~`2×` contact heating) and peak is `48.8–53.7 A` for `3–10 s` (`122–134%` of 40 A fuse, risking nuisance opening as well as clip/plug heating). On RS06, peak is `33.1–36.4 A` for `4–5 s` (above `30 A` clip and 1-min XT30 rating). | XFCN `T508` Rev A1 p. 1: `30 A` rated (Keystone `3557`: `30 A`); Amass `XT30PW(2+2)-M.G.*` spec p. 2 §5: `15 A` UL1977 (`4 h, <60 °C`), `30 A` (`1 min, <80 °C`); Littelfuse `142.6185.540_`: `110%` ≥360,000 s, `135%` `0.75–1800 s`; `ACTUATORS.md` §10–11. (Partially accepted for RS04 in D68/D71 pending bench test.) | **High** | Safe on RS02 (`20 A` fuse, `6.1 A` steady / `14.6 A` peak). For RS06/RS03/RS04, run the D71/D68 thermal bench test on clip, connector, and fuse; evaluate `30 A` fuses for RS03/RS06 if measured peaks allow (matching the `30 A` clip rating) and retain firmware current caps on RS04 until thermally validated. |
| **R3** | **Risk** | `C_BRK_BULK` (`PA100V220M12X17`, `C54915544`) | Pin 1 (`+` / `VBUS_MOTOR`), Pin 2 (`-` / `PWR_GND`) | **Zero ripple-current margin in the cabled `breakout6` topology even for RS02; unverified for RS06/RS04.** At `20 kHz` motor PWM (`0.7×` derating → `2.45 A`) and `6.67 kHz` brake chopper (`0.3×` → `1.05 A`), `distributed_ripple.py` shows `C_BRK_BULK` at `93.4–101.6%` of rating (`2.29–2.34 A`) on RS02 alone (`7.7 Apk`, assuming `75.85 µF` motor C) and `127%` at tolerance corner. Tinfox now uses RS06 (`14.3 Apk`, `2×` RS02) and load robots use RS04 (`27 Apk`, `3.9×` RS02), whose motor input capacitances are unpublished. | JIERR `PA series` datasheet p. 1 (`105 °C, 2000 h`), p. 2 (frequency factor `0.7` for `10–100 kHz`, `0.3` for `1–10 kHz`), p. 9 (`3500 mA` at `105 °C, 100 kHz`, `30 mΩ`); `electronics/pdn/distributed_ripple.py`; `ACTUATORS.md` §13; `DECISIONS.md` D88. | **High** | Perform the D88/`ACTUATORS.md` §13 LCR input-capacitance measurement on actual RS02/RS06/RS04 units before sustained high-load runs; confirm `C_BRK_BULK` case temperature stays comfortably below `105 °C` (or add parallel ripple capacity if motor C is below the D88 threshold). |
| **R4** | **Risk** | `C_OUT_1`, `C_OUT_2`, `C_BRK_BULK_2` (`PA100V22M6X9`, `C49233038`) vs `H_BRK_5`, `H_BRK_6` | Mechanical body clearance | **`0.083 mm`–`0.145 mm` clearance between bare aluminum polymer cans and `Ø7.0 mm` M3 washers.** At max datasheet diameter (`6.3 + 0.5 = 6.8 mm`, `r = 3.40 mm`), `C_OUT_1` and `C_OUT_2` sit `6.983 mm` from `H_BRK_5`/`H_BRK_6` (`0.083 mm` to a `3.50 mm`-radius ISO 7089 M3 washer), and `C_BRK_BULK_2` sits `7.045 mm` from `H_BRK_5` (`0.145 mm`). Minor lead tilt or washer play in the `Ø3.2 mm` hole will cause steel-washer contact against the thin-film aluminum can. | JIERR `PA series` datasheet p. 2 (`ØD + 0.5 max`, `薄膜铝壳` thin-film aluminum case) & p. 9 (`6.3 × 9 mm`); `electronics/tools/out/breakout6/positions.csv`; `electronics/layout/breakout6/NOTES.md` (`3.50 mm` M3 washer radius). | **High** | Omit `Ø7.0 mm` steel washers at `H_BRK_5` and `H_BRK_6` (use plain ISO 4762 M3 SHCS `Ø5.5 mm` head for `0.83 mm` clearance, or nylon washers), and inspect on first assembly. |
| **R5** | **Risk** | `LED_FUSE_X30_1..6` (`NCD0805R1`), `R_FUSE_X30_1..6` (`100 kΩ`), `C_OUT_1..6` (`22 µF`) | `VBUS_MOTOR`, `FLED_X30_1..6`, `VBUS_X30_1..6` | **Very dim blown-fuse LED on 10S packs (`0.26–0.34 mA`), plus live-rail back-feed onto unplugged unfused outlets.** At `28–36 V` (10S M18), LED current is `0.26–0.34 mA` (`1.3–1.7%` of the `20 mA` datasheet test current, `~1–2 mcd` estimated — likely hard to see outside a dim room). Also, with no motor plugged in and fuse open/removed, `R_FUSE_X30_k` + LED charges `C_OUT_k` (`τ = 2.2 s`) to `VBUS_MOTOR − 1.6 V` (up to `57 V`, `36 mJ`), transiently lighting the LED for ~`5–8 s` at power-up, leaving an "unfused" port energized at ~`57 V` (confusing DMM checks), and potentially glowing dimly continuously if `C_OUT_k` leaks near its `500 µA` datasheet limit. | Nationstar `NCD0805R1` (`FGH/BD-0053.01-21B`, p. 1): `IV = 50–230 mcd` (typ `115 mcd`) at `IF = 20 mA`, `VF = 1.5–2.6 V`; JIERR `PA series` p. 9: `PA100V22M6X9` max leakage `500 µA` (2 min at `100 V`); `DECISIONS.md` D76 (originally targeted ~`47 kΩ, 1 mA`). | **High** (circuit math); **Medium** (perceived brightness) | Document in service instructions that pulling a fuse does not drop an unplugged outlet to `0 V` while the rail is live (always disarm/unplug battery before servicing outlets). Check LED legibility at `36 V` on the first board; if too dim, change `R_FUSE_X30_1..6` to `47 kΩ 1206` (`0.73 mA @ 36 V`, `1.21 mA @ 58.8 V`, `70 mW` max). |
| **R6** | **Risk** | `P_IN_PLUS`, `P_IN_MINUS`, `P_IN_MINUS_2` <-> Core `P_OUT_*` | `VBUS_MOTOR`, `PWR_GND` link hardware | **Thin thread engagement (`1.7–3.7 mm`) on the core board's `P_OUT_*` standoffs when stacking two breakout6 ring lugs with an `M5 × 8` screw.** With two `1.0–2.0 mm` ring-lug palms (D77) plus a `1.0 mm` ISO 7089 flat washer and `1.3 mm` DIN 6796 conical washer (`4.3–6.3 mm` total stack), an `M5 × 8` screw engages only `1.7–3.7 mm` (~2.1 threads at `2.0 mm` lugs) into the brass standoff at `2 N·m`, risking stripped threads on the core side. (`breakout6` itself has one lug per post: `3.7–4.7 mm` engagement, OK.) | `parts.csv` lines 26–28; `electronics/pdn/parts.csv` lines 219–221; `DECISIONS.md` D77 ("two lugs stacked per M5 post"); ISO 7089 / DIN 6796 M5 thicknesses. | **High** | Use `M5 × 10` screws on the core's two-lug top end (or specify lug palms `≤1.2 mm`), and check that bottom (`4.1 mm`) + top screw lengths do not collide inside the `10 mm` female-female standoff (or fit `M5 × 12` standoffs on the core). |
| **N1** | **Note** | `R_FUSE_X30_1..6` (`1206W4F1003T5E`, `C17900`) | `VBUS_MOTOR`, `FLED_X30_1..6` | **Rated continuous working voltage is `158.1 V`, not `200 V` (`parts.csv`), and notes cite `58.86 V` instead of `58.8 V`.** By Uniroyal's formula `RCWV = √(P × R) = √(0.25 × 100 kΩ) = 158.1 V` (governs when below the `200 V` element limit). Still well above `58.8 V` (`2.69×`) and `96.8 V` fault (`1.63×`). | Uniroyal `Thick Film Chip Resistors` Rev V.3 (Feb. 12, 2019), p. 5 §7 & §9 (`200 V` max working, `RCWV = √(P × R)`). | **High** | Cosmetic/documentation only; no hardware change needed. |
| **N2** | **Note** | `J_LIMB_XT30_2P2_1..6` (`XT30PW(2+2)-M.G.B`, `C19268030`) | Pads 1–4 | **Short solder tail (`1.9 mm`) in `1.6 mm` PCB** leaves `0.30 mm` nominal (`0.14–0.46 mm` over ±10% board thickness) bottom-side lead protrusion. Standard for Amass `XT30PW` on `1.6 mm` boards, but minimal for visual bottom-fillet inspection. | Amass `XT30PW(2+2)-M.G.*` spec p. 2 §3 (`Solder Tail Length: 1.9 mm`) & p. 3 §9 (`2-1.90`); `layout.json` (`1.6 mm` 4-layer stackup). | **High** | Inspect solder barrel fill on all 6 connectors upon receipt from JLCPCB. |
| **N3** | **Note** | `XF_X30_1_1..6_2` (`T508`, `C41355742`) | Pads 1–2 | **`1.70 mm` PCB drill vs maker's `1.60 mm` hole reduces barbed-leg pre-solder snap retention.** Leg cross-section is `1.58 × 0.40 mm` (`0.50 mm` at barb, diagonal `1.66 mm`), designed to grip a `1.60 mm` hole before wave soldering. | XFCN `T508` Rev A1 p. 1 (`(1.60) DIA`); Keystone `3557` Rev C p. 1 (`.063 [1.60] DIA`); `FUSE_CLIP_ATO_L/R.kicad_mod` (`drill 1.7`). | **High** | No change required (eases insertion), but verify clip alignment and verticality on delivered JLCPCB boards before inserting fuses. |
| **N4** | **Note** | `LED_FUSE_X30_1..6` (`NCD0805R1`, `C84256`) | Pads 1–2 | **Operating temperature ceiling (`85 °C`) is marginally below D114's `87.1 °C` held-50 A steady model.** However, `50 A` is a `10 s` burst (not steady state), `30 A` continuous max is `64.2 °C`, and storage rating (`-40 ~ +100 °C`) covers cold survival. | Nationstar `NCD0805R1` (`FGH/BD-0053.01-21B`, p. 1): `TOPR = -30 ~ +85 °C`, `Tstg = -40 ~ +100 °C`; `layout/breakout6/NOTES.md` (D114 table). | **High** | Acceptable as-is; keep sustained board temperature below `85 °C`. |
| **N5** | **Note** | `P_IN_PLUS`, `P_IN_MINUS`, `P_IN_MINUS_2`, `C_BRK_BULK`, docs | Silkscreen / documentation | **Stale prose and renders:** `placement_notes.md` still gives `size_mm: [91.0, 69]` (actual `95.95 × 67.0 mm`), `C_BRK_BULK` "within 30 mm of link pads" (actual `67 mm`, relaxed in `NOTES.md`), and "same pad-to-pad vector as core" (`breakout6` is `(0, -23)`, core is `(0, +23)`, harmless because cable-only); `parts.csv` still describes stacked "Posts" (`D77` is cable-only); `tools/out/breakout6/top.png` predates the `+ VBUS` / `- GND` silkscreen added to `breakout6.kicad_pcb` (`F.SilkS` only; `B.SilkS` has no polarity labels). | `placement_notes.md` lines 6, 18, 21; `parts.csv` lines 26–28; `breakout6.kicad_pcb` (`F.SilkS` `+ VBUS` at `(12.6, 49.1)`, `- GND` at `(12.6, 26.1)` & `(12.6, 19.9)`). | **High** | Refresh `top.png` and clean up stale prose on next revision; optionally mirror `+ VBUS` / `- GND` onto `B.SilkS` where the bottom screw enters. |

---

## 2. Subsystem-by-Subsystem Pin Audit and Verdicts

### 2.1 Subsystem `LIMB`: Six XT30(2+2) Motor Ports, Blade Fuses, Blown-Fuse Indicators, and Outlet Capacitors (48 parts)

**Goal (`REVIEW-CONTEXT.md`):** Six motor ports XT30(2+2), power pins only, each behind its own fuse sized to the motor (D67 onward); polarity to the RobStride lead. Plus D76 blown-fuse LED indicator and D88 outlet reservoir capacitor per port.

#### Datasheets verified for `LIMB`
- **`J_LIMB_XT30_2P2_1..6`**: Changzhou Amass Electronics Co., Ltd., `XT30PW(2+2)-M.G.*` Product Specification (LCSC `C19268030`, 3 pp.). Confirmed `C19268030` = `XT30PW(2+2)-M.G.B` (gold-plated `0.03 µm`, black PA66 UL94-V0). Footprint `board:XT30PW-2P2-M` matches p. 3 §9 to `0.00 mm` (`2 × Ø1.60` power pins in `Ø2.0` drills at `5.00 mm` pitch; `2 × 0.60 × 0.60 mm` signal pins in `Ø1.0` drills `3.85 mm` from Pad 2 and `1.23`/`3.23 mm` toward mating face; body `15.50 × 12.53 × 5.20 mm`). Top-view polarity verified directly against p. 2 photo and p. 3 3D render: looking into mating face with PCB below, Left = square `+` (Pad 1), Middle = chamfered `-` (Pad 2), Right = signal pins (Pads 3 & 4).
- **`XF_X30_1_1..6_2`**: XFCN `T508` drawing Rev A1 (dated 2024.06.15, ECN 2024.04.17, LCSC `C41355742`, 1 p.); second source Keystone Electronics Corp. `3557` DWG Rev C (dated 12.04.14, LCSC `C2680614`, 1 p.). Confirmed `C41355742` = `T508` (`30 A`, `0.40 mm` nickel-plated brass, legs `1.58 × 0.40 mm` at `3.40 mm` pitch, `W = 13.5 mm` Standard ATO).
- **`F_X30_1..6`**: User-fitted 58 V ATO blade fuse (reference: Littelfuse `TAC` `142.6185.xxxx`, `58 VDC`, `1000 A @ 58 VDC`, ISO 8820-3 / UL 248, `19.0 × 5.0 × 13.2 mm`).
- **`R_FUSE_X30_1..6`**: Uniroyal Electronics Global Co., Ltd., `Thick Film Chip Resistors` Data Sheet Rev V.3 (Feb. 12, 2019, LCSC `C17900`, 9 pp.). Confirmed `C17900` = `1206W4F1003T5E` (`1206`, `1/4 W` @ `70 °C`, `±1%`, `100 kΩ`, `200 V` max working / `158.1 V` RCWV, `400 V` overload, `-55..+155 °C`). Footprint `R_1206_3216Metric` matches p. 4–5.
- **`LED_FUSE_X30_1..6`**: Nationstar Optoelectronics, `NCD0805R1` Chip LED Datasheet `FGH/BD-0053.01-21B` (LCSC `C84256`, 2 pp.). Confirmed `C84256` = `NCD0805R1` (`0805` red `615–630 nm`, `IF max = 25 mA`, `VR max = 5 V`, `PD = 65 mW`, `VF = 1.5–2.6 V` typ `2.0 V` @ `20 mA`, `IV = 50–230 mcd` typ `115 mcd` @ `20 mA`, `TOPR = -30..+85 °C`, `Tstg = -40..+100 °C`). Cathode marked with green dots (left in p. 2 outline) = KiCad `LED_0805_2012Metric` Pad 1 (`K`).
- **`D_FUSE_X30_1..6`**: Semtech Electronics Ltd. (Hong Kong), `1N4148W` Rev 05 (20/09/2016, LCSC `C81598`, 3 pp.). Confirmed `C81598` = `1N4148W` (`SOD-123`, marking `W1`, Pin 1 = Cathode band, Pin 2 = Anode; `VR = 75 V`, `VRM = 100 V`, `IF(AV) = 150 mA`, `VF ≤ 0.715 V @ 1 mA`, `Ptot = 400 mW`, `Tj max = 150 °C`). Matches KiCad `D_SOD-123` (Pad 1 = `K`, Pad 2 = `A`).
- **`C_OUT_1..6`**: Shenzhen JIERR Technology Co., Ltd., `PA series` Aluminum Solid Capacitors (LCSC `C49233038`, 9 pp.). Confirmed `C49233038` = `PA100V22M6X9` (`22 µF ±20%`, `100 V`, `30 mΩ @ 100 kHz`, `2600 mA @ 105 °C / 100 kHz`, `0.7×` @ `10–100 kHz` = `1.82 A`, `500 µA` max leakage, `Ø6.3 × 9 mm`, `F = 2.5 mm`, `Ød = 0.5/0.6 mm`, `-55..+105 °C`, `2000 h`). Longer lead / unshaded side = `+` = KiCad `CP_Radial_D6.3mm_P2.50mm` Pad 1.

#### Pin-by-pin table (`LIMB` — all 6 identical outlet cells `k = 1..6`, 48 parts)

Each outlet `k ∈ {1, 2, 3, 4, 5, 6}` has identical circuit topology; all six instances were verified individually against `netlist.csv`, `breakout6.kicad_pcb`, and `breakout6-cpl.csv` (zero per-channel deviations).

| Ref (`k = 1..6`) | MPN / LCSC | Package / Footprint | Pad | Datasheet Pin Name / Function | Net (`breakout6.kicad_pcb`) | Status / Finding |
|---|---|---|---|---|---|---|
| `J_LIMB_XT30_2P2_k` | `XT30PW(2+2)-M.G.B` / `C19268030` | Right-angle 2+2 / `board:XT30PW-2P2-M` | 1 | Power `+` (square cavity) | `VBUS_X30_k` | **OK (wiring)**; **R2** (RS04 `21.1 A` steady > `15 A` rating), **N2** (`1.9 mm` tail) |
| `J_LIMB_XT30_2P2_k` | `XT30PW(2+2)-M.G.B` / `C19268030` | Right-angle 2+2 / `board:XT30PW-2P2-M` | 2 | Power `-` (chamfered cavity, beside signals) | `PWR_GND` | **OK (wiring)**; **R2**, **N2** |
| `J_LIMB_XT30_2P2_k` | `XT30PW(2+2)-M.G.B` / `C19268030` | Right-angle 2+2 / `board:XT30PW-2P2-M` | 3 | Signal pin (0.6 mm sq, rear, `1.23 mm` from power row) | *(unconnected)* | **OK** (intentionally NC per D74; no copper outside pad; contact 3 vs 4 order unverified, harmless) |
| `J_LIMB_XT30_2P2_k` | `XT30PW(2+2)-M.G.B` / `C19268030` | Right-angle 2+2 / `board:XT30PW-2P2-M` | 4 | Signal pin (0.6 mm sq, front, `3.23 mm` from power row) | *(unconnected)* | **OK** (intentionally NC per D74; no copper outside pad) |
| `XF_X30_k_1` | `T508` / `C41355742` | THT ATO clip / `board:FUSE_CLIP_ATO_L` | 1 | Clip leg 1 (common brass body) | `VBUS_MOTOR` | **E1 (CPL rotation bug)**; **R2** (`30 A` clip vs `40 A` fuse); **N3** (`1.7 mm` drill) |
| `XF_X30_k_1` | `T508` / `C41355742` | THT ATO clip / `board:FUSE_CLIP_ATO_L` | 2 | Clip leg 2 (common brass body) | `VBUS_MOTOR` | **E1**; **R2**; **N3** |
| `XF_X30_k_2` | `T508` / `C41355742` | THT ATO clip / `board:FUSE_CLIP_ATO_R` | 1 | Clip leg 1 (common brass body) | `VBUS_X30_k` | **E1 (same CPL angle as `_1` — 180° backwards in pair!)**; **R2**; **N3** |
| `XF_X30_k_2` | `T508` / `C41355742` | THT ATO clip / `board:FUSE_CLIP_ATO_R` | 2 | Clip leg 2 (common brass body) | `VBUS_X30_k` | **E1**; **R2**; **N3** |
| `F_X30_k` | `ATO-58V-BYMOTOR` / *(user-fitted)* | ATO blade outline / `board:FUSE_ATO_BODY` | *(none)* | Blade 1 (`XF_X30_k_1`) ↔ Blade 2 (`XF_X30_k_2`) | Bridges `VBUS_MOTOR` ↔ `VBUS_X30_k` | **R1** (`58 V` rating vs `58.8 V` 14S / "any brand"); **R2** (`40 A` fuse coordination) |
| `R_FUSE_X30_k` | `1206W4F1003T5E` / `C17900` | 1206 / `R_1206_3216Metric` | 1 | Terminal 1 (non-polarized) | `VBUS_MOTOR` | **OK**; **R5** (low LED current at 10S), **N1** (`158.1 V` RCWV) |
| `R_FUSE_X30_k` | `1206W4F1003T5E` / `C17900` | 1206 / `R_1206_3216Metric` | 2 | Terminal 2 (non-polarized) | `FLED_X30_k` | **OK** |
| `LED_FUSE_X30_k` | `NCD0805R1` / `C84256` | 0805 / `LED_0805_2012Metric` | 1 | Cathode (`K`, green-dot end) | `VBUS_X30_k` | **OK (wiring & CPL)**; **R5**, **N4** (`85 °C` max) |
| `LED_FUSE_X30_k` | `NCD0805R1` / `C84256` | 0805 / `LED_0805_2012Metric` | 2 | Anode (`A`) | `FLED_X30_k` | **OK (wiring & CPL)** |
| `D_FUSE_X30_k` | `1N4148W` / `C81598` | SOD-123 / `D_SOD-123` | 1 | Cathode (`K`, band end) | `FLED_X30_k` | **OK (wiring & CPL; clears prior UNSURE)** |
| `D_FUSE_X30_k` | `1N4148W` / `C81598` | SOD-123 / `D_SOD-123` | 2 | Anode (`A`) | `VBUS_X30_k` | **OK (wiring & CPL)** |
| `C_OUT_k` | `PA100V22M6X9` / `C49233038` | Radial Ø6.3×9 P2.5 / `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (`+`, longer lead, unshaded half) | `VBUS_X30_k` | **OK (wiring & CPL)**; **R4** (`C_OUT_1`/`C_OUT_2` `0.083 mm` to M3 washer), **R5** (charges through LED when unfused) |
| `C_OUT_k` | `PA100V22M6X9` / `C49233038` | Radial Ø6.3×9 P2.5 / `CP_Radial_D6.3mm_P2.50mm` | 2 | Cathode (`-`, shorter lead, shaded half) | `PWR_GND` | **OK (wiring & CPL)** |

#### Recomputed `LIMB` behaviour and verdict
- **Blown-fuse indicator math (`R = 100 kΩ ±1%`, `VF(LED) ≈ 1.7 V` at `<1 mA`, `VF(1N4148W) ≤ 0.715 V` at `1 mA`):**
  - *Fuse intact:* `V(VBUS_MOTOR) − V(VBUS_X30_k) ≤ 0.10 V` (Littelfuse TAC drop at rated current) ≪ `VF(LED)` → LED off (`0 mA`).
  - *Fuse open, motor connected (motor standby `18–40 mA` pulls `VBUS_X30_k` low):*
    - `28.0 V` (10S cutoff): `IF = 0.263 mA`, `PR = 6.9 mW`.
    - `36.0 V` (10S nom): `IF = 0.343 mA`, `PR = 11.8 mW`.
    - `42.0 V` (10S full): `IF = 0.403 mA`, `PR = 16.2 mW`.
    - `54.6 V` (13S full): `IF = 0.529 mA`, `PR = 28.0 mW`.
    - `58.8 V` (14S full): `IF = 0.571 mA`, `PR = 32.6 mW` (matches note `0.57 mA`; `16%` of `205.9 mW` derated `1206` rating at `85 °C`).
    - `96.8 V` (clamp fault): `IF = 0.950 mA`, `PR = 90.3 mW` (`45%` of `199.7 mW` derated at `87.1 °C`; voltage `95.0 V` vs `158.1 V` RCWV).
  - *Reverse polarity across open fuse (`VBUS_X30_k > VBUS_MOTOR`, e.g., motor regen or rail disarm while `C_OUT_k` is charged):* `D_FUSE_X30_k` conducts (`≤ 0.58 mA` at `58.8 V`, `≤ 0.96 mA` at `96.8 V` vs `150 mA` rating), clamping LED reverse voltage to `≤ 0.715 V` (`14%` of `5 V` abs max). When LED is forward-biased, `D_FUSE_X30_k` sees `≤ 2.6 V` reverse (`3.5%` of `75 V` rating).
  - *Fuse open/absent, no motor connected:* `R_FUSE_X30_k` + LED charges `C_OUT_k` (`22 µF`, `τ = 2.2 s`) to `VBUS_MOTOR − 1.6 V` (up to `57 V`), causing a ~`5–8 s` glow at power-up and leaving the outlet live at ~`57 V` (`R5`).
- **Power / protection ratings:** On RS02 (`20 A` fuse, `6.1 A` steady / `14.6 A` peak), every part has solid margin. On RS03/RS06/RS04 (`40 A` fuse), `R1` (`58 V` vs `58.8 V` 14S) and `R2` (`40 A` fuse vs `30 A` clip / `15 A` XT30) are real margin gaps.
- **Subsystem verdict:** **FAILS assembly (`E1`) until `breakout6-cpl.csv` / `rotation_offsets.csv` fixes the `T508` clip pair orientation.** Electrically, the schematic and PCB wiring meet the goal for 10S/13S RS02 (and RS03/RS06/RS04 subject to `R1`, `R2`, `R4`, `R5`).

---

### 2.2 Subsystem `LINK`: Power Link Pads to the Core (3 parts)

**Goal (`REVIEW-CONTEXT.md`):** Power link pads to the core (`VBUS_MOTOR` and dual `PWR_GND` return, D54/D62/D77).

#### Pin-by-pin table (`LINK`, 3 parts)

| Ref | MPN / LCSC | Package / Footprint | Pad | Datasheet / Mechanical Pin Function | Net (`breakout6.kicad_pcb`) | Status / Finding |
|---|---|---|---|---|---|---|
| `P_IN_PLUS` | *(DNP mechanical: M5×10 brass hex standoff + M5×8 ISO 4762 + ISO 7089 + DIN 6796)* | `Ø14.0 mm` pad, `Ø5.3 mm` hole + 12× `Ø0.6 mm` vias at `R=6.0 mm` / `board:LINK_M5_STANDOFF` | 1 | Positive rail power post (`+ VBUS` silk at `(12.6, 49.1)`) | `VBUS_MOTOR` | **OK** (`breakout6` side); **R6** (core side 2-lug screw engagement), **N5** |
| `P_IN_MINUS` | *(same)* | `board:LINK_M5_STANDOFF` | 1 | Ground return post 1 (`- GND` silk at `(12.6, 26.1)`) | `PWR_GND` | **OK** (`breakout6` side); **R6**, **N5** |
| `P_IN_MINUS_2` | *(same)* | `board:LINK_M5_STANDOFF` | 1 | Ground return post 2 (`- GND` silk at `(12.6, 19.9)`) | `PWR_GND` | **OK** (`breakout6` side); **R6**, **N5** |

#### Recomputed `LINK` behaviour and verdict
- **Pad mechanics:** `Ø5.3 mm` hole matches ISO 273 fine clearance for M5. The `8 mm` across-flats standoff (`R_corner = 4.62 mm`) and `Ø10.0 mm` ISO 7089 flat washer (`R = 5.00 mm`) bear cleanly on solid copper inside the ring of twelve `Ø0.6 mm` stitch vias (`R = 6.00 mm`, pad inner edge `5.40 mm`), avoiding via crushing. Solid zone connections (`zone_connect 2`) join all four 1 oz layers.
- **Fastener stack-up:** On `breakout6` (1 lug per post), PCB side stack is `1.6 (PCB) + 1.0 (ISO 7089) + 1.3 (DIN 6796) = 3.9 mm` → `4.1 mm` engagement (~5.1 threads) in the `10 mm` brass standoff; lug side stack is `1.0..2.0 (lug) + 1.0 + 1.3 = 3.3..4.3 mm` → `3.7..4.7 mm` engagement (~4.6–5.9 threads), total `7.8–8.8 mm < 10 mm` (no bottoming). On the **core** (`P_OUT_*`), stacking two lugs (`D77`) drops engagement to `1.7–3.7 mm` (`R6`).
- **Subsystem verdict:** **MEETS GOAL** on `breakout6` itself; address `R6` on the core-side hardware kit.

---

### 2.3 Subsystem `FEED`: Far-End Bulk Capacitors (2 parts)

**Goal (`REVIEW-CONTEXT.md`):** Far-end bulk capacitor on the feed (D54), plus D88 supplemental breakout trunk reservoir.

#### Datasheets verified for `FEED`
- **`C_BRK_BULK`**: JIERR `PA series` (LCSC `C54915544`, 9 pp.). Confirmed `C54915544` = `PA100V220M12X17` (`220 µF ±20%`, `100 V`, `30 mΩ @ 100 kHz`, `3500 mA @ 105 °C / 100 kHz`, `1000 µA` max leakage, `Ø12.5 × 17 mm` (`Ø13.0 × 18 mm` max), `F = 5.0 mm`, `Ød = 0.6 mm`, `-55..+105 °C`, `2000 h`). Matches `CP_Radial_D12.5mm_P5.00mm` (`1.20 mm` drill, `5.00 mm` pitch).
- **`C_BRK_BULK_2`**: JIERR `PA series` (LCSC `C49233038`, 9 pp.). Confirmed `C49233038` = `PA100V22M6X9` (`22 µF ±20%`, `100 V`, `30 mΩ @ 100 kHz`, `2600 mA @ 105 °C / 100 kHz`, `Ø6.3 × 9 mm`, `F = 2.5 mm`). Matches `CP_Radial_D6.3mm_P2.50mm` (`0.80 mm` drill, `2.50 mm` pitch).

#### Pin-by-pin table (`FEED`, 2 parts)

| Ref | MPN / LCSC | Package / Footprint | Pad | Datasheet Pin Name / Function | Net (`breakout6.kicad_pcb`) | Status / Finding |
|---|---|---|---|---|---|---|
| `C_BRK_BULK` | `PA100V220M12X17` / `C54915544` | Radial Ø12.5×17 P5.0 / `CP_Radial_D12.5mm_P5.00mm` | 1 | Anode (`+`, longer lead, unshaded half) | `VBUS_MOTOR` | **OK (wiring & CPL)**; **R3** (ripple margin), **N5** (`67 mm` from link pads vs `30 mm` note) |
| `C_BRK_BULK` | `PA100V220M12X17` / `C54915544` | Radial Ø12.5×17 P5.0 / `CP_Radial_D12.5mm_P5.00mm` | 2 | Cathode (`-`, shorter lead, shaded half) | `PWR_GND` | **OK (wiring & CPL)** |
| `C_BRK_BULK_2` | `PA100V22M6X9` / `C49233038` | Radial Ø6.3×9 P2.5 / `CP_Radial_D6.3mm_P2.50mm` | 1 | Anode (`+`, longer lead, unshaded half) | `VBUS_MOTOR` | **OK (wiring & CPL)**; **R4** (`0.145 mm` to M3 washer at `H_BRK_5`) |
| `C_BRK_BULK_2` | `PA100V22M6X9` / `C49233038` | Radial Ø6.3×9 P2.5 / `CP_Radial_D6.3mm_P2.50mm` | 2 | Cathode (`-`, shorter lead, shaded half) | `PWR_GND` | **OK (wiring & CPL)** |

#### Recomputed `FEED` behaviour and verdict
- **Voltage margin:** `100 V` rating gives `41.2%` margin at `58.8 V` (14S full) and `3.2%` margin at `96.8 V` clamp surge.
- **Total breakout capacitance (one board):** `220 + 22 + 6 × 22 = 374 µF` nominal (`448.8 µF` at `+20%`), matching `distributed_ripple.py` (`1084 µF` board total across core + two breakouts; `5.316 mF` max with `4 mF` motor allowance vs `5.32 mF` core precharge limit).
- **Ripple current (`C_BRK_BULK`):** Datasheet `3500 mA @ 100 kHz` derates by `0.7` to `2.45 A` (`10–100 kHz`) and `0.3` to `1.05 A` (`1–10 kHz`). In the cabled D77 configuration, `distributed_ripple.py` computes `2.29 A` (`93.4%`) at `25.8 kHz` brake and `2.34 A` (`101.6%` weighted) at `6.67 kHz` brake for RS02 (`7.7 Apk`), with RS06/RS04 unmodeled (`R3`).
- **Subsystem verdict:** **MEETS GOAL electrically for voltage and transient damping, WITH RISK `R3`** on ripple current until motor input capacitance is measured (and `R4` washer clearance on `C_BRK_BULK_2`).

---

### 2.4 Subsystem `MOUNT`: Board Mounting Holes (6 parts)

**Goal (`REVIEW-CONTEXT.md`):** Board holes (M3 unplated mechanical support).

#### Pin-by-pin table (`MOUNT`, 6 parts)

| Ref | MPN / LCSC | Package / Footprint | Pad | Function | Net (`breakout6.kicad_pcb`) | Status / Finding |
|---|---|---|---|---|---|---|
| `H_BRK_1` | *(DNP)* | `Ø3.2 mm` NPTH / `MountingHole_3.2mm_M3` | *(NPTH)* | Mounting hole NW `(3.50, 18.00)` | *(unconnected)* | **OK** (`0.68 mm` washer-to-`P_IN_MINUS_2` pad clearance; grounded pad) |
| `H_BRK_2` | *(DNP)* | `Ø3.2 mm` NPTH / `MountingHole_3.2mm_M3` | *(NPTH)* | Mounting hole SW `(3.50, 51.00)` | *(unconnected)* | **OK** (`0.68 mm` washer-to-`P_IN_PLUS` live pad clearance; nylon washer is cheap insurance) |
| `H_BRK_3` | *(DNP)* | `Ø3.2 mm` NPTH / `MountingHole_3.2mm_M3` | *(NPTH)* | Mounting hole NE `(92.45, 18.00)` | *(unconnected)* | **OK** (once **E1** is fixed; if `XF_X30_3_2` is reversed by E1, live clip jaw sits `0.09 mm` from washer!) |
| `H_BRK_4` | *(DNP)* | `Ø3.2 mm` NPTH / `MountingHole_3.2mm_M3` | *(NPTH)* | Mounting hole SE `(92.45, 51.00)` | *(unconnected)* | **OK** |
| `H_BRK_5` | *(DNP)* | `Ø3.2 mm` NPTH / `MountingHole_3.2mm_M3` | *(NPTH)* | Mounting hole center-W `(36.225, 34.50)` | *(unconnected)* | **R4** (`0.083 mm` from `Ø7.0 mm` M3 washer to `C_OUT_1`, `0.145 mm` to `C_BRK_BULK_2`) |
| `H_BRK_6` | *(DNP)* | `Ø3.2 mm` NPTH / `MountingHole_3.2mm_M3` | *(NPTH)* | Mounting hole center-E `(59.725, 34.50)` | *(unconnected)* | **R4** (`0.083 mm` from `Ø7.0 mm` M3 washer to `C_OUT_2`) |

#### Verdict (`MOUNT`)
- **MEETS GOAL** with `R4` hardware note (omit `Ø7.0 mm` steel washers at `H_BRK_5` and `H_BRK_6`; `H_BRK_1..6` copper keep-outs are `≥4.60 mm` routed / `≥4.18 mm` pads, meeting `0.60 mm` 58.8 V clearance).

---

## 3. Interfaces and Nets as a Whole

### 3.1 Interface 1: Core Board (`electronics/pdn`) ↔ `breakout6` Power Link
- **Pin-to-pin mapping (verified against `electronics/pdn/parts.csv` & `netlist.csv`):**
  - Core `P_OUT_PLUS` (`VBUS_MOTOR`, `(118.5, 15.0)`) ↔ `breakout6` `P_IN_PLUS` (`VBUS_MOTOR`, `(12.6, 57.5)`) — **MATCH**.
  - Core `P_OUT_MINUS` (`PWR_GND`, `(118.5, 38.0)`) ↔ `breakout6` `P_IN_MINUS` (`PWR_GND`, `(12.6, 34.5)`) — **MATCH**.
  - Core `P_OUT_MINUS_2` (`PWR_GND`, `(118.5, 61.0)`) ↔ `breakout6` `P_IN_MINUS_2` (`PWR_GND`, `(12.6, 11.5)`) — **MATCH**.
- **Power / ground return:** Dual ground return (`D62`) prevents a single loose ground lug from forcing motor return current through the CAN harness to the logic board. Both boards carry `F.SilkS` polarity labels (`+ VBUS`, `- GND`). No logic or signal lines cross this boundary (`0 V` / `28–58.8 V` DC power only). See `R6` for core-side two-lug screw length.

### 3.2 Interface 2: `breakout6` Motor Outlets ↔ RobStride Motor Leads (`ACTUATORS.md` §7)
- **Pin-to-pin mapping (`J_LIMB_XT30_2P2_1..6`, male `XT30PW(2+2)-M.G.B`, mating to female `XT30(2+2)-F.G.B` power-only cable):**
  - Pad 1 (`VBUS_X30_k`, square cavity, `+` silk) ↔ Cable Pin 1 (red, `+`) ↔ Motor `XT30PB(2+2)-M` / `XT30APW-M` Pin 1 (`VBAT+`, square cavity) — **MATCH**.
  - Pad 2 (`PWR_GND`, chamfered cavity adjacent to signals) ↔ Cable Pin 2 (black, `-`) ↔ Motor Pin 2 (`GND`, chamfered cavity) — **MATCH**.
  - Pads 3 & 4 (`NC` on `breakout6`) ↔ **Not wired in cable** (`D74`; board silkscreen prints `"POWER PINS ONLY, NO STOCK 4-WIRE LEADS"` along both outlet edges so stock 4-wire leads cannot add an unterminated CAN stub).
- **Signal levels / ground return:** Power only across this connector; CAN daisy-chains directly from the logic board through the motors' own two ports, sharing `PWR_GND` as reference (`ACTUATORS.md` §7, D74, D81).

### 3.3 Nets as a Whole (`netlist.csv` & `breakout6.kicad_pcb`)
All 14 nets were checked programmatically against `breakout6.kicad_pcb` (0 mismatches):
- `VBUS_MOTOR` (21 pins): `P_IN_PLUS.1`, `C_BRK_BULK.1`, `C_BRK_BULK_2.1`, `XF_X30_1_1..6_1` (12 pins), `R_FUSE_X30_1..6.1` (6 pins). Properly sourced from core `P_OUT_PLUS`.
- `PWR_GND` (16 pins): `P_IN_MINUS.1`, `P_IN_MINUS_2.1`, `C_BRK_BULK.2`, `C_BRK_BULK_2.2`, `C_OUT_1..6.2` (6 pins), `J_LIMB_XT30_2P2_1..6.2` (6 pins). Properly returned to core star ground via dual links.
- `VBUS_X30_1..6` (6 nets, 6 pins each): `XF_X30_k_2` (2 pins), `J_LIMB_XT30_2P2_k.1`, `C_OUT_k.1`, `LED_FUSE_X30_k.1`, `D_FUSE_X30_k.2`. Properly sourced from `VBUS_MOTOR` via user-fitted fuse `F_X30_k`.
- `FLED_X30_1..6` (6 nets, 3 pins each): `R_FUSE_X30_k.2`, `LED_FUSE_X30_k.2`, `D_FUSE_X30_k.1`. Properly closed blown-fuse indicator node.
- **Single-pin nets:** 0. **Unconnected power nets:** 0. **Fighting outputs / floating inputs / swapped pairs:** 0 (no active ICs or differential buses on this board). **Intentionally unconnected pins:** 12 (`J_LIMB_XT30_2P2_1..6` pads 3–4, no copper beyond pads) + 6 NPTH mounting holes (`H_BRK_1..6`).
- **BOM/CPL parity:** 44 populated parts in `parts.csv` = 44 designators in `breakout6-bom.csv` = 44 rows in `breakout6-cpl.csv` (all LCSC codes verified against exact MPNs).

---

## 4. Could Not Verify / Still Open

1. **Exact EasyEDA `0°` facing direction of `C41355742` (`CONN-TH_T508`):** EasyEDA's public component API returned HTTP 403, so we could not directly read EasyEDA's silk/3D outline for `CONN-TH_T508`. We proved mathematically (100% certainty) that assigning the same CPL angle (`90°`/`90°` or `270°`/`270°`) to both clips of every pair guarantees 6 of 12 clips are 180° backwards (`E1`), but the owner must inspect JLCPCB's 3D/assembly preview to confirm whether `FUSE_CLIP_ATO_L` takes `90°` and `FUSE_CLIP_ATO_R` takes `270°`, or vice versa.
2. **RobStride motor internal capacitance and measured DC bus currents (`RS02`/`RS03`/`RS04`/`RS06`):** Not published by RobStride (`ACTUATORS.md` §13). Ripple current margin on `C_BRK_BULK` (`R3`) and thermal margin on `XT30`/`T508`/40 A fuses for RS04/RS06 (`R2`) depend on measuring real motors.
3. **Amass `XT30PW(2+2)-M.G.B` signal-hole contact numbering (Pin 3 vs Pin 4):** Omitted on Amass spec p. 3 §9. Zero impact on `breakout6` because both signal pins are unconnected (`NC`, D74).
4. **Perceived brightness of `NCD0805R1` at `0.26–0.57 mA`:** Nationstar's datasheet only tabulates luminous intensity at `20 mA` (`50–230 mcd`) with no low-current curve; actual visibility in shop lighting must be verified on a first board (`R5`).
5. **Littelfuse `TAC` (`142.6185.xxxx`) PDF document number/revision:** `F_X30_1..6` are user-fitted with no MPN/LCSC in `parts.csv`; ratings were confirmed from distributor/Littelfuse indexed datasheet tables (`142.6185.xxxx`, ISO 8820-3 / UL 248) rather than a directly downloaded PDF.
