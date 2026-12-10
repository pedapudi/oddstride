# Six-outlet motor breakout (breakout6) bring-up

Run steps 1–3 on each breakout separately using the fixed 36 V supply. Keep every motor unplugged. The 36 V test is inside the motor rail's design range. [D54 and D77](../../DECISIONS.md) · [Breakout rail table](nets-breakout6.csv)

1. **Inspect and meter with power disconnected.** The connectors, fuse clips and capacitors are assembler-fitted. Inspect capacitor + and −, diode bands, solder joints and fuse clips. The clips' closed backs face outward. Use the labels on the board to identify `P_IN_PLUS`, `P_IN_MINUS` and `P_IN_MINUS_2`.

   With all six fuses removed, check these paths in Ω mode. Allow capacitor readings to rise and settle.

   | Path | Expected |
   |---|---|
   | Input + and each outlet + to `P_IN_MINUS` | High resistance after the capacitors charge from the meter. |
   | Each outlet's moulded − (pin 2) and second ground post to `P_IN_MINUS` | Under 1 Ω, allowing for the probe leads. |
   | Each moulded + (pin 1) to its fuse's outlet-side clip | Under 1 Ω. With the fuse out, the path to `P_IN_PLUS` has no low-resistance connection. |
   | Outlet pins 3 and 4 to power and ground | Open. These outlets carry power only. |

   In diode mode, put red on an outlet's moulded + and black on the banded end of its `D_FUSE_X30_n`. Expect about 0.5–0.8 V through the diode. On reversal, the indicator LED may show a higher drop or the meter may show open. A steady near-zero reading both ways suggests a bridge. Fit a 20 A, 58 V DC blade fuse at each Tinfox RS02 outlet. The moulded + at each outlet must now read under 1 Ω to `P_IN_PLUS`. A fuse can be checked separately with the meter. [D45, D62, D72, D74 and D76](../../DECISIONS.md) · [Breakout netlist](../../pdn/breakout6/netlist.csv)

2. **Power one breakout with the fuses fitted.** Use the core guide's [47–50 Ω series-resistor lead](BRINGUP-pdn.md). With the supply off and its output discharged, connect + to `P_IN_PLUS` and − to `P_IN_MINUS`. Verify the source polarity before connecting. Switch on and measure DC volts from the input ground post. Expect about +36 V at the input and all six moulded + outlet contacts. Each outlet should match the input to within about 0.2 V at idle. All six fuse LEDs should be dark.

   **Stop if** the input is negative or stays well below the supply, or an outlet is low or reversed. Unplug 36 V. A low input suggests a short or wrong test lead. One low outlet with a healthy input suggests a fuse, clip or connector joint. A lit LED with a fuse fitted points to an open fuse path. Before touching the clips, verify each rail is below 1 V. If the isolated board holds charge, use the mounted series resistor across the affected + and − with insulated leads and confirm the voltage falls. [D54 and D76](../../DECISIONS.md) · [Breakout rail table](nets-breakout6.csv)

3. **Check the open-fuse lamp, one outlet at a time.** With 36 V disconnected and all rails below 1 V, remove one fuse. Connect the [10 Ω power resistor from the logic test](BRINGUP-logic.md) across that outlet using an insulated mating lead. Keep the series resistor in the 36 V supply lead. Reapply power. The selected LED should glow faintly and the outlet should read close to 0 V. The 100 kΩ indicator resistor supplies about 0.33 mA, so expect only about 3 mV across 10 Ω. The other five outlets stay near the input. Unplug 36 V, discharge, remove the test resistor and refit the fuse before moving on.

   **Stop if** the tested outlet still reads volts with the test resistor connected or the wrong LED lights. Check the fuse position and test lead. If the LED stays dark, check its polarity and the 100 kΩ resistor. With the test resistor removed, a high-impedance meter can read a voltage through the indicator even with the fuse open. Use the loaded reading above to judge it. [D76](../../DECISIONS.md) · [Breakout rail table](nets-breakout6.csv)

4. **Add the breakouts to the verified core, one at a time.** After the [core's pack and E-stop checks](BRINGUP-pdn.md), disconnect the packs and verify 0 V. Connect `P_OUT_PLUS` to `P_IN_PLUS` and connect both ground links to their matching minus posts. Keep every motor off the board. Restore pack power, start and arm on the verified system. Check that each outlet reads the correct polarity and is within about 0.2 V of `TP_VBUS_MOTOR` at idle. Press E-stop. Confirm DONE returns to 0 V and all outlets fall below 1 V. Disconnect the packs before adding the second breakout, then repeat for both boards together.

   **Stop if** any outlet is wrong or stays live after discharge. Open E-stop, lock, disconnect the packs and check both ground links and the + link before inspecting individual fuses. Connect motors only after the unloaded stack passes and the core's brake hardware is fitted. [D54, D62 and D77](../../DECISIONS.md) · [Link hardware](../../pdn/breakout6/placement_notes.md)

The meter checks polarity, continuity and idle voltage. Full-current drop, connector heating and fast voltage spikes require a controlled load or a scope. Defer operating current to core INA237 logs and each motor's outlet voltage to its CAN `VBUS` report. Those readings cannot qualify clip temperatures or fast spikes. [D99 and D114](../../DECISIONS.md)
