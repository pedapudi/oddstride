# Power sequence: soft on and soft off

Decision D85 defines staged start-up and orderly shutdown. Decision D91 (owner, 2026-12-05) changes the shutdown controls to one momentary button. The motor core implements the button sequence below. [Decisions](DECISIONS.md)

## Why

A switch that closes onto an empty capacitor draws a current limited only by wiring resistance. Closing the battery onto the motor rail would charge the rail's bulk capacitors and the 12 actuators' input capacitors in microseconds, at hundreds of amps. A switch that opens while current flows forces the wiring inductance to keep that current moving, so the voltage at the switch jumps. Both events used to be absorbed by sized parts: precharge resistors with a large pulse rating, transient-voltage suppressors, snubbers and bulk capacitors.

The sequence reduces inrush and normal shutdown spikes.

- **Turn-on.** The motor precharge and downstream supplies limit capacitor charging current.
- **Turn-off.** The supervisor commands near-zero motor current before disarming. A hardware shutdown can open the motor switch under load.

## How a soft start works

The capacitors are the load, not the remedy. Each stage puts a MOSFET between its supply and its load capacitance C and lets the MOSFET's voltage fall slowly instead of switching it fully on at once. The charging current is

  I = C × dV/dt

so a slow, controlled voltage ramp gives a small, controlled current. With a linear regulator and a purely capacitive load, charging to the supply voltage stores ½CV² in the capacitor and dissipates another ½CV² as heat. Standby loads add heat during the ramp. A stalled-ramp detector limits the time the MOSFET must survive full voltage into a short. The device must meet its safe operating area for both trajectories.

Small capacitors only set the ramp time: a soft-start capacitor on a buck converter, a dv/dt capacitor on an eFuse, or a gate capacitor on a discrete MOSFET. They are a few nanofarads to a few hundred nanofarads.

## Turn-on order

| Step | Board | Stage | How the ramp is made | Value |
|---|---|---|---|---|
| 1 | Motor core | Battery protection and the computer-power feed (VBAT_AUX) | Diode FETs and a 20 A fuse feed the link power plug J_LINK_PWR; AUX_EN, on the link signal plug J_LINK_SIG, controls the 12 V stage on pdn2 | VBAT_AUX is live whenever the pack is connected, master on or off: the LM5050 ideal diode has its OFF pin grounded and nothing switches the fuse feed. A starting button press latches AUX_EN on. |
| 2 | Computer power | 12 V buck (LM5146) | The 100 nF soft-start capacitor limits the raw 12 V rise. | 8.0 ms nominal, 4.95–12.25 ms calculated. Up to 2.80 A charges the raw capacitors. |
| 3 | Computer power | 12 V output switch (TPS48111 with two MOSFETs in parallel) and the branch eFuses | The gate capacitor limits the main rail. The fans and logic stage wait at least 148 ms from the start of the rail rise. Each eFuse has a slew capacitor. | Maximum capacitor current is 2.15 A at the main switch, 55 mA per fan, 73 mA at the logic eFuse and 33 mA at the USB-C eFuse. The logic-board Orin eFuse charges its 1,000 µF design load at up to 2.26 A. |
| 4 | Logic | Both 5 V bucks, three USB-C eFuses and Orin eFuse | 100 nF buck SS, 10 nF USB DVDT, 3.3 nF Orin DVDT | 10 ms and 0.109/0.122 A nominal into the fitted buck rails. Each USB port draws 2 mA into its fitted 10 µF plus 0.20 mA per µF attached. Orin draws about 1.0 A into the 1,000 µF design load. |
| 5 | Motor core | Motor rail, on the arm command after the supervisor's permit | The fitted TPS2490 regulates Q_PCH through a pulse-rated 1 Ω shunt. The arm window (0.86–1.90 s) ends a ramp that does not finish; the TPS2490 latching fault timer (1.10–6.99 s) backs it up. The ready comparator hands off to the hot-swap. | 1.11 A nominal, 0.92–1.30 A over tolerance. At 58.8 V, 5.32 mF and 0.48 A standby, allow 0.70 s to ready. Into a shorted rail Q_PCH stays inside its hot DC SOA line for the whole window (1.25× at a 90 °C case) and takes up to 145 J per try. The normal-ramp SOA margin is 1.38×. |

The motor rail charges last, and only when the robot is armed, so the computers are up before any actuator has power.

**Open interface.** Mate both link plugs (J_LINK_PWR and J_LINK_SIG) before connecting the battery, as required by the fitted fuse-only feed. A high-side switch trial gives 0.94 V/ms nominal and at most 1.57 V/ms. The computer board's fitted input is 253.1 µF nominal and 305.9 µF maximum, giving 0.481 A peak during a controlled start. On the XT30(2+2) the loop contacts and the feed contacts mate in the same push, and the maker gives no mating order, so a live feed contact can still close after the loop during a slow insertion. The trial is unfitted. [Computer power input requirements](layout/pdn2/NOTES.md#motor-core-feed-requirements) · [Trial and mating analysis](layout/pdn/NOTES.md#computer-feed-ramp-trial)

**Open item (bench):** RobStride does not publish the actuators' input capacitance. The motor-rail ramp is designed for a stated upper bound; measure the real value on the bench.

## Power button and shutdown (D91)

The external button closes J_MASTER_PWR (a JST GH 3-pin plug, D104) pin 1 to ground on pin 3; pin 2 lights an illuminated button's lamp while the master is on. The motor-core latch drives SYS_PWR_EN, which enables the motor hot-swap controller and sends AUX_EN to the computer board. Its 12 V converter switches the computer power. Disconnect the battery before servicing the link because the fused VBAT_AUX contact of J_LINK_PWR stays live. Both boards carry the male XT30(2+2) (no right-angle female 2+2 board part is sold), so the core's live pin is exposed when its cable end is off; its pins sit inside the XT30 shroud. [D89 and D91](DECISIONS.md)

| Event | Fitted behavior |
|---|---|
| Press while off, service switch in RUN | The latch starts the core 5 V and computer 12 V supplies. The motor rail waits for a separate arm permit. The supervisor waits for release of the startup press before accepting a shutdown request. At STARTING firmware writes the PDN2 TMP1075 (0x4A) THIGH 92 °C and TLOW 87 °C; its 80 °C power-up limit would shed 12V EXT at full load. Before it first releases P0 to permit arming, it writes the motor-core INA237 (0x40) TEMP_LIMIT to 0x3580 (107 °C die; reset readback 0x7FF0 never trips; SBOSA20A Table 7-18) and reads it back; it permits arming only on a correct readback, and re-reads it with each current reading, asserting P0 and rewriting it if it reads anything other than 0x3580 (pdn P52). The INA237's ALERT on FAULT_N is the motor core's over-temperature trip; the core has no separate temperature sensor. |
| Short press while running | Expander 0x21 P6 reads high during the press and low on release. The supervisor recognizes the release as a shutdown request. Power stays on while software shuts down. |
| Supervisor completes shutdown | Command zero motor current over the four limb buses and assert P0 to disarm. Request Orange Pi shutdown over USB CDC and installed Jetson shutdown over local Wi-Fi; 12V EXT stays on, because the Jetson runs from it. After both acknowledge, or their shutdown timeout passes, turn 12V EXT off by writing the PDN2 TMP1075 (0x4A) THIGH and TLOW to -128 C, which holds its ALERT low on the eFuse enable, and stop the heartbeat. After DONE low, assert 0x21 P4 to clear the latch. |
| Hold the button continuously | The hardware opens the motor hot-swap and releases AUX_EN after 5.73 s nominal, calculated 4.122–7.945 s over −40 to 85 °C. With software stopped, a short press leaves power on and a long press still turns it off. Release and press again to restart. |
| Service switch in LOCK | The switch grounds SYS_PWR_EN and overrides the latch and button. Return to RUN with the button released, then press to start. |
| E-stop or removal of the link power plug J_LINK_PWR | The arm loop runs through the XT30(2+2) signal pins, so pulling that plug opens the motor hot-swap immediately and also disconnects computer power. Pulling only the GH signal plug J_LINK_SIG drops AUX_EN (pdn2's 12 V turns off) and the I²C bus, but leaves the arm loop closed. The motor rail stays armed with the supervisor unpowered; the motors' own CAN timeout (a firmware setting, not checked here) and the e-stop are then the only stops. |

The 42 V motor-core standby budget is 4.592 mA. The latch starts from the existing clamped MASTER_SRC node. Its comparator and reset switch use switched 5 V. Hot and cold timing, leakage and button bounce still require a bench check. [Fitted circuit, stock and test results](layout/pdn/report-4.md#d91-fitted-power-button)

## What stays immediate

The sequence covers normal on and off. These events still switch at once, and their protection stays sized for them (D2):

| Event | Protection that acts |
|---|---|
| E-stop | Hot-swap opens immediately |
| Short circuit or overload | Hot-swap current trip (latched), eFuses, blade fuses |
| Battery pack pulled under load | Input transient-voltage suppressor, bulk capacitance |
| Actuators braking while driving (regenerative energy) | Brake chopper and its dump resistor |
| Rail overvoltage from any cause | Brake chopper, then the overvoltage cutoff |

Parts that were sized only for normal on and off spikes are reduced; each board's notes name the fault that still sets every remaining protection part.

## Efficiency

A soft start costs no running efficiency. The ramp lasts only while the load capacitance charges; afterwards each switch is fully on, so its loss is its on-resistance, the same as a hard switch. On the motor core the precharge MOSFET is a separate path that carries no current once the hot-swap MOSFETs close. Each charge loses ½CV², about 4 J for 5 mF at 40 V, and a hard switch loses the same energy in the wiring instead. Two 8 Ah packs in series hold about 1 MJ.

## Failure detection and repair

A power MOSFET usually fails short. The sequence lets the supervisor check each stage before the next one starts:

| Failure | How it shows | Detected by | Repair |
|---|---|---|---|
| Motor-rail precharge MOSFET `Q_PCH` open | Rail stays near zero when a valid arm starts the timer. The timer ends the attempt. | Start on the P3 FAULT_N release with a valid battery. If no RS02 reports a rising `VBUS` (0x701C) over 100 ms after that release (the motor-core monitor reads the battery side, D99), report “precharge path open or timed out” and assert P0. Allow up to 0.75 s for a rising rail to arm. An open precharge path also times out in hardware within 1.90 s. After a failed precharge, do not arm again by itself: a new arm command from the operator starts the next try, because each try into a shorted rail puts up to 145 J into Q_PCH. | Remove the heatsink. Preheat the board from below with thermocouples and heat the D2PAK-7 leads and tab with a top hot-air nozzle. Lift only after the tab and all leads reflow. |
| `Q_PCH` short | Rail rises before the permit through the fitted 1 Ω shunt. Precharge current bypasses the main shunt. The fitted shunt bounds the initial charge pulse to 59.9 A and withstands 9.51 A²s against its modeled 11.84 A²s allowance at 90 °C. | Keep P0 high and report “motor rail live while disarmed” if any RS02 answers on CAN while disarmed after discharge (a live rail powers it). This alarm covers both shorted paths. | Remove the heatsink and rework the D2PAK-7 as above. Check the removed FET with gate shorted to source to distinguish a D–S short from its body diode. |
| Hot-swap MOSFET short | Rail remains live while disarmed through the main path. | Same RS02 `VBUS` and P0 check. Use the shunt sign and magnitude under a known load as a clue. At zero load, isolate the paths on an unpowered board to identify the failed FET. | Remove the heatsink. Preheat from below and use a top hot-air nozzle and vacuum pickup to reflow and lift the TOLL package. Its drain joint is under the package. |
| 12 V or 5 V stage switch short | Output present while its enable is off | Supervisor reads the rail before enabling | For 12 V, check for voltage after AUX_EN goes low and the capacitors discharge. If the rail stays live, isolate and test each series MOSFET and its gate drive. 5 V repair is pending. |

## Where the details live

| Board | Decisions | Results |
|---|---|---|
| Motor core | `pdn/DECISIONS.md` | `layout/pdn/report-4.md`, sections "D85 fitted precharge cutoff", "D88 distributed bank and RS02 bench criterion" and "D91 fitted power button" |
| Computer power | `pdn2/DECISIONS.md` | `layout/pdn2/report-noiso.md` |
| Logic | `logic/DECISIONS.md` | `logic/placement_notes.md`, firmware sequence |
