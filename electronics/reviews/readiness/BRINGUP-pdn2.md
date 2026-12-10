# Computer power board (PDN2) bring-up

PDN2 accepts 36 V at its battery input through the motor core. Use the core as the source of its enable signal and protection 5 V after the core passes [its standalone checks](BRINGUP-pdn.md). Leave the 12 V outlets and telemetry cable empty during these checks. A pack is unnecessary here. [P21 and P35](../../pdn2/DECISIONS.md)

1. **Fit and check with power disconnected.** Follow [HAND-FIT.md](../../pdn2/HAND-FIT.md). Check the hand-fit joints, IC orientation and diode bands. On every XT30, verify moulded + to pad 1 and − to pad 2 before soldering and again through the mating lead. Check + at the battery XT30 against `C_BUCK_IN` +. For both 12 V outlets, the moulded + is on the east contact and must reach the labelled + at the far end of the lead. Use `TP_GND` as the ground reference. The negative lead of `C_BUCK_IN` goes through damping resistors to ground. [D102 and D103](../../DECISIONS.md) · [Connector change](../../pdn2/CHANGES.md)

   | Point to ground | Expected in Ω mode after settling |
   |---|---|
   | `C_BUCK_IN` + (`VBAT_AUX`) | About 150 kΩ through the battery sense divider. |
   | `C_RAW_1` + (`BUCK_RAW`) | High kΩ. The feedback and overvoltage dividers alone give about 26 kΩ in parallel. |
   | `C_12V_1` pad 1 (protected 12 V), `TP_12V_LOGIC` and 12V EXT + | No steady short. |
   | `J_LINK_SIG` pin 5, `C_OV_CMP` pad 1, `R_CUT_REF` pad 2, `C_BUCK_VCC` pad 1 and telemetry pin 2 | No steady short. |

   On both 12 V outlets, diode mode with red on ground and black on + should show a Schottky drop of a few tenths of a volt. The reversed reading should be higher after the capacitor settles. Check `D_RAW_CLAMP` with red on `C_RAW_1` + and black on `C_BUCK_IN` +. A steady near-zero reading both ways points to a solder bridge or shorted part. Inspect and correct the joint before power. [pdn2 verify.py](../../pdn2/verify.py) · [pdn2 rail table](nets-pdn2.csv)

2. **Power the battery input with the buck off.** With 36 V unplugged and the core's 20 A auxiliary fuse fitted, mate both link plugs. Keep the core in LOCK and DISARMED. Feed 36 V to the core through its 47–50 Ω power resistor. The resistor and the mated input capacitors slow the rise. Wait for a steady input reading before enabling the buck. At `C_BUCK_IN` +, expect the same voltage as the core's protected battery rail within about 0.2 V at idle. The marked + of the link must read positive. Expect 0 V on `TP_BUCK_EN`, `C_RAW_1` +, `C_12V_1` pad 1 and both outlets. The diode-fed input at `C_BUCK_VIN` pad 1 should read within about 0.7 V below `C_BUCK_IN` +. [D91 and D102](../../DECISIONS.md) · [P35](../../pdn2/DECISIONS.md) · [pdn2 rail table](nets-pdn2.csv)

   **Stop if** the input is negative or missing, the series resistor has a large steady drop, or an output is live in LOCK. Disconnect 36 V. Check the link polarity, fuse and input joints first. If the input is right and the raw rail is live with enable low, investigate a shorted buck switch. The auxiliary feed stays live in LOCK, so unplug the source before touching either link plug.

3. **Enable the buck without a load.** Set the core to RUN and briefly press its power button. Leave the series resistor in place. After the LEDs settle, measure to `TP_GND`.

   | Point | Expected | If wrong, check with power off |
   |---|---|---|
   | `C_BUCK_IN` + | Above 27.16 V, nominal rising battery threshold. Falling threshold is 25.91 V. | Meter the drop across the series resistor. A large drop or cycling points to excess draw or a short. Keep the resistor in place while investigating. |
   | `J_LINK_SIG` pin 5 and `C_OV_CMP` pad 1 | Near 5 V (4.15 V design floor for the comparator supply). Expect several tenths of a volt of drop across the core's 100 Ω feed. | Check the core 5 V, signal cable, link clamp and comparator supply. |
   | `R_CUT_REF` pad 2 and `TP_BUCK_EN` | Reference 2.49–2.51 V. Enable above 1.24 V with the input above its threshold. | If the reference is correct and enable is low, check AUX_EN at link pin 1 and the battery sense divider. |
   | `C_RAW_1` + | 12.00 V, 11.82–12.19 V steady from the regulator reference and fitted divider. | If enable is high, check the buck, inductor and feedback parts. |
   | `C_12V_1` pad 1 and `C_BUCK_VCC` pad 1 | Protected 12 V follows the raw rail. Once it is present, expect roughly 11.1–12.19 V on VCC from the diode bias feed. | Raw correct but protected 12 V missing points to the disconnect stage. Check `TP_OVP_INP` (high near the comparator supply at normal raw voltage). If only VCC is low, check `D_GATE_BIAS`. |
   | `TP_12V_LOGIC` and 12V EXT + | Both about 12 V, within 0.2 V of the protected rail at idle. Verify + at the far end of each lead. | One low outlet with the protected rail up points to its electronic fuse, enable circuit or connector. |

   Set LOCK again. Both 12 V outputs should fall to 0 V. Unplug 36 V and confirm no stored voltage before changing cables.

   **Stop if** any reading is out of range, either outlet cycles or shows reversed polarity, or 12 V remains after allowing the capacitors to discharge. Disconnect the source and use the checks above. Keep logic unplugged until both outlets pass. [P27, P39 and P45](../../pdn2/DECISIONS.md) · [Setpoint and regulation in verify.py](../../pdn2/verify.py) · [pdn2 rail table](nets-pdn2.csv)

4. **Check telemetry with logic attached.** Follow steps 1–3 of the [logic guide](BRINGUP-logic.md). With logic running and the motor rail off, telemetry pin 2 at `J_PDN_TELEM_QWIIC` should read 3.25–3.35 V from logic. From the laptop, use supervisor firmware to confirm TMP1075 at `0x4A`, ambient temperature on a cold board and startup thresholds of 92 °C and 87 °C. If the firmware supports the shutdown test, command 12V EXT off and verify that EXT drops to 0 V while logic holds 12 V. Restore the normal thresholds.

   **Stop if** the telemetry voltage is wrong, the sensor is missing, or the wrong outlet turns off. Disconnect power and check the 12 V return, telemetry cable and sensor configuration. [P23, P28 and P44](../../pdn2/DECISIONS.md) · [pdn2 rail table](nets-pdn2.csv)

The meter can verify settled rails and shutdown. Switching ripple and ramp timing require a scope. Trip points and load-step recovery need an adjustable source or a controlled load. Defer sustained heat checks to TMP1075 logs under real loads. Keep the motor core disarmed during these checks.
