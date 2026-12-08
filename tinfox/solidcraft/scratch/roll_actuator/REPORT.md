# Tinfox hip roll: RS02 on the roll, or all RS06?

2026-12-08. The owner asked: "I want to be able to use RS-02 for hip roll, RS-06 for everything
else, but I'm not sure that's possible to survive kicks. In which case, it seems like the Tinfox
will be all RS-06."

## Answer

**No: the RS02 should not be the roll actuator on Tinfox.** The reason is normal duty, not kicks.

- At the robot's real mass (19.8 kg with RS02 rolls, from the CAD), a steady trot needs 6.1 N·m RMS
  at each roll joint. The RS02 is rated 6 N·m, measured on a large aluminium plate in open air.
  That leaves no margin before the enclosed mounting on Tinfox is even counted.
- Several ordinary agile cases reach or pass the RS02's 17 N·m peak:
  - a fast trot with a flight phase: 17.9 N·m;
  - a 15 cm drop onto four feet: 15.6 N·m, a 9 % margin where the owner's rule asks for 10 to 20 %;
  - a stepped-out push-recovery stance: 17.3 N·m;
  - a 15 cm drop landing on two feet first: 30 N·m.
- The RS06 carries all of these with margin. The one exception is a 30 cm drop onto two feet
  (51 N·m), which needs a landing strategy whatever the motor.

Kicks do not decide between the motors.
- In a firm kick (a person's foot at 4 m/s on the shin), the gear sees about 2.6 to 2.7 times
  the motor's peak torque. That is about 46 N·m in an RS02 and about 99 N·m in an RS06. The ratio
  is the same because the rotor inertia behind the gear grows with the motor.
- Whether either gear survives depends on a strength the maker does not publish. A bench test
  settles it (see the last section).

The RS02 roll would work only for walking and slow trotting on grippy floors, with a controller
that leans each foot force inward by about 27 % of its vertical load. That is not the agile robot.
**Tinfox should be all RS06.**

## Inputs and how sure they are

| Quantity | Value | Source and confidence |
|---|---|---|
| Robot mass, all RS06 | 20.60 kg | CAD, chassis E build `build/asm_lite_E_e/tinfox.sc` (sha256 prefix in `cad_inputs.json`). About ±1 kg: board, fan and lidar envelopes are solid blocks at 1.29 g/cm³ (about 2.6 kg of blocks, probably 1.3 to 1.6 kg too heavy), while screws, bearings and cables are absent (about 0.8 to 1.1 kg) |
| Robot mass, RS02 roll | 19.83 kg | CAD minus 4 × 193.5 g. RS02 405 g against RS06 621 g (maker's figures), with the RS02 roll housing 22.5 g heavier (`build/asm_lite_D_rs02roll/roll_fixed.sc`) |
| Foot offset outboard of the roll axis, d | 81.2 mm | CAD, foot centroid (FR leg) |
| Foot contact below the roll axis, h | 297.4 mm | (170 + 148) cos 30° + foot radius 22, stand pose (hip 30°, knee −60°) |
| COM height above ground | 294 mm | CAD |
| Half-track (foot to centreline) | 149 mm | CAD |
| Rear-leg share of weight | 52.5 % | COM 12.5 mm aft of centre |
| Swinging leg mass; its moment about the roll axis | 2.38 kg; 0.70 N·m | CAD (carrier with hip motor, thigh with knee motor, crank, rod, shin) |
| Leg inertia about the roll axis, stand pose | 0.0218 kg·m² | CAD, FR leg. The FL and RL inner thigh meshes do not close in this build, so the mirror-image FR leg is used |
| RS02 gear; output-side inertia | 7.75:1; 0.0042 kg·m² | Maker (ACTUATORS.md sections 1 and 3) |
| RS06 gear; output-side inertia | 9:1; 0.012 kg·m² | Maker |
| RS02 rated / peak / stalled-rated | 6 (7 on the 150 × 150 plate) / 17 / 6 N·m | Maker; overload table M02 p9 |
| RS06 rated / peak / stalled-rated | 11 / 36 / 8 N·m | Maker |
| Gear torsional stiffness, k_g | 1500 to 10000 N·m/rad | **Not published.** Bracket from small precision planetary gearheads of similar torque; factor-of-three uncertainty |
| Leg lateral stiffness seen at the roll axis | 5000 N·m/rad | Estimate, factor of three |
| Lug-on-stop-bar stiffness | 1e5 N·m/rad (6061) | Estimate, factor of three |

The exported MJCF was not used. It is stale: it has the phase-1 masses, ctrlrange ±17 N·m and
armature 0.0042 on every joint (RS02 values). Nothing was re-exported.

## 1. Normal duty

Method (`roll_torque.py`): quasi-static, one leg, viewed along the roll axis.
- The joint torque is the moment of the ground force on the foot about the roll axis,
  τ = y′·Fz + z′·Fy − m_leg·g·y_c. Here y′ and z′ are the foot's offsets from the axis, and m_leg
  and y_c are the swinging leg's mass and the outboard offset of its centre of mass.
- Fz comes from the robot mass, the leg's share of support and a dynamic factor stated per case.
- A lateral foot force Fy pointing inward by d/h = 27 % of Fz cancels the vertical moment.
  Pointing outward, it doubles it. Each case states the lateral force it assumes.
- Margin rule: the demand × 1.15 must be at most the rating (the owner's 10 to 20 % margin).

| Case | Roll demand, RS02-roll robot, N·m (RMS over a cycle) | RS02 rating used | RS02 verdict | All-RS06 demand | RS06 verdict |
|---|---|---|---|---|---|
| Standing, 4 feet | 3.4 | stalled-rated 6 | OK | 3.6 | OK |
| Walk (crawl), stance peak | 8.0 (4.6) | peak 17; rated 6 | OK | 8.3 (4.8) | OK |
| Trot, duty 0.5, vertical forces | 12.3 (**6.1**) | peak 17; rated 6 | peak OK; **RMS at the rating, no margin** | 12.8 (6.3) | OK |
| Trot, lateral force 0.1 Fz outward | **17.1** (8.5) | peak 17; rated 6 | **over** | 17.8 (8.8) | OK |
| Fast trot, duty 0.35 | **17.9** (7.4) | peak 17; rated 6 | **over** | 18.6 (7.7) | OK |
| Turn in trot, 0.3 g, inside leg | 10.5 | peak 17 | OK | 10.9 | OK |
| Push recovery, 0.4 g, 2 feet, legs at roll 0 | 8.6 | peak 17 | OK | 8.9 | OK |
| Push recovery, 0.4 g, stepped out 15° | 13.6 | peak 17 | OK (25 % margin) | 14.2 | OK |
| Stepped out 15°, vertical force 0.6 mg | **17.3** | peak 17 | **over** | 18.0 | OK |
| Landing, 15 cm drop, 4 feet | **15.6** | peak 17 | **9 % margin, under the rule** | 16.2 | OK |
| Landing, 15 cm drop, 2 feet first | **30.3** | peak 17 | **over** | 31.5 | 14 % margin |
| Landing, 30 cm drop, 4 feet | **25.3** | peak 17 | **over** | 26.4 | OK |
| Landing, 30 cm drop, 2 feet first | **48.9** | peak 17 | **over** | **50.8** | **over** (needs a landing strategy) |
| Side slope 15°, body parallel | 3.0 | stalled-rated 6 | OK | 3.2 | OK |
| Side slope 25°, downhill leg | 5.8 | stalled-rated 6 | held at the rating | 6.0 | OK |
| Self-righting push | 7.1 (±50 %) | peak 17; overload table | OK | 7.4 | OK |

The full table, with each case's basis, is `torque_table.md`; the numbers are in `torque_table.json`.

Bases of the dynamic factors:
- **Trot.** A half-sine vertical force over the stance fraction β. Its mean over the cycle equals
  the leg's share of the weight, so the peak is (π/2)(0.2625 mg)/β: 0.82 mg at β = 0.5 and
  1.18 mg at β = 0.35.
- **Landing.** The mean total force is mg(1 + drop/stroke), with a 0.10 m leg stroke. The peak is
  π/2 times the mean.
- **Push recovery and turning.** Every stance foot takes a lateral force in proportion to its
  vertical load. The robot tips at 0.51 g on this track, so 0.4 g is a hard recovery.
- **Self-righting.** The body tips about its lower floor edge (moment 12.8 N·m). The two lower
  legs each supply half, with a lever ratio of 0.74, times 1.5 to start the motion. Pose-dependent,
  ±50 %.

Turning and lateral pushes are milder than one might expect. On the far side, load transfer
unloads the leg whose lateral force points outward. On the near side, the lateral force points
inward and relieves the vertical moment.

**Thermal.** The trot RMS of 6.1 N·m equals the RS02 rating. The maker rates it at 25 °C on a
260 × 280 mm plate (S: 7 N·m on 150 × 150). On Tinfox the roll can sits in an aluminium housing
inside a skin tunnel, with a 1 mm gap to the liner. Its continuous rating there is not known and is
probably lower. The roll joint barely turns in a trot, so the stalled condition is the closer one
(rated 6 N·m stalled; one phase heats 1.41 times faster). The RS06 runs the same trot at 6.3 N·m
RMS against 11 N·m.

**Cross-check against known robots.** These figures are recalled and not verified here, so treat
them as indicative. Peak roll torque ÷ (m·g·d):
- MIT Mini Cheetah: about 3.1 (9 kg, 62 mm, 17 N·m);
- Unitree Go1: about 2.5 (12 kg, 80 mm, 23.7 N·m);
- Tinfox with RS06: 2.2;
- Tinfox with RS02: 1.1.

The RS06 puts Tinfox near Go1. The RS02 puts it at a third of the Mini Cheetah's authority with the
same 17 N·m motor class.

**The controller can lower these numbers, but should not have to.** A whole-body or MPC controller
can squeeze the feet inward, with left and right lateral forces cancelling, to cut stance roll
torque toward zero. This needs friction of at least 0.27 on every foot. It fails on smooth floors
and when one foot carries the load.

## 2. Kicks and impacts

### Load path (checked in the CAD part recipes)

- The thigh hangs from the hip motor. The hip motor's stator is bolted into the **carrier**.
- The carrier's Ø50 journal runs in the 6810 pair inside the **roll housing**. The housing bolts
  to the end frame. This path carries the leg's radial loads and moments into the frame.
- The journal is clamped to the roll output flange by 6 × M4 on r 12 (no dowels; the key bores
  are hex-key access). This path, through the gear to the rotor, carries **only roll torque**.
- The carrier's two **lugs** (fingers at r 44.5 to 47.5 mm) land on the **stop bar of the end
  frame** at ±62°.

**The stop is in the direct load path from the leg to the frame, in parallel with the gear.** Once
a lug lands, the leg's momentum goes into the frame through the lug. The gear then carries only:
- the motor's own torque;
- the torque that stops the roll rotor, which keeps turning behind the gear.

One caveat: the journal is both clamped to the motor's output flange and carried by the 6810 pair.
The motor's internal output bearing therefore shares the leg's moments in proportion to stiffness.
That share is not quantified.

### Model

`kick.py` models the joint as three inertias in a chain:
- the rotor (0.0042 kg·m² RS02, 0.012 RS06);
- the carrier with the lugs (0.00087 kg·m²);
- the distal leg (0.0209 kg·m²).

Springs join them: the gear k_g, and the leg's own compliance between carrier and distal leg. The
stop is a compression-only spring at 62°.

The kick is a half-sine torque pulse on the shin. Its impulse comes from a two-body impact:
- the kicker's effective foot mass, 2 kg (range 1 to 4 kg);
- restitution 0.3;
- the strike 0.21 m below the axis;
- contact 8 to 10 ms.

The motor either brakes at its full peak (the controller resists with everything it has) or is off.

### Kick definitions

| Source | Speed, mass | Basis |
|---|---|---|
| Nudge with the foot | 2 m/s, 2 kg | a casual swing of a person's lower leg |
| Firm kick | 4 m/s, 2 kg | a deliberate kick at a robot |
| Hard kick | 7 m/s, 2 to 4 kg | a full kick (a soccer kick, 15 to 20 m/s, would break the printed shells before the motor matters) |
| Push with the sole | 1.5 m/s, 10 kg, 80 ms | body weight behind a slow shove |
| Fall onto the side | 28 J | m·g × (COM 0.294 m − about 0.15 m lying on the side) |
| Walking into an obstacle | about 2 rad/s | 0.5 m/s side-step over a 0.25 m lever. Negligible |

A kick on a stance leg behaves almost like a kick on a swing leg. The kick force exceeds the foot's
friction, so the foot slides and only the leg's inertia resists over the 10 ms contact. The friction
impulse (about 0.3 N·s) is small beside the kick (about 2.4 N·s).

### Results (`kick_results.json`)

| Case | RS02: what happens | RS02 gear torque | RS06 gear torque |
|---|---|---|---|
| Nudge, braking | leg moves 3°, stops itself | 32 N·m (1.9 × peak) | 56 to 63 (1.6 to 1.8 ×) |
| Firm kick, braking, from roll 0 | moves 14°, no stop contact | 43 to 46 (2.6 to 2.7 ×) | 92 to 99 (2.6 to 2.7 ×) |
| Firm kick, braking, from roll 40° | reaches 54°, no contact | same | same (48°) |
| Firm kick, **motor off**, from 40° | hits the stop at 20 rad/s; **stop force 9 kN** | 43 to 129 (2.5 to 7.6 ×) | 104 to 208 (2.9 to 5.8 ×) |
| Hard kick, braking, from 0 | reaches 47°, no contact | 72 to 75 (4.2 to 4.4 ×) | 151 to 175 (4.2 to 4.9 ×) |
| Hard kick, braking, from 40° | hits at 24 rad/s, stop 10 kN | 75 to 117 (4.4 to 6.9 ×) | hits at 13 rad/s, 6.4 kN, 151 to 175 |
| Push with the sole, braking | does not move | 3 (0.2 ×) | 4 (0.1 ×) |
| Fall onto the side | the two lower rolls absorb 37 J against 28 J, using 47° of the 62° | about the peak | absorb 78 J, using 22° |

Ranges are over k_g 1500 to 10000 N·m/rad.

How the gear sees a kick:
1. **During the kick**, the gear carries the motor's braking torque plus the torque that accelerates
   the rotor. The carrier is light, so about 83 % of what crosses into it from the leg goes to the
   RS02 rotor. A 10 ms pulse is close to the leg's own natural period, which adds dynamic overshoot.
   The result is 1.9 to 4.4 times the peak for the RS02, and about the same ratio for the RS06. It
   hardly depends on k_g. It does depend on the leg's compliance and the contact time.
2. **At the stop**, the gear stops the rotor alone. Its torque is about ω·√(J_r·k_g) minus the
   motor's braking torque. For an RS02 arriving at 6 rad/s this is 6 to 26 N·m while braking
   (0.3 to 1.5 × peak) and 15 to 40 N·m with the motor off. At 10 rad/s it is 14 to 52 N·m braking
   and 25 to 68 N·m off. This term depends strongly on k_g, which nobody has measured.

**Braking beats going limp.** A motor that fights at full peak keeps nudges and firm kicks off the
stop. A limp joint lets the leg hit the stop at 20 rad/s. That roughly doubles the gear torque and
puts about 9 kN on the stop, over ten times the stop's 735 N hand-calculation load.

### Does the actuator survive by backdriving?

Yes. The RS-series single-stage planetaries backdrive. A quasi-static force at mid-shin of about
80 N (RS02) or 170 N (RS06) turns the joint against the motor's peak, and slow pushes then just move
the leg. The impact cases are a different matter: the rotor inertia multiplies the load, and what
limits survival there is unknown. In order of what is known:
- **Output-flange screws (estimate):** the 6 × M4 clamp holds by friction to about 40 N·m (8.8,
  about 4 kN preload) or 65 N·m (12.9, about 6 kN), with μ 0.15 at r 12. A firm kick on an RS02
  (about 46 N·m) is at the slip point. An RS06 (about 99 N·m) would slip. Slipping shifts the roll
  zero; the screws do not fail in shear (several hundred N·m). Both motors have 3 × Ø4 dowel holes
  on the output face (maker drawings); the carrier does not use them.
- **Gear teeth: not published.** No impact, static-strength or fatigue rating exists for any
  RS motor. The only gear-side figure is the motor peak (17 / 36 N·m), which is a current limit.
- **Motor output bearing: not published.** Its share of leg moments is indeterminate, as described
  under the load path.
- **The stop itself:** the stop's design load (735 N = 34 N·m at r 46, i.e. twice the RS02 peak)
  predates the RS06 roll. The RS06 alone can push 36 N·m (780 N) into it statically. The frame B
  hand calculations (lug root 52 MPa at 735 N, margin 5) imply first yield near 3.7 kN. The chassis E bar has not been
  analysed. Impacts at 6 to 10 rad/s give 2.8 to 4.6 kN, so the stop needs its own check whichever
  motor is chosen.

## 3. Alternatives

- **All RS06 (recommended).**
  - Margins: normal duty passes. Trot and push-recovery peaks sit 1.9 times or more inside 36 N·m.
    The 30 cm four-foot landing has 36 % margin and the 15 cm two-foot landing 14 %. Trot RMS is
    6.3 against 11 N·m. The 30 cm drop onto two feet still needs a landing strategy.
  - Kicks: the same exposure as the RS02 relative to rating, but it brakes the leg twice as hard,
    so the leg reaches the stop less often and slower.
  - Mass: 20.6 kg, 0.77 kg heavier than the RS02-roll robot.
- **RS03 on the roll.**
  - Ratings: 880 g, 20 N·m rated, 60 N·m peak, output-side inertia 0.020 kg·m².
  - Mass: 259 g heavier per corner than the RS06, about 1 kg on the robot.
  - Fit: it does not fit. The chassis end-frame window is r 45.5 mm, and the RS03 is Ø98 with its
    bolt circle at Ø98. The end frames, roll housings and skin tunnels would all change.
  - Supply: four are needed and only three are spare, so it needs a reallocation.
  - Gain: the RS06 already has the margin, so the RS03 gains nothing.
- **Firmware protections that do not cap the actuators** (D42):
  1. *Brake, do not go limp.* On a kick or fall, keep the full peak available as damping opposing
     the roll velocity. The results above show limp is worse for both the gear and the stop.
  2. *Soft end zone.* From about 45° toward a stop, command velocity damping that saturates at
     peak. The leg then reaches the hard stop slower. This uses the whole actuator and limits nothing.
  3. *Compliant roll stiffness with high damping.* A low position gain stops the motor fighting
     slow pushes. The damping term still brakes fast motion at full torque.
  4. *Fall response.* On a detected fall, move the roll joints to mid-range: far from both stops,
     with the most travel left to absorb energy.
  5. *Inward foot forces* (friction squeeze), where the floor allows. This reduces stance roll
     torque. It helps the RS06 too and is the only route by which an RS02 roll could manage a trot.

## 4. Mechanical fit of an RS02 roll

It is a parameter switch. `params_rs02roll.json` sets `_motors.roll = RS02`. Only the roll housing
and retainer change. The chassis values (window r 45.5, barrel, stop bar, carrier lugs) are sized
for the RS06 and are common to both variants. The variant parts exist in `build/v_rs02roll/` and
were assembled on chassis D (`build/asm_lite_D_rs02roll`), not yet on chassis E. What changes:
- **Mass:** −193.5 g per corner (motor −216 g, housing +24.8 g, retainer −2.3 g); −0.77 kg robot.
- **Roll can:** r 39.25 against 44, and 5 mm shorter. The chassis E can tunnels (opening = RS06
  can radius + 1.1) are left about 6 mm loose; there is no clash.
- **Stator pattern:** 9 × M3 on r 36.5 instead of 8 × M3 on r 41 (housing only).
- **Output:** the same 6 × M4 on Ø24. The carrier is unchanged. The RS02 taps are 7 mm deep
  against 4.2, so the M4 × 30 journal screws engage 4 mm in both.
- **Connector sockets:** 45° and z 37.4 against 90° and z 42. The roll leads exit elsewhere, so
  the harness routes would need rechecking for that variant.

## Unknowns, and the cheapest checks that settle them

| Unknown | Effect | Check |
|---|---|---|
| Gear torsional stiffness k_g | stop-impact gear torque scales with √k_g | Clamp the output (lug on a stop). Command torque steps from 0 to the peak. Read the motor's shaft angle against the locked output. If one of the RS02's two encoders is on the output, the windup reads directly. About an hour, no risk to the motor |
| Gear and output-joint strength under impact | whether either motor survives a firm kick | **Pendulum test on one roll joint.** Bench corner: end-frame stub, roll housing, carrier with lugs, and the real leg (or a bar with the same 0.022 kg·m²). Swing a 2 kg striker onto the shin at 0.21 m: drop heights 0.2, 0.46, 0.82 and 1.27 m give 2, 3, 4 and 5 m/s. Run once with the motor braking at full peak (MIT-mode damping) and once with it off. After each step, log output speed and q-current at 1 kHz, measure lost motion at the foot under ±2 N·m, record no-load current at 5 rad/s, and check the roll zero for flange slip. Stop at the first change. Do it on an RS02 first (12 spare if Tinfox is all RS06), then repeat the passing levels on one RS06 to confirm the strength-to-peak ratio carries over |
| Leg compliance, kick contact time | kick-phase gear torque; stop force | The same rig, with an accelerometer on the striker |
| Roll continuous rating in the Tinfox mount | trot thermal margin | Trot on the robot (or the bench corner with a 6 N·m RMS profile) for 20 minutes, logging winding temperature |
| Stop bar strength, chassis E | stop survives impacts | Hand or FE check of the chassis E bar and the carrier lug at 36 N·m static, and at 3 to 5 kN impact |
| Real robot mass | ±5 % on every torque here | Weigh the robot, or replace the envelope blocks with real masses |

## Mass and inventory

| | All RS06 | RS02 roll |
|---|---|---|
| Robot mass (CAD, ±1 kg) | 20.6 kg | 19.8 kg |
| Tinfox motors | 12 RS06 | 4 RS02 + 8 RS06 |
| RS06 left of 16 to 17 | 4 to 5 | 8 to 9 |
| Agile biped's proposed 8 RS06 | short by 3 to 4 | covered |
| RS02 left of 14 (load biped uses 2) | 12 | 8 |
| RS03 spare | 3 | 3 |

With an all-RS06 Tinfox, the agile biped's proposal (4 RS03 + 8 RS06, unapproved) is short of
RS06. Its options are to buy 3 to 4 RS06, or to use the 3 spare RS03 and 12 spare RS02 on its
lighter joints. That is the owner's choice.

**Stale records.** These still describe Tinfox as 12 RS02:
- `electronics/ROBOTS.md`;
- the per-robot table in `electronics/ACTUATORS.md`, including the breakout-link current, which
  assumes twelve RS02;
- `export/mjcf/`, with ctrlrange ±17 and armature 0.0042 on all joints.

The CAD has been all RS06 since 2026-12-06. They are not changed here.

## Files and how to rerun

- `mass.py`: reads the built chassis E assembly and the RS02-roll housing with SolidCraft 0.55.0
  (`assembly.mass_properties`, `inspect.center_of_mass`) and writes `cad_inputs.json`. Takes about
  5 s. The defaults point at the shared builds in the main checkout (read only).
- `roll_torque.py`: the normal-duty cases. Writes `torque_table.md` and `torque_table.json`.
- `kick.py`: the kick, stop-impact and side-fall model (standard library; dt 1 µs, converged at
  0.2 µs). Writes `kick_results.json`.

Run them in that order: `python3 mass.py && python3 roll_torque.py && python3 kick.py`.
