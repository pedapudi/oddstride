# Chassis D manufacturing and assembly study

The body keeps the roll-centred skin, rear pack overhang, Z112 rectangular bay and full-length pan. The short collar seats the lidar at Z121.29. The normal horizontal scan is Z142.79, 2 mm above the packs. There is no forward head extension.

## Fabrication

The roll housings load the original two end-frame faces. The two frame joints load an internal 50 × 24 × 2.5 mm section made from a brake hat and a folded closure in 5052-H32. Two straight seams close the section. Locate the seam on the factory fixture and join it before robot assembly. The formed rear bridge reaches under both rails and carries their loads to the hat and end frame. The spine also carries the board rack and provides the clamp datum for the core heat spreader. The stock front frame pad carries the optical mount. The upper skin and pan carry enclosure and service loads.

The donor frames retain their hip pads, roll stops and sleeve patterns. Add four M4 holes with flat counterbores and two dowel bores per frame from straight X-normal setups. The frame screws drive from outside. The folded end tabs carry captive nuts installed before closing the beam. Locating dowels place the closure against the frame faces. The sheet blanks use standard brakes and R3 inside bends. The bridging and end-tab views show nominal formed surfaces. Release drawings need supplier bend deduction, reliefs and the joint process.

The following mass and cost allowances exclude packs, boards, motors and the reusable camera fascia. The same scope was used for the 12-piece, 48-screw baseline.

| Fabricated part | Quantity | Process | CAD mass each | Print hours each | Estimated cost |
| --- | ---: | --- | ---: | ---: | ---: |
| End frame | 2 | Retain CNC geometry, drill and spotface centre | 333 g | — | $116 each new, or $8 each to rework |
| Spine hat | 1 | Cut and brake 2.5 mm 5052 | 147 g | — | $30 |
| Spine closure | 1 | Cut and brake 2.5 mm 5052 | 102 g | — | $26 |
| Pack bridge | 1 | Cut and brake 3.175 mm 5052 | 96 g | — | $24 |
| Twin receiver | 1 | PETG-CF | 41 g | 1.8 | $3 |
| Board rack and PDN guide | 1 | PETG-CF | 57 g | 2.5 | $4 |
| Upper tube cover | 1 | PETG-CF | 200 g | 8.8 | $12 |
| Bay shell | 1 | PETG-CF | 133 g | 5.8 | $7 |
| Bay lid | 1 | PETG-CF | 69 g | 3.0 | $4 |
| Short collar and head mount | 1 | PETG-CF | 365 g | 16.0 | $17 |
| Full lower pan | 1 | PETG-CF | 282 g | 12.3 | $14 |

The CAD total is 2.156 kg of fabricated geometry, against 2.75 kg for today's reference body and 3.86 kg for the rejected integrated head. The nominal print budget is 50 hours at 6.5 mm³/s plus 30% for travel and support. The print estimates use $34/kg, 15% extra material and $0.35 per machine hour.

Allow $14 for the beam seam and $14 for common hardware and inserts. The estimate is about $400 before freight, or about $185 incremental when reworking the existing frames. The comparable Frame B budget is about $366 before freight using the owner's $107.80 frame quote, $52 for the deck and floor, $82 for printed parts, and $16 for body hardware. The quoted $65.70 block job and $25 shipping give a separate CNC reference. These are batch-of-one budgets. The sheet bends and seam still need a fresh quote.

Use 2.4 mm or thicker print walls and a hardened nozzle. Print the receiver flat, with layers parallel to the rail beam. Print the pan on its largest parting rim with local supports beneath the deep shelves as needed. Print the upper cover on its open rim. Print the bay shell opening up with support under the overhanging shelf. Print the lid on its rim with removable support under the crown where bridging exceeds the slicer test. Print the head seat down so bending along the camera arm is in the XY layers. The head's existing arm pockets still need local support. The pan's 307.75 mm length fits the verified 325 × 320 × 325 mm single-nozzle volume with a 5 mm brim. The dual-nozzle common area is only 300 mm long. [Printer build limits](https://hub.bblcdn.com/default/02f0b00a4c7e45168c9e40da04077ca1.pdf#page=24)

## Build sequence

Use 2.5 and 3 mm hex drivers and an insulated fuse puller. The 40 body screws are M3 × 10 or M4 × 16. The PCB fasteners, connector lugs, bolt sleeves and stock leg fasteners are separate. The estimate counts individual placements, drives and plug mates rather than counting one operation per paragraph.

1. Inspect the factory-joined spine and install or check its four locating dowels with the pin gauge. Place one spine unit on the bench cradle. Two brake parts are fabricated and joined at the sheet shop.
2. Bring each end frame axially onto its two dowels. Install four M4 per frame with the 3 mm driver from outside. The dowels hold the frame before the screws engage.
3. Drop the bent pack bridge onto the rear locating land and drive four M4 from above. Set the tandem receiver into its locating face and drive four M4. Both packs slide independently along −X. The web stays beneath their 22 mm finger lane.
4. Drop the PCB rack onto the spine and drive four M3 from above. Snap the printed cable retainers into their inboard attachment lands.
5. Set the short head mount on the stock frame pad and drive two M4 down the bore. Attach the lidar with four M3. Reinstall the reusable camera fascia on its stock fasteners. Use the same optical installation order as the original head.
6. Slide the core and logic into their individual guides from +Y and engage their service stops. Slide pdn2 down through the transverse bay opening and engage its two guide stops. Use the supplied PCB clearances and connector-side guide faces as the keying features.
7. From below, set each breakout against its locating bosses on the spine underside, component-side down. Drive four M3 PCB screws per board into the captive nuts with the 2.5 mm driver. The other PCB hardware installs with its own board and is excluded from the body-screw count.
8. With the packs detached, plug the core links and the breakouts' lug feeds first. Mate the 12 breakout XT30 plugs, followed by the four logic CAN pairs. Mate the pdn2 link and USB, then the lidar and camera ports. Verify 4 mm clear at each GH latch. Keep 20 mm lateral grip from the breakout edges when the pan is off and reserve 10 mm beyond each fuse row for fingers.
9. Slide the fixed leg-side runs into the lower clips from below. Seat the split exits at the existing end-frame gates. Leave each module's disconnect on the exterior side.
10. Drive four M3 to hold the upper printed cover onto its locating lands. The upright pdn2 guide passes through the crown slot.
11. Locate the bay shell and drive four M3. Seat the lid in its 0.8 mm reveal and drive two M3. The PDN assembly lifts vertically with that lid removed.
12. Lift the full lower pan onto its four locator towers. Drive four captive M3 from the bottom through recessed straight tool wells.
13. Slide each prebuilt leg module axially onto its stock locating sleeves. Use the stock leg fasteners and mate the exterior break before releasing the assembly cradle. The module fasteners are outside the body count.
14. Slide the two packs onto the tandem rails and confirm both latches. Leave pack insertion until the last operation.

Body comparison counts 12 fabricated piece placements plus 40 screw drives, or 52 actions, versus 60 for the same 12-piece and 48-screw Frame B scope. Counting four inserted dowels gives 56. Count the factory seam joining separately from robot assembly. PCB and plug steps add 5 PCB placements, 12 PCB stops or fasteners, 12 breakout motor plugs, 4 CAN plugs, 3 internal power links, 2 sensor plug groups, and 2 pack insertions, for 96 actions with the four dowels. Four leg placements, eight stock hip screws and four external connects bring the same count to 112 actions. Individual optical or multiwire plugs can add actions when the final loom is released.

## Service and limits

The 308 × 234 mm lower shell is the access panel. Four captive M3 screws release it. The whole cup comes off, including its lower sides, so both rows of six ATO fuses face the mechanic and each XT30 row has a straight sideways pull. The board tops at Z−31.2 leave about 17 mm from the fuse tips to the inside floor when closed. With the pan off, reserve 40 mm beneath the fuses for a puller. The board guides and connector openings are inside the permanent load path.

The core and logic are separately removable toward +Y after the upper cover is lifted. Core fuse extraction requires pulling its guide partway forward in the service direction after releasing its connectors. The upper logic board remains installed. Both packs are released for electrical isolation before lifting the upper cover. A full connector extraction and live harness mock-up remains necessary. The PDN lid opens top-side service without touching the lidar. Keep the short right-angle plug and strain relief within the transverse guide mouth.

Fixed wire runs are intended to use the lower corners of the pan outside the fuse-puller footprints. Leave the mouth of each connector and its latch clear. Retain sufficient lead slack for each cover to come off without pulling on a board. The native fit check finds overlaps where all four trial fixed trunks approach the outboard exits and where the pdn2 trial link crosses the upper cover. Near Z−40, the pan wall is at about |Y| 43–44 mm and the mated plug reaches |Y| 44.5 mm before the Ø9.2 mm trunk can turn. The cable exits and plug elbows therefore need to be designed together. The moving roll loops and both end pairs of knee leads still need clearance and 400 mm route-length verification.

The pan is absent from the torque load path. Removing it leaves the section unchanged. The floor stays at Z−69.06 and the pan screw heads are recessed. Prior nominal clearances at stand, tuck and sit remain 228, 40 and 136 mm as long as the exit leads stay above the floor envelope.


## Strength and model checks

The torsion model uses the 47.5 × 21.5 mm median section, 2.5 mm wall, 264.9 mm span and shear modulus 26 GPa. The closed-section constant is J = 4 A² / Σ(s/t) = 75,576 mm⁴. At 33.8 N·m the predicted twist is TL/(GJ) = 0.261°. Nominal wall shear is 6.62 MPa. Today's comparison is 0.33–0.46°. The estimate assumes a continuous shear path. Fixture-test the fabricated seam and end-joint slip before claiming an assembled twist. Stock round tubing would consume the electronics and fuse service height while providing no useful locating faces for this assembly.

Each 1.08 kg pack applies 31.8 N at 3 g. The 2× test load is 63.6 N. The PETG-CF rail's 19.15 mm unloaded nose overhang has 37 mm of effective full-thickness width and a nominal 4.665 mm depth. A tip-loaded strip gives 6FL/(bt²) = 9.1 MPa against the 15 MPa target. Print layers and perimeter roads run along the rails. The two cut surfaces in the rail cross-section leave 2.465 mm of material beneath the guide. The sheet bridge reaches 23.4 MPa on the conservative transverse cantilever check at 2× load. The rail latch details and long-term clamp creep still need a physical pack.

The head check uses the purchased 0.23 kg lidar and a conservative 0.465 kg combined neck, collar and camera-end envelope. The latter mass is applied at the far fascia plane. At 2×3 g the sampled native cross-sections give under 0.48 MPa bending about the Y axis. The arm length lies in the flat XY layers when printed on the lidar seat. Verify root insert pull-out and optical vibration separately.

Native SolidCraft found no standing solid overlaps among the body parts, board keep-ins and stock limbs for the modeled groups. Straight board extraction paths clear the remaining non-guide solids with their single cover off. The proof bounds a front leg module to 0.67 mm on the stock axial release and 1.24 mm during withdrawal beyond the release. The rear outward path retains at least 1.51 mm. These are nominal mesh bounds for the solid module and installed body with the detachable wiring isolated. Check tolerances and the final disconnect boot on hardware. The mesh check does not establish the connector extraction stroke, mated wire bend radii or endurance.

The bay and lid retain at least 4.90 mm to the modeled moving leg envelopes at level tuck through ±62° roll. The closest sampled part is the front thigh at 62°. Stand and sit have conservative bounds of 63.01 and 65.80 mm. The closest cached sit and self-right poses each have 68.91 mm nominal clearance to the bay and lid. These checks use the rigid bay and lid meshes and exclude the wires.
