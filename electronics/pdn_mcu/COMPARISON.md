# Motor core board: analog sequencer (pdn) against controller (pdn_mcu)

Both boards carry the same power path, hot-swap, precharge limiter, brake chopper, fuses, link plugs and breakout. They differ in what sequences the power: the analog core uses comparators, a reference and about 80 precision parts; the controller version uses a XIAO ESP32-C5 module with a hardware protection layer kept beside it (CHANGES.md, "What moved where").

Labels: **calc** means calculated from the design files (`parts.csv`, `verify.py`, `sim.py`, the board files); **cat** means read from the JLC catalogue on 2026-12-07; **est** means an estimate, with its basis given.

## Summary table

| Item | Analog core (pdn) | Controller version (pdn_mcu) |
|---|---|---|
| Fitted parts | 261 (calc) | 233, plus the plugged module (calc) |
| Unique part types | 97 (calc) | 101 (calc) |
| Extended types | 55, of which 3 Preferred (cat) | 60, of which 2 Preferred (cat) |
| Parts cost per set, 5 sets | $56.04 (cat ladders, calc) | $58.30 (cat ladders, calc), plus the module |
| Parts cost per set, 10 sets | $49.51 (cat ladders, calc) | $51.56 (cat ladders, calc), plus the module |
| XIAO ESP32-C5 module | none | about $7 each (est: Seeed list price, not checked this session) |
| Loading fees per order ($3 per non-Preferred Extended type) | $156: $31.20 a set at 5, $15.60 at 10 (calc) | $174: $34.80 a set at 5, $17.40 at 10 (calc) |
| Board | 130 x 116 mm, 6 layers, 2 oz outer (calc) | the same outline, stack-up and fabrication cost (calc) |
| Tallest new part | none | the module on 8.5 mm sockets, about 12 mm above the board (est from the socket drawing and module thickness) |
| Standby, robot off, 42 V | 4.59 mA (calc, verify.py) | deep sleep 0.50 typ / 0.72 worst mA; BLE listening 0.57 / 0.84 mA (calc, module figures est) |
| Standby, robot off, 58.8 V | not computed separately | deep sleep 0.66 / 0.88 mA; BLE listening 0.70 / 0.96 mA (calc) |
| Days off on one 8 Ah pack pair (core only) | about 73 (calc) | about 590 listening, typical (calc) |
| Automated checks | verify.py 400 pass, 49 open; sim.py passes (calc) | verify.py 416 pass, 57 open; sim.py passes; cross_check.py passes (calc) |

Cost notes. Parts cost is the catalogue price at the purchase quantity for that many sets, including JLC's minimum order per part, divided by the sets (scratchpad `cost.py`, not kept). It leaves out the bare board, stencil, assembly labour and shipping, which are the same for both. The controller version buys 14 more through-hole joints (the two sockets); the analog core already pays the through-hole setup for its plugs, so the extra is small (est). The module is bought from Seeed and plugged in; JLC does not fit it.

Where the parts change: the controller version removes 4 Extended types (LM5017, TCA9534, a 75 k resistor, 2N7002DW) and adds 9 (LM5163, TCA6408A, LM66100, SN74LVC1G74, SN74LVC1G3157, TJA1051T/3, TCA9517A, the GH 6 plug and the socket). Every added Extended type has more than 3,700 in stock (cat); the alternatives table in CHANGES.md gives a fallback for each.

## Functions

| Function | Analog core | Controller version |
|---|---|---|
| Switch on | Button | Button; or Bluetooth LE from a bonded phone while the robot is off (FIRMWARE.md section 6) |
| Switch off | Button (soft off through the supervisor); long press (hard off) | The same, and Bluetooth LE or a CAN request from the supervisor; long press still hard off in hardware |
| Pack cell count (10S, 13S, 14S) | Detected in hardware from the battery identity line and the middle wire; thresholds fixed by resistors | Read from the identity line, the middle wire (ADC) and the INA237 voltage, which must agree; thresholds in firmware and changeable without a board change |
| Undervoltage, middle-wire balance | Hardware comparators | Firmware, on INA237 and ADC readings, with 2 s averaging under load |
| Over-voltage on the motor rail | Hardware cutoff | Hardware cutoff (60.2 to 61.9 V, calc), unchanged in principle, now on the motor rail |
| Fault reasons reported | None directly: the supervisor can read the INA238 and the expander bits | Over CAN with a cause (FIRMWARE.md section 5). The cause is inferred from what the controller reads (loop sense, BRAKE_ACT_N, RAIL_READY, the rail and pack voltages, current, temperature, timing); the wired-OR FAULT_N line itself does not say which source pulled it |
| Diagnostics | Test points | Test points; pack voltage, current, brake heat estimate and temperature over CAN; USB console on the module; firmware version frame |
| Telemetry path to the supervisor | Qwiic I2C cable from the logic board | Internal CAN (D83, D109); the I2C link to PDN2 stays |

## When the controller fails, and with no firmware

The rule in the controller version is that the firmware can only ask for power. These keep working whatever the module does, because they act on FAULT_N, the permit flip-flop or SYS_PWR_EN directly: the E-stop loop and link pull, the hot-swap over-current latch, the motor-rail over-voltage cutoff, the brake chopper, the core over-temperature alert, the precharge stall cutoff, the re-arm hold-off, the long-press hard off, and the service lockout (FIRMWARE.md section 1).

| Failure | Analog core | Controller version |
|---|---|---|
| Controller resets (watchdog, brown-out, panic) | not applicable | The arm requests fall to their pull-downs and the motors disarm; the computers stay on because the expander keeps the power hold (calc: PERMIT at most 0.63 V) |
| Controller hangs with outputs high | not applicable | The watchdogs reset it within 1 to 3 s; the supervisor's own CAN permit check disarms within 100 ms of the frames stopping. All hardware cutoffs still act |
| Module blank or missing | not applicable | The robot cannot be switched on and the motors cannot arm. The protection hardware is powered and has nothing to protect |
| A comparator or reference fails | The sequencer may start or stop wrongly; nothing reports it | Fewer such parts remain; the hardware cutoffs that remain are the same kind of risk as in the analog core |
| Wrong threshold | Change a resistor | Change the firmware; also a new way to be wrong |

## Verification burden

- **Analog core.** All behaviour is in the circuit. It is covered by `verify.py` (tolerance stacks for every threshold), `sim.py` (power path, precharge, brake) and a bench test of the built board. No software to maintain.
- **Controller version.** The circuit checks are of the same kind and slightly more numerous, because the pin-safety-at-reset, converter and permit logic checks were added. On top of that, the firmware needs its own tests before the board can replace the analog core: every state and transition, every threshold, the reset and brown-out paths, BLE pairing and its rate limit, the CAN permit timeout and each fault report. These must be repeated for each firmware release, on the bench with a pack and a load (est: the larger share of the work). The hardware layer bounds what a firmware bug can do, but a firmware bug can still refuse to start, switch off at the wrong time, or drain the pack by not sleeping.

## Interface changes the controller version needs on the other boards

These are specifications only; this work did not edit PDN2 or the logic board.

**PDN2**
- Remove J_PDN_TELEM_QWIIC, U_LINK_I2C and C_LINK_3V3. The core's TCA9517A now joins the controller's 3.3 V bus to the 5 V link bus, so PDN2 needs no level shifter of its own.
- Join PDN_I2C to PDN_PRI_I2C, so U_USB_IOX and U_BUCK_TEMP sit on the link bus.
- Power U_USB_IOX, U_BUCK_TEMP and U_BUCK_TEMP's A1 strap from +5V_LINK instead of +3V3_TELEM. Check the TMP1075 ALERT pull-up and its load at 5 V.
- Recompute the PDN2 undervoltage divider for AUX_EN driven at about 3.3 V through 5.7 kohm: rising threshold at most 30 V, falling at least 15 V, hysteresis at least 0.4 V, and the LM5146 EN at least 1.236 V when on.
- The link plug (GH 5) keeps its pins.

**Logic board**
- J_QWIIC_SUP_PDN: pins 3 and 4 become XIAO_INTERNAL_CANFD2_H and _L; pin 2 becomes not connected; pin 1 stays ground.
- Remove R_INT_CANFD_TERM_2: the core now terminates its end of the bus with R_CAN_TERM.
- Cable: GH 6 at the core to GH 4 at the logic board, CAN H and L only, with no ground wire (both boards share the battery negative).

## Risks

| Risk | Analog core | Controller version |
|---|---|---|
| Pack drain while stored | 4.6 mA: a pack pair is flat in about ten weeks (calc) | Under 1 mA; depends on the module's real deep-sleep and BLE figures, which Seeed does not publish (est) |
| Firmware | none | Unwritten. Until it is written and bench-tested the board cannot switch the robot on |
| Remote wake security | none | BLE with bonding, a passkey and a pairing window opened by a button action; a weak implementation would let a stranger switch the robot on (the motors still need the arm sequence) |
| Supply | 55 Extended types | 60 Extended types; the module comes from one maker (Seeed) |
| Mechanical | none | The module stands about 12 mm high; its USB-C must be reachable for bench flashing; it needs its strap; its antenna (U.FL) must be outside metal |
| Regen spike against the over-voltage cutoff | worst case 60.33 V against 60.18 V lowest cutoff, with the main switch closed (calc) | the same exposure, and now also with the main switch open; a trip only disarms (calc) |
| Layout | routed, DRC clean | routed, DRC clean (0/0/0); main current paths equal or wider than the analog board's (ground return 29.1 against 28.0 mm, battery entry 43.1 against 38.8 mm); VBAT_AUX 8.1 against 10.7 mm needed on both boards |

## Recommendation

Adopt the controller version as the design going forward, and keep the analog core buildable until the controller firmware passes its bench tests.

Reasons:
1. It does what the owner asked for: "I want to be able to power the robot on and off remotely if the power board has an ESP32". The analog core cannot switch on remotely.
2. Standby falls from 4.6 mA to under 1 mA (calc), so a stored robot keeps its pack for over a year instead of about ten weeks.
3. Safety does not depend on the firmware. Every cutoff that opens the motor path is still hardware, and a reset or blank module disarms.
4. Thresholds and cell-count rules move into firmware, so a pack change is a firmware change, and fault causes reach the supervisor over CAN.
5. The cost is small: about $2 more in parts and $18 more in loading fees per order (calc), plus the module (about $7, est).

The price is firmware work and its testing on every release, and a robot that cannot start without that firmware. If firmware cannot be ready before the next board order, order the analog core for that build.
