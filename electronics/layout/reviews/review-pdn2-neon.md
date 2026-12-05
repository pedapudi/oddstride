# pdn2 Design Review Report

**Verdict:** Not fault-free. The 12V architecture (LM5146-Q1 buck, LTC4368-2 disconnect, branch eFuses, D85 soft-start) is largely sound with 0 KiCad DRC/ERC/parity errors, but **3 faults** and **5 risks** require action before release.

## Faults

### 1. `C_BUCK_IN` exceeds ripple rating 2.0×–4.6× (PI / Efficiency / Thermal)
- **Evidence:** `electronics/pdn2/parts.csv:4,168-173` (`C_BUCK_IN`: single `LKML2502A331MF` 330µF 100V, 47mΩ ESR at `(6.95, 58.10)`, 42.7mm from `Q_BUCK_HS`; `C_BUCK_HF_1..6`: 6× `GRM32ER72A225KA35L` 2.2µF 100V X7R). Omitted from `buck_analysis.py:70-103` and `thermal.json`.
- **Why:** Ymin rates `LKML2502A331MF` at **2.14A RMS** (100kHz, 105°C). At 42V bias, 100V 1210 X7R derates ~50% (~6.6µF total, `|X_C|≈220mΩ` at 110kHz—4.7× `C_BUCK_IN` ESR; 25–50nH trace inductance resonates near harmonics 2–3). `C_BUCK_IN` absorbs **4.35A (2.0×, 0.89W)** at Orange Pi (8.6A), **6.06A (2.8×, 1.73W)** at Jetson (12.6A), **8.53A (4.0×, 3.42W)** at 18.17A, and **9.36–9.76A (4.4–4.6×, 4.1–4.5W)** at 20A—exceeding 105°C.
- **Fix:** Replace `C_BUCK_IN` with 2–3× parallel 100V hybrid-polymer caps (or add 6–8× 4.7µF 100V 1210 MLCCs) beside `Q_BUCK_HS`/`R_BUCK_CS`.

### 2. Single-port 45W USB-C overheats `U_PDN_PD_1/2` >150°C; `RT_BUCK` is blind (Thermal / Fault)
- **Evidence:** `electronics/layout/pdn2/bay_thermal.py:59-63,190` checks Orange Pi/Jetson only at 23.5W/port (105–109°C), skipping promised 45W single-port (`pdn2/DECISIONS.md:P4`). Yet `thermal.json:166-169,360-363` (3.37A / 40.4W in `U_PDN_PD_2`) hits **`T_j=164.4°C`**, **`T_PCB=125.9°C`**, while `RT_BUCK` `(44.62, 53.49)` (66mm away) reads 61–68°C (<72.1°C shed).
- **Why:** `MPQ4242B` abs max `T_j` and TSD are **150°C**; at ~24K/W to plate, 45W single-port (4.0–4.5W loss) drives `T_j` to **150–166°C** at 54–58°C plate temperatures.
- **Fix:** Expand `U_PDN_PD_1/2` thermal vias/backside contact (or cap single-port offer at 36W until bench-verified `<135°C`) and add USB-zone thermal monitoring (NTC or I²C fault polling).

### 3. Bottom-side `R_VBAT_UV_T` sits 0.40mm from buck thermal window under spreader (Manufacturability / Fault)
- **Evidence:** `pdn2.kicad_pcb` mounts 8 SMDs on `B.Cu`; `R_VBAT_UV_T` (0805, `VBAT_AUX` to 58.8/80V) at `(46.2,41.2)–(48.2,44.6)` is **0.40mm** from `"High-side drain and input copper"` `(40.2,45.0)–(53.6,53.0)` (`layout/pdn2/NOTES.md:27,34`).
- **Why:** The 60×50mm spreader overhangs `y=45.0` and `TGP 10000ULM` compresses to 0.914mm across borders (`NOTES.md:29`), risking crushing the ~0.65mm part, lifting `Q_BUCK_HS`, or shorting `VBAT_AUX` to chassis; those 8 parts also force double-sided JLCPCB Standard PCBA.
- **Fix:** Move all 8 `B.Cu` parts (`R_VBAT_UV_T`, `U_BRAKE_SHED`, 6 passives) to `F.Cu`.

## Risks

### 4. Non-Kelvin `R_BUCK_CS` and `U_OVP` `SENSE` erode 0.12A current-limit margin (PI / SI)
- **Evidence:** `R_BUCK_ILIM` pad 2 taps `BUCK_LS_SOURCE` F.Cu pour (`44.0..47.8, 57.65..68.40`, `R100=0.439mΩ`, `post.json`) upstream of `R_BUCK_CS` pad 1 `(46.14,67.00)`; `U_BUCK` `PGND` `(37.65,58.50)` sits 16.7mm from `R_BUCK_CS` pad 2 `(52.06,67.00)`. `U_OVP` pin 9 taps `Q_OVP` drain `(107.15,54.55)` instead of `R_OVP_CS` pad 1 `(111.94,54.80)` (`0.051mΩ` + `1.54mm` stub, `routing-drc.json:448`).
- **Why:** `verify.py:130-132` yields 30V min average limit (`+3.5mV`, `90µA`) of **20.12A**—only **0.12A (0.6%)** over 20A. Extra 0.15–0.20mΩ copper drops it to **18.7–19.0A**.
- **Fix:** Route Kelvin pairs from inner corners of `R_BUCK_CS` pads 1–2 (`R_BUCK_ILIM`/`U_BUCK` `PGND`) and move `U_OVP` pin 9 to `R_OVP_CS` pad 1.

### 5. 455mm² `BUCK_SW`, 19–24mm hot loop, GND slots, and stubs (SI / PI)
- **Evidence:** `L_BUCK` `(63.25,53.60)` rot `90°` puts NC pad 3 `(55.99,53.60)` by `Q_BUCK_HS/LS` and `BUCK_SW` pad 1 `(77.61,58.67)` 25.5mm away → **454.7mm²** `BUCK_SW` on `F.Cu`/`In3.Cu`/`B.Cu` (184.6mm² on `B.Cu` over chassis pad ≈10pF CM coupling, 0.39W Cu loss). `C_BUCK_HF_1..6` (`y=41.5..46.6`, 1 GND via each) sit 19–24mm from `R_BUCK_CS` GND `(52.06,67.00)`. Traces slot both GND planes: `BUCK_HO` (17.3mm) and `+12V_SUP` (47.6mm) on `In4.Cu`; `USB_SEQUENCE_OFF` (91.6mm) on `In1.Cu`. `PDN_I2C_SDA/SCL` overlap `PDN_PD1/2_SW2` on `In2.Cu`. Seven dangling stubs (`routing-drc.json:356-459`), including `BUCK_FB` (1.35mm) and `BUCK_SW` (1.70mm).
- **Why:** Large `BUCK_SW` and loop inductance worsen ringing (`LM5146` `SW` abs max `−5/100V`) and EMI; GND slots detour returns; `BUCK_FB` stub injects noise.
- **Fix:** Rotate `L_BUCK` 180° (`−90°`) to cut `BUCK_SW` >60%; move `In1/In4` tracks to `In2/In3`; add GND vias at `C_BUCK_HF` and a tight 2.2µF 100V cap across `Q_BUCK_HS`–`R_BUCK_CS`; route `PDN_I2C_*` clear of `PDN_PD*_SW*`; delete stubs.

### 6. Cold-temperature buck instability with `U_OVP` open (PI)
- **Evidence:** `C_RAW_1..4` are liquid electrolytics (`LKML2502A331MF`, 47mΩ @ 20°C), with `C_RAW_1` `(30.0,14.0)` and `C_RAW_4` `(18.5,69.5)` 48–52mm from `L_BUCK`; `buck_analysis.py:42` checks room ESR only.
- **Why:** During the 22–45ms `LTC4368-2` startup delay (or OVP open), `LM5146` drives `C_RAW_1..4` alone. Cold ESR rising 3×–5× (−10 to −25°C) cuts phase margin from 53.7° to **35.9° (3×)**, **15.2° (4×)**, and **−2.5° (5×)**—risking startup ringing into the 12.49V OV trip.
- **Fix:** Use 100V hybrid-polymer caps for `C_RAW_1..4` and move `C_RAW_1/4` beside `L_BUCK`.

### 7. Coincident saturation, unmonitored `U_OVP` latch, auto-retrying OTP, `LMV331` input (Fault)
- **Evidence:** `report-noiso.md:127-131` (112µV·s coincident 30V overload + 64.4V surge vs 101.7µV·s `SER2918H-682KL` 25°C typical budget; hiccup waits 128 cycles = 1.25ms); `netlist.csv:625,628` (`U_OVP` `RETRY=GND` latches off, `FAULT` NC); `netlist.csv:692-714` (`U_OTP` auto-retries with 5.9°C hysteresis vs `DECISIONS.md:D10`); `netlist.csv:764` (`LMV331` `VI max=VCC+`, `lmv331.txt:157`, fed by `VBAT_AUX`).
- **Why:** No hot saturation guarantee; supervisor blind to latched `U_OVP` OC; auto-retrying OTP power-cycles OS; live `VBAT_AUX` with `+5V_LINK=0V` pushes ~0.5mA into `LMV331` ESD clamp.
- **Fix:** Bench-test hot `L_BUCK` saturation; wire `U_OVP` `FAULT` to `U_USB_IOX` `P3`; swap `LMV331` → `LM2903B` (on BOM, 36V inputs); confirm D10 latching OTP scope.

### 8. Low JLCPCB stock, 52 Extended types, unverified footprints (Manufacturability)
- **Evidence:** `parts.csv` has **52 Extended types** ($156 feeder fees) and 9 THT parts. Low stock (`report-noiso.md:102-109`, `verify.log:109`): `C3911802` (**20**), `C688402` (**60**), `C43393306` (`MPQ4242B`, **100**, not in D87). Open mechanicals (`verify.log:63,168,247`, `routing-drc.json:15-355`): `XT60PW-F` slots copied from `XT60PW-M`, `MAX31790` pads unchecked, `J_LINK` 5A/pin assumed, 21 silkscreen warnings.
- **Why:** 20–100 stock risks line-stop; unverified slots/pads risk rework.
- **Fix:** Pre-buy/consign all three low-stock parts; fit-check `XT60PW-F`/`MAX31790`; clean silkscreen and consolidate Extended types.

## Improvements

### 9. Efficiency loss budget and cheap wins (Efficiency)
- **42V 12V-rail loss (incl. unmodeled `C_BUCK_IN`/`C_RAW` ESR, eFuses, PCB Cu; excl. ~4.1W USB-C PD):** Orange Pi (8.6A) **5.57W (94.9%)**; Jetson (12.6A) **8.65W (94.6%)**; 20A (240W) **17.38W (93.2%)**.
- **Why & Fix:** `R_GATE_BIAS_TOP=8.2kΩ` sets `LP2951` to 11.36V nom / 12.20V max (`verify.log:28`) from `+12V_SUP` (11.76V min), entering dropout (`I_GND` up to 12mA, `lp2950.txt:269`). Swap to Basic `6.8kΩ` (9.63V out). Fixes #1 and #5 save **1.0–3.7W**; sharing board 1's `IPT015N10N5` for `Q_OVP_FWD` saves **0.7W at 20A**.

### 10. Bench reverse-polarity marking (Fault)
- **Evidence & Fix:** Board 1's `LM5050-1` blocks reverse battery in-robot (`electronics/pdn/netlist.csv`), leaving `pdn2` unprotected standalone (`J_LINK` reversal destroys `C_BUCK_IN`, `D_RAW_CLAMP`, `Q_BUCK_HS/LS`). Add `VBAT+/GND` silkscreen at `J_LINK`.

## Checked and Found Sound
- **Soft-start (D85):** `LM5146` 8ms ramp (≤3.73A), `LTC4368-2` 47nF+22kΩ slew (≤2.15A, ~10.5µs fast-off), 148ms `C_FAN_EN` delay, `0x20` P2 USB-C pre-off.
- **UVLO/OV/brake:** Battery UVLO (24/25V; `LM2903B` `IN2−=1.89V` inside `VICR` at 80V), `U_OVP` UV/OV (10.52V / 12.49–13.38V; `OV` pin 3.09V <5V at 80V), brake-shed (42.9–46.6V).
- **Branch shorts, pack removal & `R_OVP_CS` ripple:** Auto-retry eFuses (`TPS259470A`, `TPS25970A`, `TPS259827O`+`D_LOGIC_OUT`) clear `<500ns` before `U_OVP` (`~8µs`); opposing `Q_OVP_FWD`/`Q_OVP`+`D_BUCK_VIN` block back-feed; DCM (`SYNCIN=GND`) holds light-load `R_OVP_CS` ripple `≥−0.05A` (vs `−3A` trip).
- **I²C, USB-C, DRC & POFV:** `TCA9517DR` (`EN=VCCB`, high-Z unpowered, 471/905ns ≤1µs), 4-pad Kelvin `R_PD1/2_CS`+`INA240A1`, heartbeat `2N7002DW` CC switches, L4 `USB4105` 0.200mm clearance, 171 same-net POFV vias, `10.84°C` Cu-only rise.
