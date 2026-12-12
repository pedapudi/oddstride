# Tinfox frame slicing and motor service

**Make the top one bent sheet and keep it and the floor continuous. Use two plate end walls, two identical bolt-on aluminum roll stops, and a two-bolt bearing cradle with inset ears at each corner.** Put a small harness hatch next to each limb. A roll motor change then starts by removing that limb and finishes on the bench. The two battery packs lift off for electrical isolation. The dock, covers, boards, and structure stay assembled.

The frame echoes the covers' broad shoulders and restrained curves. A muted blue identifies the mechanical stops. The harness hatch remains a packaging mock-up. The CAD uses the compact Chassis E layout with upright PDN2, front and rear motor breakout boards, and the sculpted outer panels. Chassis D is still the shared build default. Both appear in the cost table so the price of the split is visible apart from the change in body layout. [Default body](../../frames/D.json) · [Compact body](../../frames/E.json) · [Existing plate-wall study](../chassis_e/COST-VARIANTS.md)

![Assembled plate frame and four roll motor cradles](frame.png)

[Frame model](view/frame.glb) · [Frame inside the covers](view/inside-covers.glb) · [Interactive limb assembly](view/limb.html)

## RS04 as a probe of the roll interface

**The current roll interface accepts RS02 and RS06 cradles. An RS04 cannot use it by changing the housing and retainer alone.** Its cradle could reproduce the two ears and the flat mating face, but the case would collide with the wall and tunnel. Cutting the required opening at the existing roll axis would remove the ears' locating lands, including the revised pocket geometry. The table records the original sleeve-joint study at twice the RS04 peak. This revision sizes the new pockets and stop for RS06. This study covers roll only. Pitch, knee, electrical and pack sizing are outside scope.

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

The shared models already support the RS02 roll-only variant. The RS02 has nine M3 stator holes on a Ø73 mm circle and the RS06 has eight on Ø82 mm. The roll housing seats the stator and the retainer clamps its two bearings. In D and E both motor versions present the same two ears and sleeves to the frame. The pitch motor has its own M3 pattern in the carrier cup and drives the inner thigh. The knee motor is held by the thigh and its ring and drives the pushrod through a crank. Changing those motor models can change the carrier or the thigh and crank stack. [Motor library](../../motors.json) · [Mounting dimensions](../../INTERFACES.md) · [Roll-only RS02 build](../../params_rs02roll.json)

### How a swap works today

1. Support and power down the robot. Disconnect the affected limb leads. D has plug access through its recesses and glands in a specified service pose. E has a checked mechanical pull path, but the package model leaves breakout terminations open and does not prove an all-covers-on wiring disconnect.
2. Back out the two sleeved M4 screws at that corner along the roll axis. Free the sleeves from their 1.15 mm seats and take the limb sideways. With E, the geometric path uses a 1.5 mm shift toward the end first. D has a different body clearance and its removal study includes a downward component.
3. At the bench, undo the six M4 × 30 screws between the carrier journal and roll output. Support the bearing stack. Undo the eight M3 × 35 retainer screws on an RS06, or the nine on an RS02. Remove the motor toward the rear of its cradle. For a different motor model, fit its housing and retainer as a set.
4. For a pitch motor, undo the six M4 output screws to separate the thigh, then the eight M3 × 10 stator screws on the RS06 cup flange. For a knee motor, release the pushrod connection and the six M4 × 10 output crank screws. The RS06 motor then comes free after four M3 × 40 thigh screws and two M3 × 10 ring screws. Both are limb-side bench operations.

The previous D body budget was $406 with new end frames and $190 with reworked donor frames. That budget includes the printed body and hardware. The comparison below prices the structural package using the same method for each design. [D fabrication list](../../releases/quote-chassisD/README.md) · [D service and cost basis](../topD/CHASSIS-D.md) · [E removal and tool checks](../chassis_e/NOTES.md)

## The proposed cuts

![Exploded frame showing the end walls, stops, one-piece top, floor and one cradle](exploded.png)

| Fabricated piece | Qty per robot | Stock and operations |
|---|---:|---|
| Front and rear end walls | 1 each | 6061-T6/T651 with the same hip features on both designs. Finish the main front wall to 16.0 mm and the rear to 15.5 mm. Leave 20 mm at the inboard column land, which also carries the M6 thread. Use nominal ⅞-inch 6061-T651, which leaves 2.2 mm for facing. See [Flat housing back](#flat-housing-back-on-wall-bosses-adopted). Mill the profile and locating pockets from the end. Round the reverse face and drill each lap along its normal. |
| Roll stop | 2 identical | 7075-T651, nominal 2-inch plate to include the 38.87 mm axial span and facing allowance. Use the front and back for the profile, M4 seats and locating key. The key is the 12 mm rib itself over |Z| ≤ 13 mm with R6 ends; face the rib ends back 6 mm. Mill the fin cheeks from the two sides. The front part turns 180° at the rear. Two M4 × 35 screws and hardened washers per stop. |
| Floor | 1 | ⅛-inch 6061 sheet per the E model. Cut the outline and holes flat, then the normal-axis post-operations. |
| One-piece top | 1 | ⅛-inch 6061-T6 sheet, replacing the deck and the ¼-inch spine. Laser-cut flat, form one joggle (two 35° bends, 6.35 mm inside radius in the CAD; confirm the shop's 6061-T6 tooling), tap six M3 holes (four lid, two dock), then ream the four dowel holes through the matched walls. Deburr or tumble the edges. See [One-piece top](#one-piece-top-adopted). |
| Local hatch | 4 identical caps | Printed ASA for splash and abrasion protection. One open 60 × 30 mm service opening per corner, with a split elastomer cable gland, plug retention and two standard M3 screws. The concept model contains the opening, cap and plug envelopes. |
| Roll cradle | 4 installed | Motor-specific 7075-T651 housing and 6061 retainer, one of each per limb. Both housings get the same flat back: one plane 5 mm behind the old ear face, with a Ø12.04 × 5.1 mm bore in each ear (R0.5 floor, 0.6 mm chamfers). Allow a 116 × 110 × 32 mm blank for the housing, milled from both ends with axial boring for the bearing seat. The retainer is turned from nominal Ø4-inch × ½-inch stock, then spot-faced and drilled axially. The cradle also carries its existing metal bearing spacers and journal clamp washer. |

The structural package has six pieces instead of E's five: the one-piece top removes the midspan lap and its four M4 screws and two dowels. Four more M4 screws attach the stops. Each remaining lap keeps four screws and two locating dowels. At each lap, a plate overlaps the top or bottom edge of the wall, so the dowels can take shear across a broad face. Front and rear use the same wall machining strategy. A single wall shape adds a spacer at the front or puts the front spine post in the rear pack space. Keep the tension and compression path through the top and floor, with no splices between the end walls. The printed covers carry equipment and close the air path.

### Continuous profiles and cutter access

![Full spine noses, rounded deck transitions and the floor's rounded service tab](edges.png)

Each end wall has one concave side between its rounded ends. Two long arcs share a tangent at hip height, so the front lid shoulder flows into the floor lap without an intermediate lobe. The end rounds are R9. At the front, the flat lap extends to 16.25 mm from center and the lid relief extends to 25.5 mm. A continuous round into this nearly vertical sweep has about 9.25 mm of room. At the floor, the M4 land and the motor opening set the limit. A round several wall thicknesses in size would require changing those interfaces. The wall outline remains 45 mm wide at hip height. The recesses sit inside the existing outline.

Both walls gain material inboard to recover the stiffness lost to the pockets. The backs have open circular reliefs for the tunnel tips and a shallow step for the front logic envelope. The mating faces and lap holes stay on their original datums. The four brake-resistor taps keep their Y and Z positions on the front wall's new inner face, 2 mm inboard of the Web revision. The prior model carries a mounting land only, and the resistor body remains to be checked. The floor's side rails remain broad across the service openings. The deck and floor use R16 rear corners, and their smaller transitions use R12, R8 and R4 as space allows. The spine has a shallow crowned front end and a tangent rear relief for the power button. Both keep a wider flat land around the fixed screws and dowels. [Master profiles](sculpt_profiles.py)

| Part | Profile and cutter access |
|---|---|
| Spine | Route the waisted outline, crowned nose and power-button relief in XY. Run an R0.8 edge cutter from ±Z. |
| End walls | Mill the profile and pockets from +X. One standard Ø4 mm end mill with a 0.5 mm corner radius finishes the four ear pockets at 5 mm depth with R2 corners and the R6-ended stop slot at 6 mm depth. A chamfer mill breaks the pocket rims 0.6 mm. Use R0.8 on both perimeter rims from ±X in part coordinates. The pocket-free side, R48.1 tunnel reliefs, and front logic step are accessible from −X. The logic step is open at the top. Drill the laps from ±Z. |
| Deck | Blend the joggle's foot into the blank with tangent R4 returns. Round both lips of the existing battery-wire exit, keeping its R4.25 cable seat. Run R0.8 on the two exposed outline faces while flat, then form the two bends. |
| Floor | Use a full R4 end on the tab between the harness exits and R4 tangent returns at their mouths. Use R0.8 from ±Z on the outline and service windows. The link and post windows leave at least 3 mm between them in plan, which retains at least 1.4 mm of flat material after two rounds. |
| Stops | Use R5 into the working wings, R0.45 on their plan tips and R0.4 on the forward rim from +X. Cut the open R3 cheek roots and face the rib ends back around the R6 key ends from −X with the corner-radius mill, leaving R0.5 roots. Chamfer the key tip 0.6 mm. The ±10° working planes provide 12.3 mm of flat axial contact before the TPU pockets. |

The previous Flow revision weighed 1.061 kg in CAD. The web revision changes the stock profiles and local cutouts within the existing manufacturing routes. The shop can reach the specified rounds and profiles with straight tools. A controlled back-face round takes a flip or an accessible fixture. The roll stop retains its existing cutter directions.

![Wall outline and roll-stop wing and root rounds](wall-stop.png)

![The revised frame inside the translucent compact E covers and pack envelopes](inside-covers.png)

### Load path and limits

In a 17 kg stance, four equally loaded feet carry about 42 N each. A diagonal pair carries about 83 N each at the same weight. The chassis and leg studies set the severe load at twice the 250 N operating normal force per foot. That gives 500 N vertical and up to 300 N horizontal by friction, with a coefficient of 0.6. The two feet at an end can each see that load. The load on an individual cradle comes from its own foot. [Operating and severe loads](../report-phase2-draft.md#load-cases-as-finally-used) · [Chassis E wall check](../chassis_e/cost/checks.py) Loads pass from the shin and knee bearings into the thigh, through the pitch carrier and the two 6810 roll bearings, then from the roll housing ears into the end wall, spine and floor. The crank and pushrod drive the shin, with the knee stator reacting torque into the thigh. RS02 is rated 6 N·m and 17 N·m peak. RS06 is rated 11 N·m and 36 N·m peak at each joint.

At 33.8 N·m the M6 pocketed body with the thicker front waist twists an estimated **1.71°**, down from 1.83° before the waist change and below the 2.01° target. The model uses the clearanced wall sections and treats the pockets as voids. It credits neither the seated keys nor the covers with torsional stiffness. [Body twist model](../chassis_e/cost/torsion.py) · [Current twist result](clearance.json) · [Floor checks](sculpt-loads.json)

The roll shaft keeps its Ø50 journal, two Ø65 seats and 14 mm bearing center spacing. A 50 × 66 × 8 mm crossed-roller cartridge needs its own Ø66 shoulder, journal clamp and retainer. The previous cartridge occupied X = 180.3–188.3 mm. The two 6810s span X = 173.8–194.8 mm, extending 6.5 mm to either side. The cartridge does not fit the present housing and retainer. A redesigned module could retain the output plane and ear footprint, but the bearing substitution brings no benefit to the wall joint. Keep the two standard 6810s. [Bearing alternatives](../../../design/hip-roll-bearing-options.md) · [Current roll assembly](../../INTERFACES.md)

### M5 reference, inset cradle ears and stop

The previous M5 layout establishes the reference for the revised cradle. The flat keys described in [Flat keys](#flat-keys-on-the-ears-and-stop-adopted) replace the ear and stop keys described here.

Each housing has two integral keys 50 mm apart. The 5.5 mm recesses are open to the outside wall face. The shaped throat preserves the M5 tapped land and the full-width ends take vertical shear. The paired side faces carry roll torque and transverse shear in bearing. The fitted floor of each recess and the existing shoulder take compression from overturning, while the two M5 screws maintain clamp. The matching ear corners clear the cutter blends. The CAD allows 0.04 mm lateral clearance per side. Detail the key height and pocket depth from the same wall datum and finish them together so the inward compression toe bears as well as the shoulder. The RS02 and RS06 versions have the same keys and screw centers at |Y| = 15 mm and Z = ±25 mm. The Ø8 sleeves duplicate the pocket location. Their holes serve as clamp clearances for two ISO 4762 M5 × 35 class 12.9 screws, with ISO 7093-1 Ø15 × 1.2 mm hardened steel washers. The M5 taps are through-drilled from the wall face at the original centers. Use at least 14.5 mm of full engagement. Both conforming fastener types are standard catalogue hardware. [M5 × 35 screw listing](https://www.unbrakousa.com/details/item?itemID=115292) · [Washer dimensions](https://www.fasteners.eu/standards/iso/7093/) A straight-cut R3 relief between the ears clears the fixed stop through the deeper withdrawal. It reaches Z = ±15.4 mm, just beyond the stop cheek tangency, and keeps the housing wall at least 1.20 mm away from the wing tips. Mill the relief from the wall-facing end, outside the bearing and motor seats.

The stop remains a separate part and has its own 13 × 25 mm key in a 7.5 mm blind recess. The pocket sides and ends carry the stop hit while two M4s clamp it to the wall. The earlier two-Ø6 pin option gave about 3.00 kN to a pin in the motor-only case and about 6.98 kN in the severe paired case against a roughly 6.12 kN local stop ligament capacity. Its screws had only 1.21× margin at the original head seat in the motor-only case. The pocket spreads load over a larger area. It makes the stop pins redundant and retains more material around the screw lands. The dowels in the structural top and floor laps remain. [Prior pin and bearing study](../frame-slice-limb/PROPOSAL.md)

### M5 reference load calculation

The pocket walls carry the in-plane force and the roll moment about X. Screw tension comes from the moments that tend to lift the housing off the wall, plus any direct outward thrust. The free-roll case transfers the capped actuator reaction to the screw row once. At the mechanical stop, the free body includes the whole limb and its motor. The 36 N·m operating drive affects the contact force at the stop, which is then included once in the limb balance. A separate motor-only stop case uses 72 N·m. The 500 N / 300 N foot case is already doubled and carries no second 2× multiplier. [Reference free-leg strength model](../legs_cnc/strength.py) · [Free-body model](joint_loads.py)

The worst static screw case uses the standing leg geometry rotated to +62° against the stop. The foot has 500 N vertical, 271 N lateral and 129 N fore–aft. The horizontal resultant is 300 N. The 280 mm pitch lever at zero fore–aft stride limits the fore–aft force to 129 N at the RS06 pitch peak. The calculation checks both stop directions and allows the pocket bearing reaction to act anywhere through its 5.5 mm depth. At the governing depth, the vertical foot force acts 81.5 mm ahead of the reaction plane and the stop reaction acts 31.25 mm ahead of it. The fore–aft foot component acts at 365.5 mm lateral offset from the screw row.

| Moment that opens the joint | Foot contribution | Stop contribution | Arm and load on the more heavily loaded screw |
|---|---:|---:|---|
| Pitch about Y | −39.6 N·m | −126.9 N·m | 57.2 mm from the loaded screw to the opposite compression toe. The 166.5 N·m total gives 2.91 kN. |
| Yaw about Z | +69.1 N·m | +22.4 N·m | 6.8 mm from the screw row to the lateral compression toe. Both screws share the 91.5 N·m total, giving 6.72 kN each. |

The total opening demand is **9.64 kN** at one screw. Direct fore–aft force at that corner is compressive, and the calculation takes no credit for it. The long-leg free-roll bound is 6.42 kN. The previous 5.36 kN check allowed the severe horizontal force along only one axis at the stop. It missed the combined direction that governs this revision. An M4's 8.52 kN proof load is below the corrected opening demand before allowing for preload. Deeper M4 engagement would leave the steel screw as the limiting part. The M5 change uses the existing clearance bores and bolt centers. Narrowing the central pocket throat from 11.1 to 10.0 mm from the body center leaves 2.86 mm of material beside the larger tap drill. An integral R3 wall land under the outside of each ear lengthens the compression arm. It runs through the plate, leaving stiff support at the toe. [Load cases and reaction forces](joint-loads.json)

| Check | Calculated demand and margin |
|---|---|
| Ear keys and wall | Across the 72 N·m free-roll case and the severe 500 N vertical / 300 N lateral or fore–aft cases, up to 5.16 kN resultant per ear. Average bearing reaches 129 MPa on the side and 92 MPa on the end. The tighter 6061 margin is 1.40× against the 181 MPa screen. The original shallow Ø8 seats carried only 2.22 kN at 6061 minimum yield, versus up to 5.16 kN in the original severe powered case. |
| Two cradle M5 × 35 screws | Preload 9.0 kN ±5% and screw load fraction 0.20–0.30 while seated. At 9.64 kN external pull, gross separation is estimated at 10.69 kN (**1.11×**). Peak screw tension is 12.34 kN against 13.80 kN proof (**1.12×**) and 14.20 kN estimated wall thread shear capacity at 14.5 mm engagement (**1.15×**). The minimum washer land of 90 mm² sees 137 MPa average compression. |
| Stop key and wall | Up to 8.48 kN from two loaded fingers. Average pressure reaches 134 MPa on the end and 112 MPa on the side. The tighter wall bearing margin is 1.35×. Nominal parallel shear-out capacity to the two M4 bores is 15.66 kN, or 1.85×. |
| Two stop M4 × 35 screws | The outer screw sees up to 4.20 kN external pull. At 5.20 kN ±5% preload, minimum clamp is 4.94 kN. Peak screw load is 6.93 kN against 8.52 kN proof and 8.95 kN estimated wall thread shear capacity. These give 1.23× and 1.29×. |

The pocket pressure screen is 181 MPa, or 75% of the 241 MPa minimum yield for the specified 6061 plate. The calculations take no credit for friction in the bearing load path. At the M5 tap lip, the bounding thread-wedge load is 3.56 kN against 4.38 kN nominal local shear-out resistance. [Joint calculations by case](joint-loads.json) · [6061-T651 plate minimums](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf#page=1) · [ISO 898-1 proof loads](https://www.bossard.com/-/media/bossard-group/website/documents/technical-resources_old/screws-property-class-46-to-129.pdf#page=3)

The cradle margins are conditional on the assembled joint. The load fraction is the part of an external opening load that adds screw tension before separation. Measure it with an instrumented screw or equivalent load gauge during a combined off-axis proof test. Verify 8.55–9.45 kN installed and retained preload, compression contact at the two specified arms, and a 0.20–0.30 load fraction. At 1.10 times the severe opening load, check that the loaded ear stays seated and the joint returns without permanent set. The projected CAD bearing patches can carry the factored 7.40 kN yaw compression per ear at the 181 MPa screen, with a feasible centroid at least 6.8 mm from the screw row. That is a geometric capacity check. The instrumented assembly test still needs to establish contact and load sharing. [Bolted-joint preload and separation method](https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf)

### Recessed M6 cradle joint

Use two **ISO 4762 M6 × 30, class 12.9** screws with hardened ISO 7089 Ø12 × 1.6 mm washers in each cradle. Both the RS02 and RS06 housings use the same ear footprint and are machined in 7075-T651. The screw head is Ø10 × 6 mm with a 5 mm hex. A Ø11 × 6.5 mm recess can hide the bare head, but leaves too little room for a washer that spreads the clamp. The Ø12.4 × 8.0 mm recess clears the standard washer and leaves the top of the head 0.4 mm below the ear at nominal dimensions, or 0.2 mm with the thickest catalog washer. The measured annular seat is 70.7 mm² per ear. At the 16.70 kN worst screw load, the seat sees 236 MPa. That leaves 1.77× against the 420 MPa minimum for the specified thick 7075 blank, and 1.33× against a 315 MPa pressure screen. The same seat in 6061 would have only 1.02× against 241 MPa yield. [ISO 4762 dimensions](https://unbrakousa.com/images/pdf/Unbrako_Product_Guide.pdf#page=17) · [M6 × 30 catalogue example](https://www.unbrakousa.com/details/item?itemID=122121) · [Washer dimensions](https://www.fastoscrews.com/news/din-125-or-iso-7089-flat-washer-selection-for-metric-projects-in-europe-and-america/) · [7075 plate minimums](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1010/Kaiser_Aluminum_Sheet___Plate.pdf#page=21)

The ear boss grows from R8 to R9.2 and from 16.0 to 17.3 mm in depth. The fastener center sits 1.6 mm farther from the body center, at |Y| = 16.6 mm and Z = ±25 mm. The 9.3 mm floor under the counterbore leaves 5.9 mm from the Ø6.6 passage to the nominal R9.2 boss edge. Two conservative shear planes in that remaining section give about 26.6 kN capacity, or 1.59×. The 1.0 mm nominal rim outside the counterbore after the R2 edge round is above the machining screen. Make the bore and recess axially from the ear face and break the entrance lightly. With a straight 5 mm tool, the screws and washers come out along the same axis. [Fastener edge-distance reference](https://ntrs.nasa.gov/api/citations/19900009424/downloads/19900009424.pdf#page=25) · [Measured seats and tool paths](m6-study-results.json)

The wall pocket keeps its 5.5 mm depth and widens only where there is room around the motor window. Its farther lobe extends 1.2 mm outboard and 1.0 mm in Z. Moving the edges of the throat away from the screw raises the thinnest major-diameter-to-pocket web from 2.21 to 3.56 mm. The nearest stop-pocket web stays about 4.07 mm. The original smallest outer web was 3.34 mm at the front and 4.02 mm at the rear. The finished walls provide **3.40 mm** and **4.66 mm** at the same section. The maximum local flare is 1.6 mm per side. It blends back into the original outline before the spine, deck and floor laps. The flare stays inside the existing body envelope. At the lid the smallest checked wall gap is 0.25 mm. With 6061 and the recesses included, the model gives **1.83°** of body twist at 33.8 N·m, versus 1.86° for the M5 frame. The two walls and four RS06 housings gain **61 g** of aluminum. [Sections and mass](m6-study-results.json)

The 500 N vertical and 300 N horizontal foot case still governs. These loads already include the project’s 2× peak allowance. The pocket takes the in-plane load. The 57.2 mm pitch arm and 8.5 mm yaw arm put 2.86 kN and 5.34 kN of opening demand on the loaded M6, for **8.21 kN total**. The projected compression patches can carry 5.90 kN per ear at 181 MPa with at least an 8.56 mm feasible lever in either yaw direction. The patch is a geometric capacity check. The as-built pressure imprint and load split still require measurement. Local threaded bosses give 18.5 mm of wall depth and 17.2 mm of full engagement after the end allowances. The engagement is longer than the 9–12 mm starting range for M6 in aluminum because the high preload leaves 16.70 kN at the worst screw. The 6061 thread screen gives 20.11 kN capacity. The remaining lip has 1.13× against the bounding wedge load. [6061 plate minimums](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf#page=1) · [Class 12.9 steel proof loads](https://media.bossard.com/global-en/-/media/bossard-group/website/documents/technical-resources/en/f-004-en.pdf#page=3)

| Assembly and preload basis | Separation margin | Screw proof margin | Wall-thread margin |
|---|---:|---:|---:|
| Previous M5, 9.0 kN and ±5%, as in the prior proof screen | 1.11× | 1.12× | 1.15× |
| M5 with ±25% torque scatter and 7% seating reserve | 0.79× | 0.98× | 1.00× |
| Recessed M6 at 10.8 kN and ±20%, with 7% seating reserve | 1.20× | 1.21× | 1.24× |
| Recessed M6 at 10.8 kN and ±25%, with 7% seating reserve | 1.12× | 1.17× | 1.20× |

The recessed M6 model uses a 0.20–0.39 screw load fraction and a 7% preload reserve for 5 µm of seating. A 10.8 kN mean corresponds to about 11 N·m at an assumed nut factor of 0.17. The implied thread and washer-face friction coefficient is about 0.12–0.13. Use the specified lubricant on both interfaces and establish torque against measured preload in the actual screw, washer and aluminum tap. The ±25% comparison is the lubricated-torque screening scatter. At ±35% dry scatter, separation and steel proof margins fall to about 0.95× and 1.10×. The 11 N·m estimate still needs a joint-specific torque/preload check. Verify that the joint stays seated and returns without permanent set at 1.10 times analysed peak, with screw tension and the seat imprint recorded. [Torque scatter and lubrication](https://standards.nasa.gov/system/files/tmp/2025%20-01-05%20NASA-STD-5020B%20Final%20-Revalidated.pdf#page=48) · [Load cases and margins](m6-study-results.json)

#### Why the screw was 35 mm long

The old M5 grip was 17.2 mm under the head, made up of 16 mm of ear and a 1.2 mm washer. A 35 mm screw projected 17.8 mm past that stack. Of that, at least 14.5 mm engaged full threads and the rest allowed for the entrances and tip beyond the wall. A 30 mm M5 would project only 12.8 mm and would lose engagement. The recessed M6 grip is 10.9 mm including its washer. A 30 mm screw projects 19.1 mm through the 18.5 mm wall boss with about 0.6 mm of nominal tip clearance beyond the boss. A 25 mm screw would reach only 14.1 mm before thread allowances. A 35 mm screw would project roughly 5.6 mm beyond the boss, adding no full threads or useful stretch. The common M6 × 30 is the shortest standard choice that develops the joint capacity.

The recessed grip stretches about 0.060 mm at the selected preload. A surface-seated M6 with the same engagement would stretch about 0.082 mm. The recess loses some tolerance to seating, which is included in the margin above. The surface head intrudes into the carrier’s space near both roll limits. The recessed head clears that space. The M5 chassis had three screw diameters, M3, M4 and M5. The revision replaces the cradle M5s with M6s, so the chassis still has three diameters. The separate all-CNC limb inventory specifies M5-threaded pivots and an M8 knee axle. A robot equipped with that limb option would carry five thread sizes after the change, up from four. Neither inventory already lists an M6 screw. The 6 mm knee pins and lowercase `m6` dowel fits specify pin dimensions or tolerances. They do not supply this screw size. All eight cradle screws use one M6 length. [Chassis and limb hardware inventory](../../../proposals/sculpted/model/output/limb-variants/cnc/hardware-inventory.csv) · [Native assembly fasteners](../../../proposals/sculpted/model/output/print-handoff/Tinfox-Native-Motor-Complex-20261029T233805Z/hardware.csv)

### Flat keys on the ears and stop (adopted)

*The ear pads, the deeper M6 tap and the 1-inch walls in this section are superseded by the [flat housing back](#flat-housing-back-on-wall-bosses-adopted). The stop key stands.*

**Each wall pocket now takes the outline of the part that sits in it.** The cradle ears and the stop lose their shaped keys, so neither needs a profiled block on its mating face.

- **Ears.** Each ear ends in a pad that is the ear's own outline: the straight inner side, the straight lower side and the R9.2 end round the M6. One straight shoulder at |Y| = 20.6 mm cuts it off where the ear meets the ring body. The pad stands 5 mm proud, because the bearing ring seats on the wall face and fixes the hip position. The pocket is the same outline plus 0.04 mm a side. Its inside corners are R2, so one Ø4 mm end mill cuts all four ear pockets and the stop slot. The old C-shaped key needed a Ø2 mm cutter at 5.5 mm depth around a tapped island.
- **Stop.** The key is the stop's own 12 mm rib, kept to |Z| ≤ 13 mm with R6 ends. Its sides are the rib's sides, so the stop only has its two rib ends faced back 6 mm. The old 13 × 25 mm key was 0.5 mm wider than the rib on each side.
- **Why the stop rib is not pocketed full length.** The rib runs to Z = ±30 mm for the M4 screws at Z = ±22 mm, and its ends pass 1.4 mm from the ears. A slot the full length of the rib would leave 1.3 mm webs between it and the ear pockets. Those webs are the walls the ears push against when the leg is pushed inward.

**No corner is sharp along the depth either.**

- The pocket floors are cut with a 0.5 mm corner-radius end mill.
- The pad and key roots, where they leave the cradle face or the stop's rib, have R0.5 rounds.
- Each pad and key tip, and each pocket rim, carries a 0.6 mm chamfer that clears its partner's round.

The breaks take 1.2 mm off the bearing band, so the pockets are 1 mm deeper than the sharp-cornered first version: 5 mm for the ears and 6 mm for the stop slot.

**The M6 tap now starts at the ear-pocket floor, 5 mm below the wall face.** The screw stays an ISO 4762 M6 × 30 class 12.9 with the same grip and the same 17.2 mm of engaged thread:

- the counterbore deepens from 8 to 13 mm;
- the inboard thread bosses lengthen by 5 mm.

The wall is then 23.5 mm thick at the bosses, against 18.5 mm before. **That no longer cleans up from ⅞-inch plate, so the walls move to nominal 1-inch 6061-T651**, which leaves 1.9 mm for facing. Even a 3 mm pad would need 21.5 mm. Less thread would put the stripping margin below 1.0×, against 1.20× now. Mass changes little: each wall gains about 2 g, and each housing and each stop loses 1–2 g.

| Check | C keys (committed) | Flat keys |
|---|---:|---:|
| Body twist at 33.8 N·m, one-piece top | 1.84° | **1.82°** |
| Ear pocket, side / end bearing | 129 / 92 MPa | 89 / 132 MPa |
| Stop pocket, end / side bearing | 134 / 112 MPa | 150 / 132 MPa |
| Tighter pocket margin on the 181 MPa screen, ear / stop | 1.40× / 1.35× | 1.37× / 1.21× |
| Stop slot shear-out toward the M4 taps | 1.85× | 1.13× |
| M6 separation / proof / thread margins at ±25% preload | 1.12× / 1.17× / 1.20× | unchanged |
| Wall behind an ear pocket at a tunnel relief / behind the stop pocket | 8.2 / 8.0 mm | 8.7 / 9.5 mm |
| Thickest wall section (stock) | 18.5 mm (⅞-inch) | 23.5 mm (1-inch) |

The twist improves slightly because the ear pockets no longer reach into the column's middle band; the 4 mm and 5 mm sharp-cornered version gave 1.75°. The wall columns carry about half of the body's twist compliance.

The stop margin is the smaller one. Its end load still puts 8.48 kN on the R6 end of a 4.72 mm effective depth. The shear-out figure is a conservative bound: it credits only two planes from the slot end to the edge of the M4 tap. The bearing screens use the same load cases as before and take no friction credit.

**Fit and motion.**

- The installed package has the same contacts and gaps as before.
- Both housings seat with 70.7 mm² under each washer.
- The withdrawal gaps are unchanged at 1.09, 1.11, 1.20 and 2.86 mm. The service pull stays 6.6 mm, because the ring's bearing pilot reaches about 5.6 mm into the motor window.

Re-running roll travel against the current carrier gives 0.47 mm from carrier to housing at +40°. The committed C-key housing gives the same 0.47 mm when rebuilt against that carrier. The 0.985 mm in the earlier results predates the current carrier, so this gap is not caused by the flat keys. It is nominal and still needs a tolerance check.

[Screen, twist model and CAD cross-check](flat_keys.py) · [Results](flat-keys-results.json)

### Flat housing back on wall bosses (adopted)

Owner, 2026-12-11: asked whether "the whole back face of that carrier housing" could be flat, "including the ears", with the ears shaped "like the letter C" so they cannot slide away from the wall.

![Wall pocket and bosses, the housing's flat back, the housing seated, and a cut through an ear screw](flat-back.png)

**The housing's whole back is one plane, and each ear wraps a boss on the wall.**

- **Housing.** The ear plate's own outline is extended 5 mm back, so the ears, the web between them and the ring face meet the wall in one flat face. Each ear has a Ø12.04 × 5.1 mm bore in that face, on its M6. The pads and their shoulders go.
- **Wall.** One pocket per hip, 5 mm deep, follows the housing's outline with 1 mm clearance and locates nothing. Each ear's M6 runs through a Ø12 boss left standing in the pocket, 0.1 mm short of the wall face. The screws therefore clamp the flat back onto the pocket floor, not onto the bosses. The two bosses and the two bores of each housing are its only close fits.
- **Why this works where the earlier flat back did not.** That version had only about 2.7 mm of each ear's blend arc facing outward, about 450 MPa. A round boss inside the ear takes the load in every direction.

**No sharp corners.**

- The pocket floor, the boss roots and the bore floors are R0.5, cut with the 0.5 mm corner-radius end mill. The pocket corners at the stop land are R3 and the ears' inner corners R2.
- The boss tops, the bore mouths, the back-face edge and the pocket rims carry 0.6 mm chamfers.
- The pocket edge runs straight out from each ear's top to the wall's side. Following the housing's barrel blend instead would cross the 45.5 mm motor scallop almost tangentially and leave a knife-edge of wall. The straight run leaves the wall at about 90° at the upper ears and 141° at the lower.
- Beside the stop land, a strip of pocket floor up to about 0.9 mm wide runs along the wall's waist. It is open to the side.

**The M6 stack returns to the one before the pockets.** The thread starts at the boss top, level with the wall face, so the ISO 4762 M6 × 30 class 12.9 keeps its grip and 17.2 mm of engagement with the 8 mm counterbore. The 20 mm column land now carries 20 mm of thread, so the inboard thread pads go and the tap drill runs through the land. The screw tip stops about 1.3 mm inside the wall. The thickest wall section is the 20 mm land, **so the walls go back to ⅞-inch 6061-T651.**

| Check | Ear pads | Flat back |
|---|---:|---:|
| Body twist at 33.8 N·m, one-piece top, 20 mm columns | 1.56° | **1.59°** |
| Ear bearing | 89 / 132 MPa (side / end) | 146 MPa on the boss |
| Ear margin on the 181 MPa screen | 1.37× | 1.23× |
| Boss root, nominal shear / bending | — | 70 / 97 MPa |
| Ear ring round the bore (3.18 mm), shear-out | — | 1.51× |
| Stop margin, shear-out toward the M4 taps | 1.21×, 1.13× | unchanged |
| M6 separation / proof / thread margins at ±25% preload | 1.12× / 1.17× / 1.20× | unchanged |
| Wall mass, front / rear | 260 / 242 g | 249 / 231 g |
| Housing mass, RS06 / RS02 | 247 / 273 g | 253 / 279 g |
| Wall stock | 1-inch | ⅞-inch |

- **Bearing.** The boss takes each case's ear side load and the whole vertical shear together: 6.50 kN on one boss, over a 3.7 mm band. The band is the 5 mm pocket less the 0.1 mm top drop and the two 0.6 mm breaks. No friction is credited.
- **Boss root.** The figures are nominal. The R0.5 root roughly doubles the local bending stress, to about 190 MPa, still under the 241 MPa yield. A larger root radius would shorten the bearing band. An R1 root needs a 1.2 mm mouth chamfer, which leaves 3.1 mm and about 175 MPa, 1.03×.
- **Ear ring.** The figure is an approximate block shear: two planes from the bore to the ear's edge over the bore depth, plus the bore-floor patch behind them.
- **Twist.** The model leaves the bosses out, so it reads slightly high. Its removed area matches the built walls within 0.2%. The previous pads' 1.56° and the committed 1.84° reproduce exactly. Both twist models now read the plate outline 6.5 mm below the wall face, beneath the pocket.

**Fit and motion.**

- The installed package and both housings show no overlap, with the same near pairs as before. Each washer seat is still 70.7 mm².
- The withdrawal gaps are unchanged at 1.09, 1.11, 1.20 and 2.86 mm. The 6.6 mm pull lifts the flat back 1.7 mm clear of the bosses before the sideways slide.
- Roll travel is unchanged, at 0.47 mm from carrier to housing at +40°.

[Wall pocket and bosses](sculpt_profiles.py) · [Housing](cradle_m6.py) · [Screen](flat_keys.py) · [Results](flat-keys-results.json)

### Can the roll stop be printed?

**Use 7075-T651 aluminum for the operating stop and its mating carrier.** A print is suitable for fit checks and slow, unloaded bench assembly. The pocket carries shear into the end wall, but the wing on the stop still bends as the carrier finger presses on it. The revised finger grows from the former 13.7 mm² pad to 43.7 mm² nominal before the TPU seat is cut. Its working radial band is 47.65–51.20 mm and its root is 33° wide. The table uses the metal face before the bumper pockets. It checks 75% effective face contact to account for bedding. Inspect the actual contact patch because curved edges or misalignment can concentrate pressure further.

| Case | Force at one finger | Average contact pressure at 75% effective area |
|---|---:|---:|
| RS06 at twice peak, 72 N·m | 1.53 kN | 47 MPa |
| 500 N vertical / 300 N side per foot at the limit | 3.54 kN | 108 MPa |
| Same severe foot case plus 36 N·m into the limit | 4.31 kN | 131 MPa |
| Prior high-speed stop impacts, about 13–24 rad/s | 6.4–10 kN | 195–305 MPa |

The earlier 6061 carrier finger screened at about 120 MPa root bending under motor-only load and exceeded its yield screen under severe foot loading. The widened 7075 carrier now screens at 258 MPa in the worst static combination. A 3-inch 7075-T651 carrier blank has a 420 MPa published minimum yield, giving 1.63×. The 2-inch stop stock has a 462 MPa minimum yield. The stop's wider wing screens at 67 MPa. The unpadded face gives 1.38× margin against the 181 MPa contact screen. The earlier impact range implies roughly 384–599 MPa at the new carrier root if the same force reaches it. The top of that range exceeds even the specified 7075 minimum. The previous dynamics are a warning bound and do not predict the revised contact stiffness. Impact endurance and survival above the static cases still need a controlled test. [7075 plate minimums](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1010/Kaiser_Aluminum_Sheet___Plate.pdf#page=21) · [Prior impact study](../roll_actuator/REPORT.md)

| Printed material and process | Published coupon strength | Heat deflection temperature |
|---|---|---|
| PETG HF, filament | 64 MPa XY flexural, 34 MPa XY and 23 MPa Z tensile | 69 °C at 0.45 MPa |
| ASA, filament | 65 MPa XY flexural, 41 kJ/m² XY unnotched impact | 100 °C at 0.45 MPa |
| PA12, HP Multi Jet Fusion | 48 MPa tensile | 175 °C at 0.45 MPa, 95 °C at 1.82 MPa |
| PAHT-CF, filament | 125 MPa XY flexural, 22.8 kJ/m² XY notched impact | 194 °C at 0.45 MPa |
| PET-CF, filament | 131 MPa XY flexural, 36 kJ/m² XY unnotched impact | 205 °C at 0.45 MPa |

The coupon strengths above are different test modes from the local face pressure and give no qualified compressive, cyclic or hot bearing allowables. Even the carbon-filled options only give a rough 1.9× coupon flexural comparison at the 67 MPa wing stress. PETG and ASA fall below it. The temperature at the stop is unmeasured. At a 60 °C review case, PETG has only 9 °C to its low-load heat-deflection result. ASA and the nylon or carbon-filled grades have more room in that test. The loaded seat can creep below that temperature and nylon moisture conditioning changes its properties. [Printed filament test data](https://cdn1.bambulab.com/filament/filament-guide/wksdyyzd8n9/filament-guide-en.pdf#page=1) · [PETG HF directions](https://store.bblcdn.com/3a230e260a3a47c2b0db0156e07eef91.pdf) · [PAHT-CF notched impact data](https://store.bblcdn.eu/s8/default/91dea87af3414d878a0696d2c51b98f7/Bambu_PAHT-CF_Technical_Data_Sheet_V2.pdf#page=2) · [HP PA12 test data](https://hp3dprint.eu/downloads/HPPA12Datasheet.pdf#page=2)

For a filament fit prototype, print with the wall-facing YZ plane parallel to the bed so the finger load and the pocket reactions act mainly along the layers. The wing root still sees interlayer peel from the offset hit. Use metal compression sleeves from the screw head washers to the wall seat so the M4 preload bypasses the polymer. A failed wing could drop fragments into the carrier or allow the limb to overtravel and damage the harness, housing or wall. A sacrificial production stop would need to retain its fragments and have an independent travel limit. There is no such backup in this assembly.

### Stationary roll bumper

Leave the carrier fingers bare. Use one printed TPU bumper on each stationary stop face for low-speed contact. Both the finger and stop gain 1.3 mm of contact length toward the wall. The flat planes remain at the original angles, preserving the ±62° metal limit and the TPU seat. The loaded metal area is 27.98 mm² with the same 75% contact allowance. The worst static case gives **154 MPa against the 181 MPa screen**, up from 1.03× to **1.17× margin**. Twice motor peak gives 55 MPa and the severe foot load alone gives 127 MPa. The metal carries the load after the pad compresses. The pad sees about 4.7 MPa in slow compression just before the metal engages. Check the physical contact imprint before relying on the calculated margin. [Contact calculation](bumper-loads.json)

The pad sits in the forward edge of the existing wing. Its working face is 1.70 mm long along X and 3.38 mm wide radially, with about 4.73 mm² of flat loaded area after the 0.30 mm rounds. It is 4.0 mm thick and stands 0.8 mm proud of the metal contact plane. The nose has an open R1 pocket inside the original wing outline. A forward extension was rejected after the full sweep found mid-travel clashes with the carrier. The pad's flange withdraws along X. An M3 × 8 socket-head screw with a Ø7 mm washer retains it through a Ø5 mm steel spacer, 3.0 mm long. The spacer is 0.2 mm longer than the TPU flange and carries the screw clamp. The pocket floor carries the hit. The pad has zero installed compression preload. [Wall and stop close-up](wall-stop.png) · [Interactive exploded limb](view/limb.html)

The nose pocket and flange seat are open toward the same axial setup as the M3 tap. Use a straight Ø2 mm end mill for the R1 internal corners. The tab and head sit outside the finger's radial path. Support the robot, bring the roll to neutral and isolate power before replacing a pad. Remove the M3 screw, washer and spacer, then pull the pad toward that end of the chassis. The native assembly check covers the front-right pad slide and driver path with the limb installed in the neutral service pose. The rear follows the same axial arrangement. Print the part with its forward axial face on the bed so the load runs in the layer plane. The two mirrored print orientations share the same dimensions. Use solid 95A TPU as the first trial, dry it to the supplier's directions and check the protrusion on the actual print. [Upper pad print](cad/bumper-upper.3mf) · [Lower pad print](cad/bumper-lower.3mf)

#### Energy at pad contact

The assembled RS06 front-right limb has 0.02532 kg·m² inertia about roll in the standing pose. It includes the carrier and all moving limb parts. The motor contributes another 0.012 kg·m² at the output when the gear keeps the rotor and limb moving together. The earlier kick model allows them to move independently, so the two energy columns show the limb alone and the sum for equal speeds. Pitch and knee position can change the limb inertia. [Prior kick model](../roll_actuator/REPORT.md#model) · [Drive inertia and bus-voltage basis](../../../../electronics/ACTUATORS.md) · [Energy and inertia results](bumper-loads.json)

| Approach | Roll speed | Limb energy | With rotor at the same output speed |
|---|---:|---:|---:|
| Earlier hard kick with braking | 13 rad/s | 2.14 J | 3.15 J |
| Upper speed from the earlier kick study | 24 rad/s | 7.29 J | 10.75 J |
| Powered fault from rest at the opposite end of travel, 42 V | 44.7 rad/s estimated | 25.3 J | 37.2 J |
| Full 10S pack, upper no-load estimate | 48.4 rad/s | 29.6 J | 43.7 J |
| 48 V bench supply, upper no-load rating | 55.3 rad/s | 38.7 J | 57.1 J |

The motor manual lists 480 rpm ±10% at 48 V. Scaling unloaded speed to the 42 V maximum pack voltage gives 44.0 rad/s nominal and 48.4 rad/s at the high tolerance. The powered sweep estimate applies the manual's 36 N·m plateau and a linear torque drop to zero at the estimated no-load speed. It solves the angular acceleration from rest over the available travel. The real 42 V speed depends on pack sag, posture and friction. An external hit can overspeed an unpowered limb. [RS06 manual, electrical characteristics and torque curve](https://files.seeedstudio.com/products/RobStride/Product%20Literature/RS06/RS06User%20Manual251112.pdf#page=3)

#### Pad stiffness and metal strength

The pad model uses the nominal compression stress of a one-term rubber model. At compression strain ε and loaded area A, force is `A × G × [(1 − ε)⁻² − (1 − ε)]`. Integrating that curve over pad travel gives its loading work. The loading work includes energy that can return as rebound. Coupon compression sets the modulus where available. The harder printed grades use published tensile moduli for a stiffness sensitivity, with no compressive allowable implied. The nose pockets are open to expansion, but friction, confinement, print settings and rate will change the curve. A 1.5× stiffness sensitivity gives about 33 N at the metal limit for the selected 95A solid coupon model. It is a sensitivity, since the published rate tests do not reach fault impact rates. [Impact spring-rate guidance](https://gallaghercorp.com/wp-content/uploads/2017/06/Gallagher-knowledge-center-6-6-17.pdf#page=18) · [Printed TPU rate and relaxation measurements](https://monarch.qucosa.de/api/qucosa%3A80786/attachment/ATT-0/#page=2)

| Candidate | Pad force at 0.8 mm / loading work | Repeated-compression review strain |
|---|---:|---:|
| Printed PolyFlex 95A, solid | 22 N / 0.0080 J | 20% provisional |
| Printed PolyFlex 95A, 80% grid | 13 N / 0.0048 J | 20% provisional |
| Printed 98A solid, stiffness proxy | 177 N / 0.065 J | 15% provisional |
| Printed Ultrafuse 64D solid, stiffness proxy | 246 N / 0.090 J | 10% provisional |
| Cast polyether 80A | 20 N / 0.0073 J | 20% at 0.32 Hz |
| Cast polyether 90A | 23 N / 0.0083 J | 15% at 0.32 Hz |
| Cast 95A GC1095 | 39 N / 0.014 J | 10% at 0.32 Hz |
| Cast polyether 60D | 66 N / 0.024 J | 5% at 0.32 Hz |

The table's middle column shows force and work at metal contact, which is a 20% geometric strain. The harder grades reach their repeated-use review strain earlier. In the printed PolyFlex study, the fourth-cycle 100% grid sample was about 6.2 MPa at 25% strain and the 80% grid sample about 3.7 MPa. Four cycles establish short-cycle response and give no service-life rating. The cast guide gives roughly 20–25% only for some softer compounds and service frequencies. It recommends less for harder compounds. Printed 98A lattice research shows substantial geometry and cycle dependence. A thin rectangular pad has little room for a repeatable lattice, and the lower-density print stores less energy. [PolyFlex compression, Figures A3–A4](https://www.mdpi.com/2073-4360/13/20/3551#app1-polymers-13-03551) · [98A tensile coupon, Table 3](https://d-nb.info/1269089862/34#page=88) · [64D tensile data](https://move.forward-am.com/hubfs/AES%20Documentation/Flexible%20Filaments/TPU%2064D/TDS/Ultrafuse_TPU_64D_TDS_EN_v1.1.pdf#page=4) · [98A lattice compression and rebound](https://www.nature.com/articles/s41598-026-36271-1) · [Cast ASTM D575 data and rebound](https://www.precisionurethane.com/hardness-chart.html) · [Cast 95A curves](https://gallaghercorp.com/wp-content/uploads/2017/06/Gallagher-knowledge-center-6-6-17.pdf#page=16) · [Cast strain vs. frequency](https://gallaghercorp.com/polyurethane-shape-factor/)

At 0.5 rad/s the coupled model carries 0.0047 J. The solid 95A model reaches about 16 N before the metal land, making 0.5 rad/s a bench starting point. Every candidate reaches metal at 13 rad/s, even though the earlier hard kick is far slower than a powered fault. At 24 rad/s almost all of the 10.75 J still reaches metal. A crude series-spring estimate with the earlier leg and stop stiffnesses gives about 13 kN at the 42 V fault bound. In the existing section model, that force corresponds to roughly 780 MPa at the carrier finger root, 202 MPa at the stop wing and 466 MPa average at the metal contact. The wing estimate is below its yield screen. The finger and contact exceed theirs. The earlier kick simulation's 6.4–10 kN range shows the uncertainty from reducing the three-inertia response to one spring. The structural target at 42 V is unmet. [Prior dynamics and stiffness assumptions](../roll_actuator/kick.py) · [Computed forces and residual energies](bumper-loads.json)

The projected metal pressure screen limits force to **5.06 kN**. The 7075 finger's yield with 15% allowance limits it to about **6.10 kN**, and the nominal wing screen gives about 26 kN. Even a hypothetical pad holding 5.06 kN through its full 0.8 mm would take only **4.05 J**. The entire 2° between the commanded and metal limits gives about 1.73 mm at the contact radius and could take at most 8.75 J even at a constant 5.06 kN. Holding that force through the 43.7 J case takes at least **8.64 mm** of stroke, and a linear rise to the same peak takes **17.3 mm**. Motor work during compression increases the demand in a powered fault. Two identical pads in series could double their stroke and loading work at the same force, still short of fault energy and, for the proposed TPU, far short of the earlier kicks. Two 0.8 mm projections would also bring initial contact to about 60.1°, leaving almost no gap beyond the commanded ±60°. A 0.12 g finger pad at a 49 mm radius would add about 0.00000029 kg·m² and see only 0.014 N of centrifugal force at 48.4 rad/s. Added rotating mass is a minor consideration. A second retainer, less travel margin and two wear surfaces outweigh the gain. Fault energy requires earlier independent braking or a separate longer-stroke energy absorber.

#### Material choice and travel control

Printed solid 95A is the inexpensive, replaceable low-speed pad. Cast 80A or 90A sheet provides a useful coupon reference, with more consistent stock thickness and published rebound of about 64% or 50% for the cited polyether grades. The same cast supplier gives compression-set figures of 28%, 20% and 32% for its 80A, 90A and 60D grades. Forward AM reports 38% set at 23 °C and 90% at 70 °C for its nominal TPU 95A in its ISO 815 tests, versus 25% and 55% for its 64D. Those compounds and test conditions differ from the PolyFlex strength coupons. A 60 °C pad-temperature review is an assumption until measured. Keep the polymer free of clamp preload, cycle the actual pad cold and at the measured hot temperature, and track permanent set, looseness and rebound. Use one dry material lot, fixed extrusion settings and a solid test coupon from each print batch. No published cycle-to-failure result was found for these grades in this small pocket. The cast supplier rates the cited materials to 170 °F (77 °C) under its conditions. [TPU 95A set](https://forward-am.com/wp-content/uploads/2021/08/Ultrafuse_TPU-95A_TDS_EN_v1.0.pdf#page=2) · [TPU 64D set](https://forward-am.com/wp-content/uploads/2021/08/Ultrafuse_TPU_64D_TDS_EN_v1.1.pdf#page=2)

A pad uses about 0.12 g of TPU, or half a cent of feedstock at an assumed $40/kg. Acrotech lists a 6 × 6 × 3/16 in. sheet at $29 before shipping, with 80A, 90A and 95A choices at that size. Stock thickness is 4.76 mm, so the cast replacement needs trimming and a machined tab or separate clip. The printed version forms its own tab in one operation. Both use reusable hardware. [US cast sheet price](https://www.acrotechinc.com/urethane-sheets/) · [Cast sheet options](https://www.acrotechinc.com/product/urethane-sheets-6-x-6/) · [US filament catalogue](https://us.polymaker.com/products/polyflex-tpu95)

In firmware, start the roll deceleration zone at ±45° and keep the commanded position limit at ±60°. For travel toward the end, enforce `ω × latency + J × ω²/(2 × net braking torque) ≤ angle remaining to 60°`. With the coupled inertia, a 20 ms delay allowance and 24 N·m net braking torque after gravity and torque-control reserve, entry at ±45° allows about **9.5 rad/s** to stop by ±60°. The same assumptions give about **10.1 rad/s** to stop just before the pad. Reduce the allowed outward speed continuously as the joint moves deeper into the zone, retain full available braking authority and verify the net torque at a full pack with regeneration and the actual controller latency. The pad first touches near **±61.1°**, leaving about **1.1°** beyond the commanded limit and preserving the ±60° motion target. The hard stop remains at ±62°. [Motion target](../../../model/README.md) · [Prior roll protection study](../roll_actuator/REPORT.md)

### Top plate and frame stiffness

#### One-piece top (adopted)

**One bent ⅛-inch 6061-T6 sheet replaces the deck and the ¼-inch spine.** It runs from the rear wall to the front wall with no midspan joint. The rear part keeps the deck's outline, dock taps, battery-wire seat and the flat PDN2 ear. A joggle of two 35° bends rises 12.15 mm just ahead of the deck's shoulder. Ahead of the joggle, the strip keeps the old tongue's 38.1 mm width and continues into the spine's waisted outline and crowned nose. It is the same stock as the old deck, so the dock, packs and PDN2 stay at their heights. The sheet's underside sits on the front wall at Z = 61.40 mm, where the spine's underside sat, so the logic board keeps its 0.525 mm gap. The part weighs 198 g, against 257 g for the deck and spine. [Part and checks](top_one_piece.py) · [Twist and beam results](one-piece-results.json)

| Check | Deck and spine | One-piece top |
|---|---:|---:|
| Body twist at 33.8 N·m, M6 walls with the thicker front waist | 1.71° | **1.84°** |
| Gravity sag with packs, dock and boards, clamped ends | 0.11 mm | 0.18 mm |
| Highest sag over the logic envelope, severe pitch couple | 1.06 mm | 1.10 mm |
| Peak nominal stress, severe pitch couple | 150 MPa | 120 MPa |
| Pieces, and screws and dowels in the top laps | 2; 12 screws, 6 dowels | 1; 8 screws, 4 dowels |

The twist rises because the front half of the top bends in its own plane under body twist, and that in-plane stiffness is proportional to thickness: halving the ¼-inch spine's thickness halves it. The 1.84° stays below the previous chassis's 2.06° and the 2.01° figure used earlier as the target. The later flat keys bring the frame to 1.82°; see [Flat keys](#flat-keys-on-the-ears-and-stop-adopted). Widening the strip over the logic board would recover the stiffness, giving 1.74° at ±22 mm and 1.67° at ±25 mm, against about ±19 mm now. The XIAO sockets on the logic board reach about ±24.7 mm from the centreline if the board sits centred as modelled. So the outline over the board stays as the spine had it until the plug access under a wider strip is checked.

**Control panel.** The front flat sits 6.35 mm lower than the old tongue. The joggle's front bend apex is at X = −32.5 mm, so the E-stop moves from X = −20 to −9 mm. That leaves 12.3 mm from the apex to its hole, outside the 7.7 mm distortion zone Fabworks gives for this bend. The power button moves from 16 to 24 mm to clear the E-stop's case. Their bodies hang 6.35 mm lower and clear the boards and covers in native CAD. **The printed lid needs four changes:**
- move its E-stop opening to X = −9 mm and its power opening to X = 24 mm;
- move the first lid screw from X = 34 to 40 mm, clear of the power bezel;
- lengthen its four bosses by 3.175 mm (6.35 mm at X = 40, which previously landed on the tongue);
- deepen the power button's finger well. The button head now sits 9.4 mm below the lid top, against 3.1 mm before. A 6 mm printed riser under its bezel restores the old height within its 1–10 mm panel range, if wanted.

The E-stop head stays 1.4 mm above the lid at rest and presses down into its opening, which already clears the Ø40 mm head so the lid can lift past it.

**Laps.** At each end the sheet now carries the dowel couple in 3.175 mm instead of 6.35 mm. The old outer dowels sat 3.5 mm from the sheet edge, where that couple would tear them out. Both dowels at each end now sit 9.2 mm inside the edge and 2.85 mm behind the screw row. The front screws spread to ±2.5 and ±14.5 mm to keep a 2.4 mm web to the dowels; the rear screws stay at ±4 and ±16 mm. The walls get the matching taps and dowel holes in the same setup. With no friction credit, the front pair carries 3.70 kN per dowel at the 60.4 N·m twist-case lap moment. That gives 292 MPa bearing, about 1.3× below the roughly 390 MPa bearing yield of 6061-T6 sheet at this edge distance (MMPDS-type value from memory; confirm). Shear-out has 9.5 kN capacity, 2.6×. With the earlier clamp assumption of 3.75 kN per screw and 0.20 friction, the dowel load falls to about 2.1 kN. The old spine's outer front dowel screened at 207 MPa shear-out with no friction against a 139 MPa screen; the new front lap screens at 81 MPa.

**Service cost.** The ¼-inch spine used to lift out alone for logic-board removal. With one piece, removing the logic board means lifting the whole top: lid and packs off, E-stop and power leads unplugged, the PDN2 ear's two M3 screws out, then the eight lap screws. The dock can stay on the top. Routine plug access beside the strip is unchanged.

**Cost.** Cut, two bends, six taps and four dowel holes: about $53–83 for one set, $91–141 for two and $205–315 for five, against $55–78, $90–126 and $195–270 for the deck and spine. The ranges overlap and the part has no shop quote yet.

#### Adding stiffness

The frame is an open box: the floor and the top are joined only by the two narrow end walls. Under body twist each plate bends in its own plane and each wall column twists between the motor windows. Making one element 100 times stiffer shows what it costs in the 1.82°:

| Element | Twist it accounts for |
|---|---:|
| Front wall column | 0.59° |
| Top sheet (mostly the ±19 mm strip over the logic board) | 0.46° |
| Rear wall column | 0.33° |
| Front top lap | 0.24° |
| Rear top lap | 0.09° |
| Floor plate and floor laps | 0.18° |

What a simple addition would buy:

- **A closed tube from wall to wall** adds G·J/L in parallel. A 1 × 1 × 1/16-inch 6061 square tube with rigid end fittings would bring the frame to about 0.68°. No straight path is free for it. A 1 × ½-inch flat tube fits at only one place, Y 12–19 mm and Z 38–39 mm, with 0.5 mm all round. It would give about 1.2° and would take the last free channel above the boards.
- **An open U-channel adds almost nothing.** Its torsion constant goes with the wall thickness cubed: about 100 mm⁴ against 9,660 mm⁴ for the same channel closed by the floor. Closing it against the floor needs a continuous seam, about 24 N/mm of shear flow, which means a fastener every 20–25 mm.
- **Gussets at the top laps** could recover at most the 0.33° the laps account for, and realistically about half of that, for added screws. The lap stiffness itself is an assumed value with low confidence.
- **Thicker wall columns need no extra part.** The walls came from 1-inch plate at the time; with the flat housing back they return to ⅞-inch, which still covers the 20 mm column. The interior is clear for 6.5 mm behind both columns, within |Y| < 19.5 mm and |Z| < 44 mm. The first screen, which thickened each wall's whole width, gave 1.50° at 19.05 mm and 1.33° at 22.5 mm. [Study](stiffen_study.py) · [Results](stiffen-results.json)

**Adopted: 20 mm wall columns (owner, 2026-12-11).** Each wall keeps a land on its inside face over |Y| ≤ 19 mm and |Z| ≤ 44 mm, with R4 corners, so the column between the motor windows is 20 mm thick. The land replaces the front wall's earlier 2 mm waist land.

- **Where it sits:** the land stops 1 mm short of the tunnel-liner reliefs and below the front logic relief.
- **Clearances:** the installed package shows no overlap and no new near pair; the lid at 0.25 mm and the tunnels at 0.5 mm are unchanged. The plug withdrawal paths run at |Y| 63–84 mm, well outside the land.
- **Twist:** 1.82° becomes **1.56°** at 33.8 N·m (1.59° with the later flat housing back), with the land modelled as an inboard rib in the column's finite-difference section.
- **Mass:** front wall 238 → 260 g, rear 205 → 242 g, so about 59 g for both.
- **Taps:** the brake-resistor and stop M4 taps start on the land face, and the stop taps still run through. With the flat housing back the land carries the M6 thread and its tap runs through. The stop's M4 × 35 keeps its 11.55 mm engagement.
- **Machining:** the land is cut in the same inboard setup as the bosses and reliefs.

**Considered and not adopted (owner's questions, 2026-12-11):**

- **A fully flat cradle-housing back on the ear pads' outline alone** (later adopted on wall bosses; see [Flat housing back](#flat-housing-back-on-wall-bosses-adopted)). Here the ring face and its webs would drop to the ear-pad plane in one pocket of the housing's outline. Twist would rise only to about 1.85°. But the pad's straight shoulder is the face that stops the housing sliding outward toward its own leg. A flat back runs on into the motor window, where there is no wall. Only about 2.7 mm of each ear's blend arc faces outward, which gives about 450 MPa against the 181 MPa screen. A spigot fit in the window cannot take over that job, because the motor (44 mm radius) passes through the 45.5 mm window.
- **A full-length stop slot.** A 12 mm slot over the rib's whole length leaves 1.3 mm webs between the slot and the ear pockets. With the fit gap behind them, the webs bend and yield before the rib backs them. Widening the rib to the ears' inner sides removes the webs, but then an ear pushing inward has only the rib behind it. The rib carries that load either into the slot sides below the ears (about 280 MPa) or across into the other housing's ear shoulder (about 178 MPa when both legs push sideways together, about 1.0×). The R6-ended key over |Z| ≤ 13 mm stays. Its rib-end steps are cut in the stop's existing back-face setup, with the cheek reliefs.
- **Laps bent into flanges on the wall faces**, which would leave the walls with only two setups. This was built and rejected in the chassis E study: the chord-end moment would bend the ⅛-inch leg to 110–400 MPa. [COST-VARIANTS](../chassis_e/COST-VARIANTS.md)

#### Earlier screening

The sections below record the screening that preceded the adopted design. They used 5052-H32, the old E-stop position and the M5 frame, and kept the deck and spine. The adopted design above supersedes their recommendations.

![Side section through the top transition and breakdown of frame twist](top-study.png)

##### One bent top with the old control panel

The underside seats at Z = 49.25 mm at the rear and 61.40 mm at the front. The 12.15 mm rise stays the same with any sheet gauge. A 3.175 mm sheet holds the rear deck and dock at their current heights. A thicker sheet raises the dock or requires remachining its seat. Fabworks stocks this gauge in 5052-H32 and publishes a K-factor of 0.420. Its calculator gives a 19.3 mm minimum offset for two 90° bends, and 12.2 mm at two 45° bends. Both consume the available rise before fabrication tolerance. At two 35° direction changes, the shop minimum offset is 9.73 mm, inside radius is 5.25 mm, minimum end flange is 10.30 mm and the distortion zone is 7.72 mm. [Fabworks gauge and joggle calculators](https://www.fabworks.com/resources/guidelines/bending)

At 35°, the two arcs and ramp take 21.66 mm along the chassis. The flat between tangent lines is 16.87 mm and each developed bend uses 4.02 mm, giving 20.89 mm between bend lines in the blank. Here the flat allowance is the bend angle in radians times the sum of the inside radius and K times the stock thickness. The left shoulder of the narrow section sets the first tangent at X = −52.35 mm. The front bend apex is X = −32.84 mm. The near edge of the Ø22.3 E-stop hole is only 1.69 mm from it. Moving the start rearward to X = −58.38 mm gives the required 7.72 mm, but the native solid leaves 0.13 mm to the dock. The shop allows 0.38 mm of length variation per bend. Cutting the hole after forming would preserve its roundness. The switch case would still hit the low sheet in the modeled position. Its mounting face drops 6.35 mm, and a raised collar or a moved switch would need its own fit check. [CAD fit and dimensions](top-study-results.json)

Use six fab-installed flush PEM F-M3-2 nuts for a future one-piece design. Four replace the spine's tapped M3 lid holes and two replace the dock taps. The four M4 screws at each end still enter the walls. The four M4 screws and two dowels in the midspan lap disappear. The flush nut uses a Ø4.37 mm hole, at least 2.32 mm of stock, a 6.0 mm center-to-edge or bend-allowance gap and an 8.18 mm nut-to-nut pitch. The proposed nut centers clear those limits. The closest lid nut is over 66 mm from the front bend apex and 9.9 mm from the power-button opening. Ordinary proud M3 nuts would cross the logic board's envelope by 0.98 mm. Specify flush nuts and screw tips flush with the underside above logic. The sheet leaves a 3.175 mm gap to the existing lid bosses, which would need rigid spacers or taller bosses. Form first, then fixture the two end faces and match-ream the locating holes. The longitudinal bend tolerance is larger than the dowel fit. [Fab-installed hardware limits](https://sendcutsend.com/guidelines/hardware/catalog/) · [PEM F-M3-2 dimensions](https://www.swaco.com/F-M3-2-Nut-for-Sheet-Metal)

The unflanged sheet clears the modeled logic board by 0.525 mm and the brow by 0.50 mm at rest. Continuous returns would bring twist from 2.01° to an ideal 1.84°, but the minimum upward return hits the lid on both sides. Downward returns hit the logic envelope. The current pair's 1.86° leaves more room below the 2.01° design target. If the upper laps slip, the no-friction dowel-bearing screen gives 275 MPa at the front and 176 MPa at the rear of the folded top at 33.8 N·m. The front is already above the sheet's 159 MPa minimum tensile proof value as a preliminary bearing comparison. A front spreader or a dowel pattern with a larger lever arm needs its own bearing and slip check. [5052-H32 sheet properties](https://www.hulamin.com/sites/default/files/downloads/5052%20Data%20Sheet.pdf#page=1) · [Structural calculation](top_study.py)

| Side-plane beam check | Current deck and spine | One bent sheet |
|---|---:|---:|
| Packs, dock and boards, maximum sag with clamped ends | 0.11 mm | 0.18 mm |
| Same load, sag at the pack centre | 0.033 mm | 0.041 mm |
| Same load, highest sag over the logic envelope | 0.056 mm | 0.094 mm |
| Maximum sag with the severe foot pitch couple and equipment | 1.78 mm | 1.79 mm |
| Peak nominal stress across both signs of the severe pitch couple | 150 MPa | 120 MPa |

The beam uses the two 1.08 kg packs, 0.15 kg dock and 0.5 kg for the top-mounted board and hardware allowance. The logic board itself mounts below the top on the tunnel structure. Two 500 N vertical foot reactions act 76 mm ahead of one wall, putting 76 N·m into it. The floor and top take that moment as an axial couple of 0.67–0.68 kN. Applying both signs screens the two ends and includes the sheet step's eccentricity. The two opposing 300 N side loads give 22.8 N·m per hip about vertical, as in the existing wall screen. Their moments cancel across the pair at the wall, so the side-plane sag table does not add them a second time. The frame-twist model uses its separate diagonal-support case. The beam leaves out local contact stresses and relative motion of board supports. Its largest calculated sag over the board is about 1.06 mm for the current top and 1.10 mm for the bent one under the adverse axial-couple sign. A rigid board would use up the 0.525 mm gap in either case. Confirm relative deflection during a loaded corner check before treating the unloaded gap as usable at the severe load. With pinned ends, even gravity sag is 1.47–1.58 mm across the top, which shows the dependence on lap clamp and rotation. [Pack mass](https://www.milwaukeetool.com/News/Press-Releases/Milwaukee-Unlocks-a-New-Level-of-Battery-Power-for-the-M18-System) · [Inherited foot cases](../chassis_e/cost/checks.py) · [Beam results](top-study-results.json)

For the retained pair, the deck rises 18.50 mm to its existing control panel. A separate bend gauge keeps both of those planes using 70° direction changes, with a 2.62 mm inside radius. Fabworks gives a 17.07 mm minimum rise at that angle. Starting the bend at X = −54 mm leaves 13.17 mm from the front apex to the E-stop hole edge, against the 8.49 mm distortion zone. The gauge has zero solid overlap with the control case, dock or lid. Its smallest lid gap is 0.50 mm. The gauge keeps the current split and shows a forming path to check on a first sheet. The installed review uses the current deck geometry. [Fabworks bend and joggle data](https://www.fabworks.com/resources/guidelines/bending) · [Native fit results](top-study-results.json)

##### Both parts can meet over the front wall

Carry the folded sheet continuously from the rear wall to the front wall. Place a short 3.175 mm 6061 cap over the 16 mm front wall land and share the four M4 screws and two dowels through both parts. That cap puts the total stack back at 6.35 mm at the brow, and gives the pins a thicker local seat if both pieces share their load. The cap gauge clears the brow by 0.50 mm. Twist is about 2.01° if the front lap behaves like the present joint, with a 1.75° ideal limit if its rotation were eliminated. The front cap leaves the long thin section and the control-panel conflict in place. The existing PDN2 bracket hangs from one side of the deck, from Y = −65 to −53 mm. It has no independent floor attachment and misses the central spine, so it cannot support a midspan split. The front-wall cap is the supported split to revisit if the control-panel and service changes are acceptable. [Fit and twist results](top-study-results.json)

| Upper assembly planning cost, USD per order | 1 set | 2 sets | 5 sets |
|---|---:|---:|---:|
| Current deck and spine | $55–78 | $90–126 | $195–270 |
| One bent 5052 top, with six installed flush nuts per set | $55–86 | $95–147 | $215–330 |
| Bent top plus cap on the front wall | $75–120 | $125–197 | $275–428 |

These are estimates before freight and control or lid redesign. The current pair carries $20–30 once and $35–48 per set. The bent sheet carries $15–25 once, $33–48 per set for the cut, two bends and locating holes, and $7–13 per set for the six inserts and their press work. Raw nuts list at $0.41–0.55 in the relevant quantities. The cap adds $10–18 once and $10–16 per set. The public price anchor is a smaller sheet part at $19.51 cut and $37.49 with bend and thread operations. The ranges overlap, and the full-width chassis part has no shop quote. [Public cut-and-bend example](https://sendcutsend.com/pricing/#how-post-processing-adds-to-price) · [Flush nut prices](https://www.mouser.com/ProductDetail/PEM/F-M3-2?qs=l4Gc20tDgJLp6wtuW0Z%252Bcg%3D%3D)

##### Printed corner blocks offer little improvement

At 33.8 N·m, the front and rear wall columns account for 0.75° and 0.30° of the M5 reference’s 1.86°. All four wall-to-top and wall-to-floor joints account for 0.47°. Bending across the open plate spans contributes 0.27°. The deck step contributes 0.063° and the midspan lap 0.018°. These contributions come from each element's strain energy at the same applied torque. The wall model twists the narrowed columns between the motor windows. The plate model bends the roof and floor in opposite directions. Making the middle lap rigid reduces total twist only to 1.85°. [Wall and plate model](../chassis_e/cost/torsion.py) · [Twist breakdown](top-study-results.json)

Tested corner envelopes are two opposing 24 × 24 × 12 mm triangular blocks per joint at Y = ±16 mm. Under either yaw direction, one diagonal closes in compression. With a 12 × 12 mm effective section and 34 mm diagonal, an ideal 2–4 GPa print adds 1.09–2.17 MN·mm/rad per joint. Perfect seating at all four joints would give 1.83–1.85°. The front upper blocks hit the logic board. The other three pairs clear the checked envelopes and would give **1.856–1.860°**, a gain of about **0.004–0.008°**. With a 1 GPa effective modulus as a hot or long-duration sensitivity, the gain is about 0.002°. These are upper bounds because the model gives full credit to a gap-free seat and fully seated hardware. Accommodating the two missing blocks would still offer less than 2% improvement.

Each block would take two M4 screws and two steel compression sleeves. The six that fit add 12 screws and sleeves, or 16 for all eight. Print the triangle flat so the compression diagonal lies along the layers. The sleeves carry the clamp and leave the polymer snug against both plates. A loosened or crept seat would reduce the already small stiffness gain. Assemble the walls and floor, attach the lower braces before the electronics, and fit the rear upper pair with access from below before the dock and packs go on. At an assumed 60 °C service review temperature, the published 0.45 MPa heat-deflection figures are 69 °C for PETG HF and 100 °C for ASA. Those short-term tests give no usable creep allowable for the block. The stiffness estimate assumes a measured, seated print without using the polymer to retain preload. [Printed material data](https://cdn1.bambulab.com/filament/filament-guide/wksdyyzd8n9/filament-guide-en.pdf#page=1) · [Measured PETG creep](https://pmc.ncbi.nlm.nih.gov/articles/PMC12349189/)

*Superseded by the 20 mm column land on both walls ([Adding stiffness](#adding-stiffness)).* The front wall retained 2 mm of additional stock on its inside face over a 34 × 66 mm land with R4 corners. The exterior profile and plate laps retain their dimensions. The same inboard milling setup forms the land and the four brake-resistor taps. The seat moves to X = 155.8 mm. The four Ø2.5 mm tap-drill gauges retain their Y and Z centers and 6 mm of drill depth. The fitted cover and board envelopes clear the added stock. The resistor body is absent from the package model, so the check covers its mounting pattern and seating surface. The wall gains **11.0 g** and body twist drops to **1.71°**. [Twist, fit and mounting checks](clearance.json)

## Thin sections

Two threaded spine holes broke open into the rear outline on the Flow model. The front spine dowel had 0.54 mm of metal beside it at mid-thickness and about 0.02 mm near either rounded face. The revised spine encloses the rear holes and adds land around the front pattern. The front dowel now has 1.45 mm at mid-thickness and about 0.81 mm at the tightest sampled point on the rounded lip. The latter remains the section to watch. The 37.40 mm spine waist and the two 45.00 mm wall waists have ample section in these load cases.

![Plan views and thin-section dimensions for the floor, deck, spine, walls and stop](thin-sections.png)

The measurement ledger covers the original Flow solids and the Web corrections to the outlines, laps and service openings. The new joint recesses have separate section and load checks above. It includes every opening pair in each section, every opening to the outside, and the measured necks. Coordinates are in the part's own axes. The station identifies the cut plane, including the wall laps drilled at right angles to the main profile and the stepped seats on the wall and stop. Plate thickness, edge-to-edge width, hole-center distance and the diameter basis appear in separate columns. Face widths are reported at stated stations just inside the face. The integrated dowel check samples closer to the fillet ends. [Measurement ledger](thin-sections.csv) · [Load calculations](sculpt-loads.json)

Xometry's general CNC guide gives 0.794 mm as a minimum wall width. SendCutSend recommends about one-eighth of wall height for milling and uses half the stock thickness, 1.59 mm here, as a baseline for laser-cut bridges in ⅛-inch sheet. Local rounded lips are checked separately from full-depth cut bridges. These are manufacturing screens, with supplier approval still needed for the tight spots. NASA RP-1228 measures edge distance from the hole center using the nominal fastener diameter, with 1.5 diameters as the minimum and two as the target. The ledger also shows the ratio to the actual cut diameter. The clamp-only screws and dowel-supported laps need a load check when their rounded lips fall short of the geometric screen. [CNC wall-width guide](https://www.xometry.com/resources/machining/cnc-machining-thin-walls/) · [Milling support guidance](https://sendcutsend.com/guidelines/cnc-machining/) · [⅛-inch sheet bridge guidance](https://sendcutsend.com/blog/basic-tolerances-and-cut-feature-relationships/) · [NASA fastener edge-distance guidance](https://ntrs.nasa.gov/api/citations/19900009424/downloads/19900009424.pdf#page=25)

| Location | Stock t | Change or judgment |
|---|---:|---|
| Spine at the tongue joint (superseded by the one-piece top) | 6.35 mm | Both rear M4 taps now have 5.35 mm to the edge at mid-thickness. The rounded power-button relief preserves the space at the center. |
| Spine front post (superseded) | 6.35 mm | The outer screw centers now sit 6.23 mm from the edge at mid-thickness, compared with 3.86 mm. The front dowel lip and the approximately 1.08 mm screw-to-dowel webs remain borderline. |
| One-piece top laps | 3.175 mm | Both dowels at each end sit 9.2 mm inside the edge, 7.2 mm of metal ahead of the hole. Front screw-to-dowel webs are 2.39 mm, above the 1.59 mm laser-bridge baseline. The front screws keep 3.95 mm to the crowned nose. |
| Deck tongue and rear dowel (superseded) | 3.175 mm | The forward tongue screws gain 3.05 mm of edge distance. The rear dowel has 1.35 mm at the sampled face and remains borderline. |
| Floor tool windows and tabs | 3.175 mm | The brake-fuse web next to its standoff grows from 1.68 to 2.92 mm at the face. The battery-minus window leaves 3.26 mm to the nearby standoff, up from 1.76 mm. The tab grows from 8 to 10 mm. The standoff on the far side of harness exit B remains borderline at 1.75 mm at the face. Its plug gauge limits further growth into the opening. |
| Wall laps and pockets | 16.0 mm front / 15.5 mm rear | The brake-resistor taps stop short of the ear pockets. At least 8.7 mm of wall remains behind an ear pocket even where it faces a tunnel relief, and 9.5 mm behind the stop slot. The 0.95–0.96 mm lap-dowel lips and short edge distances of the outer lap taps remain flagged. |
| Brow mounts and stop | 16.0 mm nominal wall / 11.4 mm stop wings and 31.45 mm axial rib | The brow taps sit 4.40 mm below the top edge. The stop has a 12 mm rib and 1.52 mm at the lip of its head recess. Both retain their fixed locations and need the load checks below. |

For the Web revision, 500 N vertical and 300 N side load per foot gave about 31 MPa combined nominal wall bending. Its vertical case gave about 0.019 mm and 0.008 mm estimated deflection at the front and rear. The ear pockets redistribute the local bearing loads. Their individual faces are checked above. The normal foot loads go through the wall and the lap joints. The small floor webs around cables and fuse tools carry no concentrated foot load.

At 33.8 N·m, the prior Web revision twisted an estimated 1.86°. The front spine dowel is the limiting lap section after slip. With the earlier dry-clamp assumptions of 3.75 kN per screw and friction coefficient 0.20, its two shear planes see about 122 MPa against a 139 MPa nominal shear-yield screen. With no clamp friction that rises to about 207 MPa. Maintaining preload matters here. The new stop and its pocket are checked separately above.

For handling, a 50 N pull normal to the end of the floor tab gives about 49 MPa at its root. The same load at the PDN2 ear gives about 40 MPa. The belly covers the narrower internal floor bridges. A 50 N bump at the lidar gives roughly 23 MPa in the brow's short edge ligament. Its original M4 × 12 brow screws would cross the vertical top screws in the CAD stack. The Web proposal uses M4 × 10 at the two occupied brow holes, leaving nominally 4 mm of engagement and 0.35 mm screw-to-screw separation. Confirm the actual grip and the marked edge distances on the manufactured parts. [Prior brow design load](../chassis_e/neck/REPORT.md)

## How a limb attaches

[Open the interactive exploded view of the front corner](view/limb.html). Select a part to see where it belongs and whether it stays fixed to the body or turns with the limb. Open the page from the same local preview as the frame models so it can load the adjacent part files.

![Exploded roll joint with numbered callouts for the inset ears and separate stop](limb-attach.png)

Two recessed M6 screws pass through the cradle's ears and fasten it to the end wall. The ears fit into shallow pockets that locate the cradle and spread the sideways load into the wall. The roll motor's outer case stays fixed in the cradle, and the retainer holds the bearings in place. The two bearings support the carrier journal, with their outer rings fixed and their inner rings free to turn. Six M4 screws fasten the journal to the roll motor's spinning output disc. The journal and carrier turn together, carrying the hip-pitch motor, thigh and knee with them. The cross-shaped roll stop is a separate piece bolted to the end wall with two other M4 screws. At either travel limit, a tab on the rotating carrier meets the stop.

## Swapping one limb motor

![Front-right limb moved sideways with the packs, boards and shell in place](service.png)

1. Support the robot and bring the roll to neutral for screw access. Shut down and slide both packs out to isolate power. Leave the pack sleds, boards and skin attached. Remove the affected corner's hatch with a 2.5 mm hex key.
2. Draw the three power pairs and one CAN pair outward on their pigtail slack, then separate them outside the hatch. The pair of signal wires runs to the logic board and through that limb's motor chain. The board-side XT30(2+2) outlets keep their original three separate fused power circuits. The current breakout's two signal positions are unconnected, so CAN bypasses the breakout PCB. Release the local split gland and park the body-side leads. [Breakout wiring and fuse ratings](../../../../electronics/pdn/breakout6/placement_notes.md)
3. At neutral roll, remove both M6 screws and washers with a straight 5 mm hex driver. Keep the cradle seated and support the limb while turning the front-right roll to −50° for extraction. Use the mirrored pose at the front-left. The 50° setting clears the brow while the cradle moves forward. Pull axially by 6.6 mm to lift the flat back off the wall bosses and clear the bearing pilot, then slide sideways. The motor and bearings leave with the limb. The stop stays bolted to the wall.
4. On the bench, release the journal and stator screws as above. Replace the motor and use its matching cradle if its pattern differs. Seat both ear bores on their wall bosses, bring the two clamp screws to verified preload, reconnect the marked leads, verify the installed fuse, and check joint zero and direction before returning it to load.

![One roll motor withdrawing axially from its cradle on the bench](motor.png)

Resume operation after verifying the two M6 cradle screws are at the specified preload. On the bench the cradle and both bearings stay with the limb.

The new connector pocket uses the thin space just inside the flank. It stores the three power pairs side by side, with the small CAN pair beside them. Draw each mated pair outward before pulling the halves apart. The existing louvers sit above the opening. An open-edge gland at the hatch lets the wires lift out sideways. Carry the moving leads along the limb and use the upper tunnel relief where a roll lead crosses the can. The routing check must prove that the leads lift out through open edges with their connectors attached. Terminal backs, slack loops, clip retention, strain relief, gland seals and live current rise remain stage-two checks. The mock-up uses the 12 AWG XT60U body size as a gauge. Qualify the real connector pair for the RS06 design case of 36.4 A peak for 4–5 seconds and the installed temperature before adopting it. [Pocket close-up](pocket.png) · [Connector drawing](https://static.chipdip.ru/lib/802/DOC059802191.pdf#page=1) · [US catalogue](https://www.tme.com/us/en-us/details/xt60u-f/dc-power-connectors/amass/) · [Motor current basis](../../../../electronics/ACTUATORS.md#current-at-one-motor-port-2026-12-06)

**Swap envelope.** The E body sets a 45.5 mm roll window radius with a nominal 1.5 mm assembly allowance. The wider RS06 rib has about 1.34 mm at the window. The RS06 motor is 50.5 mm deep and its back leaves roughly 1.6 mm to the tunnel end. With a 1 mm running gap at the same output plane, nominal depth is limited to about 51.1 mm. Both current motors fit with their own cradles and retain the same roll output plane. A larger motor can use the same attachment if its motor, pilot, leads and torque meet the envelope and load limits. Beyond it, change the local liner and, if necessary, the replaceable end wall. A roll-only RS02 swap leaves the RS06 pitch and knee parts in place. A pitch or knee model change still needs its own limb-side fit and motion check.

Changing between RS02 and RS06 also changes the breakout6 fuse from 20 A to 40 A or back. The stage-one hatch checks cover the harness disconnect. A direct puller path to the fuse with the main covers fitted depends on the final PCB placement. Until that path is confirmed, use the lower service access for a fuse-class change.

## Cost for one to five robots

USD, rounded planning estimates. Each cell shows the order total and the cost per robot. These are pre-pocket estimates. The structure includes the walls, stops, load-carrying sheets and spine, plus their basic hardware. It excludes ordinary skin panels, motors, bearings, existing cradles, electronics, freight and in-house assembly labor. The last row adds the new service hardware so its effect on savings is visible.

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

| Pocketed revision, order totals | 1 set | 2 sets | 5 sets |
|---|---:|---:|---:|
| Added to continuous-profile revision | $65–115 | $100–175 | $205–355 |
| Structure plus pocket and carrier changes | $366–461 | $596–738 | $1,286–1,569 |

The pocketed revision adds a planning allowance of $30–55 per batch for CAM and fitted-datum checks, plus $35–60 per set for the two wall back reliefs, pocket cleanup, cradle reliefs, and the larger stock and 7075 premium for the stops and carriers. This uses the same $65/hour proxy and about 18–30 minutes of added cutting and gauging per set. The new features use the accessible end faces. The added estimate is **$65–115 for one set, $100–175 for two, or $205–355 for five**, above the previous continuous-profile rows. It excludes rework or replacement of already-fabricated housings and carriers. The fitted clamp check and shop minimums are the main price uncertainties. Before the M5 compression lands, the pocketed walls and stops added about 49 g of aluminum per frame in the CAD comparison. The clearance cut lightens the housings, while the thicker fingers and denser 7075 add mass at the carriers.

The bumper option uses the stop’s existing outer-face setup. Allow 15–25 minutes of CAM once and 6–10 minutes per set to mill, drill and tap the eight seats. At $65/hour plus a $3–6 allowance for eight screw, washer and spacer sets, that adds about $26–44 for one robot, $36–61 for two or $66–112 for five. This is a planning estimate before shop minimums. TPU feedstock is about $0.04 per robot.

**How the estimate was made.** For each wall, SolidCraft supplied the net solid volume. Stock is the smallest practical rectangular blank with edge and thickness allowance. Removing a protruding stop cuts the amount of stock the shop has to buy and clear. Blank and removed volume per piece are below.

| Wall | Blank, mm | Blank / removed, cm³ | Setups |
|---|---:|---:|---:|
| D, one design | 202 × 103 × 50.8 | 1,057 / 948 | 4 |
| E, front and rear | 116 × 92 × 50.8 and 104 × 92 × 50.8 | 542 / 451 and 486 / 401 | 4 each for the estimate |
| Current front and rear | 116 × 80 × 15.875 and 104 × 80 × 12.7 | 147 / 71 and 106 / 42 | ±X faces and ±Z lap drills |
| Separate roll stop | 66 × 48 × 31.75 | 101 / 74 | 4 tool directions. Prior pair price used below. |

The estimate adds a one-time $5 per design plus $2.10 per setup. Then add $0.036/cm³ for stock and $65/hour for machining. Cycle time assumes 25 cm³/min effective roughing, two minutes of handling per setup, and 12 minutes of finish passes and holes on each thick wall or five minutes on each plate wall. These are planning inputs. The change in cut directions and the one-time charges are based on how machinists price programming, setups and production. [CNC cost and shop-rate guide](https://www.dfma.com/resources/machining-cost-estimator.asp) · [CNC design and setup guide](https://www.xometry.com/resources/machining/cnc-machining-cost-reduction/) · [6061 plate prices](https://www.materialpricebook.com/prices/aluminum/6061-t651/plate)

The project's prior JLCCNC data anchor the estimate. Two plate walls were $56.20 at one set. The aluminum stop pair was $85.84, with $11.33 engineering on the single-piece quote. The rear integral-stop E wall was $72.15 and the front needed manual review. For quantities above one set, the estimate amortizes the stop engineering charge once and allows $74.51 per set for the two stops. The sheet package carries $30 per batch for cut programs, plus $44 per E set for cutting, bends and taps. D carries $36 for sheet work and $15 for joining. Structural hardware is $12 per baseline or $15 with separate stops. The local disconnects are a $55/set allowance for twelve power pairs, four CAN pairs, four printed caps, clamps and seals, and wire and sleeves. The previous quote for four CNC RS06 cradles was about $356, separate from the structure. The pocketed revision's added estimate includes machining the housing changes while making those parts. [Existing E and stop price records](../chassis_e/COST-VARIANTS.md#jlccnc-instant-quotes-2026-12-09) · [Cradle price records](../legs_cnc/REPORT.md) · [JLCCNC pricing method](https://jlccnc.com/blog/instant-cnc-quotation)

Expect order totals to vary by roughly ±30% before drawings and fits are quoted. Confidence is medium in the direction of savings against new D frames and low in a meaningful price difference against current E. A machined roll-stop pair absorbs nearly all of the E wall saving. The hatch makes service local, at a real cost in parts and wiring operations.

## Owner decisions and validation

- **Recommended** — Proceed with plate walls, aluminum stops and local disconnect pockets. Prove one corner's harness, stop and repeat mounting before releasing the chassis. Prefer a straight axial tool and a standard screw over a special head or a trapped fitting.
- **Fewer connectors and lower cost** — Use the same plate structure with continuous harnesses and access through E's removable belly. Save about $55 per set and eliminate twelve extra mated power pairs. Servicing a limb then requires handling the shared belly and its fan.

The E model keeps the outer roof, T-tracks, head, packs, upright PDN2, breakout envelopes and fan openings in place. The legacy layout study found that its low end-frame breakout carrier intersected the inward-rolled thigh. E uses the inboard end bays instead. The latest breakout6 PCB is 96.05 × 67.1 mm. Verify the end bays with that PCB revision, the PDN2 top-link clearance and the final harness routing before detail release. [Legacy layout study](../delegate/layout2/report.md) · [E packaging limits](../chassis_e/NOTES.md#open-items-and-limits) · [Current breakout6 dimensions](../../../../electronics/pdn/breakout6/placement_notes.md)

The seven machined pieces rebuilt as closed solids in SolidCraft 0.55.0. The floor clears all sixteen underside service gauges, including the link plug and the auxiliary fuse puller. The minimum gap at the floor is 0.40 mm. The board, pack and fan placements remain in their original positions. [Floor-section checks](sculpt-loads.json)

The assembled structure clears the checked covers, rails, packs, boards and fans. Both housings seat in the same wall pockets. The one-piece top seats on both walls and the rear tunnel with no overlap. Its only collision in the installed package is the E-stop bezel against the lid, whose opening has not yet moved to the new switch position. [One-piece fit](one-piece-fit.json) The sixteen harness-pair pull gauges and the straight tool, washer and head paths at all eight hip screws also clear. The nominal M6 tips and their allowance clear the checked parts on the inside of the walls. In native CAD the front-right carrier clears the stop and pads through the commanded ±60° range, touches the unloaded pads from ±61.1° and meets the metal lands at ±62° in the 0.1° end sweeps. The tolerance stack, flexible leads, preload verification and repeated impacts remain open. [Fit and roll travel](clearance.json)

The revised front-right RS06 withdrawal uses −50° roll, 30° pitch and −60° knee. The nominal minimum outside the separating housing back is **1.09 mm** from the motor to the wall. The tunnel gap is **1.11 mm**, the housing-to-stop gap is **1.20 mm**, and the carrier clears the brow by **2.86 mm**. The closest pad gap is **2.60 mm**. Native CAD checked the 6.6 mm axial release and 100 mm sideways pull at 0.5 mm and 2 mm steps. The front-right screw and washer path is clear at neutral. At −50° the upper washer path intersects the carrier, so remove both screws and washers before turning to the service pose. [Current withdrawal results](clearance.json) · [Screw and washer checks](m6-study-results.json)

Run `python3 scratch/frame-slice/model.py` and `python3 scratch/frame-slice/check.py` from `tinfox/solidcraft` to regenerate the renders and clearance results. Run `../.venv/bin/python scratch/frame-slice/sculpt_loads.py` for the load, stiffness and floor-service calculations. Run `python3 scratch/frame-slice/bumper_loads.py` for the bumper comparison. The rounded-edge recipes supply the reference geometry for the comparison.

Run `OPENBLAS_NUM_THREADS=1 ../.venv/bin/python -B scratch/frame-slice/top_study.py` for the top beam and wall calculations. Append `fit` to check the bent, braced and wall-thickness gauges against the assembled package. [Top review results](top-study-results.json)

Run `../.venv/bin/python scratch/frame-slice/thin_sections.py` for the measurements and plan figure, and `../.venv/bin/python scratch/frame-slice/limb_attach.py` for the numbered attachment figure. The measurement comparison also uses the archived Flow solids in `cad/`.

The browser models show the recessed M6 cradle screws, the flared walls and the stationary bumper cartridges. [Frame model](view/frame.glb) · [Inside the covers](view/inside-covers.glb)
