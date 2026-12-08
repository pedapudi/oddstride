# Scenario simulations of the motor power boards: method, validation and results

This report covers two boards. The motor core (`electronics/pdn`) takes the battery, protects it and feeds the actuators and the brake chopper. PDN2 (`electronics/pdn2`) makes 12 V for the computers from the same battery.

The aim is to raise the chance that the first boards work. The robots' own motions are run through models of the actuators and the boards. Each model is checked against an outside reference before its results are used: a vendor model, a datasheet figure or a conservation law. Our own design notes are treated as claims to check.

The scripts, and the commands that run them, are in `README.md`. Every input value, with its source, kind and confidence, is in `inputs/motors.csv` and `inputs/bus.csv`. The documents they cite are in `inputs/sources.csv`. Keys in square brackets refer to the references at the end.

## 1. Summary of findings

- **Bus voltage.**
  - On a full pair of M18 packs (42 V), no Tinfox scenario takes the motor bus above 43.1 V. The actuators trip at 60 V.
  - On a full 14S pack (58.8 V), the bus peaks at 59.75–59.85 V, which is the brake regulating as designed.
  - A full 14S pack leaves 1.2 V below 60 V. The brake's tolerance and the charger's ripple use all but 0.08 V of it, and the actuators' trip tolerance is not published (section 5.4).
- **Pack current in a jump.** Tinfox's scripted 20–22 cm crouch-jump draws 131–139 A from a 36 V pack with the windings at 25 °C, and 251–259 A with them at 145 °C. The TPS48111 short-circuit trip is set to 177–242 A. Jumps up to about 16 cm stay below 177 A at either winding temperature (section 6).
- **Undervoltage cutoff.** On a 60 mΩ pack at half charge, a trot or jump with hot windings pulls the battery terminals below the 10S cutoff (27.83–29.84 V) for a few milliseconds. On the board as simulated here that turns the motors off, because the cutoff comparator had no filter (section 5.3). The board now has one, `C_UV_FILT` (section 11.2): trots and downhill walks ride through, and so does the 30 cm drop except with every filter tolerance at its low end; the hot-winding jump at 60 mΩ still fails, because the pack cannot deliver its power.
- **Heavy robots.**
  - If their actuators return all braking power to the bus, most 15 cm and 30 cm landings return more than the 1.64 kW the 2.2 Ω brake can absorb at 60 V. The actuators then trip within milliseconds.
  - If they return the same share as Tinfox's RS06 (0.29 of m·g·h), every landing stays within the brake (section 7).
- **12 V supply.** The worst bus waveform raises PDN2's raw 12 V rail by at most 26 mV, and an instant 6.35 V input step raises it by 52 mV. The lowest overvoltage trip is 12.89 V (section 8).
- **Thermal.** The board's thermal solver reads 13–39 % hot against Infineon's published figure on a 6 cm² board, so it errs on the safe side. Repeating the hottest jump every 1.5 s on top of 60 A takes the hottest transistor to 72 °C at 36 V and 81 °C at 30 V, against 175 °C. Copper stays below our 130 °C limit and the INA237 below its 107 °C trip (section 9). Those jump currents are above the short trip, so on the present board the hot-swap latches first.

The inputs that decide these results, and the bench measurements that settle them, are in section 10. Recommended board changes are in section 11.

## 2. How results are checked

Outside truth, strongest first:
1. measurement;
2. a vendor model run unchanged;
3. a datasheet figure;
4. a conservation law or closed-form bound.

No board has been measured yet. Each model below is compared with the strongest outside reference available, with a plot and the error.

Every result also has an independent bound. Examples are energy (an actuator cannot return more than the mechanical energy it absorbs) and the maker's current–voltage limit on bus current.

Where an input is our estimate, results are given at both ends of its range. Values that are our own limits are labelled as ours. An example is 130 °C as a copper working limit, against JLC's FR4 glass transition of 135–140 °C.

## 3. Actuator electrical model (`motor.py`)

**Purpose.** The model converts a joint's torque and speed into the power the actuator takes from the battery, or returns to it. It also gives the torque available at each speed and bus voltage.

**Method.** Only the maker's motor constants are used [S, M03, M04, M06]:
- back-EMF constant Ke, line resistance, line inductance, pole count and gear ratio;
- the torque–current points at no load, rated torque and peak torque.

Phase current is read from those points, joined by straight lines. The voltage equation then uses:
- the back-EMF and resistive drop, Vq = E + R_ph·I;
- the inductive drop, Vd = ωe·L_ph·I.

Here R_ph and L_ph are half the maker's line-to-line values, and the drive is assumed not to weaken the field (Id = 0). Under space-vector modulation, |Vq + jVd| may not exceed Vbus/√3. This sets the top speed at each torque.

Bus power is the sum of:
- mechanical power through the gear;
- copper loss, 1.5·I²·R_ph;
- driver loss;
- drag.

Gear efficiency, driver loss and drag are not published. They are bounded by two ends:

| End | Copper | Current | Gear efficiency | Driver loss | Drag |
|---|---|---|---|---|---|
| regen_max (most power returned) | 25 °C, −10 % | −10 % | 1.0 | none | none |
| loss_max (most power drawn) | 145 °C, +10 % | +10 % | 0.9 | 3 % + 1 W | no-load current at speed |

Whether the drive returns braking power to the bus at all is not published either. This regeneration fraction, f, is run at 0 and at 1.

**Validation.** The maker's 48 V torque–speed tables are not used to build the model. The model predicts the top speed at each torque those tables print; Figure 1 compares the two.

| Motor | Error at rated torque | Error at peak torque | Largest error (low torque) |
|---|---|---|---|
| RS06 | +5.8 % | −2.0 % | +10.9 % at 5 N·m |
| RS03 | +4.1 % | +2.2 % | +11.1 % at 10 N·m |
| RS04 | +2.5 % | +7.9 % | +14.0 % at 10 N·m |

- The RS06's predicted no-load speed is 496 rpm, against the maker's 480 rpm ± 10 %.
- With the inductance read as phase rather than line-to-line, the RS06 prediction misses by 36 % at peak torque. This is why the line-to-line reading is used.
- The low-torque errors fall inside the ±10 % tolerance the maker prints on Ke.
- The RS06 CAN-FD manual prints a different 48 V curve [F06]: 377 rpm at 15 N·m, against 426 rpm in the spec sheet at 11 N·m. The maker does not explain the difference.

![Figure 1](figures/motor_tn_validation.png)

*Figure 1. Torque against speed at 48 V for the RS06, RS03 and RS04. Black dots are the maker's printed 48 V tables [S p32, p20, p24]. Red crosses are the RS06 CAN-FD manual's curve, read by eye [F06 p7]. The blue line is the model with nominal constants. The dotted lines are the model with Ke at ±10 %, the maker's printed tolerance.*

**Independent bound.** Battery current cannot exceed what a Vbus/√3 phase voltage delivers at the phase current, about 0.87 × phase Apk (ours: `electronics/ACTUATORS.md` section 10). Without a cap, the loss_max end breaks this bound by up to 4 %: the RS06 at 11 N·m draws 14.2 A against a 13.7 A ceiling. The model therefore caps motoring power at the ceiling whenever a bus voltage is given. The validation reports the uncapped value.

**Limitations.**
- The straight lines between the maker's three current points are ours.
- Iron loss enters only through the no-load current at the loss_max end.
- Field weakening is not modelled. A drive that uses it would reach higher speeds at light load than the model allows.

## 4. Tinfox model and scenarios (`tinfox_scenarios.py`)

**Model.** Tinfox's MuJoCo model was re-exported from the current CAD with 12 RS06 actuators:
- masses and inertias from the CAD solids: 20.435 kg exported, against 20.463 kg in the CAD;
- joint torque limit ±36 N·m, the RS06 command limit [M06];
- 0.012 kg·m² of armature on each actuated joint, the RS06's output-side inertia [S p31].

The export, its source hashes and its non-CAD values are documented in `tinfox/solidcraft/export/README.md`.

**Control and limits.** Each joint is held by a position controller with kp = 80 N·m/rad and kv = 2 N·m·s/rad, run at 0.5×, 1× and 2× those gains. These are the model's gains, not the robot's controller. At every step each joint's torque is limited by the RS06 torque–speed envelope at 36 V (section 3). Nothing else limits the actuators; decision D42 forbids artificial caps (ours: `electronics/DECISIONS.md:54`).

**Scenarios:**
- stand-up from lying;
- sit and stand;
- pose moves (pitch, roll, shift, crouch);
- trot in place;
- trot forward at about 0.4 m/s;
- crouch-jump and landing;
- drops of 15 cm and 30 cm onto the feet;
- a forward trot down a 15° slope;
- an E-stop mid-trot, with the windings shorted after the stop;
- a soft shutdown after a descent: sit, zero current, disarm, auxiliary supply off.

**Checks.**
- *Energy balance.* Actuator work in, less work out, must equal the change in mechanical energy plus joint damping plus contact loss. Contact loss may not be negative. In every run at every gain set, the work the actuators absorb is below the work put in plus the mechanical energy lost. This check found an error in how the knee linkage was initialised; it has been fixed.
- *Standing torque.* At the nominal gains the knees hold 3.9–5.4 N·m. A static estimate that shares the weight equally between the feet gives 3.7 N·m (50.1 N per foot on a 74 mm lever). The rear knees carry more because the centre of mass is behind the middle.
- *Standing hip torque.* The hips hold 1.3–1.7 N·m, against a static 0.55 N·m. The difference is the legs' own weight, which the static estimate leaves out.

**Results** (`results/tinfox/checks.json`):

| Scenario | Peak joint torque, N·m | Largest RMS torque, N·m | Mechanical result |
|---|---|---|---|
| Stand-up | 7.2–9.4 | 4.0 | lifts 43 J of potential energy |
| Trot forward | up to 36 at 2× gain | 10.4 | 82 J in and 22 J out over 4 s at 2× gain |
| Crouch-jump | 36 (knees) | 14.4 | jumps 0.13, 0.20 and 0.22 m at 0.5×, 1× and 2× |
| Drop 30 cm | 26–36 | 7.8 | lands in 56.5, 37.5 and 29.5 ms; absorbs 24–55 J |
| Downhill 15° | 30.6 | 9.7 | absorbs 53–62 J over 4 s |
| E-stop mid-trot | 21.8 | 7.6 | body settles to 65–100 mm |

At 0.5× gain, the shutdown run ends with the body tipped 90° onto its side after sitting down on the slope. At the other gains it does not tip. The cause is the soft gains on a slope; it does not affect the electrical sequence.

**Limitations.**
- The gaits are scripted joint targets, not a balance controller. Peak torques depend on the gains, which is why three gain sets are run.
- The collision shapes are simple proxies: a 22 mm foot sphere, a shin capsule and a body box.
- The CAD mass is uncertain by about ±1 kg.

## 5. Averaged bus model (`bus.py`, `run_bus.py`)

### 5.1 Method

The model averages the motor core over the brake's switching. It contains:
- the battery's open-circuit voltage, internal resistance and loop inductance;
- the ideal diode (LM5050-1 driving three HYG015N10NS1TA) [TI-LM5050, HY-HYG015]. It blocks reverse current. After a block it takes 5–20 ms to turn its gate back on, conducting through the body diode meanwhile;
- the protected-side capacitor bank, and PDN2 as a constant-power load;
- the hot-swap (TPS48111 with three HYG015N10NS1TA and a 0.2 mΩ shunt), with its overload timer and short-circuit trip [TI-TPS4811];
- the motor-bus capacitor bank, the bleeder and the brake chopper;
- the precharge current source;
- the power-sequence state machine (ours: `electronics/POWER-SEQUENCE.md`).

The brake's duty is the position of the bus inside its 0.26 V hysteresis band. It turns on at the lower of two levels (ours: `electronics/pdn/verify.py:342-358`, from [ADI-ADR02] and [TI-LM2903B]):
- the fixed level, 59.16–59.92 V;
- 1.0117–1.0276 × the raw battery voltage.

Below the overload level, the TPS48111 discharges its timer through an internal switch of unpublished strength [TI-TPS4811 §8.3.3.1]. The model runs both physical bounds: an instant reset, and the 39 kΩ bleeder alone. The core's undervoltage cutoff acts on the battery terminal voltage at each 0.1 ms step of the backward-Euler solver.

The model is run at four ends of the unknowns:

| End | Pack | Actuators | Board |
|---|---|---|---|
| OV-42 | 42 V, 60 mΩ | regen_max, f = 1 | least capacitance, no actuator capacitance, PDN2 at 15 W, highest brake levels, slowest diode recovery |
| OV-58.8 | 58.8 V (full 14S), otherwise as OV-42 | as OV-42 | as OV-42 |
| HOT-36 | 36 V, 60 mΩ | loss_max (145 °C), f = 0 | lowest overload level (112 A) and short trip (177 A), fastest timer, bleeder-only discharge, PDN2 at 150 W, highest cutoff 29.84 V |
| COOL-36 | 36 V, 15 mΩ | regen_max (25 °C), f = 1 | nominal trips, instant timer reset, lowest cutoff 27.83 V |

### 5.2 Cross-check against `pdn/sim.py`

`electronics/pdn/sim.py` simulates start-up in ngspice from the board netlist. `bus.py` is a separate implementation that shares only input values with it. `crosscheck_simpy.py` runs both on sim.py's cases and adds a closed form as a third figure.

| Quantity | sim.py | bus.py | Closed form |
|---|---|---|---|
| Slowest precharge, 58.8 V, 5.3 mF | 0.6493 s | 0.6496 s (sim.py's ramped load, no bleeder) | 0.650 s |
| Voltage step at hot-swap turn-on | 4.131 V | 4.131 V | — |
| Switch-on current at 58.8 V | 153.4 A | 152.7 A with 30 nH between the banks; 412 A with none | — |

Two findings:
- sim.py leaves out the board's 3.4 kΩ bleeder. With the bleeder, precharge takes 0.663 s, still within the 0.75 s allowance.
- sim.py's margin to the 177 A short trip at switch-on rests on its estimate of 15 nH of series inductance per capacitor. Bench prediction S2 measures this.

### 5.3 Results per scenario

Each value is the worst over the three gain sets (`results/bus_scenarios.json`). "Trip" means the actuators' 60 V overvoltage trip; "cutoff" means the core's undervoltage cutoff.

| Scenario | OV-42 peak, V | OV-58.8 peak, V | Brake energy, J | HOT-36 lowest battery, V | HOT-36 shunt peak, A | Trip or cutoff |
|---|---|---|---|---|---|---|
| Stand-up, with start, arm and precharge | 41.97 | 58.77 | 0 | 34.6 | 16 | none |
| Sit and stand | 41.98 | 58.78 | 0 | 35.3 | 8 | none |
| Pose moves | 41.98 | 58.78 | 0 | 35.1 | 10 | none |
| Trot in place or forward | 41.98 | 58.78 | 0 | 29.8 | 101 | cutoff at 2× gain, HOT-36 |
| Crouch-jump | 43.07 | 59.75 | 3.9 | 29.8 | 100 | cutoff at all gains, HOT-36 |
| Drop 15 cm | 43.02 | 59.72 | 3.3 | 30.8 | 83 | none |
| Drop 30 cm | 43.12 | 59.77 | 10.7 | 29.7 | 101 | cutoff at 2× gain, HOT-36 |
| Downhill 15° | 42.90 | 59.66 | 0.4 | 29.8 | 99 | cutoff at 2× gain, HOT-36 |
| E-stop mid-trot | 41.98 | 58.78 | 0 | 29.8 | 101 | cutoff at 2× gain, HOT-36 |
| Shutdown after descent | 42.90 | 59.18 | 0 | 29.8 | 99 | cutoff at 2× gain, HOT-36 |

**Trips and latches.** No run trips the actuators at 60 V or latches the hot-swap. The overload timer never reaches 1 % of its trip voltage, and the brake never runs at full duty for more than 3.4 ms.

**Repeated jumps.** A closed form confirms that repeated jumps do not ratchet the timer up to a trip:
- one cool-winding jump spends up to 25 ms above 112 A;
- that charges the timer by at most 91 µA × 25 ms / 117 µF = 19 mV;
- with only the bleeder discharging it (time constant 4.5 s at the lowest capacitance), a jump every 1.5 s settles at 67 mV;
- the trip is at 1.112 V or more.

**E-stop back-EMF.** After the E-stop, the largest rectified back-EMF of any joint is 4.2–6.9 V. That is below the actuators' 12 V undervoltage trip, so the windings cannot power the drives back up.

**Energy bound.** In every run the energy returned to the bus is less than the actuators' braking work in MuJoCo. The 30 cm drop, for example, returns at most 17.2 J of the 60 J dropped.

**Sensitivity to pack resistance at 36 V** (`results/sensitivity.json`):
- A trot with hot windings sags the pack by 1.6 V at 15 mΩ and 7.4 V at 60 mΩ.
- A jump sags it by 2.1–10.9 V with cool windings (15–60 mΩ), and by 3.9–9.4 V with hot windings (15–30 mΩ).
- At 60 mΩ with hot windings, the jump's demand of 7.9 kW exceeds the most the pack can deliver, Voc²/4R = 5.4 kW, and the rail collapses.

A scenario runs without a cutoff only while the pack's voltage stays above the cutoff level (27.83–29.84 V) plus its sag. For a hot-winding trot on a 60 mΩ pack, that means 37.2 V or more. The comparator node HS_UVLO_NODE had no filter capacitor when these runs were made (it has one now, section 11.2; ours: `electronics/pdn/netlist.csv`, the HS_UVLO_NODE rows), so a dip of a few milliseconds is enough to turn the motors off.

### 5.4 Room below 60 V on a full 14S pack

The physical room is 60.0 − 58.8 = 1.2 V. It is used up as follows:
- The brake must stay off at a full pack plus the charger's ripple. Our allowance for that ripple is 0.3 V (ours: `electronics/pdn/verify.py:364`), which puts the brake's lowest level at 59.1 V or above.
- The fixed level's tolerance spans 0.76 V (59.16–59.92 V). It is already built from 0.1 % resistors and a 0.18 % reference.
- That leaves 0.08 V between the brake's highest level and 60 V.

On current firmware the actuators trip "at once at 60 V" [FW p9, p11, p13-14; M06 p22]. The firmware versions are RS06 0.6.0.3 and later, RS03 0.3.1.20 and RS04 0.4.1.21. The tolerance of the actuators' voltage reading is not published. A motor that reads 1 % high trips at 59.4 V, below the brake's upper levels.

The simulated 59.75–59.85 V peaks are the brake regulating inside its band. Returned power does not push the bus past the band. The margin is therefore set by static tolerances, not by the dynamics.

## 6. Pack current against jump height (`jump_sweep.py`)

The crouch-jump's push-off time is varied from 400 ms to 60 ms, with everything else unchanged. Two ends are run at 36 V and 15 mΩ:
- cool: windings at 25 °C with full regeneration;
- hot: windings at 145 °C with none.

The hot end at 60 mΩ collapses from 16 cm upward, because the demand exceeds the pack's 5.4 kW maximum.

| Jump height | Take-off speed | Peak pack current, cool | Peak pack current, hot | Hot: time above 112 A and above 177 A |
|---|---|---|---|---|
| 2 cm | 0.5 m/s | 10–15 A | 17–28 A | 0 and 0 ms |
| 4 cm | 1.0–1.1 m/s | 22–24 A | 40–42 A | 0 and 0 ms |
| 7–8 cm | 1.3–1.45 m/s | 38–41 A | 71–74 A | 0 and 0 ms |
| 9–11 cm | 1.5–1.6 m/s | 47–55 A | 85–100 A (60 mΩ: 99–120 A) | not tabulated |
| 11–12 cm | 1.6–1.75 m/s | 61–65 A | 117–118 A (60 mΩ: 140–142 A) | not tabulated |
| 13–14 cm | 1.75–1.85 m/s | 74–77 A | 143 A (60 mΩ: 191–193 A) | not tabulated |
| 16 cm | 1.9–2.0 m/s | 92 A | 175–181 A | 41–55 and 0–9 ms |
| 20–22 cm (scripted) | 2.2–2.3 m/s | 131–139 A | 245–259 A | 45–68 and 33–41 ms |

The 9–14 cm rows were added on 2026-12-08 (push-off 140–110 ms) to place the jump limit, on a fresh export whose `tinfox_sim.xml` hash matches `tinfox/solidcraft/export/README.md`. They also give the 60 mΩ end, which does not collapse below 16 cm. Between 12 and 13 cm its current rises from 142 A to 191 A, because the sagging pack must supply the same power at a lower voltage. The short trip now starts at 181 A (decision P58). Every condition stays below that up to about 12 cm, with 27 % margin at the worn, hot end. That sets Tinfox's jump limit at 12 cm (decision D113).

![Figure 2](figures/jump_current.png)

*Figure 2. Peak pack current against jump height for Tinfox on a 36 V, 15 mΩ pack, at 1× gain (circles) and 2× gain (squares). Red: windings at 145 °C and no regeneration. Blue: windings at 25 °C and full regeneration. Bands: the TPS48111 overload level (112–142 A) and short-circuit trip (177–242 A) as set on the board. Lines: the core's rating of 60 A continuous and 100 A for 10 s (D79). Source: MuJoCo runs through `motor.py` and `bus.py`.*

**Joints carrying the current.** At the peak of the scripted jump, the four knees are at 35.6–36.0 N·m and 17.5–19.9 rad/s. That is the RS06's peak torque near its speed limit at 36 V. The current stays above 112 A for 16–25 ms with cool windings and about 50 ms with hot windings, all within the push-off.

**Board response.**
- The TPS48111's short trip acts within microseconds of the current exceeding its level and latches the hot-swap off. The hot jump exceeds the trip at every part tolerance.
- The overload timer integrates over seconds (1.55–6.18 s to trip), so a 50 ms burst uses a few percent of it.
- With cool windings the jump stays below 142 A and never reaches the short trip.

**Independent sum.** At the instant of the peak, each joint's mechanical power τ·ω and its copper loss 1.5·Ipk²·R_ph are added up. Ipk is read straight from the maker's torque–current points, with the same tolerance as the end. The total, divided by the bus voltage, is compared with the model:
- cool end: 92.5 A against 92.7 A, and 131.7 A against 132.0 A, both within 1 %;
- hot end: 8–9 % below the model, because the sum leaves out the gear and driver losses that the loss_max end includes.

The ballistic height v²/2g is 10–20 % above the base's apex. The legs fold in flight, which lowers the base relative to the centre of mass.

**The pack.**
- Milwaukee publishes no current limit, pack resistance or protection trip for M18 FORGE packs [MIL-M18]. The pack electronics can turn a tool off, but the trip current is not given (ours: `electronics/BATTERIES.md:129`).
- Blogs, not a teardown, identify the cells as Ampace JP40 21700s, rated 45 A continuous each [AMPACE-JP40]. That would put the cell limit of a 5S2P FORGE 8.0 pack near 90 A continuous (ours: `electronics/DECISIONS.md` D20, not confirmed for FORGE).
- A seller lists "70–85+ A" continuous, without a test [VT-BLOG].

A hot full jump asks 125–155 A of each cell for about 50 ms. No independent test of FORGE packs at that current was found. The pack may sag or cut out before the board trips; which comes first is unknown.

## 7. Heavy-robot envelopes (`heavy.py`)

The load quadruped (8 RS04, 4 RS03), the agile biped (4 RS03, 8 RS06) and the load biped (6 RS04, 4 RS03, 2 RS02) have no model yet. Their joint lists are from ours, `electronics/ROBOTS.md:7-10`. Their masses are our estimates from the simulation plan: 45–60 kg, 25–35 kg and 40–55 kg.

No gait is invented for them. Each envelope follows from physics and the maker's ratings, and drives the bus model at the overvoltage end on 42 V and 58.8 V packs. The two RS02 on the load biped are bounded by their 170 W nameplate [S p10], because the RS02 is not validated here.

**Descent.** Walking down 15° at 0.3–1.0 m/s returns at most m·g·v·sin15°, which is 63–152 W. The brake holds the bus at 42.9 V on a 42 V pack and 59.7 V on a 58.8 V pack. Nothing trips.

**Landing.**
- Landings from 15 cm and 30 cm release m·g·h = 37–162 J.
- The time to absorb it comes from Tinfox's drops, 29.5–56.5 ms over the gain sets. It is scaled by √(leg length ratio), with the ratio taken as 1.0–1.5 (our estimate).
- The scaling assumes gains set for the same static sag fraction. Leg stiffness is then m·g/(sag·L), so the landing time scales with √(L/g) and does not depend on mass.
- The returned power is a half-sine with peak (π/2)·m·g·h/t, limited by what the joints can return at their peak corner.

**Every joint braking at once.**
- At their rated corners, the joints return 3.6–6.2 kW at 42 V and 6.8–9.9 kW at 58.8 V. This is the most power the actuators can push back.
- At that power the actuators trip at 60 V within 0.1–0.7 ms.
- Sustained, the case is unphysical: no robot has that much kinetic and potential energy to give up. As a power level, it sets the time to trip.

**Every joint motoring at once.** At their rated corners with hot windings, the joints draw 160–239 A. This is an upper envelope, not a duty cycle.

**Brake capacity.** At 60 V the brake absorbs at most 60²/2.21 Ω + 15 W = 1.64 kW. Between the brake's turn-on level and 60 V, the capacitor bank stores only 0.05 J on a 14S pack and 1.5 J at 42 V. A landing pulse above 1.64 kW therefore trips the actuators within milliseconds.

**Results with full regeneration (f = 1).** Four landings stay below the trip:
- the 45 kg load quadruped from 15 cm over 69 ms;
- the 25 kg and 35 kg agile biped from 15 cm over 69 ms;
- the 40 kg load biped from 15 cm over 69 ms.

Every other landing trips the actuators 2–34 ms into the landing.

**Results at partial regeneration.**
- For each landing, `results/heavy.json` gives the largest f the brake still holds. Across the landings this ranges from 0.35 to 1.0.
- Tinfox's RS06 at the low-loss end returned 0.29 of m·g·h in its 30 cm drop. At f = 0.29, the brake holds every heavy landing.
- The RS04 loses less to copper per unit torque than the RS06: R_line/Kt² is 0.036 against 0.194 Ω/(N·m/Arms)². It will therefore return a larger share.

The deciding unknown is f. Bench prediction S1 measures it.

## 8. PDN2 12 V supply under bus transients (`pdn2_line.py`)

**Method.**
- `electronics/pdn2/buck_loop.py` models the LM5146 voltage-mode loop for a step in load current. `pdn2_line.py` copies that model and adds the input voltage as a second input.
- The LM5146's line feed-forward scales its ramp with the input voltage, which holds the switch-node average at 15 × V_COMP [TI-LM5146 §8.3.8 p22, Table 7.5 p9]. With an ideal ramp the output does not see the input at all.
- What remains is the ramp lagging the input. TI does not publish that lag; it is bounded here at one switching period (our assumption).
- With the line input off, the copy gives −47.87 mV/A, the same as `buck_loop.load_step`.

**Validation.** TI's application circuit 1 [TI-LM5146 Figure 9-5 p36, Table 9-6 p37] was run with TI's part values and compared with TI's measured load steps [Figures 9-11 and 9-12, p39-40]. The measured curves were read by eye to ±10 mV. TI does not state how much output capacitance remains at 5 V bias; it is bracketed at 35–60 % (our estimate).

| Load step | TI measured dip | Model dip | Error |
|---|---|---|---|
| 6 to 12 A | 125 mV | 142–155 mV | +14 to +24 % |
| 0 to 12 A | 320 mV | 361–407 mV | +13 to +27 % |

The model reaches its lowest point in 11–17 µs, against about 10 µs measured. It overstates the dip, which errs on the safe side.

![Figure 3](figures/pdn2_buck_validation.png)

*Figure 3. Output deviation after a load step for the LM5146 application circuit 1 at 48 V input. Coloured lines show the model with TI's part values, at 35 % and 60 % of the output capacitance remaining and 2 or 5 mΩ ESR. Black points are TI's measured dips, read from the datasheet's Figures 9-11 and 9-12 [TI-LM5146].*

**Results.** The buck is driven with the bus waveforms that swing VBAT_PROT fastest and furthest. The table gives the worst over buck_loop's 256 component corners.

| Bus waveform | VBAT_PROT swing | Raw 12 V rail rise |
|---|---|---|
| Drop 30 cm, HOT-36 | 29.6–35.9 V, 49 V/ms | 26 mV |
| Crouch-jump, HOT-36 | 29.7–35.9 V | 26 mV |
| Crouch-jump, COOL-36 | 33.9–36.6 V | 2 mV |
| Drop 30 cm, OV-42 | 40.5–43.1 V | 2 mV |
| Instant 6.35 V step (synthetic worst) | — | 52 mV |

- **Overvoltage trip.** The raw rail peaks at 12.34 V. The lowest overvoltage trip is 12.89 V (ours: `electronics/pdn2/verify.py:147-158`). If a full 12.5 A load release happens at the same instant, the peak is 12.86 V, 30 mV under the trip; the two events are unlikely to coincide.
- **Downstream buck.** The RT6243 is recommended for up to 17 V input [Richtek DS6243A/B-01, p8].
- **PDN2 cut-off.** PDN2's own battery cut-off falls at 24.38–27.75 V (ours: `electronics/pdn2/CHANGES.md:169`). No scenario brings VBAT_PROT below 29.58 V, because the core's cutoff acts first.
- **Low input.** At the LM5146's 90 % maximum duty, the buck regulates down to about 13.5 V input.

**Limitations.**
- The ramp lag is our bound, not TI's data.
- The interaction between the input filter and the buck's input impedance is not modelled; `electronics/pdn2/sim.py` covers it.
- The bus waveforms are on a 0.1 ms grid without chopper ripple. That ripple is at most the brake's 0.26 V band.

## 9. Thermal: main switches and brake (`thermal.py`)

**Purpose.** To find how hot the main switches, the board copper and the INA237 get under the scenario currents, and how far that is from the limits.

**Method.** The board model is the two-half-sheet network of `electronics/layout/pdn/pisi_brake_thermal.py` and `overload_transient.py`:
- the board's six copper layers in two halves, the FR4 between them and every through-via;
- the pad to the 1.8 K/W heatsink;
- still air at 10 W/m²K on both faces;
- the heat capacity of the copper and FR4.

Each transistor's loss is I²·RDS(on) at its own junction temperature, and the busiest transistor carries 1.3 × its share. `thermal.py` imports that network unchanged, reads the routed board, and replaces the constant current with a time-varying one.

**Validation.** The solver was given Infineon's RthJA test board: 40×40×1.5 mm FR4, PCB vertical in still air [IFX-IPT025 Table 3 and note 5]. Two layouts were run, one with 6 cm² of 70 µm drain copper and one with the minimal footprint. Infineon's junction-to-case resistance was added.

| Case | Infineon | Solver as used (10 W/m²K) | With convection from the Churchill–Chu correlation plus radiation (about 13.5 W/m²K) |
|---|---|---|---|
| 6 cm² drain copper | 40 K/W | 55.7 K/W (+39 %) | 45.1 K/W (+13 %) |
| Minimal footprint | 62 K/W | 178.7 K/W (+188 %) | 151.9 K/W (+145 %) |

The solver models only the drain pad. It leaves out:
- the source and gate leads, and whatever copper they have on Infineon's board;
- the package's top-side convection and radiation;
- FR4's in-plane conductivity (it uses the 0.3 W/mK through-plane value in both directions).

Every one of these makes the solver read hot. The error is largest where the package is the main heat path (minimal footprint) and smallest where board copper dominates. Our board spreads heat through six copper layers and a heatsink, which is closer to the 6 cm² case, so the solver's results for it are conservative.

![Figure 4](figures/thermal_validation.png)

*Figure 4. Junction-to-ambient thermal resistance of a TOLL package on Infineon's 40×40×1.5 mm test board. Dark bars: Infineon's datasheet [IFX-IPT025 Rev. 2.0, Table 3]. Blue: the board solver as used, at 10 W/m²K per face. Light blue: the same solver with the convection and radiation coefficient from the Churchill–Chu vertical-plate correlation [Churchill–Chu 1975; Incropera eq. 9.27] at 1.5 W.*

**Results** (40 °C air; add 11.4 K for the 51.4 °C bay ceiling):

| Case | Hottest Tj | Hottest copper | INA237 | INA237 trip at 107 °C | Tj reaches 175 °C |
|---|---|---|---|---|---|
| Hottest jump trace at 36 V (254 A peak, 51 ms above 112 A), every 1.5 s on top of 60 A, for 30 s | 71.9 °C | 64.8 °C | 56.1 °C | no | no |
| The same trace scaled to a 30 V pack (308 A peak) | 81.1 °C | 70.3 °C | 58.3 °C | no | no |
| Trot, HOT-36 (17 A RMS) | 41.5 °C | 41.4 °C | 41.0 °C | no | no |
| Brake, 30 cm drop at 42 V, from a warm 60 A start | Q_CHOP 56.6 °C | 55.8 °C | 52.8 °C | no | no |

**Steady repetition.** If the jump is repeated without end, the hottest transistor settles at 68.3 °C at 36 V and 76.3 °C at 30 V.

**Brake losses.** In the brake case, Q_CHOP takes 0.31 J at an 8.8 W peak. The off-board dump resistor takes 10.7 J at a 607 W peak.

**Limits used.**
- 175 °C is the HYG015N10NS1TA's maximum junction temperature [HY-HYG015].
- 130 °C is our copper working limit (ours: `electronics/pdn/DECISIONS.md` P53), against JLC's FR4 glass transition of 135–140 °C.
- 107 °C is our INA237 trip (ours: `electronics/pdn/DECISIONS.md:58`, P52).

**The 60 A start.** It sits at 56 °C here, against 65 °C in the earlier `design.json` check and 69 °C in `post.py`. This model uses RDS(on) at the actual junction temperature, where the earlier check used a fixed 1.7× hot value, and it puts the copper and shunt heat on the heatsink only. For a conservative reading, add about 13 K.

The jump currents in this table are above the present short trip of 177–242 A. On the board as designed, the hot-swap latches before this heating happens. The table answers a narrower question: would the transistors survive repeated hot jumps if the short trip were raised (section 11, recommendation 1)? They would, with more than 90 K to spare.

![Figure 5](figures/thermal_scenarios.png)

*Figure 5. Temperatures against time from the board thermal model (`pdn.kicad_pcb`, sha256 5372b92c…) in 40 °C air. From left: the hottest jump's shunt current repeated every 1.5 s on top of 60 A, at 36 V and scaled to 30 V; the hot-winding trot; the brake during a 30 cm drop at 42 V. Red: hottest main transistor junction. Orange: hottest board copper. Blue: INA237. Purple: Q_CHOP junction. Dashed lines: 175 °C (datasheet), 130 °C copper and 107 °C INA237 trip (both ours).*

**Limitations.**
- The package's own heat capacity is left out, which is conservative.
- The freewheel diode's loss is not in the trace.
- The 30 V case is the 36 V trace with its current scaled.

## 10. Deciding inputs and the bench measurements that settle them

The bench predictions are in `electronics/reviews/readiness/BRINGUP-pdn.md` section 8 (S1–S6, T1–T4) and `BRINGUP-pdn2.md` section 10 (L1, L2).

| Input | Range used | Decides | Settled by |
|---|---|---|---|
| Actuator regeneration fraction f | 0–1 | whether heavy-robot landings trip; brake energy | S1: one RS06 driving another at 10 rad/s, with f taken from the supply current |
| Winding temperature during a jump | 25–145 °C | jump current against the short trip | S5: robot jump, with the winding temperature read from the actuator |
| Pack resistance | 15–60 mΩ | sag against the undervoltage cutoff; collapse at 60 mΩ | `electronics/BATTERIES.md` tests 5 and 6; S4 for the cutoff's response |
| Inductance between the capacitor banks | 0–30 nH | switch-on current against the short trip | S2 |
| Tolerance of the actuators' 60 V trip | not published | 14S operation | ramp one actuator to its trip on a bench supply, recording `VBUS` and the supply voltage |
| FORGE pack protection trip | not published | whether the pack or the board limits a jump | `electronics/BATTERIES.md` test 6 (turn-off), with pulses up to 250 A |
| LM5146 feed-forward lag | 0 to one switching period | 12 V line response | L1 |
| Heat path through the board and package | solver reads 13–39 % hot | junction temperatures | T1–T3 |

## 11. Recommended board changes

These are recommendations with their basis. No board file was changed.

### 11.1 Jump current against the short trip (motor core)

Decision D42 requires the board to carry the actuators' own peaks (ours: `electronics/DECISIONS.md:54`). Through the shunt on a 15 mΩ pack, a full-height jump with hot windings draws:
- 210 A at 42 V;
- 254 A at 36 V;
- 308 A at 30 V.

Each burst lasts about 50 ms. The 177–242 A short trip turns that into a latch.

- **Option A.** Raise the short-trip setting (R_HS_ISCP, `verify.py:175`) so that its low end clears the worst analysed peak plus our 10–20 % margin, about 340–370 A. Section 9 shows the transistors stay below 82 °C under repeated hot jumps at 308 A. The 112–142 A overload timer still guards against sustained overload. Rerun `layout/pdn/overload_transient.py` at the new level for the timer's full 6.18 s.
- **Option B.** Accept that full-height jumps need cool windings and a stiff pack. Record the jump height the board supports at any winding temperature, about 16 cm.

Either way, first settle whether a FORGE pack can deliver 250–300 A pulses at all. That is unknown.

### 11.2 Undervoltage cutoff filter (motor core)

The 10S cutoff protects the cells from over-discharge, which builds up over minutes. A load sag lasts milliseconds. A filter of about 10–50 ms on the cutoff comparator would ride through jump and trot sags without weakening that protection.

The E-stop loop feeds HS_UVLO_NODE through LOOP_SENSE, so a filter there might seem to delay the E-stop. It does not: DONE follows LOOP_SENSE through R_DONE, upstream of the filter (below).

**Done (2026-12-08, `electronics/pdn/CHANGES.md`, decision P57).** `C_UV_FILT`, 4.7 µF 25 V X5R, sits on HS_UVLO_NODE, the comparator's own input. DONE follows LOOP_SENSE through R_DONE, upstream of it, so the E-stop and a pulled link still cut DONE at once (`pdn/sim.py`: 0.02 ms with or without the capacitor). Through the divider's 7.52 kΩ (10S) it gives 35 ms nominal and 20.5–39 ms over tolerance, temperature, ageing and DC bias (the bias is our estimate). Battery monitors delay their own undervoltage response by 1–16 s [BQ76920], so even the high end gives up nothing the cutoff exists for.

The capacitor is not on ESTOP_LOOP_A, the battery-only part of the divider suggested above: with the loop open, that node sits at D_LOOP's 15 V clamp, and a capacitor there carries that charge into the next arm and shows the comparator a full battery. In `pdn/sim.py` a 25 V pack then armed for about 0.4 s. On HS_UVLO_NODE the capacitor starts empty at each arm, so arming waits 35–63 ms longer instead.

`uv_filter.py` runs every scenario through `bus.py` with the filter (`bus.P.uv_tau`, a first-order view of VBAT_PROT) at HOT-36 and COOL-36, all gains, with and without the hot-swap trips (`results/uv_filter.json`):

| Time constant | HOT-36 trot (place, forward) | HOT-36 drop 30 cm | HOT-36 downhill 15° | HOT-36 crouch-jump | COOL-36 |
|---|---|---|---|---|---|
| none (before) | cutoff at 2× gain | cutoff at 2× gain | cutoff at 2× gain | cutoff at all gains | no cutoff |
| 10 ms | rides through | cutoff at 2× gain | rides through | short-trip latch at all gains | no cutoff |
| 20.5 ms (lowest fitted) | rides through | cutoff at 2× gain | rides through | short-trip latch | no cutoff |
| 21 ms | rides through | rides through | rides through | short-trip latch | no cutoff |
| 35 ms (nominal), 39 ms (highest) | rides through | rides through | rides through | short-trip latch | no cutoff |

- The drop is the deciding case: VBAT_PROT stays 3.3 V below the 29.84 V cutoff for 25 ms. For a step that deep from the running voltage, a first-order filter trips after τ ln((m + d)/d), 21.9 ms at τ = 21 ms. The simulated sag is shallower at its ends, so 21 ms just rides through. At the lowest fitted value, with every tolerance at its low end at once and the hot 60 mΩ pack at 2× gain, the drop still cuts the motors.
- The hot-winding jump at 60 mΩ is not an undervoltage problem. Its 7.9 kW demand exceeds the 5.4 kW the pack can deliver (section 5.3), the rail collapses, and the short trip latches. With the trips disarmed the cutoff still acts, as it should for a collapsing pack.
- A pack that is really low still turns the motors off. A trot on a pack 0.5 V above the cutoff (open circuit) cuts at 139 ms without the filter and 156–175 ms with it (20.5–39 ms). A pack voltage falling through the cutoff cuts one time constant late.
- Bench prediction S4 measures the time constant.

### 11.3 14S packs with RobStride actuators

A full 14S pack leaves 0.08 V between the brake's highest level and the actuators' 60 V trip, and the trip's tolerance is not published. Lowering the fixed brake level does not help. The level must stay above the full pack, or the brake dumps the battery into the resistor at 58.8/2.2 = 27 A.

The options, in order of preference:
- **(a)** State that 14S is not supported with these actuators at full charge. 12S (50.4 V) and 13S (54.6 V) packs leave 4–9 V of room.
- **(b)** Use 14S only below about 57.5 V at arming, or with a charger set to about 4.1 V per cell. At 57.5 V the battery-tracking level governs, at 58.2–59.1 V, which leaves about 0.9 V. Stopping at 4.1 V per cell gives up roughly 5–10 % of capacity, a rough figure for NMC cells.
- **(c)** Measure the trip tolerance on real actuators first. A tolerance under about 0.1 % would make the present design acceptable.

This affects only a future 14S pack (D1). Tinfox's M18 pair peaks at 43.1 V.

### 11.4 Heavy-robot brake capacity

If S1 shows f near 1, the 2.2 Ω brake (1.64 kW at 60 V) cannot hold heavy landings. Holding a 9.4 kW landing pulse needs about 0.37 Ω at 59 V and 160 A of switch current. That is a different brake, not a resistor change. Measure f before sizing it. At Tinfox's f = 0.29, the present brake holds every landing.

## References

Full entries, with URLs, are in `inputs/sources.csv`.

- [S] RobStride, RS series product specification, 2026-10-09. github.com/RobStride/Product_Information, commit 9dcbce6d.
- [M03], [M04], [M06] RobStride, RS03, RS04 and RS06 user manuals (CAN), 2026-10-23. Same repository.
- [F06] RobStride, RS06 user manual (CAN-FD), 2026-08-26. Same repository.
- [FW] RobStride, firmware update notes, release V26.05.19. github.com/RobStride/Product_Information/releases/tag/V26.05.19.
- [TI-TPS4811] Texas Instruments, TPS4811-Q1 datasheet, SLUSEE5E, revised April 2026. ti.com/lit/ds/symlink/tps4811-q1.pdf.
- [TI-LM5050] Texas Instruments, LM5050-1 datasheet, SNVS629F. ti.com/lit/ds/symlink/lm5050-1.pdf.
- [TI-LM5146] Texas Instruments, LM5146 datasheet, SNVSBV0A, June 2021. ti.com/lit/ds/symlink/lm5146.pdf.
- [TI-LM2903B] Texas Instruments, LM2903B datasheet, SLCS005AH. ti.com/lit/ds/symlink/lm2903b.pdf.
- [ADI-ADR02] Analog Devices, ADR01/ADR02/ADR03/ADR06 datasheet, Rev. R.
- [HY-HYG015] HUAYI, HYG015N10NS1TA datasheet, V1.0. LCSC C2979263.
- [IFX-IPT025] Infineon, IPT025N15NM6 final datasheet, Rev. 2.0, 2024-04-16, Table 3 and note 5.
- [BQ76920] Texas Instruments, BQ769x0 battery monitor datasheet, SLUSBK2I, revised March 2022, Electrical Characteristics: UV delay options 1, 4, 8 and 16 s. ti.com/lit/ds/symlink/bq76920.pdf.
- [AMPACE-JP40] Ampace, 21700A (JP40) cell specification, revision A, 2023-06-19.
- [MIL-M18] Milwaukee, M18 battery pack operator's manual 58-22-1815D21.
- [VT-BLOG] Value Tools, Milwaukee M18 battery guide, 2026-09-08. A seller blog; no test method is given.
- [Richtek DS6243A/B-01] Richtek, RT6243A/B datasheet, June 2019.
- Churchill, S. W. and Chu, H. H. S., "Correlating equations for laminar and turbulent free convection from a vertical plate", Int. J. Heat Mass Transfer 18 (1975) 1323–1329. Incropera et al., Fundamentals of Heat and Mass Transfer, 6th ed., eq. 9.27.
- Ours, claims to check, at commit ad71dfb:
  - `electronics/ACTUATORS.md`, `BATTERIES.md`, `DECISIONS.md`, `ROBOTS.md` and `POWER-SEQUENCE.md`;
  - `electronics/pdn/verify.py`, `sim.py`, `parts.csv`, `netlist.csv` and `DECISIONS.md`;
  - `electronics/pdn2/buck_loop.py`, `verify.py` and `CHANGES.md`.
