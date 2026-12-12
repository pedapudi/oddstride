# Upper actuator harness and plug access

The upper route remains a private candidate. The moving roll anchors lie at 90° standing, 28° at −62° tuck and 152° at +62° tuck. The pitch jackets fit inside the three guarded projections. The complete harness still protrudes, and some moving runs intersect hardware. Promotion and shared-assembly qualification remain pending.

The rear feed turns one bend radius before the end of its pack. Both feed jackets now clear the pack. The printed crown and service door have edge-open cable slots. The printed belly pan has two 9.78 mm tool slots, 16.09 and 16.46 mm long. The formed hat and closure retain the section used for the 0.261° spine result at 33.8 N·m. [Pan dimensions](../../../build/chassis_d_upper_release/service-pan-dimensions.json)

A 3.2 mm flange on each thigh guards the pitch bow. Two service openings in the common flange profile follow the swept knee cable. The stock thigh section is intact. An independent check of the full flange envelope found zero intersections or gaps below 2 mm to other body and leg solids across 701 configurations. [Guard against installed solids](../../../build/chassis_d_upper_release/guard-hardware.json)

#### Cable height, guard coverage and cut lengths

All dimensions are in millimeters. Negative projection means the jacket stays inside all three whole-robot projections. Positive means it crosses an outline. The projection test can detect protrusion but cannot prove a branch cannot enter a recess. Each power entry is the longer conductor from its own outlet and includes the modeled 26.70 mm terminal allowance. D86 allows 550 mm for every motor.

| Corner | Lowest jacket Z | Above floor | Roll angles (°) | Pitch projection | Whole-harness projection | Roll lead | Hip lead | Knee lead |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FL | -64.81 | 4.25 | 28–152 | -3.82 | +1.56 | 147.25 | 401.42 | 527.74 |
| FR | -64.81 | 4.25 | 28–152 | -3.82 | +2.92 | 152.33 | 417.73 | 543.29 |
| RL | -56.30 | 12.76 | 28–152 | -4.06 | +11.14 | 159.21 | 426.16 | 547.68 |
| RR | -57.89 | 11.17 | 28–152 | -4.07 | +11.14 | 159.34 | 425.52 | 546.87 |

The moving ends follow their carrier and thigh datums within 0.001 mm. Every modeled section meets its bend limit. The knee power pair arrives at each upper hip distributor pointing inboard and leaves pointing outboard. That 180° change at the clip has no finite-radius centerline. The cut lengths above therefore describe the modeled sections only. A separate pitch guide removed the reversal but put the longest rear knee lead at 558.52 mm and obstructed two front knee withdrawals. [Floor, angles and silhouettes](../../../build/chassis_d_upper_release/outline.json) · [Separate-guide comparison](../../../scratch/topD/port_harness/upper13_outboard_nominal.json)

#### Clearance across standing, tucks and working poses

Counts are unique failing pairs within each column. The union counts each pair once across all 701 configurations. Minima are jacket or housing surface gaps in millimeters. The checker clips penetrations at zero, shown as overlap. Only the shared portion inside a clip is excluded. [Standing and tucks](../../../scratch/topD/port_harness/upper13_signed_nominal.json) · [Sweep 0–348](../../../scratch/topD/port_harness/upper13_signed_0_349.json) · [Sweep 349–697](../../../scratch/topD/port_harness/upper13_signed_349_698.json)

| Pair class | Limit | Stand | −62° | +62° | 698 sweep | Union | Minimum | Worst pair (pose) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Run and co-moving hardware | 0 | 0 | 0 | 0 | 0 | 0 | 0.291 | FLComb2ToRollFixed / VendorMotorFLRoll (Stand0) |
| Run and moving hardware | 2 | 0 | 4 | 13 | 40 | 45 | Overlap | FLHipFanoutToPitchMoving / RollRetainer (474) |
| Co-moving runs outside their common clip | 0 | 0 | 0 | 0 | 0 | 0 | 1.008 | FLComb2ToRollFixed / FLComb2ToRollFanout (Stand0) |
| Other co-moving runs | 0 | 0 | 0 | 0 | 0 | 0 | 0.833 | FLComb2ToRollFixed / FLRollFanoutToRollCAN (Stand0) |
| Runs moving relative to each other | 2 | 0 | 2 | 3 | 4 | 7 | Overlap | FLRollMovingToHipFanout / FLHipFanoutToPitchMoving (475) |
| Seated motor plugs | 0 | 0 | — | — | — | 0 | 1.630 | MateRLHip1 / Carrier (3) (Stand0) |
| Motor plug withdrawal | 0.80 | 0 | — | — | — | 0 | 1.532 | MateRLHip2 / RLLowerHipToHipFanout (Stand0) |

The left front riser now leaves the comb outboard of the fixed roll branch. The right rises beside the PCB until it clears the fixed power link. The crown and door open toward the free edge at these tracks. In the tucks the front pitch bows approach the sensor fascia, the front roll bows approach the head cradle and the two rear roll reserves meet. At peak pitch, the knee clip and the roll bearing or retainer compete for the same volume.

At the seated knee exit itself the jacket reaches the carrier and roll retainer at all four corners. The rear-left jacket extends 1.13 mm into the retainer envelope. Moving the clip alone cannot clear this point. A second model with a side exit at the supplier’s 12.70 mm housing depth and a separate knee guide clears the 180° junction, but its thigh and purchased knee motor occupy that lane. Its longest modeled lead is 588.29 mm. [Seated exit witnesses](../../../build/chassis_d_upper_release/seated-knee-exit-sweep.json) · [Shorter exit and separate branch](../../../scratch/topD/port_harness/upper13_flush_split_nominal.json)

#### Service access at the 36 occupied plugs

Standing uses 0° roll, 30° hip pitch and −60° knee, with the feet on a support plane. The folded service pose uses 0°, 60° and −110° on an open fixture. The XT30 housing travels 12.70 mm and the logic plug 6 mm. The finger model reserves a 20 mm pinch and 25 mm grip depth. The hand envelope measures 60 × 24 × 75 mm. Tool passes include the jaws or shoulder, shaft and hand through their approach and draw.

Class A and B here describe access geometry in at least one pose. A uses all covers installed. B removes one cover. Of 36 plugs, 24 have A geometry, 0 have B geometry and 12 remain open. The four knee and four logic leads have constant-length cable models through withdrawal. Other entries require enough cable to reach the withdrawn housing and still need the elastic draw and retention force verified. The below-body approaches require a fixture with access from underneath.

| Plug | Access class | Standing | Folded service | Limiting feature or service action |
| --- | --- | --- | --- | --- |
| FL roll 1 (power/CAN) | A | Jaws, left | Jaws, below | Clear from the indicated side. |
| FL roll 2 (CAN) | A | Jaws, left | Jaws, left | Clear from the indicated side. |
| FL hip 1 (CAN) | A | Blocked below | Shoulder tool, below | The lower CAN takeoff crosses the ordinary jaw path. |
| FL hip 2 (power/CAN) | A | Jaws, front | Jaws, front | Clear from the indicated side. |
| FL knee 1 (power/CAN) | A | Fingers, above | Fingers, above/front | Closed clip. The reserve pays out through the full stroke. |
| FR roll 1 (CAN) | A | Jaws, above | Jaws, above | Clear from the indicated side. |
| FR roll 2 (power/CAN) | A | Blocked below | Shoulder tool, below | The CAN lead crosses ordinary jaws. A straight M2 draw screw engages the split cap from below. |
| FR hip 1 (CAN) | A | Blocked below | Jaws, below | Clear from the indicated side. |
| FR hip 2 (power/CAN) | A | Shoulder tool, front | Shoulder tool, front | The carrier blocks parallel jaws. The shoulder is on the opposite face from the leads. |
| FR knee 1 (power/CAN) | A | Fingers, above | Fingers, above/front | Closed clip. The reserve pays out through the full stroke. |
| RL roll 1 (power/CAN) | A | Jaws, left/below | Jaws, left/below | Clear from the indicated side. |
| RL roll 2 (CAN) | A | Blocked below/right | Shoulder tool, below/left | The hat and closure block an axial grip. The offset tool enters through the pan slot. |
| RL hip 1 (CAN) | A | Jaws, front (pan off) | Jaws, below | Clear from the indicated side. |
| RL hip 2 (power/CAN) | A | Jaws, above | Jaws, above | Clear from the indicated side. |
| RL knee 1 (power/CAN) | A | Fingers, above | Blocked rear/above | Closed clip. The reserve pays out through the full stroke. The folded puller touches the wire. |
| RR roll 1 (power/CAN) | A | Jaws, right/below | Jaws, right/below | Clear from the indicated side. |
| RR roll 2 (CAN) | A | Blocked below/left | Shoulder tool, below/right | The hat and closure block an axial grip. The offset tool enters through the pan slot. |
| RR hip 1 (CAN) | A | Blocked front | Shoulder tool, below | The lower CAN takeoff crosses the ordinary jaw path. |
| RR hip 2 (power/CAN) | A | Jaws, above | Jaws, above | Clear from the indicated side. |
| RR knee 1 (power/CAN) | A | Fingers, above | Blocked rear/above | Closed clip. The reserve pays out through the full stroke. The folded puller touches the wire. |
| FL breakout roll | Open | Blocked left | Blocked left | 0.35 mm to PCB. Closed clip is 1.72 mm short. Side skin also obstructs the grip. |
| FL breakout hip | Open | Blocked left | Blocked left | 0.35 mm to PCB. Closed clip is 8.60 mm short. |
| FL breakout knee | Open | Blocked left | Blocked left | 0.35 mm to PCB. Closed clip is 6.14 mm short. |
| FR breakout roll | Open | Blocked right | Blocked right | 0.35 mm to PCB. Closed clip is 1.72 mm short. Side skin also obstructs the grip. |
| FR breakout hip | Open | Blocked right | Blocked right | 0.35 mm to PCB. Closed clip is 8.60 mm short. |
| FR breakout knee | Open | Blocked right | Blocked right | 0.35 mm to PCB. Closed clip is 6.08 mm short. |
| RL breakout roll | Open | Blocked left | Blocked left | 0.35 mm to PCB. Side skin also obstructs the grip. |
| RL breakout hip | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| RL breakout knee | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| RR breakout roll | Open | Blocked right | Blocked right | 0.35 mm to PCB. Side skin also obstructs the grip. |
| RR breakout hip | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| RR breakout knee | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| Logic CAN 1 (FL) | A | Latch tool, left | Latch tool, left | Straight jaws clear the side-door opening. |
| Logic CAN 2 (FR) | A | Latch tool, left/rear | Latch tool, left/rear | Oblique jaws pass behind CAN 1 through the side-door slot. |
| Logic CAN 3 (RL) | A | Latch tool, right/rear | Latch tool, right/rear | Oblique jaws pass behind CAN 4. The return rises within the board slot. |
| Logic CAN 4 (RR) | A | Latch tool, right | Latch tool, right | Straight jaws pass through the crown. The cable fold shortens between the bay wall and the adjacent lead. |

Each closed knee clip retains a constant-length U during the 12.70 mm draw. All four reserves have at least 13.55 mm bend radius at the 27 measured stations in each pose. The dedicated rear puller approaches the shoulder with a 3 mm pilot and an 8 mm shaft, clear of the folded torsion box. [Standing grips and cable motion](../../../build/chassis_d_upper_release/access-Stand0.json) · [Folded grips and cable motion](../../../build/chassis_d_upper_release/access-Service.json) · [Cable reach](../../../build/chassis_d_upper_release/terminal-reach.json)

Logic CAN 2 enters through a 15.13 × 10.66 mm door slot. The crown openings are 13.65 × 10.66 mm for CAN 3 and 9.81 × 11.66 mm for CAN 4. The straight and angled tools pass with open jaws, press the latch, then lift the plug 6 mm with all neighbors seated. Each measured half-millimeter station preserves the cut length and at least a 13.00 mm bend radius. [Eight logic strokes](../../../build/chassis_d_upper_release/oblique-latches.json) · [Tool windows](../../../build/chassis_d_upper_release/logic-window-dimensions.json)

The model of each captive backshell sweeps its full stroke. The minimum is 1.017 mm from the front-right roll socket to its CAN branch. Allowing 0.09 mm for the mesh leaves 0.927 mm against the 0.80 mm requirement.

The front-right roll draw screw engages a 4 mm across-flats, 1.6 mm thick M2 nut. Its split pocket holds a 1.2 mm retaining wall between the nut and the pulling tool. Verify insulation from the solder cups and retention under the measured extraction load on the bench. [Nut dimensions](https://www.hardwarespecialty.com/Product/900882)

The installed backshell shoulders clear their cables and surrounding hardware in the supplemental 701-pose sweep. [Installed shoulder sweep](../../../build/chassis_d_upper_release/backshell-sweep.json)

The common board has six outlets and is fitted twice. Its edge extends 0.50 mm past each header. The supplier’s female nose mesh extends 2.25 mm below the pin axis at the mating face. The corresponding right-angle header places that axis 2.60 mm above the board. During withdrawal the nose crosses the lip at 0.35 mm nominal, 0.45 mm short of the 0.80 mm stack. A change to the board edge or to the mating interface is required to certify the specified clearance. [Measured geometry and PCB revision](../../../build/chassis_d_upper_release/board-withdrawal.json) · [Female supplier model](https://easyeda.com/component/cdbdb6555a78431a86829ba2b1155e1c) · [Female drawing](../../../build/chassis_d_withdrawal/connector-spec.pdf)

Bench work remains for keeper retention, shoulder pull load, latch force with all neighbors installed, actual cable stiffness at the pitch fold, and a snag probe around the clips. The revised crown, service door, pan and each guarded thigh have one connected manufactured solid. The crown’s critical 60 mm strip has section modulus 27.51 mm³ and stress 21.81 MPa under the 40 N handling load against a 27 MPa through-layer allowable. The new clip roots still need a load check. [Crown section check](../../../build/chassis_d_upper_release/crown-section-check.json) · [Harness cutaway](../../../renders/chassisD_harness.png) · [Plug service cutaway](../../../renders/chassisD_plug_access.png)
