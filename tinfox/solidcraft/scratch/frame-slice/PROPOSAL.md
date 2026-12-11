# Tinfox frame slicing and motor service

**Keep the spine and floor continuous. Use two ½-inch end walls, two identical bolt-on aluminum roll stops, and the existing two-bolt bearing cradle at each corner.** Put a small harness hatch next to each limb. A roll motor change then starts by removing that limb and finishes on the bench. The two battery packs lift off for electrical isolation. The dock, covers, boards, and structure stay assembled.

The new shape work is limited to block-level service details. The CAD uses the compact Chassis E layout with upright PDN2, front and rear motor breakout boards, and the sculpted outer panels. Chassis D is still the shared build default. Both appear in the cost table so the price of the split is visible apart from the change in body layout. [Default body](../../frames/D.json) · [Compact body](../../frames/E.json) · [Existing plate-wall study](../chassis_e/COST-VARIANTS.md)

![Assembled plate frame and four roll motor cradles](frame.png)

## What changes in the frame

| Part or function | Shared Chassis D | Compact Chassis E |
|---|---|---|
| Longitudinal structure | One 2.5 mm folded 5052-H32 hat and one folded closure form the spine. A 3.175 mm folded 5052-H32 bridge transfers the rear pack loads. | A 6.35 mm aluminum spine plate ties the front wall to the bent upper deck. A continuous 3.175 mm floor with service and fan openings ties the lower ends together. |
| End frames | Two identical CNC 6061 parts. Each has two motor windows, hip mounting seats and an integral mechanical roll stop. The same part turns 180° at the rear. | Two CNC 6061 designs, both with integral roll stops. The front has a taller spine and head mount. The rear supports the deck below the batteries. |
| Equipment and covers | Pack receiver and capture gates, board rack, pan, crown, access door, bay shell and lid, optics carrier and reused fascia. | Printed side and belly skin, front and rear tunnel liners, service lid, dock, nose and head. Two removable packs, flush T-tracks, M3 board standoffs and the fan openings remain in their E positions. |
| Limb motors | An RS06 at each of the three joints is the current default. Only the roll cradle bolts to the end frame. | The same roll interface and bearings. The carrier cup holds the hip-pitch motor and the thigh and stator ring hold the knee motor. |

The frame already supports the RS02 roll-only variant. The RS02 has nine M3 stator holes on a Ø73 mm circle and the RS06 has eight on Ø82 mm. The roll housing seats the stator and the retainer clamps its two bearings. Both motor versions present the same two ears and sleeves to the frame. The pitch motor has its own M3 pattern in the carrier cup and drives the inner thigh. The knee motor is held by the thigh and its ring and drives the pushrod through a crank. Changing those motor models can change the carrier or the thigh and crank stack. [Motor library](../../motors.json) · [Mounting dimensions](../../INTERFACES.md) · [Roll-only RS02 build](../../params_rs02roll.json)

### How a swap works today

1. Support and power down the robot. Disconnect the affected limb leads. D has plug access through its recesses and glands in a specified service pose. E has a checked mechanical pull path, but the package model leaves breakout terminations open and does not prove an all-covers-on wiring disconnect.
2. Back out the two sleeved M4 screws at that corner along the roll axis. Free the sleeves from their 1.15 mm seats and take the limb sideways. With E, the geometric path uses a 1.5 mm shift toward the end first. D has a different body clearance and its removal study includes a downward component.
3. At the bench, undo the six M4 × 30 screws between the carrier journal and roll output. Support the bearing stack. Undo the eight M3 × 35 retainer screws on an RS06, or the nine on an RS02. Remove the motor toward the rear of its cradle. For a different motor model, fit its housing and retainer as a set.
4. For a pitch motor, undo the six M4 output screws to separate the thigh, then the eight M3 × 10 stator screws on the RS06 cup flange. For a knee motor, release the pushrod connection and the six M4 × 10 output crank screws. The RS06 motor then comes free after four M3 × 40 thigh screws and two M3 × 10 ring screws. Both are limb-side bench operations.

The previous D body budget was $406 with new end frames and $190 with reworked donor frames. That budget includes the printed body and hardware. The comparison below prices the structural package using the same method for each design. [D fabrication list](../../releases/quote-chassisD/README.md) · [D service and cost basis](../topD/CHASSIS-D.md) · [E removal and tool checks](../chassis_e/NOTES.md)

## The proposed cuts

![Exploded frame with the flat end walls, stops, deck, spine, floor and one cradle](exploded.png)

| Fabricated piece | Qty per robot | Stock and operations |
|---|---:|---|
| Front and rear end walls | 1 each | 6061-T6/T651, ½-inch plate, two designs with the same hip features. Three straight tool directions per wall. Mill profile, lead gates, sleeve seats and face holes from the end. Drill and tap the deck or spine lap from above and the floor lap from below. |
| Roll stop | 2 identical | 6061-T6/T651, nominal 1¼-inch block. Use the front and back for the profile, M4 seats and wall seat. Mill the fin cheeks from the two sides. The front part turns 180° at the rear. Two M4 × 30 screws per stop. |
| Floor and upper deck | 1 each | ⅛-inch 6061 sheet per the E model. Cut the outlines and holes flat. The deck needs two brake bends and both parts need normal-axis post-operations. Keep the 3.2 mm bend callout as a CAD value until the fabricator confirms tooling and temper. |
| Spine plate | 1 | ¼-inch 6061 plate. Cut the profile and holes flat, tap from above, then ream the locating holes through the matched wall and deck tongue. |
| Local hatch | 4 identical caps | Printed ASA for splash and abrasion protection. One open 60 × 30 mm service opening per corner, with a split elastomer cable gland, plug retention and two standard M3 screws. The concept model contains the opening, cap and plug envelopes. |
| Roll cradle | 4 installed | Existing motor-specific 6061 housing and retainer, one of each per limb. Allow a 116 × 100 × 32 mm blank for the housing, milled from both ends with axial boring for the bearing seat. The retainer is turned from nominal Ø4-inch × ½-inch stock, then spot-faced and drilled axially. The cradle also carries its existing metal ring spacers and clamp washer. |

The structural package has seven pieces instead of E's five. Four more M4 screws attach the stops. The main plate joints keep their four screws and two locating dowels apiece. At each lap, a plate overlaps the top or bottom edge of the wall, so the dowels can take shear across a broad face. Front and rear use the same wall machining strategy. A single wall shape adds a spacer at the front or puts the front spine post in the rear pack space. Keep the tension and compression path through the spine, deck and floor, with no splices between the end walls. The printed covers carry equipment and close the air path.

### Load path and limits

In a 17 kg stance, four equally loaded feet carry about 42 N each. A diagonal pair carries about 83 N each at the same weight. The E wall check uses a more severe 500 N vertical and 300 N side load per foot. Loads pass from the shin and knee bearings into the thigh, through the pitch carrier and the two 6810 roll bearings, then from the roll housing ears into the end wall, spine and floor. The crank and pushrod drive the shin, with the knee stator reacting torque into the thigh. RS02 is rated 6 N·m and 17 N·m peak. RS06 is rated 11 N·m and 36 N·m peak at each joint.

The flat pad sets the roll cradle's axial position. Two Ø8 sleeves at body |Y| = 15 mm and Z = ±25 mm locate it in Ø8.06 mm seats and transfer shear in bearing. The two ISO 4762 M4 socket-head screws clamp it. The 50 mm separation gives a force couple of about 720 N at the 36 N·m motor torque alone. In the existing 500 N foot-load check, the 76 mm fore-aft lever gives 38 N·m and about 760 N of bolt-couple load in a different direction. The roll shaft keeps its Ø50 journal, two Ø65 outer-ring seats and 14 mm bearing centre spacing.

The end wall is the flexible part of E. At 33.8 N·m diagonal support torque, the existing beam and wall model predicts **2.06°** of body twist with the plate walls and **1.98°** with the thick integral stops. Its approximately 2° target depends on roll-control gains. The flat wall remains a borderline stiffness choice. Retain the wide wall between the motor windows and the dowelled edge laps. Bending a thin deck or floor flange onto the face makes the flange take the joint moment in bending. The previous calculation reached 110–400 MPa in that flange. [Load and wall model](../chassis_e/cost/torsion.py) · [Lap and wall checks](../chassis_e/cost/checks.py)

The separate mechanical stops take loads that bypass motor torque control. An RS06 at peak applies about 0.76 kN at a 47.2 mm stop radius. Twice that is 1.53 kN, above the 0.59–0.74 kN scenarios used for the existing printed-stop estimate. The same static web calculation gives about 26 MPa at 1.53 kN, which supports using aluminum for the stop. A separate unpowered impact study predicted about 9 kN in one hard-stop strike. The earlier flat stop plate for Frame A also had inadequate slip margin at its supported joint. Check the proposed stop, wall threads and carrier fingers as a joint under impact and repeated loads. [Previous stop load model](../roll_actuator/REPORT.md) · [Printed stop assessment](../chassis_e/COST-VARIANTS.md) · [Flat stop plate trial](../delegate/stop/report.md)

## Swapping one limb motor

![Front-right limb moved sideways with the packs, boards and shell in place](service.png)

1. Support the robot, shut down and slide both packs out to isolate power. Leave the pack sleds, boards and skin attached. Remove the affected corner's hatch with a 2.5 mm hex key.
2. Draw the three power pairs and one CAN pair outward on their pigtail slack, then separate them outside the hatch. The pair of signal wires runs to the logic board and through that limb's motor chain. The board-side XT30(2+2) outlets keep their original three separate fused power circuits. The current breakout's two signal positions are unconnected, so CAN bypasses the breakout PCB. Release the local split gland and park the body-side leads. [Breakout wiring and fuse ratings](../../../../electronics/pdn/breakout6/placement_notes.md)
3. With a straight 3 mm hex driver, remove both leg M4 screws from the end of the robot. Support the limb, move it 1.5 mm off the locating seats toward that end and slide it straight sideways. The motor and bearing cradle leave with the limb. The mechanical stop stays on the chassis.
4. On the bench, release the journal and stator screws as above. Replace the motor and use its matching cradle if its pattern differs. Refit the locating sleeves and screws, reconnect the marked leads, verify the installed fuse, and check joint zero and direction before returning it to load.

![One roll motor withdrawing axially from its cradle on the bench](motor.png)

The new connector pocket uses the thin space just inside the flank. It stores the three power pairs side by side, with the small CAN pair beside them. Draw each mated pair outward before pulling the halves apart. The existing louvers sit above the opening. An open-edge gland at the hatch lets the wires lift out sideways. Carry the moving leads along the limb and use the upper tunnel relief where a roll lead crosses the can. The routing check must prove that the leads lift out through open edges with their connectors attached. Terminal backs, slack loops, clip retention, strain relief, gland seals and live current rise remain stage-two checks. The mock-up uses the 12 AWG XT60U body size as a gauge. Qualify the real connector pair for the RS06 design case of 36.4 A peak for 4–5 seconds and the installed temperature before adopting it. [Pocket close-up](pocket.png) · [Connector drawing](https://static.chipdip.ru/lib/802/DOC059802191.pdf#page=1) · [US catalogue](https://www.tme.com/us/en-us/details/xt60u-f/dc-power-connectors/amass/) · [Motor current basis](../../../../electronics/ACTUATORS.md#current-at-one-motor-port-2026-12-06)

**Swap envelope.** The E body sets a 45.5 mm roll window radius with a nominal 1.5 mm assembly allowance. The wider RS06 rib has about 1.34 mm at the window. The RS06 motor is 50.5 mm deep and its back leaves roughly 1.6 mm to the tunnel end. With a 1 mm running gap at the same output plane, nominal depth is limited to about 51.1 mm. Both current motors fit with their own cradles and retain the same roll output plane. A larger motor can use the same attachment if its motor, pilot, leads and torque fit the envelope. Beyond it, change the local liner and, if necessary, the replaceable end wall. A roll-only RS02 swap leaves the RS06 pitch and knee parts in place. A pitch or knee model change still needs its own limb-side fit and motion check.

Changing between RS02 and RS06 also changes the breakout6 fuse from 20 A to 40 A or back. The stage-one hatch checks cover the harness disconnect. A direct puller path to the fuse with the main covers fitted depends on the final PCB placement. Until that path is confirmed, use the lower service access for a fuse-class change.

## Cost for one to five robots

USD, rounded planning estimates. Each cell shows the order total and the cost per robot. The structure includes the walls, stops, load-carrying sheets and spine, plus their basic hardware. It excludes ordinary skin panels, motors, bearings, existing cradles, electronics, freight and in-house assembly labor. The last row adds the new service hardware so its effect on savings is visible.

| Package | 1 set | 2 sets | 5 sets |
|---|---:|---:|---:|
| Current shared D structure | $308 / $308 | $573 / $286 | $1,366 / $273 |
| Current sculpted E structure | $230 / $230 | $403 / $202 | $923 / $185 |
| Plate walls and aluminum stops | $233 / $233 | $402 / $201 | $909 / $182 |
| **Plate structure with four local disconnects** | **$288 / $288** | **$512 / $256** | **$1,184 / $237** |

**How the estimate was made.** For each wall, SolidCraft supplied the net solid volume. Stock is the smallest practical rectangular blank with edge and thickness allowance. Removing a protruding stop cuts the amount of stock the shop has to buy and clear. Blank and removed volume per piece are below.

| Wall | Blank, mm | Blank / removed, cm³ | Setups |
|---|---:|---:|---:|
| D, one design | 202 × 103 × 50.8 | 1,057 / 948 | 4 |
| E, front and rear | 116 × 92 × 50.8 and 104 × 92 × 50.8 | 542 / 451 and 486 / 401 | 4 each for the estimate |
| Proposed front and rear | 116 × 80 × 12.7 and 104 × 80 × 12.7 | 118 / 45 and 106 / 39 | 3 each |
| Separate roll stop | 66 × 48 × 31.75 | 101 / 73 | 4 tool directions. Prior pair price used below. |

The estimate adds a one-time $5 per design plus $2.10 per setup. Then add $0.036/cm³ for stock and $65/hour for machining. Cycle time assumes 25 cm³/min effective roughing, two minutes of handling per setup, and 12 minutes of finish passes and holes on each thick wall or five minutes on each plate wall. These are planning inputs. The change in cut directions and the one-time charges are based on how machinists price programming, setups and production. [CNC cost and shop-rate guide](https://www.dfma.com/resources/machining-cost-estimator.asp) · [CNC design and setup guide](https://www.xometry.com/resources/machining/cnc-machining-cost-reduction/) · [6061 plate prices](https://www.materialpricebook.com/prices/aluminum/6061-t651/plate)

The project's prior JLCCNC data anchor the estimate. Two plate walls were $56.20 at one set. The aluminum stop pair was $85.84, with $11.33 engineering on the single-piece quote. The rear integral-stop E wall was $72.15 and the front needed manual review. For quantities above one set, the estimate amortizes the stop engineering charge once and allows $74.51 per set for the two stops. The sheet package carries $30 per batch for cut programs, plus $44 per E set for cutting, bends and taps. D carries $36 for sheet work and $15 for joining. Structural hardware is $12 per baseline or $15 with separate stops. The local disconnects are a $55/set allowance for twelve power pairs, four CAN pairs, four printed caps, clamps and seals, and wire and sleeves. The existing CNC RS06 housings and retainers were about $356 for four cradles in the prior quote. They are common to the comparison. [Existing E and stop price records](../chassis_e/COST-VARIANTS.md#jlccnc-instant-quotes-2026-12-09) · [Cradle price records](../legs_cnc/REPORT.md) · [JLCCNC pricing method](https://jlccnc.com/blog/instant-cnc-quotation)

Expect order totals to vary by roughly ±30% before drawings and fits are quoted. Confidence is medium in the direction of savings against new D frames and low in a meaningful price difference against current E. A machined roll-stop pair absorbs nearly all of the E wall saving. The hatch makes service local, at a real cost in parts and wiring operations.

## Owner decisions and validation

- **Recommended** — Proceed with plate walls, aluminum stops and local disconnect pockets. Prove one corner's harness, stop and repeat mounting before releasing the chassis. Prefer a straight axial tool and a standard screw over a special head or a trapped fitting.
- **Fewer connectors and lower cost** — Use the same plate structure with continuous harnesses and access through E's removable belly. Save about $55 per set and eliminate twelve extra mated power pairs. Servicing a limb then requires handling the shared belly and its fan.
- **Stiffer body** — Retain a ¾-inch web between the motor windows while machining the laps to the same section as the ½-inch walls. The earlier calculation gives about 1.5° at the same torsion load. This adds a back-face setup. Use it if the measured twist or target roll-control gains call for it. [Thicker-wall estimate](../chassis_e/COST-VARIANTS.md)

The E model keeps the outer roof, T-tracks, head, packs, upright PDN2, breakout envelopes and fan openings in place. The legacy layout study found that its low end-frame breakout carrier intersected the inward-rolled thigh. E uses the inboard end bays instead. The latest breakout6 PCB is 96.05 × 67.1 mm. Verify the end bays with that PCB revision, the PDN2 top-link clearance and the final harness routing before detail release. [Legacy layout study](../delegate/layout2/report.md) · [E packaging limits](../chassis_e/NOTES.md#open-items-and-limits) · [Current breakout6 dimensions](../../../../electronics/pdn/breakout6/placement_notes.md)

SolidCraft 0.55.0 checked the proposal using the local builds from revision `b592b43`. The pull envelopes for all sixteen connector pairs and the straight driver and screw-head paths at all eight hip bolts cleared their modeled obstacles. After the front-right limb moved 1.5 mm off the locating seats, it cleared the pocket solids and tunnel through 100 mm of sideways travel sampled every 10 mm. The smallest sampled gap was 1.11 mm at the roll motor and tunnel. The checks use rigid geometry. Production tolerances, hard-stop impacts, flexible leads, gasket seals and airflow remain unverified. [Clearance results](clearance.json)

Run `python3 scratch/frame-slice/model.py` and `python3 scratch/frame-slice/check.py` from `tinfox/solidcraft` to regenerate the scenes and checks from the local part builds.
