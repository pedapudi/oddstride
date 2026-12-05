# Logic Board Review

**Verdict:** Not fault-free. Power copper, hub-side USB routing, LDO, and Orin forward protection are sound, but **4 faults** and **5 risks** require fixes before fab, plus **2 improvements** (the buck thermal model overstates losses ~2–3×).

## Faults

1. **Missing BOM rows for 10 XIAO sockets violate D64.**
   *Evidence:* `logic/parts.csv:95,135,155,175,195` (`U_XIAO_SUP_5`, `U_XIAO_1..4`: `populate=0`, blank `lcsc`, notes say "Two 1x7 sockets (LCSC C54876729) hand soldered"); `DECISIONS.md:76` (D64 forbids hand soldering); `verify.log:14` skips blank-LCSC rows.
   *Why:* JLCPCB ships 70 bare holes; hand soldering violates D64 and risks misalignment against 40 factory-soldered 12.5mm pogos.
   *Fix:* Add 10 populated `PM2.54-1x7PZZ-H8.5` (`C54876729`, stock 11,493) BOM rows.

2. **Supervisor LiPo backup brown-out on Wi-Fi burst at 50–60°C.**
   *Evidence:* `parts.csv:105` (`F_LIPO` `BSMD1812-075-33V`); `netlist.csv:349-352,322` (0µF on `LIPO_UPS_VBAT_BUS`, 1µF on `XIAO_SUP_3V3_LOCAL`); `placement_notes.md:92` (0.594A at 3.1V).
   *Why:* `BSMD1812-075-33V` specifies `R_1max=0.45Ω` and derates to `I_hold=0.57A` (50°C)/`0.49A` (60°C). With a 100–300mAh cell (~0.2–0.4Ω), a 0.6A ESP32-S3 Wi-Fi TX burst (D85 Orin shutdown) drops 0.4–0.6V, pushing `SGM6029` into dropout/brown-out reset; sustained TX at 50–60°C trips `F_LIPO`.
   *Fix:* Reuse `BSMD1812-150-24V` (`C883153`, already in BOM: `I_hold=1.09A` at 50°C, −1 Extended type) for `F_LIPO`; add 22µF (`C45783`) at `POGO_SUP_VBAT`.

3. **Motor CAN short to battery (42–58.8V) burns terminators and exceeds GH3 rating.**
   *Evidence:* `parts.csv:151-152,171-172,191-192,211-216` (`R_CAN_TERM_1..4` 120Ω 0.25W 1206; `R_CAN_TERMB_1..4` 220Ω 0.1W 0603; `J_CAN_BUS_1..4` `BM03B-GHS-TBT` 50V); `DECISIONS.md:10` (D1a: 58.8V 14S).
   *Why:* `TCAN1042HGV` survives ±70V (`SLLSES9D` §7.1), but `CANH`-to-VBAT with `CANL` dominant (`I_OS(SS_DOM)=100mA` → 0.16W in 220Ω 0603) or shorted low (8–16W / 15–29W) opens both resistors; 0603 and GH3 max at 50V (<58.8V). `L51` removed bus joining yet kept legacy 77.6Ω/240Ω termination (`Γ=−21.5%/+33.3%` at 5Mbit/s CAN-FD).
   *Fix:* Drop `R_CAN_TERMB_1..4`; use matched 120Ω both ends—split `2×60.4Ω` (≥0.5W pulse-rated 1206/2512) + `4.7nF` 100V to GND; keep ≤50V or upgrade `J_CAN_BUS_1..4` for 14S.

4. **Orin back-feed on 12V short/loss; unpowered-pin back-feed on hot-plug or external Pi power.**
   *Evidence:* `parts.csv:245` (`TPS259814LRPWR`); `netlist.csv:450-476,232-237,271-273`; `sim_short.py:46`.
   *Why:* `TPS259814L` lacks reverse blocking (`SLVSGG6D` §4, `VOUT≤VIN+0.3V`); a `+12V_LOGIC` short dumps Orin bulk caps (1–10mF) backward through the 2×2mm eFuse body diode. Hot-plugging a limb XIAO onto live `+3V3_CLEAN` drives active 3.3V from `U_CAN_PHY_n` directly into unpowered STM32C5 RXD (`>VDD+0.3V`). On `J_USBC_UPSTREAM_DATA`, `TPS259470A` blocks VBUS back-feed, but externally powered Pi D+/D− still back-feeds unpowered `CH334R`.
   *Fix:* Use `TPS259813L` + blocking FET for reverse-short isolation; add 1kΩ series resistors on `CANn_MCU_RXD` (or feed `U_CAN_PHY_n` `VIO` from `XIAOn_3V3_LOCAL_OUT`); forbid hot-plugging modules and powering the Pi with the board off.

## Risks

5. **Buck layout defects: zero vias under ICs, 23.6mm `FB`, wrong-side `BOOT`, ~95mm² `SW`, 30µF Bank 1 input.**
   *Evidence:* `logic.kicad_pcb` (`U_BUCK_5V_BANK1` `(22.5,96.7)`: 0 GND vias ≤2.5mm, `BUCK5_B1_BOOT` 10.02mm on `In3.Cu`; `U_BUCK_5V_BANK2` `(20.0,79.0)`: 0 GND vias ≤3.7mm, nearest PGND vias 4.26/4.29mm, `BUCK5_B2_FB` 23.56mm/3 vias on `In3.Cu` to `R_BUCK5_B2_FB_TOP` 13.45mm away; `BUCK5_B1_SW` 99.9mm²/5 polys, `BUCK5_B2_SW` 91.2mm²/21 polys, 0.82mm from `XIAO_SUP_NRST_PAD` on `In2.Cu`, 1.15–1.96mm from `FB`/`MODE`/`SS`; Bank 2/`L_BUCK5_B2` 4.72/5.57mm from `USB_EXP1`, `placement-exceptions.md:22-23`); `parts.csv:17-19` (Bank 1: 30µF nom ≈19µF at 12V); `buck_thermal.py:85` (uniform-layer model hides missing vertical vias).
   *Why:* `TPS56C215` (`SLVSD05H` §7.4.1, §7.2.2.2.5) specifies vias right at `VIN`/`PGND` and input caps, short Kelvin `FB` away from `SW`, minimal `SW` copper, and 40µF input capacitance (Bank 1 carries 5.12A/6.68A fault under L67).
   *Fix:* Place 6–8× 0.3mm PGND vias beside pins 3–5/8–10 and `C_IN_HF` on both bucks; move `FB`/`BOOT` passives ≤4mm from pins; shrink each `SW` pour to one ~30mm² rectangle; add a 4th 10µF (`C13585`) to Bank 1 input.

6. **Fragile 12.5mm SMD-only pogo pins and tight stock.**
   *Evidence:* `logic.kicad_pcb` (`PogoPin_SMD_D2.0mm_H12.5mm`: 2.10mm flat SMD pad for Ø2.0mm pin → 0.05mm fillet, 0.28mm gap on `CANH/CANL`); `parts.csv:96-203` (`C54799669`, 40/board); live JLCPCB stock=330pcs (8 boards gross).
   *Why:* 6:1 SMD cylinders without a locating boss risk reflow tilt and pad peel under 14N spring force/shear.
   *Fix:* Use locating-pin or through-hole pogos (or shorter stack); pre-buy/consign `C54799669` if kept.

7. **USB-C connector-side 480Mbit/s skew/stubs and 70 dangling vias.**
   *Evidence:* `logic.kicad_pcb`, `bank-balance/confirmed/drc.json` (296 warnings: 70 `via_dangling`, 132 `track_dangling`, 70 `copper_sliver`, 8 `isolated_copper`). `USBC_15W_2_DP_CONN`=10.12mm (`F.Cu`+`In2.Cu`) vs `DN_CONN`=5.28mm (4.84mm skew, omitted from `usb-reference.json`); dangling through-vias sit on `USB_UP_DP/DN_CONN`, `USBC_15W_1_DP_CONN`, `USBC_15W_2_DN_CONN`, `HUB1_XO`, `BUCK5_B1_FB`, and all 8 `CAN1..4_H/L_OUT` lines; `HUB2_XI`=10.04mm vs `HUB2_XO`=3.58mm.
   *Why:* 1.6mm open via barrels add ~0.4pF stubs on 480Mbit/s USB and `CH334R`'s 12MHz crystal (16pF internal `C_L`) and couple noise into `FB`.
   *Fix:* Strip dangling vias/tracks/slivers; route `USBC_15W_2_DP_CONN` on `F.Cu` (skew ≤0.5mm); rotate `Y_USB_HUB2` 180°.

8. **Supervisor Wi-Fi antenna buried in copper and 11 parts.**
   *Evidence:* `placement-exceptions.md:25-26` (229.3mm² plane copper, 11 parts in `U_XIAO_SUP_5` 10mm keepout); `DECISIONS.md:94,97` (D82 SSH/DFU and D85 Orin shutdown depend on Wi-Fi).
   *Why:* Planes and vertical headers detune RF >10dB.
   *Fix:* Use an external U.FL antenna on XIAO ESP32-S3, or relocate `U_XIAO_SUP_5` to a copper-free edge.

9. **I²C telemetry lacks ground wire; Bank 1 sits 27mV below 5.25V nominal ceiling.**
   *Evidence:* `netlist.csv:357-361` (`J_QWIIC_SUP_PDN` pin 1 NC; return via 12.6–19.7A XT60); `parts.csv:24-25` (5.074–5.223V); `USBLC6-2SC6Y` (`V_RM=5.25V`, `V_BR≥6.0V`); `CH334R` (`V5` 5.25V nom/5.5V abs max).
   *Why:* Returning 400kHz I²C and `XIAO_SUP_3V3_LOCAL` via the 12V umbilical injects bounce and breaks return if XT60 unplugs on backup; a 3–4.56A Camera 1 load-release (+40–120mV) transiently exceeds 5.25V.
   *Fix:* Tie `J_QWIIC_SUP_PDN` pin 1 to `LOGIC_GND` via 47–100Ω; lower Bank 1 target to ~5.05V.

## Improvements & Loss Budget

10. **Buck efficiency assumption (91–93%) is overly pessimistic; DCM saves idle power.**
    *Evidence:* `report-astra.md:25-30` (130.5/135.9°C at 91%, 115.7/120.3°C at 93%); `TPS56C215` Fig. 5-16 (`SLVSD05H` p.8: 12→5V, 400kHz, FCCM, 5.9mΩ inductor) = **97.25% at 5A**, **97.12% at 6A**.
    *Why:* Adjusted for `SRP1265A-4R7M` (~9.6mΩ hot) and hot `R_DS(on)`, realistic efficiency is **~96.0–96.5%** (~1.05/1.25W vs 2.65/3.11W at 91%), dropping `T_J` ~25–35°C once vias (Risk 5) are added. Full-load loss budget (~125W delivered, ~96% overall): bucks ~2.3W, three `TPS259470A` ~1.1W, Orin eFuse+blade ~0.6W, LDO 0.39W, five XIAO Schottkys ~0.47W, copper 0.51W, bleeders 0.08W (**~5.5W total**).
    *Fix:* Strap `MODE` to DCM 400kHz (`120kΩ/51kΩ`, Table 6-3; saves ~0.35–0.5W idle); raise `R_*_BLEED` to 10kΩ (`C25804`, −75mW).

11. **JLCPCB BOM & retention polish.**
    *Evidence:* 29 Extended/Preferred types ($84 setup); `AUDIT.md:42` still cites retired `C5219029` instead of `C5219030` (`TPS259814LRPWR`, live stock 293); `C161690` stock 293; JST GH `MP` pads are floating SMD islands; `R_INT_CANFD_TERM_1/2` sit 2.6mm apart at `(54.5,32.2)/(54.5,29.6)`.
    *Fix:* Stitch JST GH `MP` pads to `LOGIC_GND`; update `AUDIT.md` for `C5219030`; move `R_INT_CANFD_TERM_1/2` to bus ends if internal CAN exceeds 1Mbit/s.

## Checked and Found Sound
- **Buck passives & loop:** `SRP1265A-4R7M` (13.5A/28A `I_sat` vs 17.9A peak), `8×22µF` (~77µF eff + ~30µF rail caps), `C_FF=220pF` (15.4kHz zero vs 17.8kHz internal zero, Tables 6-1/7-2), `100nF` SS (~10ms, <0.2A).
- **3.3V LDO:** `TLV1117LV33DCYR` stable with 22µF X5R (`SBVS160C` §8.2.2.1); 0.39–0.60W on 86.6mm² F.Cu + 9 vias to 5,872mm² `In3.Cu` (`T_J≈75°C` at 50°C).
- **Orin forward protection & re-arm:** `R_ILM=1,033Ω` (5.73–7.02A ≥65W), `3.3nF` `DVDT` (<50% SOA), `Q_ORIN_REARM` clears `EN<V_SD(F)` (0.45V), `FLT` safe at `VIN=0V` (`V_FLTB` max 6.5V), `ORIN_ILM` 7.7mm (<50pF).
- **USB-C eFuses & hub-side HS pairs:** `TPS259470A`+`TPS25810` attach gating/hub reset; all 4 hub-side pairs on `F.Cu` over solid `In1.Cu` GND (0mm unreferenced, 0 vias, 87.2Ω, skew ≤0.69mm); `X322512MSB4SI` matches `CH334R`'s 16pF internal load.
- **Backup isolation, power copper & heavy connectors:** `BSS138` USB gates, `TJA1051T/3` `VIO`/`VCC` UVLO, `SN74LVC1G17`/`SN74LV1T34` `I_off`; all 39 `power_check.py` cases pass (≤21.85mV drop, ≤19.4°C rise); through-hole XT60, USB-C, and ATO clip retention.
