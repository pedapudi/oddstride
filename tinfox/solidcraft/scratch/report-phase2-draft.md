# Phase 2: sculpted parts, frame variants and Fusion parity

Conventions used below. Paths are relative to the project root `tinfox/solidcraft/` and written in backticks. "Fusion v79" means version 79 of the Fusion Tinfox document, which remains the source of truth until the owner decides otherwise. "Shared build" means the build of the whole robot made from the common part scripts in `build/`, which every result in the final integration pass uses. "Private build" means a copy built by one working agent for its own part; such results have not been repeated on the shared build. Each result carries one of four standings: MEASURED-SHARED (measured on the shared build), MEASURED-PRIVATE (measured only on a private build), HAND (hand calculation) or ESTIMATE. A line of the form `PENDING(integration): ...` marks a number that the combined integration pass has not yet produced; the pass runs the fast checker (described under "Checks") on both frame variants once the owner has accepted the leg shapes.

## Phase 2 result in short

1. The robot now exists in two selectable body-frame variants, A and B, both built on the same legs, hips and cover. Both rebuild on the shared build with zero static interference (frame B: 150 bodies; frame A: 153 bodies; MEASURED-SHARED).
2. Frame A (flat 6061 end walls, 7 pieces, 6 unique designs, 24 screws) has a hand-calculated body twist of 0.27 to 0.30 degrees under the common torsion model, against 0.33 to 0.46 degrees for frame B; the limit is 0.5 degrees (HAND). Frame A's mass is 1.46 kg against 1.52 kg for B.
3. Roll stops were widened from the Fusion v79 values (about -11 to +51 degrees) to +-62 degrees in both frames, with contact verified at +62.0 and -62.0 degrees on the real end frame (MEASURED-SHARED for frame B).
4. The sculpted cover, head, hip, thigh, shin and foot are built as parametric solids. The cover, hip and head surfaces needed several workarounds around kernel fillet and surfacing limits; every failure has a reproducer under `scratch/`.
5. Thigh and shin silhouettes lie within 0.30 mm (shin) and 2.04 mm (thigh) of the Fusion Leg outlines outside their documented tolerance bands.
6. The structural check at twice the operating load with the 15 MPa printed allowable found that the open knee fork of the thigh and the printed shin both fail, by about 9 times and up to 2.2 times respectively. The Fusion fork has the same weakness (52 to 68 MPa on its own mesh). Two 5 mm 6061 plates per leg bring the thigh fork within the allowable; the shin still needs an owner decision (HAND).
7. A purpose-built fast collision checker reproduces SolidCraft's own 698-pose result (0 collisions) in 14.6 s instead of 477 s, with closest distances within 0.046 mm of exact.
8. Building every part now takes 100 s (phase 1: 6.6 s) because of the sculpted surfaces; static interference takes about 3 s (phase 1: 1 s). Editing a sculpted part takes 0.7 to 13 s, except the cover (90 to 129 s).
9. The whole robot round-trips through STEP with names, placements and volumes intact; joints, parameters and materials are lost. A release command writes hashed STEP snapshots.
10. Still open: the breakout board placement and wiring harness, the final integration numbers, the shop files, and fifteen decisions for the owner. Against the three conditions for making SolidCraft the source of truth, none is yet met in full (see the last section).

## Frame variants A and B

### How they are switched

The two variants are selected by one switch. The files `frames/A.json` and `frames/B.json` list which frame parts the assembly generator inserts and which parameters differ. The shared build for frame B is `build/asm`; the shared build for frame A is `build/asm_A`. Everything outside the body frame (legs, hips, battery bay, boards, head, cover) is identical in the two builds except for the roll-stop parts described below. The release command takes `--frame A` or `--frame B` (see "STEP interoperability and release snapshots").

### What each frame consists of

Frame B, the layout carried from phase 1 and Fusion v79, has four physical pieces and three unique designs: two identical 13 mm 6061 end frames (one part script, each 337 g after the roll-stop reshaping), a 3.175 mm sheet deck (476 g) and a 3.175 mm sheet floor (369 g). The end frames are CNC parts with the motor windows (radius 42.8 mm), hip bolt seats, pad and roll-stop bar. The stop bar is part of the end frame, so the wider roll range added no pieces.

Frame A, the alternative, replaces the end frames and hip posts with two flat 3/8 inch (9.525 mm) 6061 end walls, laser cut, whose faces are tapped to carry the hip bolts directly. Seven physical pieces: the floor, the deck, a front wall, a rear wall (the rear wall is a different design from the front, turned 180 degrees), two identical stop blocks (one design, one per end, which give the +-62 degree roll limits), and one 6061 rear bar (1/2 x 5/8 x 66 inch section) that ties the deck to the rear wall. The front deck joint uses two up-bent deck tabs screwed into teeth on the wall. The hip bolts are M4 x 30; the sleeve of 8 mm outside diameter that frame B seats 1.15 mm deep in an end-frame counterbore seats instead in a floor-flange socket on frame A, which needs a 1.5 mm pull of the leg during removal.

### A against B

| Item | Frame A | Frame B | Standing |
|---|---|---|---|
| Physical pieces | 7 (floor, deck, 2 walls, 2 stop blocks, rear bar) | 4 (2 end frames, deck, floor) | counted from the part lists |
| Unique designs | 6 | 3 | counted |
| Sheet bends | 6 | PENDING(frame B bend count) | counted (A) |
| PEM nuts (self-clinching nuts pressed into sheet) | 4 | PENDING(frame B PEM count) | counted (A) |
| Tapped holes | 24 | PENDING(frame B tapped holes) | counted (A) |
| Screws | 24: 10 x M4x12, 6 x M4x16, 8 x M4x30 (plus 8 hip sleeves) | PENDING(frame B screws by size; phase 1 lists 12 M4 in the deck and 8 M4 in the floor) | counted (A) |
| Frame mass | 1.46 kg (1.52 kg with screws) | 1.519 kg (2 x 337 g + 476 g + 369 g) | MEASURED-PRIVATE (A), MEASURED-SHARED (B) |
| Torsion under the common hand model | 0.27 to 0.30 degrees, pass | 0.33 to 0.46 degrees, pass; floor joint at its slip limit (38.9 to 39.8 N m against 39.9 N m) | HAND |
| Roll stops | +-62.0 degrees; one stop block per end; minimum gap 0.39 mm at 61.5 degrees | +-62 degrees; stop bar on the end frame; contact at +-62.0 degrees, 0.785 mm at 61 degrees | MEASURED-PRIVATE (A), MEASURED-SHARED (B) |
| Leg swap: cover removed? | No; swap with cover on was clear at 1.5 mm pull | PENDING(frame B leg swap with cover on: yes or no) | MEASURED-PRIVATE (A) |
| Leg swap: closest gap | PENDING(integration): frame A closest gap during leg removal on the shared build (private build: 1.00 mm to the stop-block web; a 4 mm pull would hit the bar) | PENDING(integration): frame B closest gap (the frame B agent's private figure is 1.0 mm to the housing, 1.5 mm to the retainer, 2.5 mm to the carrier; an earlier sculpted run measured 0.041 mm, see the parity table, row 48) | see text |
| Stop-block strength | see below | see below | HAND |
| Estimated cost per robot, quantity 1 | 150 to 300 USD with printed stop blocks; 230 to 475 USD with CNC 6061 stop blocks | 350 to 750 USD (upper half more likely) | ESTIMATE |

Torsion model. One hand model, `scratch/frame_a/torsion2.py`, is applied to both frames. It includes bend flexibility of tabs and flanges, end-frame racking and screw compliance (the full model is in the script). It was checked against an earlier review of frame B (0.078 degrees against 0.077 degrees with rigid joints). The limit of 0.5 degrees is the value used throughout this project. Earlier versions of frame A failed it: as first built 18.7 degrees (12 degrees if the doors act as shear webs; the floor tongue shear of 201 MPa exceeded the yield of about 112 MPa); with two clamped M4 screws per post 3.2 degrees. Those versions were replaced by the flat end walls, so the passing figure above applies only to the end-wall version.

Frame A margins from the same model (HAND): front tab bending 1.51, wall band 2.98, rear bar friction 1.55, wall screw 1.83, floor flange bending 1.42 (each a ratio of capacity to load).

Stop-block strength. The roll stop carries the contact force of the hip torque limit. Hand calculations used 735 N at the stop, and about 590 N for twice the torque at the contact. For frame A the stop block is a single design that can be printed in PETG-CF (about 5 USD) or CNC machined in 6061 (three setups; about 80 to 180 USD for the pair per robot). At 735 N the rear bar bends at about 14 MPa and each screw carries 375 N (HAND). The stress in the printed block at about 590 N is PENDING(stop block stress, printed PETG-CF, at 590 N), and the corresponding 6061 stress is PENDING(stop block stress, 6061, at 590 N). For frame B the same load gives a web stress of 43 MPa (6061, margin 6.4) and lug stresses of 18 to 37 MPa (HAND); on the carrier side the lug root sees 52 MPa (margin 5) and the bearing stress is 26 MPa (HAND).

Cost assumptions. The estimates are ranges taken from typical published service rates for laser cutting, bending and CNC machining, with no quotations requested and nothing uploaded. Quantity is one robot. Frame A items: floor 45 to 75 USD, deck 25 to 40 USD, end walls 60 to 110 USD, stop blocks about 5 USD printed or 80 to 180 USD CNC, rear bar 10 to 60 USD, screws 5 to 10 USD. Frame B figures are unchanged from the earlier review. Shop files for the chosen frame are required before any real quotation (see the last section).

### What remains open for the variants

The frame choice itself (decision 1 in the owner list). The stop block material (decision 2). Frame A access limits recorded on its private build: the floor-flange screws are reachable with an L-shaped hex key (50 mm), the front tab screws need the cover removed (13 mm to the cover), and the deck-to-bar screws need the logic board removed. The deck of frame A was not rechecked for tool access on the shared build (PENDING(integration): tool access for frame A and frame B). One pair of bodies (floor against the rear wall, face contact) could not be intersected by the kernel on the private build of frame A; it is a face-to-face fit.

## Carry-over from Fusion v79 and changes against it

### Roll stops widened to +-62 degrees

Fusion v79 stops inward roll at a lip on the end frame at about -11 degrees (working limit -3 degrees) and outward roll at a cup lug at +51 degrees (working limit 47 degrees; the Fusion kit's working roll range is -3 to 47 degrees). The first SolidCraft carry-over reproduced this (inward stop at -10.8 degrees). The phase 1 sweep of +-60 degrees had no stops at all.

The inward limit could not be extended in place: the cup corner at radius 53 mm and the hip motor sweep into the old landing block beyond -11 degrees. In frame B the stop is now a bar on the end frame at X 165.5 to 176.9 mm, on a web at |Y| of 6 mm or less between the two hips, with R45 ends and faces at +-10 degrees from the inboard horizontal. The pad corners are relieved to R49 mm. The carrier carries two mirrored lugs whose fingers sit at radius 44.5 to 47.5 mm. This is a reshaping of existing parts: no new piece, +17 g on each end frame (337 g each). Each lug has 3.42 cm3 of volume, and the carrier is 327 g. The lug contacts at +62.0 and -62.0 degrees on the real end frame, with 0.785 mm of clearance at 61 degrees and an overlap at 62.1 degrees (MEASURED-SHARED, frame B). Clearance to other parts at the stops (MEASURED-PRIVATE): leg swap minimum 1.0 mm to the housing, 1.5 mm to the retainer, 2.5 mm to the carrier; 1.0 mm from the lugs to the housing crown, retainer and M3 screw heads.

The stop parameters on frame A are `fa_stop_x0`, `fa_ret_x1`, `fa_scy`, `fa_stop_z0`, `bs_fin_hw` (0.57 mm per degree of stop angle) and `bs_cup_z`. Frame A reaches the same +-62 degrees with its stop block and was verified with a stand-in lug for the front-left and rear-right legs (+62.0 and -62.0 degrees, MEASURED-PRIVATE).

Free roll range without stops. The stops cannot make the whole range usable, because other bodies limit roll first at some poses. Measured on the frame B build without stops over the 698-pose sweep, the self-right pose and the tucked pose, before the leg rework (MEASURED-PRIVATE):

| Condition | Free roll range (degrees, outward positive) | What limits it |
|---|---|---|
| Hip cup alone | -75 to +75 everywhere | Nothing before 75 |
| Rear legs | -75 to +75 | Nothing |
| Self-right pose and pose (d) (pose names from the Fusion pose set) | free to +-75 | Inward, the legs meet each other at -52 to -72 degrees (shin against shin) |
| Front legs with hip above about 40 degrees, outward | free only to +20.6 degrees up to +72.9 degrees depending on hip angle | Thigh hits the top outboard corner of the end frame (145, 97, 43 mm) or the door |
| Front legs, inward | about -12 degrees | Thigh against the door |
| Tucked pose (hip 80, knee -150 degrees) | +18.2 and -12.2 degrees | Door |

The stops cannot protect those corners, so working-range limits or angle-guard cells (regions of joint space excluded by the controller, as in the Fusion kit) are still needed (decision 6). After the leg rework these values are PENDING(integration): free roll range per leg and pose with the final legs.

### Rails dropped

Fusion v79 has a left and a right rail (printed parts, each fixed with M4 x 8 screws); the Fusion cover wraps them and the doors. The SolidCraft model has none, because their functions are taken elsewhere: each door hooks the floor and is held by two fin screws, the deck edge stops the door, and the cover seats directly on the deck. Effect on the build: two printed rails removed and four M4 x 8 screws removed. To make the deck edge the door stop, the deck is widened from Y -100 to 97 mm (Fusion) to Y -100 to 100 mm, symmetric. Leg swap and door gaps with the widened deck and no rails are PENDING(integration): door and leg-swap minimum gap on the shared build; the earlier sculpted run measured 0.3 mm to the floor and 0.5 mm to the deck for the 40 mm door path (MEASURED-PRIVATE, before the leg rework).

### Roll-lead relief

The frame B carry-over includes a roll-lead relief taken from Fusion v79. The notes record its existence but not its location or size: PENDING(roll-lead relief location and dimensions).

### Cover

The cover is described under "Sculpted parts". It seats directly on the deck, and its fixing screws were moved from their phase 1 positions (the new positions are PENDING(cover screw positions)). Cover front is at X 112.2 mm (Fusion: 100.1), crown Z 113.0 mm (Fusion: 111.0), half width 96.7 mm (Fusion: 113.0, wrapping rails and doors), rear at X -144.7 mm (Fusion: -169.7, overhanging the deck by 25 mm; this rear difference is not recorded as deliberate).

### Boards

The core and logic boards were re-placed under the taller cover. Core board X -17 to 99 mm, logic board X -133 to -23 mm, at the same heights as in Fusion (Z 82.4 and 72.4 mm); Fusion had X -23 to 93 and -136 to -26 mm. Smallest gaps from the cover (earlier sculpted build; PENDING(integration) on the final build): 1.05 mm to the logic keep-out and 1.34 mm to the core keep-out. The breakout board still has no placement (see "Breakout board and wiring").

### Knee-motor clocking and cable turn

The knee motor is rotated about its axis (clocked) by +200 degrees on the left legs and +80 degrees on the right legs, so its cable ports sit at 120 and 300 degrees on the thigh. The cable must turn at a radius of about 50 mm from the motor axis; a straight stub of 22 mm fits nowhere. This was established before the leg rework and has not been restated since: PENDING(integration): confirm clocking and port clearance with the final thigh. Fusion's cable stub bodies (socket, plug, boot, cable) are absent from the SolidCraft model.

## Sculpted parts

### Cover

Construction (accepted, MEASURED-SHARED for mass and gaps): a squashed build: the cover is first built at 1/2.2 of its final height. The solid is a tapered plan block with a torus crown (radii 820 mm by 2200 mm) and a 20 mm round, then it is made solid and scaled by 2.2 along Z. The scaling turns the round into an elliptical shoulder of 20 by 44 mm. Plan corners are R48. Front at X 112.5 mm, apex Z 113 mm. Features cut afterwards: a 2.2 mm step-in base band with a brow, a panel line, a vent field of 14 slots, a display recess, an accent, and the TINFOX wordmark debossed. Mass 310.8 g. Print orientation: roof up, on internal tree supports.

What failed first: a loft through arch sections rippled (reproducers in `scratch/sculpt_top`), and an earlier torus-crowned block with an R28 shoulder round failed to certify one face in the shared build. The squash-and-scale construction replaced them. Limitation: the SolidCraft kernel cannot measure the scaled body ("face does not certify its net") and cannot do exact clearance on it, so assemblies insert the cover through a STEP round trip (`build/enclosure_rt.sc`; `build.py` metadata `assembly_from_step`).

### Head

Construction (accepted): a cone base, a lofted oval arm, and a crowned fascia (10 sections vertically, 8 horizontally) shelled to 3 mm, with two M4 heat-set inserts; cradle 268 g. Failures with reproducers in `scratch/sculpt_top`: a loft ending in a point section with more than two sections; a loft leave angle; an 8-edge surface patch; a shell after the dome; an arch-section loft that ripples; a `two_distance` fillet; an R44 corner with coincident edges; and R8 blends on the head. Print orientation: PENDING(head print orientation).

### Hip

Construction (accepted shape): the cup is one conic revolve, R44 with zero slope at the seam with the thigh, falling to R42.1 at the rim, with a full rim round. The neck uses an R10 saddle fillet which builds only when applied after the flat turn (an open edge chain). The housing is crowned from R42 to R43.5 mm, the retainer is a revolved dome, and the reveals between parts are hairlines. The ear root fillet is R3 only. Masses: carrier 327 g (it was 316 g before the mirrored lugs), housing 205 g, retainer 41 g. The M3 x 35 stator screws have 6.95 mm of thread engagement and the retainer is 5 mm thick (the part adds 2 mm to the `retainer_t` parameter itself). Their heads sit in spot faces and stand 1.7 to 2.9 mm proud of the dome. The inward first contact is -16.9 degrees with the lip at Z 31 mm and a crowned rim (with the first sculpted cup, a lip at Z 29.2 mm was needed to give -11 degrees, otherwise -13.4 degrees). Material and print orientation: the carrier is one 6061 piece per phase 1; PENDING(housing and retainer material and print orientation).

Failures with reproducers in `scratch/sculpt_hip/probe` and `scratch/sculpt_hip/probe2`: an R8 neck blend capped at 4.99 mm; a four-edge vertex fillet; a lug root fillet corner failure; R10 at the ear root (only 5 mm of barrel beyond the ear face); and R4 at the ear root ("a face beside its edge narrows to a point").

### Thigh

Construction (the version under owner review; the first pass was rejected). The thigh is two halves printed separately and joined along a seam at the widest line (y 61.1 and 61.9 mm, a 0.8 mm reveal): an inner half and an outer half. The outer half is a full teardrop: R44 around the hip, a straight front tangent to an R20 knee lobe, and a rear that follows the clamp bosses. Each half is built from a revolved hub drum with a domed face (a gently domed disc, 3 mm crown, R4 rim), a limb lofted through 12 rounded sections with a waist, and a revolved knee lens. The cavities are made by a 3 mm offset loft; the shell encloses the knee motor, the stator ring and the input crank, and the only opening is the fork below z -110 mm. A continuous R6 rim round runs round the outer half (R8 and R6.5 failed when the parameter `thigh_len` was edited to 180 mm). The canopy lies above y 88 mm. The hub is concentric with the hip pitch axis and sits 0.8 mm from the cup through the whole swing. Ties between halves: four M3 x 40 screws on 6 x 4 x 31 mm steel tubes, one front M4 x 40 screw on an 8 x 4.3 tube, two ISO 8734 6 x 14 dowels at the rear, the M8 knee bolt and the ring lugs.

Masses: inner half 157.7 g, outer half 123.8 g (printed total 281.5 g), plus two 6061 fork plates of 46.7 g each (93.4 g), so 375 g per thigh. Walls 9 mm inboard and outboard, 5.5 mm at the front, 3 mm at the rear. Printed with layers in the x-z plane (stack direction along Y). The leg total was 468 g (previously 596 g) at the first rework, before the fork plates and the final shin.

Fork plates (a new part, not in Fusion v79): 5 mm 6061, laser cut, two per leg, one part number. They sit in pockets in the cheeks 39 mm apart and use the existing M4 x 45 clamp-tube stack and the M8 x 55 knee bolt, so no screws are added.

Failures (reproducers in `scratch/sculpt_leg/repro`): a spindle-torus crown with a fillet fails when inserted ("does not certify its net"); conic and G2 fillets return SMLib status 1001; a spline crown refuses an R6 rim (largest accepted 4.93 mm); an R8 rim is refused (largest 7 mm); lofting a section on a revolved hub surface fails with "no radial sector"; a union on a coincident face fails. What worked: lofts, loft plus shell, spline extrusion, sweeps, drafts and variable-radius fillets.

### Shin

Construction (accepted at the numeric target): the shin is two lofted halves with a 3.5 mm bow, a tapering rounded section through six sections and a graded lightening channel on each face: blind from both faces, 6.2 mm wide, z -233 to -267.75 mm, depth graded from 0.3 to 3.7 mm, leaving a web of at least 21 mm (a through slot and a 6 mm channel were abandoned at about 20 and 18.5 MPa under the abuse side load). The knee end is a hub of R21 mm, a horn boss R10.5, an R6 outer round and R3 fork-face rounds. Masses 74.5 g and 70.9 g. Reproducers in `scratch/shin2`. Wall between the bearing pocket floor and the fork slot is 1.625 mm, fixed by the interface and unchanged from phase 1. Fixed ankle: 24 x 26 mm on the foot axis.

### Foot

Construction (accepted): a loft through five rounded-rectangle sections (24 x 26 mm with R9 to 46 x 40 mm with R14), intersected with an R60 sole sphere (lowest point at foot_z minus 22 mm, so standing height is unchanged from the R22 foot), with an R8 rim fillet. Mass 55.3 g. The stub socket and cross hole are unchanged. Rim-first tilt before the rim touches the ground: about 19 degrees toe, 17 degrees heel, 14 degrees roll (analytic, HAND). The MuJoCo contact check in `checks/mujoco_check.py` still models an R22 sphere with the same lowest point; it should be updated to R60 before relying on it for tilt.

### Silhouette deviations against the Fusion Leg v46 outlines

The comparison tool `scratch/leg_form/compare.py` measures the distance between sections of the SolidCraft part and the target outline taken from the Fusion Leg document at version 46, with documented bands where the difference was deliberate. All values are MEASURED-PRIVATE except where the shared build was used for the leg (the static check).

| Part | Raw maximum | Outside documented bands | Documented bands |
|---|---|---|---|
| Thigh | 7.00 mm (inside, at the hub top; RMS 2.54 mm) | maximum 2.04 mm at z -161.4 mm, RMS 0.39 mm | five: hub top 7.2 mm (concentric hub against the egg-shaped Fusion hub), fold relief 6.2 mm, waist 3.2 mm, rod band 2.8 mm, fork cheeks 3.0 mm |
| Shin | 16.0 mm (foot zone) | maximum 0.30 mm, RMS 0.09 mm (earlier 1.94 and 1.03 mm) | four; kept deviations: ankle z -279 to -288 mm 1.6 mm (fixed ankle), everything below z -288 mm belongs to the foot |
| Foot | 10.49 mm, RMS 5.49 mm (6.69 mm below z -298.5 mm) | no bands exist; the boot is 8.9 mm longer in X and 13.7 mm taller than Fusion's foot | none; tolerance not written down |
| Carrier (hip) | 20.8 mm side (at the lugs), 14.1 mm top, 15.0 mm front | no bands recorded | none |
| Cover | 12.5 mm side, 12.1 mm top, 2.0 mm front outside Fusion; 27.1, 25.1 and 18.2 mm inside | no bands recorded | none |
| Head | 19.0 mm side, 19.6 mm top, 41.9 mm front | no bands recorded | none |

The thigh's front flank was up to 6 mm slimmer than Fusion at z -30 and the rear up to 4 mm fuller at z -90 at the first rework; the final values above supersede those.

## Structural findings

### Load cases as finally used

All structural numbers are HAND calculations on section properties of the SolidCraft parts (no finite element analysis is available in SolidCraft). The governing case is twice the operating load. The printed allowable is 15 MPa (PETG-CF, with the layer direction stated per part; the thigh and shin are printed with layers in the x-z plane). The allowable was kept at 15 MPa; an intermediate version of the check used 30 MPa for a trot case and a side load that exceeded friction, and both were withdrawn.

- Operating load per leg: 250 N normal. Twice operating: 500 N normal.
- Side load is limited by friction at the foot: mu of 0.6 times the normal force, so 300 N at 500 N normal, applied at a lever of 128 mm.
- Pushrod load: twice operating, 2.06 kN in the rod. Knee moment bound 57.7 N m.
- Lateral, sagittal and axial stresses are summed at their extremes, which is conservative.
- Standing case (sustained, for creep): one times operating, 15 MPa.
- Abuse case, for information only: 500 N normal with 600 N side. It is not used for pass and fail.

### Results

| Item | Printed PETG-CF at 2x operating | 6061 |
|---|---|---|
| Thigh hub root | 7.2 MPa, pass | not needed |
| Thigh waist | 7.6 MPa, pass | not needed |
| Thigh open fork, printed alone | 147 MPa and 137 MPa (inner and outer cheek), fail by about 9 times | not applicable |
| Thigh fork with 6061 plates | printed cheeks 11.3 MPa or less, pass; standing 6.0 MPa or less | plates 76 to 173 MPa, which is 1.6 to 3.6 times the 6061 yield strength |
| Thigh abuse case (information) | cheeks 19 MPa, over the allowable | plates 292 MPa, at yield |
| Shin at the governing case, load at foot centre | 30.1 MPa at z -175 mm (first slice below the hub, 503 mm2, a short slice worth rechecking), 21.8 at -207 (clamp counterbore), 18.3 at -237 (channel), 19.0 at -274; fails 15 MPa by up to 2.0 times | worst point 12 percent of yield |
| Shin, load at ground contact | 33.0, 26.4 and 22.0 MPa at the knee end, clamp and ankle; fails by up to 2.2 times | not computed separately |
| Shin standing | 0.6 to 0.8 MPa, pass | not needed |
| Shin abuse | 48 to 54 MPa | not applicable |
| Knee bearings, two 6001 per knee, 24.8 mm apart | 1.36 kN at one times operating, 2.7 kN at two times operating, 4.4 kN in abuse | static capacity C0 of one 6001 is 2.36 kN, so the 2x case exceeds it by 1.15 times |
| Seams between thigh halves | shear flow 6.9 N/mm (1x) and 13.7 N/mm (2x); rear dowels 5.7 and 12.5 MPa; clamp tube 10.7 MPa | |
| Shin split-face shear | about 31 N/mm needed for the halves to act as one, about 1 kN per sleeve, about 20 MPa bearing on a 6.6 mm land | not verified |

Failure of the printed thigh fork: the two cheeks carry the leg's side torque by bending in their own plane, with a lever of 128 mm. Fixes considered: a thicker printed cheek gives about 70 MPa and still fails; a boxed fork is impossible because the rocker sweep and the folded shin need the space; one 6061 inner cheek alone cannot carry the torque without the outer one. Hence the two 5 mm 6061 plates.

The Fusion fork has the same weakness. The same check applied to the Fusion Leg mesh gives 52 and 68 MPa, a failure by 3.4 to 4.5 times. This is a design finding for the Fusion model as well; it is not caused by SolidCraft.

The shin failure is also not caused by the lightening channel alone (the plain blade is about 15 MPa near z -200 mm). It arises from the slender silhouette taken from Fusion. The shin has not been given any fix in the model.

### Decisions that remain (see the owner list)

Whether to adopt the fork plates and a 6061 shin (decisions 3 and 4); the 6001 bearing capacity at 2x (decision 5); the printed-block-against-6061 choice for the roll stop (decision 2).

## Checks

### Static interference

On the shared builds with the reworked leg and fork plates: frame B, 150 bodies, zero interferences; frame A, 153 bodies, zero interferences; assembly of the whole robot takes 8.8 s (MEASURED-SHARED). On the earlier sculpted shared build (before the leg rework): 142 bodies, 483 candidate pairs, zero interferences in 3.0 s. Two checks that mislead and should be avoided: `inspect.interference` with `skip_within` for an occurrence missed a 10 mm3 overlap, and `inspect.clearance` given bodies without an `against` list measures only the listed bodies against each other. At zero pose the earlier leg showed leg-internal overlaps of 281 mm3 (thigh outer against input crank) and 5 mm3 (thigh outer against pushrod); the zero pose is outside the knee range and the overlap needs a recheck after the rework (PENDING(integration): zero-pose leg-internal overlaps with the final leg).

### The fast checker

What it is: `checks/fastcheck.py`, with `checks/fastcheck_kernels.py` copied from the Fusion kit (the kit itself was not changed). It takes meshes of every body (0.05 mm chord tolerance) from SolidCraft, builds the pose from the joint list, and tests collisions and distances with python-fcl 0.7.0.11. It reads joint frames from `joint.list`; the four knee parallelograms are checked to 1e-6 mm. The result cache is keyed on the hash of `tinfox.sc`. The integration commands are saved in `checks/fastcheck-integration.sh`.

Validation, on the frozen phase 1 robot (MEASURED-SHARED against SolidCraft's own results):

| Quantity | SolidCraft | Fast checker |
|---|---|---|
| 698 poses, collisions | 0 | 0 |
| Run time (16 workers) | 477 s | 14.6 s |
| Smallest non-adjacent clearance | 1.2508 mm (thigh inner against pushrod) | 1.2507 mm |
| Forced collision pose | flagged both pairs, 350.6 and 367.4 mm3 | flagged both pairs, 356.9 and 364.2 mm3 |
| Closest pairs on five poses | exact | within 0.046 mm, mean error -0.003 mm; no touch-or-gap disagreement |

On the sculpted robot a smoke test took 48 s for the export, 2.1 s for the static check and 20 s for a sweep.

Limits: it tests only the sampled poses; path steps are 0.5 mm; it does not model cables, the swing of an L-shaped key or fasteners (they are not bodies in the model).

### Integration results

The single integration pass runs after the owner accepts the leg shapes. Each entry is the closest gap or the collision count on the shared build (fast checker).

| Check | Frame A | Frame B |
|---|---|---|
| 698-pose sweep (collisions; minimum non-adjacent gap) | PENDING(integration): frame A 698-pose collisions and minimum gap | PENDING(integration): frame B 698-pose collisions and minimum gap |
| Leg removal, four legs (cover on, packs and doors fitted; closest gap per leg) | PENDING(integration): frame A leg removal gaps, FL, FR, RL, RR | PENDING(integration): frame B leg removal gaps, FL, FR, RL, RR |
| Pack withdrawal (140 mm in +Y, each pack) | PENDING(integration): frame A pack withdrawal closest gaps | PENDING(integration): frame B pack withdrawal closest gaps |
| Door (removal path, 40 mm) | PENDING(integration): frame A door gaps | PENDING(integration): frame B door gaps |
| Cover lift (+Z, 120 mm) | PENDING(integration): frame A cover lift gaps | PENDING(integration): frame B cover lift gaps |
| Tool access (hip bolts, deck, cover screws) | PENDING(integration): frame A hex-key access counts | PENDING(integration): frame B hex-key access counts |
| Tucked pose gaps to the door and cover, pushrod near the R23.5 hub, wider shell | PENDING(integration): tucked-pose gaps, frame A | PENDING(integration): tucked-pose gaps, frame B |

For orientation, the phase 1 results on the earlier, plainer model were: 698 poses 0 collisions (minimum 1.25 mm); leg removal minimum 0.54 mm; pack withdrawal minimum 0.14 mm at the seated receiver; cover lift minimum 2.7 mm.

## Build and edit times after sculpting

| Operation | Phase 1 | After sculpting | Standing |
|---|---|---|---|
| Build every part (`build.py --all`) | 6.6 s on 8 workers | 100 s | MEASURED-SHARED |
| Build the whole robot assembly (`tinfox`) | 2.0 s | 5.6 s with the first sculpted leg; 8.8 s with the reworked leg | MEASURED-SHARED |
| Static interference, whole robot | 1.0 s (141 bodies) | 3.0 s (142 bodies, 483 pairs); 2.1 s in the later smoke test | MEASURED-SHARED |
| 698-pose sweep | not run (477 s was the measured SolidCraft figure on the frozen phase 1 robot) | 14.6 s with the fast checker on the frozen robot; PENDING(integration): run time on the sculpted robot | MEASURED-SHARED |
| Edit one parameter of a saved part | 0.1 to 1.4 s | carrier 7.2 s; thigh inner 13.0 s; roll housing 2.9 s; shin inner 4.1 s; end frame 0.7 s; pushrod 0.7 s; enclosure 129 s (90 s to restore) | MEASURED-SHARED |
| STEP export / re-import of the whole robot | n/a | 0.85 s / 25 s | MEASURED-SHARED |
| Fusion, for comparison | edit median 18 s, 3 to 5 min for the Leg document | unchanged | from phase 1 |

Sculpting made a full rebuild about 15 times slower and single edits slower by several times, but edits of the leg parts still compare well with Fusion's median of 18 s. The cover is the exception at about 1.5 to 2 minutes per edit. Per-part build times of the final sculpted parts: PENDING(per-part build times, final parts); an earlier thigh outer shell built in about 8 s and the inner part in 4 to 5 s.

All seven parameter edits made for the parity audit restored volumes exactly (relative difference 0.0); the table is in the parity section below.

## SolidCraft problems found in phase 2

| Area | Finding | Workaround | Reproducer |
|---|---|---|---|
| Sheet metal | Two collinear bends with a strip between them split the body | None recorded; the frame A floor was built without that pattern | `scratch/frame_a/repro2_*` |
| Fillets | R8 neck blend capped at 4.99 mm; a four-edge vertex fillet fails; a lug root fillet corner fails; R4 at the ear root fails ("a face beside its edge narrows to a point"); R10 impossible (5 mm of barrel) | Use R3 at the ear root; build the R10 saddle fillet after the flat turn so the chain is open | `scratch/sculpt_hip/probe`, `scratch/sculpt_hip/probe2` |
| Fillets and surfaces | Spindle-torus crown plus fillet fails when inserted ("does not certify its net"); conic and G2 fillets return SMLib status 1001; a spline crown refuses an R6 rim (largest 4.93 mm); R8 rim refused (largest 7 mm); R8 and R6.5 rims failed the `thigh_len` 180 edit | Ring-torus plus cone revolved crown, R6 rim; loft, loft plus shell, spline extrusion, sweep, draft and variable fillets work | `scratch/sculpt_leg/repro` |
| Lofts | Loft section on a revolved surface fails ("no radial sector"); union on a coincident face fails | None recorded | `scratch/leg_form` |
| Head surfaces | Loft with a point section and more than two sections; loft leave angle; 8-edge patch; shell after the dome; arch-section loft ripples; `two_distance` fillet; R44 corner with coincident edges; R8 head blends | None recorded beyond the accepted head construction | `scratch/sculpt_top` |
| Scaling | A solid scaled non-uniformly ("squash then scale") cannot be measured or clearance-checked ("face does not certify its net") | Insert it via a STEP round trip | PENDING(reproducer path); the workaround is `build/enclosure_rt.sc` |
| Motion checks | `joint.sweep` work cap ignores `budget_s`; `stopped_at` is misleading when the cap fired | Use the fast checker for sweeps | `scratch/roll_range` |
| Interference checks | `inspect.interference` with `skip_within` missed a 10 mm3 overlap; `inspect.clearance` without `against` measures only the listed bodies | List both sides explicitly; confirm suspect pairs on the whole assembly | PENDING(reproducer path) |
| `inspect.holes` | Depth is pi times diameter for holes cut by an extruded profile; it silently ignores unknown parameters; it misreports a pocket when a fillet follows the pocket cuts | Take depth from the sketch (workaround implied, not recorded) | `scratch/fastcheck/repro/holes_depth.json` |
| Assembly | Reused placements are named after the first placement | Rename after insertion | PENDING(reproducer path) |
| STEP | The re-import loses joints, parameters, timeline, materials and colours (they remain in the file) | Keep JSON as source; use STEP only as a snapshot | `scratch/step_test` |
| Project script (not SolidCraft) | `assemble.insert` in `assemble.py` silently skips a missing part, which can hide a missing carrier | Count bodies after every assembly | `scratch/roll_range` |

## STEP interoperability and release snapshots

Tested on a frozen copy of the whole-robot assembly (142 bodies, 25 components), SolidCraft 0.55.0.
The STEP writer is fast and its geometry is faithful: AP242, millimetres, 19.1 MB written in 0.85 s;
reading it back took 25 s.

| Check | Original | After STEP re-import |
|---|---|---|
| Bodies | 142 | 142 |
| Total volume (mm3) | 10,081,822.26 | 10,081,822.26 |
| Largest per-body volume difference | | 7.5e-4 mm3 |
| Body bounding boxes | | match to 1.8e-6 mm |
| Joints | 28 | 0 |
| Independent read (cadquery/OCP) | | 142 solids, 10,081,776 mm3 (5e-6 relative) |

Survives: all 142 body names and all 25 component names (as products and assembly occurrences),
placements, the one-level assembly tree (the re-import adds a wrapper level), colours in the file
(13 distinct), units. Lost: joints and limits (the re-import is one rigid group), parameters, timeline
and sketches (each body returns as one imported feature), materials (masses change), colours on
SolidCraft's own re-import (they are in the file; cadquery reads them), and instancing (the four legs
are 24 distinct products).

IGES against STEP for one part (`end_frame`): both return one closed body with identical volume
(124,819.82 mm3), bounding box and 83 faces; STEP is smaller (240 KB against 307 KB) and carries
structure and colours.

Releases: `./release.py [--frame A|B] [--name LABEL] [--force]` writes `releases/<date>[-LABEL]/` with one
STEP per custom part (and right-hand variants), the whole-robot STEP, DXF flat patterns, `params.json`,
a tar.gz of the JSON sources, `MANIFEST.json` (CLI version, frame, size and sha256 per file) and
`SHA256SUMS`. A test release (`releases/2026-12-04-test`, frame B, 47 files, 44.6 MB) verifies with
`sha256sum -c`. Frame A's assembly is added once `build/asm_A/tinfox.sc` exists.


## Parity with Fusion v79

The SolidCraft model matches the Fusion Tinfox v79 design on its main interfaces. Roll and hip axes, thigh and shin lengths, the hip bolt pattern and sleeve seats, the roll bearing pair and the 28 mm crank phase agree to within 0.01 mm. The knee linkage closes exactly: the crank follows the knee at -48, -102 and -156 degrees, and the rod is 170.000 mm. Deck and floor thickness and outline, and the frame mass, agree closely. Deliberate differences are the moved knee motor (+3 mm), the ±62 degree roll stops, the cover shape, the dropped rails, the R60 foot sole, the CNC pushrod and the added fork plates. Thigh and shin silhouettes sit inside their documented bands except one 2.04 mm residual on the thigh. Seven parameter edits all restored volumes exactly. Open defects are listed above. Motion, swap and service results predate the final leg rework and remain pending.

Source: frame B shared build of 17:37 against the Fusion v79 mesh cache and reviews (no Fusion calls). Status: M match, D deliberate, X defect or unrecorded, P pending the final integration pass.

Positions are body-frame mm. The Fusion scene and this model are both at the stand pose (0, 30, -60). Status: M = match, D = deliberate, X = defect (including "not recorded in any note"), P = pending. "Note" means `scratch/phase2-notes.txt`.

| # | Item | Fusion v79 | This model | Diff | St | Reason / reference |
|---|---|---|---|---|---|---|
| 1 | Roll axis Y, Z | 68.0, 0.0 | 68.0, 0.0 | 0 | M | Roll motor centre |
| 2 | Hip pitch axis X (Y) | 221.90 (68) | 221.9 (68) | 0 | M | Hip motor centre |
| 3 | Thigh / shin length | 170 / 148 (sole fit 148.3) | 170 / 148 | 0 / -0.3 | M | Knee axle centre and sole fit |
| 4 | Foot sole radius and stand contact | R21.7 fit; lowest point -297.39 | R60 sole, same lowest point in the leg frame; -300.9 at stand | 3.5 mm lower | D | Note "FOOT final"; the MuJoCo contact still uses R22 |
| 5 | Foot envelope (stand bbox) | X 44.0, Y 44.0, Z 43.8 | X 52.9, Y 40.0, Z 57.5 | +8.9 / -4.0 / +13.7 | D | Boot top at z -288 (ankle interface) vs Fusion -298; toe 5 mm longer; no foot band exists |
| 6 | Foot silhouette (compare.py) | target | max 10.49, RMS 5.49 (6.69 below z -298.5) | 0 documented bands | D | Boot above; tolerance not written down |
| 7 | End-frame envelope X | 112 to 184 (72); volume 122.34 cm3 | 112 to 176.9 (64.9); 124.82 cm3 | -7.1; +2.0% | D | New ±62 stop bar replaces the lip at X 184 |
| 8 | End frame Y, Z, thickness | ±97, -46 to 49.25, 13 | same | 0 | M | |
| 9 | Motor window R | 42.8 (mesh min 42.76) | 42.8 (42.76) | 0 | M | |
| 10 | Cradle pad half width | ±42.0 (X to 175.5, Z 34 to 42.8) | ±40.8 (same X, Z) | -1.2 per side | X | Param `pad_half_y` 40.8; not recorded. See row 47 |
| 11 | End-frame holes per frame | 4 hip M4 with Ø8.06 × 1.15 seats, 6 deck, 4 floor, 1 root | 4 hip (same seats), 6 deck, 4 floor, 2 root | root +1 | M | Fusion counts are the review totals halved |
| 12 | Hip bolt pattern | Y ±15, Z ±25, sleeve 8 × 5 | same; Ø8.04 bore with 6 mm land | 0 | M | Sleeves, washers and screws are not bodies here |
| 13 | Deck Y, thickness | Y -100 to 97, Z 49.25 to 52.42 | Y -100 to 100, same Z | +3 on +Y | D | Note: widened 97 to 100 so the deck edge stops the door |
| 14 | Deck holes, volume | 16 holes (12 + 2 + 2); 160.5 cm3 | 39 holes (20 Ø4.5, 4 Ø3.3, 15 Ø2.5); 176.3 cm3 | +23 holes; +15.8 cm3 | D | Receiver, board, cover and bracket holes (REPORT phase 1) |
| 15 | Deck end notches | Present (R5, for cradle and cover) | None (the model deck is a full rectangle) | Model deck has +780 mm2 front and +3007 mm2 rear | X | Not recorded |
| 16 | Floor | Z -49.175 to -46, ±100, 8 holes, 136.67 cm3 | identical; outline max 0.04 | 0 | M | |
| 17 | Roll bearings | 2 × 6810 (50 × 65 × 7), centres 14 apart, X 145.4 to 152.4 / 159.4 to 166.4; spacer 152.4 to 159.4 | same | 0 | M | |
| 18 | Roll housing length and barrel | X 105.8 to 166.4 (60.6, wraps the motor); barrel ~R40 | X 139.5 to 166.4 (27); R43 | -33.7 long; +3 R | X | R43 is recorded (REPORT phase 1). The shorter housing is not. Fusion adds a 6 mm backplate and a 3 mm race cap; this model has a retainer and clamp washer |
| 19 | Hip cup / carrier | X 145.4 to 265.9, Y 19.6 to 97, Z -44 to 47.9; 94.4 cm3 | X 145.6 to 265.9, Y 19.6 to 96, Z ±47.5; 121.2 cm3 (327 g) | volume +28% | D | Mirrored ±62 lugs and sculpt passes; the volume gap is not itemised |
| 20 | Carrier silhouette | | max 20.8 (side, lugs), 14.1 (top), 15.0 (front) | | D | Lugs; no band recorded |
| 21 | Knee motor axial position | back y 77, face 122.4 | 80, 125.4 | +3 | D | REPORT phase 1: printed hub web 5.2 mm instead of 2.2 |
| 22 | Knee bearings 6001 | 12 × 28 × 8, y 121 to 129 and 145 to 153 | y 123 to 131 and 147 to 155 | +2 shift; spacing equal | D | Shin and cheek stack shifted for the knee-motor change |
| 23 | Knee axle | Ø12 axle, y 117.4 to 162 (44.6), M5 bolt | Ø12 sleeve, y 122 to 156 (34), M8 bolt (not a body) | -10.6 long; M5 to M8 | X | Only in INTERFACES; no reason given |
| 24 | Crank radius / phase | pivot centre (213.25, 26.63) = r 28, 78° | (213.25, 26.63) | 0.00 | M | `parameters.json` and `model/README.md` still say 22 mm (stale) |
| 25 | Crank body | y 122.4 to 154, z -18 to 37.13, 14.8 cm3 | y 125.4 to 150.3, z -18 to 35.7, 11.8 cm3 | fork face 3.7 shorter | X | Not recorded; fork gap and sleeve below are equal |
| 26 | Fork gap / sleeve span | 8.75 / 18.6 (sleeve y 128.7 to 147.3) | 8.75 / 18.6 (131.7 to 150.3) | 0 (+3 in y) | M | |
| 27 | Pushrod | 170.0 centre to centre; printed eyes 8.36 thick on an M6 rod, y centre 138 | 170.000; 6.35 plate, y 137.8 to 144.2 (centre 141) | -2.0 thick; +3 y | D | CNC variant per `design/knee-linkage-pivots.md`; Fusion v79 still carries the test pushrod |
| 28 | Minimum moment arm, knee -156 to -48 | 12.93 stated (r22 era); the r28 geometry gives 16.46 | 16.458 at -48 and -156 (28.0 at -102); arm at hip = arm at knee | +3.5 vs the stated figure | M | Stated figure is stale |
| 29 | Linkage closure (knee driven to -48 / -102 / -156 on a copy) | parallelogram | crank = knee exactly; rod 170.000; both pin radii 28.000 | 0 | M | `drive_knee_out.json` |
| 30 | Overall width across thighs | ±165 (330); fastener heads to ±171.2 | ±167.0 (334); foot ±159 vs ±157 | +4.0 | D | Shifted outboard of the knee motor (row 21) plus a thicker outer thigh |
| 31 | Standing height | ground 297.4 below the roll axis; 248.2 under the floor | 300.9; 251.7 | +3.5 | D | Row 4 |
| 32 | Total mass | 17 kg load case (hand estimate; the CAD value of 69.9 kg is unusable) | 16.612 kg model materials (packs 2 × 895 g) | -0.39 kg (-2.3%) | M | |
| 33 | Frame mass | 1.463 kg (volume × 2.7) | 1.519 kg (337 × 2 + 476 + 369 g) | +56 g | D | Rows 7 and 14 |
| 34 | Cover front X | 100.1 above the deck | 112.2 | +12.1 | D | Note "cover final" (front 112.5) |
| 35 | Cover crown Z | 111.0 | 113.0 | +2.0 | D | Same note |
| 36 | Cover half width | ±113.0 (wraps rails and doors) | ±96.7 | -16.3 | D | Note: rails dropped, cover seats on the deck |
| 37 | Cover rear | X -169.7 (overhangs the deck) | X -144.7 | +25 | X | Not recorded; the board area is the same |
| 38 | Cover outline | | max 12.5 side, 12.1 top, 2.0 front outside Fusion; 27.1 / 25.1 / 18.2 inside | | D | Rows 34 to 37; no band recorded |
| 39 | Head cradle + hood vs cradle + fascia | X 105.9 to 293.7, ±98.1, Z -39.6 to 101; 166 cm3 | X 117 to 292.4, ±100, Z -37 to 100; 252 cm3 | max 19.0 side, 19.6 top, 41.9 front | D | Note "head final"; no band recorded |
| 40 | Thigh silhouette | | raw max 7.00 (inside, hub top; band 7.2), RMS 2.54; outside the 5 bands max 2.04 at z -161.4 (RMS 0.39) | | D | `leg_form/targets.json` bands; the 2.04 residual sits just below the fork band |
| 41 | Shin silhouette | | raw max 16.0 (foot zone); outside the 4 bands max 0.30 (RMS 0.09) | | D | `shin2/deviations.json` |
| 42 | Roll limits | ±60 mechanical; working -3/+47; stops -11 inward (frame lip), +51 outward (cup lug) | ±62 both ways | +2 / +51 inward | D | Note "ROLL STOPS FINAL" |
| 43 | Roll sign | Outward positive on both sides | All four axes are +X, so FR and RR positive is inward | sign flips on the right side | X | Verified by driving: FL_roll +20 moves the knee y 139 to 185; FR_roll +20 moves it -139 to -84. Limits are symmetric, so only imported pose data is affected |
| 44 | Hip, knee limits and zero | Hip -90/200 front, -30/260 rear; knee -156/-48; zero leg down; stand (0, 30, -60) | identical | 0 | M | |
| 45 | Working limits and angle-guard cells | Present (698 poses; cells) | None; only mechanical limits | | X | Note: "angle-guard cells needed" |
| 46 | Roll stop contact | Outward: first contact 51°, 2.08 mm at 47°; inward 2.67 mm at -3° | ±62.0 contact; 0.785 mm at 61° | | P | Frame-B stop verified on the real end frame; final-build sweep pending |
| 47 | 698-pose sweep | Pass: end frame 2.67, enclosure 6.50, rail 8.1, deck 23 | Earlier sculpted leg (17:00, before the leg rework): 0 collisions, min non-adjacent 1.2508 (thigh to pushrod), carrier to end frame 3.25 | | P | Final leg rework not swept; static check 0 overlaps on 150 bodies per note (not rerun) |
| 48 | Leg swap (+1.5 X, then outward, 0.35 down per mm) | 0 hits, min 0.35 mm | Phase 1: 0.5 mm. Earlier sculpted run: 0.041 mm (retainer and housing corner to the pad edge). Note says 1.0 mm | | P | Conflict between the run and the note; rerun after the pad fix (row 10) |
| 49 | Pack withdrawal | 140 mm along +Y: 0.10 mm to the carrier (seated), 0.7 latch to enclosure, 2.25 deck | 220 mm along +Y: 0.14 mm receiver (seated), 0.3 floor, ≥3.5 elsewhere | | P | Earlier sculpted run; not rerun |
| 50 | Cover lift | Enclosure removal is the service step; core roof gap 2.9 | +Z 120 mm: 0.5 deck (sliding), 1.03 logic parts, 1.33 core parts, 3.2 end frame | | P | Earlier sculpted run |
| 51 | Doors | Hinged, swing 0 to 95°: 0.30 hinge, 3.96 / 2.1 to rails | Removable panel, 40 mm path: 0.3 floor, 0.5 deck, 1.5 motor | no swing | D | Note: doors hook the floor and take 2 fin screws; no rails |
| 52 | Tool access | Hip key straight to r 4.5 (8 of 8); 2 screws have only a 35° L-key arc | Hip bolts 8 of 8 free, free tool radius ≥ 6.0; deck 15 of 20 free (5 under boards); cover 4 of 4 | | P | Earlier sculpted run; no L-key arc measured |
| 53 | Board placement and fit | Core X -23 to 93, logic X -136 to -26 (Z 82.4 / 72.4); USB-C room 11 mm vs 25 (fail) | Core X -17 to 99, logic -133 to -23 (same Z); breakout unplaced; min cover gap 1.05 mm | +6 / +3 in X | P | Open on both sides |
| 54 | Parameter edit and restore (7 edits) | Edit median 18 s (3 to 5 min on the Leg); volumes restored exactly | All volumes restored with relative difference 0.0 (table below) | | M | `param_edit_*.json` |

Parameter edit times (edit / restore, seconds). Each part was edited, saved as a copy, set back to the original value, and its volume compared with the original:

| Part | Parameter | Edit / restore | Volume change under the edit |
|---|---|---|---|
| Carrier | `hip_px` +3 | 7.2 / 7.6 | +3.9 cm3 |
| End frame | `hip_px` +3 | 0.7 / 0.7 | none (not a driver of this part) |
| End frame (extra test) | `frame_window_r` 44 | 1.3 / 1.1 | -4.1 cm3 |
| End frame (extra test) | `frame_t` 14 | 1.2 / 1.2 | +6.0 cm3 |
| Thigh inner | `thigh_len` +5 | 13.0 / 13.2 | +1.6 cm3 |
| Pushrod | `thigh_len` +5 | 0.7 / 0.6 | +0.3 cm3 |
| Roll housing | `brg_gap` 8 | 2.9 / 2.9 | +2.4 cm3 |
| Enclosure | `deck_z` +1 | 129 / 90 | -2.9 cm3 |
| Shin inner | `shin_len` +4 | 4.1 / 4.1 | +1.7 cm3 |

Parts present in Fusion v79 but absent here, and the reverse (item 7):

| # | Part | Disposition |
|---|---|---|
| 55 | Rails (left and right) | Absent. D: note "rails dropped" (-2 printed rails, -4 M4 × 8). |
| 56 | Structural lower body shell | Absent, with no note. X. |
| 57 | Lid fans ×2 | Absent, with no note. X. |
| 58 | Status display, dial, button, wordmarks, serials | Absent as bodies. The cover has a display recess and a TINFOX deboss. D, per cover final. |
| 59 | Low sensor hood | Replaced by the fascia, bezel and camera stand-ins (row 39). D. |
| 60 | Rail-mounted sensor cradle | Replaced by a printed cradle (268 g) on the end-frame pad; Fusion's cradle was rail-mounted. D. |
| 61 | L2 sensor reference | Replaced by a lidar puck stand-in (X 120 to 210, Z 100 to 148, 627 g). The Fusion body is 75 × 75 × 65 at Z 77 to 142, so the envelope differs. X. |
| 62 | Knee-port cable stubs (socket, plug, boot, cable) | Absent. Note: stubs only need to turn at about r 50. X. |
| 63 | Fasteners as bodies | Absent: screws, nuts, washers, hip sleeves and washers. Only knee-axle, pivot and roll-clamp parts are bodies. D. |
| 64 | Compression tubes | Absent as bodies (4 M3 × 35 tubes, 1 M4 × 40 tube, dowels per the notes). D: modelled by holes only. |
| 65 | Fork plates (6061, 5 mm, 2 per leg) | New here: the printed fork failed the 2× load check. D, per the "THIGH FINAL" note. |
| 66 | Pack receiver and block keeper | New here. Fusion has a contact carrier, four-blade terminal references and latch parts. Fusion packs measure 89.2 × 136.4 × 82.5 mm vs 86.4 × 134.6 × 88.9 here. D, for the pack stand-in. |
| 67 | Bay bracket and boards (core, logic, power) | New here. In Fusion the boards exist only as review text. D. |
| 68 | Frame A parts | Alternative frame in this model only. D, per the notes. |

### Open items for the owner from the parity audit

1. The leg-swap clearance is in conflict. An earlier sculpted-leg run measured 0.041 mm between the retainer/housing corner and the pad edge. The note says 1.0 mm, and Fusion reports 0.35 mm. The pad is also 1.2 mm per side narrower than Fusion (row 10). Fix the pad width, or accept 0.04 mm, then rerun the swap check.
2. All motion and service results are from before the leg rework. Rerun the 698-pose sweep, leg swap, pack, cover, door and tool-access checks on the final build, which is the pending integration pass.
3. The roll sign convention differs: the right-leg roll joints are inward-positive here. Decide whether to flip FR and RR so that Fusion's `joint_range.json` poses apply directly.
4. There are no working-range limits or angle-guard cells here, only mechanical limits. The note says guard cells are needed for the tucked-leg and door corners.
5. The roll housing is 27 mm long and does not wrap the motor, where Fusion's housing is 60.6 mm and does. Decide whether that is intended.
6. The cover stops at the deck edge and is ±96.7 wide. Fusion's cover overhangs the rear by 25 mm and is ±113 wide. Confirm the rear and side extents.
7. The knee axle is a Ø12 sleeve with an M8 bolt here and a Ø12 axle with an M5 bolt in Fusion. This adds a fastener variant, and no reason is recorded.
8. The deck has no end notches and the crank fork is 3.7 mm shorter than Fusion's. Neither is recorded as deliberate.
9. Fusion's `parameters.json` and `model/README.md` still say crank radius 22 mm and moment arm 12.93 mm. The v79 geometry is 28 mm and 16.46 mm. Update the Fusion documentation so parity checks stop reading the old values.
10. The R60 foot sole puts ground contact 3.5 mm lower at stand than Fusion's. The MuJoCo contact model still uses R22. The thigh also has a 2.04 mm residual outside its deviation bands, at the fork bottom (z -161.4).

## Breakout board and wiring

PENDING(harness): section text

## Decisions for the owner

Each entry gives the options and the consequence of each.

1. Frame variant. Options: (a) frame A, flat 6061 end walls: 7 pieces, 24 screws, 1.46 kg, 150 to 300 USD per robot estimated with printed stop blocks (230 to 475 USD with CNC stop blocks), twist 0.27 to 0.30 degrees by hand; (b) frame B, the layout carried from Fusion v79: 4 pieces, 1.52 kg, 350 to 750 USD, twist 0.33 to 0.46 degrees with its floor joint at the slip limit. Consequence: the choice fixes which shop files are made and which integration numbers apply; frame A's closest leg-swap gap and tool access remain to be confirmed on the shared build, and frame A departs further from Fusion v79.
2. Roll stop block material (frame A) or lug material (frame B). Options: printed PETG-CF (about 5 USD) or CNC 6061 (80 to 180 USD per pair). Consequence: the printed block must be shown to carry the contact load at about 590 N (PENDING(stop block stress, printed PETG-CF, at 590 N)); 6061 costs more but is the safer path.
3. Fork plates in the thigh. Options: adopt the two 5 mm 6061 plates per leg (8 laser-cut pieces per robot, one part number, no extra screws; printed cheeks then pass at 11.3 MPa); or keep the printed fork, which fails at about 147 MPa against 15 MPa; or change the fork architecture. Consequence: the Fusion fork fails the same check (52 to 68 MPa), so the same decision applies to the Fusion design.
4. Shin material. Options: 6061 halves (CNC, two setups each; worst point 12 percent of yield), or a printed shin for fit checks and low load only (it fails 15 MPa at twice operating load by up to 2.2 times), or a thicker silhouette (departs from the Fusion outline). Consequence: the printed shin cannot be called a working part under the stated rule.
5. Knee bearing capacity. The two 6001 bearings reach 2.7 kN per knee at twice operating load against a static capacity of 2.36 kN (4.4 kN in abuse). Options not evaluated in phase 2: accept the 1.15 times excess in a two-times case, widen the 24.8 mm spacing, or use larger bearings. Consequence: a change affects the shin, the thigh cheeks and the knee-motor position.
6. Working limits and angle-guard cells. SolidCraft has only mechanical limits (+-62 degrees roll). Front legs with the hip above about 40 degrees hit the end-frame corner or the door outward at +20.6 to +72.9 degrees and about -12 degrees inward. Options: adopt Fusion's working limits and guard cells, or reshape the corner and door. Consequence: without them the controller can command collisions.
7. Roll sign. All four roll axes point along +X here, so a positive roll on the right legs is inward, while Fusion's joint data are outward positive. Options: flip the right-side joints, or convert Fusion's pose data. Consequence: pose data imported from Fusion is mirrored on the right until chosen.
8. Roll housing length. The housing here is 27 mm and does not wrap the motor; Fusion's is 60.6 mm and does. Options: lengthen it, or accept the short housing. Consequence: motor support and the housing mass.
9. Cover extents. Here the cover is +-96.7 mm wide and ends at the deck rear (X -144.7 mm); Fusion's is +-113 mm and overhangs the rear by 25 mm. Options: confirm or restore the Fusion extents. Consequence: board space and the look of the rear.
10. Pad width and leg-swap clearance. The cradle pad is 1.2 mm narrower per side than Fusion's (40.8 against 42.0 mm). An earlier run measured 0.041 mm of leg-swap clearance, while another record says 1.0 mm. Options: restore the pad width, or accept the small gap and rerun the swap check. Consequence: a 0.04 mm gap means the leg cannot be removed in practice.
11. Unrecorded differences from Fusion v79: the knee axle (a 12 mm sleeve with an M8 bolt here against a 12 mm axle with an M5 bolt, which adds a fastener variant), the crank fork 3.7 mm shorter, the deck without end notches, and absent bodies (lower body shell, two lid fans, cable stubs, a different L2 sensor envelope). Options: approve each as deliberate with a reason, or revert. Consequence: the parity condition cannot be met while they are unrecorded.
12. Foot and thigh deviations. The R60 foot sole puts ground contact 3.5 mm lower at stand than Fusion's (the MuJoCo contact model still uses R22), and the foot silhouette has no written tolerance; the thigh has a 2.04 mm residual outside its bands at the fork bottom (z -161.4 mm). Options: approve and update the MuJoCo contact, or revert the sole and reduce the residual. Consequence: stand height and the simulator contact differ from Fusion until changed.
13. Fusion documentation. Fusion's `parameters.json` and `model/README.md` still say crank radius 22 mm and moment arm 12.93 mm; the v79 geometry is 28 mm and 16.46 mm. Option: correct the Fusion documents. Consequence: parity checks keep reading the old values otherwise.
14. Breakout board position. Phase 1 found no position for the 163 x 69 mm board that meets the hand-space rules; the result of the placement work is PENDING(harness): breakout board position and the option chosen. Consequence: condition 1 below cannot be met without it.
15. Timing of the source-of-truth decision and shop files. The owner decides at the end of the sequence; the shop files for the chosen frame follow the frame choice, and the vendor rules check is PENDING(shop files): result against the vendor's published rules. Project instructions (`AGENTS.md`) were not changed.

## Recommendation after phase 2

Where SolidCraft is now adequate as the working model. It builds the whole sculpted robot (150 and 153 bodies) from text sources, with zero static interference on both frames. Seven parameter edits restored volumes exactly. Interfaces and linkage geometry match Fusion v79 to within 0.01 mm, and the knee loop closes exactly. The fast checker gives 698-pose sweeps in about 15 s with distance accuracy of 0.046 mm. STEP round-trips reproduce volume to 5e-6 relative error. For layout, mechanism, fit, clearance and structural hand checks it is faster than Fusion, even after sculpting (a full rebuild takes 100 s, and most single edits 1 to 13 s).

What still blocks making it the source of truth, against the three conditions:

1. Every custom part modelled, including breakout placement and wiring. Not met: the breakout board has no placement and the harness result is PENDING(harness): status of breakout placement and wiring routes. Fasteners, the compression tubes and the knee-port cable stubs are not bodies, the cover must go through a STEP round trip because the kernel cannot measure it, and the printed shin and thigh fork fail the 15 MPa rule at twice the operating load, so they are not yet working parts.
2. Parity with Fusion v79, with deliberate differences approved. Not met: 68 items audited, with deliberate differences recorded (moved knee motor, +-62 degree stops, dropped rails, R60 sole, fork plates) but twelve rows still marked X, defect or unrecorded (including pad width, deck notches, crank fork, knee axle, housing length, cover rear, roll sign, guard cells, L2 envelope), and motion, swap and service results await the integration pass (PENDING(integration)).
3. Shop files for the chosen frame passing the vendor's published rules. Not met: no frame is chosen, no shop files exist, and the machinability check confirms face visibility, not cutter fit. Result: PENDING(shop files): frame choice and vendor rules check.

SolidCraft has no CAM, finite element analysis or drawings, and its STEP re-import loses joints, parameters and materials, so Fusion remains the route for manufacturing output and the reference for the structural re-check. The recommendation is to keep SolidCraft as the working model for sculpted-shape iteration and clearance checks, finish the integration pass and the owner decisions above, and revisit the source-of-truth question when all three conditions are met.
