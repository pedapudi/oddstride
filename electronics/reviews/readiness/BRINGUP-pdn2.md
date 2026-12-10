# pdn2 bring-up plan

This plan powers one stage at a time. Expected values come from `pdn2/DECISIONS.md` (P21, P27, P35, P45) and `POWER-SEQUENCE.md`. Do not start until the U_BUCK land-pattern fix (pdn2-findings.md finding 1) is in the ordered board.

## Equipment
- Bench supply A: 0–60 V, current-limited. This is VBAT_AUX.
- Bench supply B: 5 V, 50 mA limit. This is +5V_LINK, and AUX_EN through a switch.
- Bench supply C: 3.3 V, 20 mA limit. This is +3V3_TELEM.
- An electronic load, a 4-channel scope, a DMM, and an I2C adapter that works at 3.3 V and 5 V.
- Plugs and leads:
  - An XT30(2+2)-F lead for J_LINK_PWR: pin 1 +, pin 2 -, pins 3 and 4 not needed on pdn2.
  - A GH 5-pin lead for J_LINK_SIG: 1 AUX_EN, 2 GND, 3 SDA, 4 SCL, 5 +5V.
  - A GH 4-pin lead for J_PDN_TELEM_QWIIC: 2 3V3, 3 SDA, 4 SCL; pin 1 is open on pdn2.
  - Two XT30 male leads for the outputs.
- I2C pull-ups for the bench: 2.2 kΩ to 3.3 V on PDN_I2C (the logic board supplies these in the robot), and 4.7 kΩ to 5 V on the J_LINK_SIG SDA/SCL (the motor core supplies these in the robot).

## Cautions on the link signal plug (J_LINK_SIG)
- **Logic board on USB alone, pdn2 unpowered: unplug J_LINK_SIG** (or the telemetry GH, J_PDN_TELEM_QWIIC). The BSS138 shifters' gates sit on +3V3_TELEM and their link-side pull-ups on the motor core's unpowered +5V_LINK, so the body diodes conduct from the 3.3 V side. The bus is then not held low but divided to about 2.25-2.5 V, at or below the ESP32-S3 and TMP1075 input-high levels, so transfers fail at random. About 0.5 mA per line flows into the core's 5 V rail; nothing is damaged. This cannot happen in the robot, where the logic board takes its power from pdn2. (Neon pin review R6, checked 2026-12-09.)
- **A pack on J_LINK_PWR: unplug the battery before J_LINK_SIG.** With only J_LINK_SIG pulled on a live 14S pack (58.8 V), BUCK_EN rests at about 0.39-0.44 V through R_VBAT_UV_H and R_BUCK_EN_PD, around the LM5146's 0.42 V shutdown threshold (typical only). The buck does not switch (enable needs 1.164 V), but it may sit in standby at up to 2 mA, 0.12 W from the pack. Nothing is damaged. (Neon pin review R7.)

## Probe points
There are no test pads except TP_12V_LOGIC and TP_GND. Probe these part pads:

| Net | Where |
|---|---|
| VBAT_AUX | C_BUCK_IN + leg, or J_LINK_PWR pin 1 |
| BUCK_RAW | C_RAW_1/2/3 square (+) leg, or C_RAW_HF |
| +12V_SUP | C_12V_1 or C_12V_2 pad 1, or the R_LED_12V top pad |
| +12V_LOGIC | TP_12V_LOGIC |
| +12V_EXT | J_PDN_EXT_XT30 pad 1 (east contact) |
| BUCK_SW | Q_BUCK_LS drain tab edge, or L_BUCK pad 1 |
| BUCK_VCC | C_BUCK_VCC pad 1 |
| BUCK_SS | C_BUCK_SS pad 1 |
| BUCK_EN | TP_BUCK_EN (pad marked EN), or R_BUCK_EN_PD pad 1 |
| OVP_INP | TP_OVP_INP (pad marked INP), or R_OVP_INP_PU pad 2 |
| OVP_GATE | R_OVP_DAMP pad 1 |
| CUT_REF | R_STOP_REF pad 1 |
| CMP_THRESHOLD | R_STOP_GND pad 1 |
| VBAT_UV_SENSE | R_VBAT_UV_B pad 1 |
| USBC_EN | R_USBC_EN_B pad 1 |
| FAN_EN | C_FAN_EN pad 1 |

## 0. Unpowered checks
1. Inspect U_BUCK, the two TPS259827 parts and U_OVP under magnification for bridges. Check pin 1 orientation on every IC, LED_12V and D_*.
2. Check that the C_RAW/C_BUCK_IN + marks match the silk.
   - **12V EXT XT30PW-F, before soldering it.** Set J_PDN_EXT_XT30 in its holes. The + moulded on the flange face that sits on the board must be at the east contact, under the + silk. The board takes this from listing photos (about 80 % sure). If the moulded + is at the west contact, stop: the outlet would feed leads reversed. Mark the outlet with the true polarity and report it before any lead is built.
   - **Umbilical XT30PW-F (J_UMBILICAL_PDN).** Same part and footprint as 12V EXT since 2026-12-09: the + moulded on the flange must sit at the east contact, under the + silk. The logic board's inlet follows the moulded marks too, so a stock + to + XT30 lead joins the two boards and any XT30 lead plugged into either outlet sees the same polarity.
3. Measure resistance to GND:
   - VBAT_AUX: more than 100 kΩ. It falls to about 150 kΩ through R_VBAT_UV_T + R_VBAT_UV_B, so read the meter after the bank charges.
   - BUCK_RAW: about 15 kΩ. Of that, 30 kΩ is the FB divider in parallel with the 178 kΩ OV divider.
   - +12V_SUP, +12V_LOGIC, +12V_EXT: more than 10 kΩ. +12V_SUP shows the 122 kΩ EN dividers and the LED string.
   - BUCK_SW to GND and BUCK_SW to VBAT_AUX: no short, in both meter polarities.
   - BUCK_VCC to GND: not shorted.

## 1. Comparator and reference only (+5V_LINK)
Apply supply B to J_LINK_SIG pin 5 with pin 2 as ground. Leave AUX_EN open.
- Current: about 3–4 mA. The LM4040 takes (5 - 2.5)/1.2k = 2.1 mA, the LM2903B about 1 mA, and the R_OVP_INP_PU path up to 0.5 mA.
- CUT_REF: 2.50 V ±0.1 %.
- CMP_THRESHOLD: 2.115 V (2.5 × 28/33.1).
- OVP_INP: about 5 V. BUCK_RAW = 0, so OUT1 is off.
- VBAT_UV_SENSE: 0. BUCK_EN: about 0 V, because OUT2 pulls it low.

## 2. Battery feed, buck held off
Set supply A to 30 V with a 0.2 A limit. Ramp at 2 V/ms or slower (P35). Connect it through the J_LINK_PWR lead. Keep supply B on and AUX_EN low.
- Input current: below 1 mA. That is the dividers (about 0.2 mA) plus the LM5146 shutdown current plus the TPS48111 1.6 µA.
- VBAT_UV_SENSE: 2.39 V at 30 V. BUCK_EN: about 0 V (AUX_EN low, 47k pull-down).
- BUCK_RAW, +12V_SUP and BUCK_SW: 0 V.

## 3. UVLO window
Connect AUX_EN to 5 V through the lead. BUCK_EN then follows AUX_EN through 1k and 47k: about 4.9 V when enabled. Set supply A to 20 V and a 0.5 A limit, with no load on either outlet.
1. At 20 V, BUCK_EN must stay low (UVLO).
2. Raise slowly. BUCK_EN should go high at **27.16 V nominal** (P45), and the buck starts (step 4).
3. Lower slowly. BUCK_EN should fall at **25.91 V nominal**.
4. Record both thresholds.

## 4. Buck, no load
VBAT_AUX 30 V, 1 A limit, AUX_EN high.
- **BUCK_SS:** ramps over about 8 ms (P27: 4.95–12.25 ms calculated).
- **BUCK_RAW:** **12.0 V** (0.8 V × (1 + 28k/2k)).
- **BUCK_VCC:** 7.5 V from the internal LDO before the switch closes, then 11.1–12.2 V through D_GATE_BIAS (P39).
- **BUCK_SW:** on the scope it switches at **about 240 kHz** (D107, P46: 239.8 kHz). At light load it runs in diode emulation (SYNCIN low), so expect skipped or DCM pulses. Check the ring on the rising edge: it must stay well below the 100 V rating.
- **Input current:** no-load, tens of mA. Above 0.2 A, stop and look for a fault.

## 5. Output disconnect and eFuses, no load
This happens in the same power-up as step 4.
- **OVP_GATE:** rises to about +12V_SUP + 12 V, slowed by C_OVP_SLEW.
- **+12V_SUP:** follows BUCK_RAW to about 12.0 V, and LED_12V lights.
- **+12V_LOGIC** (TP_12V_LOGIC): comes up about 0.3 s after +12V_SUP. FAN_EN delays it: 22 µF × 18 kΩ to 1.2 V.
- **+12V_EXT** (J_PDN_EXT_XT30 pad 1): comes up after USBC_EN reaches 1.2 V (about 2.2 V final), about 0.15 s after +12V_SUP starts to rise (10 µF × 18 kΩ, since 2026-12-09; at least 67 ms at the fast corner). It must come up after +12V_SUP has finished its ramp, never during it: scope USBC_EN and +12V_SUP together and record both times.
- Check the polarity at both XT30 outlets with a meter: at 12V EXT the lead's + (moulded mark) must read +12 V; at the umbilical, the stock lead's + (moulded mark) must read +12 V at its far end, the same as at 12V EXT. This is the finding 2 check.

## 6. Overvoltage comparator, statically
1. Turn AUX_EN low and supply A off. Keep supply B on.
2. Feed BUCK_RAW from a third current-limited supply at 0.2 A, on a C_RAW + leg.
   - D_RAW_CLAMP back-feeds VBAT_AUX to about BUCK_RAW - 0.5 V. That is harmless, and it keeps UVLO asserted, so the buck stays off.
3. Raise from 12 V. **OVP_INP must fall low between 12.89 and 14.02 V** (P45, with the LM4040A's 0.75 % tolerance). Record the trip voltage.
4. Lower the supply again. OVP_INP must return high.

## 7. I2C and the thermal shed
1. Apply supply C (3.3 V) to J_PDN_TELEM_QWIIC pin 2, and fit the bench pull-ups on both sides. Repeat steps 4 and 5 to power the board.
2. Scan the 3.3 V side: the TMP1075 answers at **0x4A**. The Device ID register 0Fh reads **7500h**, the temperature register about room temperature, THIGH (03h) 5000h = 80 °C and TLOW (02h) 4B00h = 75 °C.
3. Repeat the scan from the 5 V side (J_LINK_SIG pins 3 and 4). It must reach 0x4A through the BSS138 pair. Scope a 100 kHz transfer on both sides: the low level must be below 0.4 V and the rise time within spec at the fitted pull-ups (P23).
4. Write THIGH = TLOW = -128 °C (8000h). USBC_EN must go low, +12V_EXT must drop to 0, and +12V_LOGIC must stay up. This is the P28 shutdown path. ALERT discharges the 10 µF C_USBC_EN through the 1 kΩ R_TEMP_ALERT, so USBC_EN falls below 1.08 V about 10 ms after ALERT asserts (time constant 9.5 ms) and settles near 0.5 V.
5. Restore THIGH = 92 °C and TLOW = 87 °C. +12V_EXT must return, about 0.15 s later.
6. Remove supply C. The 5 V-side bus must stay free, with the FETs off.

## 8. Load steps and limits
Raise supply A's limit to 7 A at 30 V. The output stage is 150 W, about 5.8 A in at 30 V.
1. **Logic outlet, at J_UMBILICAL_PDN:** load 1 A, 5 A, then 8 A. +12V_LOGIC must hold within the load-step droop (P44). Check SW, the inductor and the MOSFET temperatures with an IR camera, and record the TMP1075 reading.
2. **12V EXT:** load 1 A, then 5 A.
3. **Trips:**
   - Logic outlet: raise the load. The eFuse trips between **8.5 and 10.8 A** and retries after the RETRY_DLY time.
   - 12V EXT: trips between **5.9 and 7.7 A**.
   - Scope each outlet's OUT (the eFuse side, against board ground) for the negative spike when a short at the far end of a representative lead (the L2 run, about 1 µH) hits the fast trip. D_LOGIC_OUT and D_EXT_CLAMP (both SS210 since 2026-12-09) then carry about 20-25 A for about 12 µs. TPS25982 OUT is rated to -0.8 V (SLVSEI3D 6.1), and by extrapolation from the diode's 2 A rating no Schottky of this size holds that at 25 A, so a dip below -0.8 V lasting microseconds is expected. Record the minimum and its width, and check that the eFuse still works after ten such trips (Neon pin review R5).
4. **Combined load, optional:** load both outlets above 12.5 A in total. The buck valley limit (P45: 12.51 A minimum average at 30 V) makes it hiccup. Confirm it recovers when the load drops.
5. **Repeat at 42 V**, and briefly at 58.8 V with the full load (P21 envelope). Monitor the Q_BUCK_HS case temperature against the P38 target.

## 9. Link-plug behaviour
- Pull the GH J_LINK_SIG while the board is loaded. BUCK_EN and OVP_INP fall, and all 12 V outputs turn off. There must be no restart until the plug is back and AUX_EN is high again.
- Reconnect at 30 V with the ramp limited as in step 2. Confirm the start current stays under the P27 limit: at most 2.80 A raw-bank charging current, measured on supply A.

## 10. Predictions from the scenario simulations

These values come from `electronics/sim/scenarios/pdn2_line.py`; the method and its validation are in `electronics/sim/scenarios/REPORT.md`. They were written before any board existed. A result outside the stated range means the model is wrong in the way the last column says.

| # | Prediction | How to measure | A result that means the model is wrong |
|---|---|---|---|
| L1 | **Line step.** Step VBAT_PROT from 30 V to 36 V in under 100 µs with a 12.5 A load. The raw 12 V rail rises by less than 55 mV, and the overvoltage comparator does not trip. | AC-coupled probe on the raw-rail test point at 20 mV/div, triggered on the input step. Use a second supply switched in through a MOSFET or diode-OR. | A rise over 100 mV. The LM5146's feed-forward then lags the input by more than one switching period, which is our assumption; TI does not publish the lag. |
| L2 | **Load step 0 to 12.5 A** at 36 V. The protected rail dips by 48 mV/A or less, about 600 mV at most, and recovers within about 50 µs. | Electronic load in fast step mode, AC-coupled probe on +12V_LOGIC. | A deeper dip, or a ringing recovery. Either means the loop model in `pdn2/buck_loop.py` is wrong. Against TI's measured curves the model overstates the dip by 13–27 %, so a measured dip near 80 % of the prediction is expected. |
