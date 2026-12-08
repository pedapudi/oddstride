# Core power controller firmware requirements (pdn_mcu)

**Note (2026-12-08).** This version is parked (D112). The analog core (`../pdn/`) has since removed its TMP1075 (`U_PDN_TEMP`, 0x48): the INA237's die sensor at 0x40 trips over-temperature on FAULT_N, and the supervisor writes TEMP_LIMIT 0x3580 (107 °C) before it permits arming and reads it back (pdn P52, `POWER-SEQUENCE.md`). This board's netlist still fits `U_PDN_TEMP`, so the rows below that name the core TMP1075 at 0x48 describe this parked board only. If it is revived, take P52 with the rest of the analog core: remove `U_PDN_TEMP` and `C_TMP`, and replace the 0x48 limit row with the INA237 TEMP_LIMIT write and readback.

These are requirements for the firmware on the XIAO ESP32-C5 that sits on the controller version of board 1. They contain no code. Each threshold gives its source:
- **calc**: calculated in `verify.py` or `sim.py`;
- **sheet**: a datasheet value;
- **decision**: a DECISIONS.md row or the owner's words;
- **choice**: a value picked here, with its reason.

## 1. What the firmware may and may not do

The firmware asks for power. Hardware decides whether it gets it. No firmware state can override any of these:

| Hardware function | How it overrides the firmware |
|---|---|
| E-stop loop, link pull | Opening the loop pulls FAULT_N low. That clears the permit flip-flop and drops PERMIT, which disables both the precharge limiter and the hot-swap. |
| Hot-swap over-current latch | It sinks FAULT_N, with the same effect. |
| Over-voltage cutoff (60.2 to 61.9 V on the motor rail, calc) | U_CMP_C sinks FAULT_N. |
| Brake chopper | Fully analog; the firmware only reads BRAKE_ACT_N. |
| Over-temperature (core TMP1075 ALERT) | It sinks FAULT_N. The firmware sets the limit (section 4). |
| Precharge stall cutoff (under 10 ms, calc) | U_SOFT_CMP sinks FAULT_N. |
| Re-arm hold-off (4.5 to 9.7 s after PERMIT falls, calc) | The flip-flop D input is HOLD_OK, so an ARM_REQ edge during the hold-off clocks in a 0. |
| Long-press hard off (4.02 to 8.43 s, calc; D91, D108) | It resets the expander, which drops the power hold, and pulls SYS_PWR_EN low directly. |
| Service lockout SW_ONBOARD_MASTER_PWR | It grounds SYS_PWR_EN, so neither the 12 V supply nor +5V_SW can come on. |
| Main switch before the rail is ready | D_INP holds the hot-swap input low until the TPS2490 power-good releases. |

**Arming needs both requests.** The firmware arms with two outputs, ARM_REQ (D9) and MAIN_REQ (D10). Each has an external pull-down and no internal pull at reset (ESP32-C5 datasheet table 2-3), so a reset, a crash or a blank module disarms.

## 2. Inputs and outputs

| Signal | Where | Direction | Meaning |
|---|---|---|---|
| ARM_REQ | D9 | out | Its rising edge sets the permit if HOLD_OK is high. Holding it low drops PERMIT through D_PERMIT. |
| MAIN_REQ | D10 | out | Closes the main switch. Hardware gates it with RAIL_READY. |
| CAN_TX, CAN_RX | D8, D2 | out, in | Internal CAN, classic 1 Mbit/s (D83, D109) |
| BUTTON | D1 (GPIO0, LP) | in, wake | Low while the button is pressed. Deep-sleep wake source. |
| ADC_IN | D0 | analog | The middle wire (MUX_SEL high, ATTEN2) or the motor rail (MUX_SEL low, ATTEN3) |
| MUX_SEL | D6 | out | Drive it low after boot. The ROM log toggles it harmlessly. |
| BRAKE_ACT_N | D7 | in | Low while the brake chopper conducts |
| EXP_INT_N | D3 | in | Expander interrupt. Enable the internal pull-up after boot; it has no external pull-up. |
| I2C3 | D4, D5 | bus | INA237 0x40, TCA6408A 0x21, core TMP1075 0x48 (on +3V3, so its limit survives +5V_SW off). Through the TCA9517, while +5V_SW is on: PDN2 TCA9534 0x20 and PDN2 TMP1075 0x4A. 100 kHz, because of the link cable (calc). |

| TCA6408A pin | Net | Direction | Meaning |
|---|---|---|---|
| P0 | EXP_HOLD | out | Power hold. High turns on +5V_SW and the PDN2 12 V stage (AUX_EN). |
| P1 | FAULT_N | in | Low means a hardware fault or an open loop |
| P2 | ID_14S_N | in | Low means a 14S harness (identity wire open) |
| P3 | PERMIT | in | Read-back of the permit |
| P4 | RAIL_READY | in | TPS2490 power-good: the rail is within 0.8 to 1.7 V of the battery |
| P5 | LOOP_SNS_IO | in | E-stop loop state, through R_LOOP_SNS |
| P6 | HOLD_OK | in | Re-arm hold-off has expired |
| P7 | LED_STAT_K | out | Status light, active low |

**Expander RESET.** The expander is held in reset by the long-press comparator. After a reset every port is an input, which drops P0.

## 3. States

| State | Entered when | Hardware state | Leaves to |
|---|---|---|---|
| SLEEP | Low pack, or a power-up with a low pack | Deep sleep (0.012 mA module, sheet); BLE off; wake on BUTTON only | WAKE on a press |
| LISTEN | Off with a healthy pack | Light sleep with BLE advertising every 1 s (choice: about 65 uA from the pack at 42 V, calc) | STARTING on a short press or an authenticated remote on; SLEEP on a low pack |
| WAKE | Button wake from SLEEP | Pack read once | STARTING if the pack is above the start level and the press was short; otherwise back to SLEEP |
| STARTING | On request | P0 high: +5V_SW and the 12 V stage come on. Writes the PDN2 TMP1075 limit and the core TMP1075 limit. Reads the pack. | ON once +5V_SW, the loop and PDN2 power-good are seen (time-out 2 s, choice). LOCKED if +5V_SW never appears. |
| LOCKED | +5V_SW absent after P0 high: lockout engaged or a supply fault | P0 low | LISTEN |
| ON | Computers powered, motors disarmed | ARM_REQ and MAIN_REQ low | PRECHARGE on a CAN permit; SOFT_OFF on a press, a remote off or a low pack |
| PRECHARGE | Valid permit, HOLD_OK high, FAULT_N high, pack within limits | ARM_REQ rising edge, then held high | ARMED when RAIL_READY is high (then MAIN_REQ high). FAULT when the 1.0 s window ends, or on FAULT_N or PERMIT low. |
| ARMED | Main switch closed | ARM_REQ and MAIN_REQ high | ON when the permit is withdrawn (drop MAIN_REQ, then ARM_REQ); FAULT on FAULT_N, PERMIT or RAIL_READY low; SOFT_OFF |
| FAULT | Any arm fault | ARM_REQ and MAIN_REQ low | ON once the fault is reported and cleared, after a new permit |
| SOFT_OFF | Short press, remote off, low pack | Disarm first, then the shutdown handshake | LISTEN (or SLEEP on a low pack) after P0 goes low |
| HARD_OFF_SEEN | Expander found reset while the button is held | Nothing driven | LISTEN only after the button is released and a new short press arrives |

**Rules that apply in every state**

- **ARM_REQ and MAIN_REQ.**
  - Never raise them without a valid CAN permit received inside the last 100 ms (section 5).
  - Never raise them in any state except PRECHARGE and ARMED.
- **Main switch order.**
  - Raise MAIN_REQ only after RAIL_READY has read high twice, 10 ms apart.
  - Drop MAIN_REQ before ARM_REQ.
- **Retries.** Never retry a failed precharge automatically more than once per permit. A new attempt needs a new permit edge from the supervisor; the hardware hold-off also spaces the attempts.
- **P0 low.** Never drive P0 low while ARM_REQ is high, except on a low pack below the hard limit (section 4).
- **The supervisor is not needed to power the computers (settled point 5).** ON is reached without the supervisor. Only PRECHARGE needs it.

## 4. Timings and thresholds

| Item | Value | Source |
|---|---|---|
| Button debounce | 30 ms | choice: above contact bounce, well under a deliberate press |
| Short press | released within 2.0 s | choice: below the 4.02 s earliest hard off, with room |
| Press held over 2.0 s while ON or ARMED | start SOFT_OFF at once (disarm first) | choice: the motors are already disarmed when the hard off lands at 4.02 to 8.43 s |
| Press held 15 s while off | clear all BLE bonds; the light blinks fast | choice: needs physical presence; far beyond any accidental press |
| Long-press hard off | 4.02 to 8.43 s, done in hardware | calc (verify.py D91); owner accepted 8.46 s |
| Cell count | ID_14S_N low means 14S; otherwise 10S with the middle wire present, or 12S/13S with it absent. The INA237 voltage must agree, or the start is refused. | D1a, D96; analog H6 rules |
| Start allowed (pack, rested) | 10S 30.5 V; 13S 39.7 V; 14S 44.5 V | choice: the centre of the analog start bands (calc, analog verify.py) |
| Run cutoff (under load, 2 s average) | 10S 28.8 V; 13S 37.9 V; 14S 42.5 V | choice: the centre of the analog bands; cells require 2.5 V (BATTERIES.md), so all three settings leave 0.3 V or more per cell |
| Hard pack limit | 2.6 V per cell for 1 s: disarm and drop P0 without waiting for the handshake | choice: just above the 2.5 V cell limit (BATTERIES.md) |
| Low-pack sleep | rested pack below the run cutoff for 60 s while off | settled point 9 |
| Pack over-voltage refusal | above 59.4 V: refuse to arm | D34: 58.8 V full plus INA237 error (0.36 V, calc) and margin |
| 10S over-voltage while running | above 46.9 V for 100 ms: disarm (the motors' own 60 V trip is the fine limit) | analog 10S cutoff (calc) |
| Middle-wire balance | half-pack difference over 20 % of the pack: refuse to arm; over 30 %: disarm | choice: the analog window allowed 0.467 to 0.537 of the total (calc); an open half reads 0 or full scale |
| Precharge window | 1.0 s from the ARM_REQ edge to RAIL_READY | calc: the slowest ramp is 0.50 s (sim.py H5, 4 mF motors, 0.48 A standby); the stall cutoff protects the FET in hardware |
| Slow-ramp report | RAIL_READY later than 0.6 s | choice: 1.2 times the slowest healthy ramp |
| Re-arm wait | wait for HOLD_OK (4.5 to 9.7 s) | calc; hardware-enforced |
| Disarm during soft off | MAIN_REQ low, then ARM_REQ low, within 1 s of the request | D85: "under 1 s" |
| Computer shutdown wait | release P0 on the supervisor's "computers down" message, or after 30 s | D85: "about 30 s" |
| CAN permit loss | no valid permit frame for 100 ms: disarm | choice: five 20 ms frames; fast enough that the supervisor's own failure stops the motors promptly |
| Core TMP1075 (0x48) limit | written at STARTING; comparator mode, ALERT active low | open: no limit is recorded for the analog core either. It is a heatsink item (J1 assumes 1.8 K/W and a 175 C junction). Until it is set, keep the 80 C power-up default: it trips early, which is safe |
| PDN2 TMP1075 (0x4A) limit | written at STARTING: THIGH 92 C, TLOW 87 C, comparator mode, ALERT active low | The 80 C power-up default would trip at full load (82.8 C modeled at the 50.3 C bay ceiling). At 92 C the high-side junction is about 138 C (150 C maximum). pdn2/verify.py D84; pdn2/DECISIONS.md P44 |
| INA237 | ADCRANGE 1; zero the current offset whenever disarmed | calc (verify.py D99) |
| Brake heat estimate | integrate BRAKE_ACT_N on-time times V squared over 2.2 ohm; report over CAN; refuse to arm while the estimate is over the resistor's rating | J4; the resistor rating is a chassis item |

## 5. CAN messages

**Bus settings.**
- Classic CAN at 1 Mbit/s with 11-bit identifiers (D83).
- These identifiers are proposals. The supervisor firmware owns the bus plan and may renumber them, provided their order stays the same.
- A lower identifier wins arbitration, so faults and the permit come first.

| ID | From to | Period | Content |
|---|---|---|---|
| 0x080 | core to all | on change, then every 100 ms while set | Fault: cause bits (loop open, hot-swap trip, over-voltage, over-temperature, precharge stall, precharge window, pack limit, balance, permit lost, controller reset); the expander input byte; time since boot |
| 0x090 | supervisor to core | 20 ms while permitted | Arm permit: permit flag, a 4-bit alive counter (must step by 1), robot state |
| 0x091 | supervisor to core | on event | Power: acknowledge the soft-off request; "computers down" (release P0); abort arming |
| 0x100 | core to all | 100 ms | Status: state; PERMIT, RAIL_READY, HOLD_OK, FAULT_N, loop, ID; cause of the last off; hold-off running |
| 0x101 | core to all | 100 ms | Pack: battery voltage (10 mV units), current (10 mA), middle wire (10 mV), motor rail (100 mV), cell count |
| 0x102 | core to all | 1 s | Heat: core and PDN2 temperatures, brake duty, brake energy estimate |
| 0x103 | core to supervisor | on event, repeated every 100 ms until acknowledged | Soft-off request: cause (button, remote, low pack), seconds left before P0 drops |
| 0x104 | core to all | 1 s | PDN2: TCA9534 input byte (power-good and fault lines) |
| 0x10F | core to all | at boot | Version, reset reason, bond count |

**Missing or bad frames.**
- A permit frame with a repeated or skipped counter does not count as valid.
- A bus-off or error-passive state counts as permit loss.

## 6. Remote on and off (Bluetooth LE)

The settled behaviour:
- A remote on acts as a short press while off. It starts the computers only.
- A remote off is a soft off.
- Both need a paired key.
- Arming is never remote: it needs the supervisor's permit (settled points 5 and 6).

**Pairing**
- **Opening the window.** Pairing is possible only in a pairing window of 60 s. It opens on three short presses within 3 s while the robot is ON. The status light blinks slowly while the window is open.
- **Security.** LE Secure Connections with Passkey Entry. The passkey is a six-digit number stored per board at provisioning and printed on the board label. This gives protection against an attacker in the middle, which "Just Works" pairing does not; the board has no display.
- **Bonds.** At most 4. A fifth pairing is refused until the bonds are cleared (15 s press while off, section 4).
- **Key storage.** Bonding keys are stored in encrypted NVS; flash encryption is enabled in release builds.

**Commands**
- **Encryption first.** The command characteristic needs an encrypted, bonded link (security mode 1, level 4). An unbonded or unencrypted peer can read nothing and write nothing.
- **Message format.** Each command carries a 32-bit counter that must exceed the last one accepted from that bond. The counter is stored in NVS. This stops a repeated command from acting twice even if the bonding layer replays one.
- **Rate limit.** One command per 2 s. After five rejected commands in a minute, advertising stops for 10 minutes.
- **Remote on is refused:**
  - on a low pack, with the reason returned;
  - while the module is LOCKED (lockout engaged), with LOCKED returned. The hardware would block it anyway.
- **Remote off.** It follows SOFT_OFF exactly as a short press does.

**Never over BLE**
- Raising ARM_REQ or MAIN_REQ.
- Changing a threshold.
- Clearing a fault.
- Updating firmware. Updates are by USB only.

## 7. Brown-out and resets

- **Brown-out detector.** Enable the ESP32-C5 brown-out detector at its highest threshold, with reset on trigger.
- **During any reset.** D9 and D10 fall to their pull-downs, so the motors disarm (calc: PERMIT at most 0.63 V with ARM_REQ released).
- **Warm reset** (watchdog, panic or brown-out with +3V3 kept).
  - The expander keeps its registers, so P0 stays high and the computers stay powered.
  - At boot, read the expander output register. If P0 is high, enter ON and send 0x080 with the cause "controller reset".
  - Do not re-arm. A new permit and a new ARM_REQ edge are needed, and the hardware hold-off has started because PERMIT fell.
- **Cold start** (pack fitted, or +3V3 lost). The expander powers up with every port an input, so P0 is low and everything is off. Enter WAKE: if the pack is healthy, go to LISTEN; otherwise go to SLEEP.
- **Expander reset.**
  - If the button is held and the expander reads as reset (configuration register all inputs while P0 was configured as an output), the long press has acted. Enter HARD_OFF_SEEN and do not set P0 again until the button is released and a new short press arrives.
  - Otherwise, an expander reset during ON is a fault: report it, re-initialise the expander, and stay powered only if the button is not held.
- **Pack sag.** A sag that lowers +5V_AON below 4.5 V while armed: the TJA1051 goes recessive and the loop current falls. FAULT_N may fall first, which disarms in hardware. The firmware treats a brown-out reset while armed as a fault to report, not to retry.
- **Watchdogs.** Use both the task watchdog (1 s) and the RTC watchdog (3 s). A watchdog reset is a warm reset.

## 8. Boot and pin rules

- **Pin states after boot.**
  - D6 (MUX_SEL) low.
  - D3 internal pull-up enabled.
  - D9 and D10 driven low before anything else runs.
  - CAN TX recessive until the controller is configured.
- **Console and JTAG.** The console runs on USB-Serial/JTAG; UART0 is not used. Never burn EFUSE_JTAG_SEL_ENABLE, because GPIO7 (D3) would then select the JTAG source at reset.
- **Strap pins.** The firmware must not rely on the level of the GPIO25 strap (D2, driven by the transceiver) or of GPIO7.
- **USB power.** The module may be on USB with no pack fitted.
  - +5V_AON is then absent, and the LM66100 keeps USB off the board rail.
  - The parts on +3V3 are powered from the module: the expander, the flip-flop, the ADC switch and the pull-ups.
  - The INA237 is unpowered. Its SDA and SCL are rated to 6 V whatever its supply (sheet), so it does not load the bus. It does not answer.
  - The TCA9517 isolates the link side, with its pins high-impedance when unpowered (sheet).
  - The firmware takes a missing INA237 to mean "no pack". It reports this over USB and stays in LISTEN. Setting P0 does nothing, because Q_5V_SW has no supply.

## 9. What does not work without firmware

With a blank module, or no module fitted:
- The robot cannot be switched on: nothing sets P0.
- The motors cannot arm.

The protection hardware is still powered and active, but it has nothing to protect, because the motor path stays open. The long press, E-stop and lockout behave as in section 1.
