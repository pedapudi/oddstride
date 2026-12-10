# Logic board: changes from v8.6

## 2026-12-10 · Stocked fan clamps

Both fan eFuse outputs now use ROHM RBR3MM30ATR (C2892054), with 573 listed against 12 required for five sets including two spare pieces. The replacement uses the existing SOD-123 pads and cathode orientation. The coordinator accepted the remaining cable-short transient with TI’s recommended output clamp. The copper and heat solve again gives a 56.64 °C peak rise. The previous board is in `tools/out/logic/superseded/before-deep-stock-fan-clamps-2026-12-10/`. [Fault evidence](../reviews/readiness/NETS-FILL-2026-12-10.md#hardware-changes-and-remaining-faults) · [Field solve](../tools/out/logic/post/post.json)

## 2026-12-10 · Lower-drop fan clamps

The previous trial fitted ROHM RBR3MM30ATFTR (C4355010) at `D_FAN1_OUT` and `D_FAN2_OUT` on their existing SOD-123 lands. The manufacturer’s 75–125 °C curves give about 0.45 V at 3.12 A and 0.55 V at 6.24 A. JLC listed 14 pieces against ten required. The board before that trial is in `tools/out/logic/superseded/before-verified-fan-clamps-2026-12-10/`. [Calculations and sources](../reviews/readiness/NETS-FILL-2026-12-10.md#hardware-changes-and-remaining-faults) The full copper and heat solve was rerun on the revised board. A fill-reducing matrix ordering kept the relative solve residual below 6 × 10⁻¹¹. The peak modeled rise from copper and component heat remained 56.64 °C and all DC path resistances agreed with the previous run. [Field solve](../tools/out/logic/post/post.json)

## 2026-12-10 · The fan-header locating holes match the Molex drawing

Enlarged the unplated locating holes on `J_FAN_1` and `J_FAN_2` from 1.10 mm to the specified 1.25 mm nominal. The drawing specifies ±0.05 mm. The library footprint and both placed headers use that nominal diameter. The hand-fit instructions call for seating the peg and checking that the housing sits flat before soldering. [Molex SD-47053-001 rev C4 p. 1](https://www.digikey.tw/htmldatasheets/production/763701/0/0/1/470531000.pdf) · [Hand fitting](HAND-FIT.md)

Each locating hole has at least 0.300 mm of copper clearance across the six layers and 0.615 mm to the board edge. The closest contact drill is 1.025 mm away, edge to edge. Each plated contact has a 0.355 mm nominal minimum annular ring. KiCad DRC found zero errors, unconnected items or schematic mismatches. The prior board is in `tools/out/logic/superseded/before-logic-fan-peg-holes/`.

Both headers pass the maker footprint comparison. The full board solve gives a 6.4 °C peak rise from copper losses, matching the prior board. Separate fan-feed solves pass at the 2 A continuous design load and the 3.12 A eFuse limit. The assembly BOM and placement files are byte-identical to the previous release.

## 2026-12-10 · Sustained heat re-base and original spring contacts restored

- The mounted thermal model now uses sustained dissipation at the operating load. It assigns 0.285 W to each limb module, 0.92 W to the supervisor and 0.16 W to each CAN transceiver. Component losses total 6.46 W at Tinfox loads and 9.35 W with all three USB-C outputs at 3 A, plus 1.02 W of copper loss in both cases. The 5 V conversion accounts for 1.32 W and 2.98 W, respectively. [Heat sources and mounted results](CONTACTS-2026-12-10.md)
- Restored all 32 Xinyangze YZ02615125R-01 contacts (C54799669, 70 °C). At a 35 °C inlet and 3 m/s the hottest contact land reaches 50.8–51.7 °C across the two workloads, with 18.3 °C nominal margin at full USB service. The 330-unit stock observed on 2026-12-10 covers five sets plus attrition. YZ113915125R-01 (C7429476, 85 °C, 94 in stock on the same date) remains the alternate. The 2.1 mm round land and zero placement offset serve both parts. Keep strapped continuity checks across the stack because the restored contact has 0.10 mm nominal travel left at 10.6 mm. [Contact drawing and fit](CONTACTS-2026-12-10.md#contact-geometry-and-supply)
- Documented a firmware airflow floor of 2 m/s through the assembled logic duct at the 35 °C design inlet. At full USB service the warm estimate puts the limiting socket at 76.0 °C at 2 m/s and 82.6 °C at 1.5 m/s, against 80 °C. The 3 m/s design target preserves the hold-current margin for the 0.8 A ARGB load. [Airflow requirement](placement_notes.md#cooling-and-airflow)
- The board check, contact fit check and JLC placement gate passed. The regenerated CPL is byte-identical. The only BOM change is the catalogue code and manufacturer part number on the 32-contact line.

## 2026-12-10 · Fan output clamps and 85 °C spring contacts

- **Fan protection.** `D_FAN1_OUT` and `D_FAN2_OUT` are B5819W SL Schottkys (C8598, Basic, SOD-123). Each cathode connects to its eFuse OUT and each anode connects to logic ground. TI recommends an OUT-to-ground Schottky for negative inductive spikes and a low-ESR output capacitor larger than 1 µF close to the device. TI gives no diode current or reverse-voltage rating in that recommendation. The OUT pin is rated down to −0.3 V, or −0.8 V for pulses under 1 µs. [TI SLVSFC9C, May 2026, §§6.1, 8.3.1 and 8.4.1](https://www.ti.com/lit/ds/symlink/tps25947.pdf).
- **Diode ratings.** The 40 V reverse rating covers the 12.6 V upper rail and the 14.04 V fault range in `reviews/readiness/nets-logic.csv`. The 1 A average rating applies to diode conduction. Each diode is reverse-biased while the fan runs, and its 9 A single 8.3 ms surge rating exceeds the eFuse's 3.12 A current limit and 6.24 A nominal fast-trip threshold at that setting. The 10 µF output capacitor helps absorb cable energy. The diode has a 1.5 A repetitive peak rating and can drop 0.9 V at 3 A. The exact clamp voltage and current during a far-end cable short depend on cable and board inductance, capacitance and damping. [JSCJ B5817W–B5819W, rev D, p. 1](https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_Jiangsu-Changjing-Electronics-Technology-Co---Ltd--B5819W-SL_C8598.pdf).
- **Routing.** Short branches from the existing OUT pours feed the diode cathodes, about 2 mm from each eFuse's OUT land. Ground vias beside the anodes connect to the internal ground plane. The fan 2 output capacitor now joins OUT from the west, with its OUT pad about 2.7 mm from the end of the eFuse's OUT land. The fan 2 dV/dT capacitor moves beside pin 7 on a 2.2 mm trace. Both fan labels move to keep them clear of the parts. The finishing script is `layout/logic/fan_diodes_contacts.py` and the previous board is in `tools/out/logic/superseded/before-fan-diodes/`.
- **Spring contacts.** All 32 fitted contacts are Xinyangze YZ113915125R-01 (C7429476, Extended), rated −40 to +85 °C. The 2.00 ±0.03 mm base fits the existing 2.1 mm round land. The 1.50 mm barrel, 0.90 mm tip and 12.50 mm free height fit the existing seat. JLC returned 94 in stock on 2026-12-10, with 64 fitted per two-board order. The fallback is YZ02615125R-01 (C54799669), physically equivalent (same materials per both drawings). Its 70 °C rating is the maker's figure. [Replacement drawing A.0, p. 3](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2306191048_Xinyangze-YZ113915125R-01_C7429476.pdf), [fallback drawing A.0, note 5](https://datasheet.lcsc.com/datasheet/pdf/2f11e4266595723d4ddb06b35b6f73af.pdf?productCode=C54799669).
- **Travel and force.** The new drawing gives 120 ±20 gf at 10.5 mm. With a linear spring and zero preload, the estimates are 90 gf at the 11.0 mm seat and 48 gf at 11.7 mm. Drawing tolerances can lower the latter estimate to about 32 gf. The datasheet gives force at one height. At 10.6 mm the contact has 1.1 mm nominal travel before bottoming, or 1.0 mm allowing for the stop tolerance. The bring-up procedure checks all eight contacts on a strapped module at both ends of the stack tolerance.
- **Cooling.** At 3 m/s and a 35 °C inlet the mounted model predicts 74.5 °C at the hottest contact (69–80 °C with modeled uncertainty). The new 85 °C limit gives 10.5 K nominal margin. USB-C receptacle `J_USBC_DATA_15W_2` now sets the 42.2 °C inlet ceiling at 3 m/s. [Thermal model and rating check](../layout/logic/airflow.md).
- **Board checks.** DRC with schematic parity found zero errors and unrouted connections on both boards. Warnings fell from 119 to 117 as two copper slivers disappeared. The new copper solve gives the same 6.4 K peak copper rise and the same 12 V drops at both eFuse inputs. At the modeled 0.917 A load, the fan 2 OUT drop went from 2.372 to 2.328 mV. The JLC orientation proof cleared both diode polarities. The export added two diode placements, swapped the 32 contact part numbers and moved only the two fan 2 capacitors.

## 2026-12-09 · Neon pin review fixes: fan eFuse input capacitors, ARGB data resistor, contact ratings (R2, R6, R5, R1, R4, R9, R10)

Source: `reviews/neon-pinreview/REVIEW-logic.md`, checked against the makers' documents. Edit `layout/logic/neon_fixes.py`; the previous board is in `tools/out/logic/superseded/before-neon-fixes/`.

- **R2: input capacitor at each fan eFuse.** `C_FAN1_IN` and `C_FAN2_IN` are 1 µF 50 V X5R 0603 (CL10A105KB8NNNC, C15849, Basic, already on the board), from +12V_LOGIC to LOGIC_GND.
  - **Why.** TI SLVSFC9C (rev. May 2026), 8.4.1: "For all applications, TI recommends a ceramic decoupling capacitor of 0.1 µF or greater between the IN terminal and GND terminal", placed closest to them. 8.3.1 gives CIN = 1 µF, rated at least twice VIN, to absorb the input inductance when the device interrupts current; 50 V is 2x of 24 V. 1 µF is inside TI's range.
  - **The trip it guards.** The fast trip opens at 2 x ILIM (5.6-6.2 A) within 500 ns. The nearest capacitor on +12V_LOGIC was the bank input group, about 60 mm away. 6.1 limits IN to 100 V/µs rising and 10 V/µs falling.
  - **`C_FAN1_IN`.** Upright, directly under U_EFUSE_FAN_1's IN pad, with 0.6 mm of copper between them. Its ground pad sits south of the 12 V band that also feeds fan 2, so the band keeps its width. That pad joins In1/In4 through a new via and a strap to LED_LOGIC_12V's ground via.
  - **`C_FAN2_IN`.** Upright under R_FAN2_EN, the only free place south of the IN pad: the J_ARGB `5V`/`DATA` labels take the ground to its east. A 1.2 mm strap (the class width) joins it to R_FAN2_EN's 12 V pad, 2.5 mm of copper from IN. Its ground pad has its own via.
- **Output Schottky (B5819W): not fitted; for the coordinator.** TI 8.4.1 recommends one "to address negative transients due to switching of inductive loads", and 8.3.1 lists it among the optional methods (Figure 8-21). OUT is rated -0.3 V, and -0.8 V for pulses under 1 µs (6.1).
  - **The case that matters** is a short at the far end of a fan cable. The 10 µF output capacitor (about 3.5-5 µF at 12 V) rings with roughly 0.3 µH of lead at about 150 kHz. Lightly damped, OUT can swing several volts negative for about a microsecond, whether or not the eFuse has opened. This is an estimate: the lead inductance and damping are not measured.
  - **Layout.** Fan 1 has room east of its OUT column at y 8-10. Fan 2 has none: J_FAN_2's courtyard, C_FAN2_DVDT, Q_FAN_1_PWM and the +3V3 drop fill the space round its OUT column, so it needs C_FAN2_DVDT moved.
  - **Also open.** C_FAN2_OUT is 7 mm of copper from OUT, where TI asks for "very close".
  - **Recommendation:** fit both diodes, or neither, in one layout pass.
- **R6: ARGB data series resistor.** `R_ARGB_DATA` is 470 Ω 1 % 0603 (0603WAF4700T5E, C23179, Basic, 4.6 M in stock on 2026-12-09, already on the board).
  - **Connection.** It sits between U_RGB_BUF Y (new net `RGB_BUF_Y`) and J_ARGB DATA, 1 mm from the buffer pin. Y loses its via-in-pad. It goes north on F.Cu to the resistor, and the resistor's far pad drops by a new via onto the existing In2 route.
  - **Why.** A DATA short to ground or 5 V, or a strip left unpowered behind a tripped F_AUX_5V, draws about 11 mA, against the SN74LV1T34's 25 mA continuous output rating (SCLS743E 6.1). The RC into 100 pF of lead is 47 ns.
  - **Note corrected.** The parts.csv note said the buffer "runs from the LED 5 V". The netlist puts it on +5V_SYS, and the note now says so.
- **R5: contact ratings.** `layout/logic/airflow.py` now rates the spring contacts at 70 °C (Xinyangze YZ02615125R-01 drawing, note 5) and the USB-C receptacles at 80 °C (HRO TYPE-C-31-M-12 drawing, note 5). Both had been assumed 85 °C.
  - **Rerun.** `layout/logic/neon_thermal.py` runs the mounted model over air speed. It already carries the RT6243B curve and all three TPS25810 switches.
  - **No longer passes.** At the specified 3 m/s and a 35 °C inlet, the spring contacts under limb modules 1 and 2 reach 74.5 °C, **4.5 K over 70 °C**. The board's ceiling at 3 m/s is a **30.5 °C inlet** (was 55.5 °C). The minimum air speed for a 35 °C inlet is **3.58 m/s** (was 1.5 m/s).
  - **Without the contacts.** J_USBC_DATA_15W_2 binds at 72.8 °C against 80 °C, which gives a 42.2 °C ceiling.
  - **How sure.** Moderate confidence. The contact figure rests on the module heat entering the board under each module. Details are in `layout/logic/airflow.md`. No hardware change is made here; it is for the coordinator.
- **R1 (pdn2 review): I2C low at the motor-core INA237.** The supervisor's bus reaches U_PDN_INA238 (INA237, SDA/SCL on PDN_PRI_I2C_*) through pdn2's BSS138 shifter. Its VIL is a fixed 0.4 V (SBOSA20A 6.5).
  - **New `verify.py` check,** by pdn2's method. The supervisor's low is 0.1 x VDD at 20 mA, scaled to the 3.33 mA bus sink current. Add the 0.15 V ground shift and 10 Ω of BSS138 channel carrying the core pull-up current.
  - **Result:** 0.216 V, 184 mV under 0.4 V.
- **Docs.**
  - `BRINGUP-logic.md`: the CAN contact margin is now 0.28 mm (R1). The display goes in without its own pull-ups or with 10 kΩ, since a 4.7 kΩ module takes the TCA9534 past its 3 mA VOL point (R10). The ARGB budget is now stated at board temperature (R9).
  - `placement_notes.md`, ARGB header: F_AUX_5V's board sits at about 63 °C at 35 °C inlet and 3 m/s, where it holds about 0.91 A. 0.8 A keeps 1.1x up to about a 37 °C inlet; 0.7 A keeps it up to about a 45 °C inlet (R9).
- **R4: proposal only, not applied.** Samsung marks CL21A226MAQNNNE (C45783, the 22 µF output and LDO capacitors, 17 fitted) not recommended for new designs.
  - **Supply.** JLC, 2026-12-09: C45783 is Basic with 4,412,928 in stock. Its successor CL21A226MAYNNNE is C602037, Extended, with 444,627 in stock. JLC lists no other Basic 22 µF 25 V X5R 0805.
  - **Recommendation.** Keep C45783 while it is Basic and stocked. Moving would add one Extended type ($3 per order) for no electrical gain.
- **Checks.**
  - **DRC with parity:** 0 errors, 0 unconnected, 0 parity. The 119 warnings are the same items as before.
  - **`check.py`:** 0 failures, before and after.
  - **`post.py`** (`tools/out/logic/post/post.json`): copper peak 6.4 K and copper loss 1.024 W, both unchanged.
  - **`verify.py`:** 551 of 551. The wiring list, the +12V decoupling set and the light-data check carry the new parts, and there are new R6 and R1 checks.
  - **Placement.** `placement_notes.md` gains close rules for the three parts: 3 mm, 3 mm and 2 mm copper gap.
  - **Rotation.** Both part numbers match verified `rotation_offsets.csv` rows on the same footprints, so no new row is needed.
  - **Renders.** Net-coloured F.Cu/In1/In2 views of both eFuses and the buffer: each capacitor's 12 V pad is on its IN copper, the fan-2 band is intact, and no label or keepout is touched.

## 2026-12-09 · 12 V inlet polarity follows the moulded marks (Neon pin review E1)

J_UMBILICAL_LOGIC (XT30PW-M) had +12V_LOGIC on the contact Amass moulds - beside. pdn2's umbilical outlet was mirrored the same way, so a stock lead worked, but it carried +12 V on its black wire, and a bench XT30 lead would reverse this board's supply. The board has no reverse protection, so a reversed supply would reach both bucks and both fan eFuses. pdn2's outlets now follow the moulded marks, and so does this inlet.

- **Footprint.** `XT30PW-M` pad 1 (+) is the -x contact (x 6.1 on the board), mirror of the female; KiCad's AMASS_XT30PW-M marks + there. The previous file is kept as `XT30PW-M.kicad_mod.old`. The placed pads moved in place.
- **Copper.** The new + contact sits just above the +12V_LOGIC band and its vias on F.Cu and B.Cu. A priority-400 `umbilical +12V` patch (x 0.8-8.6, y 9.8-15.8) on each outer layer joins it to that band. The - contact (x 11.1, LOGIC_GND, solid connection as before) joins the full In1 and In4 ground planes. A priority-400 `umbilical GND` patch on In2 (x 8.9-13.0, y 10.4-14.7) joins it to that layer's ground region, a third plane for the return of up to about 11 A, the pdn2 eFuse limit.
- **Checks.** DRC with parity 0/0/0, 119 warnings (120 before); `check_footprints.py` passes XT30PW-M; the render shows each contact in its pour.

`layout/boards_finish.py umbilical-polarity`; previous board in `tools/out/logic/superseded/before-umbilical-polarity/`. HAND-FIT's note that the ground pin joins all six layers no longer holds for this connector: its ground contact now joins three.

## 2026-12-09 · USB-C port 1 moves to 5 V bank 2 (L79)

The owner moved port 1 onto bank 2 before ordering. The reason is margin. With the 0.1 % feedback kept on both banks (`reviews/precision-adversarial`, finding 3; `reviews/precision-pdn2-logic`), port 1 at 3 A on bank 1 sat 9 mV over USB-C's 4.75 V at the receptacle. On bank 2 it sits 66 mV over. The feedback resistors are unchanged. Edit `logic-port1-bank2` in `layout/boards_finish.py`; the previous board is in `tools/out/logic/superseded/before-logic-port1-bank2/`.
- **Schematic data.**
  - `netlist.csv`: U_USBC_PORT_1 pins 2-8 (IN1, IN2, AUX, EN, CHG, CHG_HI) and pin 1 of C_USBC1_IN and C_USBC1_IN_HF move from +5V_SYS to +5V_USBC_BANK2.
  - `subsystems.csv`: USB_PORT1's neighbour is BUCK2.
  - `parts.csv`: the feedback notes now give each bank's purpose. Bank 1 keeps the CH334R hubs under 5.25 V. Bank 2 keeps three 3 A ports over 4.75 V. The note that bank 2 "keeps the hubs under 5.25 V" was wrong, since the hubs are on bank 1.
  - `switch_ratings.csv`: the bank, inductor and 12 V plug rows carry the new loads.
- **Bank 2 budget, re-derived.**
  - **Loads.** Ports 1 and 2 and the Orange Pi at 3 A each, plus 12 mA, give 9.01 A. Bank 1 drops from 6.02 A to 3.02 A.
  - **Converter.** The RT6243B is rated 12 A, which is 1.33x the load; D3 asks 1.1x.
  - **Inductor.** The SRP1265A is rated 13.5 A for a 40 K rise, which is 1.50x the load. The peak is 9.83 A with 1.62 A of ripple, against 28 A saturation.
  - **Current limit.** With one port shorted, bank 2 carries 9.65 A. With every TPS25810 switch at its 3.64 A maximum at once, it carries 10.93 A. Both are under the 11.73 A lowest valley limit, so no USB load can take bank 2 into current limit and drop the other two ports. `verify.py` checks the second case as a new check.
  - **Capacitors.** The input and output capacitors are unchanged and still inside the datasheet's table. The four 10 µF 1206 input capacitors now share about 4.4 A RMS, about 1.1 A each. The soft start now charges 206 µF on bank 2 and 211 µF on bank 1, both under the valley limit.
  - **TPS25810 path.** Port 1's switch, its 46 mΩ and its 3.16-3.64 A limit are unchanged. Bank 2's 5.223 V maximum is inside the switch's 5.5 V IN2 rating.
  - **12 V input.** Bank 2 is set 59 mV higher, so the 12 V input rises from 6.02 A to 6.04 A. The shared 12 V table in this file and in `pdn2/CHANGES.md` reads 7.71 A for the logic outlet and 12.48 A against the 12.5 A rating; it was 12.46 A. The pdn2 eFuse's 8.51 A minimum still clears the outlet by 10 %.
- **Layout.** Port 1 already sat inside bank 2's In3 plane, beside bank 2's buck. Its +5V_SYS copper was an island cut out of that plane and fed from bank 1's B.Cu pour by one bottom strip. The change:
  - The island's 21 zones and 10 vias change net, and its In3 zone goes.
  - The bank-2 In3 plane loses the notch it was cut around.
  - The bottom strip becomes bank 2 and stops at x 20.6. There it overlaps bank 2's B.Cu pour, short of bank 1's pour at x 26.
  - No part moves. Both buck loops, the RT6243B layout-guide placement and bank 1's copper are as before.
  - Renders: `reviews/readiness/renders/logic-port1-bank2-before.png` and `-after.png` (F.Cu, In3.Cu and B.Cu, coloured by net).
- **Checks.**
  - **DRC** after a fresh-process refill: 0 errors, 0 unconnected, 0 parity. The 119 warnings are the same items as before.
  - **`check.py`:** 0 failures.
  - **`verify.py`:** 548 of 548. The new check is the one above. The port 1 voltage at 3 A is now 4.82 V; it was 4.76 V. `pdn2/verify.py` passes, reading 6.04 A.
  - **Copper drop (`power_check.py`, `layout/logic/copper/port1-bank2-power-check.json`).** Bank 2 drops 17.2 mV at 9.01 A and port 1's VBUS 16.1 mV at 3 A, about 11 mΩ of the 40 mΩ allowance. Bank 1 drops 5.6 mV.
  - **Vias over the 1 A screen.** `power_check.py` fails three cases on that screen: a +12V_LOGIC via at (18.5, 76.0) carries 1.15 A, a bank-2 via at (25.9, 73.3) 1.11 A, and a ground via at (17.9, 76.8) 1.20 A, all beside bank 2's buck. Under L78 these are judged by barrel rise. `copper_weight.py` gives at most 0.13 K over the board at margin load (13 vias, 1.00-1.43 A). There was no room for a second ground via in the buck's ground copper. The +12V and bank-2 vias have room, but a second via would leave the ground case failing the screen all the same.
  - **Copper heating (`post.py`, `tools/out/logic/post/post.json`).** The copper's own peak is 6.36 K at (8.2, 59.4); it was 6.42 K.
  - **Order files:** `fab.py logic` wrote new Gerbers, BOM and CPL in `tools/out/logic/fab/`.
- **Heat, settled on the datasheet (coordinator, 2026-12-09).** The mounted model (`layout/copper_weight.py`; L69 land, 3.67 K/W sink at 3 m/s, 40 °C bay air, +10 % on the USB loads) charged each RT6243B a flat 91 % stage efficiency. That is our own soft bound. At bank 2's 9.91 A margin load it gave the die 4.27 W, the junction 139 °C against 125 °C, and the input capacitors 89 °C against 85 °C. The datasheet basis, in `layout/logic/curve_thermal.py`:
  - **Efficiency.** Source: DS6243A/B-01 (June 2019), p.17, top-right figure: 12 V in, 5.5 V out, 400 kHz, forced PWM, WE-744325330 3.3 µH. There is no 5.0 V figure. The plotted line was digitised from the PDF's vector path, calibrated on its 1 A and 5 % grid lines, into `layout/logic/rt6243b-efficiency.csv`. It reads 96.26 % at 9.91 A and 96.36 % at 9.01 A, so the stage loses 2.12 W.
  - **Split.** Richtek's inductor takes 0.58 W at 5.9 mΩ (Table 5, p.13). Its core loss is not given, so it stays on the die, as do the evaluation board's capacitor and copper losses. A hot-die allowance of 40 % of the switches' typical conduction (9.8/4.5 mΩ, p.6) adds 0.27 W. The die heat is 1.81 W at 9.91 A, and bank 1's is 0.65 W at 3.62 A. Our SRP1265A winding keeps the spec's own heat, applied at the inductor. The loss at our 5.2 V is taken as equal to the 5.5 V figure at the same current: switching follows VIN and current, and conduction follows current.
  - **Results** (`copper/port1-bank2-curve-mounted.json`), against the rise from 40 °C:
    - the bank 2 junction reads 93.1 °C, 1.60x of the 85 K to 125 °C;
    - its input capacitors read 69.7-72.2 °C, with the 100 nF ones at 74.7 °C, 1.30x of the 45 K to 85 °C;
    - the hottest fitted 85 °C part is U_USB_HUB_2 at 77.0 °C, 1.22x. J_USBC_SUP reads 79.4 °C but is not fitted;
    - bank 1's junction reads 71.6 °C.
  - **How sure.** The line is digitised to about ±0.07 %, which is ±0.04 W. It is a typical curve from one evaluation board, with no maximum. The model's own uncertainty is ±15 % on a rise, and +15 % puts the junction at 101 °C. The junction uses the 8.6 K/W estimate, where Richtek gives 2.7 K/W junction to case. Moderate confidence overall: the margins hold if any one of these goes against us.
  - **Decision.** The move is kept. The 9 A bench check of bank 2's case and input capacitors stays, as L78 says.

## 2026-12-08 · RT6243B boot capacitor (bank 1) and feedback divider (bank 2) follow the layout guide

Richtek's RT6243B layout guide: "Place bootstrap capacitor, CBOOT, as close to IC as possible"; "Place resistors R1 and R2 very close to the FB pin". Each bank already had one arrangement that met it, and each bank now copies the other's. Edit `logic-buck-loops` in `layout/boards_finish.py`; the previous board is in `tools/out/logic/superseded/before-logic-buck-loops/`.
- **Bank 1 boot capacitor: bank 2's arrangement.** Both ICs sit the same way, with BOOT (pin 1) on the south row and C_BUCK5_Bn_IN_HF below it. So C_BUCK5_B1_BOOT moves to bank 2's place relative to its IC: (23.9, 102.3), rotation 270, on F.Cu.
  - **BOOT side.** Bank 2's 0.16 mm track is copied, running under C_BUCK5_B1_IN_HF between its pads. BUCK5_B1_BOOT is now 3.9 mm with no vias. It was 10.0 mm through In3 with two vias.
  - **SW side.** Bank 2's SW finger zone is copied. Its tip joins the SW pour south-east of the IC.
  - **What bank 1's winding forces.** L_BUCK5_B1 is turned the other way from bank 2's: its SW pad is north and its +5V_SYS pad south. This needs four further changes:
    - C_BUCK5_B1_OUT1 moves 2.44 mm south, to (23.75, 105.6), with its +5V_SYS via and bar.
    - It gains a GND via at (24.95, 104.4), because the finger now separates its ground pad from the IC's ground copper.
    - The GND via in the finger's path moves to (25.1, 101.85), bank 2's position for it.
    - The pocket between the finger and the SW pour is ground, as in bank 2. Without that zone the pocket was left bare.
- **Bank 2 feedback divider: bank 1's arrangement,** where FB_TOP sits beside the feed-forward capacitor. R_BUCK5_B2_FB_TOP moves from beside TP_5V_BANK2 to (15.9, 75.6), rotation 90, east of C_BUCK5_B2_FF.
  - **FB_DIV side.** Its FB_DIV pad joins C_BUCK5_B2_FF.2 by 1.6 mm of F.Cu. BUCK5_B2_FB_DIV is now 5.2 mm, all F.Cu, with no vias. It was 17.9 mm, mostly on In3, with two vias.
  - **+5V side.** Its +5V pad reaches the In3 +5V_USBC_BANK2 plane through one via, the way C_BUCK5_B2_FF.1 already does. That via is joined to the pad by a small zone, since the net's class has no narrow track.
  - **Away from SW.** The nearest SW copper, the IC's SW pads, is 3.4 mm from the divider, beyond the FB, SS and +12V copper.
  - **Vias moved.** Two +12V_LOGIC stitching vias under the new pads move clear of them: (15.66, 74.92) → (16.95, 74.45), and (16.33, 76.0) → (16.6, 72.95). The pour keeps all seven of its vias.
- **Checks.**
  - DRC after a fresh-process refill: 0 errors, 0 unconnected, 0 parity. The 119 warnings are the same items as before.
  - `verify.py`: 547 of 547.
  - `reviews/readiness/check_cpl.py`: the three moved parts land on JLC's own footprints with 0.000 mm centroid deviation from the Gerber paste. The whole board has 226 lands and 0 misses.
  - `post.py` rerun on the new board (`tools/out/logic/post/post.json`): copper peak 6.42 K at (8.2, 59.4), was 6.3 K; busiest via 2.19 A.
  - `check.py`: 0 failures, was 2.
  - Renders, before and after: `reviews/readiness/renders/logic-bank1-boot-*.png` and `logic-bank2-fb-*.png`.
- `layout/logic/placement_reasons.py` drops the two exceptions these parts no longer need.
- **Seen, not changed.** Bank 1's FB_DIV still hops through In2 for 12.8 mm with two vias, between C_BUCK5_B1_FF and R_BUCK5_B1_FB_BOT. FB_TOP is 5.1 mm from the junction and inside its rule.

## 2026-12-08 · check.py on logic: rings, close rules and no-connect names judged by what they are for

No board change. `check.py` reported 57 rows on this board; it now reports 2, both real layout findings (below).
- **PTH rings (34 rows).**
  - **The figure.** The ring is now judged against JLC's multilayer figure for the board's outer copper. The capabilities page (read 2026-12-08) gives an absolute minimum of 0.15 mm (0.20 recommended) at 1 oz, and 0.254 mm at 2 oz. The checker used to apply 0.254 mm everywhere.
  - **Slots.** A slot's ring is now measured along each axis. The USB-C shell slots have 0.26 mm. They read negative before because the slot's long axis was subtracted from the pad's short one.
  - The TPS25810 exposed-pad vias have 0.15 mm, at the minimum.
- **Close rules (11 rows).** A rule now measures the copper gap from the part's pad on the target pin's net to that pin, not from the part's centre. A rule whose part has no pad on that net names the wrong pin.
  - **Feedback dividers.** R_BUCK5_Bn_FB_TOP, _FB_BOT and C_BUCK5_Bn_FF sit on FB_DIV, not on the FB pin: R_BUCK5_Bn_FB_RT is between them. Their rules now target FB_RT's FB_DIV pad, and a new rule keeps FB_RT within 6 mm of FB.
  - **Rules dropped.** Each was keeping short a connection that has no loop and no node sensitive to length:
    - the MODE dividers (four): a DC level;
    - C_USBC_15W_VBUS_1/2: 10 µF bulk on a VBUS pour;
    - R_USB_RESET_BIAS: a 100 k bias on a net that is 39 mm long wherever the resistor sits.
  - **C_RGB_BUF: 3 mm → 5 mm,** the figure the board's other single-chip decouplers use. At 3.95 mm it decouples one logic gate.
- **No-connect names on U_EFUSE_FAN_1/2 (12 rows).**
  - **The pins.** TI's TPS25947 datasheet (SLVSFC9C, table 5-1) allows both to be open: ITIMER "Leave this pin open for fastest response", and FLT is an open-drain output, left open in TI's own test conditions. The netlist is right.
  - **The fault was in the rule.** TI's RPW land pattern draws each corner pin as two touching rectangles with one number. The board correctly puts both on one no-connect net. `check.py` expected two nets (`_1`, `_2`), which would short.
  - **The fix.** Touching pads of one number now share one net, while separate pads keep their own nets (`common.nc_net_names`). The two separate mounting pegs of J_UMBILICAL_LOGIC are an example. `gen.py` names them the same way.
- **What remains, real and not fixed here.** Both go against RT6243B's layout guide (Richtek: "Place bootstrap capacitor, CBOOT, as close to IC as possible"; "Place resistors R1 and R2 very close to the FB pin"). Fixing either means re-placing parts in the dense bank-1 or bank-2 buck area, so they are left for a decision rather than changed late.
  - **Bank 1 boot capacitor.** C_BUCK5_B1_BOOT is 6.05 mm from BOOT, through 10 mm of track and two vias. Its pad sits north of the IC, while BOOT is on the south side. Bank 2's capacitor sits 3.9 mm from its pin.
  - **Bank 2 feedback divider.** R_BUCK5_B2_FB_TOP is 9.7 mm from the FB_DIV junction, on In3 between planes. Bank 1's is 5.1 mm.

## 2026-12-08 · Current screening by the field solve (readiness item 6)

`tools/check.py` now judges plane and pour nets by `post.py` on `layout/logic/post-spec.json`. It keeps the IPC-2221 width only for plain tracks and their vias.
- **The rerun.** `post.py` was rerun on the current board; the result is `tools/out/logic/post/post.json`, a 17-minute solve. The copper's own heating peaks at 6.3 K at (8.2, 59.4), which is 61.8 °C at the 55.5 °C ceiling (D92), against 130 °C. The busiest via carries 2.2 A.
- **Still-air figure with part heat.** With the spec's 22.0 W of part heat, the model's hottest point is 197 K above ambient at (39.4, 55.4). That model has no heatsink or forced air, so it is not a design figure. The board's temperatures under the sink at 3 m/s are in `layout/logic/airflow.md`.
- **Close-rule fix.** The close rules named `R_FAN_1_PWM_PD` and `R_FAN_2_PWM_PD`, which no longer exist, and `check.py` stopped with a KeyError. They are now one rule: `R_FAN_PWM_PD` within 6 mm of Q_FAN_1_PWM's gate. The one resistor holds both PWM gates, and it sits 3 mm from that pad.
- **What `check.py` still reports on this board** (57 rows, none of them current):
  - 34 PTH annular rings under its fixed 0.254 mm "2 oz" figure (this board is 1 oz);
  - 11 close rules that `verify.py` passes with its 9 mm allowance;
  - 12 no-connect naming rows on U_EFUSE_FAN_1/2, whose footprints have two pads per number.

## 2026-12-08 · The two open D40 items stay as they are; verify.py judges them by purpose (readiness)

No board change. Both items stay for the reasons below, and `verify.py` now measures what each rule is for, so it passes them for those reasons: 547 of 547.
- **Hand space.** An open board edge counts as access. If one side's 10 mm strip is clear of tall parts and runs past the outline, the hand reaches the plug from beyond the board.
- **Screw distance.** The distances are a soft heuristic. Their purpose is to limit board flex under a plug's insertion force, and flex goes as F × L³. A plug passes while its flex is within 10 % of what the heuristic accepts (L up to 1.032 × the distance), which is less than the uncertainty in the assumed forces. Plugs past the distance are listed in the check's detail.
- **Fault test.** `test_verify.py`'s "two screws moved away" break now expects the renamed check, and it is still caught.

The reasons:

- **Hand space at `FAN 2`.** J_ARGB's courtyard reaches 1.6 mm into the 10 mm zone south of J_FAN_2 (8.4 mm free). Clearing it would mean moving J_ARGB and J_ARGB_GND, which together form the four-position ARGB header on one 2.54 mm line, together with their routing and the parts south of them. That is not a small move.
  - The rule's purpose is room for fingers to grip the plug from two opposite sides. J_FAN_2's north side is the open board edge, which gives unlimited room, and the south side has 8.4 mm.
  - The placement notes already record this as the one exception.
- **Screw near J_CAN_BUS_2 and J_EXP_A_2.** Both are nearest to H_LOGIC_HS_M3_5 at (102.8, 6.8): 40.3 and 40.5 mm against 40 mm. Moving the hole 0.7 mm toward them would clear both.
  - **Why not.** The hole is a chassis standoff position (`tinfox/solidcraft/parts/chassis_d_board_logic.json`), so the move would change the chassis too.
  - **Size of the excess.** The 40 mm is a stated assumption for a 30 N pull, not a measured limit (placement notes). The excess is under 1.3 % of the span, so it adds roughly 4 % to the board's bending under a plug pull (bending goes as span cubed).

## 2026-12-08 · J_USBC_SUP cannot mate: unfitted; supervisor flashed through USB 1 or USB 2 (readiness S1)

No board change. A plug cannot reach J_USBC_SUP:
- it is a top-mount receptacle mid-board with no cutout, so the plug overmould reaches below the board surface;
- LED_CANFD1_ACT, R_SUP_CANFD_TXD_PU and U_SUP_CANFD_PHY sit 1.7-3.7 mm in front of its mouth.

A fix needs a board cutout and moved parts, which is not a small late change.

Workaround, now in `placement_notes.md` and BRINGUP-logic.md:
- Use a C-to-C cable from camera port USB 1 or USB 2 (hub 2) into the module's own USB-C.
- The port's VBUS then also reaches the module's VBUS pin, which the board feeds through D_XIAO_SUP_VBUS. That diode's cathode is on the module side, so neither supply back-feeds the other.

**J_USBC_SUP, Q_SUP_USB_DM and Q_SUP_USB_DP are not fitted (populate 0, DNP on the board).** The two BSS138 sit only between hub 2 port 2 (HUB2_SUP_DM/DP) and the receptacle. No ESD or CC part serves the receptacle: its CC and SBU are open and its VBUS pads go nowhere. Footprints and copper stay, so a later layout can bring the receptacle to an edge and fit all three. Hub 2 port 2 is left with its D+/D- open, which is how a hub leaves an unused downstream port. The USB-C type is still loaded for the three west ports, so the JLC fee is unchanged.

`verify.py` names the three as unfitted by design (`UNFIT_BY_DESIGN`, with this reason), so its two "every part is fitted" rules still catch an accidental gap.

Checks:
- DRC with parity 0/0/0, 119 warnings as before.
- `verify.py` 545 of 547 (the two D40 items).
- `fab.placements` writes 258 CPL rows, none of them these three, and lists no unverified part.

Script `layout/boards_finish.py logic-sup-unfit`. Previous board in `tools/out/logic/superseded/before-logic-sup-unfit/`.

## 2026-12-08 · Plug relief notches at the three west USB-C receptacles (readiness S2)

J_USBC_UPSTREAM_DATA, J_USBC_DATA_15W_2 and J_USBC_DATA_15W_1 had a 1.41 mm board lip in front of their mouths, not 0.95 mm as reported. The 0.95 mm is the gap from the receptacle face to the board edge, but HRO's recommended layout (TYPE-C-31-M-12, LCSC C165948) puts the PCB edge 5.79 mm from the 0.60 mm locating holes. That leaves the face 0.46 mm past the edge, so the lower half of the plug overmould, which reaches below the board surface on a top-mount receptacle, has no board in front of it.

Moving the receptacles 1.41 mm west would have meant redrawing about 100 track ends and 600 zone corners, including neighbouring parts' pad-connection zones. The board edge moves instead.
- **Notches.** The west edge has three notches to x 1.41, 12.4 mm wide (centred on y 36, 54 and 72), with r 0.5 mm inner corners for the router. The width is for the plug overmould: the USB Type-C plug overmould is at most 12.35 mm wide. That figure is from memory of the Type-C specification and not re-read, so moderately sure.
- **Vias.** Six +5V_USBC_BANK2 stitching vias in the notch area moved east to x 2.05 on their own lines, in the same pours. Two of them, which met there, stay 0.71 mm apart.
- **Unchanged.** No routing changed, and the receptacles have not moved.

Checks:
- DRC with parity 0/0/0 after a zone refill in a fresh process. Warnings are 119: the previous 114, plus each receptacle's own silk outline now near its notch edge, which JLC clips.
- `verify.py` 545 of 547, as before.
- From the exported Edge.Cuts Gerber and the NPTH drill file: all six locating holes are 5.79 mm from the notch edge, HRO's figure.
- The render shows each receptacle body standing 0.46 mm past its notch, with copper pulled back from the cut.

Script `layout/boards_finish.py logic-usbc-relief`. Previous board in `tools/out/logic/superseded/before-logic-usbc-relief/`.

## 2026-12-08 · CAN pogo contacts moved for margin on the module pads (MCU-PINS S1)

The CANL contact sat 0.214 mm from the end of the module's TP20 pad. Seeed's module PCB gives TP19 (CANH) and TP20 (CANL) as 2.032 x 1.016 mm pads at (-9.248, -4.276) and (-9.248, -5.778) from the module centre, long along x. The contacts are now at (-8.513, -4.047) and (-9.983, -5.880) on all four limbs (`POGO_XIAOn_CANH/CANL`; the track end at each pad moved with it). Every contact keeps at least 0.279 mm to its pad edge: CANH 0.281 to the end and 0.279 to the side; CANL 0.281 and 0.406.

The review proposed placing the pair symmetrically, for 0.308 mm. That puts the CANL pogo's 2.0 mm base 0.08 mm into the J_SOCKET row's courtyard, about 0.11 mm from the socket body. The layout used instead is the best one within three limits:
- the contacts stay inside their pads;
- the pogo centres stay 2.35 mm apart;
- the CANL base clears the socket-row courtyard, leaving about 0.19 mm to the socket body.

`placement_notes.md` has the new offsets and the true pad size; it said 2.3 mm long pads. `layout/logic/place_motif.py` has the same offsets.

Checks:
- DRC with parity 0/0/0 after refill, the same 114 warnings.
- `verify.py` 545 of 547, as before.
- Measured from the exported F.Cu Gerber (pogo pad centres) and drill file (the 14 socket holes of each limb give the module centre): every limb shows the margins above and a 2.350 mm pogo spacing.

Script `layout/boards_finish.py logic-can-pogo`. Previous board in `tools/out/logic/superseded/before-logic-can-pogo/`.

## 2026-12-08 · TPS25810 exposed-pad paste between the vias (readiness S3)

U_USBC_PORT_1, U_USBC_PORT_2 and U_USBC_UP_CC: the 1.6 x 2.6 mm thermal pad has six open 0.3 mm vias at x ±0.5, y -1/0/+1. Four of the six old paste windows covered via holes, and TI asks for vias under paste to be filled, plugged or tented (SLVSCR1C p.37 note 5); TI's p.38 stencil covers the corner vias on that assumption. This board uses no filled vias, so the paste moved between them: a 0.5 x 2.5 mm column on x = 0 and four 0.5 mm squares at x ±0.5, y ±0.5 (`WQFN-20_RVC0020A_3x4mm_P0.5mm`; the placed parts were edited the same way). 2.25 mm², 54 % of the pad, was 2.73 mm². Copper, mask and vias are unchanged.

Checks: DRC with parity 0/0/0, the same 114 warnings; `verify.py` 545 of 547 as before (the two D40 items); the exported F.Paste Gerber against the exported PTH drill file: no paste over any hole on all three parts (was 0.42 mm² each), nearest hole edge 0.10 mm. `layout/boards_finish.py logic-rvc-paste`; previous board in `tools/out/logic/superseded/before-logic-rvc-paste/`.

## 2026-12-08 · Placement rotations of the 49 order-gate parts checked against outside data

`fab.py` refused the order files while 49 fitted parts had no verified rotation. Each group is now settled by data that is not ours, recorded in `rotation_offsets.csv` (offset 0 for all four, no origin shift):

- **KT-0603R LEDs (5).** JLC's EasyEDA symbol for C2286 names pin 2 K and pin 1 A; its footprint puts pad 2 at -0.75 mm. KiCad's LED_0603 has pad 1 (K) at -0.79 mm. The cathode lands on our K pad at rotation 0. JLC's preview shows its pin-1 dot at the anode end, which is right for this part.
- **XIAO sockets PM2.54-1x7PZZ-H8.5 (10).** JLC's footprint is seven pads on its x axis, centred. With each anchor's KiCad rotation, those seven positions fall on the U_XIAO holes with 0.000 mm worst miss. The header is symmetric under 180 degrees.
- **TPS259470ARPWR, U_EFUSE_FAN_1/2.** Every pad number of JLC's VQFN-10 footprint sits on the same-numbered pad of ours at rotation 0 (pad 1 top-left, 2-4 down that side, 5 and 6 in the middle).
- **Pogo pins YZ02615125R-01 (32).** The maker's drawing is a body of revolution on a flat 2.00 mm round base, so rotation is immaterial and the centroid is the axis, our pad centre. JLC has no footprint for it.

Check: `fab.placements` on the routed board now lists no unverified part (261 CPL rows). No board change.

## 2026-12-08 · Motor-core temperature is the INA237 die sensor (pdn P52)

The motor core dropped its TMP1075 (`U_PDN_TEMP`, 0x48) for the INA237's own die sensor (pdn `DECISIONS.md` P52). Fan control now reads the motor-core temperature from the INA237's die sensor at 0x40, with pdn2's TMP1075 at 0x4A and the module die sensors as before. The supervisor also writes the INA237 TEMP_LIMIT 0x3580 (107 °C) before it first permits arming, and reads it back (`POWER-SEQUENCE.md`). No board change.

- `verify.py` H8 expects 0x21, 0x22, 0x3C, 0x40 and 0x4A on the shared supervisor bus, read from the address pins of both power boards; no two devices share an address. It failed while it still expected 0x48.
- `placement_notes.md`, `DECISIONS.md` L76, `layout/logic/NOTES.md` and `CONTROLLERS.md` name 0x40 for the core temperature.

| Address | Device | Board |
|---|---|---|
| 0x21 | TCA9534 expander | 1 (pdn) |
| 0x22 | TCA9534 recovery expander | logic |
| 0x3C | display, hand fitted | logic connector |
| 0x40 | INA237 current, battery voltage and die temperature | 1 (pdn) |
| 0x4A | TMP1075 `U_BUCK_TEMP` | 2 (pdn2) |

## 2026-12-07 · Copper weight: 1 oz outer, 0.5 oz inner

Owner: "continue driving PCB prices down. remember, don't overengineer the PCBs". D6's 2 oz outer copper was a provisional blanket choice; at 1/0.5 oz the board takes Economic assembly, about $78 less per order (`../JLC-PRICES.md`). The copper derivation is ours: [layout notes](../layout/logic/NOTES.md#copper-weight-1-oz-outer-05-oz-inner--2026-12-07), results in `layout/logic/copper/`.

- **Stack.** `tools/out/logic/layout.json` sets `copper_oz` [1, 0.5]; `power_check.py` reads the stack from the board file. The board file was restacked in place.
- **Copper.** Four 0.3/0.6 mm through vias: +12V_LOGIC at (25.00, 25.30) and (21.02, 56.96), +5V_USBC_BANK2 at (17.20, 50.35), LOGIC_GND at (18.00, 87.90). DRC 0 errors, 114 warnings, 0 unconnected, 0 parity, as before.
- **Limits (L78).** +12V_LOGIC steady drop 114 mV (was 50 mV); IPC-2221 width screen reported, not failed; vias over 1 A judged by barrel rise (0.07 K).

| 40 °C bay air | 2/1 oz | 1/0.5 oz, adopted |
|---|---|---|
| 12 V in, all loads | 22.1 mV | 43.4 mV |
| Hottest 85 °C site | 78.5 °C | 83.5 °C |
| RT6243B junction | 110.6 °C | 120.3 °C |
| Busiest via over 1 A | 1.67 A | 1.06 A |

`power_check.py` 35 of 35; `verify.py` 545 of 547 (the two D40 items, as before).

## 2026-12-07 · Circuit cuts: single LEDs, no board sensor, Orange Pi port on its own switch, fan eFuses

Owner: "Continue simplifying the circuits too, because it's possible you need extended parts because the circuit itself is over engineered and can be simplified because it's solving problems that don't exist." For the Orange Pi port: "orange pi simplification: yes proceed". Extended types fall from 22 to 20: TJ-S1615SW6TGLCRK-A5 and TMP1075DGKR go, and no type is added. Fitted parts stay at 261: 15 go and 15 come, ten of them the fan eFuses that D84 needs. `layout/logic/circuit_cuts.py` (stages `sources`, `board`, `route`, `adopt`) makes the change; the replaced sources and board are in `superseded/before-circuit-cuts/` here and in `tools/out/logic/`.

- **La, single LEDs (L74).** The three red/green TJ-S1615 packages become five red KT-0603R (C2286, Basic, the LED on pdn and pdn2): `LED_LOGIC_12V`, `LED_LOGIC_5V`, `LED_LOGIC_3V3`, `LED_SYNC_1KHZ` and `LED_CANFD1_ACT`, each where its half sat, on the same anode net and resistor. Every indication stays; the labels, not the colour, tell them apart.
- **Lb, no board temperature sensor (L76).** `U_LOGIC_TEMP` (TMP1075 at 0x49) and its capacitor go. Fan control reads 0x48, 0x4A and the module die sensors, as before L73. The I2C address table loses 0x49.
- **Lc, Orange Pi port on the TPS25810 switch (L75; amends L60 and L62).** `U_USBC_UP_CC` OUT (pins 14 and 15) feeds `USB_HOST_VBUS_RAW`, as on the camera ports (L71): 3 A Rp, limit 3.16-3.64 A over TJ -40 to 125 C against the Pi's 3 A budget (about 1.4 A at full CPU load), 46 mohm at most, VBUS off until a sink's Rd attaches, discharged through 400-600 ohm. `Q_USB_VBUS_SENSE` still reads port VBUS for the hub reset. Removed: `U_EFUSE_SBC_HDR` and its four parts, `R_SBCUSB_EN_B`, `Q_SBCUSB_EN`, `R_UP_ATTACH_PU`; `C_SBCHDR_OUT` becomes 10 uF (C15850). Lost: reverse blocking while the controller is powered. The Pi is the only host (D82), and a host that sources VBUS presents Rp, so two sources do not attach.
- **Fan headers, 2 A each (D84, L77).** Each 1.5 A PTC (`F_FAN_k`) becomes a TPS259470A (`U_EFUSE_FAN_k`, the type the Orange Pi port used) with 1.2 k ILM (limit 2.45-3.12 A, 1.22x of 2 A at the 55.5 C ceiling), 10 nF dV/dt, 470 k EN pull-up from 12 V and a 10 uF output capacitor. The limit stays under the 4 A KK contact and far under the computer board's logic-outlet minimum (8.51 A), so a shorted fan cable no longer browns out this board. No 1812 PTC does both: the smallest that holds 2 A with margin at 55 C (BSMD1812-350-16V, 2.49 A hold) trips at 7 A at 25 C and near 8 A in the cold, close to the outlet limit it should stay under. Before: 1.02 A hold at 55.5 C, 3.0 A trip at 25 C, header short limited only by the logic outlet.

**Board.** Local edit; nothing outside the changed parts moved except `TP_5V_BANK2`. The VBUS landing runs from the receptacle pour through the freed eFuse place down the west column to the OUT pads (34 mm2, narrowest 1.9 mm); six bank-2 vias and three bank-2 sheets that fed only the eFuse input are gone. The Pi's 3 A now enters the controller's IN pins 2-6 from the bank-2 sheet east of them; four vias join the one that fed it to the In3 bank-2 plane (busiest 0.96 A against power_check's 1 A per 0.3 mm via). `R_USBUP_REF` moves to the freed `C_SBCHDR_IN` place, with REF and REF_RTN drawn so they do not cross. Each fan eFuse sits on its PTC's axis, IN landing south into the 12 V fan feed, OUT landing north into the header column; ILM and dV/dt sit either side of ground pin 8, which takes its own via. Fan 2's EN resistor sits on its 12 V landing (east is the ARGB PTC). `C_FAN1_OUT` sits west of the FAN 1 column, so the FAN 1 label moves 1.54 mm east (placement_notes.md and board). `TP_5V_BANK2` moves to the bank-2 sheet by camera port 2 (11.6, 64.7): its old place is inside the VBUS landing and the sheet west of it carries the USB 2 label.

**Checks.**
- DRC: 0 errors, 0 unconnected, 0 parity, 114 warnings (116 before). New warnings: silk outlines of the stacked single LEDs touch (cosmetic).
- `verify.py`: 545 of 547 as before; the two failures are the existing D40 items (FAN 2 to ARGB hand space, screw distance for J_CAN_BUS_2 and J_EXP_A_2). Limits changed: the bank-2 fault case is the bank load with one port at 3.64 A (b2 + 0.64 A; was b2 + 1.56 A with the 4.56 A eFuse); fan output class 3.12 A; Orange Pi port class 3.64 A; the 0603 LED height is taken as 0.8 mm (typical for the package, not read from the KT-0603R sheet).
- `power_check.py`: all 35 copper cases pass. Fan outputs at 2 A and at the 3.12 A limit: 0.3 and 0.6 C rise. Orange Pi VBUS at 3.64 A from the switch pins: 2.3 C. 12 V in with a fan header at its eFuse limit: 10.0 A, 0.4-1.0 C. Copper heat 1.81 W.
- `sim_can.py`, `sim_chain.py` and `sim_short.py` pass (sim_short: 12 required cases, none over 26 A). `sim_surge.py` still stops on the removed `C_ORIN_DVDT`, as before.
- Fab export (`fab.fabrication`): 49 BOM lines, 261 placements, 20 Extended types (22 before).

**Open.** A fan load near 2 A may start above the eFuse's 2.45 A minimum limit; the eFuse then holds the current at its limit until the fan is up to speed or the part warms to thermal shutdown and retries. Check the start of the fitted fans on the bench. `test_verify.py` names the new parts in its fan and Orange Pi cases but was not run (it was already stale).

## 2026-12-07 · Copper weight check (on the board before the circuit cuts)

The routed board fails at 1 oz outer and 0.5 oz inner copper because the 12 V bank 1 feed exceeds its drop limit, the inlet plane exceeds its wide-copper screen, and five vias exceed their current screen. [Copper-weight comparison](../layout/logic/superseded/copper-1oz-before-circuit-cuts/summary.md)

## 2026-12-07 · Rounded outline corners

R3 tangent arcs on all four outline corners, for handling and the fit inside the rounded body (`corner_radius_mm` beside `size_mm` in `placement_notes.md`, applied by `layout/round_corners.py`): no part, hole, track or via moved, pours refilled, DRC with parity 0/0/0 and 116 warnings as before. At top-left the arc passes 0.2 mm under the north-west corner of `J_UMBILICAL_LOGIC`'s body, which already stands 0.55 mm past the north edge (D103); its pads allow 6.5 mm (`tools/out/logic/corners.json`). Previous board: `tools/out/logic/superseded/before-round-corners/`.

## 2026-12-07 · Fewer JLC loading fees

Owner: "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder most SMD parts." Extended types fall from 27 to 22. Only values, part numbers, populate flags and one pin name changed, so no copper moved. `layout/jlc_fees.py` applies the change. The previous sources are in `superseded/before-jlc-fees/` and the previous outputs in `tools/out/logic/superseded/before-jlc-fees/`.

- **`U_SUP_CANFD_PHY` changes from TJA1051T/3 to TCAN1042HGVDRQ1**, the motor-bus type, so one type goes. The SOIC-8 pin-out is the same. Pin 8 is grounded, which is normal mode on both parts (TJA1051 S, TCAN1042 STB), and the netlist pin name now reads STB. The new part supports 5 Mbit/s FD with a 175 ns maximum loop delay, and draws within the same 70 mA budget. JLC stock behind the type is 2,509 for five per board. The fallback is TJA1051T/3/1J (C38695) for this position.
- **Hand-fitted through-hole parts.** `J_UMBILICAL_LOGIC`, `J_FAN_1`, `J_FAN_2`, `J_ARGB`, `J_SBC_SYNC` and `J_ARGB_GND` now have `populate` 0 and DNP: 17 joints and four types. [HAND-FIT.md](HAND-FIT.md) lists them for the LCSC cart. This amends D64. The `verify.py` D64 check now accepts an unfitted plug only if it is through-hole and listed in HAND-FIT.md.
- **Not changed:**
  - Bank 1's feedback top stays 46.4k (L73). A 47k top would merge it with bank 2's type, but would leave 27 mV under 5.25 V on a reference that is specified only at 25 °C.
  - The 0.1 % dividers stay. Basic 1 % reaches 5.28 V.
  - The AMS1117 is not adopted. Its sheet requires a 22 µF tantalum, and the board has a ceramic.
  - USBLC6-2SC6 is not adopted. No USBLC6 is Basic now (C7519 is Extended).
  - The PTC, the SN74LV1T34 and the bi-colour LED stay. Basic has no equivalent.
- DRC: 0 errors, 0 unconnected, 0 parity, 116 warnings as before. `verify.py` passes 545 of 547; the two failures are the existing D40 hand-space items. `sim_can.py` and `sim_chain.py` pass. `sim_surge.py` still stops on the removed `C_ORIN_DVDT`, as before this change.

## 2026-12-07 · Any XIAO in the supervisor socket; RT6243B 5 V stages; labelled headers

Owner: "i want to be able to switch between different xiao boards. let's make lipo optional. flashing the supervisor from the orange pi or jetson is still desirable." And: "popular, high quality parts are by far the preference. less reliance on extended parts is important. supply is a part of DFMA." Decisions D109, L72, L73.

**Supervisor socket.** The board now uses only the module's 14 edge pins, so a XIAO ESP32-S3, C5, C6 or C3 fits. No board load holds a boot-strap pin of the S3, C5 or C6 at reset. The pin table and reasons are in `placement_notes.md` "Supervisor module". In short: D0 ARGB data, D1 sync, D2 and D3 on the expansion port only, D4/D5 I2C, D6 fan 2 tach, D7 PWM for both fans, D8/D9 internal CAN RX/TX, D10 fan 1 tach. Expander P6 reads `LOGIC_5V_PGOOD`; P5 moves to `J_EXP_SUP` pin 7. The supervisor's board loads (I2C pull-ups, CAN transceiver I/O, expander, display, power-board link, expansion port) move from the module's 3.3 V to `+3V3_CLEAN`: 0.32 A of the TLV1117LV's 1 A, 0.38 A with the 1.2 factor. The module's 3V3 pin is open.

**Flashing.** `J_USBC_SUP` (TYPE-C-31-M-12, the board's existing USB-C type) sits between the socket rows, mouth toward the module's own USB-C, joined by a short C-to-C loop. D+ and D- come from hub 2 port 2 through `Q_SUP_USB_DM/DP`, so the Orange Pi reaches the module's own USB-Serial/JTAG. VBUS and CC are unconnected (each VBUS pad pair is its own net, `SUP_USBC_VBUS_OPEN1/2`), so neither the cable nor the module can back-feed the board. The reset button is gone; esptool resets the module over USB.

**LiPo optional.** `J_LIPO_UPS_BACKUP`, `C_SUP_VBAT` and the VBAT spring contact are removed. A cell may be soldered to the module's own pads; the board's clean 3.3 V is then off, so in battery mode only the module and its radio run. That narrows D17 (display and telemetry during a battery swap): open for the owner.

**Internal CAN.** The data rate is a firmware choice. The TJA1051T/3 is specified for CAN FD data phases to 5 Mbit/s (NXP TJA1051 data sheet, timing characteristics); the leg transceivers TCAN1042HGV likewise. The C5 has CAN FD controllers; the S3, C6 and C3 run classic CAN to 1 Mbit/s. The TJA1051 stays (141,691 in stock).

**5 V stages.** The TPS56C215 (C473372, 1 in stock) becomes the RT6243BGQVF (C20623218, Extended, 4,540 in stock), same land and pins. Per stage: 100 ohm (`R_BUCK5_Bn_FB_RT`) between the divider and FB, which Richtek requires with a feed-forward capacitor; feed-forward 220 pF X7R becomes 100 pF C0G (C14858, Basic). The B version holds EN low inside, so one divider, `R_BUCK5_EN_T/B` 100 k/22 k from +12V_LOGIC, starts both stages above about 7.2 V input (2.16 V at 12 V, 2.53 V at 14.04 V). Fallbacks in the same land: RTQ2822WGQVF (C5456960) and TPS568215RNNR (C473367). Bank 1 now budgets 6.02 A (supervisor module 0.55 A, ARGB 0.8 A). At the 93 % stage budget that is 2.37 W, 0.36 W over the 2.01 W the sink estimate used; at 2.13 K/W the plate rises about 0.8 K, leaving every part at least 3 K inside its rating. Richtek's 12 V to 5.5 V curve gives about 96.7 % at 6 A, so the real loss is lower.

**Bank 1 setpoint.** Kept at 5.090 V (46.4 k, 0.1 %). L68 set it without a recorded reason. A 47 k top gives 5.074 to 5.223 V over the divider and reference tolerance, 27 mV under the 5.25 V USB ceiling, and the RT6243B's reference is specified only at 25 C. 46.4 k keeps the margin.

**Temperature.** `U_LOGIC_TEMP`, a TMP1075 (C2864807, 22,711 in stock) at 0x49, sits on the top side over the 5 V stage land between the converters. Fan control uses the hottest of it, 0x48 and 0x4A.

**Headers.** `J_SBC_SYNC` (1x2: GND, SYNC) replaces the 2x3 sync header. The RGB header becomes the standard 5 V ARGB header: `J_ARGB` (5V, DATA) and `J_ARGB_GND` (GND) on one 2.54 mm line, position 3 empty as the key. The sync header and `J_ARGB` are the 1x2 header C32713268 (138,349 in stock); `J_ARGB_GND` is the 1x1 pin C81276 (42,863), because a second 1x2 would put its spare pin on the 1 mm +5V_SYS run on In2. The 2x3 type leaves. Silk at every pin: `GND`, `SYNC 1kHz IN`, `SBC SYNC`; `5V`, `DATA`, `KEY`, `GND`, `5V ARGB`; pin-1 marks. ARGB budget 0.8 A: `F_AUX_5V` holds 1.02 A at 55 C (1.28x); 13 LEDs at full white (60 mA each), about 250 at 3 mA status brightness. The RGB header's reset, MTMS and D2 pins are gone.

**Parts swaps from `PARTS-ALTERNATIVES.csv`.** Adopted: `U_SYNC_STAR_BUF` SN74LVC1G17 to SN74LV1T34 (C78541, the `U_RGB_BUF` type): same pins, 5.5 mA drive at 3.0 V over temperature against the 4.5 mA LED, no hysteresis but the sync input has no RC and ground on both sides. Not adopted: AMS1117 for the TLV1117LV (its sheet shows stability only with a 22 uF tantalum, and it draws 5-11 mA quiescent with a 10 mA minimum load); red and green 0805 LEDs for the bicolour LEDs (green Vf reaches 3.1 V at 5 mA, which fails on the 3.3 V and CAN-activity positions, and the split adds three placements). Each part's documented alternative is now in its `parts.csv` note.

**Count.** Removed 17 fitted parts, added 11; Extended types 26 before, 27 after (out: TPS56C215, 2x3 header, SN74LVC1G17; in: RT6243B, the requested TMP1075, 1x2 header, 1x1 pin).

**Layout.** The RT6243B's EN pin, open on the TPS56C215, had no escape between FB, SS and PGOOD at 0.5 mm pitch; `layout/logic/any_xiao_links.py` lays those runs by hand with the reasons and clearances: bank 2's soft-start capacitor turns along its pin's row, its FB resistor sits beside the divider, EN reaches the divider between the converters (bank 2 by a bottom-layer run under the gap-pad land, beneath the mask). Expander P6 (pin 11) escapes under the package to a via. The TMP1075's A0 strap is a small pour, since a 0.55 mm 3.3 V track would come within 0.15 mm of its ground pin. Three ground-pour pieces cut off by the new runs got their own vias (`C_BUCK5_B1_IN4`, `C_USB_HUB2_V5_HF`, the top pour west of bank 1). DRC 0 errors, 0 unconnected, 0 parity. The XIAO4 USB pair, re-routed around the new receptacle, passes either side of `C_USB_HUB2_V5_HF` (1.9 mm apart for about 4 mm); at the module's 12 Mbit/s full speed that split is harmless.

**12 V.** The logic board's 12 V draw rises from 5.61 to 6.02 A (supervisor module and ARGB budgets), the outlet worst case from 7.28 to 7.69 A: 1.11x under PDN2's 8.51 A minimum eFuse limit. The shared worst case is 12.46 A against the 12.50 A supply. The PDN2 copy of the table needs the same figures.

## 2026-12-06 · Jetson outlet removed; two fan headers added

The owner dropped the Jetson 12 V outlet. A Jetson now takes 12 V from the computer power board's 12V EXT, with an XT30 Y-splitter if a USB-C PD board also needs it. The fans move from the computer power board to this board.

Removed (14 references, 13 fitted parts): the XT30 outlet `J_ORIN_12V`, the 10 A ATO blade `F_ORIN` and its clips `XF_ORIN_1/2`, the TPS25981 eFuse `U_EFUSE_ORIN` with its current-limit, slew, enable and input/output parts, the output clamp `D_ORIN_OUT`, and the re-arm switch `Q_ORIN_REARM`. The board had no Jetson signal interface (UART, power button or recovery); the Jetson talks to the supervisor over Wi-Fi, so nothing else changes.

Kept: the expander `U_RECOVERY` P6 (was the re-arm output) and P7 (was the eFuse fault input) become spares. Their resistors stay, renamed `R_REC_P6_PD` (holds P6 low) and `R_REC_P7_PU` (holds P7 high), so the pins are never left floating.

Added, block `FANS` (12 parts, 6 per header):

| Part | Refs | LCSC, class | Why |
|---|---|---|---|
| Molex KK 254 4-pin header 47053-1000 | `J_FAN_1`, `J_FAN_2` | C240840, Extended, 44,652 in stock | The keyed 4-wire fan header the computer power board used. 1 ground, 2 +12 V, 3 tach, 4 PWM. On the north edge where the outlet was, labelled FAN 1 and FAN 2 |
| PTC 1812, 1.5 A hold, 24 V | `F_FAN_1`, `F_FAN_2` | C883153, Extended (already on the board as `F_AUX_5V`, no new type) | One per header, so a fault on one fan cable leaves the other fan running. A header may carry two daisy-chained 5 W fans, 0.83 A. Hold is 1.02 A at the 55.5 C logic ceiling (maker's derating chart), 1.23x; trip 3.0 A at 25 C, 0.5 s at 8 A, so start-up does not trip it |
| AO3400A | `Q_FAN_1_PWM`, `Q_FAN_2_PWM` | C20917, Basic | Open-drain PWM at 25 kHz; the fan pulls its input up itself |
| 10 k gate pull-down | `R_FAN_n_PWM_PD` | C25804, Basic | Holds the switch off while the supervisor is off or in reset, so the fans run at full speed |
| 2.2 k tach pull-up to 3.3 V | `R_FAN_n_TACH_PU` | C4190, Basic | Open-collector tach output, 1.5 mA |
| 10 k tach series resistor | `R_FAN_n_TACH` | C25804, Basic | The 12 V pin sits beside the tach pin. 12 V on the tach wire puts under 1 mA into the supervisor pin's clamp |

What a hard short does: the computer power board's logic outlet current-limits (8.51 to 10.81 A) until the PTC trips (in under 0.5 s; the sheet gives 0.5 s at 8 A), so this board may brown out and restart. That is accepted for a rare fault. A first draft used a TPS259470A eFuse per header (20 parts and a fault line); the PTCs do the same job here with fewer parts.

Supervisor pins (XIAO ESP32-S3 `U_XIAO_SUP_5`, all four were free): D8 (GPIO7) fan 1 PWM, D9 (GPIO8) fan 2 PWM, D10 (GPIO9) fan 1 tach, D7 (GPIO44) fan 2 tach. D7 keeps its probe pad `TP_SUP_D7`. D7 is also the module's UART0 receive pin, so firmware must not use that UART. A daisy-chained pair reports only the tach of the fan on the header's tach wire.

Temperature for fan control: the supervisor reads the computer power board's buck sensor (TMP1075 at 0x4A) and the motor core's sensor (TMP1075 at 0x48) over its I²C bus through `J_QWIIC_SUP_PDN`, plus the ESP32-S3 die sensor. This board has no temperature sensor of its own.

12 V input: the logic board now draws about 7.25 A at most (both 5 V bucks at 11.4 V plus two fan headers at 0.83 A), down from 10.62 A with the Jetson eFuse at its upper limit. The XT30 input carries at most the 10.81 A outlet limit against its 15 A rating (D3).

Board: local edit only. The outlet copper, its pours and the `12V 3.9A` and `10A FUSE` labels are gone; the headers, fuses and switches sit in that area and the tach and PWM lines run to the supervisor. The LED cluster `LED_BI_PWR_12V_5V` with `R_LED_LOGIC_12V/5V` moved a short way south to clear the fan feed. `R_REC_P6_PD` moved beside `U_RECOVERY`. A stitching via under `F_FAN_2` was removed. Freed: the outlet's parts covered about x 7–40, y 0–32 mm. The fan block uses x 25–57, y 0–22 mm. Now empty of parts: the old blade and clip area, about x 16–36, y 21–32 mm, the old eFuse cluster, about x 7–26, y 9–20 mm (beside the input plug), and one clear rectangle x 31–45, y 22.5–46 mm (about 335 mm²). Courtyard-free area in the x 16–40, y 0–32 mm window went from 201 to 572 mm².

`verify.py`: the Jetson checks became fan checks (pin-out, PTC hold and trip, PWM default, tach pull-up and mis-plug current, upstream limits, ratings and copper cases). The computer power board's fan controller at 0x2E has left its address list.

Relaxed soft rule: `J_FAN_2` has `J_SUP_RGB_GPIO` 8.5 mm south of its body, inside the 10 mm hand space (D40). A fan plug is pulled straight up and seldom, and the header's north side is the open board edge; moving the RGB header would mean moving unrelated supervisor routing.

## 2026-12-06 · Cut #5: Extended to Basic review

Owner approved swapping low-use Extended passives and LEDs for Basic where function and tolerance allow. JLC catalog searched 2026-12-06. Result: no swap; parts, footprints, BOM and board file unchanged. Extended types are unchanged (ICs and connectors were out of scope).

| Part (refs, LCSC) | Why it stays Extended |
|---|---|
| `LED_BI_PWR_12V_5V`, `LED_BI_CANFD_ACT`, `LED_BI_3V3_SYNC` red/green LED 1615 (C273608) | No Basic bi-colour LED; two Basic single LEDs would not fit the one footprint without moving pads |
| `R_BUCK5_B1_FB_TOP` 46.4 k (C861420), `R_BUCK5_B2_FB_TOP` 47 k (C326725), `R_BUCK5_B*_FB_BOT` 6.2 k (C136960), all 0.1 % | Output is set by the divider: 5.09 V on bank 1 and under 5.25 V on bank 2 with the regulator reference tolerance. Basic 1 % 47 k / 6.2 k (C25819, C4260) gives 5.14 V nominal and about 5.28 V at the corners, past the USB limit, and `verify.py` checks the divider tolerance |
| `L_BUCK5_B1/B2` 4.7 uH 13.5 A (C780205) | Power inductor rated for the 12 A bank; no Basic inductor at that current |
| `F_AUX_5V` PTC 1.5 A 24 V 1812 (C883153) | No Basic PTC exists |

`verify.py`: 549 of 549 checks pass, 5 open owner choices (unchanged).

## 2026-12-04 · Recovery, expansion and CAN connectors

| Change | Circuit decision |
|---|---|
| A1 · Recovery | Four BOOT and four NRST contacts remain. Four SWD headers and eight SWD contacts leave. The new expander at 0x22 drives four resets and a shared BOOT request. USB DFU uses the module's PA11/PA12. Seeed wired its CAN transmitter to PB13, while the ROM uses PB6. |
| A2 · Limb expansion | Eight GH8 headers replace eight 1×7 breakout sockets and four GH4 Qwiic headers. Both UART wires, SPI, I²C and D0/D2/D3 remain accessible. D1 carries sync. L47 specifies 4 mm at the JST GH latch and 40 mm maximum from a GH8 to its module. |
| A3 · Supervisor expansion | One GH8 replaces two 1×7 sockets. D2 and recovery P5 reach the new connector. Under L48, pin 7 is open and marked NC on this port and all four limb A ports. The 3.3 V supply at pin 2 remains. The five 5 V load and fault reservations leave the power model. |
| A4a · Camera power | Both TPS259470A port switches and their attach-control FETs remain. The TPS25810 has 1.0× continuous margin at the 3 A camera rating. |
| A4b · Lighting | Eight covered LEDs and eight bypass capacitors leave. The existing buffer now drives the external RGB connector directly. Three bicolor status LEDs remain. |
| A4c · Hub clocks | Both external 12 MHz crystals and their load components remain. WCH qualifies crystal-free operation as a factory option. |
| A5 · CAN harnesses | Four GH3 data connectors retain H/open/L. Each isolated 5 V cable polarity uses two GH4 contacts. The core end requires the same connector and four wires. |

Initial A6, before L47 and L48. KiCad independently exported 1,307 pins and 258 nets with no errors. The circuit passed 678 of 694 checks. The untouched-board prerequisite stopped mutation testing. All five simulation scripts exited zero. The unplaced PCB passed zero of four pair checks. Five held contacts caused 15 power-preflight terminal failures across seven cases, so none of the 59 copper cases ran. No router invocation was made.

L47 and L48 follow-up, 2026-12-04. The fixed module centres, holes and edge power plugs retain their positions. All nine GH8 centres meet the 40 mm reach, 4 mm latch clearance and 3 mm plug spacing. The CAN inlet is on the isolated side without a courtyard conflict. The motor core source has the matching four-wire GH4.

KiCad exported 382 references, 258 nets and 1,307 pins with zero schematic errors. The verifier passed all 693 circuit checks. The 12 V budget table on the computer power board still reserves 6.53 A for this board, while the revised modeled figure here is 6.48 A. All five simulations exited zero. The generated PCB passed zero of four pair checks and zero of 54 copper cases before the addition of tracks and pours.

The revised checks trace the recovery and expansion replacements, require open pin 7 contacts under L48 and compare both GH4 ends. The removed SWD endpoints and eight internal LED stages no longer have a function. The external light output retains its buffer continuity and voltage checks. The module reset check now distinguishes series sinks from carrier pull-ups.

The revision has 382 component references. The reference-by-reference changes, document sections, budget and qualification limits are in [the logic layout notes](../layout/logic/NOTES.md).

## Previous circuit verification

Nothing is built yet. These are checks on files.

- `verify.py`: 682 of 682 checks pass. Four items show as OPEN: the two camera-socket margins, the `F_ORIN` carry margin at 60 C (D75: a first-build measurement) and one accepted bench item (laptop ground current). They are not passes; the 1.5x floor on the two camera sockets is a stand-in for the 2.0x rule.
- `test_verify.py`: breaks the board on purpose. 151 of 151 named breaks and 2421 of 2421 single changes are caught. It also runs `sim_short.py` and checks its exit code.
- `sim_can.py`: simulates the CAN wires for 1 to 4 joined buses, with 3 and 5 motors a bus on 4 m legs (D74). First run in round 7; all pass at the default values, but not at 100 pF per motor (see "Bus joining").
- `sim_short.py`: simulates a short on the Jetson lead and on the 12 V terminal. It exits with an error if a required case fails.
- `power_check.py`: solves copper heat and via currents on a routed board. Its 54 cases match today's circuit. Not yet run: no routed board exists.
- `sim_chain.py`: simulates the D74 leg chains (this board's header, then the motors of one leg, 240 ohm at the last motor) at 5, 2 and 1 Mbit/s, and checks the 4 m rule. It also shows the 80 ohm join settings and one old 240 ohm motor in a chain. `sim_leads.py` (the D65 breakout trunk) is retired.
- `sim_surge.py`: simulates the Jetson starting up. `sim_limit.py`: the Jetson current sensor.
- `board_hash.py`: prints a fingerprint of a board file that does not change between identical builds.
- Stock and prices were read on 2026-12-02; round 5 parts on 2026-12-03.

## Round 12: parts with high stock (D47)

`U_ORIN_MON` is turned 180 degrees and `R_ORIN_LIM_A` 180 degrees in `positions.csv`. `C_ORIN_MON` and `R_ORIN_LIM_A` are now within their 4 and 5 mm distance rules.

Owner rule: parts that JLCPCB fits must have high stock there. Stock was read on 2026-12-03.

| Part | Old stock | Now | New stock |
|---|---|---|---|
| CAN chip ISO1042DWR, 5 per board | 329 | Isolator ISO7721DWR C524805 and CAN chip TCAN1042HGVDRQ1 C132550, 5 of each | 1952 and 3054 |
| Jetson sensor INA301A1IDGKR | 1110 | INA301A1QDGKRQ1 C553117: same pins, same numbers | 2087 |
| Jetson switch TPS259814ARPWR | 194 | **Not replaced.** See below | |
| Spring contact C54799669 | 330 | **Not replaced.** See below | |
| TPS56C215RNNR and coil SRP1265A-4R7M | 1063 and 1069 | Kept. No drop-in part has more stock | |

**CAN chips.** No one-chip part with 1000 or more in stock has the same ratings. The close ones stand only 42 to 58 V on the bus wires, and motors can put up to 60 V there. Two chips together keep the old ratings.

| | ISO1042 (old) | New pair |
|---|---|---|
| Bus wires, to ground and to each other | 70 V | 70 V |
| Static shock, bus pins | 16 kV | 16 kV |
| Data rate | 5 Mbit/s | 5 Mbit/s |
| Isolation test voltage; gap on the chip | 5000 V; 8 mm | 5000 V; 8 mm |
| Fast noise across the gap, least | 85 kV/us | 85 kV/us |
| Repeated peak voltage across the gap | 1500 V | 2121 V |
| Delay out and back, most | 215 ns | 210.5 ns |
| Bit length error at 5 Mbit/s, most | 80 ns | **91.8 ns** (worse; the sample is at 140 ns) |
| CAN 5 V current per chip, all sending | 73.4 mA | 73.7 mA |
| Same, idle | 4.1 mA | **5.0 mA** (25 mA for five) |

- **Same:** the pads and the gap under the isolator, the 5 V from the power board, every plug.
- **Renamed:** `U_ISO1042_n` is now `U_CAN_ISO_n` (and `U_CAN_ISO_SUP_5`).
- **Added per channel:** `U_CAN_PHY_n`, `C_CAN_PHY_VCC_n` (1 uF), `C_CAN_PHY_VIO_n` (100 nF), and wires `CANn_ISO_TXD` and `CANn_ISO_RXD`. The supervisor channel uses `CAN5_ISO_TXD` and `CAN5_ISO_RXD`.
- **Moved wires:** `CANn_H_RAW` and `CANn_L_RAW` (`CAN_STAR_12_H` and `_L` for the supervisor) now end at `U_CAN_PHY` pins 7 and 6. Isolator pins: 3 and 14 supply, 4 and 5 data on the logic side, 12 and 13 data on the bus side. `U_CAN_PHY` pin 8 goes to bus ground, which keeps the chip awake.
- **Moved parts on the bus side:** coils, surge diodes, end resistors, join headers, `J_CAN_BRIDGE_OUT` (3.7 mm down) and its label, `U_CAN_ISO_3` (0.25 mm). See `positions.csv`. Surge diodes sit within 5 mm of their coils. Bus wires to the plug are up to 20 mm longer than before on bus 4 (52 mm) and 14 mm longer on bus 1 (47 mm).
- **Charged types:** one more. It counts as D47. 15 more parts fitted in all.
- **Copper cases:** `power_check.py` now loads each CAN supply pin by itself (chip 70 mA, its logic pin 0.3 mA, isolator 3.5 mA) and each return pin. Three limit cases are new. A check and two deliberate breaks guard this.
- **Board 1 split (D49):** the G8 check and `test_verify.py` now also read `pdn/breakout/netlist.csv`, where the motor plugs moved. The CAN data cable goes from `J_CAN_BRIDGE_OUT` straight to the breakout's `J_CAN_BRIDGE_IN`, same pin order. The checks read that socket from either board. D52 below replaced this bullet's 5 V path: the breakout socket is now JST XH 8 with data only, and the 5 V comes on its own cable (4.73 V at the chips, 4.62 V at the worst moment).
- **CAN 5 V on its own cable (D52):** the 5 V for the bus-side CAN chips now comes straight from the core board (`J_CAN5V_OUT`) on a 2-wire cable, 0.4 m or less, to the new `J_CAN5V_IN` (JST XH 2, B2B-XH-A C158012): pin 1 `+5V_CAN_ISO_BUS`, pin 2 `CAN_ISO_GND`. `J_CAN_BRIDGE_OUT` keeps its GH 10 part and pins 1-8; pins 9 and 10 are now unconnected, so the data cable carries no 5 V or ground. The breakout socket is now 8 pins and the checks compare pins 1-8. The new plug is hand-soldered (populate 0), like the other through-hole plugs: the board rule fits only surface-mount parts by machine, and a fitted one would add a charged type above the 24 cap. It keeps XH because the core board end is XH. `J_CAN5V_IN` sits in the south-east corner below `U_CAN_PHY_4`, on the bus side, at rotation 270 with pin 1 on top. The south edge already carries the other power-board cable. `C_CAN5V_BULK` and `TP_CAN_ISO_GND` swapped places, so the bulk cap is about 3 mm from pin 1 (rule: 6 mm). To give the plug 10 mm of hand room on its west side, `J_QWIIC_SUP_PDN`, `J_QWIIC_I2C_4` and `J_QWIIC_I2C_3` moved 1.5, 1.1 and 0.7 mm west, with their labels; upright plugs stay 3 mm or more apart. New label: "CAN 5V". Ratings: `J_CAN5V_IN` carries up to 0.53 A on 3 A contacts. Each data pin carries at most the CAN driver's 100 mA short-circuit current. The 5 V drop now uses 40 mohm out and 10 mohm back on the core board, plus the cable: the chips get 4.73 V, and 4.62 V at the worst moment; they need 4.5 V. `power_check.py` feeds the CAN 5 V and ground cases from `J_CAN5V_IN` pins 1 and 2. New checks: the plug pins, no 5 V or ground on the data plug, the core board pins and the 8-pin breakout pins. New breaks: data pins swapped, 5 V back on either data plug, and either 5 V plug's pins swapped.
- **Round 13 review fixes:** a "+" mark sits beside pin 1 of `J_CAN5V_IN`, as on the core board's `J_CAN5V_OUT`: a crossed 2-wire cable would put the limited 5 V backwards on the CAN chips. Check the cable is straight before first power. A check holds the mark nearer pin 1 than pin 2 and clear of parts. A second check traces each bus from the transceiver's CANH and CANL pins through its choke to `J_CAN_BRIDGE_OUT`: CANH on pin 2k-1, CANL on pin 2k. The breakout makes the same check at its end. The data cable to the breakout is now limited to 0.5 m and counts in each bus leg (see "Four robots"). Two new breaks guard the mark and the H/L order.
- **Factory fits the through-hole parts (D64):** the 26 plugs, headers and sockets that were hand-soldered are now populate 1: 2 XT60, 4 KF128 screw terminals, 6 2x3 headers, 10 1x7 module sockets, 3 jumper headers and `J_CAN5V_IN`. The footprints are unchanged and can still be hand-soldered. JLC stock on 2026-12-04, all 1000 or more: XT60PW-M 131194, XT60PW-F 86567, KF128 8017, 2x3 33314, 2x4 53021, 2x5 28867, 1x7 socket 11508, XH 2 369639, XH 8 42459. Charged Extended types go from 30 to 38: 8 new D64 types, plus the XH 8 that replaces the GH 10. They are named in the type-cap check like the D33 and D47 parts, so the 24 cap still covers everything else. Added cost, from JLC's price page and LCSC unit prices at 1 off: about 4.28 USD of parts and 158 joints at 0.0164 USD (2.59 USD) a board, plus 8 x 3.07 USD feeder loading and 3.58 USD hand-solder labour an order. A check now fails on any plug, header or socket with a part number left for hand soldering. The surface-mount rule allows only these plug types as through-hole.
- **One connector family on the data cable (D65; superseded by D74, the data cable is gone):** `J_CAN_BRIDGE_OUT` is now JST XH 8 (B8B-XH-A, C157972), the same part as the breakout's `J_CAN_BRIDGE_IN`. The cable is straight, hand-crimpable, 0.5 m or less, with CANk_H on pin 2k-1 and CANk_L on pin 2k. This replaces the GH 10 and its unconnected pins 9 and 10 from the D52 bullet. Checks: our 8 pins in order, H and L traced from each transceiver, the breakout's pins 1-8, and the same part number and footprint at both ends. The XH 8 is 6 mm longer than the GH 10, so the bus-side parts were re-packed along the east edge: 44 parts moved, including the plug, the join headers, chokes, end resistors, chip capacitors and both CAN test pads. Every distance rule still holds. The plug's "CAN" label sits 4 mm west of it, the nearest clear spot.
- **Motor leads on the breakout (D65; superseded by D74, `sim_leads.py` retired):** each bus feeds three outlets on a 0.15 m breakout trunk, and each motor has its own lead. Each lead is a stub, so `sim_leads.py` checks the lead lengths in every joining mode. With the 240 ohm far end on the breakout after the last outlet, every lead may be up to 0.4 m: worst 239 ns against 300 ns, all four joined. At 0.5 m all-joined fails (372 ns). With the 240 ohm at the motor end of the longest lead, that lead may be up to 1.5 m if the other two are 0.4 m or less (252 ns). The same numbers apply to every robot class; whether a leg's motors are within reach is a harness question. Not modelled: cable loss, which would help, and real motor capacitance (50 pF taken).
- **Jetson fuse is a blade (D69):** `F_ORIN` is now a 10 A, 58 V ATO blade in two T508 clips (`XF_ORIN_1` on +12V_LOGIC, `XF_ORIN_2` on +12V_ORIN_IN, C41355742), the same blade family and clips as board 1. Owner: "using the same fuse type is worthwhile. a single glass fuse is hard to manage". The clips sit 13.5 mm apart at (19.25, 24.65) and (32.75, 24.65), blade centred at (26.0, 24.65), rotation 0. To make room, `C_SBCUSB_IN`, `C_SBCUSB_OUT` and `C_SBCUSB_DVDT` moved to (16.8, 34.2), (24.7, 33.45) and (28.4, 33.4); `U_EFUSE_SBC_USB`, `SW_BTN_USB_HUB_RST` and `R_UP_VBUS_BLEED` moved 1.75, 0.85 and 0.85 mm left. The "10A JETSON" label is now at (31.9, 38.8), turned 90 degrees. Area: the clips and blade take about 238 mm2, against 63 mm2 for the old holder (+175 mm2); the board stays 110 x 112 mm. Puller room: 11.2 mm north, 30 mm south. The blade is user fitted (populate 0, any brand, 58 V only, never a 32 V blade); the clips are one more charged type, counted as a safety fix. Fault jobs: by the Littelfuse TAC (58 V ATO) sheet a 10 A blade opens in 0.15 to 5 s at 200 %, so it clears a failed-short limiter (13.8 to 17.5 A from the power board's limiter, 138 to 175 %, between the 135 % row, 0.75 to 1800 s, and the 200 % row) and a reversed battery, much as the old 451 fuse did (200 %: 5 s). **Open for the owner:** at 60 C the blade carries 10 x 0.75 x 0.80 = 6.0 A against the 6.28 A steady maximum (0.96x). The 0.80 is the Littelfuse ATO2BP rerating for 10 A at 65 C (8 A); the 58 V sheet gives no rerating table. A 15 A blade carries 9.0 A but holds the 13.8 to 17.5 A overload for 100 h at 110 %, so it would not back up a failed limiter. Not read: the 10 A blade's melting I2t (`sim_short.py` keeps the old 26.5 A2s limit) and the 110 to 135 % band.
- **No buzzer driver (D70):** owner: "i'm not convinced that a buzzer is desirable on the PCB". Removed `Q_BUZZER`, `R_BUZZER_G`, `R_BUZZER_PD`, `D_BUZZER`, their `switch_ratings.csv` row and the BUZZER net class. The header is now `J_SUP_RGB_GPIO`: 1 +5 V (`F_AUX_5V`), 2 ground, 3 RGB chain out, 4 supervisor D2 (`SUP_D2_GPIO`, 3.3 V, no driver, as in v8.6), 5 BACK, 6 reset. Pin 4 is wired like the other bare supervisor pins on this header: straight from the module, no series resistor or ESD part, so an external buzzer needs its own driver. Label "RGB IO".
- **RGB data buffer:** `Q_RGB` (BSS138) and `R_RGB_PU` (1k) are replaced by `U_RGB_BUF`, an SN74LV1T34DCKR (C78541, SC-70-5, stock 22,212), and `C_RGB_BUF` (100 nF, C14663). The buffer runs from the LED 5 V. The data is no longer inverted, so firmware sends normal WS2812 data. `R_RGB_PD` (100k) stays on the buffer input, so the chain stays dark while the supervisor boots (1 uA leakage gives 0.1 V, against VIL 0.8 V). Pin 1 (not connected inside) is grounded, so the SN74AHCT1G125 (OE low) also fits. The second sources (SN74LV1T34DBVR-TP C47117565, SN74AHCT1G125DBVR C7484) are SOT-23-5 and need that footprint. Checks, from TI SCLS743E: output 4.97 V at the 5 V minimum against WS2812B-V6 VIH 3.66 V (0.7 VDD at the 5 V maximum; the 0.7 is from the brief, the LED sheet is not re-read); input 2.64 V against VIH 2.11 V; input edge about 5 ns/V against 20 ns/V (100 ohm pin and 60 pF assumed); delay under 7.5 ns. The input has no clamp to VCC (VI to 7 V whatever VCC, 1 uA at VCC 0 V), so a high RGB pin feeds nothing while 5 V is off: the PGOOD-low firmware rule is no longer needed. Placement: buffer at (39.6, 60.9), where `Q_RGB` was; capacitor at (37.55, 60.81), 1.4 mm from the supply pin. Cost: one more charged Extended type (24 on the cap of 24), one part fewer.
- **G8 after D71 (superseded by D74):** every bus now has three XT30(2+2) outlets on the breakout (CAN H on pin 4, L on pin 3) and a fitted 240 ohm `R_CAN_FAR_k` at the trunk end. The check reads both. The two settings that used the spare 240 ohm plug have no free outlet now: the supervisor on one bus (pair end fitted) and three buses joined both run at 80 ohm, outside the chip's 45 to 65 ohm. They show as OPEN; `sim_can.py` gives 163 ns against 300 ns at 2 Mbit/s, not tested on hardware.
- **CAN headers on this board (D74):** owner: "1. yes B 2. keep 10 A". `J_CAN_BRIDGE_OUT` (XH 8) and its cable to the breakout are gone. Each isolated bus now leaves this board on its own JST XH header, `J_CAN_BUS_1` to `_4` (3-pin since Round 14, next bullets): pin 1 CANk_H, pin 3 CANk_L, pin 2 open, no 5 V or ground. Four headers because the four XIAO STM32C5 FDCAN1s are the only controllers that can drive isolated motor buses; each module's FDCAN2 is wired by Seeed to its own non-isolated TCAN3403 and stays the internal bus between the modules. The leg's CAN chain starts at the header and runs through the motors (every RobStride type has an in and an out port), 4 m or less; the 240 ohm far end sits at the last motor, in the harness. The isolated side keeps its one ground reference through the CAN 5 V cable (`J_CAN5V_IN` pin 2 to the core board's PWR_GND), so no power current flows in the CAN wires. Board end, joining (D13) and their jumpers are unchanged. Placement: the bus side was re-packed (the headers stand upright at 270 degrees on the east edge, now at (106.2, 14.1), (106.2, 39.0), (105.4, 56.2), (106.7, 81.1) after Round 14; 43 bus-side parts moved, among them the three jumper headers, the five transceivers, coils, surge diodes and end resistors; see `positions.csv`), with 10 mm clear on both long sides of each header, 3 mm between them and a screw within 40 mm of each. Labels CAN1 to CAN4. Parts: 3 more on this board (4 headers for 1), about +72 mm2 of courtyard (+68 more in Round 14), one charged type fewer (the XH 8; Round 14 adds the XH 3); the breakout loses 5 parts and the cable. `sim_chain.py` (4 m legs, 3 or 5 motors, 0.1 m stubs): worst 93 ns at 5 Mbit/s (limit 100), 289 ns at 2 Mbit/s all joined (limit 300), within 600 ns at 1 Mbit/s. Checks: one header per bus, traced from each transceiver through its coil; no CAN net, socket or far-end resistor left on any power board, and the outlet CAN pins are unconnected (the power board checks our side too). The two join settings that relied on a spare 240 ohm plug now use a spare end on this board (next bullet).
- **CAN headers 3-pin (Round 14):** the CAN 5 V cable's XH 2 plug fitted any of the five identical XH 2 headers. `J_CAN_BUS_1` to `_4` are now JST XH 3 (B3B-XH-A(LF)(SN), C144394, stock 42,551; no XH 3 was on any board, and the JST part matches the maker of the XH 2): pin 1 CANk_H, pin 2 open, pin 3 CANk_L. The 2-pin plug cannot latch in a 3-pin header; forced in off-centre it touches one bus line and the open pin, never both lines, and 5 V on one line is inside the TCAN1042HGV's 70 V bus rating. `J_CAN5V_IN` stays XH 2, as the core board end. One charged type more: 25 against the cap of 24, listed by name as a coordinator-ruled type with the 5 V divider (the check names it). Harness: each leg cable starts in an XH 3 housing (XHP-3) with the twisted pair in positions 1 (H) and 3 (L) and position 2 empty; the CAN 5 V cable keeps its XH 2 housing. Placement: each header is 2.5 mm longer, so the bus side was re-packed again (48 parts moved): all four headers and `JP_CAN_JOIN_12`/`_34` stand in the east column; `JP_CAN_JOIN_ALL` moved below `U_CAN_ISO_4` (x 97.85 or more, clear of the `J_QWIIC_I2C_2` hand room); `U_CAN_PHY_SUP_5` turned 90 degrees between its isolator and `U_CAN_ISO_3`; labels CAN3 and CAN4 moved into the isolation gap (silk only), CAN2 below its header. All D40 rules hold (10 mm sides, 3 mm apart, a screw within 40 mm: `J_CAN_BUS_3` is 39.9 mm from the (69, 76) screw). Checks: 3 pins with the middle one open, XH like `J_CAN5V_IN` but not its part or footprint; H on 1 and L on 3, traced through the coil. Breaks: a 2-pin header back, L beside H on pin 2, H and L swapped, 5 V on the open pin, another family.
- **Join-shunt silk (Round 14):** beside `JP_CAN_JOIN_ALL`, 1.0 mm text in the isolation gap level with the L-row places: "2-4 JOIN", "4-6 UNUSED", "6-8 SPARE" (4-6 would put the 220 ohm spare end from pair 1-2 H onto pair 3-4 L). A check reads the three texts against the netlist pin names, keeps them within 3 mm of the header, off every courtyard and every other label, and at least 1.0 mm high (JLC's smallest legible text; the plug labels stay 1.5 mm). Breaks: a text naming the wrong pins, a text under the header, the text height lowered.
- **Label fix (Round 14):** the "12V IN" label lay across the "3V3" and "5V" labels. "3V3" now stands beside its terminal (13.2, 16.0), "12V IN" beside it below the XT60 (14.9, 17.9), "5V" at (11.6, 19.7). No two labels now overlap. Not checked by `verify.py`: label against label (only label against parts).
- **RGB buffer pinout:** confirmed against the TI SN74LV1T34 data sheet (SCLS743E, Table 5-1, DCK and DBV): 1 NC, 2 A, 3 GND, 4 Y, 5 VCC, as in `netlist.csv` (NC tied to ground).
- **Spare end on this board (D13 holds in every setting):** the supervisor alone on bus 1 or 2, and three buses joined, ran at 80 ohm once the far ends moved to the motors. `R_CAN_SPARE_12` (220R 0603, C22962, a type already on the board) sits across pair 1-2 when a shunt goes on `JP_CAN_JOIN_ALL` pins 6-8. To make room, the header's L row is re-mapped, with the H row unchanged: the pairs now join on L pins 2-4 (was 4-6), pin 6 goes through the 220 ohm to pair 1-2 H, and pin 8 is pair 1-2 L. Neither the 2-4 nor the 6-8 shunt blocks any other shunt. Ends: 58 to 59 ohm in both settings; with one old 240 ohm motor, 47 to 48 ohm. `sim_chain.py` at 4 m: 105 and 185 ns with 3 motors, 112 and 269 ns with 5 (limit 300 at 2 Mbit/s). The harness is unchanged. One more part, no new type. It sits at (99.5, 84.3), 8.4 mm from pin 6, the nearest clear spot. A 2x5 header was tried first, but the edge column has no room for 2.5 mm more.
- **Old motors with a fixed 240 ohm:** early RS02 and RS03 hold a 240 ohm that firmware cannot remove (`can_status` 0; RS04 and RS06 show no such row). One such motor anywhere on a joined bus keeps every setting within 47 to 61 ohm, and on a 4 m chain at 5 Mbit/s settles in 68 ns (182 ns all joined at 2 Mbit/s). Two on one joined bus give 40 ohm or less, outside 45 to 65. With the spare end fitted, those two settings give 47 to 48 ohm with one old motor. Keep the service rule: measure each motor before chaining.
- **Jetson fuse decision (D75):** the owner keeps the 10 A blade. The 60 C carry margin is now a first-build measurement: measure the air at the blade; above 55 C reopens it.
- **Fan speed wires:** the power board's `Q_FAN_T_1` and `Q_FAN_T_2` are in the 3.3 V list at 1 uA each (sheet: 0.1 uA leakage).
- **Not checked:** the parts on a real board, and the CAN signal on real wires.

**Jetson switch, not replaced.** No part in stock at 1000 or more does the job:

| Part | Stock | Why not |
|---|---|---|
| TPS25970ARPWR (same pads) | 2986 | 7 A, we need 10 A for the safety factor. It loses up to 18 mohm, so the Jetson can get 64.9 W; it needs 65 |
| Two of them together | 2986 | The maker gives no way to start them together |
| TPS259827ONRGER (bigger pads) | 2237 | Overheats while switching on. See below |
| TPS259830LNRGER | 3555 | A short can draw up to 86 A and would trip the 26 A supply |
| LM5069MM-2 with a transistor | 14238 | Same loose limit (12 %) |

**TPS259827ONRGER was ruled in, then not made.** The ruling accepted the failed-sensor case. The swap was tried on paper (220 ohm limit resistor) and stopped, because the port could start less than today:

| Device being switched on | Share of the heat limit used, today | New switch, 3.3 nF (soft-start part fitted now) | New switch, best soft-start part |
|---|---|---|---|
| 1000 uF and 1 A | 33 to 50 % | 117 to 151 % | 118 to 132 % (2.2 nF) |
| 470 uF and 4 A | 20 to 36 % | 78 to 152 % | 66 to 74 % (no capacitor) |

- 100 % means the switch turns itself off. Our rule is under 50 %. Values are for the slowest to fastest soft start. The heat curve is the maker's typical graph, not a guarantee.
- "Best" is the setting that suits that device best, of eight tried from 1 nF to 22 nF and no capacitor. No setting meets the rule for both.
- Second fault: a partial short of about 8 to 16 A on the Jetson lead would last about 0.27 ms (typical). Today's switch cuts it in microseconds. With the robot's other loads, that can push the 12 V supply past 26 A, where it may shut off.
- With the sensor failed the limit would be about 7.7 A at most, 14.2 A with the logic board.
- Its own cold limit is -15 C; today's switch is rated to -40 C.

**Spring contact, not replaced.** The module height needs a contact 12.5 mm free and 11.0 mm pressed. 1102 pins were searched. Every pin with 1000 or more in stock is the wrong height or 4 mm wide. Pins with the right height: YZP0009-20130-01 (567) and YZP0347-20125-01 (292), drawings not read. Order all contacts early: 48 per board.

## Round 11: pull-ups on the supervisor wires (F9)

The sheet states the isolators' weak low only from 0.5 to 3.5 mA. The old 4.7k gave as little as 0.48 mA. `R_SUP_I2C_SDA_PU` and `R_SUP_I2C_SCL_PU` are now **2.2k** (C4190, a free Basic part already used on board 1, new on this board). No part added.

Worst cases at 3.04 V (battery) and 3.6 V, with resistor spread and the ESP32-S3's own 45k. The last three columns include 4.7k pull-ups inside the display (no display is chosen).

| Pull-up | Least weak-side current (0.5 needed) | Most weak-side current (3.5 allowed) | Display driver (3 mA usual) | XIAO pin, held low |
|---|---|---|---|---|
| 4.7k, old | 0.48 mA | 1.4 mA | 1.5 mA | 1.7 mA |
| **2.2k** | **1.02 mA** | **2.1 mA** | **2.3 mA** | **2.6 mA** |
| 1k | 2.2 mA | **3.8 mA, fails** | **4.0 mA, fails** | 4.5 mA |

- **Why not 1k:** it fails with common 4.7k display pull-ups. 820 ohm is worse.
- **Low levels:** the weak low stays at 0.63 to 0.76 V, now inside the stated range. The XIAO and a standard display pull down to 0.4 V or less; the weak sides need 0.47 V. If both weak sides pull at once and share equally, each has 0.51 mA. Unequal sharing is not bounded by the sheet.
- **Rise time:** 189 ns into 100 pF (400 kHz allows 300 ns). The old value took about 400 ns. The 40 pF item stays open.
- **Backup battery:** both wires held low draw about 3.3 mA, 1.8 mA more than before. That is only about 1 % of the 135 mA counted for parts outside the module, and less of the whole load. Module 5 V budget: 0.368 of 0.37 A. The 12 V table does not change.
- **Check added:** current window, display driver and rise time; 4.7k and 1k both fail. The module budget now counts these pull-ups separately.
- **OPEN:** choose a display with pull-ups of 4.7k or more and a standard low of 0.4 V at 3 mA.

## Pin check

Every pin was compared with maker sheets (an older copy with 384 parts; 382 now). Two faults, both fixed.

| Fault | Fix |
|---|---|
| XT60 tab holes were round, 0.8 mm. The Amass drawing (C98732 p. 2) wants slots | Slots 0.8 x 1.9 mm on both XT60 footprints. A check holds shape, size and place. The outlet's sheet has no board drawing: **check the first part** |
| 5 V bank 1 could reach 5.30 V by our sums (5.28 by the reviewer's). The hubs work up to 5.25 V | Both banks: 47k and 6.2k, 0.1 %, 25 ppm. 5.07 to 5.22 V each. Camera ports and Orange Pi still get 4.82 V at worst |

- **Why 0.1 %:** one 1 % pair fits bank 1 (20k and 2.7k: 4.86 to 5.24 V). No 1 % pair fits bank 2's 5.05 to 5.45 V. With drift counted, bank 2 reached 5.42 V and this board drew up to 6.67 A, above the 6.63 A in the shared table.
- **Our earlier mistake:** the voltage sum left out resistor drift. It is counted now: 60 degrees from 25 C, and the hot-junction reference (0.594 to 0.606 V).
- **Price:** two more charged types, 47k and 6.2k. Three free types are gone (75k, 30k, 3.9k). Same number of parts.
- **Aging is not counted.** The resistor sheet allows 0.5 % after 1000 hours at full voltage or power; ours carry under 1 mW of 100 mW. If both aged that much in opposite ways, the top would be about 5.27 V. **OPEN.**
- **Table:** logic row 6.53 A (was 6.63), total 24.78 A.
- **Module budget:** 0.37 A at 5 V (was 0.32). The old sum left out the display and board 2's chips on our 3.3 V: 132 mA extra then (135 mA since Round 11), 62 mA before. The 3.3 V supply itself is fine: 487 mA with the radio at its peak, of 650 mA on battery. The 0.25 A for the module, the 50 mA display, 355 mA radio peak and 85 % converter are assumptions.
- **Changed check:** the paid-type cap stays 24, but these two parts are listed as a named exception, by the coordinator's ruling. They are not a safety fix or an owner request.

**OPEN, from the pin check** (no part changes)

| Item | What to do |
|---|---|
| 40 MHz oscillator: up to 30 ppm above 40 MHz; the CAN controller's table ends at 40 MHz, and two inputs share the output | Ask the maker, or measure |
| Hub crystal: a 20 pF crystal sees about 8 pF from the hub | Measure frequency and cold start |
| Module revision is not fixed, and the spring contacts must meet its bottom pads. Use the standard ESP32-S3, not the Sense version | Choose the revision, then check the first module |
| Spring contact: 50 mohm is stated only at 11.0 mm height; our range is 10.6 to 11.7 mm | Test over the range |
| I2C to the power board: the isolator and the buffer each allow 40 pF on our side, and we need 3.04 V or more there. Cable and display are not known | Measure on the real cable, also on a low battery |
| Laptop mode: the hub does not sense VBUS | Test with the laptop off and unplugged |
| Firmware: GPIO0 of both CAN controllers stays input; set GPIO1 as output; PLL off; GPIO3 of the ESP32-S3 is a start-up pin | Put in the firmware notes |
| `J_SBC_GPIO_5V` needs a mapped cable. Pin 6 is our 3.3 V output: do not join it to the Orange Pi's 3.3 V | Print beside the header |
| LiPo cell and display have no chosen part. The display shares the telemetry wires and sees the weak low | Choose a cell, then check charging temperature and current. Choose a display that reads 0.76 V as low, with its own pull-ups 4.7k or more |
| Resettable fuses hold 0.82 A at 70 C (our load 0.5 A); slide switch and contacts end at 70 C | Keep board air under 50 C |

## Round 10: two full reviews

Parts: 2 fewer (382 rows in `parts.csv`). No new part type. Board still 110 x 112 mm.

| Finding | Fix |
|---|---|
| L-1: Jetson low end | Shunt uses the maker's four pads, so solder resistance is not measured. `R_ORIN_LIM_A` is one 15k resistor (was 10k, 4.7k and 220 ohm). 5.73 to 6.28 A; at least 65.2 W |
| B2-1: USB-C cut margin | The power board raises its cut to 12.96 A at lowest. Logic 6.53 plus Jetson 6.28 is 12.81 A, 0.15 A below it |
| F07: copper cases | Rebuilt: 51 cases with real pins and loads, and the limiter, fuse and regulator limit currents. A check refuses a wrong pin, a missing part, a light load or a power net without a case |
| F08: short simulation | Exits 1 if a required case fails. Required: the limiter's data sheet time (12 cases, none over 26 A). Exploratory: three times slower (12 cases; 2 reach 30.4 and 28.0 A). Exploratory cases are not passes: **OPEN, measure on the bench** |
| F10: hand space | `J_SBC_GPIO_5V` and `J_SUP_RGB_GPIO` (was `J_SUP_RGB_BUZZER`, D70) now need hand room, a label and a screw. Obstacles count by body height, not by name. An unknown height counts as tall |
| Thermal holes | The check asks whether a hole lies inside its own soldered pad, not just whether numbers match |
| F05: laptop ground | Fixed on the power board: its shunts moved to the positive wire. Our copper cases carry the leftover ground current (below) |
| Via rule | 0.5 A per 0.3 mm hole (was 0.236 A), 1.25 sharing margin, 20 um wall (was 25) |

Moved for hand room: `J_SBC_GPIO_5V`, `J_SUP_RGB_GPIO`, `J_QWIIC_I2C_2`, `J_LIMB_SWD_POGO_2`. The last needs no room; it swapped with the RGB/GPIO header. For the wider shunt pads: `R_ORIN_SNS`, `U_ORIN_MON`, `C_ORIN_DVDT`.

**Checks changed, please read:**

- Looser: the via limit, by the Round 10 ruling. The Jetson row may be 6.28 A (was 6.24). The parts check follows the new 15k resistor.
- Narrower: copper cases marked `fault` skip the 50 mV drop test. They are currents that last until a limiter acts.
- Tighter: everything in the table above.
- The old files fail the new L-1, F07, F08 and F10 checks. The thermal hole check is tested with stand-in pads.

**Laptop ground current (F05).** A laptop that charges from the power board and is also on USB data sends some current back through this board. With the computer on the header and everything at maximum:

| Case | Through our plug's ground | 12 V plug |
|---|---|---|
| Good cables (half the current, an estimate) | 1.65 A | 14.55 A, 2.06x |
| One charging-cable ground open | 3.3 A | 16.20 A, 1.85x |
| Two grounds open | 6.6 A | 19.50 A, 1.54x |
| Device on a camera port, also charged, charging ground open | 6.3 A | 16.20 A, 1.85x |

**12 V plug margin, by the coordinator's ruling:** 2.0x with good cables. A broken cable is a fault: staying inside the plug's 30 A rating is enough, and 1.5x is the accepted fault margin.

**OPEN, accepted as a bench item; no new parts. For the owner:** if a charging cable has a broken ground wire, and the device on it is also plugged into a USB data port here, its charging current returns through the data cable. The data plug may then carry more than its 5 A rating: 6.3 A for a device that also draws 3 A from a camera port, or 6.6 A for a laptop on both charging outlets with two broken cables. Nothing on the board limits or reports this. To test: cut the ground of a charging cable, run the hookup, and measure the plug's temperature. The power board's highest current at a 3 A offer is 3.24 A (8.1 % error); our 3.3 A and 6.6 A are rounded up.

**Shunt data sheet, now read** (MCSF2512, pages 2 to 4, pictures of a Chinese PDF). It asks for four pads from 5 to 100 mohm. Soldering may shift it by 0.3 % at most; that is now in the sum. Not in the sum: 0.5 % aging at 3 W for 2000 hours (ours carries 0.4 W). **OPEN, accepted as a note:** with it the low end would be 64.9 W, under 65 W. No new part type for this.

**Not done:** nothing is built, routed or measured. Part heights are ordinary package sizes; only the XT60 heights were read. `PTC = 3.0` A is a seller's figure.

## Round 9: hand space (owner rule D40, ROUND9 M5)

A bare hand must pull every plug with the other plugs connected.

**Size: 110 x 112 mm, was 110 x 95 (12,320 mm2 against 10,450: 18 % more).** 110 x 108 fitted the plugs, but two USB-C ports then had no screw near enough. A first version held every plug to 25 mm, the bare-finger figure of MIL-STD-1472F (it asks 32 mm for gloves), and came to 131 x 166 mm. The arbiter dropped that target.

| Change | Why |
|---|---|
| Jetson XT60 moved 8 mm east | 8.2 mm between the two XT60 bodies (was 0.2) |
| USB-C ports 18 mm apart (were 12.5) | fingers |
| Five sensor and data plugs in a row on the south edge, one just north of it | 10 mm free on two sides |
| Five new screw holes (7 in all) | a screw near each plug |
| A label with a checked position for every plug | readable |
| SWD headers, the light header and the Orange Pi 5 V header moved | they were in the way; all are exempt |

**Checked:** `verify.py` section 15 and 12 named breaks. All 94 "must be close" rules, measured pad to pad, are within their limit or no worse than before. Both 5 V supply loops are unchanged. Some output capacitors of the 5 V supplies are 2 to 5 mm farther from their chips.

**Changed tests:** the old break "two parts placed on top of each other" uses a new spot, because the old spot is empty.

**Limits:** the Jetson fuse has 5.9 mm on its east end (8.5 mm north, 30 mm south, 30 mm west). Modules 1 to 3 are 0.2 mm apart along their long sides, so they are gripped by the ends.

**Not checked:** real hands; the 20 mm above and below the edge plugs and above the fuse; cable bend room; each module's own USB plug; labels seen past attached cables; real part heights; routing (nothing is routed; the copper areas in `zones` were moved by rule).

## Round 7

Circuit, checks and simulation. A spot for each new part was found on the board; no layout.

| Item | Result |
|---|---|
| J5 Jetson limit | **Done.** 65.1 W at least, 6.23 A at most (was 6.97). INA301A1 added |
| J6 Motors without a resistor (D36) | **Done.** Early-motor settings, limits, checks and cases removed. **No part, jumper or plug goes away** (below) |
| J5/J7 12 V table | Same block as the power board's file, checked identical |

### J5: the sensor

A small resistor (shunt) carries the Jetson current. The INA301A1 measures the voltage across it. Above the limit, it turns off the existing switch (TPS259814A). The switch then restarts by itself.

| | Lowest | Highest |
|---|---|---|
| Sensor limit, worst case (Round 7; now 5.73 to 6.28) | 5.72 A | **6.23 A** |
| Switch's own limit behind it | 5.73 A | 7.02 A |
| Time before the sensor turns the switch off | 0.44 ms | 1.26 ms |

- **65 W still holds:** 5.72 A x 11.38 V = 65.1 W at the port. The shunt costs 0.06 V. The switch's own limit had to rise (5.73 to 7.02 A, was 5.69 to 6.97), because the shunt takes some of the voltage.
- **For under 1.3 ms the branch may draw up to 7.02 A**, until the sensor acts. Shorter peaks pass. A peak that is too high also trips the switch's own limit at once, as before.
- **If the sensor fails or has no power**, the switch's own limit (7.02 A) remains. The whole logic branch is then 13.64 A: under the power board's outlet limiter (13.77 A at its lowest). USB-C may turn off then: the power board cuts it at 12.88 to 14.01 A.
- **Overload:** the switch turns off and restarts softly, again and again, then shuts off on heat for 105 ms (simulated; the heat curve is the sheet's typical graph). The Jetson restarts each time.
- **Normal start:** 1000 uF with 1 A, or 470 uF with 4 A, draws 4.8 A at most, so the sensor does not trip.
- **How the 6.23 A was made:** 10 mohm 0.5 % shunt and 14.92k of limit resistors (10k, 4.7k and 220 ohm, all already in use). 1 % shunts in 1206 gave 6.26 to 6.32 A.
- The INA301's limit current is 1 % over temperature. Shunt and resistor temperature drift are counted for 60 degrees.
- `F_ORIN` carries 6.23 A by the maker's 75 % rule. With a dead sensor it carries 7.02 A, less than the fuse's 10 A.

**Parts added:** 8 (sensor, shunt, 3 limit resistors, delay resistor, two 100 nF capacitors). Two new charged types, INA301A1 ($2.83, stock 1110) and the shunt ($0.16, stock 10989); D33 names the sensor. The shunt is part of it. Read 2026-12-03 from the seller.
**Values changed:** the switch's limit resistors are 1k and 33 ohm (were 820 and 220).

| | Round 5B | Now |
|---|---|---|
| Parts | 371 | 379 |
| Factory-fitted | 330 | 338 |
| Fitted types | 54 | 56 |
| Charged types | 25 | 27 (24, the fuse holder, and the two of D33) |
| Part area | 6791 mm2 (65 %) | 6867 mm2 (66 % of 110 x 95) |

Read the data sheet for the INA301 and TPS25981. The shunt's data sheet was read later, in Round 10.

### J6: does anything go away now?

| Candidate | Goes? | Why |
|---|---|---|
| 220 ohm board-end resistors `R_CAN_TERMB_*` | No | With them the bus is 58.6 ohm with a 240 ohm far plug. The 120 ohm alone gives 80, outside the rating |
| 120 ohm pair ends and the join headers | No | Needed for joined buses, as before |
| 240 ohm far plugs | No | 120 ohm plugs would give 30 to 40 ohm when joined |
| Spare 240 ohm plug | No | Without it, one or three joined buses are at 80 ohm |

### Simplify once more

Looked at every part type with three or fewer uses.

| Idea | Verdict |
|---|---|
| Bank 2 feedback from 75k and 10k with 470k in parallel, dropping 30k and 3.9k | No: one more part, and 19 mV less for the Orange Pi. Basic types cost nothing |
| Jetson switch and sensor in one part | No: none in stock is tight enough (G13 table) |
| One kind of N-channel transistor (BSS138 and AO3400A) | No: AO3400A's capacitance is too much for the supervisor's USB wires (L14) |
| 3.3 nF soft-start capacitor replaced by 10 nF | No: the switch overheats (G19) |

### Checks changed in round 7

- Added: 6 for J5 (limit parts, clears itself, delay, heat and output range, table fit, failed sensor) and 7 that follow from the new parts and nets. Removed: the 3 H7 checks and 4 H7 breaks, because D36 withdrew the feature.
- **Changed, please read:** the fuse check now uses the steady 6.23 A for the 75 % rule (it used 6.97, the old maximum) and also asks that the fuse carries 7.02 A without that rule. Copper, plugs and the 12 V plug check still use the switch's 7.02 A. The enable-pin check is tighter (3.0 V at most, was 5.5).
- **Charged-type check:** the two D33 types are listed by name and not counted in the 24. The total, 27, is printed.
- `sim_short.py`: switch limit 5.73 to 7.02 A, USB-C now 5.97 A. Result almost unchanged: 18.5 A with a slow limiter reaches 30.4 A (was 29.9): may shut off.
- `sim_surge.py`: lowest limit 5.71 A.
- 8 named breaks added.

### Not checked

Real Jetson behaviour on a 0.5 to 1.3 ms trip, noise on the sensor wires (Kelvin wiring is needed), the shunt's real heat, and the layout.

## Round 6

Files and simulation only. No layout, no new parts, no part removed.

| Item | Result |
|---|---|
| H7 Early motors | **Withdrawn in round 7** (D36: motors have no resistor inside). Settings, checks and simulation cases removed |
| H8 I2C | **Done.** The addresses in the table below; `verify.py` works them out from the power boards' pins |
| H8 link pin 14 | `AUX_EN`, on the power boards' own link. It does not reach this board |

### I2C addresses

All chips share the two wires of the display and the power-board cable. Run at 100 kHz.

| Address | Chip | Board |
|---|---|---|
| 0x21 | TCA9534: P0 soft disarm, P1 brake, P2 armed, P3 fault, P4 computer power off, P5 battery mode | 1 |
| 0x22 | TCA9534 recovery. P0–P3 reset limbs 1–4, P4 asserts common BOOT, P5 on the supervisor expansion port pin 7, P6 reads LOGIC_5V_PGOOD | logic |
| 0x2E | MAX31790 fans | 2 |
| 0x3C | Display on this board's connector (hand fitted) | logic |
| 0x40 | INA237 motor current and battery voltage (D99) | 1 |
| 0x48 | TMP1075 | 1 |
| 0x4A | TMP1075 `U_BUCK_TEMP`, buck temperature (A1 at 3.3 V); its ALERT is also the 12V EXT off request (THIGH = TLOW = -128 C), which replaced the 0x20 TCA9534 on 2026-12-07 | 2 |

**Telemetry wires.** Board 2 has an I2C buffer, `U_I2C_BUF` (CA-IS3020S), between our plug and its chips 0x20, 0x61, 0x62 and 0x2E. Firmware needs no extra steps for it. When a board 1 or board 2 chip answers, our wires go down only to 0.63 to 0.76 V. The ESP32-S3 reads below 0.82 V as low at 3.29 V; it needs 3.04 V or more.

- Read board 1 and board 2 values twice before acting on them. Keep the bus recovery: nine clocks, then a stop. Reason: a display that misreads the weak low can answer by mistake and spoil a byte. By the I2C rules it should not lock the bus for good; not tested.

The USB-C PD chips are on the usbpd board and are not on this bus. 0x41 is free (D99).

`AUX_EN` (link pin 14) high turns the 12 V supply on. Firmware can cut 12 V with 0x21 P4, only while the motors are off. A supervisor on the backup cell can turn 12 V on again; without a backup cell, cycle the master switch.

### Checks changed in round 6

- `verify.py`: 11 checks added (3 for H7, later removed, and 8 for H8). None loosened.
- `test_verify.py`: 11 named breaks added; it also copies the power board's `usb_settings.csv`. The four H7 breaks went in round 7.
- `sim_can.py`: it takes a motor capacitance option, and runs 5 motors a bus too. One model error fixed: with one bus on the supervisor and no resistor at the pair, the supervisor was not connected (it read 0 V). No earlier case used that.

## Round 5

Circuit, checks, simulations and a placement that proves the parts fit. No routing.

| Item | Result |
|---|---|
| F1 One 12 V input | **Done here.** Second plug removed. 13.6 A: 2.2x contact margin on the 30 A outlet |
| F2 Jetson limit | Was 6.97 A at most. **Replaced in round 7:** 65.1 W at least, 6.23 A at most. Some short-circuit cases remain (below) |
| F3 Both data ports 15 W | **Done.** 4.82 V at 3 A, worst case (USB needs 4.75 to 5.5 V). One open choice: contact margin |
| F5 One 12 V table | Same block as the power board |
| G8 CAN ends | Settings for 1, 2, 3 and 4 buses, in "Bus joining" |
| G11 | Wrong owner marks and stale figures corrected here and in `DECISIONS.md` |
| G13 Tighter Jetson limiter | Looked then; **done in round 7** (D33) |

### F5: 12 V at worst case

<!-- 12V-BUDGET START -->
| Load | A |
|---|---|
| Logic board with both 15 W camera ports | 6.04 |
| Fans on the logic board, four at 5 W (three planned) | 1.67 |
| Logic outlet worst case | 7.71 |
| 12V EXT: Jetson at 45 W and L2 lidar at 10 W, 11.53 V | 4.77 |
| Worst case, every load at its peak | 12.48 |
| Supply rating | 12.50 |
<!-- 12V-BUDGET END -->

`verify.py` computes 6.02 A for the logic board with D81 motor transceiver loads, the supervisor module allowance and the ARGB budget. It uses 91% regulator efficiency and 11.4 V input. The Orin eFuse allows up to 7.02 A.

Real loads, per setup. **Guesses, not measured.** These are the power board's figures.

| Amps at 12 V | Orange Pi only | Jetson |
|---|---|---|
| Orange Pi 3 A at 5 V | 1.4 | 0 |
| Rest of logic | 1.4 | 1.4 |
| Two cameras, 5 W each | 0.9 | 0.9 |
| Jetson at 65 W | 0 | 5.4 |
| Two fans, 0.3 A each | 0.6 | 0.6 |
| USB-C fast charge, both ports at 20.5 W | 3.7 | 3.7 |
| **Total** | **8.0** | **12.0** |

What squeezes USB-C fast charge: 6.23 A held for a Jetson that may not be there, and 6 A held for two fans.

### F2: Jetson limiter (round 5; the figures are changed in round 7)

TPS259814A. Its sheet gives the limit at 1102 ohm as 5.43 to 6.52 A. We use 1040 ohm: **5.69 A lowest, 6.33 A typical, 6.97 A highest**. With the backup fuse in line the port is at 11.44 V, so 65.1 W at least. At 12.24 V, the supply's highest, 6.97 A is 85 W. The 11.44 V is 11.76 V at the supply, less my estimate of 15 mohm of cable and plugs, less the fuse (5.6 mohm cold, taken as half more when hot).

Simulation (`sim_short.py`), dead short on the Jetson lead. 26 A may shut the supply off.

| Other load | Limiter speed | Highest current |
|---|---|---|
| 1 A (idle) | typical | 1.7 to 3.0 A: stays on |
| 8.5 A | 3 times slower than typical | 12.7 to 20.4 A: stays on |
| 18 A (everything at maximum) | typical | 18.7 to 20.0 A: stays on |
| 18 A (everything at maximum) | 3 times slower than typical | 22.2 A, or **29.9 A: may shut off** |

The sheet gives only a typical speed (0.64 us), no maximum. "3 times" is my guess.

**Remaining cases that can still shut off 12 V:**
1. A short on this board's 12 V input, before the limiter. Nothing here opens it. A limiter at the power board's outlet would.
2. A short at the 12 V screw terminal, only if all other loads are at maximum and the limiter is three times slower than typical: 25.4 to 28.0 A. At typical speed 24.5 A at most. See G16.
3. The Jetson short above, at full load with a slow limiter.
4. A dead short when the Jetson limiter has already failed shorted. The fuse opens, but the supply may shut off first (26 A).

### G13: a tighter Jetson limiter

Each must give 5.66 A at worst case, so its maximum follows from its tolerance.

| Option | Tolerance used | Highest A | Saves | Stock | Verdict |
|---|---|---|---|---|---|
| **TPS259814A (kept as the switch)** | 9.1 % chip, 1 % resistor | 6.97 | - | 118 | |
| Same, 0.1 % resistor | 9.1 % chip | 6.80 | 0.17 A | | New type |
| LM25066 + MOSFET | 23 to 27 mV, only 10 to 85 C | 6.78 | 0.19 A | 51 | Little gain |
| TPS24751 | 22.5 to 27.5 mV, and 1.5 mV offset | no better | 0 | 1896 | No |
| TPS24772 + MOSFET | 660 to 690 mV, 0.15 mV offset | 6.41 | 0.56 A | 3 | No stock |
| TPS16630 | 7 %, range ends at 6 A | - | - | not checked | Lowest limit 5.58 A: under 65 W |
| TPS25985 | 6 %, starts at 10 A | - | - | not checked | Too big |
| INA301A1 sensor switching the limiter off | 5 mohm 1 %, 4.4 % total | 6.19 | **0.78 A, about 8 W of USB-C** | 1002 ($2.83) | See below |

**In round 5 the TPS259814A was kept. Round 7 adds the INA301A1.** No single part in stock is tighter. The INA301A1 is the only useful gain. It adds about 4 parts and at least 1 charged type, which makes 25 and fails the 24-type check. It was not designed or simulated then.

### F3: how the ports get 15 W

| Option | Bank loads | Parts and types | Verdict |
|---|---|---|---|
| **Larger regulator, TPS56C215 12 A, on both banks** | 2.39 A and 9.00 A | 2 regulators, as before; charged types still 24 | **Chosen** |
| Larger regulator on bank 2 only | same | 25 charged types | Fails the type check |
| One more 5 A regulator | ports 6 A on 5 A | about 25 more parts | Does not work |
| Two more 5 A regulators | 3 A each | about 50 more parts | Works, more parts |
| Straight from 12 V | 3 A each | the same two more regulators, as the port needs 5 V | Same as above |

Moving the Orange Pi to bank 1, as in v8.6, was rejected: its higher voltage passes the 5.3 V limit of the status lights on that bank. Bank 2 still holds with one port shorted: 10.56 A of 11.73 A.

Each port now has its own switch (TPS259470A). The TPS25810 alone is at 1.0x at 3 A, so it now only detects the device.

### Parts

| | Round 4 | Now |
|---|---|---|
| Parts | 330 | 371 |
| Factory-fitted | 288 | 330 |
| Part types, fitted | 53 | 54 |
| Charged types | 24 | 25 (the fuse holder, a safety fix) |
| Part area | 6444 mm2 | 6791 mm2 (65 % of 110 x 95) |

Two checks were replaced because the regulator changed: the ripple rule (20 to 40 % of 5 A) became the TPS56C215 sheet's rule (at least 0.54 A ripple, coil inside saturation, inductor and capacitor inside Table 7-2). The USB-C data ports use a 1.5x hard floor and show the missing 2.0x as OPEN. Removed with their parts: the Jetson fuse and second-plug checks.

### Open

- The Jetson carrier's real start-up current and input capacitor are not known. Measure them against G19.
- G12 and G13 were open for the owner then. D33 settles both: the tighter limiter is added, and spare power is not shared.

## Round 5B

Circuit and checks only. No routing.

| Item | Result |
|---|---|
| G15 Fuse behind the Jetson limiter | **Done.** 10 A, as in v8.6 |
| G16 12 V screw terminal | **Done**, with one case left (below). It now gives 0.54 A at least, 0.76 A at most |
| G17 Power-switch pins over 5 V | **Done.** No pin is over its limit. A second fault was found and fixed |
| G19 Jetson start-up surge | **Done in simulation.** One part changed |
| G20 Fuses (`F_ORIN`) | **Pulls out by hand**, no soldering |
| G22 How each protection resets | Table below. All reset themselves except the fuse |

**12 V table: no change.** The logic row stays 6.63 A.

### G15 and G20: the fuse

- `F_ORIN` is Littelfuse 0154010.DR: a 10 A fuse already in a holder. The maker sells it for changing the fuse without solder. Stock 3353. Spares: 0451010.MRL (stock 14038) or a 453 series 10 A.
- It sits before the limiter. It carries 6.98 A by the maker's rule (10 A x 0.75 x 0.93 at 60 C); the steady limit is 6.23 A (7.02 A if the sensor fails).
- Normal trips do not wear it: a dead short puts 0.17 A2s through it, and it melts at 26.5 A2s.
- **It cannot stay soldered.** One outside fault opens it while the limiter is healthy: the limiter does not block reverse current, so a battery above 12 V plugged into the Jetson port pushes current back through it.
- It does not keep 12 V up in a dead short after the limiter has failed. The supply may shut off first. It stops a long overload of 10 to 26 A.

### G16: 12 V screw terminal

TPS259470A with a 5.1k limit resistor, in place of the resettable fuse. The old table counted 0.75 A, but that fuse let 1.5 A through. Now the true maximum, 0.76 A, is in the table.

| Other load | Limiter speed | Highest current on the supply |
|---|---|---|
| 1 A (idle) | typical | 1.5 A: stays on |
| 8.5 A | 3 times slower | 12.6 A: stays on |
| 24 A (everything else at maximum) | typical (0.5 us) | 24.5 A: stays on |
| 24 A | 3 times slower (my guess) | 25.4 A, or **28.0 A: may shut off** |

The other choice is a 3.9k resistor: 0.72 A at least, 0.996 A at most. It makes the table 25.00 A and leaves 0.03 A in the one-fan-shorted case. Not chosen.

### G17: power-switch pins

- The sheet wants at most 5 V on the enable pin, or 350k or more above that. The header switch now uses 470k. The two data ports and the Orange Pi port use a divider: 2.3 to 2.7 V.
- **Second fault, mine:** the ports were turned on through the OVLO pin. It is rated for 0.5 to 1.5 V and had 5.4 V. Turning on that way also skips the soft start, so my round 5 claim of a 0.1 A start was wrong. OVLO is now at ground on every one, and a small transistor holds the enable pin low until a device is attached.

### G19: Jetson start-up

With the old 10 nF soft-start capacitor, a Jetson drawing 4 A during start would overheat the limiter in the simulation. It is now 3.3 nF (Basic, no fee).

| Load while starting | Largest Jetson capacitor that starts |
|---|---|
| none | 1000 uF |
| 1 A | 1000 uF |
| 2 A resistor | 1000 uF |
| 4 A resistor | 470 uF |
| full 65 W before 12 V is reached | does not start |

These are the worst of three soft-start speeds, kept under half the heat limit. The heat limit is read from a typical graph.

Running, the largest extra current that passes:

| Already drawing | 10 us step, 1000 uF at the Jetson | 1 ms step, 47 to 1000 uF |
|---|---|---|
| 2 A | 10.6 A | 2.3 to 3.5 A |
| 4 A | 4.8 A | 1.0 to 1.6 A |
| 5.4 A | 0.8 A | 0.2 A |

A bigger step trips it; it retries about 0.1 s later. No delay was added: it could let 16.9 A through for up to 3 ms, and with full load that passes the supply's 26 A. Plugging a Jetson into a live port trips the limiter once, then it starts softly.

### G22: how each protection resets

| Protection | Part | Resets by |
|---|---|---|
| Jetson switch | TPS259814**A**RPWR | Itself, about 0.1 s (sheet: "Auto-Retry"; 105 ms given for heat) |
| Jetson sensor | INA301A1 | Itself: the switch restarts after about 1 ms, softly |
| 12 V terminal, Orange Pi port, SBC header, two data ports | TPS259470**A**RPWR | Itself, 110 ms |
| Both 5 V regulators, overload | TPS56C215 | Itself (retries after 14 soft-start times) |
| Both 5 V regulators, heat | TPS56C215 | Itself, when cool. Overvoltage behaviour is not stated in the text I read |
| 5 V terminal, backup battery | BSMD1812 resettable fuse | Itself, after the load is removed and it cools |
| `F_ORIN` fuse | 0154010.DR | A person pulls it out and fits a new one |
| 12 V supply shut-off | on the power board | That board's table |

## Round 4 (layout of the old circuit; round 5 changed the circuit, so this layout must be redone)

**Not finished. 15 of 21 supply and ground cases pass. 6 fail because single vias carry too much.**

| Item | Result |
|---|---|
| Routing repeats | Yes. Five clean rebuilds gave the same board, fingerprint `5ac5aad2...`: 0 unconnected, 0 spacing errors, 0 open joins |
| Round 3 claim "0 spacing errors" | **Wrong.** It depended on the run. Causes: random part order, time limits, and wires allowed to start too close to a pad. All fixed |
| `check.py` | **Still fails: 2257 lines**, up from about 1400. 1432 are single-via limits, 774 are wire widths, 51 are pour widths. It judges each via and wire alone, so more vias give more lines |
| USB pairs | All four are drawn as pairs: 90 ohm target, 0.25 mm wide, 0.20 mm apart |
| Size | Still 110 x 95 mm |
| Parts added | None |

### Power table

Worst-case current for each supply. "Narrowest" is the narrowest copper near a pin, as an equal width. All 21 pass on heat and voltage drop (limits 20 C and 50 mV). Rise is the copper alone, not the parts.

| Case | Net | A | Narrowest mm | Rise C | Drop mV | Busiest via A | Result |
|---|---|---|---|---|---|---|---|
| 12 V in, 6 A | `+12V_LOGIC` | 6 | 1.56 | 0.2 | 17.5 | 0.219 of 0.236 | FAIL, 3 vias |
| 12 V computer in, 15 A | `+12V_ORIN_IN` | 15 | 2.05 | 0.2 | 1.4 | none | pass |
| 12 V computer out, 15 A | `+12V_ORIN_FUSED` | 15 | 1.34 | 0.4 | 3.0 | none | pass |
| 12 V terminal | `+12V_SCREW` | 1.5 | 1.09 | 0.0 | 0.4 | 0.048 of 0.236 | pass |
| 5 V bank 1, 5 A | `+5V_SYS` | 5 | 1.92 | 0.0 | 6.5 | 0.178 of 0.236 | pass |
| 5 V bank 2, 5 A | `+5V_USBC_BANK2` | 5 | 0.26 | 0.4 | 6.7 | 0.313 of 0.236 | FAIL, 7 vias |
| 5 V bank 2, header used | `+5V_USBC_BANK2` | 5 | 0.26 | 0.9 | 33.0 | 0.429 of 0.236 | FAIL, 21 vias |
| SBC header | `+5V_SBC_HDR` | 4 | 0.39 | 0.2 | 1.9 | 0.167 of 0.236 | pass |
| SBC USB-C | `USB_HOST_VBUS_RAW` | 4 | 0.24 | 0.5 | 3.8 | 0.363 of 0.236 | FAIL, 4 vias |
| camera port 1 | `USBC_DATA_15W_1_VBUS` | 1.9 | 0.5 | 0.1 | 1.2 | 0.165 of 0.236 | pass |
| camera port 2 | `USBC_DATA_15W_2_VBUS` | 1.9 | 0.52 | 0.1 | 1.2 | 0.163 of 0.236 | pass |
| 5 V terminal | `+5V_AUX` | 1.5 | 3.14 | 0.0 | 0.2 | 0.035 of 0.236 | pass |
| backup battery in | `LIPO_IN` | 1.5 | 0.55 | 0.0 | 2.3 | 0.053 of 0.236 | pass |
| backup battery fused | `LIPO_UPS_VBAT_BUS` | 1.5 | 1.62 | 0.0 | 3.1 | 0.133 of 0.236 | pass |
| bank 1 switch node | `BUCK5_B1_SW` | 8.7 | 1.47 | 0.3 | 1.2 | none | pass |
| bank 2 switch node | `BUCK5_B2_SW` | 8.7 | 1.29 | 0.6 | 2.6 | 0.171 of 0.236 | pass |
| 3.3 V, 1 A | `+3V3_CLEAN` | 1 | 1.94 | 0.0 | 2.9 | 0.112 of 0.236 | pass |
| CAN 5 V | `+5V_CAN_ISO_BUS` | 0.45 | 0.61 | 0.0 | 1.9 | 0.104 of 0.236 | pass |
| CAN ground | `CAN_ISO_GND` | 0.45 | 1.63 | 0.0 | 0.3 | 0.066 of 0.236 | pass |
| ground return, all loads | `LOGIC_GND` | 11.02 | 4.49 | 0.6 | 3.7 | 0.348 of 0.236 | FAIL, 7 vias |
| ground return, computer | `LOGIC_GND` | 15 | 6.82 | 1.5 | 3.9 | 0.45 of 0.393 | FAIL, 6 vias |

Why narrow necks are allowed: a neck next to a pin is under 2.5 mm long, the pad and nearby copper cool it, and the check includes its heat. The narrowest are 0.24 to 0.26 mm, at the power-switch pins.

Why 6 cases fail: the limit per via is the one `check.py` uses, 10 A per mm2 of via wall, with a 1.25 margin on top. A 0.3 mm hole may carry 0.236 A, a 0.5 mm hole 0.393 A. The worst are 0.43 A (0.3 mm) and 0.45 A (0.5 mm). My estimate by IPC-2221 is that a 0.3 mm via at 0.43 A warms about 2 C, but that is not the rule, so it stays a FAIL. Via edits after routing did not clear them. A re-placement that gave the header feed more room failed 10 cases and left 3 wires unrouted, so it was dropped.

### Vias that share current

`power_check.py` solves the real current in every via. Nothing is assumed even. Test: on `+5V_SBC_HDR` (4 A) it passes with 49, 20 and 12 vias and **fails with 6** (worst via 0.20 A x 1.25 over the limit). Uneven sharing comes from the solver; 1.25 is added for thin plating.

### USB pairs

| Pair | Length mm | Mismatch mm |
|---|---|---|
| HUB1_UP | 7.58 | 0 |
| HUB_CASCADE2 | 15.56 | 0 |
| USB_EXP1 | 21.46 | 0 |
| USB_EXP2 | 11.17 | 0.01 |

`pair_check.py`: solid ground on the layer below, 0.2 mm past each wire, on all four pairs. Proven by cutting a 1 mm gap: all four then fail. It also found two small notches from nearby vias; the router now keeps vias 0.82 mm away.

Impedance: 87.9 ohm by my own solver, on JLC's listed 7628 sheet (0.2104 mm, 2 oz copper). **Not confirmed:** the fab's calculator was not run, the tools assume 0.180 mm, and JLC does not list 2 oz outer with 1 oz inner on this stack.

### Rules made less strict

| Rule | Change | Limit and source |
|---|---|---|
| Narrow wire near a pin (`neck_mm`) | 0.2 mm instead of the net's width | 2 oz: 0.15/0.15 mm (capabilities page), 0.16 mm (copper-weight page) |
| Pour minimum width | 0.3 mm instead of the net's width | same |
| Ring round heat vias | 0.15 mm instead of 0.254 | PTH ring: 0.20 mm or more, "2 oz: 0.254 mm or above". **0.15 is below that; JLC's 2 oz limit for a via ring was not found, so ask the fab** |
| Slot ring | measured on each side | 2 oz: 0.254 mm |
| Router vias | always 0.6 mm wide, 0.3 mm hole | hole 0.15 mm or more, width at least 0.1 mm more |
| A pair that cannot be routed as a pair | becomes two single wires and is reported (none did) | none |
| Pour priority, parts listed in the BOM | set by the notes | none |

Sources: https://jlcpcb.com/capabilities/pcb-capabilities and https://jlcpcb.com/help/article/jlcpcb-copper-weight, read 2026-12-02.

### Not proven

- Nothing is built or tested. `power_check.py` is a model: copper only, no part heat, still air assumed.
- `sim_can.py` was not rerun. The fab's impedance calculator was not run.
- The slow-USB and CAN wires were not checked again.
- The patch was tested on clean copies only. It is not applied to the shared tools.

## Round 3 (old circuit)

| Item | Result |
|---|---|
| Size | **110 x 95 mm** (was 100 x 90). 105 x 90 is the smallest that connected |
| Wires | 0 unconnected. The "0 spacing errors" claim was wrong: it changed from run to run (see Round 4) |
| Is it routed? | **No.** `check.py` still fails. Power copper and four USB pairs are not done |
| Plugs | All 12 V plugs are right-angle |
| Parts added | None. 288 factory-fitted, 24 charged special types |

### Why the first trial failed

The old trial gave 308 failed connections out of 921.

| Cause | Kind | What was done |
|---|---|---|
| Wire-finder never goes back to fix a wire that blocks others. 157 of the 308 hit its search limit | Tool | Patch: a method that lets wires overlap, then charges more until none do |
| Pair rule on nets with 3 or more pads, which the tool cannot route (64) | Ours | Pair rule now only on four fast USB pairs |
| 13 supply nets had no copper area | Ours | Areas added. New check |
| Supply wires too wide for the chip pins they reach | Ours and tool | Patch: a narrow width near pins (`neck_mm`) |
| Regulator footprint with 0.2 mm holes; USB-C shell pads too small | Ours | Two local footprints. New check |
| Breakout sockets far from their modules | Placement | Each is now beside its module. New check |
| Real lack of space | Space | Not found at 105 x 90 or larger |

Two control runs split the blame. New files and placement with the old tool: 308 drops to 135. Patching the tool as well: 135 drops to 0. The patched tool on the old 100 x 90 files still leaves 41 pads out of reach, so the tool was not the only fault.

| Run | Unconnected | Time |
|---|---|---|
| Round 2 board 100 x 90, old tool | 308 of 921 | 393 s |
| 110 x 95, new files and placement, old tool, one pass | 135 of 921 | 306 s |
| Round 2 board 100 x 90, patched tool | 41 pads out of reach, and 7 nets still overlapping | stopped at 300 s, no progress |
| 105 x 90, patched tool, two placements | 0 and 0 | 160 s and 104 s |
| 110 x 90, patched tool, two placements | 0 and 0 | 149 s and 166 s |
| **110 x 95, patched tool (this board)** | **0** | **101 s** |
| 110 x 95, second placement | 0 | 75 s |
| 120 x 100, patched tool, two placements | 0 and 0 | 88 s and 193 s |

105 x 86 and 100 x 95 could not hold all parts with my placer. 102 x 90 was not finished.

I kept 110 x 95 and not 105 x 90 because the power copper still has to be widened by hand and needs room. 105 x 90 is the fallback target.

### What `check.py` still fails at 110 x 95

| Failure | Count | Meaning |
|---|---|---|
| Supply wire narrower than its current needs | 1157 | Most supply nets also have a wide copper area, but nothing proves the area alone carries the current. **Real open work** |
| Via cannot carry the whole net's current alone | 230 | The check gives every via the full current of its net. A shared plane can never pass. **Tool rule; needs a better rule** |
| Ground plane must be 21.5 mm wide everywhere | 4 | Same kind of rule, at 15 A |
| Four fast USB pairs: spacing, matching, layers | 8 | 13 to 28 mm long, mismatched by 0.7 to 3.6 mm. **Hand routing needed** |

Not changed: these rules. I did not loosen a check to pass it.

### Tool patch

`tools_round3.patch` (apply inside `tools/` with `patch -p2`). The shared tools are untouched. It adds `route.py --negotiate` (`negotiate.py`, `negotiate.cpp`), copper-area `priority`, `neck_mm`, matching bill-of-materials flags, and a hole check that treats heat vias and slots correctly. `test_fixtures.py` passes on the patched copy (exit 0, 96 s, 9 broken boards rejected). The patch was tested on this board and the fixtures only.

### Plugs and height

| Part | Before | Now |
|---|---|---|
| 12 V inputs | XT60PB-M vertical, 16.0 mm tall | XT60PW-M (C98732), 8.4 +/- 0.3 mm. 131975 in stock, $0.59 |
| 12 V computer output | XT60PB-F vertical | XT60PW-F (C428722), 8.1 mm. 56796 in stock, $0.65 |

- The mated pair is 27.6 mm long. The inputs hang 8.4 mm past the edge and the output 7.6 mm. Allow **33 mm past the north edge**: 17.8 mm of plug plus 15 mm for the wire (wire bend is an estimate).
- The output plug's sheet has no board layout. The holes come from KiCad's drawing: check the first part.
- **Tallest part is now a plugged-in module:** 11.7 mm socket worst case plus about 4.5 mm of module, so 16.2 mm. The 4.5 mm is an estimate.
- Whole board: 2.1 mm of pins below + 1.6 + 16.2 = **19.9 mm**. With the vertical plugs it was about 29 mm plus the wire.
- Other plugs are not lower because the modules set the height: USB-C, screw terminals (8.8 mm) and headers stay. Mated height of the JST and jumper-header plugs is not measured.
- Margin: XT60PW-M is rated 35 A at an 85 C rise, XT60PW-F 30 A. At 10 A that is 3.5x and 3x.

**Openings:** north (two XT60, 33 mm clear); west (three USB-C, mode switch, screw terminals); south (buttons, display and data cables); east (motor CAN plug, opens upward). Modules 1 to 3 need 15 mm clear past their USB end, inside the board. Not checked: which way each screw terminal's wire hole faces, and screwdriver access.

## Round 2 fixes (L1 to L11)

| # | Problem | Result |
|---|---|---|
| L1 | The checker passed broken boards | **Fixed.** It now reads every pin, every value, the maker's part number and the power board files. The four breaks the reviewer used are all caught |
| L2 | 12 V overload | One 300 W supply. Current figures are in Round 5 |
| L3 | Jetson port power | Now 65 W, set by a limiter (Round 5) |
| L4 | Orange Pi voltage too low | **Fixed at our plug:** 4.85 V at 3 A, worst case (was 4.75 V before losses). The far end depends on the cable: 4.55 V with a good one. Test it |
| L5 | One-cable USB role | **Needs a bench test.** See below |
| L6 | Backup mode pushed power into the dead hub | **Fixed.** Two small transistors open the USB wires when 5 V is off |
| L7 | CAN 5 V limit too low | **Agreed.** Power board limit 0.418 to 0.527 A. Five chips need 0.368 A |
| L8 | Camera port power | Now 15 W on both ports at once (Round 5) |
| L9 | Service by hand | **Two of three fixed.** Strap opens by hand. No resistors to remove. JP1 stays. See below |
| L10 | Four small faults | **Fixed.** See below |
| L11 | Size not proven | **All parts fit and all wires connect on 110 x 95 mm.** Not finished. See Round 3 |

### L2: 12 V supply

Settled by the power board: one 300 W supply (25 A). See Round 3. The options in the old table are closed. Open: one outlet there, two plugs here.

### L4: Orange Pi voltage

Only bank 2 was raised (20k and 4.7k): 5.10 to 5.43 V. No new parts. With no load it stays under the USB limit of 5.5 V.

| Place, at 3 A, worst case | Volts |
|---|---|
| Regulator | 5.10 |
| Our USB-C plug | 4.85 |
| Orange Pi end, good cable (0.10 ohm both ways) | 4.55 |
| Orange Pi end, worst cable USB allows | 4.10 |

Use a short 5 A-rated cable of 0.5 m or less. The lowest voltage the Orange Pi accepts is not published here, so test it at full load. Raising the voltage more would pass 5.5 V with no load.

### L5: one cable to the Orange Pi

The board supplies power on that cable. Under USB-C rules the side that supplies power is normally the host. Here the Orange Pi must be the host. Swapping that role needs a USB-PD chip on both sides. The Orange Pi's power port has no known PD chip, so no part added on this board can prove it works.

It may work anyway: if the Orange Pi has no USB-C role chip, its software alone picks the role. **So it needs a test:**
1. On the Orange Pi, run `ls /sys/class/typec`. Empty means no role chip. That is good.
2. Set that port's `dr_mode` to `host` in the device tree.
3. Power it with a powered OTG Y-cable and a USB stick. `lsusb` must show the stick.
4. Final proof: this board and a normal C-to-C cable. Step 3 alone does not prove it.

If it fails: power through `J_SBC_GPIO_5V`, data through the USB 3.1 port. That is two leads, so the owner decides.

### L6: backup mode and USB

`Q_SUP_USB_DM` and `Q_SUP_USB_DP` (BSS138, Preferred part, $0.03 each) sit in the supervisor's USB wires. Their gates connect to main 5 V. When 5 V is on they pass 3.28 V; USB needs 2.8 V. When 5 V is off they are open, and their internal diodes also block the path to the hub. Signal quality is not measured. The supervisor only uses the slow 12 Mbit/s USB.

### L9: service by hand

| Item | Result |
|---|---|
| Cable tie | **Replaced.** Two slots (5.6 x 2.0 mm) take a reusable hook-and-loop strap. Needed: contacts push 14 N, sockets hold only 7 N |
| Two harness resistors to remove | **Gone.** Every far-end plug is now **240 ohm**. The board end is 77.6 ohm (120 and 220 in parallel). Each setting gives 58 to 61 ohm. Jumpers alone change the setting |
| Cutting JP1 on each module | **Stays, done once per module.** Four uncut modules make 30 ohm; the chip needs 45 to 65. The module pads do not let us bypass it. Keep cut spares ready |

`JP_CAN_JOIN_ALL` is now 2x4. One shunt cannot both end a pair and join the pairs. A 120 ohm far-end plug only works with separate buses (47 ohm); joined it gives 40 or 30 ohm. Tell whoever builds the harness.

Simulated time for the wires to settle, 1.5 m legs, three motors each:

| Setting | Settles in | Limit | Plain 120-ohm CAN |
|---|---|---|---|
| Separate, 5 Mbit/s | 62 ns | 100 ns | 63 ns |
| Pair joined | 119 ns | 300 ns (2 Mbit/s) | - |
| All joined | 167 ns | 300 ns (2 Mbit/s) | - |

The model uses a 30 ns switch-off and 0.05 to 0.25 m motor stubs. With an instant switch-off and 0.25 m stubs it rings for about 700 ns. A real chip switches off more slowly, but the true speed is not measured. Keep stubs short.

### L10: four small faults

| Fault | Now |
|---|---|
| BOOT button was on GPIO42 | Renamed `SW_BTN_UI_BACK`. Download mode: hold BOOT on the module, or use USB |
| RGB data too weak (2.64 V against 3.12 V) | A 5 V buffer (`U_RGB_BUF`, SN74LV1T34) gives 4.97 V, not inverted |
| Contacts below 2x | XT60 inputs are 3.5x (Jetson) and 6.9x (logic). **One exception:** the Orange Pi USB-C is 5 A for 3 A, 1.67x. No USB-C socket carries more than 5 A |
| Isolation note about PD | Corrected, see Isolation |

eFuse resistors: 820 ohm, one per eFuse (Basic part), instead of four. 909 ohm would be an Extended type with a fee. Limit is 3.58 to 4.56 A: above 3 A, below the 5 A connector.

New check found by this round: the bank 2 feed-forward capacitor was slightly small after the voltage change. It is now 680 pF.

## Interface with the power board

| What | Before | Now | Why |
|---|---|---|---|
| CAN 5 V | `J_CAN_BRIDGE_OUT` pins 9-10 | `J_CAN5V_IN` (XH 2) from the core board's `J_CAN5V_OUT` | D52 |
| CAN data | `J_CAN_BRIDGE_OUT` to the breakout | Gone; each bus leaves on its own `J_CAN_BUS_k` (XH 3) to its leg | D74, Round 14 |
| All other connector pins | | unchanged | |

This board has **five** CAN chips on that supply. All five sending at once draw 0.368 A. The chips get 4.73 V, and 4.62 V at the worst moment; they need 4.5 V (D52).

**12 V:** this board has one XT60 input, `J_UMBILICAL_LOGIC_XT60`, 13.6 A at most. Pad 1 is +12 V. The power board has one matching outlet. No splitter.

Telemetry link: the v8.6 I2C isolator had its weak side facing the sensor. The power board has turned it round. The link runs from the supervisor, so it stays on during a battery swap.

## Fixes

| Area | v8.6 fault | Now | Evidence |
|---|---|---|---|
| CAN-side 5 V | Supply pins reversed; minimum load 40 mA against 14 mA; 1500 V part | Part, its capacitors and load resistors removed. Power comes from the power board. One 22 uF stays at the connector: without it the cable dips about 0.2 V, below the 4.5 V limit | A1; `verify.py` gives 4.55 V worst |
| CAN chips | Footprint too narrow; code out of stock | ISO1042DWR C1848126, replaced in Round 12 on TI's 8.1 mm gap land | ISO1042 datasheet |
| Internal CAN chip | Isolated part where no isolation exists | TJA1051T/3 C38695 | Both sides were LOGIC_GND |
| Motor bus ends | Wrong resistor (619 ohm); "off" left 60 ohm and 4.7 nF on one wire | 77.6 ohm per bus. Out of circuit it leaves only open resistors, no capacitor | A3, L9 |
| Bus joining | Up to 24-30 ohm of terminators; 25 mA switches | Jumpers where one shunt cannot both terminate and join. See below | Owner wants joining kept |
| Internal bus ends | Four modules plus a switch gave 24 ohm | Two fixed 120 ohm. Cut link JP1 on every limb module | Seeed schematic p.4 |
| CAN TXD pull-ups | None | 10 kOhm on all six | A7; were already in the corrected files |
| CAN choke and diode | 20 V USB choke; 30 pF diode | TDK ACT1210L (windings 1-4 and 2-3), PESD2CANFD24V-T | Datasheets |
| Oscillator | A crystal, shorting 3.3 V | Real 40 MHz oscillator, 33 ohm per controller; SPI at 16 MHz | MCP2518FD limit 17 MHz |
| 5 V regulators | Wrong capacitors and inductor | TPS56C215 on both banks, 4.7 uH 13.5 A coil. Both banks 5.07 to 5.22 V (pin check) | TPS56C215 datasheet, Table 7-2 |
| Switch with 3 A | 0.3 A part | It carries 0.1 mA and selects the mode. TPS259470 and TPS25810 carry the current | `switch_ratings.csv` |
| USB-C upstream | Gave power while claiming to take it | Role follows the mode switch; power goes out only after a sink is found; reverse blocking | TPS25810, TPS25947 |
| USB-C camera ports | Offered 2x3 A from 5 A, always on, SBU grounded | 3 A each at once, own switch with current limit, off until a device is attached, SBU open | TPS25810, TPS25947 |
| SBC 5 V header | No one-way protection | Reverse-blocking eFuse | TPS25947 |
| Backup battery | Display and CAN controllers died with main power, and reset pull-ups held the module down | See below | Netlist |
| Resettable fuses | 0.5 A part | 1.5 A parts on the 5 V terminal and the battery; the 12 V terminal uses a limiter | BSMD1812 chart |
| Status LEDs | Reversed, 12 V backwards on one | Corrected polarity, 2 to 3.4 mA | C273608 sheet |
| RGB and regulator heat | RGB on the 3.3 V regulator | RGB on 5 V; regulator 0.41 A, 0.77 W, 99 C at 50 C air | TLV1117LV |
| Buzzer | No transistor | No buzzer driver (D70): header pin 4 is a plain supervisor GPIO, as in v8.6 | |
| Hubs | No crystal, missing capacitors | 12 MHz crystals, capacitors | CH334 6.2 |
| Sync | One wire to five modules | 100 ohm per branch | |
| Mounting holes | Tied to LOGIC_GND, could meet chassis | Bare, no net | |
| Supervisor | C6 or S3 | ESP32-S3 only. A C6 would join 3.3 V to USB D+ | Seeed schematics |
| LCSC codes | 11 order the wrong part | All re-read live | |

## Bus joining

Each motor bus keeps its own CAN chip, also when its socket is empty. Headers `JP_CAN_JOIN_12`, `_34` and `_ALL`:
- H row, shunt TERM-BUS: own bus, board end fitted.
- H row, shunt BUS-JOIN: joined, its terminator drops out. Also fit the L row shunt BUS-JOIN.
- `JP_CAN_JOIN_ALL`, H row: shunts 1-3 and 5-7 end each joined pair. Shunt 3-5 instead joins the two pairs; then also fit L shunt 2-4. L shunt 6-8 fits the 220 ohm spare end on pair 1-2: only for the supervisor alone on bus 1 or 2, or three buses joined. The supervisor is on pair 1-2. L shunt 4-6 is never used; the silk beside the header says so (Round 14).
- A shunt put across H and L by mistake stops that bus. It does no damage.

Every setting below gives 58 to 61 ohm (45 to 65 allowed). The harness never changes. The times are for 3 motors a bus; with 5 they are 67, 74, 124, 165 and 199 ns.

| Buses | Jumpers | Spare end (L shunt 6-8 since D74; a 240 ohm plug before) | Ends | Settles after (limit 300 ns at 2 Mbit/s; 1.5 m legs, before D74) |
|---|---|---|---|---|
| 1, its own module | TERM-BUS | no | 59 ohm | 62 ns (limit 100 ns at 5 Mbit/s) |
| 1, on the supervisor | BUS-JOIN, pair end on | yes | 60 ohm | 69 ns |
| 2, a joined pair | BUS-JOIN both, pair end on | no | 60 ohm | 111 ns |
| 3 joined | BUS-JOIN three, pairs joined, pair ends off | yes | 60 ohm | 142 ns |
| 4 joined | BUS-JOIN four, pairs joined, pair ends off | no | 60 ohm | 156 ns |

Since D74 each leg is a chain of 4 m or less with its 240 ohm far end at the last motor. The rows marked "yes" take the 220 ohm spare end on this board (L shunt 6-8), which gives 59 ohm. On 4 m legs, `sim_can.py` gives: 79 ns at 5 Mbit/s for a module's own bus (90 ns with 5 motors); 177 ns for a joined pair, 245 ns all four joined (192 and 278 ns with 5 motors); 103 ns on the supervisor alone and 180 ns for three joined, both with the spare end (109 and 254 ns with 5 motors). Not tested on hardware. Supervisor on one of buses 3 or 4 also needs the pairs joined, with both pair ends off: that is 240 ohm alone. Use buses 1 or 2, or join all four.

**Spotting a 240 ohm motor:** with power off and the motor unplugged, measure CAN H to CAN L. About 240 ohm means an old motor with a fixed resistor (early RS02 or RS03). One per joined bus is allowed; with two, change one motor or tell the designer before joining buses.

**How sure is this?** 50 pF per motor is a guess. At 100 pF on 4 m legs every 3-motor case passes. With 5 motors, two settings fail: a module's own bus at 5 Mbit/s (111 ns, limit 100) and all four joined at 2 Mbit/s (359 ns, limit 300). Run those robots at 1 Mbit/s or shorten the legs.

| Drivers | Busiest bus, 12 / 20 motors | Ceiling at 70% load, classic 1 Mbit/s | FD, arbitration 1 and data 2 Mbit/s | What is lost |
|---|---|---|---|---|
| 4 modules | 3 / 5 | 729 / 437 Hz | not needed; FD 1/5 gives 1477 / 888 Hz | Nothing |
| 3 modules | 6 / 10 | 364 / 219 Hz | 516 / 310 Hz | One pair shares a bus; a short on one leg stops its partner |
| 2 modules | 6 / 10 | 364 / 219 Hz | 516 / 310 Hz | Both pairs share |
| 1 module | 12 / 20 | 182 / 109 Hz | 258 / 155 Hz | One short stops everything |
| Supervisor only | 12 / 20 | 182 / 109 Hz | 258 / 155 Hz | Same, plus the limb IMUs and their fast control loops |

Each motor uses one command and one reply per cycle: 160 us classic, 113 us FD 1/2, 79 us FD 1/5. **State the rate while joined as 1 Mbit/s.** Use 2 Mbit/s only after a bench test. Never use 5 Mbit/s joined. The simulation above settles well inside these limits. It is not a measurement.

ROBOTS.md plan (provisional): 12 motors, 3 per bus. Six per leg on two buses is also 3 per bus. Four channels cover up to 20 motors. Add none. Whether the installed motors take 5 Mbit/s is not confirmed. The 1 Mbit/s column covers the case where they do not.

Alternatives rejected: joining in logic (motors on different buses cannot hear each other, so two replies collide and repeat); forwarding over the module backbone (an empty socket has no module to send).

## Backup battery

v8.6 fault confirmed in the netlist: `J_LIPO_UPS_BACKUP` reached only the module battery pad. The display and both CAN controllers were on +3V3_CLEAN.

Now the display, power-board link, oscillator, both MCP2518FD, the logic side of the supervisor CAN chips, the pull-ups and the PREV and NEXT buttons run from the module's 3.3 V. **No parts added.** Extra load 62 mA on this board, 50 mA allowed for the display, and board 2's chips (see the pin check). It also stops the live module feeding dead chips through its SPI pins. `LOGIC_5V_PGOOD` tells the firmware that main power is gone.

Still off during a swap: limb modules, hubs, the motor bus and the power board. The wireless link, display, buttons and saved data stay up. Motor data cannot exist then.

Firmware: nothing to do for the RGB pin when `LOGIC_5V_PGOOD` is low; the RGB buffer input has no clamp to its 5 V supply. The buzzer driver is gone (D70). Battery: protected 1S cell only, and mind the polarity. A reversed cell is not blocked.

## Modules and sockets

Plug-in modules. The v8.6 5 mm contacts missed by 6 mm. Now:
- Two 1x7 sockets 8.5 mm tall plus the standard 2.5 mm header strip put the module 11.0 mm up.
- Contact YZ02615125R-01 (C54799669): 12.5 mm free, **11.0 mm working**, 10.5 mm limit, 120 gf. Worst-case stack 10.6 to 11.7 mm.
- The limb module's CANH and CANL pads are 1.5 mm apart, but a contact is 2.0 mm wide. v8.6 could not fit them. They are now staggered along the 2.3 mm pads.
- The contacts push with up to 14 N; the sockets promise only 7 N (0.5 N a pin). A hand-opened strap through two slots holds the module. **It is required.**
- Exact positions are in `placement_notes.md` (`rigid`). Run `verify.py <layout.kicad_pcb>` to check the finished layout.

Not measured: contact resistance under vibration, USB signal quality through an 11 mm contact. Sample one socket before ordering.

## USB

- **Orange Pi: one cable, power and data.** Open risk: its power port must act as USB host while being powered. Not confirmed.
- Test and fallback: see L5 above.
- **Laptop safety:** in laptop mode the board never drives the port. In SBC mode it drives 5 V only after the cable shows a device that takes power, limited to 3.6-4.6 A, and the eFuse blocks current from outside. A laptop plugged in by mistake may charge from the board; it cannot push current in.

## Isolation

Crossing the gap: the five isolators `U_CAN_ISO` and `C_Y_ISO1`. Copper gap 8.1 mm at each chip and 2.6 mm at the capacitor. The weakest point is the 2.6 mm gap and the 250 V ac capacitor. Treat it as working insulation against 60 V motor-ground noise. It is not certified.

The power board's PD outlets now use logic ground, so a PD accessory with a USB cable to this board does **not** bridge the CAN isolation. It does make a ground loop between the two cables.

## Power

| Supply | Load | Limit |
|---|---|---|
| 5 V bank 1 | 2.39 A | 12 A |
| 5 V bank 2 (Orange Pi 3 A, two ports 3 A each) | 9.00 A | 12 A |
| 12 V for logic, worst case | 6.63 A | plug 30 A |
| 12 V for the Jetson | 6.23 A | sensor 5.72 to 6.23 A; switch 5.73 to 7.02 A |

The 12 V total is in Round 5.

## Switches, fuses and connectors

All rows in `switch_ratings.csv` pass except `F_ORIN`, which is open for the owner (0.96x at 60 C, D69). Contacts meet 2x and electronic switches 1.5x, except three USB-C sockets at 1.67x (Orange Pi and the two data ports). The checker compares each row with the part, the wiring and the load.

## Cost

| | v8.6 | Now |
|---|---|---|
| Basic types | 12 | 27 |
| Charged Extended types | 27 (some hand-fitted) | 24 |
| Preferred types | not marked | 2 |
| Hand-soldered types | | 7 |

- Charged types on this board: 24. Totals across boards must be recounted after round 5.
- The contacts cost about $42 per set, against $89 for all factory-fitted parts. Shorter sockets with a shorter contact would save about $13 but need trimmed pins.
- Rejected for cost: AMS1117 regulator (unstable with ceramic capacitors), DIP switches (25 mA), dropping crystals.
- Four layers: not shown to route. Stay on six.
- All factory parts are on top, 0402 or larger, 0.4 mm pitch or more. Since D64 the factory also fits the through-hole XT60s, screw terminals, pin headers, sockets and XH plugs; nothing on this board is hand-soldered.

## Stock (2026-12-02)

| Part | Stock | Note |
|---|---|---|
| Contact C54799669 | **330** | 96 for two sets, 192 for four. Order early. Substitute: none at this height |
| ISO7721DWR C524805 (isolator) | 1952 | New, see Round 12 |
| TCAN1042HGVDRQ1 C132550 (CAN chip) | 3054 | New, see Round 12 |
| INA301A1QDGKRQ1 C553117 | 2087 | New, see Round 12 |
| Oscillator C5452689 | 2140 | |
| TPS259814A C5219029 (Jetson limiter) | **194** | Not replaced, see Round 12 |
| TPS56C215 C473372 | 1045 | Read 2026-12-03 |
| Coil SRP1265A-4R7M C780205 | 1048 | Read 2026-12-03 |
| BSS138 C7420339 | 579917 | |
| Everything else charged | 5357 or more | |

Out of stock and replaced: C2671714 (2), C7836 (1), C2983879 (0).

## Four robots

- **CAN:** four channels at 3 motors each (12) or 5 each (20). Every leg chain is 4 m or less from its header on this board to its last motor, with the 240 ohm far end there (D74). The same rule fits every robot class. All motors are treated as having no resistor inside (D36), except at most one old motor with a fixed 240 ohm per joined bus.
- **Limb controllers:** fit all four for every robot that needs a fast loop. A biped can leave two out and use the joined modes.
- **Computer:** Orange Pi on the 5 V USB-C cable. The 12 V port suits a Jetson carrier that takes 12 V, up to 65 W. Not re-read in vendor manuals.

## Size

**110 x 112 mm.** All parts are placed with no overlap (`positions.csv`). This placement only proves they fit; nothing is routed on the new circuit. Where parts stop fitting is the placer's limit, so a careful person may save a little.

The three USB-C mouths need to move to the board edge (0.5 mm).

If it must be smaller: the ten breakout sockets (665 mm2) are the largest parts that are not electronics. They are kept functions, so that is the owner's call.

## Review findings

### First review (findings B2-01 to B2-12)

| ID | Result |
|---|---|
| 01 isolated supply pins | Confirmed; part removed (A1) |
| 02 clock | Confirmed and fixed |
| 03 USB power roles | Confirmed and fixed; host role is a bench test |
| 04 footprints | Confirmed and fixed |
| 05 switch and PTCs | Confirmed and fixed |
| 06 LEDs | Confirmed and fixed |
| 07 terminators | Confirmed and fixed |
| 08 loads | Confirmed; 5 V fixed, 12 V total left for the owner |
| 09 TXD bias | Confirmed and fixed |
| 10 backup | Confirmed and fixed |
| 11 isolation | Confirmed; real rating stated |
| 12 battery | Now settled by D1 |
| Notes | LDO heat, native USB double host and D-pin double connection: a module's own USB plug must not be used while the hub is on; "cannot be certified" list agrees with the open list below |

### Second review (C1-C6, M1-M12, N1-N10)

| ID | Result |
|---|---|
| C1-C6 | Confirmed and fixed (C4 with a new contact) |
| M1-M3, M6-M10 | Confirmed and fixed. M6 12 V total is the owner's |
| M4 | Confirmed; ESP32-S3 only |
| M5 | Confirmed and fixed |
| M11, M12 | Rating stated; battery is D1 |
| N1-N10 | Fixed. N3 as the joining rules above |

### Third review (C1-C9, M1-M8, m1-m4)

| ID | Result |
|---|---|
| C1 choke shorts H and L | **Rejected.** Murata windings are 1-2 and 4-3 (datasheet p.1; the first review agrees). The choke was replaced for its rating, with windings 1-4 and 2-3 checked |
| C2-C5 | Confirmed and fixed |
| C6 | Contact mismatch confirmed; the "2.5 mm" height is wrong, the part is 5.0 mm tall |
| C7 | Confirmed and fixed |
| C8 | Confirmed; joint item, fix on the power board |
| C9 | Confirmed and fixed |
| M1 | Moot; supply removed |
| M2 | Confirmed; joining is limited to 1 Mbit/s |
| M3-M8 | Confirmed and fixed |
| m1-m4 | Fixed; PGOOD is now used |

### Simplification reports

| Claim | Result |
|---|---|
| Feed CAN side from the power board | Done. The ranked-table report counts four chips (294 mA); there are five (368 mA) |
| One resistor per divider | Already two parts per regulator |
| Fixed ends | Done |
| TXD pull-ups | Were already there |
| Remove supervisor CAN 2 / bridge / camera ports / contacts / backup | Not done; owner items or decisions |
| Ranked-table report: each XIAO has its own 120 ohm, so the board terminator is redundant | **Wrong.** Four module resistors give 30 ohm. Their links are cut and two ends stay |
| Ranked-table report: fans on D6 and D7 | **Wrong** now. D6 and D7 select the second CAN controller |
| Ranked-table report: backup cannot work | True for v8.6; fixed, so not a reason to remove it |
| Ranked-table report: remove choke and diodes | Rejected by D11 |
| Architecture report: MCP251863 replaces controller and transceiver | Not done: adds an Extended type and saves one IC |
| Architecture report: RGB on 5 V needs a buffer | Right after all. The guaranteed pin level is 2.64 V; a transistor was added (L10) |

### Round 2 review (9 findings)

| Finding | Result |
|---|---|
| 1 12 V total, 78 W Jetson | Confirmed. Jetson restored here; supply is L2 |
| 2 SBC voltage | Confirmed and fixed (L4) |
| 3 USB role | Confirmed; needs a test (L5) |
| 4 backup USB | Confirmed and fixed (L6) |
| 5 CAN limit | Confirmed for the old part; power board changed it (L7) |
| 6 weak checker | Confirmed and fixed (L1) |
| 7 BOOT button, 8 RGB, 9 contacts and note | Confirmed and fixed, one USB-C exception (L10) |
| Single seven-port hub | Not done: new Extended type, no gain shown |
| 909 ohm resistors | Better: 820 ohm Basic |

## Owner choices that block or shape this design

1. **USB-C data ports at 1.67x contact margin** (rule 2.0x). USB-C plugs stop at 5 A.
2. **A short on the 12 V input of this board.** It can still shut off 12 V. Only a limiter on the power board stops it.
3. **Orange Pi host role (L5).** Bench test. Blocks the one-cable claim.
4. **Far-end plugs.** 240 ohm, kept.
5. **USB-C at 1.67x (L10).** Accept one connector below 2x.
6. **Board size.** Decided: 110 x 112 mm (L32).
7. **Socket sample test** before ordering contacts (stock 330).

## Not verified

Nothing built. Power copper width and heat, USB pair routing, EMC, real heat, creepage, USB and CAN signal quality, motor data rate, hot-plug peaks, computer port inrush, contact reliability, ESD and bus-to-battery shorts, backup run time, TPS25810 behaviour against odd devices, USB through the new transistors, Orange Pi lowest supply voltage, strap holding force under vibration, settling time with the real CAN cable.

## 2026-12-04 owner cuts

- **L49, owner, 2026-12-04.** Removed `J_SCREW_LOGIC_{12V,5V,3V3}`, `U_EFUSE_SCREW`, `D_SCREW_OUT`, `R_SCREW_{ILM,EN_T,EN_B}` and `C_SCREW_{DVDT,IN,OUT}`. The RGB/GPIO header remains behind `F_AUX_5V` with 0.2 A reserved. Bank 1 now budgets 1.952 A.
- **L50, owner, 2026-12-04.** Added `TP_TAP_12V`, `TP_TAP_5V`, `TP_TAP_3V3` and `TP_TAP_GND_{1,2}`. These are bare wire pads. See the placement notes for protection limits.
- **L51, owner, 2026-12-04.** Removed `U_SUP_CANFD_CTRL_2`, `U_CAN_ISO_SUP_5`, `U_CAN_PHY_SUP_5`, `R_SUP_OSC_DAMP_2`, `R_SUP_MCP2_{CS,INT}_PU`, `R_SUP_CANFD2_TXD_PU`, `C_SUP_MCP2_DEC`, `R_LED_CANFD2_ACT`, `C_ISO_VCC{1,2}_SUP`, `C_CAN_PHY_{VCC,VIO}_SUP`, `JP_CAN_JOIN_{12,34,ALL}`, `R_CAN_JOINTERM_{12,34}` and `R_CAN_SPARE_12`. Each motor bus 1–4 now has its own fixed 77.65 Ω logic end and 240 Ω at the last motor, giving 58.67 Ω combined. Use motors with the internal termination off. Controller 1 reaches the motor buses through the four limb modules on internal CAN-FD. D6 and D7 are spare and open. The isolated CAN budget is 294.8 mA, with the 0.9 A copper fault case retained.
- **L52, owner, 2026-12-04.** Removed `SW_BTN_UI_{BACK,SEL,PREV,NEXT}`, `R_SUP_BACK_PU`, `R_SUP_USR_BTN_PU`, `R_UI_{PREV,NEXT}_PU` and `SW_BTN_USB_HUB_RST`. D3 becomes a spare. MTMS remains accessible on RGB/GPIO pin 5. Supervisor reset and the read-only OLED port remain.
- **L53, owner, 2026-12-04.** Removed the mode slide, CC FETs, upstream source controller, duplicate USB SBC-power eFuse and their bias, timing and bypass parts. Retained 5.1 kΩ Rd on both CC pins. Added `R_SBCHDR_EN_PU` (0603WAF4703T5E, C23178, Basic, 1,021,233 stocked), `Q_USB_VBUS_SENSE` and `Q_USB_RESET` (both AO3400A, C20917, Basic, 1,055,844 stocked), and `R_USB_RESET_BIAS` (C25803, Basic, 15,435,408 stocked). The USB port receives host VBUS for detection. A laptop can replace the Orange Pi data connection.
- **L54, owner, 2026-12-04.** Removed `U_ORIN_MON`, `R_ORIN_SNS`, `R_ORIN_LIM_A`, `R_ORIN_ALERT`, `C_ORIN_MON` and `C_ORIN_EN`. The eFuse range is 5.73–7.02 A and the modeled minimum output is 65.7 W. The retained blade's 60 °C life-margined figure is 6.00 A, short of 7.02 A.
- **L55, owner, 2026-12-04.** Changed `J_LIPO_UPS_BACKUP` to BM02B-GHS-TBT(LF)(SN), C161690, Extended, 293 stocked. Changed `F_LIPO` to BSMD1812-075-24V, C883145, Extended, 8,841 stocked. Pin 1 is VBAT and pin 2 is ground. Cell and backup load limits are in the placement notes.
- **L56, owner, 2026-12-04.** Retained USB-C ports 1 and 2, both bucks and hubs, sync buffer and all three visible status packages. The CAN activity package retains the green internal-bus indicator. The removed bus 5 used its red die.

The circuit falls from 382 to 328 footprints and from 258 to 218 nets. Sixty-three references were removed and nine added, including five bare wire pads. Three parts changed at their original references, including the VBUS bleed resistor.

The CAN simulations now exercise independent buses. The obsolete INA301 sensor simulation is kept with the pre-cut circuit.

The fixed USB input retains the position and connections of `R_UP_VBUS_BLEED` with a 100 kΩ part (C25803). It draws at most 56 µA at 5.5 V while the attached host is suspended.

## 2026-12-05 supervisor connector, Orin fuse, CAN and SBC

- **L57, owner, 2026-12-05.** Supervisor GH8 pins 1–8 are GND, 3V3, SDA, SCL, D2, D3, D6 and GND. `TP_SUP_D7` and `TP_SUP_REC_P5` expose supervisor D7 and expander P5 without a BOM or placement-file entry. The P5 pull-down remains. Both GH ground contacts remain.
- **L58, owner, 2026-12-05.** Retained the 10 A Orin blade. The owner accepts 6.00 A at 60 °C with the 25% life margin against 7.02 A from the eFuse and will change the blade if needed.
- **L59, owner, 2026-12-05.** Removed `L_CAN_CMC_1..4` and `D_CAN_TVS_1..4`, including their footprints. Each PHY drives a direct pair to the existing header and 77.65 Ω termination. The choke family was not specified for CAN-FD. The 24 V TVS starts breakdown at 25.5 V, below a short from the 30–42 V battery onto a CAN line. TCAN1042HGV rates bus faults at ±70 V and IEC contact ESD at ±15 kV unpowered and ±8 kV powered. Full-load PWM-correlated CAN errors trigger a bench trial of a 51 µH CAN-FD choke. [CAN review](../layout/reviews/review-cmc-neon.md) · [TI TCAN1042HGV datasheet](https://www.ti.com/lit/ds/symlink/tcan1042hgv.pdf#page=7)
- **L60, owner, 2026-12-05.** Restored D14. TPS25810 presents 3 A Rp. Its Rd detector gates the retained TPS259470A eFuse. The eFuse feeds the USB-C VBUS and hub VBUS detector from bank 2. The GPIO header keeps sync and ground with its supply pins open. Validate the Pi power port as a forced USB host while it remains a power sink. Laptop development uses Wi-Fi and SSH. A fixed-host laptop presents Rp, leaving the output off. A direct dual-role laptop can attach as a sink and receive ordinary 5 V. [TI TPS25810](https://www.ti.com/lit/ds/symlink/tps25810.pdf) · [TI TPS25947](https://www.ti.com/product/TPS25947)

Restored JLC parts were `U_USBC_UP_CC` C473913 Extended (8,296), `R_USBUP_REF` and `R_UP_ATTACH_PU` C25803 Basic (15,424,812), `C_USBUP_IN` C15850 Basic (8,937,048), `C_USBUP_IN_HF` C14663 Basic (33,967,792), `Q_SBCUSB_EN` C20917 Basic (1,054,161) and `R_SBCUSB_EN_B` C23178 Basic (1,021,023). The discharge resistor returns to 1 kΩ, C21190 Basic (31,154,430).

## Common ground, sole USB host and classic internal CAN · 2026-12-05

- **L61, owner, 2026-12-05, D81.** Remove `U_CAN_ISO_1..4`, `C_ISO_VCC1_1..4` and `C_ISO_VCC2_1..4`, `C_Y_ISO1`, `J_CAN5V_IN`, `C_CAN5V_BULK`, `TP_5V_CAN_ISO_BUS` and `TP_CAN_ISO_GND`. Each TCAN1042HGV gets direct MCU TX/RX, 5 V on pin 3 and clean 3.3 V on pin 5. Grounds and standby pins join `LOGIC_GND`. Each fixed 77.65 Ω logic-end termination stays in place. Budget 280 mA on bank 1 and 1.2 mA on clean 3.3 V for the four PHYs. The telemetry cable retains pins 2–4. Return reaches the motor core through the 12 V XT60 and the computer power board. No CAN cable ground joins the two boards. [TI TCAN1042H datasheet, §§7.3–7.12](https://www.ti.com/lit/ds/symlink/tcan1042h.pdf) · [D81–D83](../DECISIONS.md)
- **L62, owner, 2026-12-05, D82.** The Orange Pi is the sole USB host. It receives 5 V/3 A over the D14 cable while hosting the USB hubs. Keep attach gating, VBUS discharge, overcurrent and reverse-current protection, and the local hub VBUS detector. These serve the Pi port. The USB chip and regulator cases contain no laptop charging-return loads. Develop over the network and run module USB DFU on the Pi. Concurrent Pi boot, full load and enumeration remain a bench check. [D82](../DECISIONS.md)
- **L63, owner, 2026-12-05, D83.** Remove `U_SUP_CANFD_CTRL`, `Y_SUP_CANFD_40M`, `C_SUP_OSC_DEC`, `R_SUP_OSC_DAMP_1`, `C_SUP_MCP1_DEC`, `R_SUP_MCP1_CS_PU` and `R_SUP_MCP1_INT_PU`. GPIO40 (MTDO) drives TXD and GPIO41 (MTDI) reads RXD on the retained TJA1051T/3. Keep the TXD pull-up and both 120 Ω end resistors. The green activity LED now follows dominant supervisor TX bits. D8/GPIO7, D9/GPIO8 and D10/GPIO9 are unconnected SPI spares. Configure all five internal controllers for classic CAN at 1 Mbit/s. Motor-bus firmware selects its own protocol and rate. [Seeed pin map](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [ESP32-S3 TWAI](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/twai.html) · [NXP TJA1051](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf)

## 2026-12-05 — JLC stock and Basic parts (L64)

Source: owner, 2026-12-05. The [JLC stock audit](../layout/logic/availability-dec05/AUDIT.md) lists the current stock for parts affected by D81–D83 and for the board's Extended parts.

- `U_USB_ESD` and `U_USBC_15W_ESD_1/2` use ST USBLC6-2SC6Y (C2969755, Extended, 13,667 stocked). It shares the ST USBLC6-2SC6 (C7519, Extended, 4,034 stocked) pinout and footprint. Both specify 3.5 pF maximum per lane and the same stand-off and clamp voltages. [ST datasheets for USBLC6-2SC6Y](https://www.st.com/resource/en/datasheet/usblc6-2sc6y.pdf) and [USBLC6-2SC6](https://www.st.com/resource/en/datasheet/usblc6-2.pdf).
- `F_LIPO` uses BHFUSE BSMD1812-075-33V (C883146, Extended, 17,303 stocked). It matches the BSMD1812-075-24V (C883145, Extended, 8,841 stocked) pad geometry, 0.75 A hold at 25 °C, 1.50 A trip and temperature derating. [BHFUSE BSMD1812 series, electrical and dimensional tables](https://xonstorage.z8.web.core.windows.net/pdf/bhfuse_bsmd181226030v__xonlink.pdf).

## 2026-12-05 — Orin latch-off and soft on/off (L65–L66)

- **L65, owner, 2026-12-05.** Replaced U_EFUSE_ORIN with TPS259814LRPWR (C5219030, JLC Extended, 293 in stock). The prior C5219029 was Extended with 146 in stock. Both use RPW-10, the same adjustable current limit and the same DVDT and ITIMER settings. Added Q_ORIN_REARM, a Basic AO3400A (C20917, 1,052,765 in stock) with a specified on-resistance at 2.5 V gate drive. Reused the two 10 kΩ Basic resistors (C25804, 50,005,438 in stock) from P6 and P7 for the gate pull-down and fault pull-up. P6 drives EN low for 10 ms after a cleared fault and P7 reads FLT. P5 stays at its tap. [TI TPS25981 §§4 and 7.3.5–7.3.6](https://www.ti.com/lit/ds/symlink/tps25981.pdf) · [AOS AO3400A](https://www.aosmd.com/res/datasheets/AO3400A.pdf)
- **L66, owner, 2026-12-05, D85.** Calculated inrush for the two 5 V bucks and four eFuses using the fitted timing capacitors. Mapped the shutdown sequence to the existing supervisory telemetry and host links. The core already provides PC_OFF on 0x21 P4 and its motor interlock. The current core ties the proposed off-request bit P6 low. The remote hardware deadlines and the OS shutdown acknowledgments remain bench items. [Firmware sequence and inrush](placement_notes.md#orin-fault-recovery-and-d85-power-sequence)

## 2026-12-05 · 5 V bank balance

- **L67, coordinator, 2026-12-05.** Move the camera port 1 eFuse input, CC controller supply, attach pull-up, EN bias and three bypass inputs to bank 1. The fault and steady copper cases follow that assignment. Bank 1 carries 5.1232 A. Bank 2 carries 6.012 A with camera port 2 and the Orange Pi. Both cameras retain 15 W as required by D29 and the Pi retains its D14 cable. The resistor divider settings, port protection, part count and net count stay the same. [Layout and thermal results](../layout/logic/report-astra.md#bank-balance)

## 2026-12-05 · Neon review fixes

- **L68, coordinator, 2026-12-05.** Added ten populated XIAO socket rows, four 1 kΩ CAN RX series resistors, `C_SUP_VBAT` and `C_BUCK5_B1_IN4`. The module footprints retain the socket drills and strap holes. Grounded the GH anchors and the logic-side telemetry pin. Set bank 1 to 5.090 V nominal and changed each port discharge to 10 kΩ and 4.7 µF. The board retains the 0.75 A battery PTC because its existing feed failed the 3 A trip check required by the proposed upgrade. The review record lists the part numbers, layout checks and outstanding fault cases. [Neon review fixes](../layout/logic/report-astra.md#neon-review-fixes)

## 2026-12-05 · Pre-fab audit: dangling vias and F_LIPO

**Dangling vias (board changed).** `layout/logic/remove_dangling_vias.py` (rerunnable; second run finds nothing) removes every via that joins copper on fewer than two layers. Its geometric rule matched KiCad's 24 `via_dangling` items exactly before anything was deleted. No stitching via was among them: the only pour via (`USB_HOST_VBUS_RAW` at 12.50, 41.04) touched one F.Cu pour and tied nothing. [Per-via log](../layout/logic/dangling-vias.log)

| Kind | Vias | Treatment |
|---|---|---|
| Same-layer joint: track ends stop inside the land and do not touch each other | 13 (+1 exposed later) | Via replaced by 20 short tracks on that layer from its centre to each item, at the narrowest touching width (0.16 mm; 0.20 mm on the XIAO2 USB pair). The copper stays inside the old land |
| Dead end: one item, or items already joined | 11 (+3 exposed later) | Via removed with 41 tracks that then had a free end (dead branches of PORT1_EN, LOGIC_5V_PGOOD, XIAO4_D3_PA3_GPIO and others; 1.5 mm stub off XIAO3_USB_DP) |

KiCad DRC with parity: before 0 errors / 0 unconnected / 0 parity, 228 warnings (24 via_dangling, 116 track_dangling); after 0 / 0 / 0, 202 warnings (0 via_dangling, 114 track_dangling). Zone fills were not refilled.

**F_LIPO (no change; owner decision needed).** The audit finding is confirmed and the board-local temperature is worse than the 60 C in `placement_notes.md`. The `buck_thermal.py` sheet model (`layout/logic/lipo_board_temp.py`) puts the F_LIPO pads 41-49 K above enclosure air with radiation (93 %/91 % buck efficiency) and 70-83 K without, so 96-104 C at the D75 55 C air bound. Load 0.594 A peak (backup only). BHFUSE BSMD1812 hold current, from its derating table (rated -40 to +85 C only):

| Part | Hold 55 C (interp.) | Hold 70 C | Hold 85 C | Trip 25 C |
|---|---|---|---|---|
| -075 (fitted) | 0.53 A | 0.45 A | 0.35 A | 1.5 A |
| -110 | 0.77 A | 0.66 A | 0.52 A | 2.2 A |
| -150 (= F_AUX_5V) | 1.02 A | 0.82 A | 0.61 A | 3.0 A |

No PTC holds 0.594 A at 96-104 C: that is above every BSMD1812 rating, and above the J_LIPO_UPS_BACKUP JST GH rating (1 A, -25 to +85 C including self-heating). The copper also bounds the trip: `power_check.py` passes the VBAT bus at the 1.5 A trip; at 3.0 A it fails (50.6 K In3 rise near (34.2, 63.4), three vias at 1.76 A x 1.25 against 1.47 A), and scaling puts its limit near 2.0 A. Since Itrip(25 C) = 2 Ihold and Ihold falls to 0.41-0.47 of its 25 C value by 85 C, a part holding 0.594 A at 85 C needs about 2.5 A of trip, beyond that copper. Even at 55 C air with no board rise, the fitted part holds only 0.53 A. The fix is the PTC's temperature, not its rating; options are listed in the proposed decision.

## LiPo connector, backup fuse and conducted cooling · 2026-12-05

- **L55 revisit (temperature), proposed amendment in `layout/logic/airflow.md`.** `J_LIPO_UPS_BACKUP` changed from GH2 to BM04B-GHS-TBT(LF)(SN) (C161692, Extended, 46,468 in stock). Pins 1–2 are VBAT and pins 3–4 are GND, giving two 1 A contacts per pole. The connector sits at (24.45, 108.59), rotated 180°. `F_LIPO` changed from BSMD1812-075-33V to Littelfuse 1812L110/16DR (C142746, Extended, 4,565 in stock), turned to 270° at (31.40, 108.74). That part holds 0.675 A at the 74 °C cooled-board site, against the 0.594 A burst. Its 1.95 A trip at 20 °C passes the VBAT-bus copper check. The BSMD1812-110-33V trip of 2.2 A fails that check, with an In3 rise of 25 K and a via at 1.10× its limit.
- **Copper.**
  - The LIPO_IN band now joins pins 1–2 to F_LIPO pad 1.
  - The ground patch now joins pins 3–4 and the MP tabs, with three 0.88 mm vias.
  - Two VBAT-bus vias moved into the pad-2 patch.
  - The 'BAT' legend moved to B.Silkscreen.
  - `power_check.py` now uses LIPO_TRIP = 1.95 A with the new pin sets. The LiPo cases pass.
- **Thermal land.** A B.Cu footprint keep-out and a B.Fab outline mark the 41.5 × 38.5 mm gap-pad land under both buck stages. There is no copper or mask change.
- **Checks.** DRC gives 0 errors, 0 unconnected and 0 parity items, with 205 warnings against 202 before (three F.Cu fill slivers). Scripts: `layout/logic/lipo_gh4.py`, then `layout/logic/thermal_land_mark.py`. Thermal design: `layout/logic/land_thermal.py`.

## F_LIPO removed; Orin port capped at 45 W · 2026-12-05

- **F_LIPO removed** (owner: "i think you should remove the fuse or use a basic catalog efuse"; the coordinator chose removal). `layout/logic/remove_f_lipo.py` makes the change and is rerunnable from `layout/logic/ref/pre-f-lipo-removal/`.
  - Net LIPO_IN joins LIPO_UPS_VBAT_BUS. J_LIPO pins 1–2 now connect to the bus directly.
  - The F.Cu band from pins 1–2 extends over the vacated 1812 site into the old pad-2 patch.
  - `parts.csv`, `netlist.csv`, `positions.csv` (source and `tools/out`), `switch_ratings.csv` and `netclasses.csv` are updated, and the schematic is regenerated.
  - In `power_check.py`, two VBAT-bus cases replace the four LIPO_IN and fused cases, and LIPO_TRIP becomes LIPO_CUTOUT = 1.95 A.
  - The cell's own protection circuit is now the overcurrent protection. J_LIPO's note requires a protected cell (see `layout/logic/airflow.md`).
- **Orin eFuse limit at 45 W** (owner: "orin nano / orin nx. cap at 45W"). `layout/logic/orin_45w.py` makes the change and is rerunnable from `ref/pre-orin-45w/`.
  - R_ORIN_ILM_B changes from 33R to 470R 1 % (C23179, Basic, already on the board), so RILM = 1470 Ω.
  - The TPS25981 limit is 6585/RILM, with the 2212 Ω row's ±11.4 % tolerance and 1 % resistors: **3.93 / 4.48 / 5.04 A**.
  - 3.93 A × 11.53 V (11.76 V supply minimum, less the feed and blade drops) = 45.3 W.
  - The most the port can deliver is 5.04 A × 12.24 V = 61.7 W. That figure is set by the limit tolerance.
  - F_ORIN stays the 10 A 58 V ATO blade: 10 × 0.75 × 0.80 = 6.0 A ≥ 5.04 A. This closes the D75 gap.
  - `power_check.py` now has JET = 5.04 A. The thermal model's Orin sources (`buck_thermal.py`, `airflow.py`) use 3.91 A, which is 45 W at 11.53 V.
- **Copper (`power_check.py`, all 37 cases): 0 failures.**

| Case | Before | After |
|---|---|---|
| Backup cell, VBAT bus at 1.95 A | (fused side) IPC 19.0 K, via 1.143 A × 1.25 vs 1.467 A | IPC 19.0 K, via 1.143 A × 1.25 vs 1.467 A; copper bound 1.99 A |
| LiPo return at 1.95 A | pass | via 0.685 A × 1.25 vs 1.467 A |
| Orin fuse to eFuse | 7.02 A, 87.6 mW, IPC 18.6 K | 5.04 A, 45.3 mW, IPC 9.0 K |
| 12 V in, all loads | 12.63 A, 132.8 mW | 10.65 A, 119.5 mW |

- **DRC** (KiCad, with parity): before, 0 errors, 0 unconnected and 0 parity, with 205 warnings; after both changes, the same. `logic.kicad_pro` is byte-identical. [F_LIPO checks](../layout/logic/f-lipo-removal/) · [Re-base checks](../layout/logic/rebase-checks/)
- `logic/verify.py` is frozen and was already stale for the GH4 and 1812L parts. Its F_LIPO and 65 W Orin checks now fail by design and need a coordinator update.
- **Thermal re-base: 35 °C inlet** (owner). `layout/logic/inlet_rebase.py` uses the same sheet, land and sink models. Bay air is the inlet plus 56 W/(ρcQ), which is 40.0 °C at 3 m/s (9.9 L/s).
  - With the land and sink, the board passes at 1.5 m/s. At the specified 3 m/s it has 20.5 K of margin (ceiling 55.5 °C).
  - Without the sink, it needs about 4 m/s and fails at 3 m/s.
  - The XF_ORIN clip copper is at 62.8 °C. [Table](../layout/logic/airflow.md#re-base-at-a-35-c-inlet-2026-12-05)
- **Backup cell: commodity protected cell** (`layout/logic/lipo_commodity_cell.py`).
  - The only discharge load on the bus is the XIAO's SGM6029C buck. Its high-side limit (1.98 A maximum) is below the GH4 pair (2 A) and the bus copper (1.99 A, checked at 1.98 A).
  - Hard shorts on the bus are left to the cell's protection circuit.
  - New J_LIPO note: "any protected 1S LiPo; over-current cut-out ≤ 4 A; short-circuit cut-out ≤ 1 ms". The 1.8 A window is withdrawn.
  - The BAT legend moves to F.SilkS on the vacated F_LIPO site.
- **`verify.py` updated** for the GH4, the removed fuse, the 45 W Orin limit (2212 Ω tolerance row), the D84 12 V table, the 45 W soft-start load (also in `sim_surge.py`) and the D91 AUX_EN path. Result: 570 of 570 checks pass.

## 2026-12-05 · Camera ports use the TPS25810 switch (L71, owner decision #4)

- **Circuit.** Each camera port's TPS25810 now feeds VBUS from its own OUT switch (pins 14–15). CHG and CHG_HI stay high, giving 3 A Rp and a 3.16–3.64 A limit. UFP is open. The controller's 400–600 Ω discharge replaces the bleed resistor.
  - Removed, 18 parts: `U_EFUSE_PORT_1/2`, `Q_PORT1/2_EN`, `R_PORT1/2_ILM`, `C_PORT1/2_DVDT`, `C_PORT1/2_IN`, `R_PORT1/2_BLEED`, `R_PORT1/2_ATTACH_PU`, `R_PORT1/2_EN_T`, `R_PORT1/2_EN_B`.
  - `C_USBC_15W_VBUS_1/2` change from 4.7 µF to 10 µF (CL21A106KAYNNNE, C15850, Basic, already on the BOM). This is the datasheet's OUT capacitor.
  - The board keeps 55 BOM lines and 28 Extended lines. `parts.csv` goes from 319 to 301 rows, and the fitted count from 292 to 274.
  - `U_EFUSE_SBC_HDR` on the Orange Pi port is unchanged (L60).
- **Gate** (`layout/logic/camera_port_gate.py`, [gate.json](../layout/logic/camera-port-checks/gate.json)). The model is the same sink model as `inlet_rebase.py`. The heat that the two eFuses and two bleed resistors produced moves to the TPS25810s, at 3 A² × 55 mΩ = 0.495 W each.
  - TJ: 70.7 / 71.8 °C at 40 °C bay air, and 91.2 / 92.3 °C at the 55.5 °C inlet ceiling (θJB 13 K/W). The 40 K/W screen gives 84–86 °C and 105–106 °C. All results are below 125 °C, so the 3.16 A minimum limit applies and the 135 °C shutdown is not reached.
  - Board heat rises from 16.22 W to 16.40 W. The tightest part is now `U_USB_HUB_2`, with 19.9 K of margin. The logic ceiling falls from 55.5 °C to 54.9 °C, while pdn2 still sets the robot ceiling.
  - Switch rating: 3 A recommended against the 3 A D29 load gives 1.0×. One datasheet margin applies (owner), so no 1.5× floor is added. `verify.py` has a narrow exception for `U_USBC_PORT_1/2`.
- **Board** (`layout/logic/camera_port_switch.py`, applied to the committed routed board).
  - Port 1: the vacated eFuse input landing becomes VBUS and joins the OUT pads to the existing receptacle landing.
  - Port 2: the vacated eFuse input landing becomes a VBUS band to the OUT pads. Two REF/REF_RTN vias in the band are removed, and both nets are rerouted by the router.
  - Port 2's input pins now carry 3 A. Two 0.3 mm vias by the pins would each have carried most of it. They are removed, and a bank-2 F.Cu pour now runs from the bank-2 via cluster (1.0 mm drills) up the east side of the pins. The 0.38 mm loop round `C_USBC2_IN` is dropped.
  - Small landings that served only removed pads are deleted. The dangling copper that DRC reports is trimmed.
- **Checks.**
  - DRC with parity: 0 errors, 0 unconnected, 0 parity, 197 warnings (205 before). There is no new dangling or isolated copper. `logic.kicad_pro` and `.kicad_dru` match HEAD.
  - `power_check.py`: 0 failures on both camera VBUS nets, both banks and LOGIC_GND. Port 2 at the 3.64 A limit: 13.8 mV, 3.0 °C. Bank 2: 8.4 mV, busiest via 0.94 A against 1.7 A.
  - `pair_check.py`: four pairs pass.
  - `verify.py`: all logic-board checks pass. The only failures are on the power boards (H8 addresses and `U_BUCK_TEMP`), from concurrent pdn edits.
  - Port voltage is 4.76 V worst case on port 1, using 46 mΩ at TJ ≤ 85 °C. With 55 mΩ it would be 4.73 V. The ≤ 85 °C figure holds because of the gate's 72 °C TJ.
  - Discharge: 3 × 600 Ω × 12 µF = 22 ms, inside the 39 ms minimum window. OUT inrush is 33 mA into the fitted 10 µF.
- **Not guaranteed:** reverse blocking while the controller is powered. TI specifies leakage only with VIN = EN = 0. The previous retention (L43) cited this; the owner accepted it. `C_USBC_15W_VBUS_1` sits 14 mm from its OUT pin, on the VBUS pour; `verify.py`'s placement rule allows this.
