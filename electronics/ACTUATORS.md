# RobStride RS02, RS03, RS04, RS06: facts for our boards

Checked 2026-12-03. Numbers come from the maker's files unless marked **ESTIMATE** (our arithmetic) or **UNOFFICIAL** (not from the maker). "Not given" means we searched the files listed below and found nothing. Nothing here was measured on our motors.

**Three kinds of current. Do not mix them.**
- **Apk**: peak of the sine wave in one motor phase. The maker's rated and maximum currents are Apk.
- **Arms**: RMS phase current. Arms = Apk / 1.414.
- **DC bus current**: what the battery and the power plug carry. The maker gives none under load.

## Main points

1. The maker gives **no battery-side current under load, no input capacitance, no inrush, no fuse size and no cable size** for any of the four motors.
2. Early RS02 and RS03 motors have a **240 Ω resistor across CAN**. Later ones do not. RS04 and RS06: not stated. This changes our termination (section 11).
3. Current firmware trips **as soon as it sees 60 V**. Before that it may have been slower. A motor gives energy back to the bus when it slows down, and no built-in brake is mentioned.
4. The motor plug is an XT30 on all four models: 15 A to 20 A. The battery-side current of one motor stays under about **0.87 × its phase current in Apk** (section 10, our arithmetic). One XT30 board port per motor carries RS02, RS03 and RS06 within its rating, and RS04 peaks within its short-time rating; RS04 at rated torque and top speed is above the 15 A continuous figure (section 11, "Current at one motor port").
5. **Software can cap phase current**, and so cap battery current (section 8). The limit has gaps, so it does not replace a fuse.
6. 5 Mbps CAN is a separate motor manual. **We do not know which version our motors are.**
7. The maker's own files disagree on voltage range (24-60 or 15-60 V), RS02 torque (6 or 7), RS03 torque (20 or 21), and mass. The CAN and CAN-FD manuals also give **different speed curves** (section 4).

## 1. Comparison

| | RS02 | RS06 | RS03 | RS04 |
|---|---|---|---|---|
| Rated torque, N·m | 6 (S: 7) | 11 | 20 (S p19: 21) | 40 |
| Speed in the maker's rated test, rpm | 100 | 100 | 100 | 50 |
| Peak torque, N·m | 17 | 36 | 60 | 120 |
| No-load speed at 48 V, rpm ±10 % | 410 | 480 | 195 | 200 |
| Rated phase current, Apk | 7 ±10 % | 14.3 | 13 (driver table and nameplate: 12) | 27 |
| Maximum phase current, Apk | 23 ±10 % | 57 | 43 | 90 |
| DC bus current | not given | not given | not given | not given |
| **ESTIMATE** DC amps, rated torque at top speed, lowest to upper | 5.2 to 6.1 | 11 to 12.4 | 9.2 to 11.3 | 18 to 23 |
| **ESTIMATE** DC amps, peak torque for seconds, lowest to upper | 13 to 20 | 34 to 49 | 27 to 37 | 45 to 78 |
| Voltage range | 24-60 (S: 15-60) | 15-60 | 24-60 (S: 15-60) | 24-60 (S: 15-60) |
| Voltage trips, high / low | 60 / 12 V | 60 / 12 V | 60 / 12 V | 60 / 12 V |
| Torque constant at the output, N·m per Arms | 1.22 | 1.09 (S: 1.1) | 2.36 | 2.1 |
| Gear | 7.75:1 | 9:1 | 9:1 | 9:1 |
| Mass, g (newest manual / S) | 405 / 418 | 621 / 615 | 880 / 928 | 1420 / 1510 |
| Motor plug (board side) | XT30PB(2+2)-M | XT30PB(2+2)-M | XT30APW-M + GH1.25 2-pin | XT30APW-M + GH1.25 2-pin |
| Resistor inside the motor across CAN | early motors 240 Ω, later none | not given | early motors 240 Ω, later none | not given |
| Max standby (printed in mA) | 18 | 18 | 40 | 40 |

## 2. Sources

Page numbers are PDF pages. In the RS03, RS04 and RS06 manuals the printed page number is one lower.

**How we read the manuals.** The manuals repeat each other a lot. We read one full copy of each kind, then every text line in the other copies that differs. Identical lines were read once. We looked at every different embedded picture once (104 pictures). We also looked at whole-page images of the specification and connector pages of M03, M04, M06, M02-IP67, F03, F04 and F06. We did not look at every page as an image.

| Key | File | What was read |
|---|---|---|
| S | 灵足时代RS系列产品规格介绍(2026.010.09).pdf (spec sheet) | RS02/03/04/06 pages, text and pictures, in full. Other models: only p8, p15 and p38 |
| M02 | RS02使用说明书261023.pdf (CAN manual, 23 Oct 2026) | all 57 pages of text; all different pictures |
| M03, M04, M06 | RS03, RS04, RS06 使用说明书261023.pdf (59, 62, 60 pages) | every line not already in another manual; all different pictures; page images of the spec pages |
| M02-IP67 | RS02-IP67使用说明书261023.pdf (56 pages) | same |
| F02 | RS02CANFD使用说明书260826.pdf (46 pages) | all text; all different pictures |
| F03, F04, F06 | RS03, RS04, RS06 CANFD使用说明书260826.pdf (45, 45, 44 pages) | every line not already in another manual; all different pictures; page images of the spec pages |
| English CAN manuals | RS03 261013 (84 pages); RS02, RS04, RS06, RS02-IP67 260713 | RS03: all text. Others: every line that differs, except that the RS04 parameter table was skimmed. All different pictures |
| English CAN-FD manuals | 260529, all four | lines that differ from the English CAN manuals |
| FW | Firmware update notes, release V26.05.19 (default.pdf, 15 pages) | in full (RS00 to RS06) |
| BL | 泄放模块使用说明V1.1 (bleeder); English V1.0 | in full |
| PB | 电源板使用说明V1.5_20260507 (power board); English V1.3 (20 pages) | both: all text. V1.3 page images: 4, 5 and 7, the pages with drawings or photos that we saw |
| HUB | USB_CANHUB使用说明V1.0 (12 pages) | in full, all page images |
| Gitee | release pages on gitee.com/robstride/rob-stride_release, open without login | V26.11.27, V25.02.27 and 24.12.18 notes. V26.11.27 is one line and has no notes file, so the changes in the newest firmware are unknown |
| SITE | https://www.robstride.com product data (from the page's script) | RS02/03/04 specs read. The RS06 entry was not found |
| DS402 | general CANopen drive standard, 199 pages, not a RobStride manual | p17-22, 34-35, 44-60, 83, 131-137 (errors, state machine, quick stop, fault reaction, voltage, current). The rest: searched only |
| OTA | update protocol, English, 7 pages | text in full. Nothing on power or 5 Mbps |
| STEP models | RS02/03/04/06-20261030 | names only, no connector names inside |

Files: https://github.com/RobStride/Product_Information (last commit 9dcbce6d). Firmware notes: https://github.com/RobStride/Product_Information/releases/tag/V26.05.19

**If sources disagree,** we show both and prefer the newest Chinese manual (2026-10-23, 2026-08-26 for CAN-FD). It has test plates and dates. The spec sheet is 2026-10-09. The English files are older. Where a value is safety-related, use the stricter one until a real motor is measured.

## 3. Mechanics and motor constants

| Value | RS02 | RS06 | RS03 | RS04 | Where |
|---|---|---|---|---|---|
| Poles (极数) | 28 | 28 | 42 | 42 | S p11/p31/p19/p23; M02 p10, M06 p9, M03 p8, M04 p10 |
| Line resistance (线电阻), Ω | 0.55 (SITE 0.58) | 0.23 ±10 % | 0.39 ±10 % | 0.16 ±10 % | S p11/p31/p19/p23 (manuals do not list it) |
| Inductance | 486 µH ±20 % (SITE 187-339) | 0.165 mH ±10 % | 0.275 mH ±10 % | 0.211 mH ±10 % | S, same pages |
| Back-EMF, Vrms per 1000 rpm, ±10 % | 9.6 | 7.6 | 17 | 16.9 | M02 p7, M06 p8, M03 p7, M04 p8. F02 p7 prints 0.096 Vrms/rpm, ten times more: likely a misprint. SITE RS04 says 16.9 Vrms/**rpm**: also a misprint |
| Torque constant (转矩常数, 有效值 = RMS) | 1.22 | 1.09 (S 1.1) | 2.36 | 2.1 | same, per Arms |
| Output-side inertia (低速端等效惯量), kg·m² | 0.0042 | 0.012 | 0.02 | 0.04 | S, same pages |
| Size, mm (S p38) | Ø78.5 × 41.5 | Ø82 × 49 | Ø98 × 54.1 | Ø120 × 42.2 | S p38; SITE: RS02 45.5 high, RS03 Ø106 × 56, RS04 Ø120 × 56 |
| Body bolts | 9×M3, 8 deep, Ø73 | 8×M3, 8.5 deep, Ø82 | 8×M4, 8 deep, Ø98 | 10×M4, 5 min to 6 deep, Ø106 | drawings S p10-13, 18-25, 30-33 |
| Output bolts | 6×M4, 7 deep min, Ø24, 3×Ø4 pins | 6×M4, 6 deep, Ø24, 3×Ø4 pins | 6×M4, 6 deep, Ø30.36, 3×Ø4 pins | 9×M5, 6.5 deep min, pins 3×Ø6, Ø36 circle | same |
| Pilot | Ø43 | Ø52 | Ø70 | see drawing | same |
| Backlash | not given | not given | not given | not given | |
| Efficiency | not given | not given | not given | not given | |

- Screws must not go deeper than the housing thread (固定时螺丝深入长度请勿超过机壳螺纹深度), drawings above.
- Encoders: 2 magnetic, 14-bit, absolute within one turn (单圈绝对值), S p11/p19/p23/p31.
- After power-off: the position reads 0 to 2π by default, or -π to π with `zero_sta`=1, so extra turns are lost (M02 p38-39, M03 p38, M04 p40-41, M06 p39). FW p6-9 mentions fixes for the position jumping a turn at power-up (上电套圈).
- Insulation Class B, -20 to 50 °C, 5-85 % humidity. The "IP" column in S p38 prints "Class B", which is wrong; SITE says IP52. RS02-IP67 exists (S p15: 520 g, S p38: 490 g, Ø81×44).
- Nameplates (photos, S p10/30/18/22) are all 48 VDC: RS02 170 W, 275 rpm, 7 A; RS06 500 W, 100 rpm, 14.3 A; RS03 380 W, 180 rpm, 12 A (hard to read); RS04 700 W, 167 rpm, 27 A. RS06 disagrees with itself: 11 N·m at 100 rpm is 115 W, 11 N·m at 426 rpm is 491 W.
- Mass differs by source. RS02: 405±3 (M02 p10), 418±3 (S p11), 380 (English, S p38). RS03: 880±20 (M03 p8, SITE), 900 (S p38), 928±20 (S p19). RS04: 1420±20 (M04 p10) or 1510±20 (S p23). RS06: 621±3 (M06 p9) or 615±5 (S p31).

**ESTIMATE, a check that the constants fit.** Kt at the output = 1.732 × back-EMF per rad/s × gear. From back-EMF: RS02 1.23, RS03 2.53, RS04 2.52, RS06 1.13. The printed values are 1.22, 2.36, 2.1 and 1.09. They agree best if back-EMF is measured at the **rotor**, line to line, and Kt at the **output**. The maker does not say this directly.

## 4. Current and torque, with test conditions

| | RS02 | RS06 | RS03 | RS04 |
|---|---|---|---|---|
| Rated phase current, peak (额定负载相电流(峰值)), Apk ±10 % | 7 | 14.3 | 13 | 27 |
| Maximum phase current, peak (最大负载相电流(峰值)) | 23 | 57 | 43 | 90 |
| No-load current | 0.5 Arms | 0.98 Arms | 0.6 Arms (F03: 2 Arms) | 0.7 Arms (S), 2 Arms (manuals) |
| Where | M02 p6-7, S p11 | M06 p7-8, S p31 | M03 p6-7, S p19 | M04 p7-8, S p23 |

Why 12 and 13 Apk for RS03: 20 N·m / 2.36 = 8.5 Arms = 12.0 Apk. 21 N·m gives 12.6. So 12 fits 20 N·m and 13 fits about 21.

**Rated torque depends on the metal plate it is bolted to.**

| | Plate (aluminium) | Rated torque |
|---|---|---|
| RS02 | 260×280 (M02) / 150×150 (S) | 6 / 7 |
| RS06 | 130×160 (M06) / 200×200 (S) | 11 |
| RS03 | 215×220 (M03) / 200×200 (S, F03) | 20 / 21 |
| RS04 | 345×345 / 220×200 | 40 / 35 |

Conditions: 25 °C air; winding limit 145 °C (绕阻极限温度 145 ℃; "此为约束温度，实际为 180 度" = the limit is set, the real one is 180). A smaller plate lowers rated torque (M02 p8, M04 p8, M06 p8).


**Speed at 48 V, N·m at rpm (S p12/p32/p20/p24):** RS02 0.5@407, 7@365, 10@326, 14@273, 17@219. RS06 5@430, 11@426, 20@390, 30@320, 36@280. RS03 10@188, 20@187, 30@178, 50@145, 60@120. RS04 10@190, 40@184, 60@160, 80@148, 120@95.

**The CAN-FD manuals print different 48 V curves** (read by eye, so about ±5 rpm): RS02 18@240, 14@290, 10@329, 6@363 (F02 p7). RS06 36.5@250, 30@337, 25@372, about 11 to 20@377, 5@382 (F06 p7). RS03 60@132, 50@149, 30@178, 20@187 (F03 p7). RS04 124@76, 120@90, 100@130, 60@173, 40@187 (F04 p7). The biggest difference is RS06 at low torque: 377 rpm against 426 rpm. The maker does not say why, or whether the motors differ.

**36 V:** only RS02 has a curve: about 305 rpm with no load, 6@265, 8@250, 17@135 (M02 p7, and F02 p7 which adds 14@200, 10@234). RS01 has the same winding, S p8: 0.5@305, 6@265, 10@228, 14@184, 17@135.
For RS03, RS04 and RS06 at 30-42 V: not given. **ESTIMATE:** at the same torque, a motor loses about the same number of rpm at every load: one quarter of its 48 V top speed. RS02 fits at 6 N·m (365 − 102 = 263, curve says 265). At 17 N·m the rule gives 117 and the curve says 135, so it is a bit low there. Multiplying every speed by 0.75 is wrong: it gives 164 at 17 N·m. Estimated 36 V speeds: RS03 20@140 and 60@73; RS04 40@136 and 120@48; RS06 11@318 and 36@172.

**Time allowed at overload while turning (N·m: seconds):**

| Motor and plate | Allowed time |
|---|---|
| RS02, 150×150 plate | 7 rated, 8:840, 11:75, 14:20, 17:9 (S p13); the 260×280 plate: 7 rated, 9:838, 10:250, 11:165, 12:71, 13:42, 14:29, 15:18, 16:14, 17:10 (M02 p9, F02 p8). The table says 7 rated although the spec row on M02 p6 says 6 |
| RS06, 200×200 / 130×160 | 11 rated, 17:200, 20:36, 25:18, 30:8, 36:4 / 13:1360, 15:280, 18:70, 23:21, 28:11, 32:8, 34:6, 36:5 (M06 p9) |
| RS03 | 20 rated (S: 21), 30:393, 40:67, 50:34, 60:13 |
| RS04, 345×345 / 220×200 | 40 rated, 50:324, 60:108, 70:61, 80:38, 90:24, 100:15, 105:13, 110:10, 115:9, 120:3 (M04 p9); S: 50:300, 70:59, 80:40, 120:10 / 35 rated, 50:290, 70:55, 120:5 |

**Time allowed when held still (堵转, stalled).** Rated while stalled: RS02 6, RS06 8, RS03 13, RS04 28.5 N·m. Peak torque while stalled: RS02 6 s, RS06 1 s, RS03 1 s, RS04 1 s. One phase heats 1.414 times faster when stalled (单相的发热是旋转工况的 1.414 倍). Source: S p13/p21/p25/p33, M02 p9. Example: RS03 may hold 20 N·m at standstill for 190 s.

| Seconds allowed while held still (N·m: s) | |
|---|---|
| RS02 (M02 p9) | 7:867, 9:174, 11:40, 13:22, 15:10, 17:6 |
| RS06 (M06 p9) | 11:200, 17:15, 20:11, 25:5, 30:1, 36:1 |
| RS03 (M03 p8) | 20:190, 30:25, 40:9, 50:4, 60:1 |
| RS04 (M04 p9) | 40:130, 50:74, 60:33, 70:10, 80:6, 90:3, 100:1.5, 110:1, 120:1 |

## 5. Voltage

| | Value | Where |
|---|---|---|
| Nominal | 48 V | all |
| Range | RS06 15-60 V. RS02, RS03, RS04: manuals 24-60 V, S says 15-60 V | M02 p6, M03 p6, M04 p7, M06 p7; S p11, p19, p23, p31 |
| Highest allowed (允许最大电压) | 60 VDC | M02 p10, M03 p10, M04 p11, M06 p11 |
| Overvoltage trip | 60 V (过压故障：电机电压超过保护电压 60V), bit 3 | M02 p23, M03 p23, M04 p24, M06 p22 |
| Undervoltage trip | 12 V (低于保护电压 12V), bit 2 | same |
| Trip can be changed by software | not given; no such setting in the parameter tables | |

- **"Trips at once at 60 V"** is a firmware change (检测到60V马上保护): RS02 from 0.2.3.16 (FW p6), RS03 0.3.1.20 (FW p9), RS04 0.4.1.21 (FW p11), RS06 0.6.0.3 (FW p13-14). Older RS02-04 threshold: not given. The RS00 notes show the likely history: first a trip at 65 V, or after more than 0.5 s above 60 V (超过60V持续0.5S触发), then at once at 60 V "for the whole series" (全系列统一), FW p1-2. So an older motor may survive a short bump above 60 V that a newer one trips on.
- **After a trip.** The manuals do not say if a motor restarts by itself, or what the power stage does. Clearing is a command: type 4 with Byte0 = 1 clears the fault (M02 p34, M03 p33, M04 p35, M06 p34), or MIT command 5 with F_CMD = 0xFF (M02 p54, M03 p54, M04 p57, M06 p55). Older firmware left the motor with drag after a fault was cleared (清故障后电机有阻尼); fixed in the same versions as the slow power-up fix below.
- The general CANopen standard (DS402 p47-48, 59) says a drive stays in FAULT until the host sends a fault reset and the fault is gone. It lets the maker choose the stop: free, ramp, current limit or voltage limit. RobStride does not list the object that chooses this (605Eh).
- 30 to 42 V (two M18 packs) is inside every range. At lower voltage the motor is slower; phase amps for the same torque do not change. Slow power-up once made the **first enable fail** (修复了缓慢上电导致首次使能不成功): fixed in RS02 0.2.3.23 (FW p7), RS03 0.3.1.29 (FW p9), RS04 0.4.1.23 (FW p11), RS06 0.6.0.6 (FW p14).
- FW p9 and p11 say RS03 and RS04 firmware "works with old and new motor drivers" (兼容新老电机驱动). So at least two driver boards exist. FW (RS02 p8, RS03 p10, RS04 p12, RS06 p15) also reduces driver heat.

## 6. Braking, regeneration, power off

| Question | Answer | Where |
|---|---|---|
| Energy goes back to the bus | Yes. Damping mode: "此工况电机发电，需要电源馈电防止过压" (the motor generates, so the supply must absorb it) | M02 p41, M03 p40, M04 p43, M06 p41 |
| Built-in brake resistor or clamp | Not mentioned | |
| Quick stop (CANopen) | "慎用，易造成浪涌电压" (use with care, causes voltage surges) | M02 p49, M03 p49, M04 p52, M06 p50 |
| Motor not powered, turned fast by hand | It resists, "这是电机防止外部转速过快引起浪涌设置的保护" (a protection against surge from fast turning). On by default. `damper`=1 turns it off (0x702A) | M02 p40, M03 p39, M04 p42, M06 p40 |
| How that works without power | Not given. Power comes from the turning motor (**our inference**) | |
| On an overvoltage trip, whether the power stage shorts the windings or goes open | Not given | |

**Maker's bleeder module (BL):** 48 V mode turns on at 53.5 ±0.5 V and off at 50.5 ±0.5 V. 30 A continuous, 200 A for 100 ms. Resistor 3 Ω/500 W to 10 Ω/200 W. 15-60 V use, 80 V spike under 100 ms. The English V1.0 says 64/59 V, so V1.1 changed it. Also: a faster drop needs a lower resistor, but the on-off switching makes voltage spikes, worse with long bus wires (PB V1.3 p17). The text says one-way switching supplies must have it, and batteries with long leads or high resistance need it.
**Maker's power board (PB V1.5):** each branch rated 20 A, peak 40 A. Branch totals trip at 80 A for 30 ms, and 100 A for 1 ms; short at 150 A in 1.2 µs, plus a one-time fuse. Bleed at maximum + 6 V, stop at + 2 V. Precharge resistor 3-10 Ω, 50 W or more. V1.3 (older) has the same branch figures (EN_Power_supply_board_instructionsV1.3, items 4-6): each motor branch 20 A rated, 40 A peak; total trip 80 A for 30 ms (software) and 100 A for 1 ms (hardware); short circuit 150 A in 1.2 µs, plus a one-time fuse of 5270 A²s. The board serves the whole RS series, so the maker itself expects one motor branch to peak at about 40 A. The power board reports **supply voltage, motor voltage, total current, and the current of each of its four branches** (message types 03 and 04). It will not power up if the precharge resistor is missing (V1.3 p17).

**ESTIMATE: unpowered motor spun fast.** At no-load speed, rectified back-EMF is RS02 43 V, RS03 42, RS04 43, RS06 46. Speed at which it reaches 60 V: RS02 570, RS03 277, RS04 279, RS06 620 rpm at the output. For a 36 V bus: RS02 342, RS03 166, RS04 167, RS06 372. Below the bus voltage it cannot push current by diodes alone; regeneration while driving can, at any speed.

## 7. Input, plugs, wires

| Item | Value | Where |
|---|---|---|
| Input capacitor value | not given, for any model | |
| Inrush current, hot-plug rules | not given | |
| Reverse polarity protection | not given | |
| Fuse, cable gauge, supply size | not given for any motor. The maker's power board has 20 A branches with one 80 A total trip. UNOFFICIAL: a builder project uses 16 AWG power and 26 AWG CAN leads | github.com/AlessioPagliai/primo, electrical/scheme.md, a plan and not a test |
| RS02, RS06 motor plug | XT30PB(2+2)-M.G.B male on motor; cable XT30(2+2)-F.G.B | M02 p10-11, M06 p11-12 |
| Its pins | 1 +, 2 −, 3 CAN_L, 4 CAN_H. Picture: CAN-L at the top, then CAN-H, beside GND | same |
| RS03, RS04 plugs (CAN 2.0) | XT30APW-M.G.B with XT30UW-F.G.B; CAN on GH1.25-2PWT with any GH1.25 2-pin | M03 p10, M04 p11-12 |
| RS03, RS04 order in the picture | left to right: CAN-H, CAN-L, GND (angled side), VBAT+. GH pin numbers not printed | same |
| RS03/RS04 CAN-FD | F03 p9 and F04 p11 list XT30PB(2+2) (F04 adds GH1.25), but their photos and the English CAN-FD manuals show separate XT30 and GH | check a real motor |
| RS04 built-in cable | 310 ±5 mm plus 40 ±3 mm CAN tail. Blue CAN_H, brown CAN_L, black GND, red +. Not all RS04 have it: a photo in S p22 has plugs on the housing | M04 p11, F04 p10 |
| Ground pin for CAN | None on any motor. CAN shares the power ground. The maker's USB hub does have a GND pin next to CAN high and low | HUB p9 |
| CAN isolation | not mentioned | |
| Debug port | SWDIO, SWCLK, 3V3, GND | manuals, connector pages |
| Ports per motor (corrected 2026-12-04) | **Two, on opposite sides of the rear cover, for daisy-chaining (one in, one out), on RS02, RS06 and RS03 by the maker STEP models.** RS02.stp: mirrored connector features at x 23 and 84.7 mm (cover centre 54). RS06.stp: at y +31 and -31 mm. RS03.stp: XT30 pin pairs at x +27 to +34 and -27 to -34 mm. RS04: the owner states it also daisy-chains (2026-12-04; they hold 8+ units). Sources seen: the S p22 rear photo shows one GH1.25 plus one XT30 on the visible side of the cover (the far side is hidden); RS04.stp shows one XT30 pin set plus a side panel; a retailer lists "XT30 + GH1.25"; some RS04 have a 310 mm built-in cable instead (M04 p11, S p22 drawing: cable exit sealed with silicone). Treat RS04 as two-port per the owner; check a real unit for the cable version. The manuals' "driver interface" picture (M02 p10, M03 p9, M04 p10, M06 p10) shows only one plug, which misled the first reading. Seeed's RS00 page: "One-in-One-out wiring design, enabling easy daisy-chain connections". Not documented: whether both ports carry power as well as CAN (likely, XT30(2+2) on both), and the current a motor may pass through to the next | STEP models (step/), M02 p10, seeedstudio.com RS00 page |
| Cables shipped | not stated, except the RS04 built-in cable | |
| RS02-IP67 plug | Captive cable 400 ±10 mm, Ø6 jacket, connector **JL-FDY-Z6095AG**, 6 pins seen from the male side: thick red 48 V +, thick black GND, red CAN_H, black CAN_L, 2 unused. Not XT30 | M02-IP67 p6, p11; English p8, p12 |
| RS04 cover | The cable exit and the cover seam are sealed with silicone (出线口使用硅胶密封) | M04 p7 drawing |
| RS04 wire colours | Table says blue CAN_H, brown CAN_L. The cover photo shows green and white CAN wires. Check with a meter | M04 p11, p1 |
| RS06 motor port | The photo (M06 p11, S p30) shows one XT30(2+2) on the visible side; the STEP model shows a second on the opposite side (row "Ports per motor") | M06 p11, S p30, RS06.stp |
| XT30(2+2) current | Our board part's sheet: 15 A, 30 A for 1 minute (`pdn/switch_ratings.csv`). Amass catalogue: 20 A MAX (16 AWG, rise under 85 °C), signal pins 1 A | https://www.rcscomponents.kiev.ua/datasheets/Amas-cat1.pdf |
| XT30APW current | 20 A MAX, rise under 85 °C | same |

## 8. CAN

| | CAN 2.0 manuals | CAN-FD manuals (260826) |
|---|---|---|
| Speed | 1 Mbps | 5 Mbps (波特率 5Mbps) |
| Set with type 23 | 01 = 1M, 02 = 500K, 03 = 250K, 04 = 125K, after power cycle | 01 = 1M, 05 = 5M, 06 = 4M, 07 = 3M, 08 = 2M |
| Frame | extended 29-bit, 8 bytes | extended, 8 bytes |
| Parameter | RS02 0x2009 (M02 p18), RS03 and RS06 0x2022 (M03 p18, M06 p18), RS04 0x2024 (M04 p19) | 0x2009 `motor_baud` on RS02 (F02 p17), RS03 (p16), RS04 (p18); RS06 0x2009 `baud` (p15) |

- Extended ID: bits 28-24 command type, 23-8 data, 7-0 motor ID. IDs 0-127.
- The older English CAN-FD manuals (260529) still print 1 Mbps and 01-04. S p38 lists all four motors as CAN2.0/CANFD, but CAN and CAN-FD manuals are separate. **How to tell which you have is not stated.** No manual shows a mark, label or hardware photo that separates them. Two hints only: the CAN-FD manuals show different MotorStudio versions (v0.0.14L3 against v0.0.7 and v0.0.11), and the CAN-FD parameter list has a baud index at 0x2009 where the RS03, RS04 and RS06 CAN lists have a different entry.
- Not given anywhere: BRS (a faster data part), arbitration speed, sample point, bus length, node count, wiring rules for 5 Mbps. "5 Mbps supported" is the maker's claim only, and firmware upgrade needs 1 Mbps on CAN 2.0 (M02 p14).
- **Termination.** The motor manuals do not mention a resistor. FW p6: RS02 "later batches drop the CAN resistor ... 0 = first version, with 240 Ω; 1 = none" (后续批量电机硬件取消can电阻 ... 为0即为初始版本有240欧姆can电阻，为1即没有can电阻). Read `can_status`: RS02 0x3048 (M02 p21), RS03 0x3041 (M03 p20, FW p8). RS04 and RS06: **no mention, and no `can_status` line in their parameter tables** (RS04 0x3041 is `mcOverTemp`, RS06 0x3041 is `adcOffset_2`). So there is no maker-given way to read it on those two: measure with a meter. Maker's adapter and hub have a 120 Ω switch (HUB). On the USB-CAN module it is DIP switch 2; on the USB-CAN-FD module it is DIP switch 1 (F03 p11). **Re-checked 2026-12-04 (all CAN, CAN-FD and English manuals, firmware notes V25.10 to V26.05, web search): no parameter or switch turns a motor's terminator on or off.** `can_status` is read-only and only reports whether the fixed 240 ohm is fitted (0 = fitted, early batches; 1 = none). RS04 and RS06 tables have no `can_status` row. The only switchable terminator in RobStride's range is the 120 ohm DIP switch on their USB-CAN module and hub. Every motor must be read (or measured, power off: about 240 ohm H to L = resistor fitted) before it goes on a chain; a fitted one adds a third end.
- Timeout: `CAN_TIMEOUT` 0 = off (default), 20000 = 1 s. When it expires, the motor goes to reset mode. Set zero: type 6. Save: type 22. Faults: type 21. Active reports: type 24 (off at start, every 10 ms).
- Command limits: RS02 ±17 N·m, ±44 rad/s; RS03 ±60, ±20; RS04 ±120, ±15; RS06 ±36, ±50. Python_Sample/table.py disagrees (RS03 velocity 50; RS06 velocity 20, torque 60).
- Fault bits (M02 p23): 0 overtemperature, 1 driver chip, 2 undervoltage, 3 overvoltage, 4/5/16 phase overcurrent, 7 not calibrated, 8 hardware ID, 9 position start, 14 stall overload. Over-temperature trip: RS02 CAN 135 °C (M02 p23); RS02 CAN-FD says 145 °C on F02 p22 and 135 on p34; RS03, RS04, RS06 145 °C. RS03 warns at 135 °C (M03 p35). English RS06 CAN-FD says 135.
- **Reading the supply.** `VBUS` 0x701C reads supply volts on all four, and over CANopen object 6079 reads it in mV (M02 p50, M03 p50, M04 p53, M06 p51). **No motor has a documented battery-current reading.** RS04 alone lists `ibus` 0x302B (M04 p21, F04 p20), read-only, described only as "motor protection parameter" (电机保护参数). Its meaning and units are not given, so do not trust it without a test.
- **Software limits (all in phase Apk or N·m, not battery amps).**

| Limit | RS02 | RS06 | RS03 | RS04 | Where |
|---|---|---|---|---|---|
| `limit_cur` 0x7018, A (speed and position modes) | 0-16 | 0-57 | 0-43 | 0-90 | M02 p38, M06 p38, M03 p37, M04 p40 |
| `limit_torque` 0x700B, N·m | 0-14 | 0-36 | 0-60 | 0-120 | same pages |
| `iq_ref` 0x7006, A (current mode) | ±16 | ±57 | ±43 | ±90 | same pages |
| Stored `limit_cur`, maximum value printed | 23 | 23 | 23 | 23 | 0x2019: M02 p18, M03 p18, M04 p19, M06 p18 |

  The RS02 numbers look copied from a smaller motor (its peak is 23 A, 17 N·m). The stored 23 A for RS03, RS04 and RS06 looks copied too. CAN-FD manuals store it at 0x201A on RS03, RS04 and RS06.
  Writes by type 18 are lost at power-off. The 0x20xx values can be saved with type 22. The manuals do not say whether `limit_torque` acts in the normal operation-control (MIT-style) mode. Torque commands are scaled to the command limits above. MIT command 11 and the CANopen `Target_torque` also carry a limit: CANopen 1000 = 6 N·m (RS02), 20 (RS03), 40 (RS04), 11 (RS06).
  CANopen objects for a current limit (6072h, 6073h, 6075h) are in the general standard, but **not** in any RobStride manual.

## 9. Variants, errata, other people's results

- Firmware: V26.11.27 release on https://gitee.com/robstride/rob-stride_release holds RS02 0.2.3.36, RS03 0.3.1.50, RS04 0.4.1.38, RS06 0.6.0.18. Its notes say only that old motors must update. FW V26.05.19 covers up to RS02 0.2.3.34, RS03 "0.3.3.34" (typo likely), RS04 0.4.1.32, RS06 0.6.0.12. Upgrading RS03 or RS04 from before 2025 needs the zero to be set again (FW p8, p10).
- Not official: we found no dyno test, bus-current measurement, capacitance value or teardown for these four. Builder repositories (primo) only plan wiring.
- RS02 parameter tables list 16 A and 14 N·m, which look copied from a smaller motor (section 8). Command limits above are from the manuals.
- The "driver chip fault" bits come from a chip with the DRV8353 fault list (drain-source overcurrent, undervoltage, gate fault, over-temperature), as drawn in M02-M06 p22-24. The manuals do not say more.
- Small differences: English RS03 gives a no-load speed of 200 rpm (Chinese: 195). English RS02 and RS02-IP67 give 380 g, which is the old value. Standby is printed as mA under a row named power (待机功率).

## 10. Estimated DC bus current (our arithmetic)

**Everything in this section is ESTIMATE.** Nothing was measured. The maker gives no DC current under load.

### How we got the numbers

- **Lowest value.** Battery power must at least cover shaft power plus winding (copper) heat. So amps ≥ (shaft watts + copper watts) / bus volts.
  - Shaft watts = torque × rpm × 2π/60.
  - Copper watts = 0.75 × Apk² × R, where R is line resistance, read as two phases in series.
  - Cold = windings at 25 °C. Hot = 130 °C, where copper heat is 1.41 times more.
  - Driver, iron and gear losses are left out, so real current is higher.
- **Upper value.** The driver cannot apply more than about Vbus/√3 (peak) to each phase. So battery amps ≤ 1.5 × Apk / √3 = **0.87 × Apk**, at any bus voltage. Driver losses add a little more. If the driver over-modulates (drives past a sine wave), the factor is 0.96. The maker allows ±10 % on rated and maximum phase current, so for a safe ceiling use about **1.05 × Apk**.
- **Efficiency needed to reach the upper value** = shaft watts / (bus volts × upper amps). A lower number means the motor would have to waste more power before it drew that much. Compare it with the "best possible" efficiency, which counts copper heat only and no other loss. If the needed efficiency is far below the best possible, the upper value is unlikely to be reached.

### One motor

| Rated torque, top speed | Speed, rpm | Lowest, cold / hot, A | Upper, A | Efficiency needed for upper | Best possible, cold |
|---|---|---|---|---|---|
| RS02, 6 N·m, 48 V | 365 | 5.2 / 5.4 | 6.1 | 79 % | 92 % |
| RS02, 6 N·m, 36 V (real curve) | 265 | 5.2 / 5.4 | 6.1 | 76 % | 89 % |
| RS06, 11 N·m, 48 V | 426 | 11.0 / 11.3 | 12.4 | 83 % | 93 % |
| RS06, 11 N·m, 36 V (speed estimated) | 318 | 11.2 / 11.6 | 12.4 | 82 % | 91 % |
| RS03, 20 N·m, 48 V | 187 | 9.2 / 9.6 | 11.3 | 72 % | 89 % |
| RS03, 20 N·m, 36 V (speed estimated) | 140 | 9.5 / 10.1 | 11.3 | 72 % | 86 % |
| RS04, 40 N·m, 48 V | 184 | 17.9 / 18.6 | 23.4 | 69 % | 90 % |
| RS04, 40 N·m, 36 V (speed estimated) | 136 | 18.3 / 19.3 | 23.4 | 68 % | 87 % |

**Top-speed current is nearly the same at 36 V and 48 V.** Do not multiply a 48 V speed by a 36 V bus. A motor cannot reach its 48 V speed at 36 V.

| Peak torque (seconds only, section 4) | Speed, rpm | Lowest, cold / hot, A | Upper, A | Efficiency needed for upper | Best possible, cold |
|---|---|---|---|---|---|
| RS02, 17 N·m, 48 V | 219 | 12.7 / 14.5 | 19.9 | 41 % | 64 % |
| RS02, 17 N·m, 36 V (real curve) | 135 | 12.7 / 15.2 | 19.9 | 34 % | 52 % |
| RS06, 36 N·m, 48 V | 280 | 33.7 / 38.5 | 49.4 | 45 % | 65 % |
| RS06, 36 N·m, 36 V (speed estimated) | 172 | 33.6 / 40.0 | 49.4 | 36 % | 54 % |
| RS03, 60 N·m, 48 V | 120 | 27.0 / 31.6 | 37.2 | 42 % | 58 % |
| RS03, 60 N·m, 36 V (speed estimated) | 73 | 27.8 / 33.9 | 37.2 | 34 % | 46 % |
| RS04, 120 N·m, 48 V | 95 | 45.1 / 53.4 | 77.9 | 32 % | 55 % |
| RS04, 120 N·m, 36 V (speed estimated) | 48 | 43.8 / 54.8 | 77.9 | 21 % | 38 % |

**Peak current from the line resistance (2026-12-04, ESTIMATE).** Battery power = shaft power + 1.5 × Irms² × R_line, with Irms = torque / Kt (Kt per Arms, section 3). Copper cold (20 °C) and at 145 °C (× 1.49). Driver, iron and gear losses are left out, so the real current is a little higher. Speeds: the overload curve speed (RS04 50 rpm, M04 / CN manual p7-8, rated 40 N·m; RS06 100 rpm test speed) and the T-N curve (48 V curve less the 36 V or 42 V rule above).

| Case | Irms, A | 36 V, cold / hot, A | 42 V, cold / hot, A |
|---|---|---|---|
| RS04, 110 N·m (10 s on the overload curve), 50 rpm | 52.4 | 34.3 / 43.3 | 29.4 / 37.1 |
| RS04, 110 N·m, T-N speed (58 / 83 rpm) | 52.4 | 36.9 / 45.8 | 38.4 / 46.1 |
| RS04, 120 N·m (3 to 10 s), 50 rpm | 57.1 | 39.2 / 49.9 | 33.6 / 42.8 |
| RS04, 120 N·m, T-N speed (45 / 70 rpm) | 57.1 | 37.5 / 48.2 | 39.6 / 48.8 |
| RS06, 36 N·m (4 to 5 s), 100 rpm | 33.0 | 20.9 / 26.1 | 17.9 / 22.3 |
| RS06, 36 N·m, T-N speed (160 / 220 rpm) | 33.0 | 27.2 / 32.3 | 28.7 / 33.1 |
| RS02, 17 N·m, 100 rpm | 13.9 | 9.4 / 11.6 | 8.1 / 9.9 |
| RS02, 17 N·m, T-N speed (135 / 168 rpm; 36 V from the maker's 36 V curve) | 13.9 | 11.1 / 13.3 | 10.9 / 12.8 |
| RS03, 60 N·m, T-N speed (71 / 96 rpm; below the 100 rpm test speed) | 25.4 | 22.9 / 28.1 | 23.3 / 27.7 |
| Rated torque at the T-N speed, highest of 36 and 42 V, hot: RS02 6 N·m / RS03 20 N·m / RS06 11 N·m / RS04 40 N·m | 4.9 / 8.5 / 10.1 / 19.0 | 5.5 / 9.8 / 11.2 / 19.2 | 5.4 / 9.6 / 11.3 / 18.9 |

At 36 V the RS04 T-N limit at 120 N·m (45 rpm) is below 50 rpm, so the 49.9 A row cannot be reached; the highest reachable is 48.8 A (42 V, 70 rpm). The board files (pdn/motor_inputs.csv, `*_rated_dc`, `*_peak_dc`) take the highest reachable value per motor: RS02 5.5 / 13.3 A, RS03 9.8 / 28.1 A, RS06 11.3 / 33.1 A, RS04 19.2 / 48.8 A (rated / peak), each times 1.1 maker tolerance in the checks.

The board files used the **upper** values (RS04 77.9 A, RS06 49.4 A, times 1.1 maker tolerance = 85.7 A and 54.3 A). Those are 0.87 × the maximum phase current (90 and 57 Apk): the most a driver at full modulation could draw, which needs an efficiency of 21 % and 36 %. They are a ceiling, not an operating point. Against a 40 A 58 V ATO (Littelfuse TAC: 110 % holds at least 100 h, 135 % may open in 0.75 s): RS06 at 33.1 A or less holds by the sheet. RS04 at 110 N·m holds cold, or at 42 V (up to 38.4 A), but hot at 36 V it reaches 45.8 A (115 %), where the sheet gives no promise; at 120 N·m it reaches 49.9 A (125 %).

| Rated torque at the maker's **test speed** | 36 V lowest, A | 48 V lowest, A | Upper, A | Efficiency needed, 36 V / 48 V |
|---|---|---|---|---|
| RS02, 6 N·m at 100 rpm | 2.3 | 1.7 | 6.1 | 29 % / 22 % |
| RS06, 11 N·m at 100 rpm | 4.2 | 3.1 | 12.4 | 26 % / 19 % |
| RS03, 20 N·m at 100 rpm | 7.2 | 5.4 | 11.3 | 52 % / 39 % |
| RS04, 40 N·m at 50 rpm | 8.2 | 6.2 | 23.4 | 25 % / 19 % |

**Holding still** (no shaft power, so no efficiency to compare; driver loss left out):

| Torque held | RS02 | RS06 | RS03 | RS04 |
|---|---|---|---|---|
| Rated, 36 V / 48 V, cold, A | 0.56 / 0.42 | 0.98 / 0.73 | 1.37 / 1.03 | 2.43 / 1.82 |
| Peak, 36 V / 48 V, cold, A | 6.1 / 4.5 | 15.6 / 11.7 | 15.0 / 11.3 | 27.0 / 20.3 |

Hot is 1.41 times these. The upper value (0.87 × Apk) also applies but cannot be reached by a still motor. Standby adds 18 mA (RS02, RS06) or 40 mA (RS03, RS04) per motor, the maker's maximum.

### One robot, 36 V bus (motor lists from ROBOTS.md)

Supply current in amps. Logic boards and other loads are not included. **Not one of these numbers was measured.**

| | Agile quadruped (12 RS02) | Load quadruped (8 RS04 + 4 RS03) | Agile biped (4 RS03 + 8 RS06) | Load biped (6 RS04 + 4 RS03 + 2 RS02) |
|---|---|---|---|---|
| Idle, all on standby (maximum) | 0.22 | 0.48 | 0.30 | 0.44 |
| **Standing** (GUESS: every motor holds half its rated torque, still), cold to hot | 1.7 to 2.4 | 6.2 to 8.8 | 3.3 to 4.7 | 5.3 to 7.5 |
| All motors holding full rated torque, still, cold to hot | 6.7 to 9.5 | 25 to 35 | 13 to 19 | 21 to 30 |
| **Walking** (GUESS: every motor at half rated torque and half its 36 V speed, 70 % efficient) | 20 | 57 | 41 | 49 |
| **All at rated torque, at the top speed each can reach at 36 V**, lowest (cold) / lowest (hot) / upper | 62 / 65 / 73 | 184 / 194 / 232 | 127 / 133 / 144 | 158 / 167 / 197 |
| **Short peak, all at once, 36 V**, lowest (cold) / lowest (hot) / upper | 153 / 183 / 239 | 461 / 574 / 772 | 380 / 455 / 544 | 399 / 495 / 656 |

How to read it:
- Standing and walking are **guesses about how the robots move**, not facts about the motors. Ignore them for fuse sizing.
- "All at rated torque" means every motor working at its continuous limit at its top speed. A real robot does not do this, so treat it as a ceiling for steady current.
- "Short peak, all at once" is a worst case that no robot should need. It is there to show why a fuse must be based on measured current, not on peak torque. Peak torque lasts seconds at most (section 4).
- 70 % flat efficiency at top speed and rated torque would put RS02 and RS06 above their upper values (for example RS06 about 14.5 A against 12.4 A). So 70 % at top speed overstates those two.
- Regeneration can return current of the same size, limited by the same 0.87 × Apk while the driver controls the current.
- The 48 V speed figures in other files must not be used at 36 V.

## 11. What this means for our boards (facts only)

1. **240 Ω motors change the termination plan.** Our bus of 120 Ω line has a 77.6 Ω board end and a 240 Ω far plug, together 58.6 Ω. Motors with a 240 Ω resistor add to it: one gives 47 Ω, two 39 Ω, three 34 Ω. The chip's rated load is 45 to 65 Ω. Two or three of those motors on one bus are outside it. RS02 and RS03: read `can_status` first. RS04 and RS06: not stated.
2. **Plugs.** The motor plug is XT30 for all four, 15 A continuous and 30 A for 1 minute on our board connector's sheet. RS02, RS03 and RS06 stay under 15 A at rated torque and top speed. RS04 needs about 21 A there, and about 54 A for up to 10 s at peak torque. The check of each case is under "Current at one motor port" below.
3. **Motors trip at 60 V at once** on current firmware. The board's overvoltage cutoff (about 61 to 65 V, per our review) is above that. A 14S pack at 58.8 V leaves 1.2 V.
4. **The motor gives energy back in damping mode and quick stop, and has no stated brake.** The maker's bleeder turns on at 53.5 V in 48 V mode (30 A continuous). Our brake turns on at a voltage tied to the battery (pdn/CHANGES.md:188).
5. **Precharge.** The maker states no capacitance, so the 0.4 and 4 mF in our precharge simulation are unproven. On firmware before the fix in section 5, a slow rise in supply voltage could make the first enable fail.
6. **Precharge and standby load.** Twelve RS02 take up to 0.22 A standby; twelve of RS03/RS04 take up to 0.48 A, as our simulation uses.
7. **5 Mbps.** Nothing in the manuals confirms data rate settings, bus length or sample point. Treat it as untested on our motors.
8. **No CAN ground pin.** The motor's CAN has no isolation and no ground pin in its plug; the power ground is the reference.
9. **Phase amps are not board amps.** For a board fuse, use section 10, then measure.
10. **A software cap can help, not replace a fuse.** To keep one motor's battery current under 15 A, hold phase current under about 17 Apk (0.87 × 17.3 = 15). That is below rated current on RS04 (27 Apk). Check that the mode you use obeys the limit.
11. **Braking sends the same size of current back.** While the driver controls the current, the 0.87 rule also limits what one motor can push into the bus. It does not cover a motor spun so fast that its own voltage is above the bus (section 6).

### Current at one motor port (2026-12-06)

Each XT30 outlet on the leg breakout feeds one motor. This subsection compares the current of one motor with the ratings of the board-mount plug, using the margin rule D3 in `DECISIONS.md`: the analysed worst-case current against the maker's rating, with 10 to 20 % margin.

**Maker data used.** The RS04 manuals and the RS series spec sheet give phase currents only: 27 Apk rated and 90 Apk maximum, each ±10 %. They also give the torque constant (2.1 N·m per Arms), the line resistance (0.16 Ω ±10 %), the 48 V speed at 120 N·m (95 rpm), and the time allowed at overload (120 N·m for 3 s in the manual or 10 s in the spec sheet; 110 N·m for 10 s in the manual). No maker document gives battery current, fuse size or plug current (sources: section 2; M04 p7-9, S p23-24).

**Battery current of one motor.** Battery power is shaft power plus winding loss, 1.5 × Irms² × R_line, with Irms = torque / torque constant, the windings at 145 °C and the higher of 36 V and 42 V (section 10, "Peak current from the line resistance"). Driver, iron and gear losses are left out. The board files multiply each value by 1.1 for the maker's ±10 % tolerance (`pdn/motor_inputs.csv`).

| Motor | Rated torque at top speed, A | With 1.1 tolerance, A | Peak torque, A | With 1.1 tolerance, A | Time allowed at peak torque |
|---|---|---|---|---|---|
| RS02 | 5.5 | 6.1 | 13.3 | 14.6 | 9 to 10 s at 17 N·m |
| RS03 | 9.8 | 10.8 | 28.1 | 30.9 | 13 s at 60 N·m |
| RS06 | 11.3 | 12.4 | 33.1 | 36.4 | 4 to 5 s at 36 N·m |
| RS04 | 19.2 | 21.1 | 48.8 | 53.7 | 3 s (manual) or 10 s (spec sheet) at 120 N·m |

The RS04 peak row is a ceiling: the motor's own peak torque, held for the longest time either maker document allows, with hot windings. Decision D42 requires the board parts to carry it. Walking draws far less: D79 sets the main path of a load robot at 60 A continuous for all twelve motors. For comparison, the maker's own power distribution board rates each motor branch at 20 A, 40 A peak, with an 80 A software trip after 30 ms (`EN_Power_supply_board_instructionsV1.3`, section 3, items 4 and 5).

**Plug ratings.** Board-mount parts carry less than the cable-mount ratings usually quoted for the same family.

| Plug | Continuous | Short time | Source | Status |
|---|---|---|---|---|
| XT30PW and XT30PW(2+2), board mount (our outlets) | 15 A | 30 A for 1 minute | Amass drawing for the fitted parts (LCSC C2913282, C431092, C19268030) | read from the drawing |
| XT30PW(2+2), catalogue | 20 A maximum, 16 AWG, rise under 85 °C | not given | Amass catalogue | read |
| XT30APW, the plug on the RS03 and RS04 motor | 20 A maximum, rise under 85 °C | not given | Amass catalogue | read |
| XT60PW, board mount | 30 A | not read | JLC listing of XT60PW-F | listing only; `pdn/CHANGES.md` records 35 A from an earlier sheet reading |
| XT90PW, board mount | 30 A | 60 A pulse | JLC listing (C3040689, C3040690); one retailer page | listing only |
| XT90 and XT90H, cable mount | 40 to 45 A | 90 A | Amass classic data as quoted by retailers | not read on a maker sheet |

**Continuous check.**
- RS02: 6.1 A against 15 A, 2.5 times. RS03: 10.8 A, 1.4 times. RS06: 12.4 A, 1.2 times. All pass D3.
- RS04: 21.1 A against 15 A, 0.71 of the margin D3 needs. Contact heat goes with current squared, so the plug would run at about twice the temperature rise the drawing allows. Against the catalogue's 20 A it is 1.05 times over. The maker fits an XT30APW on the RS04's own lead, rated 20 A in the same catalogue, so the motor's own plug carries this current too.

**Burst check.** The plug and its wires heat with a thermal time constant τ. The drawing's two ratings fix τ if both end at the same temperature rise ΔT: 15 A forever gives ΔT, and 30 A for 60 s gives (30/15)² × (1 − e^(−60/τ)) × ΔT = ΔT, so τ = 60 / ln(4/3) ≈ 209 s. A burst of current I for t seconds, starting from a steady current I0, stays within ΔT when

(I0/15)² + ((I/15)² − (I0/15)²) × (1 − e^(−t/τ)) ≤ 1.

For a 10 s burst (1 − e^(−10/209) = 0.047):

| Steady current before the burst | Largest 10 s burst that stays within the rated rise |
|---|---|
| 0 A | 69 A |
| 6 A | 64 A |
| 10 A | 52.6 A |
| 15 A | 15 A (no headroom) |

RS04's 53.7 A for 10 s fits when the motor was drawing less than about 9.7 A before the burst. A 3 s burst after 10 A steady may reach 94 A. Confidence is moderate: the model has one time constant, and the reading that both drawing ratings end at the same rise is our assumption; the drawing does not state it.

**Result.**
- XT30 outlets suit RS02, RS03 and RS06 at every current the motors can draw.
- For RS04, peak bursts fit the plug's short-time rating unless they follow long running near 15 A or more. Rated torque at top speed held for minutes (21.1 A) exceeds the drawing's continuous rating and roughly matches the catalogue rating.
- Open bench test: plug temperature at 21 A steady, and at 54 A for 10 s after 10 A steady, on the board XT30(2+2) with 12 AWG wire (`pdn/CHANGES.md`, RS04 rows).
- The outlet fuse, not the plug, sets the RS04 limit first: the 40 A blade carries 53.7 A at 134 % of its rating, where the Littelfuse TAC sheet promises nothing (P16, D68).

**Breakout link current.** Each breakout board feeds six motors (D77). Tinfox carries twelve RS06 (2026-12-08), so one breakout would carry about 6 × 11.6 = 70 A with every motor at rated torque and top speed at once (section 10, 36 V row); that is a ceiling no gait reaches, not a design case. The breakout is sized, like the load robots, to D79's 30 A continuous per breakout and 50 A for 10 s. Load robots carry 30 A continuous per breakout (half of D79's 60 A main path) and 50 A for 10 s. A board-mount XT90 (30 A) does not cover either ceiling. A cable-mount XT90 in the link harness, with the board keeping its M5 posts, would cover both if its 45 A rating is confirmed on the maker's sheet (open).

## 12. Conflicts with our files

Right / wrong / not supported by the maker.

| File and line | Says | Verdict |
|---|---|---|
| source/architecture-v8.6.md:26 | "verified against ... p38" | Partly wrong. S p38 says 15-60 V for all, RS03 20 N·m and 900 g |
| architecture-v8.6.md:30 | RS02 24-60 V, 6/17 N·m, 7/23 Apk, XT30PB(2+2) | Right, except S gives 7 N·m and 15-60 V |
| architecture-v8.6.md:31 | RS06 14.3/57 Apk, 15-60 V | Right |
| architecture-v8.6.md:32 | RS03 12/43 Apk, 15-60 V | 43 right. 12 is the driver table; manual load current is 13. 15-60 V is S only; manual says 24-60 |
| architecture-v8.6.md:33 | RS04 27/90 Apk, 15-60 V, 40/120 | Currents and torque right (345×345 plate). Voltage: S only, manual 24-60 |
| architecture-v8.6.md:32-33 | "GH1.25 1: Brown CAN_L, 2: Blue CAN_H" | Pin numbers not supported. Colours come from the RS04 cable drawing only |
| architecture-v8.6.md:30-33 | CAN-FD "5 Mbps BRS" on all four | BRS not supported. CAN-FD is a separate manual; our motors' variant is unknown |
| architecture-v8.6.md:36 | "Section 3.4" and "saved to flash" | Wrong section (it is 4.1 type 23). Takes effect after a power cycle. `motor_baud` 0x2009 is right for CAN-FD (RS02, RS03, RS04; RS06 names it `baud`) |
| architecture-v8.6.md:37 | "1 Mbps nominal arbitration, BRS=1" | Not supported. Speed codes 05-08 and 01 are right (Chinese CAN-FD manuals); English disagree |
| architecture-v8.6.md:32-33, 139-142 | 30 A on XT30 ports, 60 A on XT60 trunks | Not supported for 30 A: 15 A continuous, 30 A for 1 minute. No maker support for 60 A at a motor plug |
| architecture-v8.6.md:97 | "all 65 RobStride actuators" in precharge | Not supported: capacitance not given |
| architecture-v8.6.md:108 | 60.0 V motor maximum | Right |
| architecture-v8.6.md:209 | all 4 verified at 5 Mbps | Manual claim only; not tested |
| pdn/connections.csv:419-450 | "30A Power +" | 30 A continuous not supported |
| pdn/CHANGES.md:183 and reference_single_board/CHANGES.md:261 | 108/100/70/101 A at 36 V, 70 % | **Mixed speeds.** RS02 uses 365 rpm (its 48 V speed; at 36 V it reaches about 265). RS03/RS04/RS06 use the 100/50/100 rpm test speeds. All at test speed, 70 %: 12 RS02 = 30 A. Use the robot table in section 10 instead. All at the 48 V top speed (not reachable at 36 V): 12 RS02 109 A, 8 RS04 + 4 RS03 307 A, 4 RS03 + 8 RS06 218 A, 6 RS04 + 4 RS03 + 2 RS02 264 A. All **ESTIMATE**, none measured |
| pdn/CHANGES.md:188 | 60 V motor limit, charge to 57.5 V | 60 V right |
| pdn/switch_ratings.csv (J_LIMB_XT30) | "15 A, 30 A 1 minute" | Matches its sheet. Amass catalogue says 20 A MAX |
| logic/sim_can.py:4-5 | 50 pF per motor, 0.05 m stubs, no motor resistors | 50 pF, stubs and motor count not supported; resistor ignored, and early RS02/RS03 have 240 Ω |
| logic/CHANGES.md:511, 595, 688 (these lines move; the file is being edited) | 5 Mbps not confirmed; motor resistor "not verified" | Right to doubt. Now known: early RS02/RS03 have 240 Ω, later none |
| CAPABILITIES.md:43 | RS02 needs 24 V | Manual 24 V, S 15 V |
| CAPABILITIES.md:176-179 | rated/peak currents | Values right; all phase Apk (line 177 and 178 use the 15-60 V from S) |
| CAPABILITIES.md:68 | overvoltage cutoff protects the switch but not a 60 V motor | Agrees; motor trips at 60 V |
| ROBOTS.md | no motor ratings to check | Its "peak currents" warning is right to keep |
| pdn/motor_inputs.csv | RS02 6, RS03 20, RS04 40, RS06 11 N·m; 100/100/50/100 rpm; 60 V trip | Right for the manuals. Efficiency 0.7, capacitance 4 mF: guesses, not supported. Standby 0.48 A is 12 × 40 mA, the maker maximum |
| DECISIONS.md | no motor ratings; D1a (30 to 58.8 V) | 58.8 V is inside 60 V but close |
| tinfox/model/README.md:121, tinfox/proposals/sculpted/model/README.md:139 | 12 RS02 = 4.86 kg (405 g each) | Right for M02. S says 418 g (5.02 kg); English 380 g |
| tinfox/model/README.md:147, sculpted README.md:165 | 6 and 17 N·m, 260×280 plate | Right. S says 7 N·m on 150×150 |
| tinfox/proposals/sculpted/model/fusion_native/source/family_schema.py:33 | Ø78.5 and depth 45.4 | Close to SITE (45.5). The drawing has 41.5 for the body alone |
| Planning values (phase Apk) 7/23, 14.3/57, 12-13/43, 27/90; torque 6/17, 11/36, 20/60, 40/120 | | Right. RS02 also listed 7; RS03 also 21 |
| Planning value RS03 mass 880 or 900 g | | Both printed: 880 manual and SITE, 900 S p38, 928 S p19 |

## 13. Not found, and what to measure

**Not found after reading all the manuals listed in section 2:** input capacitance, inrush, reverse polarity, fuse, cable gauge, CAN ground and isolation, termination in RS04 and RS06, bus length and sample point at 5 Mbps, DC current under load, efficiency, backlash, whether a motor restarts by itself after a voltage trip, how to tell CAN from CAN-FD hardware, daisy-chain rules, which hardware variant is in a motor. No 30-42 V speed data except RS02.

**Simple safe tests.** One motor, held in a vise, output shaft free. Use a current-limited bench supply, about 2 A, 24 V first, with an ammeter and a fuse. Keep people clear of the output.

1. **CAN resistor:** power off, measure CAN_H to CAN_L with a meter. About 240 Ω means a resistor. Also read `can_status`.
2. **Version:** read the motor's firmware version and whether it answers at 5 Mbps, with a USB adapter.
3. **Capacitance:** charge the motor to 5 V (too low for it to run) through a known resistor (100 Ω) and record the rise on an oscilloscope. C = time to reach 63 % / R. Repeat with 220 Ω; the two answers must agree. Discharge through the resistor before touching.
4. **Standby current:** powered on at 24, 36, 42 and 48 V, read the supply ammeter.
5. **Bus current under load:** press a short lever on the output against a fixed scale, behind a guard. Start at 10 % of rated torque and raise it in steps. Log supply volts and amps. Compare with section 10.
6. **Regeneration:** put a diode after the 36 V supply, then a bleeder resistor and capacitor on the motor side. Turn on damping mode and turn the output slowly by hand. Log the voltage (and `VBUS`). Stop at 50 V.
7. **Damping when unpowered:** turn the output by hand and feel the drag; set `damper`=1 and compare.
8. **Plug heat:** at 5 A, then 10 A for 10 minutes, touch-check the XT30 with an IR thermometer.

Do tests 1 and 2 first. Do not use a battery for any of these tests.
