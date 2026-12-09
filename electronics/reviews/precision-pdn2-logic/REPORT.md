# Precision-Resistor Review of pdn2 and Logic

`pdn2` and `logic` fit eight 0.1% resistors across five Extended types: `C6277173` (2k) and `C705756` (28k, 3×) on `pdn2`; `C861420` (46.4k), `C326725` (47k), and `C136960` (6.2k, 2×) on `logic`. `LM4040AIM3X-2.5` (`C111866`) stays.

`calc.py` evaluates every circuit over −40..+85 °C (ΔT=65K) from datasheet limits: `RT0603` 0.1% ±25ppm/K (±0.2625%) and `0603WAF`/`0805W8F` 1% ±100ppm/K (±1.65%). IC bounds are `LM5146-Q1` `V_REF` 0.792–0.808V / `I_FB` ±0.1µA (`SNVSB32B` §7.5 p.8), `LM4040A` ±19mV / ±0.76% (`SNOS633N` §5.8 p.12), and `LM2903B` `V_IO` ±4mV / `I_B` −50nA (`SLCS005AH` §5.6 p.7). Logic bounds are `RT6243B` `V_FB` 0.594–0.606V at 25 °C (`DS6243A/B-01` p.10; p.20 ~±0.5mV typ over temp, unguaranteed) and `TPS25810` `R_DS(on)` 46mΩ (`T_J≤85 °C`) or 55mΩ (`T_J≤125 °C`, `SLVSCR1C` §6.5 p.5). `pdn2/verify.py`'s added ±1% full-power load-life term (1000h at 100mW; dividers take 0.03–4.5mW) is noted where it changes a pass.

## Board 1: pdn2 (12 V Power Board)

|Part (`LCSC`, val)|Function & traced window|0.1% (−40..+85 °C)|1% (−40..+85 °C)|Verdict|
|---|---|---|---|---|
|**`R_BUCK_FB_B`** (`C6277173`, 2k)|`BUCK_RAW` 12.0V (`A_OL` 94dB, <1mV load reg). Low: ≥11.8V soft budget (`11.53V` EXT/`11.40V` logic after 0.113V disconnect+copper, P45); IC floors ≤8V. High: `V_raw`+0.105V ripple+0.516V release (`buck_loop.py`) <`ov_min`.|`11.82–12.18V`; peak `12.80V`; `+12V_SUP` ≥11.71V.|Mixed (`2k` Basic `C22975`, `28k` 0.1%): `11.67–12.34V`, peak `12.96V` (<`13.06V` `ov_min`), `+12V_SUP` ≥11.56V *(+life `13.12V` >`12.89V`)*.|**(a) Fits as is** (`C22975`, 0603 swap) with `28k` 0.1% kept and load-life omitted at 0.3mW.|
|**`R_BUCK_FB_T`** (`C705756`, 28k)|Same loop; sets Type III gain (`FB_TOP` >28k adds ambiguous crossings unless `C_BUCK_COMP_Z` swaps to 100nF Basic `C14663`: 46.9° PM, 0.510V release).|Paired above (`11.82–12.18V`, peak `12.80V`).|Both 1% (`28k/2k`): `11.52–12.50V`, peak `13.12V`. Basic `51k/3.6k` (`C23196`/`C22980`)+`100nF`: `11.64–12.64V`, peak `13.26V`, `+12V_SUP` ≥11.53V.|**(d) Keep 0.1%** on released copper; **(c) rev B** `VCC` clamp enables Basic `51k/3.6k`+`100nF`.|
|**`R_OVP_OV_B`**, **`R_STOP_GND`** (`C705756`, 28k)|`U_OV_CMP` OV (`150k/28k` vs `2.5V`×`28/33.1`, `V_CM≤2.15V` at 4.15V `PROT_5V`) & UVLO (15–30V, P28). Low: >12.80V release. High: ≤14.10V (`LM5146 VCC` 14V abs+0.10V `D_GATE_BIAS`); 96.8V welded switch hits `17.0V` (`RT6243B` rec max) at `ov_max=14.60V`.|`13.06–13.83V` (+life `12.89–14.01V`); UVLO `27.16/25.91V`.|Basic `15k/68k`+`150k/27k`: `12.85–14.02V` (fits 0.1% FB without life; saves 0 types while `R_BUCK_FB_T` keeps `C705756`). Above 1% FB (`13.26V`), `15k/82k`+`150k/27k` gives `13.27–14.46V` (`V_CM` 2.141V, UVLO `27.14/25.90V`, welded `16.80V`), pushing `VCC` to `14.36V` >14V.|**(d) Keep 0.1%** on released copper; **(c) rev B** `VCC` clamp frees `ov_max` to `14.60V`, enabling Basic `15k/82k`+`27k`.|

## Clamping LM5146 VCC Widens the pdn2 Over-Voltage Window

The 14.0V `LM5146 VCC` bound in a held regulation fault is **physical in the current circuit**. `D_GATE_BIAS` (`B5819W`, ~0.10V hot drop) feeds `BUCK_VCC` directly from `+12V_SUP`. Inside `LM5146-Q1`, `VCC` powers the low-side driver (`LO`), 7.5V LDO output stage, and bootstrap diode (`BST−SW` is also 13V recommended, 14V absolute; `SNVSB32B` §§7.1, 7.3, 8.2). Above 14V, gate-driver and bias silicon breakdown damages `U_BUCK` (`BSC070N10NS5` gates take ±20V). Current `14.01V` OV already puts `VCC` at `13.91V`, past the 13V recommended rating.

Sensing another node does not widen the window. `+12V_SUP` sits 5mΩ behind `BUCK_RAW` when closed and disconnects when open. `LM5146 PGOOD` misses an upward-drifting `R_BUCK_FB_T` because `V_FB` remains 0.800V. An RC filter rejecting the ~50µs load release degrades the 2.95µs welded-switch cutoff.

Two bias changes decouple `VCC` from `+12V_SUP`, moving the circuit ceiling to `ov_max=14.60V` (96.8V welded switch at `17.00V` `RT6243B` rec max; 20V abs):

- **Basic `VCC` clamp (new copper, rev B):** Two Basic `MMBT5551` NPNs (`C2145`, on motor core) and `1.2k`/`33k`/`12k` Basic 0603 resistors ahead of `D_GATE_BIAS`, shunt emitter on `CUT_REF` (`2.50V`, `LM4040A`). `BUCK_VCC` clamps to `10.28–12.84V` over −40..+85 °C (inside 8–13V rec, keeping 10V `R_DS(on)`), dissipating <0.10W at 15V and sinking ≤3.1mA into `LM4040A` (15mA max). All four `pdn2` 0.1% resistors then move to Basic 1% (`51k/3.6k`+`100nF` FB; `15k/82k`/`27k` OV: `13.27–14.46V`).
- **DNP `D_GATE_BIAS` (zero copper, thermal penalty):** Running on `LM5146`'s 7.5V internal LDO (`7.3–7.7V`) removes the `VCC` ceiling with no copper change. It adds `+1.76W` at 42V and `+2.50W` at 58.8V (LDO loss, 6V `R_DS(on)`, slower turn-on), consuming most of P46's 10K SK 630 margin.

## Board 2: logic (Two 5 V Bucks)

`parts.csv`'s note on `R_BUCK5_B2_FB_TOP` ("keeps the hubs under 5.25 V") is stale: both `CH334R` hubs sit on **Bank 1 (`+5V_SYS`)**. **Bank 2 (`+5V_USBC_BANK2`)** feeds only `U_USBC_PORT_2` and `U_USBC_UP_CC` (Orange Pi). USB Type-C `vSafe5V` permits `4.75–5.50V` at the receptacle (Type-C Spec §4.4.2, Table 4-3), matching `TPS25810` `IN2` (`4.5–5.5V`, `SLVSCR1C` §6.3 p.4). At 3A, `TPS25810` (46mΩ ≤85 °C, 55mΩ ≤125 °C) plus 40mΩ board/connector (`verify.py`) drops `258mV` (`285mV` hot), setting a `5.008V` (`5.035V` hot) floor before ~±15mV regulation and ripple (`DS6243A/B-01` p.18).

|Part (`LCSC`, val)|Function & traced window|0.1% (−40..+85 °C)|1% (−40..+85 °C)|Verdict|
|---|---|---|---|---|
|**`R_BUCK5_B2_FB_TOP`** (`C326725`, 47k), **`_BOT`** (`C136960`, 6.2k)|Bank 2: USB-C port 2 (3A, D29) & Orange Pi (3A budget/1.4A actual, D14). Window: `5.008–5.50V` (`4.75V` port at 3A/`86mΩ` to `vSafe5V`/`TPS25810` 5.5V).|`5.073–5.224V`; @3A: `4.815/4.788V`.|As-is: `4.951–5.354V`, @3A `4.693V` (fails). **Basic `30k/3.9k`** (`C22984`/`C23018`): **`5.015–5.424V`** (`5.000–5.439V` w/15mV); @3A `4.757V` (`4.742V` w/15mV; `4.730V` @125 °C); @1.4A Pi `4.88V` (90mΩ cable margin).|**(b) Fits retuned** (`30k`/`3.9k` Basic 0603, no copper change; relaxes soft 5.05V floor to 5.00V).|
|**`R_BUCK5_B1_FB_TOP`** (`C861420`, 46.4k), **`_BOT`** (`C136960`, 6.2k)|Bank 1: USB-C port 1 (3A, L67), two `CH334R` (`V5` rec max `5.25V`, abs `5.50V`, `CH334DS1` §§4.1–4.2), `J_ARGB` (`WS2812B-V5/V6` abs `5.30V`), 5.5V ICs, XIAO via `B5819W` (≥4.85V). Window: **`5.008–5.250V`** (0.242V).|`5.016–5.165V` (0.149V); @3A: `4.758/4.731V`.|As-is 1%: `4.895–5.293V` (0.398V; fails both ends). Mixed `46.4k` 0.1%/`6.2k` 1%: `4.956–5.229V`, @3A `4.698V`. Basic `20k/2.7k` (`C4184`/`C13167`): `4.851–5.246V` (fits without port 1; port 1 hits `4.59V`).|**(d) Keep 0.1%** on released copper (0.40V span >0.24V window); **(c) rev B**: move `U_USBC_PORT_1` to Bank 2 (9.01A <10.91A), then Basic `20k/2.7k` fits Bank 1.|

## Extended Types Removed and Copper Impact

- **Value swaps only on released 0603 lands (zero new copper):** Removes two of five Extended 0.1% types: `C6277173` on `pdn2` (16→15) and `C326725` on `logic` (20→19). Three remain (`C705756`, `C861420`, `C136960`).
- **Rev-B copper changes:** Basic `VCC` clamp on `pdn2` removes `C705756` (16→14). Moving `U_USBC_PORT_1` to Bank 2 on `logic` (or powering `CH334R` from `+3V3_CLEAN` plus a `B5819W` on `J_ARGB`) removes `C861420` and `C136960` (20→17), eliminating all five 0.1% Extended types with zero added Extended types.

## Open Questions

- **12 V fan and Unitree L2 ceilings:** Confirm chosen fans (often 13.8V) and L2 ("12V DC" only) accept `14.46V` before adopting the `pdn2` `VCC` clamp.
- **`RT6243B` `V_FB` over temperature:** Guaranteed at 25 °C only; measure drift over −40..+85 °C or fit `RTQ2822W`.
- **Orange Pi ceiling & hot `TPS25810`:** Confirm the Pi accepts `vSafe5V` to 5.44V (`COMPUTE.md`), and decide whether the 20–35mV dip below 4.75V at 3A and `T_J=92 °C` (55mΩ) is acceptable.
- **`pdn2` load-life rule:** Confirm whether ±1% full-power load-life applies to <5mW dividers in `pdn2/verify.py`.

## Citations

- TI `SNVSB32B` (Jun. 2021) *LM5146-Q1* §§7.1, 7.3, 7.5, 8.2, 8.3.3 pp.6–8, 16–18; `SNOS633N` (Aug. 2025) *LM4040-N* §5.8 p.12; `SLCS005AH` (Apr. 2025) *LM2903B* §5.6 p.7; `SLVSEI3D` (May 2026) *TPS25982* §§6.1, 6.3 p.7; `SLVSFC9C` (May 2026) *TPS25947* §§6.1, 6.3 pp.7–8.
- Richtek `DS6243A/B-01` (Jun. 2019) *RT6243A/B* pp.9–12, 18, 20; TI `SLVSCR1C` (Jul. 2017) *TPS25810* §§6.3, 6.5 pp.4–5; `SLLSES9D` (Oct. 2021) *TCAN1042-Q1* §7.4 p.8; `SBVS160C` (Jan. 2023) *TLV1117LV* §6.3 p.4; `SCLS743E` *SN74LV1T34* §6.3 p.5.
- WCH *CH334DS1* §§4.1–4.2; Worldsemi *WS2812B-V5/V6*; USB-IF *USB Type-C Spec* §4.4.2 Table 4-3; Yageo *RT0603*; UNI-ROYAL *0603WAF*.
- Repo: `electronics/pdn2/{parts.csv,netlist.csv,verify.py,buck_loop.py,buck_analysis.py,power_sequence.py,DECISIONS.md}`, `electronics/logic/{parts.csv,netlist.csv,verify.py,DECISIONS.md}`, `electronics/COMPUTE.md`, `electronics/reviews/precision-pdn2-logic/calc.py`.
