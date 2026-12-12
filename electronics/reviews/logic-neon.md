# Board 2 (`Isolated_Logic_Hub_Board_v5_0_PCBA`) — Hardware Design Review

> Local datasheet copies cited below (`ds/`, `evidence/`) were not kept. Their sources, and the revisions where known, are in [DATASHEETS.md](../DATASHEETS.md).

**Verdict: DO NOT LAYOUT OR FABRICATE.** Audit found **9 CRITICAL**, **8 MAJOR**, and **4 MINOR** defects.

## Findings Table

|ID|Sev|Refs|Fault Summary|
|:---|:---|:---|:---|
|C1|CRITICAL|`L_CAN_CMC_1..4`|`DLW21SN900HQ2L` wired 90° rotated: shorts `CAN_H`–`CAN_L` & opens all 4 CAN buses|
|C2|CRITICAL|`Y_SUP_CANFD_40M`|`C3294354` is a passive crystal wired as active XO: shorts `+3V3_CLEAN`–GND, no clock|
|C3|CRITICAL|`SW_UP_SBC_5V_PWR`, `J_USBC_UPSTREAM_DATA`|0.3–0.5A switch (`C431547` THT) on 3A VBUS + `Rd` sink with forced 5V backfeed|
|C4|CRITICAL|`U_ISO1042_1..4`, `_SUP_5`, `U_SUP_CANFD_PHY`|`ISO1042DWVR` (11.5mm span) on 5.3×5.3mm SOIC-8 footprint; un-solderable|
|C5|CRITICAL|9 LCSC BOM lines|Wrong LCSC parts: 2.2µH/4.5A L, 10µF 0805 C, 619Ω term, 0.5A PTC, 50V 0402 Y-cap, headers|
|C6|CRITICAL|`POGO_*` (47×), `U_XIAO_*`|`C2826549` H=2.5mm vs ~8.5mm socket (no contact); ESP32-C6/S3 pad mismatch|
|C7|CRITICAL|`J_LIPO_UPS_BACKUP`, `U_XIAO_*`|LiPo UPS / USB power holds XIAOs in reset via `+3V3_CLEAN` pull-ups; OLED/CAN dead|
|C8|CRITICAL|`J_QWIIC_SUP_PDN` ↔ Bd1 `U_PDN_I2C_ISO`|`CA-IS3020S` Side A (`VOLA≈0.7V`) > `INA238` `VIL_max=0.4V`, breaking PDN telemetry|
|C9|CRITICAL|`U_XIAO_1..4`, `XIAO_INTERNAL_CANFD2_H/L`|4× XIAO STM32C5 closed 120Ω `JP1` + `SW_INT_CANFD_TERM` = 24–30Ω (<45Ω min)|
|M1|MAJOR|`U_CAN_ISO5V_SHARED`, `U_ISO1042_*`|Unregulated `HLK-B0505S-2WR3` (1500VDC, not 3kV) overvolts >5.5V at 3.5% idle load|
|M2|MAJOR|`SW_CAN_BRIDGE_BANK_A_*`, `D_CAN_TVS_1..4`|Star bridging + `PESD2CAN` (25–30pF) + 30Ω terminators break 5Mbps CAN-FD|
|M3|MAJOR|`SW_CAN_TERM_BANK_A`, `SW_INT_CANFD_TERM`|Single-pole switch leaves 60.4Ω+4.7nF shunting `CAN_L` to GND when OFF|
|M4|MAJOR|`U_BUCK_5V_BANK1..2`, `C_BUCK5_*`, `C_LOGIC_12V_IN`|`LM76005` `CBOOT` 100nF (needs 470nF), under-sized `COUT`/`CIN`, no `BIAS` cap|
|M5|MAJOR|`U_LDO_3V3_CLEAN`, `J_SCREW_LOGIC_*`|`TLV1117LV33` overheats at 0.8–1.0A; unfused 8A terminals; 186W > 150W brick|
|M6|MAJOR|`J_USBC_DATA_15W_1..2`, `J_SUP_RGB_BUZZER`|Grounded `SBU1/2`, always-hot VBUS, 2×3A on 5A buck; 3.3V `DO` drives 5.12V strip|
|M7|MAJOR|`U_SUP_CANFD_CTRL/2`, `U_ISO1042_1..4`|20MHz SPI > `MCP2518FD` errata (17MHz); `ISO1042` `TXD` missing pull-ups|
|M8|MAJOR|`LED_BI_*`, `R_LED_*`|`C273608` pinout conflicts with 1615 standard (`NOT VERIFIED`); 0.28–0.31mA too dim|
|m1|MINOR|`U_USB_HUB_1..2`, `U_SYNC_STAR_BUF`, `U_LDO_3V3_CLEAN`|Missing local bypass caps (`V5`/`VCC`/`VIN`); `SN74LVC1G17` pins unnumbered|
|m2|MINOR|`U_BUCK_5V_BANK1..2`|`VFB=1.006V` (not `1.008V`); max `VOUT=5.259V` > 5.25V USB spec|
|m3|MINOR|`U_USB_HUB_1..2`|`CH334R` crystal-less is "non-precision"; early silicon is STT, not MTT|
|m4|MINOR|BOM / Nets / `J_CAN_BRIDGE_OUT`|`C15849` rating diff; `C492408` qty≠refs; unused `PGOOD`; unguarded CAN pairs|

## CRITICAL Findings

**C1 — `L_CAN_CMC_1..4` Wired 90° Rotated & Wrong CMC Class.**
- *Refs/Pins/Nets:* `L_CAN_CMC_1..4` (`C97855`): `1=CANx_H_RAW`, `2=CANx_H_OUT`, `4=CANx_L_RAW`, `3=CANx_L_OUT`.
- *Claim:* Automotive CAN-FD CMCs (`architecture.md` §5.4).
- *Evidence (VERIFIED):* Murata `DLW21SN900HQ2L` datasheet (*Equivalent Circuits*): Coil 1=**pin 1–4**, Coil 2=**pin 2–3**; `DCR≤0.41Ω`, `Z_CM=90Ω@100MHz`, `VR=20VDC` (USB choke, not CAN).
- *Arithmetic:* Coil 1 shorts `CANx_H_RAW` to `CANx_L_RAW` (`≤0.41Ω`); Coil 2 shorts `CANx_H_OUT` to `CANx_L_OUT` (`≤0.41Ω`); path to `J_CAN_BRIDGE_OUT` is open (`∞Ω`). `55V` motor-bus fault is `2.75×` the `20VDC` rating.
- *Fix:* Use a `≥50–80VDC` CAN-FD CMC (e.g., TDK `ACT45B-510-2P`, 51µH) wired Coil 1 (`1–4`) on `CANx_H` and Coil 2 (`2–3`) on `CANx_L`.

**C2 — `Y_SUP_CANFD_40M` (`C3294354`) Passive Crystal Wired as Active Oscillator.**
- *Refs/Pins/Nets:* `Y_SUP_CANFD_40M` (`1_OE=+3V3_CLEAN`, `2_GND=LOGIC_GND`, `3_OUT_40MHZ=SUP_OSC_40M_RAW`, `4_VDD=+3V3_CLEAN`); `U_SUP_CANFD_CTRL/2` (`6_OSC1`).
- *Claim:* Active 40MHz CMOS oscillator (`architecture.md` §5.3).
- *Evidence (VERIFIED):* LCSC `C3294354` (`YXC XC322540MOB4SA-18`) is a **passive 40MHz 12pF SMD3225-4P crystal**: pins 1&3=crystal, **pins 2&4=metal lid (GND)**. Footprint `SG8002JC` also mismatched.
- *Arithmetic:* Pin 4 (`+3V3_CLEAN`) dead-shorts to Pin 2 (`LOGIC_GND`), driving `U_LDO_3V3_CLEAN` into `ICL≥1.1A` (`~5.6W` → thermal shutdown, `ds/tlv1117lv.txt` §6.5). Zero clock reaches either `MCP2518FD`.
- *Fix:* Replace with a 3.3V 40.000MHz active CMOS XO (e.g., `YSO110TR` 3225-4P, verifying `1=OE,2=GND,3=OUT,4=VDD`) with separate `22–33Ω` series resistors to each `OSC1`.

**C3 — `SW_UP_SBC_5V_PWR` Overcurrent, Wrong LCSC/Footprint, & USB-C `Rd`/VBUS Contention.**
- *Refs/Pins/Nets:* `SW_UP_SBC_5V_PWR` (`C431547`: `1=UP_SBC_5V_FUSED`, `2=USB_HOST_VBUS_RAW`, `3=UP_VBUS_BLEED_NODE`), `SW_INT_CANFD_TERM`, `J_USBC_UPSTREAM_DATA`, `R_UP_CC1_RD`/`R_UP_CC2_RD` (`5.1kΩ`).
- *Claim:* 15W (3.0A) single-cable SBC power+data switch (`architecture.md` §5.1).
- *Evidence (VERIFIED):* BOM names SMD `K3-1296S-E1` (`300mA/4VDC`, LCSC `C128955`) on `SW_SPDT_PCM12`, but `C431547` is **THT** `SK12D07VG3` (`500mA/50VDC`). Per USB-C spec, `5.1kΩ` `Rd` advertises Sink/UFP so any host drives 5V onto VBUS.
- *Arithmetic:* `3.0A` (`~6A` PTC trip) = **6×–10×** switch rating (fire/meltdown; `5.12V>4V` on `K3-1296S-E1`). Switch ON + host causes direct 5V-vs-5.12V contention; compliant C-to-C SBC power-in sees `Rd`-to-`Rd` (no attach).
- *Fix:* Use a `≥3A` reverse-blocking load switch/eFuse (`TPS25947`) gated by a logic switch, plus a USB-C DRP/PD controller or separate 5V SBC power cable.

**C4 — `TI ISO1042DWVR` (`C2671714`) Un-Solderable Footprint.**
- *Refs/Pins/Nets:* `U_ISO1042_1..4`, `U_ISO1042_SUP_5`, `U_SUP_CANFD_PHY`; footprint `SOIC-8_5.3x5.3mm_P1.27mm_Wide`.
- *Claim:* `ISO1042DWVR` 5kVrms transceivers (`bom.csv` L17).
- *Evidence (VERIFIED):* `ds/iso1042.txt` p.1 & §5.7 (p.7): `DWV-8` body `5.85×7.50mm`, **lead span `11.50mm`** (`>8.5mm` creepage/clearance).
- *Arithmetic:* `5.3×5.3mm` SOIC-8 pad span is `~7.8mm` vs `11.50mm` (`3.7mm` too narrow; `1.85mm` overhang/side).
- *Fix:* Change to TI `DWV-8` footprint (`SOIC-8W_7.5x5.85mm_P1.27mm`, `~10.4mm` pad span) with `≥8.5mm` moat.

**C5 — Systemic LCSC BOM Mismatches (9 Critical Errors).**
- *Claim:* "Verified JLCPCB BOM" (`architecture.md` §1, §9; `bom.csv`).
- *Evidence & Arithmetic (ALL VERIFIED on LCSC/JLCPCB):*
  1. `C408335` (`L_BUCK5_B1..2`): BOM `4.7µH 10A` (`6.6×6.4`) → actual `MWSA0402S-2R2MT` **`2.2µH 4.5A` (`4.4×4.2`)**. At `12→5.12V, 400kHz, 5A`: `ΔiL=3.34A`, `Ipk=6.67A>4.5A` (148% → saturation + wrong footprint).
  2. `C15850` (`C_LOGIC_12V_IN`, `C_BUCK5_*_OUT`, `C_USBC_15W_VBUS_*`, `C_LDO3V3_OUT`, `C_ISO5V_BULK`): BOM `47µF 35V 1210` → actual `CL21A106KAYNNNE` **`10µF 25V 0805`** (`~5–6µF` eff. at `5.12V` vs `LM76005` Eq.20 min `63.7µF` + wrong footprint).
  3. `C23218` (`R_CAN_TERM_*`, `R_INT_CANFD_TERM_*`, `R_SUP_OSC_DAMP_33R`): BOM `60.4Ω` → actual `0603WAF6190T5E` **`619Ω`**. CAN termination becomes `2×619=1,238Ω` (10× error); clock R=`619Ω`.
  4. `C70110` (`F_USBC_15W_PTC_1..2`, `F_USBC_UP_SBC_PTC`): BOM `3.0A` PTC → actual **`0.5A` hold / `1.0A` trip `15V` PTC**. Trips on 15W (3A) loads.
  5. `C106200` (`C_Y_ISO1` across `LOGIC_GND`–`CAN_ISO_GND`): BOM `2.2nF 2kV 1206` → actual `CC0402JRNPO9BN101` **`100pF 50V 0402`** (wrong footprint; destroys isolation).
  6. `C492408` (`U_XIAO_*`, `J_XIAO_*BRK*`, qty 20): BOM `1×7` female socket → actual `PZ254V-11-09P` **`1×9` MALE header**.
  7. `C492401` (`J_SBC_GPIO_5V`, `J_SUP_RGB_BUZZER`, `J_LIMB_SWD_POGO_1..4`): BOM `2×3` header → actual `PZ254V-11-02P` **`1×2` header**.
  8. `C1538` (`C_CAN_SPLIT_1..4`, `C_INT_CANFD_SPLIT`): BOM `0603` → actual `0402B472K500NT` **`0402`**.
  9. `C17520` (`R_LED_LOGIC_12V`): BOM `22kΩ` → actual `0805W8F2201T5E` **`2.2kΩ`** (`I_LED=4.55mA`, `45.5mW`, wrong part).
- *Fix:* Re-verify every LCSC part against live LCSC catalog; use safety-rated Y2 cap (`≥250VAC`, `≥8mm` creepage) or omit `C_Y_ISO1`.

**C6 — Pogo Pins (`2.5mm`) Cannot Reach Socketed XIAOs (`~8.5mm`) & ESP32-C6/S3 Mismatch.**
- *Refs/Pins/Nets:* All `47× POGO_*` (`C2826549`), `U_XIAO_1..4`, `U_XIAO_SUP_5`.
- *Claim:* 5.0mm vertical pogos mate all underside pads; `U_XIAO_SUP_5` fits `ESP32-C6` or `ESP32-S3` (`architecture.md` §5.3–5.4).
- *Evidence (VERIFIED):* LCSC `C2826549` (`BWCD-L5.0W2.0H2.5`) is `L5.0×W2.0×H2.5mm` spring finger (**H=2.5mm**, not 5.0mm). Standard `2.54mm` female socket height is `~8.5mm`. Seeed wikis show `XIAO ESP32-C6` (`BOOT=GPIO9`, `MTDO/MTDI=GPIO7/5`, no standard bottom `D+/D-` on back pinout chart) ≠ `XIAO ESP32-S3` (`BOOT=GPIO0`, `MTDO/MTDI=GPIO40/41`, `D-/D+=GPIO19/20`); exact XY coordinates `NOT VERIFIED`.
- *Arithmetic:* Air gap = `8.5−2.5=6.0mm` (even 5.0mm pogos miss by `3.5mm`) → zero contact on all 47 signals.
- *Fix:* Match low-profile sockets (`3.5–4.3mm`) to working-height vertical pogos (or castellated soldering), and lock `U_XIAO_SUP_5` to one verified XIAO drawing.

**C7 — `1S LiPo` UPS & Standalone XIAO USB Power Hold MCUs in Reset & Back-Power `+3V3_CLEAN`.**
- *Refs/Pins/Nets:* `J_LIPO_UPS_BACKUP`, `U_XIAO_SUP_5`, `U_XIAO_1..4`, `R_XIAO_SUP_NRST_PU`, `R_SUP_BOOT_PU`, `R_XIAO_NRST_PU_1..4`, `U_ISO1042_1..4`, `U_SUP_CANFD_CTRL/2`, `J_LOGIC_OLED_I2C`, `+3V3_CLEAN`.
- *Claim:* 1S LiPo keeps Supervisor, OLED UI, and telemetry alive during battery swaps (`architecture.md` §5.3).
- *Evidence (VERIFIED):* All pull-ups, OLED, `MCP2518FD`, XO, and `ISO1042` `VCC1` run from `+3V3_CLEAN` (`0V` when main power is off), while XIAOs run on `XIAO*_3V3_LOCAL`. `ds/iso1042.txt` §5.1 (p.5): `TXD/RXD` abs max = `VCC1+0.5V`. XIAO ESP32-C6 onboard `EN` pull-up `~10kΩ`; STM32 internal `NRST` pull-up `~40kΩ`.
- *Arithmetic:* With `+3V3_CLEAN=0V`: `U_XIAO_SUP_5` `EN` drops to `3.3×10k/(10k+10k)=1.65V < 2.48V` (`0.75×VDD` `VIH_min`, held in reset) and `BOOT` pulls low; `U_XIAO_1..4` (on USB) sees `NRST=3.3×10k/(40k+10k)=0.66V` (held in reset). OLED/CAN ICs have `0V`, and `3.3V` XIAO GPIOs violate `ISO1042` `0.5V` abs max and back-power `+3V3_CLEAN`.
- *Fix:* Reference each XIAO's `NRST`/`BOOT`/I2C pull-ups to its own `XIAO*_3V3_LOCAL` (or remove redundant `NRST`/`BOOT` pull-ups); power UPS OLED/telemetry from an ideal-diode OR'd UPS 3.3V rail; add `Ioff` buffers between domains.

**C8 — Inter-Board Cable 3 `CA-IS3020S` Side A Cannot Drive `TI INA238` (`VIL_max=0.4V`).**
- *Refs/Pins/Nets:* Bd2 `J_QWIIC_SUP_PDN` (`SUP_I2C_SDA/SCL`) ↔ Bd1 `J_PDN_TELEM_QWIIC` → `U_PDN_I2C_ISO` (`2_SDA1`,`3_SCL1`) → `U_PDN_INA238`.
- *Claim:* Supervisor polls Board 1 `INA238` (`0x40`) via Cable 3 (`architecture.md` §3).
- *Evidence (VERIFIED):* `ds/ina238.txt` §6.5 (L297): fixed **`VIL_max=0.4V`**. Chipanalog `CA-IS3020S` datasheet: Side A (`SDAA/SCLA`) anti-deadlock offset **`VOLA≈0.7V`** (Side B `VOLB≤0.4V`).
- *Arithmetic:* `VOLA (0.7V) > VIL_max (0.4V)` (`-0.3V` margin) → `INA238` cannot decode logic-low bits.
- *Fix:* Flip `CA-IS3020S` on Board 1 so Side B (`≤0.4V`) drives `INA238`/`TMP1075`/`PCA9536D` and Side A faces `J_PDN_TELEM_QWIIC` (verifying `EMC2305` `VIL`).

**C9 — Five `120Ω` Terminators in Parallel (`24Ω`) on `XIAO_INTERNAL_CANFD2_H/L`.**
- *Refs/Pins/Nets:* `U_XIAO_1..4` (`21/22_BOTTOM_CAN_H/L`), `U_SUP_CANFD_PHY`, `SW_INT_CANFD_TERM`, `XIAO_INTERNAL_CANFD2_H/L`.
- *Claim:* 5-node 5Mbps CAN-FD backbone terminated by `SW_INT_CANFD_TERM` (`architecture.md` §5.3–5.4).
- *Evidence (VERIFIED):* Seeed `XIAO STM32C5` wiki: onboard `TCAN3403-Q1` has default-closed `120Ω` `JP1`. `ds/iso1042.txt` §5.10 & `ds/tcan3403-q1.txt`: `RL_min=45–50Ω`.
- *Arithmetic:* `4×120Ω || 120.8Ω = 24.0Ω` (`30.0Ω` switch OFF) < `45Ω` min → collapses `V_OD<1.5V`.
- *Fix:* Cut `JP1` on all 4 `XIAO STM32C5` boards and terminate both physical ends of the linear backbone with `120Ω`.

## MAJOR Findings

**M1 — `U_CAN_ISO5V_SHARED` (`HLK-B0505S-2WR3`) Light-Load Overvoltage & `1500VDC` Isolation.**
- *Refs/Pins/Nets:* `U_CAN_ISO5V_SHARED` (`C5365300`), `U_ISO1042_1..4`, `U_ISO1042_SUP_5`, `+5V_CAN_ISO_BUS`.
- *Claim:* `3,000VDC` isolated `5V/400mA` rail (`architecture.md` §5.4).
- *Evidence (VERIFIED):* `HLK-B0505S-2WR3` datasheet: **`1500VDC`** isolation (not 3kV), unregulated, **min load 10% (40mA)**, `~12%` load reg. `ds/iso1042.txt` §5.4/5.10: `VCC2=4.5–5.5V` rec (`6.0V` abs max); `ICC2_rec=2.8/4.1mA`, `ICC2_dom=43/73.4mA` (`60Ω`).
- *Arithmetic:* Idle = `5×2.8=14mA` (`3.5%<10%`). With `+5V_SYS=5.12V` (`+2.4%`) + `~12–15%` rise, `VOUT≈5.7–5.9V > 5.5V` rec max. 5 dominant = `367mA` (`60Ω`), exceeding `400mA` if bridged `RL<60Ω`.
- *Fix:* Replace with a **regulated `≥3000VDC` `5V/≥500mA`** isolated DC-DC converter (or `120Ω` preload + `5.6V` clamp if accepting 1500VDC).

**M2 — Star Bridging (`SW_CAN_BRIDGE_BANK_A`) + `PESD2CAN` (25–30pF) Break 5Mbps CAN-FD.**
- *Refs/Pins/Nets:* `SW_CAN_BRIDGE_BANK_A_H/L`, `D_CAN_TVS_1..4`, `U_ISO1042_SUP_5`, `J_CAN_BRIDGE_OUT` ↔ Bd1 `J_LIMB_XT30_2P2_1..8`.
- *Claim:* Star bridging drives all 4 trunks at 5Mbps (`architecture.md` §5.4).
- *Evidence & Arithmetic (VERIFIED):* Nexperia `PESD2CAN,215` datasheet: `Cd=25pF` typ / `30pF` max per line (4 bridged = `120pF` on Board 2 alone). Board 1 splits each bus into 2× `XT30(2+2)` ports (8 branches). Bridging 4 trunks drops star impedance to `120/4=30Ω` (severe 5Mbps reflections; ISO 11898-2 stub limit `~0.1–0.3m`) and parallels 4 far-end `120Ω` terminators (`30Ω<45Ω` `ISO1042` min). `U_ISO1042_SUP_5` lacks TVS.
- *Fix:* Use `<3.5pF` CAN-FD TVS (`PESD2CANFD24V-UX`); restrict star bridging to `≤1Mbps` bench fallback (removing extra terminators) or bridge in firmware.

**M3 — Single-Pole Termination Switches Leave Asymmetric RC Load on `CAN_L`.**
- *Refs/Pins/Nets:* `SW_CAN_TERM_BANK_A`, `R_CAN_TERM_L_1..4`, `C_CAN_SPLIT_1..4`; `SW_INT_CANFD_TERM`, `R_INT_CANFD_TERM_L`, `C_INT_CANFD_SPLIT`.
- *Claim:* Switchable `120.8Ω` split termination (`architecture.md` §5.3–5.4).
- *Evidence & Arithmetic (VERIFIED):* Netlist opens only `CANx_H`; `60.4Ω+4.7nF` stays tied from `CANx_L` to GND (`f_c=561kHz`, `|X_C|=6.8Ω` at `5MHz`), destroying differential symmetry at 5Mbps.
- *Fix:* Use 2-pole switches disconnecting both `R_TERM_H` and `R_TERM_L`.

**M4 — `LM76005RNPR` Under-Sized `CBOOT`, `COUT`, `CIN`, & Missing `BIAS` Cap.**
- *Refs/Pins/Nets:* `U_BUCK_5V_BANK1..2`, `C_BUCK5_*_BOOT` (`100nF`), `C_BUCK5_*_OUT`, `C_LOGIC_12V_IN`, `C_BUCK5_*_VCC` (`1µF`).
- *Claim:* 10A dual-bank 5.13V synchronous bucks (`architecture.md` §5.1).
- *Evidence (VERIFIED):* `ds/lm76005.txt` p.4 & §8.2.2.4–8.2.2.10: **`470nF` `CBOOT`**, `2.2µF` rec `VCC` (`1µF` min), `1µF` on `BIAS`, per-buck `10–22µF` + electrolytic `CIN` (source `>5cm` via cable), `COUT` per Eq.20 (TI 5V/5A example: `3×47µF`).
- *Arithmetic:* `12→5.12V, 400kHz, 5A, 4.7µH`: `D=0.427`, `ΔiL=1.56A` (`r=0.312`), `Iin_RMS=2.47A`/buck (`4.95A` combined). Eq.20 (5% step) needs **`COUT_eff≥63.7µF`** (even intended `47µF 35V X5R` derates to `~30–35µF`). `CBOOT` is `4.7×` too small.
- *Fix:* Use `470nF` `CBOOT`, `2.2µF` `CVCC`, `1µF` `BIAS` cap, `≥3×47µF` `COUT`/buck, `≥2×10µF` ceramic `CIN`/buck + `≥100µF` input electrolytic.

**M5 — `U_LDO_3V3_CLEAN` Thermal Overload, Unfused 8A Terminals, & 150W Brick Over-Subscription.**
- *Refs/Pins/Nets:* `U_LDO_3V3_CLEAN`, `LED_STRIP_LOGIC_1..8`, `J_SCREW_LOGIC_*`, `J_UMBILICAL_LOGIC_XT60` ↔ Bd1 `U_ISO_12V`.
- *Claim:* 1A 3.3V LDO & 150W 12V hub with 8A terminals (`architecture.md` §5.1).
- *Evidence & Arithmetic (VERIFIED):* `ds/tlv1117lv.txt` §6.3–6.5: `IOUT≤1.0A`, `R_θJA=62.9°C/W`, `TJ_max=150°C`. Onboard 3.3V load: `8×WS2812B-2020-V6` (`288–384mA` white) + OLED (`50mA`) + `6×ISO1042` (`21mA`) + `2×MCP2518FD` (`30mA`) + XO (`15mA`) + Bd1 (`15mA`) = `420–515mA` before 4× Qwiic & 8A terminal. At `0.8A`: `Pd=1.46W`, `TJ=141.5°C` (`TA=50°C`); at `1.0A`: `Pd=1.82W`, `TJ=164.4°C` (shutdown). `+12V_LOGIC` peak: Orin `120W` + Bank1 `28W` + Bank2 `28W` + Bd1 fans `10W` = **`186W > 150W`**. All 3 screw terminals are unfused.
- *Fix:* Replace LDO with a `2–3A` buck (or move RGB LEDs to `+5V_SYS`), fuse `J_SCREW_LOGIC_*`, and budget `+12V_LOGIC≤150W`.

**M6 — USB-C Spec Violations, Bank 2 Overload, & 3.3V External WS2812B Logic Mismatch.**
- *Refs/Pins/Nets:* `J_USBC_DATA_15W_1..2`, `J_USBC_UPSTREAM_DATA`, `U_BUCK_5V_BANK2`, `J_SUP_RGB_BUZZER`, `LED_STRIP_LOGIC_8`.
- *Claim:* Dual 15W USB-C host ports & external 5V WS2812B expansion (`architecture.md` §5.1, §5.3).
- *Evidence & Arithmetic (VERIFIED):* All 3 USB-C ports ground `SBU1/SBU2` (shorts Alt-Mode/active cables); downstream ports have always-hot VBUS (violates cold-socket spec) and `2×3.0A=6.0A > 5.0A` Bank 2 limit. `LED_STRIP_LOGIC_8` (`3.30V`) outputs `VOH≤3.30V` to `+5V_SYS` WS2812B needing `VIH_min=0.7×5.12=3.58V` (`-0.28V` margin).
- *Fix:* Float `SBU1/SBU2`; add CC-gated `2.5A` VBUS switches (`TPS25810`); add `3.3→5V` buffer (`SN74AHCT1G125`) on `SUP_WS2812_EXT_CHAIN`.

**M7 — `MCP2518FD` 20MHz SPI Exceeds Errata (17MHz) & Missing `ISO1042` `TXD` Pull-Ups.**
- *Refs/Pins/Nets:* `U_SUP_CANFD_CTRL/2` (`10_SCK`); `U_ISO1042_1..4` (`2_TXD`, `CAN1..4_MCU_TXD`).
- *Claim:* 20MHz SPI (`architecture.md` §5.3); subset of XIAOs supported (§5.4).
- *Evidence & Arithmetic (VERIFIED):* Microchip `MCP2518FD` Errata (`DS80000789`): `f_SCK ≤ 0.85×(40MHz/2)=17.0MHz < 20MHz` (RAM corruption risk; also use single-byte `IOCON` writes). `ds/iso1042.txt` §7 (L1336, L1438) mandates external `TXD` pull-up to `VCC1` when MCU can float/be omitted.
- *Fix:* Cap SPI to `≤16MHz` and add `10kΩ` pull-ups from `CAN1..4_MCU_TXD` to `+3V3_CLEAN`.

**M8 — Bi-Color LED (`C273608`) Unverified Polarity Conflict & Dim Drive (0.28–0.31mA).**
- *Refs/Pins/Nets:* `LED_BI_PWR_12V_5V`, `LED_BI_CANFD_ACT`, `LED_BI_3V3_SYNC` (`C273608`), `R_LED_*`.
- *Evidence:* Netlist sets `1=RED_K,2=RED_A,3=GRN_K,4=GRN_A`; vendor 1615 summaries list `1=A/2=K` or `1&3/2&4` (official PDF `NOT VERIFIED`). Arithmetic (`VERIFIED`): `I_3V3=(3.3−2.0)/4.7k=0.28mA`, `I_5V=(5.12−2.0)/10k=0.31mA` (`~1.5%` of 20mA rated).
- *Fix:* Confirm pinout from TOGIALED PDF; resize resistors for `2–4mA` (`470Ω` on 3.3V, `1kΩ` on 5V, `3.3kΩ` on 12V).

## MINOR Findings

- **m1:** Missing local `100nF` caps on `U_USB_HUB_1..2` (`12_V5`), `U_SYNC_STAR_BUF` (`VCC`), `U_LDO_3V3_CLEAN` (`3_VIN`); `U_SYNC_STAR_BUF` lacks pin numbers (`2=A,3=GND,4=Y,5=VCC,1=NC`). *Fix:* Add caps and pin numbers.
- **m2:** `LM76005` `VFB=1.006V` (`0.987–1.017V`, `ds/lm76005.txt` §6.5), not `1.008V`; `VOUT=5.119V` typ (`4.942–5.259V` ±1% R) > 5.25V USB max. *Fix:* Target `5.05V` (`10kΩ/2.49kΩ`).
- **m3:** `CH334R` (`CH334DS1`) crystal-less mode is "non-precision"; early lots are STT, not MTT. *Fix:* Add DNP 12MHz crystal pads; verify MTT lot.
- **m4:** `C15849` is 50V X5R vs BOM 16V X7R (harmless); `C492408` qty(20)≠refs(15) breaks CPL; `LOGIC_5V_PGOOD` unused; `UART1..4_FTDI_*` legacy names go only to breakout headers; `J_CAN_BRIDGE_OUT` adjacent CAN pairs lack GND guards (crosstalk risk; verify 1:1 vs mirrored JST-GH cable crimp).

## LCSC BOM Audit (39 Lines)
- **Match (23):** `C15578`, `C1591`, `C161692`, `C165948`, `C19268037`, `C19268038`, `C23162`, `C23186`, `C25804`, `C2866241`, `C2983879`, `C318884`, `C4154405`, `C44479`, `C474920`, `C52917434`, `C54950`, `C626758`, `C75176`, `C7519`, `C7836`, `C8598`, `C97855`.
- **Part OK, Footprint/Spec Wrong (3):** `C2671714` (**C4**), `C2826549` (**C6**), `C5365300` (**M1**).
- **Wrong LCSC Part (12):** `C3294354` (**C2**), `C431547` (**C3**), `C408335`, `C15850`, `C106200`, `C23218`, `C70110`, `C492408`, `C492401`, `C1538`, `C17520` (**C5**), `C15849` (**m4**).
- **Pinout Unconfirmed (1):** `C273608` (**M8**).

## Checked and Found Correct
- `LM76005RNPR` pins 1–30+EP, floating `RT`=400kHz (§7.3.7), `tSS=50.3ms` (`100nF`), `EN=+12V_LOGIC`, `SYNC=GND`.
- `ISO1042DWVR` pin functions 1–8 & 3.3V `TCAN3403-Q1`/5V `ISO1042` interoperability (`ds/tcan3403-q1.txt` §9.3.1.4).
- `TLV1117LV33DCYR` pinout & zero-ESR ceramic stability (`≥0.5µF`, §8.2.2.1); `SN74LVC1G17DBVR` 5.5V input tolerance & `Ioff` (§5.1/5.3).
- `USBLC6-2SC6`, `CH334R` (isolated `VDD33` caps), `MCP2518FD`, and `WS2812B-2020-V6` (`1=DO,2=GND,3=DI,4=VDD`, `3.3–5.3V`) pinouts.
- `XIAO STM32C5` edge pins `D0–D10`, `J_XIAO_BRK_L/R`, `B5819W` reverse-VBUS blocking, and Board 1↔2 connector net matching (subject to **C8**).

## Cannot Be Determined From Provided Files
- PCB creepage/clearance (`≥8.5mm`), `90Ω`/`120Ω` impedance, and copper thermal pours (no schematic/layout).
- Exact XY bottom-pad coordinates for `XIAO STM32C5` and `XIAO ESP32-C6/S3`.
- Official PDFs for `C273608` (`TJ-S1615SW6TGLCRK-A5` polarity) and `C318884` (`TS-1187A` vs `TL3342` pad pitch).
- JST-GH cable crimp orientation, harness lengths, RS02 internal bus C/termination, and firmware (`MCP2518FD` TDC/SPI, Orange Pi OTG DT).
