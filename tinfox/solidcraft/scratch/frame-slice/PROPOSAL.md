# Tinfox frame slicing and motor service

**Keep the spine and floor continuous. Use two plate end walls, two identical bolt-on aluminum roll stops, and a two-bolt bearing cradle with inset ears at each corner.** Put a small harness hatch next to each limb. A roll motor change then starts by removing that limb and finishes on the bench. The two battery packs lift off for electrical isolation. The dock, covers, boards, and structure stay assembled.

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

![Exploded frame showing the end walls, stops, deck, spine, floor and one cradle](exploded.png)

| Fabricated piece | Qty per robot | Stock and operations |
|---|---:|---|
| Front and rear end walls | 1 each | 6061-T6/T651 with the same hip features on both designs. Finish the front to 16.0 mm and the rear to 15.5 mm from ¾-inch plate, with the extra stock toward the body. Mill the profile and locating pockets from the end. Round the reverse face and drill each lap along its normal. |
| Roll stop | 2 identical | 7075-T651, nominal 2-inch plate to include the 38.87 mm axial span and facing allowance. Use the front and back for the profile, M4 seats and integral locating key. Mill the fin cheeks from the two sides. The front part turns 180° at the rear. Two M4 × 35 screws and hardened washers per stop. |
| Floor and upper deck | 1 each | ⅛-inch 6061 sheet per the E model. Cut the outlines and holes flat. The deck needs two brake bends and both parts need normal-axis post-operations. Keep the 3.2 mm bend callout as a CAD value until the fabricator confirms tooling and temper. |
| Spine plate | 1 | ¼-inch 6061 plate. Cut the profile and holes flat, tap from above, then ream the locating holes through the matched wall and deck tongue. |
| Local hatch | 4 identical caps | Printed ASA for splash and abrasion protection. One open 60 × 30 mm service opening per corner, with a split elastomer cable gland, plug retention and two standard M3 screws. The concept model contains the opening, cap and plug envelopes. |
| Roll cradle | 4 installed | Motor-specific 6061 housing and retainer, one of each per limb. Both housings get the same integral keys under their ears. Allow a 116 × 110 × 32 mm blank for the housing, milled from both ends with axial boring for the bearing seat. The retainer is turned from nominal Ø4-inch × ½-inch stock, then spot-faced and drilled axially. The cradle also carries its existing metal bearing spacers and journal clamp washer. |

The structural package has seven pieces instead of E's five. Four more M4 screws attach the stops. The main plate joints keep their four screws and two locating dowels apiece. At each lap, a plate overlaps the top or bottom edge of the wall, so the dowels can take shear across a broad face. Front and rear use the same wall machining strategy. A single wall shape adds a spacer at the front or puts the front spine post in the rear pack space. Keep the tension and compression path through the spine, deck and floor, with no splices between the end walls. The printed covers carry equipment and close the air path.

### Continuous profiles and cutter access

![Full spine noses, rounded deck transitions and the floor's rounded service tab](edges.png)

Each end wall has one concave side between its rounded ends. Two long arcs share a tangent at hip height, so the front lid shoulder flows into the floor lap without an intermediate lobe. The end rounds are R9. At the front, the flat lap extends to 16.25 mm from center and the lid relief extends to 25.5 mm. A continuous round into this nearly vertical sweep has about 9.25 mm of room. At the floor, the M4 land and the motor opening set the limit. A round several wall thicknesses in size would require changing those interfaces. The wall outline remains 45 mm wide at hip height. The recesses sit inside the existing outline.

Both walls gain material inboard to recover the stiffness lost to the pockets. The backs have open circular reliefs for the tunnel tips and a shallow step for the front logic envelope. The mating faces and lap holes stay on their original datums. The four brake-resistor taps keep their Y and Z positions on the front wall's new inner face, 2 mm inboard of the Web revision. The prior model carries a mounting land only, and the resistor body remains to be checked. The floor's side rails remain broad across the service openings. The deck and floor use R16 rear corners, and their smaller transitions use R12, R8 and R4 as space allows. The spine has a shallow crowned front end and a tangent rear relief for the power button. Both keep a wider flat land around the fixed screws and dowels. [Master profiles](sculpt_profiles.py)

| Part | Profile and cutter access |
|---|---|
| Spine | Route the waisted outline, crowned nose and power-button relief in XY. Run an R0.8 edge cutter from ±Z. |
| End walls | Mill the profile and pockets from +X. A standard Ø2 mm end mill can finish the ear pocket at 5.5 mm depth and R1.2. A Ø4 mm end mill can finish the stop pocket at 7.5 mm depth and R2. Use R0.8 on both perimeter rims from ±X in part coordinates. The pocket-free side, R48.1 tunnel reliefs, and front logic step are accessible from −X. The logic step is open at the top. Drill the laps from ±Z. |
| Deck | Blend the joggle's foot into the blank with tangent R4 returns. Round both lips of the existing battery-wire exit, keeping its R4.25 cable seat. Run R0.8 on the two exposed outline faces while flat, then form the two bends. |
| Floor | Use a full R4 end on the tab between the harness exits and R4 tangent returns at their mouths. Use R0.8 from ±Z on the outline and service windows. The link and post windows leave at least 3 mm between them in plan, which retains at least 1.4 mm of flat material after two rounds. |
| Stops | Use R5 into the working wings, R0.45 on their plan tips and R0.4 on the forward rim from +X. Cut the open R3 cheek roots and profile the locating key from −X. The ±10° working planes retain 11.0 mm of flat axial contact. |

The previous Flow revision weighed 1.061 kg in CAD. The web revision changes the stock profiles and local cutouts within the existing manufacturing routes. The shop can reach the specified rounds and profiles with straight tools. A controlled back-face round takes a flip or an accessible fixture. The roll stop retains its existing cutter directions.

![Wall outline and roll-stop wing and root rounds](wall-stop.png)

![The revised frame inside the translucent compact E covers and pack envelopes](inside-covers.png)

### Load path and limits

In a 17 kg stance, four equally loaded feet carry about 42 N each. A diagonal pair carries about 83 N each at the same weight. The chassis and leg studies set the severe load at twice the 250 N operating normal force per foot. That gives 500 N vertical and up to 300 N horizontal by friction, with a coefficient of 0.6. The two feet at an end can each see that load. The load on an individual cradle comes from its own foot. [Operating and severe loads](../report-phase2-draft.md#load-cases-as-finally-used) · [Chassis E wall check](../chassis_e/cost/checks.py) Loads pass from the shin and knee bearings into the thigh, through the pitch carrier and the two 6810 roll bearings, then from the roll housing ears into the end wall, spine and floor. The crank and pushrod drive the shin, with the knee stator reacting torque into the thigh. RS02 is rated 6 N·m and 17 N·m peak. RS06 is rated 11 N·m and 36 N·m peak at each joint.

At 33.8 N·m the M5 pocketed body twists an estimated **1.86°**, versus 1.86° for Web and a 2.01° target. The model uses the clearanced wall sections and treats the pockets as voids. It credits neither the seated keys nor the covers with torsional stiffness. [Body twist model](../chassis_e/cost/torsion.py) · [Current load and floor checks](sculpt-loads.json)

The roll shaft keeps its Ø50 journal, two Ø65 seats and 14 mm bearing center spacing. A 50 × 66 × 8 mm crossed-roller cartridge needs its own Ø66 shoulder, journal clamp and retainer. The previous cartridge occupied X = 180.3–188.3 mm. The two 6810s span X = 173.8–194.8 mm, extending 6.5 mm to either side. The cartridge does not fit the present housing and retainer. A redesigned module could retain the output plane and ear footprint, but the bearing substitution brings no benefit to the wall joint. Keep the two standard 6810s. [Bearing alternatives](../../../design/hip-roll-bearing-options.md) · [Current roll assembly](../../INTERFACES.md)

### Inset cradle ears and stop

Each housing has two integral keys 50 mm apart. The 5.5 mm recesses are open to the outside wall face. The shaped throat preserves the M5 tapped land and the full-width ends take vertical shear. The paired side faces carry roll torque and transverse shear in bearing. The fitted floor of each recess and the existing shoulder take compression from overturning, while the two M5 screws maintain clamp. The matching ear corners clear the cutter blends. The CAD allows 0.04 mm lateral clearance per side. Detail the key height and pocket depth from the same wall datum and finish them together so the inward compression toe bears as well as the shoulder. The RS02 and RS06 versions have the same keys and screw centers at |Y| = 15 mm and Z = ±25 mm. The Ø8 sleeves duplicate the pocket location. Their holes serve as clamp clearances for two ISO 4762 M5 × 35 class 12.9 screws, with ISO 7093-1 Ø15 × 1.2 mm hardened steel washers. The M5 taps are through-drilled from the wall face at the original centers. Use at least 14.5 mm of full engagement. Both conforming fastener types are standard catalogue hardware. [M5 × 35 screw listing](https://www.unbrakousa.com/details/item?itemID=115292) · [Washer dimensions](https://www.fasteners.eu/standards/iso/7093/) A straight-cut R3 relief between the ears clears the fixed stop through the deeper withdrawal. It reaches Z = ±15.4 mm, just beyond the stop cheek tangency, and keeps the housing wall at least 1.20 mm away from the wing tips. Mill the relief from the wall-facing end, outside the bearing and motor seats.

The stop remains a separate part and has its own 13 × 25 mm key in a 7.5 mm blind recess. The pocket sides and ends carry the stop hit while two M4s clamp it to the wall. The earlier two-Ø6 pin option gave about 3.00 kN to a pin in the motor-only case and about 6.98 kN in the severe paired case against a roughly 6.12 kN local stop ligament capacity. Its screws had only 1.21× margin at the original head seat in the motor-only case. The pocket spreads load over a larger area. It makes the stop pins redundant and retains more material around the screw lands. The dowels in the structural top and floor laps remain. [Prior pin and bearing study](../frame-slice-limb/PROPOSAL.md)

### Cradle screw tension at the severe case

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

### Can the roll stop be printed?

**Use 7075-T651 aluminum for the operating stop and its mating carrier.** A print is suitable for fit checks and slow, unloaded bench assembly. The pocket carries shear into the end wall, but the wing on the stop still bends as the carrier finger presses on it. The revised finger grows from the former 13.7 mm² pad to 39.1 mm² nominal. Its working radial band is 47.65–51.20 mm and its root is 33° wide. The study checks 75% effective face contact to account for bedding. Inspect the actual contact patch because curved edges or misalignment can concentrate pressure further.

| Case | Force at one finger | Average contact pressure at 75% effective area |
|---|---:|---:|
| RS06 at twice peak, 72 N·m | 1.53 kN | 52 MPa |
| 500 N vertical / 300 N side per foot at the limit | 3.54 kN | 121 MPa |
| Same severe foot case plus 36 N·m into the limit | 4.31 kN | 147 MPa |
| Prior high-speed stop impacts, about 13–24 rad/s | 6.4–10 kN | 218–341 MPa |

The earlier 6061 carrier finger screened at about 120 MPa root bending under motor-only load and exceeded its yield screen under severe foot loading. The widened 7075 carrier now screens at 258 MPa in the worst static combination. A 3-inch 7075-T651 carrier blank has a 420 MPa published minimum yield, giving 1.63×. The 2-inch stop stock has a 462 MPa minimum yield. The stop's wing screens at 75 MPa. Against the 181 MPa conservative contact screen used above, the worst static finger pressure has 1.23× margin. The earlier impact range implies roughly 384–599 MPa at the new carrier root if the same force reaches it. The top of that range exceeds even the specified 7075 minimum. The previous dynamics are a warning bound and do not predict the revised contact stiffness. Impact endurance and survival above the static cases still need a controlled test. [7075 plate minimums](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1010/Kaiser_Aluminum_Sheet___Plate.pdf#page=21) · [Prior impact study](../roll_actuator/REPORT.md)

| Printed material and process | Published coupon strength | Heat deflection temperature |
|---|---|---|
| PETG HF, filament | 64 MPa XY flexural, 34 MPa XY and 23 MPa Z tensile | 69 °C at 0.45 MPa |
| ASA, filament | 65 MPa XY flexural, 41 kJ/m² XY unnotched impact | 100 °C at 0.45 MPa |
| PA12, HP Multi Jet Fusion | 48 MPa tensile | 175 °C at 0.45 MPa, 95 °C at 1.82 MPa |
| PAHT-CF, filament | 125 MPa XY flexural, 22.8 kJ/m² XY notched impact | 194 °C at 0.45 MPa |
| PET-CF, filament | 131 MPa XY flexural, 36 kJ/m² XY unnotched impact | 205 °C at 0.45 MPa |

The coupon strengths above are different test modes from the local face pressure and give no qualified compressive, cyclic or hot bearing allowables. Even the carbon-filled options only give a rough 1.7× coupon flexural comparison at the 75 MPa wing stress. PETG and ASA fall below it. The temperature at the stop is unmeasured. At a 60 °C review case, PETG has only 9 °C to its low-load heat-deflection result. ASA and the nylon or carbon-filled grades have more room in that test. The loaded seat can creep below that temperature and nylon moisture conditioning changes its properties. [Printed filament test data](https://cdn1.bambulab.com/filament/filament-guide/wksdyyzd8n9/filament-guide-en.pdf#page=1) · [PETG HF directions](https://store.bblcdn.com/3a230e260a3a47c2b0db0156e07eef91.pdf) · [PAHT-CF notched impact data](https://store.bblcdn.eu/s8/default/91dea87af3414d878a0696d2c51b98f7/Bambu_PAHT-CF_Technical_Data_Sheet_V2.pdf#page=2) · [HP PA12 test data](https://hp3dprint.eu/downloads/HPPA12Datasheet.pdf#page=2)

For a filament fit prototype, print with the wall-facing YZ plane parallel to the bed so the finger load and the pocket reactions act mainly along the layers. The wing root still sees interlayer peel from the offset hit. Use metal compression sleeves from the screw head washers to the wall seat so the M4 preload bypasses the polymer. A failed wing could drop fragments into the carrier or allow the limb to overtravel and damage the harness, housing or wall. A sacrificial production stop would need to retain its fragments and have an independent travel limit. There is no such backup in this assembly.

### Keep the bolted and dowelled top

Use the two-piece spine and deck so the spine can lift out without moving the dock or PDN2. In the comparison before adding the inset pockets, the two-piece top weighed 0.258 kg and gave 1.86° of body twist at 33.8 N·m. Making its overlap perfectly rigid gave 1.84°. A folded 5052 top saves 41 g and estimates 1.83° with its longitudinal returns, or 2.00° without them. Downward returns hit the logic envelope. Upward returns have only 0.11 mm to the lid against a ±0.38 mm bend-to-edge tolerance. A machined stepped top gives an ideal 1.61°, weighs 0.393 kg, and was estimated at $135–175 for one set versus $55–78 for the two-piece top. A closed-cell skin gives 0.012° in an ideal skin-only calculation, adds at least 0.38 kg and needs changes to the airflow and service layout. The bolted pair fits the existing package. Its short crowned spine tip ends at X = 173.8 mm, leaving 0.287 mm to the brow in the nominal assembly. The longer preliminary crown overlapped the brow. [Top stiffness model](../chassis_e/cost/torsion.py) · [Bend tolerance](https://sendcutsend.com/services/cnc-bending/)

## Thin sections

Two threaded spine holes broke open into the rear outline on the Flow model. The front spine dowel had 0.54 mm of metal beside it at mid-thickness and about 0.02 mm near either rounded face. The revised spine encloses the rear holes and adds land around the front pattern. The front dowel now has 1.45 mm at mid-thickness and about 0.81 mm at the tightest sampled point on the rounded lip. The latter remains the section to watch. The 37.40 mm spine waist and the two 45.00 mm wall waists have ample section in these load cases.

![Plan views and thin-section dimensions for the floor, deck, spine, walls and stop](thin-sections.png)

The measurement ledger covers the original Flow solids and the Web corrections to the outlines, laps and service openings. The new joint recesses have separate section and load checks above. It includes every opening pair in each section, every opening to the outside, and the measured necks. Coordinates are in the part's own axes. The station identifies the cut plane, including the wall laps drilled at right angles to the main profile and the stepped seats on the wall and stop. Plate thickness, edge-to-edge width, hole-center distance and the diameter basis appear in separate columns. Face widths are reported at stated stations just inside the face. The integrated dowel check samples closer to the fillet ends. [Measurement ledger](thin-sections.csv) · [Load calculations](sculpt-loads.json)

Xometry's general CNC guide gives 0.794 mm as a minimum wall width. SendCutSend recommends about one-eighth of wall height for milling and uses half the stock thickness, 1.59 mm here, as a baseline for laser-cut bridges in ⅛-inch sheet. Local rounded lips are checked separately from full-depth cut bridges. These are manufacturing screens, with supplier approval still needed for the tight spots. NASA RP-1228 measures edge distance from the hole center using the nominal fastener diameter, with 1.5 diameters as the minimum and two as the target. The ledger also shows the ratio to the actual cut diameter. The clamp-only screws and dowel-supported laps need a load check when their rounded lips fall short of the geometric screen. [CNC wall-width guide](https://www.xometry.com/resources/machining/cnc-machining-thin-walls/) · [Milling support guidance](https://sendcutsend.com/guidelines/cnc-machining/) · [⅛-inch sheet bridge guidance](https://sendcutsend.com/blog/basic-tolerances-and-cut-feature-relationships/) · [NASA fastener edge-distance guidance](https://ntrs.nasa.gov/api/citations/19900009424/downloads/19900009424.pdf#page=25)

| Location | Stock t | Change or judgment |
|---|---:|---|
| Spine at the tongue joint | 6.35 mm | Both rear M4 taps now have 5.35 mm to the edge at mid-thickness. The rounded power-button relief preserves the space at the center. |
| Spine front post | 6.35 mm | The outer screw centers now sit 6.23 mm from the edge at mid-thickness, compared with 3.86 mm. The front dowel lip and the approximately 1.08 mm screw-to-dowel webs remain borderline. |
| Deck tongue and rear dowel | 3.175 mm | The forward tongue screws gain 3.05 mm of edge distance. The rear dowel has 1.35 mm at the sampled face and remains borderline. |
| Floor tool windows and tabs | 3.175 mm | The brake-fuse web next to its standoff grows from 1.68 to 2.92 mm at the face. The battery-minus window leaves 3.26 mm to the nearby standoff, up from 1.76 mm. The tab grows from 8 to 10 mm. The standoff on the far side of harness exit B remains borderline at 1.75 mm at the face. Its plug gauge limits further growth into the opening. |
| Wall laps and pockets | 16.0 mm front / 15.5 mm rear | The brake-resistor taps stop short of the ear pockets. At least 8.2 mm of wall remains behind an ear pocket even where it faces a tunnel relief, and 8.0 mm behind the stop pocket. The 0.95–0.96 mm lap-dowel lips and short edge distances of the outer lap taps remain flagged. |
| Brow mounts and stop | 16.0 mm nominal wall / 11.4 mm stop wings and 31.45 mm axial rib | The brow taps sit 4.40 mm below the top edge. The stop has a 12 mm rib and 1.52 mm at the lip of its head recess. Both retain their fixed locations and need the load checks below. |

For the Web revision, 500 N vertical and 300 N side load per foot gave about 31 MPa combined nominal wall bending. Its vertical case gave about 0.019 mm and 0.008 mm estimated deflection at the front and rear. The ear pockets redistribute the local bearing loads. Their individual faces are checked above. The normal foot loads go through the wall and the lap joints. The small floor webs around cables and fuse tools carry no concentrated foot load.

At 33.8 N·m, the prior Web revision twisted an estimated 1.86°. The front spine dowel is the limiting lap section after slip. With the earlier dry-clamp assumptions of 3.75 kN per screw and friction coefficient 0.20, its two shear planes see about 122 MPa against a 139 MPa nominal shear-yield screen. With no clamp friction that rises to about 207 MPa. Maintaining preload matters here. The new stop and its pocket are checked separately above.

For handling, a 50 N pull normal to the end of the floor tab gives about 49 MPa at its root. The same load at the PDN2 ear gives about 40 MPa. The belly covers the narrower internal floor bridges. A 50 N bump at the lidar gives roughly 23 MPa in the brow's short edge ligament. Its original M4 × 12 brow screws would cross the vertical top screws in the CAD stack. The Web proposal uses M4 × 10 at the two occupied brow holes, leaving nominally 4 mm of engagement and 0.35 mm screw-to-screw separation. Confirm the actual grip and the marked edge distances on the manufactured parts. [Prior brow design load](../chassis_e/neck/REPORT.md)

## How a limb attaches

[Open the interactive exploded view of the front corner](view/limb.html). Select a part to see where it belongs and whether it stays fixed to the body or turns with the limb. Open the page from the same local preview as the frame models so it can load the adjacent part files.

![Exploded roll joint with numbered callouts for the inset ears and separate stop](limb-attach.png)

Two M5 screws pass through the cradle's ears and fasten it to the end wall. The ears fit into shallow pockets that locate the cradle and spread the sideways load into the wall. The roll motor's outer case stays fixed in the cradle, and the retainer holds the bearings in place. The two bearings support the carrier journal, with their outer rings fixed and their inner rings free to turn. Six M4 screws fasten the journal to the roll motor's spinning output disc. The journal and carrier turn together, carrying the hip-pitch motor, thigh and knee with them. The cross-shaped roll stop is a separate piece bolted to the end wall with two other M4 screws. At either travel limit, a tab on the rotating carrier meets the stop.

## Swapping one limb motor

![Front-right limb moved sideways with the packs, boards and shell in place](service.png)

1. Support the robot and put the limb in the neutral-roll stance pose used for the clearance check. Shut down and slide both packs out to isolate power. Leave the pack sleds, boards and skin attached. Remove the affected corner's hatch with a 2.5 mm hex key.
2. Draw the three power pairs and one CAN pair outward on their pigtail slack, then separate them outside the hatch. The pair of signal wires runs to the logic board and through that limb's motor chain. The board-side XT30(2+2) outlets keep their original three separate fused power circuits. The current breakout's two signal positions are unconnected, so CAN bypasses the breakout PCB. Release the local split gland and park the body-side leads. [Breakout wiring and fuse ratings](../../../../electronics/pdn/breakout6/placement_notes.md)
3. With a straight 4 mm hex driver, remove both leg M5 screws from the end of the robot. Support the limb, move it straight toward that end by 6.6 mm to clear the 5.5 mm keys, then slide it sideways. The motor and bearing cradle leave with the limb. The mechanical stop stays on the chassis.
4. On the bench, release the journal and stator screws as above. Replace the motor and use its matching cradle if its pattern differs. Seat both ears in their pockets, bring the two clamp screws to verified preload, reconnect the marked leads, verify the installed fuse, and check joint zero and direction before returning it to load.

![One roll motor withdrawing axially from its cradle on the bench](motor.png)

Resume operation after verifying the two M5 cradle screws are at the specified preload. On the bench the cradle and both bearings stay with the limb.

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
- **Stiffer body** — Retain a ¾-inch web between the motor windows while machining the laps to the same section as the ½-inch walls. The earlier calculation gives about 1.5° at the same torsion load. This adds a back-face setup. Use it if the measured twist or target roll-control gains call for it. [Thicker-wall estimate](../chassis_e/COST-VARIANTS.md)

The E model keeps the outer roof, T-tracks, head, packs, upright PDN2, breakout envelopes and fan openings in place. The legacy layout study found that its low end-frame breakout carrier intersected the inward-rolled thigh. E uses the inboard end bays instead. The latest breakout6 PCB is 96.05 × 67.1 mm. Verify the end bays with that PCB revision, the PDN2 top-link clearance and the final harness routing before detail release. [Legacy layout study](../delegate/layout2/report.md) · [E packaging limits](../chassis_e/NOTES.md#open-items-and-limits) · [Current breakout6 dimensions](../../../../electronics/pdn/breakout6/placement_notes.md)

The seven machined pieces rebuilt as closed solids in SolidCraft 0.55.0. The floor clears all sixteen underside service gauges, including the link plug and the auxiliary fuse puller. The minimum gap at the floor is 0.40 mm. The board, pack and fan placements remain in their original positions. [Floor-section checks](sculpt-loads.json)

The assembled structure clears the checked covers, rails, packs, boards and fans. Both housings seat in the same wall pockets. The deck and spine share a mating plane at Z = 67.75 mm. A section check resolved that contact after the interference tool could not classify the coincident faces. The sixteen harness-pair pull gauges and the straight tool, washer and head paths at all eight hip screws also clear. The M5 tips fit on the inside of the walls. The front-right carrier contacts the mechanical stop at the two modeled limits, −62° and +62°, in a 4°-step sweep. The tolerance stack, flexible leads, preload verification and repeated impacts remain open.

At neutral roll, the front-right RS06 assembly clears the stop by **1.00 mm** during the 6.6 mm axial pull and the following 100 mm sideways sweep. The motor clears the tunnel by **1.11 mm**. The small gap from the keys to their mating recess during the initial pull is intentional. The axial sweep uses 0.5 mm steps and the sideways sweep uses 2 mm steps. The RS02 housing also clears the stop by 1.00 mm at the 6.6 mm handoff position. [SolidCraft clearance and motion results](clearance.json)

Run `python3 scratch/frame-slice/model.py` and `python3 scratch/frame-slice/check.py` from `tinfox/solidcraft` to regenerate the renders and clearance results. Run `../.venv/bin/python scratch/frame-slice/sculpt_loads.py` for the load, stiffness and floor-service calculations. The rounded-edge recipes supply the reference geometry for the comparison.

Run `../.venv/bin/python scratch/frame-slice/thin_sections.py` for the measurements and plan figure, and `../.venv/bin/python scratch/frame-slice/limb_attach.py` for the numbered attachment figure. The measurement comparison also uses the archived Flow solids in `cad/`.

The browser models show the M5 cradle joint and its revised compression lands. [Frame model](view/frame.glb) · [Inside the covers](view/inside-covers.glb)
