# Board 1 (PDN) Independent Hardware Design Review

> Local datasheet copies cited below (`ds/`, `evidence/`) were not kept. Their sources, and the revisions where known, are in [DATASHEETS.md](../DATASHEETS.md).

Scope: `connections.csv` (146 refs, 100 nets), `bom.csv` (42 LCSC lines), `architecture.md` (v8.6), `connections-other-board.csv`.

## Findings Summary

|ID|Sev|Refs|Defect|
|:--|:--|:--|:--|
|**C-01**|CRIT|`U_HOTSWAP`,`R_UV_*`,`R_OV_*`|`LM5069` Vth is 2.50V (not 1.25V); no startup; OVLO 110.3V|
|**C-02**|CRIT|`C2836932`,`C17520`,`C15850`,`C106200`,`C268356`,`C17471`|6 wrong LCSC codes; `CL32A476KOJNNNE` is 16V|
|**C-03**|CRIT|`SW_ONBOARD_MASTER_PWR`,`J_MASTER_PWR_SCREW`,`SW_UVLO_RANGE`|External+onboard switch shorts `VBAT_RAW` to `PWR_GND`; 50V switch|
|**C-04**|CRIT|`U_PDN_FAN_CTRL`|`EMC2305` QFN-16: 11/16 pins miswired (`PWM4`/`PWM5` shorted)|
|**C-05**|CRIT|`U_PDN_I2C_ISO`,`U_PDN_INA238`|`CA-IS3020S` `V_OLA` (0.63–0.76V) > `INA238` `V_IL` (0.40V)|
|**C-06**|CRIT|`U_HOTSWAP`,`Q_HS_1..2`,`R_HS_PWR`,`C_HS_TIMER`|`P_LIM` 381–477W (not 63.8W) for 4.71ms, 1.6–2.9× over SOA|
|**C-07**|CRIT|`U_CHOP_COMP`,`Q_CHOP`,`J_BRAKE_DUMP_XT60`|Fixed 48.15V chopper locks ON at 12S/14S|
|**C-08**|CRIT|`U_BUCK_24V_PDN.9_BIAS`|`LM76005` `BIAS` (5.31V) > `V_IN+0.3V` when `VBUS_MOTOR=0V`|
|**C-09**|CRIT|`U_BUCK_12V_PWR.3_EN`,`SYS_PWR_EN`|Reverse battery hits `LMR36520` `EN` (`-0.3V` Abs Max)|
|**C-10**|CRIT|`U_IDEAL_DIODE`,`Q_ID_1..2`,`U_ISO_12V`,`U_PDN_INA238.3_ALERT`|`LM74700` OFF leaves body diodes live: 2.6–200mA drain, `ALERT` overstress|
|**C-11**|CRIT|`VBAT_RAW`,`VBAT_PROT`,`J_LIMB_*`|Zero fuses; aux rails bypass breaker; 15/30A ports on 110A trip|
|**C-12**|CRIT|`D_TVS_IN`,`U_HOTSWAP.OUT`,`VBUS_MOTOR`|`5.0SMDJ60CA` (`V_C=96.8V`) > 65–70V Abs Max; missing `D1` & clamp|
|**M-01**|MAJ|`U_BUCK_24V_PDN`,`L_BUCK24`,`C_BUCK24_*`|115.7W buck overloaded (129W); `L_BUCK24` saturates; caps low|
|**M-02**|MAJ|`J_PDN_USBC_PD_1..2`,`U_PDN_SW3526_1..2`|`PWR_GND` PD shorts Board 1–2 isolation; `SBU` grounded; 3A; no ESD|
|**M-03**|MAJ|`J_BAT_EGO_1..2`,`J_LIMB_XT30_*`,`J_LIMB_XT60_*`|`XT30`=15A, `XT60`=30A cont (2× overstated); parallel packs lack ORing|
|**M-04**|MAJ|`R_SHUNT`,`D_BRAKE_FREEWHEEL`|`CSS2H` is 2-pin; `MBR30100CT` is TO-220AB 3-pin dual (15A/leg)|
|**M-05**|MAJ|`Q_CHOP`,`U_CHOP_DRV`,`+12V_PWR`|`CSD19536KTT` (`>=6V` spec) driven at 5.31V; rail max 5.48V|
|**M-06**|MAJ|`U_IDEAL_DIODE`,`C_ID_VCAP`,`VBAT_RAW`|`C_ID_VCAP` (~75nF biased) < `10×C_iss` (185–240nF); no `C_IN`|
|**M-07**|MAJ|`U_ISO_12V`,`H_HEATSINK_M3_*`,`J_CAN_BRIDGE_IN`|B2 mounting holes on `LOGIC_GND`; brick 2250VDC; dual XT30 stubs|
|**M-08**|MAJ|`U_PDN_INA238`,`U_PDN_TEMP`,`U_PDN_IO_EXP`,`U_CHOP_COMP`,`U_PDN_I2C_ISO`,`C_BUCK12_IN`|Missing bypass caps on 5 ICs, `BIAS`, and `LMR36520` `VIN`|
|**m-01**|MIN|`R_BUCK24_FB_TOP`,`C15849`|`R_BUCK24_FB_TOP` `0805` vs `0603`; `C15849` is 50V X5R|
|**m-02**|MIN|`J_ESTOP_SCREW`,`U_HOTSWAP`|E-stop ~130µs (not <2µs); release auto-re-arms|
|**m-03**|MIN|`U_PDN_SW3526_1..2`,`U_CHOP_COMP`|`SDA`/`SCK` shorted; `R_PSET=22kΩ` off-table; `OUTA`/`OUTB` 0.65V offset|
|**m-04**|MIN|`C128482`,`C45787`,`C397841`,`U_PDN_TEMP`,`U_HOTSWAP`,`U_CHOP_DRV`|3 LCSC unverified; `TMP1075` `5_A0`/`7_A2` swapped; unnumbered pins|

## Detailed Findings

### CRITICAL

**C-01 — `LM5069` UVLO/OVLO 2× Error (No Startup; No OVP)**
`U_HOTSWAP` (`UVLO`,`OVLO`), `R_UV_TOP` (220kΩ), `R_UV_M18_BYP` (220kΩ), `R_UV_BOT` (10kΩ), `R_OV_TOP` (220kΩ), `R_OV_BOT` (5.1kΩ); `HS_UVLO_NODE`, `HS_OVLO_NODE`.
Claim: 15.00V (5S), 28.75V (10S–14S) UVLO and 55.17V OVLO (1.250V reference).
Evidence (**VERIFIED**, `ds/lm5069.txt` SNVS452G §7.5 pp.5–6, §8.3.4–5 p.12): `UVLOTH=2.50V` (2.45–2.55V), `OVLOTH=2.50V` (2.4–2.6V), `UVLOHYS=OVLOHYS=21µA` typ (12–30µA).
Math: 5S (`R_top=110kΩ`): `V_UVL=2.50×(1+110/10)=30.00V`, `V_UVH=30.00+21µA×110kΩ=32.31V` (33.90V max) — 5S cannot start. Flight (`220kΩ`): `V_UVL=57.50V`, `V_UVH=62.12V` (65.25V max) — 10S/12S/14S cannot start. OVLO: `2.50×(1+220/5.1)=110.34V` (no OVP).
Fix: Per SNVS452G Eqs.44–47: `R_UV_TOP=95.3kΩ`, `R_UV_BOT=9.09kΩ` (`28.7/30.7V`), parallel `100kΩ` in 5S (`15.9/16.9V`); `R_OV_TOP=95.3kΩ`, `R_OV_BOT=4.53kΩ` (55.1V) or `4.12kΩ` (60.3V). Clamp `HS_UVLO_NODE` at 5.1V (or isolate `ALERT#` via NFETs) to protect `INA238`.

**C-02 — Six Wrong LCSC Part Numbers & 16V Capacitor MPN**
Refs: `D_TVS_IN`, `R_BUCK12_FB_TOP`, `R_HS_PWR`, `R_SW3526_PSET_1..2`, `R_LED_12V_PWR`, `C_BUCK12_OUT`, `C_MORNSUN_OUT`, `C_SW3526_VIN/VOUT_1..2`, `C_PE_YCAP`, `C_BRAKE_SNUB`, `R_SHUNT`, `R_ID_G1..2`, `R_HS_G1..2`, `R_INA_FILT_P/N`, `R_CHOP_G`.
Claim: BOM LCSC numbers match MPNs, ratings, and footprints.
Evidence (**VERIFIED**, LCSC/JLCPCB catalog & manufacturer datasheets):
1. `C2836932` (claimed `5.0SMDJ60CA` 60V bidir) is **Leiditech `5.0SMDJ36A`** (36V unidir): shorts >=40V and reverse battery -> fire.
2. `C17520` (claimed `22kΩ`) is **`2.2kΩ`** (`0805W8F2201T5E`): sets `U_BUCK_12V_PWR` to `1.000×(1+2.2/5.1)=1.43V`, killing all primary ICs and `U_ISO_12V` CTRL.
3. `C15850` (claimed `CL32A476KOJNNNE` 47µF 35V 1210) is **Samsung `CL21A106KAYNNNE`** (`10µF 25V 0805` — wrong footprint, 4.7× less C). Named `CL32A476KOJNNNE` is also **`16V`** (`O`=16V), failing shorted on 23.14V and 20V PD.
4. `C106200` (claimed `1206B222K202CT` 2.2nF 2kV 1206) is **Yageo `CC0402JRNPO9BN101`** (`100pF 50V 0402` — wrong package, 40× under-volted).
5. `C268356` (claimed `CSS2H-3920R-L500F` 0.5mΩ shunt) is **MAZO `MPCA-0530-R47-M`** (`470nH` inductor).
6. `C17471` (claimed `10Ω`) is **`150Ω`** (`0805W8F1500T5E` — 15× high gate/snubber R).
Fix: Substitute verified LCSC codes: 10Ω 0805 (`C17414`), true 22kΩ 0805, 50V X7R 1210 MLCCs + polymer bulk, 2.2nF 2kV 1206 Y-cap, 4-terminal 0.5mΩ shunt (`CSS4J-4026R-L500F`), proper TVS (C-12).

**C-03 — Master Power Switch Dead Short & 50V Overvoltage**
`SW_ONBOARD_MASTER_PWR` (`1_ON->VBAT_RAW`,`2_COM->SYS_PWR_EN`,`3_OFF->PWR_GND`), `J_MASTER_PWR_SCREW` (`VBAT_RAW`,`SYS_PWR_EN`), `SW_UVLO_RANGE`.
Claim: Onboard or external switch safely controls `SYS_PWR_EN` up to 60V.
Evidence (**VERIFIED**, `connections.csv`; SHOU HAN `SK12D07VG3`/`C431547`: `50VDC`, `0.5A` max).
Math: Onboard OFF (`SYS_PWR_EN=PWR_GND`) + external switch ON (`VBAT_RAW->SYS_PWR_EN`) creates an unfused `0Ω` short across `18–58.8V` through a 0.5A switch. 14S (58.8V) also exceeds 50V rating.
Fix: Float `SW_ONBOARD_MASTER_PWR.3_OFF` (`R_SYS_EN_PD` already pulls low), add a 10kΩ series limiting resistor + Zener clamp from `VBAT_RAW`, and use `>=80VDC` switches.

**C-04 — `U_PDN_FAN_CTRL` (`EMC2305-1-AP-TR`) 11 of 16 Pins Miswired**
`U_PDN_FAN_CTRL` pins 4, 6, 8, 10–16; `NOCTUA_FAN1..4_*`, `EMC2305_ADDR_SEL`, `LOGIC_GND`.
Claim: 4-fan PWM controller at `0x4D` (`R_EMC2305_ADDR=10kΩ`).
Evidence (**VERIFIED**, Microchip `EMC2305` QFN-16 datasheet): `1:SMDATA, 2:SMCLK, 3:VDD, 4:ADDR_SEL, 5:PWM1, 6:TACH1, 7:PWM2, 8:TACH2, 9:PWM3, 10:TACH3, 11:CLK, 12:ALERT#, 13:PWM4, 14:TACH4, 15:PWM5, 16:TACH5, EP:GND`.
Fault: Fan1 tach sits on `Pin 4 (ADDR_SEL)`, `TACH2/3` shift to `TACH1/2`, `TACH3` (Pin 10) and `TACH4` (Pin 14) are grounded, Fan4 PWM is on `CLK` (Pin 11), Fan4 tach is on `ALERT#` (Pin 12), and `PWM4`/`PWM5`/`TACH5` (Pins 13/15/16) short together on `EMC2305_ADDR_SEL`. Also `10kΩ` sets `0x2C`, not `0x4D` (`33kΩ`).
Fix: Remap all 16 pins per datasheet; put `33kΩ` pull-up on Pin 4 (`0x4D`), separate `10kΩ` pull-up on Pin 12 (`ALERT#`), ground Pins 11/16, float Pin 15.

**C-05 — `CA-IS3020S` Side A `V_OLA` Exceeds `INA238` `V_IL` Max**
`U_PDN_I2C_ISO` (`2_SDA1`,`3_SCL1`), `U_PDN_INA238` (`4_SDA`,`5_SCL`); `PDN_PRI_I2C_SDA/SCL`.
Claim: Supervisor reads `U_PDN_INA238` (`0x40`) via `U_PDN_I2C_ISO`.
Evidence (**VERIFIED**, Chipanalog `CA-IS302x` datasheet: Side A `V_OLA=0.63–0.76V` at `0.5–3.5mA`; `ds/ina238.txt` SLYS025B §5.5 p.6: `V_IL` max=`0.40V`).
Math: `I_sink=(5.31-0.70)/4.7kΩ=0.98mA`, so `SDAA/SCLA` lows sit at `0.63–0.76V > 0.40V`; `INA238` cannot read clock/data lows.
Fix: Reverse `U_PDN_I2C_ISO` so Side B (`V_OLB<=0.4V`) faces primary slaves and Side A faces Board 2 (`XIAO` `V_IL=0.825V`, `EMC2305` `V_IL=0.8V`).

**C-06 — `LM5069` SOA Power Limit 6–7.5× Overstated; Single-FET SOA Violated**
`U_HOTSWAP` (`PWR`,`TIMER`), `R_HS_PWR` (22kΩ), `C_HS_TIMER` (100nF), `R_SHUNT` (0.5mΩ), `Q_HS_1..2` (`CSD19536KTT`).
Claim: `63.8W` (`31.9W/FET`) over `2.88ms` safely precharges all motors.
Evidence (**VERIFIED**, `ds/lm5069.txt` §7.5 pp.5–6, §9.2.1.2.3–5 Eqs.9,12,14 pp.20–21; `ds/csd19536ktt.pdf` Fig.4-6, Fig.4-10 pp.5–6).
Math: `P_LIM=R_PWR/(1.30e5×R_SNS)+(1.18mV×V_DS)/R_SNS=338.5W+2.36W/V×V_DS` -> `381–477W` (18–58.8V; `V_SNS=4.06mV<5mV` TI min at 58.8V). `t_flt=100nF×4.0V/85µA=4.71ms` (`3.13–8.16ms`). Parallel FETs do not share in linear mode (`V_GS(th)=2.1–3.2V`, `-4mV/°C`), putting ~100% in one FET vs 65°C SOA at 4.71ms (`226W`@36V to `167W`@58.8V) — **1.6–2.9× over SOA** (3.5× at 8.16ms), repeated by `LM5069MM-2` auto-retry.
Fix: Add switched precharge resistor (`5–10Ω`, 50W pulse-rated), use latched `LM5069MM-1`, and lower hot-short `P_LIM<=130W` (or dual channels).

**C-07 — Brake Chopper Locks Permanently ON at 12S and 14S**
`U_CHOP_COMP` (`TPS3701DDCR`), `R_CHOP_*`, `Q_CHOP`, `J_BRAKE_DUMP_XT60`.
Claim: Supports 10S and 12S–14S (50.4–58.8V) with 47.50V chopper.
Evidence (**VERIFIED**, `ds/tps3701.txt` SBVS240C §6.5 p.5): `V_IT+(INA)=405.5mV` (400–413mV), `V_IT-(INA)=400.0mV`.
Math: `1/ratio=118.745` -> `OUTA` turns `Q_CHOP` ON at `48.15V` (47.50–49.04V), OFF at `47.50V`. Any 12S (50.4V) or 14S (58.8V) pack holds `Q_CHOP` at 100% duty (`1.73kW` into 2Ω at 58.8V -> melts XT60/resistor).
Fix: Make chopper threshold switch-selectable by cell count (or restrict board to <=10S, as 14S leaves <1.2V under RobStride 60V max).

**C-08 — `LM76005` `BIAS` Violates Abs Max When Disarmed / E-Stopped**
`U_BUCK_24V_PDN` (`9_BIAS->+12V_PWR`,`20_22_PVIN->VBUS_MOTOR`).
Claim: `+12V_PWR` (5.31V) safely biases `LM76005`.
Evidence (**VERIFIED**, `ds/lm76005.txt` SNVSBK5A §6.1 p.5): `BIAS` Abs Max=`min(V_IN+0.3V, 30V)`.
Math: When `VBUS_MOTOR=0V` (disarmed, E-stop, UVLO) with Master Power ON, `BIAS=5.31V > 0.3V` (+5.01V violation).
Fix: Tie `Pin 9 (BIAS)` to `PWR_GND`, or feed `PVIN` from fused `VBAT_PROT`.

**C-09 — Reverse Battery Destroys `LMR36520` via `EN`; Startup Violates `EN<=VIN+0.3V`**
`U_BUCK_12V_PWR` (`2_VIN->VBAT_PROT`,`3_EN->SYS_PWR_EN`).
Claim: Stage 1 ideal diode gives full reverse-polarity protection.
Evidence (**VERIFIED**, `ds/lmr36520.txt` SNVSBF0C §6.1, §6.3 Note 2 p.5): `EN` Abs Max `-0.3..70.3V`; Rec `V_EN<=V_IN+0.3V`.
Math: Reverse battery (`-18..-58.8V`) with Master Power ON hits `Pin 3 (EN)` directly via `SYS_PWR_EN`, destroying `U_BUCK_12V_PWR`. Normal turn-on puts `V_EN=VBAT_RAW > V_IN+0.7V` during `LM74700` startup (`75–110µs`).
Fix: Drive `U_BUCK_12V_PWR.3_EN` from `VBAT_PROT`, or add series blocking diode + 100kΩ + 5.1V Zener at `EN`.

**C-10 — `LM74700` Shutdown Leaves `VBAT_PROT` Live (Body-Diode Hazard, `2.6–200mA` Drain, `INA238` Overstress)**
`U_IDEAL_DIODE` (`3_EN`), `Q_ID_1..2`, `VBAT_PROT`, `U_ISO_12V.2_CTRL`, `U_HOTSWAP`, `U_PDN_INA238.3_ALERT`.
Claim: `SYS_PWR_EN=0V` cuts standby drain to `<5µA` and shuts down `U_ISO_12V`.
Evidence (**VERIFIED**, `ds/lm74700-q1.txt` §9.4.1 p.15: body diode conducts forward when EN=0; `ds/lm5069.txt` §7.5: `I_IN-DIS=480–650µA`; Mornsun `URF4812QB-150WR3`: `CTRL` open=ON, `0–1.2V`=OFF, shutdown `2–10mA`, no-load ON `100–200mA`; `ds/ina238.txt` §5.1: `V_ALERT<=V_S+0.3V`).
Math: With `SYS_PWR_EN=0V`, `VBAT_PROT=VBAT_RAW-0.65V` stays live: (1) armed motors run via `Q_ID` body diodes (`0.9V×50A=45W`); (2) disarmed drain=`77–258µA(OV)+480–650µA(LM5069)+5.3µA(LMR36520)+2–10mA(Mornsun)=2.56–10.9mA` (or `100–200mA` if Mornsun's internal `CTRL` pull-up holds `ISO_CTRL_6V>1.2V` through `10kΩ`, back-feeding `+12V_PWR`); (3) while `+12V_PWR=0V`, armed `HS_UVLO_NODE` (2.5–4.9V) exceeds `INA238 ALERT` Abs Max (`0.3V`).
Fix: Use a back-to-back disconnect controller (`LM74800-Q1` + second FET) or mechanical disconnect, plus an open-drain NFET pulling `U_ISO_12V.2_CTRL` low.

**C-11 — Zero Fuses Anywhere on Board 1**
`VBAT_RAW`, `VBAT_PROT`, `VBUS_MOTOR`, `J_LIMB_*`, `J_BRAKE_DUMP_XT60`.
Claim: `110A` hot-swap protects the PDN.
Evidence (**VERIFIED**, `bom.csv`: 0 fuses).
Math: `U_ISO_12V`, `U_BUCK_12V_PWR`, `C_MORNSUN_IN`, `C_ID_OUT`, `C_BUCK12_IN`, and `D_TVS_IN` connect upstream of `U_HOTSWAP` directly to unfused battery (`>1kA` fault current). Downstream `15A` `XT30(2+2)` and `30A` `XT60` trunks share one `110A`/`210A` breaker; a `50A` short ignites `18AWG` limb wire without tripping.
Fix: Add `100–125A` main input fuse, `15A` aux fuse for `U_ISO_12V`/`U_BUCK_12V_PWR`, per-trunk fuses (`20A` per XT30 pair, `40A` per XT60), and `30A` brake fuse.

**C-12 — Input TVS Exceeds IC Abs Max; Missing `VBUS_MOTOR` `D1` and OVP Clamp**
`D_TVS_IN`, `U_IDEAL_DIODE`, `U_BUCK_12V_PWR`, `U_HOTSWAP.OUT`, `U_BUCK_24V_PDN.20_22_PVIN`, `VBUS_MOTOR`.
Claim: `5.0SMDJ60CA` protects input; `LM5069` protects motor bus.
Evidence (**VERIFIED**, Littelfuse `5.0SMDJ60CA`: `V_BR=66.7–73.7V`, `V_C=96.8V@51.7A`; `LM74700`/`LM76005` Abs Max `65V`; `LMR36520` `70V`; `ds/lm5069.txt` §7.1 & Table 2: `OUT` Abs Max `-0.3V` DC/`-1.0V` 1ms, mandates `D1` `MBR3100`).
Math: (1) Disconnect transients clamp at `75–96.8V`, destroying 65–70V ICs. (2) Interrupting 100A drives `VBUS_MOTOR` negative; only two series diodes (`Q_CHOP` body + `D_BRAKE_FREEWHEEL` ~1.6–2.0V) clamp it, violating `LM5069 OUT` (`-1.0V`) and `LM76005 PVIN` (`-0.3V`). (3) `LM74700` blocks reverse regen in `<0.75µs`; unplugging `J_BRAKE_DUMP_XT60` traps regen with no `VBUS_MOTOR` TVS, destroying 60V motors and `LM76005`.
Fix: Use `5.0SMDJ48CA` for 10S (or `>=100V` upstream ICs for 14S); add `>=3A 100V` Schottky `D1` (`PWR_GND->VBUS_MOTOR`), `VBUS_MOTOR` TVS, and brake-resistor interlock.

### MAJOR

**M-01 — `LM76005` Power Overload, Inductor Saturation & Undersized Caps**
`U_BUCK_24V_PDN`, `L_BUCK24` (`MWSA1004S-220MT`), `C_BUCK24_BST/VCC/IN/SS`.
Claim: Dual 60–65W PD simultaneously; `13.5ms` soft-start.
Evidence (**VERIFIED**, `ds/lm76005.txt` §5, §6.5, §8.2.2.4–11 pp.4–27; Sunlord `MWSA1004S-220MT`: `I_sat=4.4A` min/`5.5A` typ, `I_rms=4.2A` min/`5.0A` typ).
Math: `P_max=23.14V×5.0A=115.7W`; 2×60W PD @ 93% needs `129W` (`5.58A>5.0A`, `I_LS_LIMIT=4.5A` min). At 58.8V->23.14V (400kHz, 22µH), `ΔI_L=1.59A`, `I_pk@5A=5.80A` > `I_sat,min` (4.4A), `I_sat,typ` (5.5A), and `I_HS_LIMIT` (6.8–7.8A). `C_BOOT=100nF` (req 470nF), `C_VCC=1µF` (Table 5-1: 2.2µF), `C_IN=2.2µF` (<1µF biased vs 10–22µF+47nF). `t_SS=100nF×1.006V/2µA=50.3ms` (not 13.5ms). At 18V, dropout (`<=17.1V`, no 20V PD).
Fix: Cap combined PD `<=90W` (45W/port) or use 10A buck; upgrade `L_BUCK24` (`I_sat>=9A`, `I_rms>=6A`), `C_BOOT=470nF`, `C_VCC=2.2µF`, `C_IN=2×4.7µF 100V+47nF`, `C_SS=27nF`.

**M-02 — Non-Isolated USB-C PD Defeats Isolation; `SBU` Grounded; 3A Port; No ESD**
`J_PDN_USBC_PD_1..2` (`TYPE-C-31-M-12`,`C165948`), `U_PDN_SW3526_1..2`; `PWR_GND`.
Evidence (**VERIFIED**, `connections.csv`; HRO `TYPE-C-31-M-12`: `3A` VBUS=60W max, not 65W).
Fault: Any laptop/sensor plugged into Board 1 PD (`PWR_GND`) and Board 2 USB (`LOGIC_GND`) shorts the isolation barrier. `SBU1/2` grounded shorts active-cable/Alt-Mode lines. No ESD diodes on `VBUS/CC/D+/D-`.
Fix: Restrict PD ports to isolated loads (or isolate supply), float `SBU1/2`, add USB-C ESD arrays, cap at `<=45W`/port.

**M-03 — Connector Ratings Overstated 2×; Unprotected Parallel Battery Ports**
`J_BAT_EGO_1..2`, `J_LIMB_XT60_1..4`, `J_BRAKE_DUMP_XT60`, `J_LIMB_XT30_2P2_1..8`.
Evidence (**VERIFIED**, Amass datasheets): `XT30(2+2)`=`15A` cont/`30A` burst; `XT60PB`=`30A` cont/`60A` burst (1 min).
Fault: Continuous loads >15A/30A overheat contacts; hard-paralleled `J_BAT_EGO_1..2` lack ORing/fuses, causing cross-charging between mismatched packs.
Fix: Enforce 15A/30A continuous limits (use `J_BAT_QS8` for >30A); remove second parallel XT60 or add ORing + fuses.

**M-04 — MPN-to-Footprint Mismatches on `R_SHUNT` and `D_BRAKE_FREEWHEEL`**
`R_SHUNT` (`R_3920_Kelvin_4Terminal`), `D_BRAKE_FREEWHEEL` (`TO-263-2`).
Evidence (**VERIFIED**, Bourns `CSS2H-3920R-L500F`: 2-terminal; Yangjie `MBR30100CT`: 3-pin TO-220AB dual common-cathode, 15A/leg; SMD is `MBRB30100CT`).
Fix: Use `CSS4J-4026R-L500F` (4-pin) or 2-pad pseudo-Kelvin footprint; use `MBRB30100CT` on `TO-263-3` with both anodes tied to `BRAKE_DRAIN`.

**M-05 — `Q_CHOP` Under-Driven at 5.31V; `+12V_PWR` Leaves 18mV Margin**
`Q_CHOP`, `U_CHOP_DRV`, `U_BUCK_12V_PWR`, `+12V_PWR`.
Evidence (**VERIFIED**, `ds/csd19536ktt.txt` §4.1: `R_DS(on)` rated at 6V/10V, `V_GS(th)=2.1–3.2V`; `ds/lmr36520.txt` §6.5: `V_FB=0.985–1.015V`; primary ICs max 5.50V).
Math: Max `+12V_PWR=1.015×(1+22.22/5.049)=5.482V` (18mV margin before PFM ripple); min `V_GS≈5.05V`, on the `R_DS(on)` cliff at `V_GS(th)=3.2V`.
Fix: Run `U_BUCK_12V_PWR` at 10–12V for `UCC27517` + add a 5.0V/3.3V LDO for primary ICs, or use a 4.5V-rated FET at 5.00V.

**M-06 — `LM74700-Q1` `C_ID_VCAP` Undersized & `VBAT_RAW` `C_IN` Missing**
`U_IDEAL_DIODE`, `C_ID_VCAP` (100nF), `Q_ID_1..2`, `VBAT_RAW`.
Evidence (**VERIFIED**, `ds/lm74700-q1.txt` §10.1.1.2.3 p.17: `C_VCAP>=10×C_iss`, `C_IN>=22nF`; `CSD19536KTT` `C_iss=9.25–12nF`/FET).
Math: `10×2×C_iss=185–240nF` vs ~75nF biased `C_ID_VCAP` (2.5–3.2× low); `C_IN=0nF`.
Fix: Change `C_ID_VCAP` to `470nF 25V` X7R and add `100nF 100V` X7R on `VBAT_RAW`.

**M-07 — Inter-Board Grounding, 2250V Brick Rating & 5Mbps CAN-FD Stubs**
`U_ISO_12V`, `H_HEATSINK_M3_*`, Board 2 `H_LOGIC_HS_M3_1..2`, `J_CAN_BRIDGE_IN`, `J_LIMB_XT30_2P2_1..8`.
Evidence (**VERIFIED**, Mornsun datasheet: `2,250VDC` isolation, not 3,000V; `connections-other-board.csv`: `H_LOGIC_HS_M3_1..2->LOGIC_GND`; `connections.csv`: `CAN1..4` each Y-split to two XT30 ports).
Fault: Conductive frame ties `LOGIC_GND` to chassis (only `C_PE_YCAP`, or 0Ω via motor housing, across barrier). Dual XT30 stubs exceed 5Mbps CAN-FD limits (`<0.1–0.3m`). Identical vertical `J_CAN_BRIDGE_IN/OUT` short `CAN1_H` to `PWR_GND` with reverse-pinned cables.
Fix: Isolate Board 2 mounting holes, daisy-chain 5Mbps CAN-FD, add Board 1 CAN ESD diodes, key straight 1:1 cables.

**M-08 — Missing Local Bypass Caps & Undersized `LMR36520` `C_IN`**
`U_PDN_INA238`, `U_PDN_TEMP`, `U_PDN_IO_EXP`, `U_CHOP_COMP`, `U_PDN_I2C_ISO.1_VDD1`, `U_BUCK_24V_PDN.9_BIAS`, `C_BUCK12_IN`.
Evidence (**VERIFIED**, `ds/tmp1075.txt` §8: `0.01µF`; `CA-IS3020S`: `0.1µF` on `VDDA`; `ds/tps3701.txt` §5: `0.1µF`; `ds/lmr36520.txt` §8.2.1.2.5: `>=4.7µF+220nF` vs `2.2µF` installed).
Fix: Add `100nF` local bypass at every `+12V_PWR` IC and `2×4.7µF 100V+220nF` on `C_BUCK12_IN`.

### MINOR

- **m-01**: `R_BUCK24_FB_TOP` is `R_0805` in `connections.csv` vs `R_0603` in `bom.csv` (`C22961`=0603). `C15849` (**VERIFIED**) is `CL10A105KB8NNNC` (50V X5R), not `CL10B105KO8NNNC` (16V X7R). Fix: align to 0603 and update comment.
- **m-02**: E-stop turn-off is `11µs+236nC/2mA≈130µs` (**VERIFIED**, `ds/lm5069.txt` §7.5), not `<2µs`; releasing `J_ESTOP_SCREW` auto-re-arms motors. Fix: add manual re-arm latch.
- **m-03**: `U_PDN_SW3526_1..2` shorts `8_SDA` to `9_SCK` (leave separate NC), uses off-table `R_PSET=22kΩ` (`16kΩ=45W`, `24kΩ=60W`, `33kΩ=65W`, **VERIFIED**), and omits `Pin 23 (GATE)` VBUS FET (allowed for direct buck, no hardware cold-socket cutoff on fault). `U_CHOP_COMP` `OUTA` (48.15V) and `OUTB` (47.50V) differ by 0.65V.
- **m-04**: `C128482`, `C45787`, `C397841` are **NOT VERIFIED** on LCSC. `U_PDN_TEMP` swaps `5_A0`/`7_A2` labels (benign; both grounded). `U_HOTSWAP`/`U_CHOP_DRV` omit pin numbers in `connections.csv`.

## Power-Path Summary (18, 36, 42, 50.4, 58.8V)

|`V_BAT`|UVLO/OVLO|`P_LIM` vs 1-FET SOA (4.71ms,65°C)|Max Ext `C_OUT` (4.71/3.13ms)*|Chopper|24V Buck/PD|Standby (`EN=0`)|
|:--|:--|:--|:--|:--|:--|:--|
|**18.0V**|Blocked (32.3V)|381W vs 285W (FAIL)|10,470/6,905µF|OFF|Dropout (<=17.1V)|2.6–10.7mA (or 200mA)|
|**36.0V**|Blocked (62.1V)|423W vs 226W (1.9×)|2,840/1,824µF|OFF|23.14V; `L` sat|2.6–10.8mA (or 200mA)|
|**42.0V**|Blocked (62.1V)|438W vs 205W (2.1×)|2,114/1,341µF|Clamps @ 48.15V|23.14V; `L` sat|2.7–10.8mA (or 200mA)|
|**50.4V**|Blocked (62.1V)|457W vs 190W (2.4×)|1,483/921µF|**STUCK ON** (1.27kW)|23.14V; `L` sat|2.7–10.9mA (or 200mA)|
|**58.8V**|Blocked (62.1V); OVLO 110V|477W vs 167W (2.9×)|1,092/660µF|**STUCK ON** (1.73kW)|23.14V; `L` sat|2.7–10.9mA (or 200mA)|

*Minus 200µF `C_VBUS_BULK`. Twelve RS02 motors (~5.6–12mF) exceed `C_OUT,max` by 3–18× at 42–58.8V -> **precharge mandatory**.
- **FET Sharing**: DC `R_DS(on)` shares; linear `Q_HS_1..2` (destructive) and `<50A` `Q_ID_1..2` (<=1W) do not.
- **Overcurrent**: `I_LIM=110A` (97–123A), `I_CB=210A` (160–260A) (**VERIFIED** with true 0.5mΩ shunt).
- **Regen Resistor**: Unspecified. For 10S within 30A XT60 cont, `R_brake>=1.61Ω` (chassis `2Ω 300–500W` wirewound; 1,159W peak).
- **Isolated Supply**: `U_ISO_12V` 18–75V in, 12V@12.5A, `C_out,max=2,000µF` (**VERIFIED**). Fans (1A)+Orin (10A)+5V bucks (4.7A)=15.7A peak (OCP risk).

## LCSC Audit (42 Lines)

- **Verified exact (32)**: `C129522`, `C132788`, `C1591`, `C161692`, `C165948`, `C190332`, `C19268029`, `C19268037`, `C19268038`, `C225479`, `C22961`, `C23162`, `C23186`, `C25804`, `C2687963`, `C270826`, `C273608`, `C2866241`, `C2868250`, `C2870250`, `C2879422`, `C2912236`, `C2941042`, `C2983879`, `C3717478`, `C431547`, `C474920`, `C528661`, `C621415`, `C8545`, `C962160`, `C99395`.
- **Verified WRONG (6)**: `C106200`, `C15850`, `C17471`, `C17520`, `C268356`, `C2836932` (C-02).
- **Minor mismatch (1)**: `C15849` (m-01). **NOT VERIFIED (3)**: `C128482`, `C45787`, `C397841`.

## Checked and Found Correct

- **Pinouts**: `LM74700QDBVRQ1`, `LMR36520ADDAR`, `LM76005RNPR`, `INA238AIDGSR`, `PCA9536D`, `TPS3701DDCR`, `URF4812QB-150WHR3` (`TRIM` floating=12.00V, `SENSE+/-` local), `CSD19536KTT`, `2N7002`, `SW3526` power/CC/DP/DM.
- **Math/Addresses**: Intended `LMR36520` `22k/5.1k=5.314V` (`t_ON=226ns>92ns`); `LM76005` `220k/10k=23.14V`; `TPS3701` T-divider `1/118.745`; I2C `INA238=0x40`, `TMP1075=0x48`, `PCA9536D=0x41` (no collision with Board 2 `0x3C`); `PCA9536D` boots hi-Z keeping `Q_SOFT_DISARM` off.
- **Board 1↔2 Interfaces**: `J_UMBILICAL_PDN_XT60` (`XT60PB-F`) ↔ `J_UMBILICAL_LOGIC_XT60` (`XT60PB-M`) polarity; `J_CAN_BRIDGE_IN` ↔ `J_CAN_BRIDGE_OUT` 1:1 pins; `J_PDN_TELEM_QWIIC` ↔ `J_QWIIC_SUP_PDN` 1:1 pins, `<5mA` 3.3V draw, Board 2 `4.7kΩ` pull-ups.

## Cannot Be Determined from the Files

- RobStride RS02/03/04/06 internal DC-link capacitance and `XT30(2+2)` CAN polarity (`3:CAN_L`, `4:CAN_H` **NOT VERIFIED** from RobStride manuals).
- External brake resistor value, pulse-energy rating, and thermal mounting (absent from BOM).
- PCB copper widths, isolation creepage/clearance, via arrays, and heatsink `R_θCA` (no layout exists).
- `TOGIALED TJ-S1615SW6TGLCRK-A5` (`C273608`) exact pad-to-color pinout (confirm against EasyEDA footprint).
- LCSC catalog identity of `C128482`, `C45787`, and `C397841` (**NOT VERIFIED**).
