# Motor core (pdn) bring-up

Check the core alone in steps 1–4. Then check [PDN2](BRINGUP-pdn2.md), [logic](BRINGUP-logic.md) and each [motor breakout](BRINGUP-breakout6.md) before step 5.

1. **Fit and inspect with power disconnected.** Follow [HAND-FIT.md](../../pdn/HAND-FIT.md). Check capacitor + marks, diode bands, IC orientation and solder on both sides of each hand-fit joint. Dry-fit `J_LINK_PWR` and check that its moulded + goes to pad 1 and − to pad 2. With the meter, trace those contacts to the auxiliary fuse's outlet clip and `TP_PWR_GND`. Check that the mating lead preserves both polarities. Leave both fuses, the link, the E-stop and all loads off. Set master to LOCK and arm to DISARMED. [D102](../../DECISIONS.md)

2. **Check resistance and diodes.** Put the board on an insulating surface. Use `TP_PWR_GND` for the black probe. Short the probes together first to learn what a short reads on your meter. In Ω mode, let each reading settle.

   | Point to ground | Expected with power off |
   |---|---|
   | `TP_VBAT_RAW`, `TP_VBAT_PROT`, `C_PROT_DAMP` + (auxiliary feed) | May start low and rise as the capacitors charge. No steady short. |
   | `TP_VBUS_MOTOR`, `C_VBUS_BULK_1` + and the `F_BRAKE` clip wired to `L_BRAKE_FEED` | About 3.4 kΩ from the two 6.8 kΩ bleed resistors, reduced slightly by parallel paths. |
   | `C_BRAKE_BULK_1` + (fuse out) | About 100 kΩ through its bleed resistor. |
   | `TP_5V_PRI`, link signal pin 5, `C_B5_VCC` pad 1, `C_ID_VS` pad 1, `C_REF` pad 1, `C_TOP_V` pad 1, `TP_VCHOP` and `D_MSTR` banded end | No steady short. |

   In diode mode, put red on ground and black on `TP_VBUS_MOTOR` to check the Schottky clamp `D_VBUS_NEG`. Expect a forward drop of a few tenths of a volt and a higher reading with the probes reversed. A steady near-zero reading both ways suggests a bridge or shorted part. If you find one, inspect the solder and capacitor orientation before applying power. [pdn verify.py](../../pdn/verify.py) · [pdn rail table](nets-pdn.csv)

3. **Power the input in LOCK.** Use the 36 V supply through a **47–50 Ω, 50 W wirewound power resistor** in the positive lead only. Check the resistor with the meter before wiring. For a metal-clad resistor, mount it to the heat sink specified by its maker. A short can put about 28 W into the resistor. Keep its terminals insulated and the hot body clear of the board and leads. At 36 V this limits a dead short to about 0.8 A. Two 100 Ω, 25 W resistors also work in parallel. Join both resistors to supply + at one end and to board + at the other. The pair should read about 50 Ω. Make connections with the supply unplugged. Use DC volts with the leads in COM and V/Ω. Confirm the test lead reads about +36 V at its marked + before bolting it to `P_BAT_PLUS`, with − to `P_BAT_MINUS`. Unplug the supply and verify 0 V before bolting on the leads. Clip the meter's black probe to `TP_PWR_GND`.

   | Point | Expected in LOCK |
   |---|---|
   | `TP_VBAT_RAW` | Close to supply voltage. The modeled 3.44 mA standby draw drops about 0.16 V across 47 Ω. |
   | `TP_VBAT_PROT` and `C_ID_VS` pad 1 | PROT within about 0.1 V of RAW at idle. The diode controller supply at `C_ID_VS` should also be near PROT. |
   | `D_MSTR` banded end | Near 15 V, at most 15.75 V. |
   | `TP_SYS_PWR_EN`, `TP_5V_PRI`, `TP_DONE`, `TP_VBUS_MOTOR` | 0 V once settled. |

   **Stop if** any reading is outside the table, the resistor has a substantial steady voltage drop, or you see smoke. Disconnect power. Check the source leads for reversed polarity and the raw input for a short. RAW normal with PROT low points to the input protection stage. Wrong voltage at the banded end of `D_MSTR` points to the standby clamp. A live motor rail in LOCK points to a shorted precharge or main switch. [P38 and P59](../../pdn/DECISIONS.md) · [pdn rail table](nets-pdn.csv) · [100 Ω resistor pair on Amazon](https://www.amazon.com/dp/B098QNW9NN)

4. **Start the core's 5 V supply.** Unplug 36 V and verify 0 V before fitting the 20 A, 58 V DC `F_AUX` and the real momentary power button (`J_MASTER_PWR` closes pins 1 and 3). Keep the brake fuse out and the arm switch DISARMED. Reapply 36 V through the resistor. The auxiliary feed at `C_PROT_DAMP` + must match `TP_VBAT_PROT` even in LOCK. Set RUN and briefly press the button.

   | Point | Expected after the button press |
   |---|---|
   | `TP_SYS_PWR_EN` | Rises and stays high, up to 15.75 V. |
   | `TP_5V_PRI` and unloaded `J_LINK_SIG` pin 5 | About 5.06 V. Accept 4.73–5.40 V on a new board. P63 allows up to 5.65 V over part tolerances and service life. |
   | `C_B5_VCC` pad 1 and `C_REF` pad 1 | About 7.6 V and 2.496–2.504 V respectively. |
   | `TP_DONE`, `TP_VBUS_MOTOR` | 0 V. |

   Return to LOCK. The 5 V and motor rails should read 0 V after discharge. The auxiliary feed stays live until the source is disconnected.

   **Stop if** the auxiliary feed is low (check the fuse and clips), the enable never rises (check the button and latch), or enable rises with 5 V missing or high (check the 5 V regulator and its feedback resistors). A wrong reference with good 5 V points to the reference circuit. Disconnect power before checking joints. [D72, D91 and D104](../../DECISIONS.md) · [P13, P62 and P63](../../pdn/DECISIONS.md) · [pdn rail table](nets-pdn.csv)

5. **Check pack operation with PDN2 and logic attached.** Use two charged M18 FORGE 8.0 packs in the series adapter for this step. The two-wire 36 V supply leaves the midpoint open and selects the 14-cell mode, which cannot arm at 36 V. With both sources detached, mate both core-to-PDN2 plugs and the 12 V and telemetry cables to logic. Fit the real E-stop and the 30 A, 58 V DC brake fuse. Leave the motor outputs bare. Use the robot's 150 A, 58 V DC main fuse and keep the battery leads short and paired as laid out for the robot. With the packs removed, verify adapter `BAT_ID` goes to − and the midpoint lead includes the fitted 1 kΩ resistor. Check the adapter's voltage before connecting it to the core. Expect positive 30–42 V total and a midpoint near the lower pack's own 15–21 V. Remove the packs before securing the adapter leads. With the source leads secured and the core in LOCK and DISARMED, connect the packs, set RUN and press power.

   Recheck the core, PDN2 and logic rails. `TP_MODE14` should be near 0 V. The upper-pack guard supply at `C_TOP_V` pad 1 should be near 30 V, at most 33.5 V. On the laptop, check that the supervisor reads the core's INA237 at `0x40` (labelled `U_PDN_INA238` on the design). Its voltage should agree with `TP_VBAT_PROT` within about 0.4 V plus meter error. Its current should be near zero with the motor rail off. Before the supervisor permits arm, check that it reads back the 107 °C temperature limit and its configured 10-cell bus cutoff of 26–28 V.

   **Stop if** polarity, pack voltages, mode or any rail is wrong. Disconnect the packs and check the series adapter, midpoint wire and BAT_ID. If the guard bias is missing with 5 V present, check the 30 V clamp and its feed. Keep the system disarmed until supervisor firmware can report the monitor and read back both limits. [D45, D99 and D102](../../DECISIONS.md) · [P2, P52, P62 and P64](../../pdn/DECISIONS.md) · [Adapter wiring](../../CONTRACT.md#battery-middle-wire)

6. **Arm with the motor rail empty.** With the supervisor reporting ready and the E-stop released, set ARMED. `TP_DONE` should go high, around 10–15 V. Expect `TP_VBUS_MOTOR` and `C_BRAKE_BULK_1` + within about 0.2 V of `TP_VBAT_PROT`, and `TP_VCHOP` near 14 V (15.2 V upper bound). The brake activity LED should stay dark. Press E-stop. DONE should return to 0 V and the motor rail should fall below 1 V. Disarm, lock, disconnect the packs and confirm the rails have discharged. Add each breakout in its [integration step](BRINGUP-breakout6.md).

   **Stop if** DONE stays low or the rail stalls. Record the fault and check the E-stop loop, the link and supervisor permit before checking the precharge circuit. If DONE or motor voltage stays high after E-stop, use LOCK and disconnect the packs. Check the stop wiring and main switch. If only the brake rail is low, check the fuse and clips. If only `TP_VCHOP` is low, check the brake-driver bias circuit. Fit the specified brake dump resistor and core heatsink before connecting motors. [P12, P27, P47 and P59](../../pdn/DECISIONS.md) · [P08, P62 and D99 checks](../../pdn/verify.py) · [pdn rail table](nets-pdn.csv)

The meter verifies steady voltages and that the motor rail turns off. Plug-in spikes and precharge timing require a scope. Measuring protection trip points requires a controlled source or load. Defer current, battery sag and INA237 die temperature to laptop logs during normal operation. Read motor rail voltage at the meter or from the actuator's CAN `VBUS` report. The INA237 voltage is on the battery side. [D99](../../DECISIONS.md)
