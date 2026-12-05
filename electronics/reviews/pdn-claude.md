# Board 1 (power distribution): review

**Verdict: do not lay out this board yet.** In its normal flight setting it never switches motor power on. The parts list orders several wrong parts. Two wiring faults can start a fire.

**Words used here**
- *Hot-swap*: the LM5069 chip and two transistors (FETs) that connect the battery to the motors.
- *Ideal diode*: the LM74700 chip and two FETs that let current flow only out of the battery.
- *Body diode*: a diode built into every FET. It conducts one way even when the FET is off.
- *Chopper*: a switch that burns braking energy in a resistor.
- *UVLO / OVLO*: the too-low and too-high voltage cutoffs.
- *Brick*: the isolated 12 V supply.

Evidence is marked **V** (VERIFIED: netlist, datasheet, or live LCSC/JLCPCB page) or **N** (NOT VERIFIED).

## Findings

| ID | Severity | Fault |
|---|---|---|
| C1 | CRITICAL | Voltage cutoffs are wrong by 2x; motors get no power |
| C2 | CRITICAL | Seven LCSC numbers order the wrong part |
| C3 | CRITICAL | Two switches together short the battery |
| C4 | CRITICAL | No fuse |
| C5 | CRITICAL for 12S-14S | Brake resistor is always on |
| C6 | CRITICAL | Startup power is 7x the claim; FETs can fail |
| M1 | MAJOR | Master switch does not disconnect the motors |
| M2 | MAJOR | Surge clamp acts too late to protect the chips |
| M3 | MAJOR | Reversed battery destroys the 5 V supply |
| M4 | MAJOR | Fan chip is wired to the wrong pins |
| M5 | MAJOR | Motor power can come back by itself |
| M6 | MAJOR | Nothing limits the motor bus if the brake resistor fails |
| M7 | MAJOR | A battery plug fits the motor ports |
| M8 | MAJOR | 24 V supply is under-built and overloaded |
| M9 | MAJOR | A 5S pack cannot run RS02 motors |
| M10 | MAJOR | 100 A and 30 A ratings are unsupported |
| m1-m9 | MINOR | Listed near the end |

## Critical

### C1. Voltage cutoffs
`U_HOTSWAP` pins UVLO and OVLO; `R_UV_TOP`, `R_UV_M18_BYP`, `R_UV_BOT`, `R_OV_TOP`, `R_OV_BOT`.

The document assumes the chip trips at 1.25 V. It trips at **2.5 V** (LM5069 SNVS452G sec. 7.5, p. 5; **V**). Turning on also needs an extra 21 uA x top resistor.

| Setting | Claimed | Turns off below | Turns on above |
|---|---|---|---|
| 10S-14S | 28.75 V | 2.5 x (1 + 220/10) = **57.5 V** | +4.6 V = **62.1 V** |
| 5S | 15.00 V | 2.5 x (1 + 110/10) = **30.0 V** | +2.3 V = **32.3 V** |
| Too high | 55.17 V | n/a | 2.5 x (1 + 220/5.1) = **110 V** |

| Battery | 10S-14S setting | 5S setting |
|---|---|---|
| 18 V | never starts | never starts |
| 36, 42, 50.4, 58.8 V | never starts | starts |

There is no useful over-voltage cutoff.

**Fix:** set `R_UV_BOT` to 21.5 kohm (5S: off 15.3 V, on 17.6 V; 10S: off 28.1 V, on 32.7 V). Set `R_OV_BOT` to 10.5 kohm (54.9 V). A full 14S pack (58.8 V) then cannot start, and 60 V parts leave no safe room for it. Drop 14S.

### C2. Wrong parts ordered
All **V** on the product pages.

| Part | Should be | The number actually buys | Result |
|---|---|---|---|
| `D_TVS_IN` C2836932 | 60 V two-way clamp | 5.0SMDJ36A: 36 V one-way, breakdown 40 V | Conducts on a 42 V pack; reversed battery is a short |
| `R_SHUNT` C268356 (JLCPCB; missing on LCSC) | 0.5 mohm | 470 nH coil, 7.4 mohm | Current limit becomes 55 mV / 7.4 mohm = 7.4 A |
| `D_BRAKE_FREEWHEEL` C128482 | 100 V diode | 180 uF 16 V capacitor | No diode; 16 V part on the motor bus |
| 22 kohm, 5 places, C17520 | 22 kohm | 2.2 kohm | "5.31 V" rail becomes 1 + 2.2/5.1 = **1.43 V**; logic and chopper dead |
| 10 ohm, 8 places, C17471 | 10 ohm | 150 ohm | Slower gates; wrong filter and snubber |
| 47 uF 35 V, 6 places, C15850 | 1210 size | 10 uF 25 V, 0805 size | Too little capacitance; 23 V on a 25 V part |
| `C_PE_YCAP`, `C_BRAKE_SNUB` C106200 | 2.2 nF 2 kV | 100 pF 50 V, 0402 size | Overvoltage; wrong size |

C397841 (inductors) and C45787 (input capacitors) have empty pages: not confirmed.

**Fix:** re-select every line from its live page.

### C3. Battery short
`SW_ONBOARD_MASTER_PWR`, `J_MASTER_PWR_SCREW` (**V**, netlist).

Slide OFF ties `SYS_PWR_EN` to `PWR_GND`. An external switch on the screw terminal ties `SYS_PWR_EN` to `VBAT_RAW`. Slide OFF plus external ON is a direct battery short, through a 0.5 A slide switch, with no fuse.

**Fix:** leave slide pin 3 unconnected (`R_SYS_EN_PD` already pulls the net low). Add a series resistor and a small fuse.

### C4. No fuse
No fuse exists in the netlist or BOM (**V**). The hot-swap limits at 97-123 A and fast-trips at 160-260 A (LM5069 sec. 7.5, divided by 0.5 mohm). A limb wire can burn first. Everything on `VBAT_RAW` and `VBAT_PROT`, including the brick, is ahead of the hot-swap. If a hot-swap FET fails shorted, nothing disconnects the motors.

**Fix:** a battery fuse rated for the pack's short-circuit current, a fuse per limb port, and 15 A slow-blow for the brick (Mornsun datasheet p. 5).

### C5. Brake resistor always on (12S-14S)
`U_CHOP_COMP`. It turns on at 405.5 mV, not 400 mV (TPS3701 sec. 6.5, **V**): 0.4055 x 118.74 = **48.15 V** (47.5-49.0 V, before resistor error). It releases at 47.5 V. A full 12S pack is 50.4 V, so it never stops.

Heat = V x V / R:

| Resistor | 48 V | 50.4 V | 58.8 V |
|---|---|---|---|
| 10 ohm | 230 W | 254 W | 346 W |
| 4.7 ohm | 490 W | 540 W | 736 W |
| 2 ohm | 1152 W | 1270 W | 1729 W |

No resistor value, wattage or thermal cutoff is specified. At 10S (42 V) it stays off in normal use.

**Fix:** put the threshold above the full pack voltage. Choose the resistor from measured braking energy. Keep R above 1.6 ohm for a 30 A connector. Add a thermal cutoff and an on-time limit.

### C6. Startup power, FET safety, precharge
`R_HS_PWR`, `C_HS_TIMER`, `Q_HS_1/2`.

LM5069 eq. 9 gives power limit = RPWR / (1.3e5 x Rs) + 1.18 mV x V / Rs = 338 W + 2.36 W per volt. The claim is 63.8 W. Fault time is 0.1 uF x 4 V / 85 uA = **4.7 ms** (2.8-9 ms with tolerances); the claim is 2.88 ms. Safe current is read from CSD19536KTT Fig. 4-10 (25 C, approximate).

| Bus | Power limit | Current | One FET's safe current | Largest total capacitance that starts: typical / worst |
|---|---|---|---|---|
| 18 V | 381 W | 21 A | 36 A | 10.7 / 6.4 mF |
| 36 V | 423 W | 11.8 A | 12.2 A | 3.0 / 1.8 mF |
| 42 V | 437 W | 10.4 A | **9.6 A** | 2.3 / 1.4 mF |
| 50.4 V | 457 W | 9.1 A | **7.2 A** | 1.7 / 1.0 mF |
| 58.8 V | 477 W | 8.1 A | **5.7 A** | 1.3 / 0.8 mF |

Parallel FETs do not share reliably while partly on, so one may carry it all. Heat cuts the margin further. The "-2" chip repeats the stress after each fault. At 50.4 V and up, the sense signal (4.1-4.5 mV) is below TI's 5 mV accuracy minimum (sec. 9.2.1.2.3).

**Precharge is needed** if the 12 motors total more than about 2.1 mF at 42 V (175 uF each; 100 uF each worst case). RS02 capacitance is not in the files. Motors drawing power during startup lower the limit.

**Fix:** add a resistor precharge path or a slow gate ramp, use a 1 mohm shunt and lower current limit, and use the latching LM5069-1. Measure motor capacitance first.

## Major

**M1. Master switch.** With EN low, current still passes through the ideal diode's body diode (LM74700 sec. 9.4.1, **V**). Nothing lets `SYS_PWR_EN` turn the hot-swap off. Motors stay powered, and 50 A x about 0.8 V = 40 W heats the FETs. The INA238 ALERT pin may pull UVLO low when unpowered, but that exceeds its VS + 0.3 V rating (effect **N**). Standby drain is about 3 mA and up to 11 mA (LM5069 0.5-0.65 mA; brick 2-10 mA; dividers 0.4 mA), not under 5 uA.
*Fix:* make `SYS_PWR_EN` also pull UVLO low, and add a real battery disconnect.

**M2. Surge clamp, as named.** It clamps at 96.8 V (distributor data, **V**). Limits are lower: LM74700 65 V, LM76005 65 V, LMR36520 70 V (**V**), motors 60 V (from the document). The brick says hot plug is "unavailable" and wants 220 uF at its input; 100 uF is fitted.
*Fix:* 100 V-class parts ahead of the hot-swap, a lower clamp, and more input capacitance.

**M3. Reversed battery.** LMR36520 EN connects straight to the battery through the master switch. Its minimum is -0.3 V (sec. 6.1, **V**); it would see -42 V. EN may also exceed VIN + 0.3 V at power-on.
*Fix:* feed EN from `VBAT_PROT` through 100 kohm and gate it with a transistor.

**M4. Fan chip `U_PDN_FAN_CTRL`.** Netlist against Microchip DS20006532A Table 3-1 (**V**):

| Pin | Real | Wired as |
|---|---|---|
| 4 | ADDR_SEL | Fan 1 tach |
| 6, 8 | TACH1, TACH2 | Fan 2, 3 tach |
| 10, 14 | TACH3, TACH4 | ground |
| 11, 12 | CLK, ALERT | Fan 4 PWM, tach |
| 13, 15, 16 | PWM4, PWM5, TACH5 | address net |

Speed readings are crossed and fan 4 has no drive. A 10 kohm address resistor gives 0x2C (Table 5-1), not 0x4D.
*Fix:* redo the pin map; use 33 kohm for 0x4D.

**M5. Motor power returns by itself.** TMP1075 trips at 80 C and releases at 75 C by default (reset values 5000h / 4B00h, **V**), re-arming the hot-swap. The LM5069-2 also auto-retries. *Fix:* use a latching fault that needs a person to reset it.

**M6. Regeneration.** The ideal diode blocks current back to the battery (LM74700 sec. 9.4.2.3, **V**). All braking energy must go into capacitors and the chopper. The motor bus has no clamp, so an unplugged resistor lets it climb past 60 V. Opening the hot-swap cannot stop braking energy. After E-stop only the LED (220 kohm) slowly drains the bus. *Fix:* add a bus clamp, a bleed resistor and a resistor-present check.

**M7. Connectors.** Battery inputs `J_BAT_EGO_*` and motor ports `J_LIMB_XT60_*` are the same part, C19268037 (**V**). A battery in a motor port bypasses diode, hot-swap and E-stop. Motor ports also have exposed live pins. `J_BRAKE_DUMP_XT60` and the 12 V output share one part too. The battery inputs are simply paralleled, so two packs 4 V apart with 40 mohm total (assumed) drive 100 A; they cannot make a series pack. *Fix:* use different or keyed connectors, with one diode per pack.

**M8. `U_BUCK_24V_PDN`.** LM76005 wants BOOT 470 nF, VCC 2.2 uF, BIAS 1 uF, input 10-22 uF, output 100 uF of 50 V parts (sec. 5, 8.2.2, Table 8-1; **V**). Fitted: 100 nF, 1 uF, none, 2.2 uF, 2 x 47 uF 35 V. Two 60 W ports need about 120 W / 0.94 / 23.1 V = 5.5 A; the chip is rated 5 A. At 18 V input its output is at most about 17 V.
*Fix:* fit the datasheet values, and share a 100 W total limit.

**M9. 5S.** RS02 needs 24-60 V (distributor data, **V**); a 5S pack is 15-21 V. The brick starts at 18 V and stops at 14-16 V (Mornsun p. 1, **V**). *Fix:* drop the 5S claim, or limit it to logic tests.

**M10. Ratings.** At 100 A each of four FETs makes about 50 x 50 x 2.4 mohm = 6 W cold, plus 5 W in the shunt: about 30 W, more when hot. No thermal design is given. XT30(2+2) power pins are listed at 15-20 A continuous, not 30 A (distributor data, conflicting).
*Fix:* model heat and lower the claims.

## Minor

- **m1** `C_ID_VCAP` is 100 nF; LM74700 recommends 10 x Ciss, about 185 nF. `VBAT_RAW` has no capacitor (22 nF minimum).
- **m2** `U_BUCK_12V_PWR` has 2.2 uF at its input; LMR36520 needs 4.7 uF plus 220 nF.
- **m3** INA238, TMP1075, PCA9536, TPS3701 and CA-IS3020S side A have no decoupling capacitor of their own.
- **m4** `U_HOTSWAP`, `U_CHOP_DRV` and USB-C pins have names but no numbers; map them.
- **m5** `R_SHUNT` is a two-terminal part on a four-terminal footprint.
- **m6** The gate drive is 5.3 V; the FET is specified from 6 V.
- **m7** Isolation is 2250 V DC (Mornsun) and 3.75 kV (CA-IS3020S), not the claimed 3000 / 5000. A laptop on USB-C and Board 2 joins the two grounds.
- **m8** Slide switches are rated 50 V.
- **m9** E-stop acts in about 130 us (11 us delay plus 236 nC / 2 mA), not under 2 us.

## Checked and found correct
- Pin numbers for LM74700, LMR36520, LM76005, TPS3701, INA238, TMP1075, CA-IS3020S and the Mornsun brick; PCA9536 address 0x41.
- FET drain/source direction in both stages.
- Chopper divider ratio (118.74), 5.31 V and 23.1 V set-point math (with the intended resistors), LM76005 400 kHz setting.
- Comparator logic (high voltage turns the brake on).
- Board 2 connectors: CAN bridge, I2C and 12 V pins match pin for pin. Board 2 has CAN termination.
- All other LCSC numbers open a page with the BOM's part name. C15849 is a 50 V version (fine). Footprint match was not checked for each one.

## Cannot be determined
- RS02 input capacitance, braking energy and exact XT30(2+2) pin order.
- SW3526 pinout (no datasheet found; JLCPCB confirms QFN-24).
- Brick: can 10 kohm pull its control pin under 1.2 V?
- Inductor, MBR30100CT, LED and slide-switch footprints.
- Isolation clearances, copper heating, hot-plug ringing: they need the layout.
