# Power Integrity, Signal Integrity, and Efficiency Review

Scope: `pdn.kicad_pcb` (core) and `breakout6.kicad_pcb` (×2) at 36V nominal (2×18V 8Ah, 288Wh), 58.8V max, 60A continuous, 100A/10s (D79); removed `U_CAN5V_SW`/`J_CAN5V_OUT` excluded (D81).

## 1. Findings ranked by consequence

| # | Board | Finding | Number | Violated rating (datasheet) | Fix | Conf. |
|---|---|---|---|---|---|---|
| 1 | `pdn` | Brake loop encloses `F_BRAKE`, zero `VBUS_MOTOR` ceramics; `Q_CHOP` avalanches, `R_BRAKE_SNUB` burns | 133.7mm loop (80–120nH); Vds,pk=111–177V@27.3A; snubber 158–781mW@45kHz (273mV ESR step >160mV hyst) | `IPT015N10N5` 100V V(BR)DSS (p.2); `0603WAF` 100mW@70°C / 82mW@85°C (p.2) | Move `F_BRAKE` to `J_BRAKE_DUMP`; add 2–4×4.7µF 100V X7R at `D_BRAKE_FREEWHEEL`/`Q_CHOP` (<20nH); ≥1W 2512 snubber; fsw<10kHz | High |
| 2 | `pdn` | `C_HS_TMR` X5R sits inside heatsink zone; hot leakage defeats overload trip | 84.2°C@60A/45°C amb (`final-main60.json`), 88–105°C@60°C amb or 100A burst; IR drops 10–100× from 454kΩ | `CL32A227MQVNNNE` 85°C max (p.1); `TPS48111-Q1` 73µA `TMR` misses 1.2–1.3V trip <25kΩ (`SLUSEE5` §6.5) | Relocate `C_HS_TMR`/`R_HS_TMR` off heatsink and main copper (<65°C), or use 125°C X7R | High |
| 3 | `pdn` | `C_VBUS_BULK_1..3` exceed ripple rating while braking; remote `C_PROT_BULK` degrades sharing and surge clamp | 13.65A rms chop: 3.12A/cap (switch on), 3.82–4.55A (off); `C_PROT_BULK` 65mm away (4.85mΩ, 75nH) lifts 242A cutoff 77.1→81.8V | `PA100V220M12X17` 2.45A rms@10–100kHz/105°C (p.2); `INA228` 85V abs max (`SBOS993` p.3–4) | Move `C_PROT_BULK` beside `Q_ID`/`R_SHUNT` on full pours; add 1–2 `C_VBUS_BULK` polymers plus #1 ceramics | High |
| 4 | `pdn` | `Q_VCHOP` SOT-223 tab lacks copper pour and overheats during braking | 0.80W@45kHz (`sim.py`); 0mm² pour on pad 2 (7.6mm² pad, 0.3mm trace), RθJA≈135–150K/W → Tj≈173–185°C over 65°C board | `PZTA42T1G` Tj,max=150°C; 83.3K/W needs 600mm² copper (onsemi p.1) | Pour ≥300mm² `VBUS_MOTOR` + thermal vias onto tab; cut chopper rate per #1 (<0.25W) | High |
| 5 | `pdn` | Current crowding in 0.3mm vias and `R_SHUNT` pads lacking in-pad vias | 7 vias >2A@60A (`PWR_GND` 2.89A / 4.82A@100A=284A/mm²; `VBUS` 2.22/3.70A); `R_SHUNT` 0 vias (99.7/166A/mm²); In1 122.5/204A/mm² | 2.0A/via limit, 20K thermal pass (`final-main60.json` `pass:false`, 39.2K w/ FETs); IPC-2152 | Add filled/capped via arrays in `R_SHUNT` pads 1 & 4; add 0.4mm vias at `(96.95,32.95)` and `(63.95,39.8–42.8)` | High |
| 6 | `breakout6` | Thermal-relief spokes on XT30 `+`, fuse clips, and `C_BRK_BULK` crowd 20–40A outlets | XT30 `+` 3×1.0mm spokes/outer layer (0.277mm²): 54A/mm²@15A, 76A/mm² (IPC-2152 65.5K)@21.1A RS04, 145A/mm²@40A; `C_BRK_BULK` `-` inner spokes only | IPC-2152 20K target; 40A ATO (D72) holds 54A up to 30min | Use solid B.Cu/inner joins on `XF_X30_*`, `J_LIMB_XT30_*`, `C_BRK_BULK` (1.5–2.0mm F.Cu relief if hand-soldered, D48) | High |
| 7 | `pdn` | `U_BUCK_5V` (`LM5017`) switching loops and narrow `SW` violate layout rules | `C_AUX_1`/`HF` 10.2/12.6mm from `VIN` (26–32mm loop); `BUCK5_SW` 21.1×0.20mm, 3 vias (85.7A/mm²@0.6A); `BUCK5_FB` 22.1mm, 0.45mm from `SW`, no GND at `(71.4,108)`; `C_B5_VCC` 5.6mm+2 vias; `C_B5_OUT` 16–18mm | `LM5017` `SNVS783` §10.1 (p.25): tight `VIN`–`RTN`, `VCC`, `BST`, compact `SW` | Place `C_AUX_HF`/`1` <3mm at pins 1–2, `C_B5_VCC` <2mm (0 vias) at pin 6, `L_BUCK5` at pin 8 on ≥1mm F.Cu `SW`, `R_B5`/`C_RAC` <4mm at pin 5 over `PWR_GND` | High |
| 8 | `pdn` | Open Kelvin sense loop; `HS_GATE_COMMON` overlaps sense, timer, and I2C | `HS_VIN_KELVIN` (In4) and `HS_SENSE_KELVIN` (In1) enclose ~110mm² beside 60–242A bus (0.2–1.0V pickup@40–100A/µs); `HS_GATE_COMMON` (130.5mm) overlaps sense (25.8mm), `HS_TMR` (3.8mm), `I2C_SCL` (28.2mm) across 0.14mm core | `TPS48111-Q1` `SLUSEE5` §9.6 tight Kelvin pair; `INA228` `SBOS993` keepaway | Route Kelvin pair side-by-side (<0.2mm gap, <5mm²) on one inner layer; move `R_INA_FILT`/`C_INA_DIFF` <3mm to `U_PDN_INA238`; clear `HS_GATE_COMMON` | High |
| 9 | `pdn` | Under D81, `J_LINK` GND sits beside `P_OUT_MINUS_2` in the 60–100A return drop | 6-layer solve (41.74mV calibrated): `J_LINK` GND shifts +37.0mV@60A (+48.4mV w/ `pdn2`, +61.7mV@100A) vs `P_BAT_MINUS`, +36–60mV vs west `INA228`/`TMP1075` (+0.8mV) | D81 star ground without shared power return; trims I2C VOL margin ~15% | Slot `PWR_GND` between `P_OUT_MINUS_2` and `J_LINK`/S-band so motor return runs west to `P_BAT_MINUS`, or tap `J_LINK` ground toward `P_BAT_MINUS` | High |
| 10 | `pdn` | `U_CHOP_REF` (`REF5050`) undersized/remote caps; 90mm `CHOP_DRV_OUT` parallels `CHOP_N` | `C_CHOP_REFIN` 100nF@7.6mm on 120.5mm `VCHOP`; `C_CHOP_REF` 0603 1µF X5R derates to 0.75–0.85µF@5V; `CHOP_DRV_OUT` (14.3V, 9ns) parallels `CHOP_N` 22.8mm on B.Cu (0.40mm gap)+In4 (0.26–0.60V vs 0.7–1.0V hyst) | `REF5050` `SBOS410` (p.20–25): 1–10µF `VIN`, 1–50µF (≤1.5Ω ESR) `VOUT`; `UCC27517` `SLUSAY3` (p.5–7) | Fit 2.2–4.7µF <2mm at `U_CHOP_REF` `VIN`/`VOUT` (+1Ω R); buffer long `CHOP_DRV_OUT` behind 10kΩ at `U_CHOP_DRV`, separate from `CHOP_N` | High |
| 11 | `pdn` | High off-state and armed-idle drain from always-on zeners, 3.4kΩ bleeders, post-D81 `LM5017` | Off: 3.54mA (124mW)@36V, 6.03mA (355mW)@58.8V (8Ah empty 55–94d; `R_LOOP`+`R_MSTR`=51–62%; `R_MID` drains lower pack 1.7%/mo). Idle: 0.85W@36V, 2.08W@58.8V (`R_BLEED`=45–49%; `LM5017` 13–21% eff.) | Battery quiescent efficiency; `LM5017` `SNVS783` IQ=1.75mA@5.2mA load (98–180mW lost for 26mW out) | Gate `R_LOOP_1/2` behind master switch; raise `R_MSTR` to 100–220kΩ (>50% off cut), `R_BLEED_1/2` to 22–33kΩ (3–5× cut); optional <25µA PFM buck | High |

**Owner tensions (settled):** D45 58V fuses < D1a 58.8V 14S; D68/D71 RS04 (21.1A/53.7A) on 15–20A XT30 and 30A clips/40A ATO; D79 2+2 FETs need an undesigned ≤1.8K/W fan heatsink and 2.0K/W tab path.

## 2. Loss budget (36V, 2×8Ah = 288Wh, 12 even outlets)

Typ `IPT015N10N5` RDS(on)=1.25mΩ×{1.05,1.20,1.45}@Tj={35,55,92}°C ([max FETs]); `LM5050-1` holds VSD≥22mV (`SNVS629F` p.13)<34A; 0.35m 8AWG links; 20A ATO+clips (4.6mΩ)+XT30 (1.7mΩ); excludes off-board MRBF/QS10-S (~2mΩ).

| Element | Idle hold (2A, 72.8W) | Walk (20A, 720.8W) | Cont. (60A, 2161W) |
|---|---:|---:|---:|
| `Q_ID_1/2` (`LM5050` ≥22mV) | 0.044W | 0.440W | 3.26W [3.92] |
| `Q_HS_1/2` (2×`IPT015N10N5`) | 0.003W | 0.300W | 3.26W [3.92] |
| `R_SHUNT` (0.20mΩ) | 0.001W | 0.080W | 0.72W |
| `pdn` copper (`final-main60.json`) | 0.005W | 0.514W | 5.11W |
| M5 posts + 2×0.35m 8AWG links | 0.008W | 0.786W | 7.07W |
| 2×`breakout6` copper (`post-even30.json`) | 0.001W | 0.076W | 0.76W |
| 12×20A fuses + clips + XT30 | 0.002W | 0.210W | 1.89W |
| Armed overhead (`R_BLEED` 0.381, `LM5017` 0.098, `VCHOP` 0.092, rest 0.278W) | 0.849W | 0.849W | 0.85W |
| **Total loss** | **0.91W (1.25%)** | **3.26W (0.45%)** | **22.92W (1.06%)** [24.23] |
| **2×8Ah runtime impact** | **−3.0min** (237/240) | **−0.11min** (23.9/24.0) | **−0.08min** (7.9/8.0) |

Off-state drain: 3.54mA (124mW)@36V (94d), 4.26mA@42V (78d), 6.03mA (355mW)@58.8V (55d). Flagged drains: `R_BLEED_1/2` (0.38–1.02W armed), `R_LOOP`+`R_MSTR` (64–220mW off), `LM5017` (98–180mW loss, 26mW load).

## 3. Adequate items

- **DC drop:** 395mV (1.10%@36V)@60A, 689mV (1.91%)@100A end-to-end (max FETs, 100°C copper).
- **Copper widths:** 15 `pdn` cuts pass (30.0 vs 28.0mm 2oz-eq; 13.3K peak); `breakout6` planes 59.6/94.5mm 2oz-eq (8.0K peak).
- **FET sharing/SOA:** <0.05mΩ delta gives 50.5/49.5% share; 1.8K/W heatsink yields Tj≈92°C@60A, 115°C after 100A/10s (<175°C).
- **`LM5017` sizing:** Type III ripple 33–37mV@`FB` (≥25mV, `SNVS783` p.17), 337ns on-time@58.8V (≥100ns), 0.69A inductor peak (≤1.35A).
- **`U_REF` (`LM4040A`):** 1.16mA cathode current (60µA–15mA, `SLOS456`), cap-free stable, within 0.6mV of S-band comparator grounds.
- **Gate damping:** 10Ω (`Q_ID`/`Q_CHOP`) and 22Ω (`Q_HS`) overdamp loops (ζ=3.6–6.2); `ID_GATE` (32.2mm), `CHOPPER_GATE` (2.47mm) are compact.
- **`INA228` filter/tap:** 10Ω+100nF (79.6kHz) gives 25nV offset (`SBOS993` §7.3.3); shared `U_HOTSWAP.VS` tap 3.05mm (4.9mΩ→3.4µV/17mA).
- **100kHz I2C (`J_LINK`):** 4.7kΩ (+100Ω `R_LINK5`) with 110–190pF gives tr=443–773ns (<1,000ns Standard mode; 400kHz unsupported, P13).
- **Low-freq decoupling:** `C_INA_VS`, `C_BATMON`, `C_TMP`, `C_IOX`, `C_ID_VS`, `C_CMP_A`, `C_CMP_MID` (3.4–8.1mm; `U_CMP_C` 12.3mm) suffice <100kHz.
