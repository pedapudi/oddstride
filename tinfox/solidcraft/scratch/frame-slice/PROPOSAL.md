# Tinfox frame slicing and motor service

**Keep the spine and floor continuous. Use two plate end walls, two identical bolt-on aluminum roll stops, and the existing two-bolt bearing cradle at each corner.** Put a small harness hatch next to each limb. A roll motor change then starts by removing that limb and finishes on the bench. The two battery packs lift off for electrical isolation. The dock, covers, boards, and structure stay assembled.

The frame echoes the covers' broad shoulders and restrained curves. A muted blue identifies the mechanical stops. The harness hatch remains a packaging mock-up. The CAD uses the compact Chassis E layout with upright PDN2, front and rear motor breakout boards, and the sculpted outer panels. Chassis D is still the shared build default. Both appear in the cost table so the price of the split is visible apart from the change in body layout. [Default body](../../frames/D.json) · [Compact body](../../frames/E.json) · [Existing plate-wall study](../chassis_e/COST-VARIANTS.md)

![Assembled plate frame and four roll motor cradles](frame.png)

## RS04 as a probe of the roll interface

**The current roll interface accepts RS02 and RS06 cradles. An RS04 cannot use it by changing the housing and retainer alone.** Its cradle could reproduce the two ears and the flat mating face, but the case would collide with the wall and tunnel. Cutting the required opening at the existing roll axis would remove the sleeve seats. The stop joint and sleeve seats also fall short at twice the RS04 peak. This study covers roll only. Pitch, knee, electrical and pack sizing are outside scope.

RobStride's October 2026 STEP measures Ø120 mm at the case and Ø94 mm at the rear cap. The output seating face is 52.7 mm ahead of the cap, with three Ø6 locating pins projecting another 3 mm. The case has ten M4 holes on Ø106. The output has nine M5 holes on Ø36 and the three dowels are on Ø35.86. The manual gives 120 N·m peak torque. The sizing checks below use **240 N·m**. The new motor-library entry records the source dimensions and is available as a study entry. The existing M3 stator and six-M4 output recipes reject it as a build selection. [RobStride 261023 manual, printed pp. 6–7](https://github.com/RobStride/Product_Information/blob/9dcbce6d/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS04/RS04%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf) · [RobStride 2026-10-30 STEP, assembly SW0002](https://github.com/RobStride/Product_Information/blob/9dcbce6d/Product%20Literature/CAN2.0/RS04/RS04-20261030.stp) · [Motor library](../../motors.json)

| Fixed feature | What limits the swap |
|---|---|
| Window and locating seats | The slot is Ø91 mm at the roll axis. The Ø120 mm case exceeds it by 29 mm on diameter. A Ø123 mm cut keeps the current nominal 1.5 mm radial assembly allowance. The existing sleeve centres are only 58.60 mm from the motor axis, inside the proposed R61.5 window. The centre web narrows from 45 mm to 13 mm at unchanged roll axes. |
| Tunnel and sideways withdrawal | At the same output plane the cap projects 0.6 mm into the tunnel end, or 1.6 mm beyond the depth budget including the 1 mm gap. The stepped case gauge also overlaps the end wall, tunnel, lid, nose and logic envelope. After the 1.5 mm axial sleeve release, it still overlaps the wall and tunnel, so the original lateral pull cannot start. The check omits the lead bundle, which also needs space. |
| Two M4 screws and Ø8 sleeves | A 240 N·m couple across 50 mm applies 4.8 kN per ear. The 1.15 mm sleeve seats see 522 MPa projected bearing pressure, or about 440 MPa even with 37.5 N·m from clamp friction. Both exceed the wall's nominal 276 MPa yield as a screening comparison. If the M4 threads took the full shear after slip, the 8.78 mm² section would see about 547 MPa before combined loads. Keep shear on positively located sleeves, with a deeper seat and a longer couple arm. |
| Roll stop | Torque at the existing 47.2 mm contact radius puts 5.08 kN into the stop. Scaling the earlier fin screen gives about 86 MPa in the aluminum. Even assuming 3.75 kN preload per screw and 0.20 friction, the two screws provide only about 1.5 kN of friction against direct slip. Once it slips, the direct load and twisting moment put about 3.55 kN resultant shear into the more heavily loaded screw before accounting for its prying load. The fin survives this simple stress screen. The current joint cannot be credited with carrying double peak without slip and would require a positive shear key and a new impact check. |
| End wall | With the original profile and a 240 N·m in-plane roll couple, a strip supported at the deck and floor laps gives about 13 MPa nominal bending stress at the front and 10 MPa at the rear. This excludes peaks at the seats, fastener holes and lap details. The local pressure already fails the screening comparison. Those stress figures cannot be carried over to the 13 mm web after cutting larger windows. |

[SolidCraft roll-clearance and load calculations](rs04-clearance.json) · [Existing wall and stop calculations](../chassis_e/cost/checks.py)

**Smallest route to an RS04-sized interface.** Leave the spine attachment and roll axes where they are for the first packaging study. Replace the end wall and local tunnel with parts sized for Ø123 mm and the greater axial depth. Move the seats clear of the cut. At the present axes, body |Y| = 8 mm and Z = ±38 mm are a starting position for Ø10 steel sleeves with 4 mm seat depth. That leaves about 4.5 mm of wall toward the window and 4.3 mm toward the floor line. The 76 mm couple arm puts about 79 MPa into the deeper seat and gives about 87 MPa average shear in its two potential tear-out planes. Those screens only size the seat. The clamp screws, new driver approach, reinforced centre web, body and logic clearance, and keyed stop still need validation. If the web cannot be reinforced within the body package, moving each axis 16 mm outward recovers the original web width at the larger window.

**Keep the existing interface for RS06.** The two-ear mounting principle is modular. Its aperture, bearing seats in the wall and stop are sized to a class of motor and load. Opening the interface for the RS04 now would require replacing and validating fixed parts that the RS06 build already fits.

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

![Exploded frame showing the end walls, stops, deck, spine, floor and one cradle](exploded.png)

| Fabricated piece | Qty per robot | Stock and operations |
|---|---:|---|
| Front and rear end walls | 1 each | 6061-T6/T651 with the same hip features on both designs. Finish the front to 14 mm from ⅝-inch plate and use ½-inch plate at the rear. Mill the profile and sleeve features from the end. Round the reverse face and drill each lap along its normal. |
| Roll stop | 2 identical | 6061-T6/T651, nominal 1¼-inch block. Use the front and back for the profile, M4 seats and wall seat. Mill the fin cheeks from the two sides. The front part turns 180° at the rear. Two M4 × 30 screws per stop. |
| Floor and upper deck | 1 each | ⅛-inch 6061 sheet per the E model. Cut the outlines and holes flat. The deck needs two brake bends and both parts need normal-axis post-operations. Keep the 3.2 mm bend callout as a CAD value until the fabricator confirms tooling and temper. |
| Spine plate | 1 | ¼-inch 6061 plate. Cut the profile and holes flat, tap from above, then ream the locating holes through the matched wall and deck tongue. |
| Local hatch | 4 identical caps | Printed ASA for splash and abrasion protection. One open 60 × 30 mm service opening per corner, with a split elastomer cable gland, plug retention and two standard M3 screws. The concept model contains the opening, cap and plug envelopes. |
| Roll cradle | 4 installed | Existing motor-specific 6061 housing and retainer, one of each per limb. Allow a 116 × 100 × 32 mm blank for the housing, milled from both ends with axial boring for the bearing seat. The retainer is turned from nominal Ø4-inch × ½-inch stock, then spot-faced and drilled axially. The cradle also carries its existing metal ring spacers and clamp washer. |

The structural package has seven pieces instead of E's five. Four more M4 screws attach the stops. The main plate joints keep their four screws and two locating dowels apiece. At each lap, a plate overlaps the top or bottom edge of the wall, so the dowels can take shear across a broad face. Front and rear use the same wall machining strategy. A single wall shape adds a spacer at the front or puts the front spine post in the rear pack space. Keep the tension and compression path through the spine, deck and floor, with no splices between the end walls. The printed covers carry equipment and close the air path.

### Continuous profiles and cutter access

![Full spine noses, rounded deck transitions and the floor's rounded service tab](edges.png)

Each end wall has one concave side between its rounded ends. Two long arcs share a tangent at hip height, so the front lid shoulder flows into the floor lap without an intermediate lobe. The end rounds are R9. At the front, the flat lap extends to 16.25 mm from center and the lid relief extends to 25.5 mm. A continuous round into this nearly vertical sweep has about 9.25 mm of room. At the floor, the M4 land and the motor opening set the limit. A round several wall thicknesses in size would require changing those interfaces. The 45 mm web at hip height and the sleeve seats retain their dimensions.

The front wall gains 1.3 mm on its inboard side to recover body stiffness. The outer mating face and the holes in both laps keep their existing positions. The floor's side rails remain broad across the service openings. The deck and floor use R16 rear corners, and their smaller transitions use R12, R8 and R4 as space allows. The spine has a shallow crowned front end and a tangent rear relief for the power button. Both keep a wider flat land around the fixed screws and dowels. [Master profiles](sculpt_profiles.py)

| Part | Profile and cutter access |
|---|---|
| Spine | Route the waisted outline, crowned nose and power-button relief in XY. Run an R0.8 edge cutter from ±Z. |
| End walls | Mill the profile and the sleeve seats from +X. Use R0.8 on both perimeter rims from ±X in part coordinates. The front wall's new inboard face is accessible from −X. Drill the laps from ±Z. |
| Deck | Blend the joggle's foot into the blank with tangent R4 returns. Round both lips of the existing battery-wire exit, keeping its R4.25 cable seat. Run R0.8 on the two exposed outline faces while flat, then form the two bends. |
| Floor | Use a full R4 end on the tab between the harness exits and R4 tangent returns at their mouths. Use R0.8 from ±Z on the outline and service windows. The link and post windows leave at least 3 mm between them in plan, which retains at least 1.4 mm of flat material after two rounds. |
| Stops | Use R5 into the working wings, R1.2 on their plan tips, and R1 on the forward rim from +X. Cut the open R3 cheek roots from −X. The wall face, screw head seats and ±10° working planes stay in place. The round leaves 10.4 mm of flat axial contact. |

The previous Flow revision weighed 1.061 kg in CAD. The web revision changes the stock profiles and local cutouts within the existing manufacturing routes. The shop can reach all rounds and profiles with straight tools. A controlled back-face round takes a flip or an accessible fixture. The roll stop retains its existing cutter directions.

![Wall outline and roll-stop wing and root rounds](wall-stop.png)

![The revised frame inside the translucent compact E covers and pack envelopes](inside-covers.png)

### Load path and limits

In a 17 kg stance, four equally loaded feet carry about 42 N each. A diagonal pair carries about 83 N each at the same weight. The E wall check uses a more severe 500 N vertical and 300 N side load per foot. Loads pass from the shin and knee bearings into the thigh, through the pitch carrier and the two 6810 roll bearings, then from the roll housing ears into the end wall, spine and floor. The crank and pushrod drive the shin, with the knee stator reacting torque into the thigh. RS02 is rated 6 N·m and 17 N·m peak. RS06 is rated 11 N·m and 36 N·m peak at each joint.

The flat pad sets the roll cradle's axial position. Two Ø8 sleeves at body |Y| = 15 mm and Z = ±25 mm locate it in Ø8.06 mm seats and transfer shear in bearing. The two ISO 4762 M4 socket-head screws clamp it. The 50 mm separation gives a force couple of about 720 N at the 36 N·m motor torque alone. In the existing 500 N foot-load check, the 76 mm fore-aft lever gives 38 N·m and about 760 N of bolt-couple load in a different direction. The roll shaft keeps its Ø50 journal, two Ø65 outer-ring seats and 14 mm bearing centre spacing.

At the 33.8 N·m diagonal support case, the estimated body twist is **1.86°**, compared with **1.85°** for Flow and **2.01°** for the preceding layout. The model uses the measured sections and the same joint springs. In its 1 mm floor mesh, the new floor has 17% more lateral stiffness than the original rounded-edge layout. The inboard thickness recovers the front wall stiffness lost to the calmer outline. [Body-twist model](../chassis_e/cost/torsion.py) · [Current load and floor-service results](sculpt-loads.json)

Twice the RS06 peak is **72 N·m**. At the 47.2 mm tip radius it puts **1.53 kN** into the stop. The static rib and wing estimates are 32 and 31 MPa. The rounded tip leaves about 13.7 mm² of nominal contact, giving 112 MPa average pressure against the 241 MPa aluminum plate yield used for comparison. The class 12.9 M4 screws see an estimated 553 MPa combined stress after slip, against a 970 MPa proof-stress reference. Average wall-thread shear is about 100 MPa over 8.05 mm of engagement. The joint can shift within screw clearance because the estimated friction capacity is 1.50 kN before the twisting load. Local contact stress and repeated impacts still need validation. [Stop and thread calculations](sculpt_loads.py) · [6061-T651 plate strength](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf#page=1) · [ISO 898 screw properties](https://www.bossard.com/ch-en/knowledge-hub/resources/technical-information/screws-property-class-04-to-12/) · [Previous impact case](../roll_actuator/REPORT.md)

## Thin sections

Two threaded spine holes broke open into the rear outline on the Flow model. The front spine dowel had 0.54 mm of metal beside it at mid-thickness and about 0.02 mm near either rounded face. The revised spine encloses the rear holes and adds land around the front pattern. The front dowel now has 1.45 mm at mid-thickness and about 0.81 mm at the tightest sampled point on the rounded lip. The latter remains the section to watch. The 37.40 mm spine waist and the two 45.00 mm wall waists have ample section in these load cases.

![Plan views and thin-section dimensions for the floor, deck, spine, walls and stop](thin-sections.png)

The measurement ledger covers both the original Flow solids and the revised Web solids. It includes every opening pair in each section, every opening to the outside, and the measured necks. Coordinates are in the part's own axes. The station identifies the cut plane, including the wall laps drilled at right angles to the main profile and the stepped seats on the wall and stop. Plate thickness, edge-to-edge width, hole-center distance and the diameter basis appear in separate columns. Face widths are reported at stated stations just inside the face. The integrated dowel check samples closer to the fillet ends. [Measurement ledger](thin-sections.csv) · [Load calculations](sculpt-loads.json)

Xometry's general CNC guide gives 0.794 mm as a minimum wall width. SendCutSend recommends about one-eighth of wall height for milling and uses half the stock thickness, 1.59 mm here, as a baseline for laser-cut bridges in ⅛-inch sheet. Local rounded lips are checked separately from full-depth cut bridges. These are manufacturing screens, with supplier approval still needed for the tight spots. NASA RP-1228 measures edge distance from the hole center using the nominal fastener diameter, with 1.5 diameters as the minimum and two as the target. The ledger also shows the ratio to the actual cut diameter. The clamp-only screws and dowel-supported laps need a load check when their rounded lips fall short of the geometric screen. [CNC wall-width guide](https://www.xometry.com/resources/machining/cnc-machining-thin-walls/) · [Milling support guidance](https://sendcutsend.com/guidelines/cnc-machining/) · [⅛-inch sheet bridge guidance](https://sendcutsend.com/blog/basic-tolerances-and-cut-feature-relationships/) · [NASA fastener edge-distance guidance](https://ntrs.nasa.gov/api/citations/19900009424/downloads/19900009424.pdf#page=25)

| Location | Stock t | Change or judgment |
|---|---:|---|
| Spine at the tongue joint | 6.35 mm | Both rear M4 taps now have 5.35 mm to the edge at mid-thickness. The rounded power-button relief preserves the space at the center. |
| Spine front post | 6.35 mm | The outer screw centers now sit 6.23 mm from the edge at mid-thickness, compared with 3.86 mm. The front dowel lip and the approximately 1.08 mm screw-to-dowel webs remain borderline. |
| Deck tongue and rear dowel | 3.175 mm | The forward tongue screws gain 3.05 mm of edge distance. The rear dowel has 1.35 mm at the sampled face and remains borderline. |
| Floor tool windows and tabs | 3.175 mm | The brake-fuse web next to its standoff grows from 1.68 to 2.92 mm at the face. The battery-minus window leaves 3.26 mm to the nearby standoff, up from 1.76 mm. The tab grows from 8 to 10 mm. The standoff on the far side of harness exit B remains borderline at 1.75 mm at the face. Its plug gauge limits further growth into the opening. |
| Wall laps and sleeves | 14 mm front / 12.7 mm rear | The brake-resistor taps now stop short of the sleeve seats. Stiffness and load depend on the full wall and the clamped laps. The 0.95–0.96 mm dowel lips near the ends and the short edge distances of the outer lap taps stay flagged. |
| Brow mounts and stop | 14 mm wall / 11.4 mm stop wings and 31.45 mm axial rib | The brow taps sit 4.40 mm below the top edge. The stop has a 12 mm rib and 1.52 mm at the lip of its head recess. Both retain their fixed locations and need the load checks below. |

At 500 N vertical and 300 N side load per foot, the wall-column screen gives about 31 MPa combined nominal bending at either end. The vertical case alone gives about 0.019 mm and 0.008 mm of estimated deflection at the front and rear. The front sleeve lip sees about 36 MPa average shear under the direct share of those loads. The normal foot loads go through the wall and the lap joints. The small floor webs around cables and fuse tools carry no concentrated foot load.

At 33.8 N·m of body torque, the revised frame twists an estimated 1.86°. The front spine dowel is the limiting lap section after slip. With the earlier dry-clamp assumptions of 3.75 kN per screw and friction coefficient 0.20, its two shear planes see about 122 MPa against a 139 MPa nominal shear-yield screen. With no clamp friction that rises to about 207 MPa. Maintaining preload matters here. For the 72 N·m stop case, the static wing and rib screen gives 31–32 MPa, and the rounded contact averages 112 MPa over its nominal patch. Slip at the stop screws and impact endurance remain open.

For handling, a 50 N pull normal to the end of the floor tab gives about 49 MPa at its root. The same load at the PDN2 ear gives about 40 MPa. The belly covers the narrower internal floor bridges. A 50 N bump at the lidar gives roughly 23 MPa in the brow's short edge ligament. Its original M4 × 12 brow screws would cross the vertical top screws in the CAD stack. The Web proposal uses M4 × 10 at the two occupied brow holes, leaving nominally 4 mm of engagement and 0.35 mm screw-to-screw separation. Confirm the actual grip and the marked edge distances on the manufactured parts. [Prior brow design load](../chassis_e/neck/REPORT.md)

## How a limb attaches

![Exploded front corner with numbered callouts for the wall, separate stop, cradle, bearings, motor output, pitch motor and thigh](limb-attach.png)

Two M4 screws pass through the cradle's ears and fasten it to the end wall. The Ø8 sleeves locate the cradle and carry sideways load into the wall. The roll motor's outer case stays fixed in the cradle, and the retainer holds the bearings in place. The two bearings support the carrier journal, with their outer rings fixed and their inner rings free to turn. Six M4 screws fasten the journal to the roll motor's spinning output disc. The journal and carrier turn together, carrying the hip-pitch motor, thigh and knee with them. The cross-shaped roll stop is a separate piece bolted to the end wall with two other M4 screws. At either travel limit, a tab on the rotating carrier meets the stop.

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

| Cost of the continuous-profile revision | 1 set | 2 sets | 5 sets |
|---|---:|---:|---:|
| Previous sculpted structure with edge finishing, order total | $271–298 | $456–499 | $1,011–1,102 |
| Added machining and stock, order total | $30–48 | $40–64 | $70–112 |
| Revised structure, order total | $301–346 | $496–563 | $1,081–1,214 |

At the same $65/hour shop proxy, allow $20–32 once for about 18–30 minutes of CAM edits. Allow $10–16 per set for 8–13 minutes of two-face round-over, handling and front-wall facing, plus about $1 for the thicker stock. The profiles use the same straight tool directions. The estimate includes backside handling for a controlled rim round. Custom workholding or a shop minimum can change the charge.

**How the estimate was made.** For each wall, SolidCraft supplied the net solid volume. Stock is the smallest practical rectangular blank with edge and thickness allowance. Removing a protruding stop cuts the amount of stock the shop has to buy and clear. Blank and removed volume per piece are below.

| Wall | Blank, mm | Blank / removed, cm³ | Setups |
|---|---:|---:|---:|
| D, one design | 202 × 103 × 50.8 | 1,057 / 948 | 4 |
| E, front and rear | 116 × 92 × 50.8 and 104 × 92 × 50.8 | 542 / 451 and 486 / 401 | 4 each for the estimate |
| Current front and rear | 116 × 80 × 15.875 and 104 × 80 × 12.7 | 147 / 71 and 106 / 42 | ±X faces and ±Z lap drills |
| Separate roll stop | 66 × 48 × 31.75 | 101 / 74 | 4 tool directions. Prior pair price used below. |

The estimate adds a one-time $5 per design plus $2.10 per setup. Then add $0.036/cm³ for stock and $65/hour for machining. Cycle time assumes 25 cm³/min effective roughing, two minutes of handling per setup, and 12 minutes of finish passes and holes on each thick wall or five minutes on each plate wall. These are planning inputs. The change in cut directions and the one-time charges are based on how machinists price programming, setups and production. [CNC cost and shop-rate guide](https://www.dfma.com/resources/machining-cost-estimator.asp) · [CNC design and setup guide](https://www.xometry.com/resources/machining/cnc-machining-cost-reduction/) · [6061 plate prices](https://www.materialpricebook.com/prices/aluminum/6061-t651/plate)

The project's prior JLCCNC data anchor the estimate. Two plate walls were $56.20 at one set. The aluminum stop pair was $85.84, with $11.33 engineering on the single-piece quote. The rear integral-stop E wall was $72.15 and the front needed manual review. For quantities above one set, the estimate amortizes the stop engineering charge once and allows $74.51 per set for the two stops. The sheet package carries $30 per batch for cut programs, plus $44 per E set for cutting, bends and taps. D carries $36 for sheet work and $15 for joining. Structural hardware is $12 per baseline or $15 with separate stops. The local disconnects are a $55/set allowance for twelve power pairs, four CAN pairs, four printed caps, clamps and seals, and wire and sleeves. The existing CNC RS06 housings and retainers were about $356 for four cradles in the prior quote. They are common to the comparison. [Existing E and stop price records](../chassis_e/COST-VARIANTS.md#jlccnc-instant-quotes-2026-12-09) · [Cradle price records](../legs_cnc/REPORT.md) · [JLCCNC pricing method](https://jlccnc.com/blog/instant-cnc-quotation)

Expect order totals to vary by roughly ±30% before drawings and fits are quoted. Confidence is medium in the direction of savings against new D frames and low in a meaningful price difference against current E. A machined roll-stop pair absorbs nearly all of the E wall saving. The hatch makes service local, at a real cost in parts and wiring operations.

## Owner decisions and validation

- **Recommended** — Proceed with plate walls, aluminum stops and local disconnect pockets. Prove one corner's harness, stop and repeat mounting before releasing the chassis. Prefer a straight axial tool and a standard screw over a special head or a trapped fitting.
- **Fewer connectors and lower cost** — Use the same plate structure with continuous harnesses and access through E's removable belly. Save about $55 per set and eliminate twelve extra mated power pairs. Servicing a limb then requires handling the shared belly and its fan.
- **Stiffer body** — Retain a ¾-inch web between the motor windows while machining the laps to the same section as the ½-inch walls. The earlier calculation gives about 1.5° at the same torsion load. This adds a back-face setup. Use it if the measured twist or target roll-control gains call for it. [Thicker-wall estimate](../chassis_e/COST-VARIANTS.md)

The E model keeps the outer roof, T-tracks, head, packs, upright PDN2, breakout envelopes and fan openings in place. The legacy layout study found that its low end-frame breakout carrier intersected the inward-rolled thigh. E uses the inboard end bays instead. The latest breakout6 PCB is 96.05 × 67.1 mm. Verify the end bays with that PCB revision, the PDN2 top-link clearance and the final harness routing before detail release. [Legacy layout study](../delegate/layout2/report.md) · [E packaging limits](../chassis_e/NOTES.md#open-items-and-limits) · [Current breakout6 dimensions](../../../../electronics/pdn/breakout6/placement_notes.md)

The seven machined pieces rebuilt as closed solids in SolidCraft 0.55.0. The floor clears all sixteen underside service gauges, including the link plug and the auxiliary fuse puller. The minimum gap at the floor is 0.40 mm. The board, pack and fan placements remain in their original positions. [Floor-section checks](sculpt-loads.json)

The assembled structure clears the checked covers, rails, packs, boards and fans. The deck and spine share a mating plane at Z = 67.75 mm. A section check resolved that contact after the interference tool could not classify the coincident faces. The sixteen harness-pair pull gauges and the straight tool and head paths at all eight hip screws also clear. After a 1.5 mm axial release, the front-right RS06 limb retained **1.00 mm** at the housing and stop and **1.11 mm** at the motor and tunnel over a 100 mm sideways sweep sampled every 2 mm. The front-right carrier contacted the mechanical stop only at the two modeled limits, −62° and +62°, in a 4°-step sweep. These are nominal CAD clearances. The tolerance stack, flexible leads and repeated impacts remain open. [SolidCraft clearance and motion results](clearance.json)

Run `python3 scratch/frame-slice/model.py` and `python3 scratch/frame-slice/check.py` from `tinfox/solidcraft` to regenerate the renders and clearance results. Run `../.venv/bin/python scratch/frame-slice/sculpt_loads.py` for the load, stiffness and floor-service calculations. The rounded-edge recipes supply the reference geometry for the comparison.

Run `../.venv/bin/python scratch/frame-slice/thin_sections.py` for the measurements and plan figure, and `../.venv/bin/python scratch/frame-slice/limb_attach.py` for the numbered attachment figure. The measurement comparison also uses the archived Flow solids in `cad/`.

The browser models show the measured Web revision. [Frame model](view/frame.glb) · [Inside the covers](view/inside-covers.glb)
