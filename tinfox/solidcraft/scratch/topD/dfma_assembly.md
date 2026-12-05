# Chassis D manufacturing and assembly

This document records the pre-release manufacturing and load-check baseline. The stock-thigh build, integrated glands and revised body count are in the [current Chassis D summary](CHASSIS-D.md).

The body uses two reused or new machined end frames and a three-piece 5052-H32 skeleton. The brake hat and folded closure form the torsion cell. The rear bridge's fingers carry both pack rails directly into the skeleton. The front frame carries the optics. The ASA pan, crown, access door and bay carry enclosure and service loads.

## Fabrication and budget

| Fabricated body part | Qty. | Process and material | CAD mass total |
|---|---:|---|---:|
| End frames | 2 | CNC 6061, or drill and spotface existing frames from the X-normal faces | 664.9 g |
| Spine hat and closure | 2 | Cut and brake 2.5 mm 5052-H32, join the seam in a fixture | 249.0 g |
| Pack bridge and rail fingers | 1 | Cut and brake one 3.175 mm 5052-H32 blank | 110.9 g |
| Receiver | 1 | FDM PETG-CF, flat with the rail span in the layer plane | 40.6 g |
| Board rack | 1 | FDM PAHT-CF, base down with guide ribs in the layers | 44.9 g |
| Crown and service door | 2 | FDM ASA, crown seam down and door flange down | 148.4 g |
| Bay shell and lid | 2 | FDM ASA, shell pocket up and lid rim down | 163.1 g |
| Head and collar | 1 | FDM ASA, lidar seat down with the arm in the layers | 301.7 g |
| Pan | 1 | FDM ASA, parting rim down | 142.8 g |
| Split gland solids | 10 | FDM TPU, split face down | 71.7 g |
| Rail gates and pivot pins | 4 | Two cut 301 stainless gates and two pins | 4.3 g |
| **Body total** | **27** | **26 placements with the spine seam supplied joined** | **1,942.1 g** |

The four gland sites use eight nominal halves. Each rear upper half currently exports as two solids. Both extra pieces are included above. Their retention must be resolved before assembly release. The harness defines the clip locations and paths. Production-clip geometry and its piece count, mass and fasteners remain open. The table excludes boards, packs, motors, limb parts, cable assemblies, common hardware and reusable sensor parts.

The 12-piece, 40-screw pre-harness body used an estimated 2.156 kg. The current equivalent comparison adds a door and its four screws, the glands and the steel gates. The current body has **44 ISO 4762 screws** in the same accounting scope, 26 M3 × 10 and 18 M4 × 16, plus four locating dowels and two gate pins counted above. Stock limb, PCB and terminal hardware have separate counts.

The body budget is **$406 with new end frames or $190 with reworked frames**, before freight, boards, packs, labour and harness parts. It carries forward $30 for the hat, $26 for the closure, $24 for the bridge, $14 for seam joining and $116 new or $8 rework per end frame. The budget allows $16 for body hardware and $12 for gates and pins. The 47.4-hour print estimate uses the CAD solid volumes, 6.5 mm³/s plus 30% time, a blended $34/kg, 15% material allowance and $0.35 per machine hour. Estimated print cost is $52. The sheet seam and bends still need a fabrication quote. Reprinting the four relieved inner thighs adds about $39 and 31 hours on the same assumptions. Their modeled PETG-CF solid mass is 717 g, 18 g below the stock inner set.

Use straight tools on the two end-frame setups and 3 mm sheet bend radii. The thigh access windows use R3.2 profiles, open radially along the documented motor-port setup directions. The retained pan rim uses the existing flat print datum. Use local removable supports beneath the deep shelves and head pockets. [Native mass measurements](MechanicalBodyMass_out.json)

## Assembly order

1. Inspect the joined spine on a fixture. Set the four locating dowels, attach both end frames with four M4 each, and fasten the pack bridge and receiver with four M4 each. Fit the gates and retained pivot pins.
2. Fit the rack with four M3. Mount the head with two M4, the lidar with four M3 and the reusable fascia on its stock fasteners.
3. Slide the core and logic in from the side and the computer-power board in through the bay. Fit the breakouts from below and connect the internal power, logic and sensor links with both packs detached.
4. Route the fixed motor runs along the recessed races. Fit the approved retainers and glands at the gates. Install the crown, service door, bay shell and lid. Four M3 retain the crown, four the door, four the shell and two the lid.
5. Fit the pan with four captive M3 from below. Locate the prebuilt legs on their stock sleeves and set the exterior disconnects. Use the radial fork for the left front hip plug and a 2 mm hook through the right pull eye. The pan stays fitted for these withdrawals. Fit the two packs last, after the rail gates are verified.

With the pan removed, keep 40 mm beneath the fuse rows for the puller. The core and logic slide separately after the four-screw side door is removed. The packs withdraw rearward through the 135 mm path. The 22 mm finger lanes and the modeled 0.20 mm gland compression still need checks with physical parts. [Harness clearance and service record](../delegate/harness-astra/report-5.md)

## Mechanical checks after the harness edits

| Check and load case | Result | Allowable or basis |
|---|---|---|
| Spine at 33.8 N·m | 0.261° estimated twist and 6.62 MPa wall shear | Same two metal parts and section as the pre-relief model, with continuous seam shear transfer |
| Pack bridge and fingers at 6 g | 23.40 and 15.42 MPa respectively at 63.57 N per pack | 159 MPa 5052-H32 yield, nominal strip bending |
| Receiver at 6 g | 9.07 MPa with the print carrying the full nose overhang | 15 MPa PETG-CF XY, rails in the print plane |
| Crown under packs at 6 g | The metal carries the pack loads. The clearance screen leaves 0.167 mm after estimated elastic bridge and finger deflection | Verify the 0.25 mm nominal relief at the assembled rail datum |
| Crown local handling at 40 N | 21.81 MPa before and after in the controlling roof strip | 27 MPa conservative ASA Z screen, seam-down print |
| Pan local handling at 80 N | 20.61 → 67.27 MPa at the front-right raceway, X73.19 | 27 MPa conservative ASA Z screen, rim-down print. Fails the local strip check. |
| Inner-thigh motor-port pocket | At the front-left loaded section Z−26.25, the free-section estimate rises from 39.6 to 46.1 MPa at operating peak, or 79.1 to 92.2 MPa at the project 2× case | 15 MPa PETG-CF screen. The parting face is on the bed, so the thigh span lies in XZ layers. The model omits metal joint load sharing. |
| Bay inner web at the link cut | 0.24 MPa at 40 N with the load distributed through the continuous shell. The cut opens one 2.4 mm internal web. | 27 MPa ASA Z screen, pocket-up print. Local web loads need verification. |
| Board-rack guide relief | The rail narrows from 6.0 × 3.9 to 4.0 × 3.9 mm. At 20 N over the 16 mm relief, bending is 7.89 MPa with two supports or 31.56 MPa as a cantilever. | 28 MPa conditioned PAHT-CF Z screen, base down. Confirm installed guide support. |
| Cable clips and seals | A PAHT-CF clip with a 10 × 2.4 mm tongue screens at 10.42 MPa under a factored 20 N cantilever load. TPU glands have a 0.20 mm modeled compression feature. | 14 MPa conservative conditioned-Z clip design value with the tongue in the layer plane. Actual clips, TPU grade, clamp load and fatigue are unqualified. |
| Leg-to-body clearance | 698 poses, 21 pair-pose failures across 14 poses. Native maximum overlap is 353.86 mm³ at the crown and front inner thighs; the fork plates touch without volume overlap. Pose 319 clears 0.796 mm. | 1.199 mm target. All below-target crown cases also occur before the edits. |

The thigh section loads are 250 N normal, 150 N lateral and 1.03 kN pushrod at operating peak, doubled for the comparison. The calculation uses measured cross-sections, bending about both axes and elastic shear from free warping in each section. The tied-cheek sensitivity still exceeds 15 MPa after the cuts. Resolve actual load sharing with the stator ring, fasteners and fork plates before treating the print as load-rated. The pan strip model applies the existing handling case to the remaining local section. Bench loading should establish how much the neighbouring shell shares that load.

Mechanical release remains open for crown clearance, the relieved pan and thigh pockets, and gland retention. Bench checks cover spine seam slip, actual pack capture, pan and mounted-joint loads, guide support, clip and gland retention, and the motor harness at 40 A. [Section calculations](MechanicalStrength.json) · [Bay and rack sections](MechanicalSecondaryPrint.json) · [Sweep comparison](../sweepD/mechanical_crown_comparison.json) · [Native overlap witnesses](MechanicalCrownWitnesses.json) · [Native clearance witnesses](MechanicalNearWitnesses.json)
