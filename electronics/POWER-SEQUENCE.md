# Power sequence: soft on and soft off

Decision D85 (owner, 2026-12-05) in `DECISIONS.md`. This note describes how the robot turns on and off without current or voltage spikes, which part of each board does it, and which faults still need fast protection. Values marked **pending** come from the board passes now in progress and are filled in when each board is accepted.

## Why

A switch that closes onto an empty capacitor draws a current limited only by wiring resistance. Closing the battery onto the motor rail would charge the rail's bulk capacitors and the 12 actuators' input capacitors in microseconds, at hundreds of amps. A switch that opens while current flows forces the wiring inductance to keep that current moving, so the voltage at the switch jumps. Both events used to be absorbed by sized parts: precharge resistors with a large pulse rating, transient-voltage suppressors, snubbers and bulk capacitors.

The sequence reduces inrush and normal shutdown spikes.

- **Turn-on.** The motor precharge and downstream supplies limit capacitor charging current.
- **Turn-off.** The supervisor commands near-zero motor current before disarming. The hardware deadline can open the motor switch under load if the supervisor stops responding.

## How a soft start works

The capacitors are the load, not the remedy. Each stage puts a MOSFET between its supply and its load capacitance C and lets the MOSFET's voltage fall slowly instead of switching it fully on at once. The charging current is

  I = C × dV/dt

so a slow, controlled voltage ramp gives a small, controlled current. With a linear regulator and a purely capacitive load, charging to the supply voltage stores ½CV² in the capacitor and dissipates another ½CV² as heat. Standby loads add heat during the ramp. A stalled-ramp detector limits the time the MOSFET must survive full voltage into a short. The device must meet its safe operating area for both trajectories.

Small capacitors only set the ramp time: a soft-start capacitor on a buck converter, a dv/dt capacitor on an eFuse, or a gate capacitor on a discrete MOSFET. They are a few nanofarads to a few hundred nanofarads.

## Turn-on order

| Step | Board | Stage | How the ramp is made | Value |
|---|---|---|---|---|
| 1 | Motor core | Battery protection and the computer-power feed (VBAT_AUX) | Diode FETs and a 20 A fuse feed J_LINK, with AUX_EN controlling the 12 V stage on pdn2 | VBAT_AUX is live whenever the pack is connected. AUX_EN rises at master-on. |
| 2 | Computer power | 12 V buck (LM5146) | The 100 nF soft-start capacitor limits the raw 12 V rise. | 8.0 ms nominal, 4.95–12.25 ms calculated. Up to 3.73 A charges the raw capacitors. |
| 3 | Computer power | 12 V output switch (LTC4368) and the branch eFuses | The gate capacitor limits the main rail. The fans and logic stage wait at least 148 ms from the start of the rail rise. Each eFuse has a slew capacitor. | Maximum capacitor current is 2.15 A at the main switch, 55 mA per fan, 73 mA at the logic eFuse and 33 mA at the USB-C eFuse. The logic-board Orin eFuse charges its 1,000 µF design load at up to 2.26 A. |
| 4 | Logic | Both 5 V bucks, three USB-C eFuses and Orin eFuse | 100 nF buck SS, 10 nF USB DVDT, 3.3 nF Orin DVDT | 10 ms and 0.109/0.122 A nominal into the fitted buck rails. Each USB port draws 2 mA into its fitted 10 µF plus 0.20 mA per µF attached. Orin draws about 1.0 A into the 1,000 µF design load. |
| 5 | Motor core | Motor rail, on the arm command after the supervisor's permit | The fitted TPS2490 regulates Q_PCH through a pulse-rated 1 Ω shunt. A comparator checks the rail rise against elapsed time. The ready comparator hands off to the hot-swap. | 1.32 A nominal, 1.10–1.56 A over tolerance. At 58.8 V, 5.32 mF and 0.48 A standby, allow 497 ms to ready. A short cuts off within 9.91 ms of entering current regulation. At a 90 °C case, the calculated SOA margins are 1.152× during normal precharge and 1.632× into the short. |

The motor rail charges last, and only when the robot is armed, so the computers are up before any actuator has power.

**Open interface.** Mate J_LINK before connecting the battery, as required by the fitted fuse-only feed. A high-side switch trial gives 0.94 V/ms nominal and at most 1.57 V/ms. The computer board's fitted input is 253.1 µF nominal and 305.9 µF maximum, giving 0.481 A peak during a controlled start. The two existing loop contacts can close before the feed contacts seat. A pause during insertion can therefore leave the computer board facing a live feed when a power contact closes. The trial is unfitted. [Computer power input requirements](layout/pdn2/NOTES.md#motor-core-feed-requirements) · [Trial and mating analysis](layout/pdn/NOTES.md#computer-feed-ramp-trial)

**Open item (bench):** RobStride does not publish the actuators' input capacitance. The motor-rail ramp is designed for a stated upper bound; measure the real value on the bench.

## Turn-off order

| Step | Trigger or action | Board | Time limit |
|---|---|---|---|
| 1 | Normal off request | Motor core senses the master switch with J_LINK attached | Opening the master contact pulls expander 0x21 P6 low and starts both timers. Use the master switch before unplugging J_LINK. Pulling the link opens the wired arm loop and immediately breaks I²C and the only computer-power feed. |
| 2 | Supervisor commands zero current on all four limb buses, then asserts disarm at 0x21 P0 | Logic | Start on the falling P6 input. P0 can open the motor switch before the hardware deadline. |
| 3 | Motor hot-swap opens at P0 disarm or the hardware deadline | Motor core | The motor timer trips at 0.285 s nominal, or 0.158–0.444 s over the calculated −40 to 85 °C bounds. Allow up to 0.464 s including gate release. Wired E-stop and link removal bypass the delay. |
| 4 | Supervisor asks the Orange Pi over USB CDC and an installed Orin over local Wi-Fi to shut down. After motor-off and OS readiness acknowledgments, 0x21 P4 asserts PC_OFF and releases AUX_EN. | Logic | Before the power-board hold-up expires. Validate the OS services and late acknowledgments on the bench. |
| 5 | USB-C fast-charge ports are shed | Computer power | At the normal off request, the supervisor asserts 0x20 P2 and stops the USB-C heartbeat. The eFuse opens while computer power stays on. When the motor core releases AUX_EN or removes the battery feed, the two output MOSFETs open and block back-feed. Battery UVLO is 24.0 V falling and 25.0 V rising nominal. |
| 6 | 12 V opens | Motor core controls AUX_EN. The fused VBAT_AUX remains live at the attached link. | After the motor switch opens, P4 can release AUX_EN. The hardware hold releases at 29.5 s nominal and 27.2 s in nominal circuit simulation. The conservative −40 to 85 °C estimate spans 15.3–53.3 s. |

The two RC timers run with the supervisor stopped. Master-off also blocks a new precharge before the motor deadline. Closing the master contact discharges both timing capacitors. On the bench, measure both deadlines from contact opening and check the timer leakage at temperature. Confirm that the operating systems can shut down within the measured minimum hold. [Motor-core shutdown circuit and limits](layout/pdn/report-4.md#d85-dual-comparator-shutdown)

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
| Motor-rail precharge MOSFET `Q_PCH` open | Rail stays near zero when a valid arm starts the timer. The timer ends the attempt. | Start on the P3 FAULT_N release with a valid battery. If INA228 shows no rise over 100 ms after that release, report “precharge path open or timed out” and assert P0. Allow up to 0.50 s for a rising rail to arm. An open precharge path also times out in hardware within 1.15 s. | Remove the heatsink. Preheat the board from below with thermocouples and heat the D2PAK-7 leads and tab with a top hot-air nozzle. Lift only after the tab and all leads reflow. |
| `Q_PCH` short | Rail rises before the permit through the fitted 1 Ω shunt. Precharge current bypasses the main shunt. The fitted shunt bounds the initial charge pulse to 59.9 A and withstands 9.51 A²s against its modeled 11.84 A²s allowance at 90 °C. | Keep P0 high and report “motor rail live while disarmed” if the INA228 sees an unexpected rise or voltage above 2 V after discharge. This alarm covers both shorted paths. | Remove the heatsink and rework the D2PAK-7 as above. Check the removed FET with gate shorted to source to distinguish a D–S short from its body diode. |
| Hot-swap MOSFET short | Rail remains live while disarmed through the main path. | Same INA228 and P0 check. Use the shunt sign and magnitude under a known load as a clue. At zero load, isolate the paths on an unpowered board to identify the failed FET. | Remove the heatsink. Preheat from below and use a top hot-air nozzle and vacuum pickup to reflow and lift the TOLL package. Its drain joint is under the package. |
| 12 V or 5 V stage switch short | Output present while its enable is off | Supervisor reads the rail before enabling | For 12 V, check for voltage after AUX_EN goes low and the capacitors discharge. If the rail stays live, isolate and test each series MOSFET and its gate drive. 5 V repair is pending. |

## Where the details live

| Board | Decisions | Results |
|---|---|---|
| Motor core | `pdn/DECISIONS.md` | `layout/pdn/report-4.md`, sections "Soft on/off adopted", "D85 fitted precharge cutoff" and "D85 dual-comparator shutdown" |
| Computer power | `pdn2/DECISIONS.md` | `layout/pdn2/report-noiso.md` |
| Logic | `logic/DECISIONS.md` | `logic/placement_notes.md`, firmware sequence |
