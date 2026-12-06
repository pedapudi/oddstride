# Hybrid Test-PCB Plan for the Four Quadruped Boards

No small test PCB proves these four boards are flawless. Their worst failures depend on six-layer 2/1 oz copper, switching loops, plated-over filled vias (POFV), and chassis heat paths. At JLCPCB, bare floors and Extended feeder fees dominate small orders: two assembled sets of all four full boards cost $1,415–$1,518 before shipping (`elec/quotes.md`, `parts.csv`).

**Plan:** Run zero-PCB gates, fix open review bugs, build **one six-layer coupon (`T1`)** plus **two full `breakout6` boards** in Wave 1 ($366–$447), then order **two assembled `pdn`, `pdn2`, and `logic` boards** in Wave 2 ($1,272–$1,335). Skip a shrunk miniature and separate power-stage boards.

## 1. Unproven Hardware Risks Ranked by Consequence and Likelihood

All four boards specify six-layer `JLC06161H-7628` (2/1 oz Cu, ENIG); copper and dielectrics require fab confirmation.

|#|Board|Circuit & Refdes|Unproven Risk & Margin|Citation|
|---:|---|---|---|---|
|1|`pdn2`/`pdn`|`VBAT_AUX` damper (`J_LINK`, `C_BUCK_IN`, `R_BUCK_DAMP_1/2`, `C_BUCK_HF_1..15`)|Sized for ≤2 V/ms ramp, 0.50–2.30 µH feed; `D89`/`D91` leave `VBAT_AUX` live (late contact: 198 A/8.74 kW). Hits 118.7 °C (42 V/20 A), 146.5 °C (58.8 V); short links risk <0.50 µH.|`DECISIONS.md` D89/D91; `pdn/NOTES.md`; `pdn2/NOTES.md`|
|2|`pdn2`|240 W buck, OVP, plate (`U_BUCK`, `Q_BUCK_HS/LS`, `L_BUCK`, `R_BUCK_CS`, `C_RAW_1..4`, `U_OVP`, `Q_OVP_FWD/Q_OVP`, `RT_BUCK`)|`L_BUCK` (20 stock): 0.76 A 25 °C margin, no 115 °C curve for 112.1 µV·s fault. Short OVP: 16.94 vs 17 V (no ESR/ringing; 2.65% cap margin); −20 °C ESR unpublished; 0.22 A valley margin. Needs unbuilt 6061 plate, 10% pad, 35 K/W strap (`L_BUCK` 124.9 °C without); `RT_BUCK` 0.75 K before auto-retry OTP.|`pdn2/report-noiso.md`; `pdn2/NOTES.md`; `review-pdn2-neon.md`|
|3|`pdn`/`breakout6`|Motor bulk (`C_VBUS_BULK_1..3`, `C_BRAKE_BULK_1..10`, `L_BRAKE_FEED`, `C_BRK_BULK`, `C_OUT_1..6`)|RS02 cap, ESR, PWM phase unpublished. Precharge 5.3158/5.32 mF (4.2 µF margin at ≤333 µF/motor). `C_BRK_BULK` hits 127% ripple <110 µF/motor (gate ≥120 µF) or locked PWM; brake cans ≤86% duty.|`DECISIONS.md` D88; `pdn/report-4.md` §D88|
|4|`pdn`|Precharge & brake (`U_PCH_LIMIT`, `Q_PCH`, `R_PCH_CS`, `U_SOFT_CMP`, `R_PCH_BIAS`, `Q_CHOP`, `D_BRAKE_FREEWHEEL`, `R_BRAKE_SNUB`)|`Q_PCH` hot SOA 1.15×/1.63× short (90 °C); 47 MΩ `R_PCH_BIAS` leaves 0.74 mV margin. Brake loop: 27.1 nH, 115.1–117.2 vs 120 V (2.5 nH margin); `R_BRAKE_SNUB` lacks 10 ns pulse data.|`pdn/report-4.md` §PI/SI 3–4, §D85|
|5|Main 3|2 oz DFM, POFV, footprints (`MAX31790`, `USB4105`, `RPW0010A`, `R_SHUNT`, `Q_HS_1/2`, `POGO_*`, `XT60PW-F`, `U_BAT_MON`)|0.40 mm `MAX31790`, 0.20 mm `RPW0010A`, trimmed `USB4105` (0.200094 mm gap) on 2 oz Cu, 0.15 mm POFV rings (220 `pdn2`; 0 fiducials `pdn`/`pdn2`; missing silk `CP_D8_H9`/`MPQ4242B`/`LM5146`). Solid 66.9 mm² TOLL paste; `R_SHUNT` 0.05 mm Kelvin overlap; `U_BAT_MON` 0.20 mm 58.8 V gap; 40 12.5 mm SMD pogos (0.05 mm fillet, 14 N, 330 stock).|`review-a-neon.md`; `review-b-codex.md`; `review-logic-neon.md`|
|6|`logic`|Pi USB-C, bucks, LiPo, Orin (`J_USBC_UPSTREAM_DATA`, `U_USBC_UP_CC`, `U_USB_HUB_1/2`, `Y_USB_HUB1/2`, `U_BUCK_5V_BANK1/2`, `F_LIPO`, `F_ORIN`, `U_EFUSE_ORIN`)|Pi 3W 5 V/3 A + forced host untested; crystals lack load caps; 24 dangling vias; 87.2 Ω `Zdiff` unconfirmed. `TPS56C215` bucks: 0 PGND vias in 2.5–3.7 mm, 23.6 mm `FB`, 93–136 °C `T_J`. `F_LIPO` 0.49 A (60 °C) vs 0.594 A Wi-Fi; `F_ORIN` 6 A vs 7.02 A eFuse; no reverse blocking; U.FL RF untested.|`DECISIONS.md` D14/D17/D75; `logic/report-astra.md`|
|7|`pdn`|60/100 A thermal (`Q_ID_1/2`, `Q_HS_1/2`, `C_HS_TMR_1..4`, `H_MOUNT_4/5`, `H_HEATSINK_M3_1/4`)|TOLL: 77–80 POFV vias vs ~150 planned (2.5–3.3 vs 2.0 K/W); 1.8 K/W sink needs fan. `PWR_GND` 28.0/28.0 mm (20 K); `C_HS_TMR_1..4` 88.7 °C. `H_MOUNT_4/5` (1.9 mm), `H_HEATSINK_M3_1/4` need insulated screws.|`pdn/report-4.md`; `review-b-neon.md` S1–2/S6/B4|
|8|`pdn2`|45 W USB-C PD (`U_PDN_PD_1/2`, `RT_USB_1/2`, `U_USB_IOX`, `Q_PD1/2_CC1/2`)|45–48 W models 117–120 °C (25 °C curves); `RT_USB` 95 °C offset unmeasured; CC cap 583/600 pF; 5 ms heartbeat, 60–69 W surge (vs 52.7 W eFuse) untested.|`DECISIONS.md` D90; `pdn2/report-noiso.md`|
|9|`breakout6`|XT30, lugs, puller, leads (`J_LIMB_XT30_2P2_1..6`, `XF_X30_4_2`, `P_IN_*`, `H_BRK_2`)|15–20 A XT30 sees 21–26 A RS04/53.7 A peak (3-spoke pads, 12 AWG). `H_BRK_2` clears `P_IN_PLUS` 0.52 mm (nylon/no washer); `XF_X30_4_2` clears `R_FUSE_X30_4` 2.59 mm; leads >1.2 m near 20 kHz resonance.|`DECISIONS.md` D71/D78/D86; `breakout6/NOTES.md`|
|10|`pdn`/`logic`|D91, DFU, CAN (`U_OFF_CMP`, `C_BTN_TIME`, `U_RECOVERY`, `U_CAN_PHY_1..4`, `R_CAN_TERM_1..4`)|D91 4.1–7.9 s needs <50 nA leakage (2 MΩ/4.7 µF film); CPU reset leaves `TCA9534` P0 latched. STM32C5 CAN boot broken (PB6 vs PB13). Chokeless CAN needs 60 A PWM test; 58.8 V short burns terminators.|`POWER-SEQUENCE.md`; `pdn/report-4.md` §D91; `logic/report-astra.md`|

## 2. Hybrid Testing Beats Miniature and Subsystem-Split Strategies

Pricing (`elec/quotes.md`, `parts.csv`, excl. ~$26–$40 ship/order): bare 6L 2/1 oz ENIG (5 pcs) $98 (`breakout6`), $115 (`pdn2`), $120 (`logic`), $130 (`pdn`); POFV free on 6L; Economic $8.18+$1.53+$3.07/Ext; Standard $25.56+$8.21+$16.42+$1.53/all+$1.64/bd X-ray; THT $3.58+$0.0164/joint. Both tiers appear; 2 oz Economic eligibility is unconfirmed.

|Strategy|Proves|Fails to Prove|Est. JLC Cost|Lead & Effort|
|---|---|---|---|---|
|**(a) Full, depopulated**|Stack-up, Cu, loops for fitted parts.|Unfitted blocks; cross-heat, ground bounce.|~$1,050–$1,200 + ~$1,450 rerun.|4–6 wk; low CAD, 2× PCBA.|
|**(b) Miniature** (100×100 mm 6L)|Connectivity only.|All layout physics (60 A, brake, plate, USB, pogos).|~$620–$720 (**131 Ext/198 types**: $303–$402 feeders) + $1,518.|6–8 wk; highest CAD.|
|**(c) Subsystems** (4–6 PCBs)|Block function on 6L; 2L/4L logic only.|2L/4L loses 2 oz DFM, POFV, `Zdiff`, loops; 6L repeats bare/feeders.|6L ~$950–$1,250 + $1,518 (`pdn2` buck $342 vs $476). 2L/4L $300–$450.|5–7 wk; high CAD/harnesses.|
|**(d) Full, qty 2**|100% fidelity (board #1 stress, #2 clean).|Systemic 2 oz DFM or schematic bug ruins 4 orders & stock.|**$1,415–$1,518** (`breakout6` $144–183, `logic` $348–388, `pdn` $450–471, `pdn2` $474–476).|2–3 wk; lowest CAD, $1,500 risk.|
|**(e) Hybrid (best)**|Stage 0: RS02/Pi; `T1`: 2 oz DFM/POFV/pogos/DFU/shunt/TOLL; `breakout6`: outlets; Wave 2: power.|`LM5146`, plate, brake, 60 A Cu wait for Wave 2 #1.|Wave 1 **$366–$447** + Wave 2 **$1,272–$1,335** = **$1,638–$1,782** (~$225 vs d).|4–5 wk; low CAD (`T1` copies pads).|

## 3. Proposal: Coupon `T1`, Full `breakout6`, and Wave 2 Full Boards

|Item|Decision & Exact Refdes|Verbatim Layout & Cost (2 of 5)|Transferable Pass Criteria|Unproven Until Wave 2|
|---|---|---|---|---|
|**Coupon `T1`**|**BUILD (Wave 1); zero scarce stock.** **`logic` (44):** `U_XIAO_1` (`J_SOCKET_1_A/B`, `POGO_XIAO1_*`, slots, `D_XIAO_VBUS_1`, `C_XIAO_3V3_1`, `R_XIAO_BOOT0_PD_1`), `U_RECOVERY`, `C_RECOVERY`, `Q_REC_BOOT`, `R_REC_*`, `USB_UP` (`J_USBC_UPSTREAM_DATA`, `U_USB_ESD`, `U_USBC_UP_CC`, `U_EFUSE_SBC_HDR`, `Q_SBCUSB_EN`, `Q_USB_VBUS_SENSE`, `Q_USB_RESET`, passives), `U_USB_HUB_1`, `Y_USB_HUB1`, `C_USB_HUB1_*`. **`pdn2` (5):** `U_PDN_FAN_CTRL`, `C_EMC2302_DEC`, `J_PDN_USBC_PD_1`, `J_UMBILICAL_PDN_XT60`, `J_PDN_NOCTUA_FAN_1`. **`pdn` (5):** `R_SHUNT`, `Q_HS_1`, `R_HS_G1`, `U_BAT_MON`, `C_BATMON`. (54 parts, 31 LCSC, 16 Ext.)|**100×80 mm**, 6L 2/1 oz ENIG+POFV. **$222/$264** ($102 bare, $62–102 PCBA, $56 parts). Copy footprints, `USB4105` 0.200094 mm trim, 0.15 mm POFV rings, `TPS25810` 6-via pad, `R_SHUNT` 16×0.40 mm POFV, `Q_HS_1` 80×0.30 mm POFV + windowed stencil, 0.25/0.25 mm USB over `In1.Cu`, pogo pads/slots.|X-ray: 0 bridges (`MAX31790`/`RPW0010A`/`USB4105`), <25% TOLL void, 0 tilted pogos (50× cycles). Fit: `XT60PW-F`, fan, sockets. USB TDR 85–95 Ω. Pi 3 A (≥4.75 V) + `CH334R` HS eye + `0x22` DFU. `R_SHUNT` 0.200 mΩ ±2% (10–60 A). `Q_HS_1` ≤2.0 K/W. Coated `U_BAT_MON` ≥100 V hi-pot (<1 µA).|USB cascade, `TPS56C215`, 60 A Cu, brake, `LM5146`.|
|**Full `breakout6`**|**BUILD FULL (Wave 1); SKIP coupon.** 1-outlet 6L ~$123 vs $144 full ($21 saved, loses trunk/puller). All 44 parts (`J_LIMB_XT30_2P2_1..6`, `XF_X30_1..6_{1,2}`, `C_BRK_BULK*`, `C_OUT_1..6`, `R/LED/D_FUSE_X30_1..6`, `P_IN_*`).|**91×67 mm**, 6L 2/1 oz ENIG (0 POFV). **$144/$183** (~$110 DIY). Fix 24 silk warnings first.|25.7–30 A & 50 A/10 s: Cu ≤20 K, XT30/clip <85 K. M5 lug 10 A ≤1.6 mV post-thermal (nylon washer `H_BRK_2`). Puller clears `R_FUSE_X30_4`; LED visible. 1.0–1.5 m lead 40 A: <3 V overshoot, no 20 kHz resonance.|12-motor ripple with `pdn` brake.|
|**Other coupons**|**SKIP.** `pdn2` `POWER` ~$342 (72% of full), burns `SER2918H`/`LTC4368`. `pdn` 6L power ~$350; 2L `D91`+`TPS2490` (~$124 shipped) loses 90 °C SOA and burns `PAC05` while 0603/0805 parts rework on full `pdn`. Order **full `pdn`/`pdn2`/`logic` qty 2** (Wave 2).|Full outlines, 6L 2/1 oz ENIG+POFV. **$1,272/$1,335**. Fold Wave 1 & pre-fab fixes first.|**Wave 2 #1:** `pdn2` −20/85 °C PM ≥45°, 115 °C `L_BUCK` ≥112.1 µV·s, short <17 V, 20 A/45 W (`T_J` ≤125/135 °C); `pdn` 1.1–1.56 A precharge, <10 ms short (90 °C), brake <120 V, D91 4–8 s, 60/100 A heat; `logic` buck <5.25 V, 60 °C LiPo Wi-Fi, 5 Mbit/s CAN at 60 A.|Chassis walk & soak.|

### Order of Work

1. **Stage 0 — Zero-PCB Gates (2–3 d, ~$30):** LCR-measure RS02 at 36–58.8 V (**120–333 µF**; else redesign caps). Test Pi 3W 5 V/3 A + forced host on $5 breakout (`D14`). Check STM32C5 DFU, 1S LiPo at 0.6 A Wi-Fi (`D17`), and 12 AWG/25 A heat on XT30(2+2).
2. **Pre-Fab Fixes & Stock Lock (2–3 d):** Pre-buy scarce parts (`SER2918H` 20, `LTC4368-2` 60, `VS-MBRB20100CT` 90, `PAC05` 98, `MPQ4242B` 100, `INA228` 233, `TPS259814L` 293, `L_BRAKE_FEED` 320, `YZ02615125R-01` 330). Fix fiducials (`pdn`/`pdn2`), Pin-1/polarity silk (`pdn2`), windowed TOLL stencil (`pdn`), silk/stubs (all 4), `TPS56C215` PGND vias + `F_LIPO` 60 °C hold (`logic`), and `D89` `VBAT_AUX` step-inrush (`pdn2`).
3. **Wave 1 — `T1` + `breakout6` (2–3 wk, $366–$447 + ship):** Run Wave 1 gates; fold stack-up, stencil, footprint, and pogo fixes into Wave 2.
4. **Wave 2 — Full `pdn`/`pdn2`/`logic` Qty 2 (2–3 wk, $1,272–$1,335 + ship):** Bring up board #1 with fuses out and current-limited supply, then run thermal/fault tests. Keep board #2 clean; order extra sets (`D5`) after Wave 2 passes.

### Bench Equipment

- **Power/Loads:** 0–60 V/10 A supply; M18 10S pack (150 A MRBF); DC load (≥25 A @ 12 V, ≥60/100 A @ 42–60 V); 2.2 Ω ≥1 kW dump resistor; 100 W PD sink.
- **Instruments:** ≥200 MHz 4-ch scope, 100 V diff probe, ground spring, ≥60 A current probe; Bode/FRA injector; LCR + 60 V bias; 4-wire milliohm meter (or 10 A + 6.5-digit DMM); thermal camera, thermocouples; 1 kV hi-pot; 5 Mbit/s CAN-FD analyzer.
- **Fixtures:** Freezer (−20 °C), oven/hot-air (60–90 °C), mock 3 mm 6061 plate (`TGP 10000ULM`, 0.914 mm stops, `L_BUCK` strap), 1.8 K/W fan heatsink.

## Coordinator check (2026-12-05)

Spot checks of the risk table against the current boards. Re-verify every item in the pre-fab fix list the same way before acting on it; some come from older reviews.

| Claim | Current boards | Status |
|---|---|---|
| Hub crystals lack load capacitors | `HUB1_XI`/`HUB1_XO` connect only the hub and crystal. This is intended: `logic/parts.csv:86,90` cites the CH334 datasheet for no external load capacitors. `logic/CHANGES.md:162` keeps open that the 20 pF crystal sees about 8 pF inside the hub; that pulls it roughly +120 ppm, inside USB's ±500 ppm | Not a defect; frequency check stays a bench item |
| No fiducials on `pdn` and `pdn2` | `pdn` 0, `pdn2` 3, `logic` 0 | Real for `pdn` and `logic`; `pdn2` has them |
| `F_ORIN` 6 A vs 7.02 A eFuse | `F_ORIN` is a 10 A 58 V ATO blade (`logic/parts.csv:255`) | Stale |
| STM32 CAN boot broken (PB6 vs PB13) | Supervisor recovery is ROM USB DFU through 0x22 (L40) | Not applicable |
| `F_LIPO` 0.49 A hold at 60 °C vs 0.594 A Wi-Fi | 0.75 A hold at 25 °C (`logic/parts.csv:105`); derating not yet checked | Open |

## Pre-fab list audit

Checked 2026-12-05 against the current `tools/out/*/*.kicad_pcb`, `parts.csv`, the DECISIONS/CHANGES/NOTES files and a fresh `kicad-cli pcb drc --schematic-parity --all-track-errors --severity-all`. Geometry read with pcbnew. Fiducials were added in this pass by `layout/pdn/add_fiducials.py` (and `layout/logic/add_fiducials.py`).

| # | Claim | Class | Evidence |
|---:|---|---|---|
| 1 | Missing silk on `CP_D8_H9` | Stale | `pdn2.kicad_pcb` has "+" legends at (122.2, 17.85) and (122.2, 37.15) beside `C_PD1_OB`/`C_PD2_OB`, the only `CP_D8_H9` left (`C_ISO12_OUT_B/C/D` no longer exist). Applied by `layout/pdn2/superseded/finish_pdn2.py` |
| 2 | Missing pin-1 silk on `MPQ4242B` | Stale | Silk dots at (113.16, 19.0) and (113.16, 38.3), beside VIN pin 1 of `U_PDN_PD_1/2` (same script, VIN +1.41, -0.30 mm) |
| 3 | Missing silk on `LM5146` | Real (minor) | `U_BUCK` (`VQFN-20_RGY0020G`, 36.0, 56.5) has only `F.Courtyard` and `F.Fab` rectangles, no pin-1 mark, and no board silk within 5 mm. No review file cites this claim |
| 4 | 24 dangling vias on logic | Real | Current DRC: 24 `via_dangling` warnings, e.g. `BUCK5_B1_FB` (20.26, 95.01), `LED_LOGIC_3V3_A` (58.51, 12.59). Down from 135 (`layout/logic/NOTES.md:205`). 0 errors |
| 5 | `TPS56C215` has 0 PGND vias in 2.5-3.7 mm | Stale | `LOGIC_GND` vias within 3.7 mm of the PGND pads: 9 on bank 1, 3 on bank 2; nearest 1.72 mm and 2.37 mm. Closer sites were tried and failed copper and via-current checks (`layout/logic/NOTES.md:5`). The 93-136 C junction estimate stays a bench item |
| 6 | `F_LIPO` holds 0.49 A at 60 C vs 0.594 A Wi-Fi | Real | `logic/placement_notes.md:93` states it: 0.75 A PTC holds 0.57 A at 50 C and 0.49 A at 60 C, below the 0.594 A load; "Qualify backup ... at 60 C" is still open. `logic/parts.csv:105` lists 0.75 A at 25 C only |
| 7 | TOLL 77-80 filled vias vs about 150 | Real | Drain pad 3 of `Q_HS_1/2`, `Q_ID_1/2` holds 80 vias of 0.3 mm each (source pads 14-24). Budget is "about 150" (`pdn/placement_notes.md:22`); `layout/reviews/review-b-neon.md` B4 gives 2.5-3.3 vs 2.0 K/W. The thermal outcome needs the bench test |
| 8 | `R_SHUNT` 0.05 mm Kelvin overlap | Stale | Pads of `SHUNT_ASR5_KELVIN`: Kelvin pad 2 to power pad 1 is 0.42 mm, pad 3 to pad 4 0.42 mm; DRC has 0 clearance errors on `pdn` |
| 9 | `U_BAT_MON` 0.20 mm gap at 58.8 V | Real | Pin 8 (`VBAT_PROT`) is 0.20 mm from GND pins 7 and 9, set by the VSSOP-10 0.5 mm pitch (pads 0.3 mm). Coating or the 100 V hi-pot on `T1` is the stated check; no rule or decision accepts it |
| 10 | `H_BRK_2` 0.52 mm to `P_IN_PLUS` | Intended | Owner item with an assembly rule: nylon washer or none under the head (`layout/breakout6/NOTES.md:76`, 11.02 - 7.00 - 3.50 = 0.52 mm) |
| 11 | Breakout6 "Fix 24 silk warnings" | Real (cosmetic) | `tools/out/breakout6/checks-drc.json`: 9 `silk_over_copper`, 8 `silk_edge_clearance`, 7 `silk_overlap` = 24; 0 errors |
| 12 | `pdn2` `D89` `VBAT_AUX` step-inrush | Intended | DECISIONS.md D89: link mate with master off; the ramped, presence-gated stage is deferred to the next motor-core revision (trial routing failed with 178 DRC errors) |
| 13 | 0 fiducials on `pdn`/`logic` | Real, fixed here | Three F.Cu marks added to each board (see the DRC note below) |

Count: Real 7 (3, 4, 6, 7, 9, 11, 13), Stale 4 (1, 2, 5, 8), Intended 2 (10, 12), Unverifiable 0. Row 13 is fixed; the other Real rows are untouched.

Fiducials (mm from the north-west corner, 1.0 mm Cu, 2.0 mm mask opening, 1.25 mm no-copper rule area, top side only because all SMT parts are on top):

| Board | 1 | 2 | 3 | KiCad DRC (errors / unconnected / parity) |
|---|---|---|---|---|
| `pdn` | (16.4, 9.0) | (116.2, 4.1) | (126.0, 73.45) | before 0/0/0, after 0/0/0; 22 warnings both |
| `logic` | (27.65, 14.2) | (94.1, 9.55) | (13.3, 106.35) | before 0/0/0, after 0/0/0; 233 warnings before, 228 after (copper slivers 70 to 65) |
