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

No location in the current body meets the breakout board's service rules on either frame: every
candidate falls 24 to 96 mm short (flat under the cover, stacked over the logic or core board, upright
or flat in the -Y bay, under the deck, under the floor, on the -Y panel, or split in two). The smallest
change found swaps two power boards: the breakout stands upright in a -Y bay deepened by 34 mm, with
its fuses reached through the side door, and the computer power board stacks above the logic board
under a rear cover raised by 37 mm. This was built only as a private copy; the shared board stack is
unchanged, and the change needs an owner decision because it alters the floor, the -Y door, the bay
bracket, the cover and the deck.

A first harness model exists (`parts/harness.json` for the body-fixed runs, leg loops in
`scratch/harness/loops/`): twelve 14 AWG motor power leads and four CAN chains, trunks through the lower
corridors, a 90 mm slack loop across each roll joint sized for +-62 degrees, and a rolling loop on a
49 mm radius across each hip pitch joint. On a private build the 698-pose sweep is clear for walking
and trotting, but the pitch loops are pinched by up to 3 mm in self-right and sit poses, several runs
overlap the carrier, thigh port, frame A end wall and floor, and many bends are below five times the
cable diameter (none meets the flexing radius of the 14 AWG wire). The wiring is therefore modelled
but not yet valid. Details and the list of part changes it needs are in `scratch/harness/harness-report.md`.

### Breakout board: option set for the owner

Tags: [P] = taken from the previous report, [M] = measured from a file, [E] = my estimate. Full working is in `scratch/breakout_options/notes.md`.

**Lead lengths.** Each motor lead = body trunk T (depends on the option) + a leg-side part that is the same for every option. I derived the leg-side parts from `runs.json` [M] by subtracting the trunk from each total.

| Lead | FL | FR | RL | RR |
|---|---|---|---|---|
| Roll | 97 | 66 | 49 | 114 |
| Hip | 225 | 151 | 134 | 242 |
| Knee | 405 | 590 | 520 | 476 |

- **Knee leads:** all four exceed D67's 0.4 m (the full wording is "motor leads 0.4 m or less") for any breakout position, even with T = 0.
- **Previous layout:** its six leads over 0.4 m were FL hip 426, RR hip 420 and the four knees (606, 768, 721, 654) [P].
- **Relaxation that would pass all of them:** CHANGES.md:259 already allows 1.5 m on the longest lead when the 240 ohm terminator sits at the motor end, which D74 now does. So D67 could be restated as "0.4 m for roll and hip leads, 1.5 m for knee leads".
- **T estimates** are Manhattan paths from the plug row to the end-frame bottom gate, plus 45 mm for plug room and slack, ±40 [E].

| Option and placement | Body change | Added pieces and screws | Cables: link vs 0.5 m (D54), leads vs 0.4 m (D67) | Rule met or missed | Frame A vs B | Other costs |
|---|---|---|---|---|---|---|
| **(a)** Swap with the computer power board. Breakout upright at X ±81.5, Z -50..19, Y -72. Fuses face the -Y door. Door off to reach them. | Bay floor 34 mm deeper (24 mm with R13 bends) [P]. Door +34. Bracket +34 with windows. Cover rear step +37. Deck slot. Keeper notches [P]. | New bracket plus the carrier window, clamp boss and larger thigh port from the previous list [P]. Screw counts not stated. | Link 283 [P], passes. T 178–201 [P]. Six leads over 0.4 m (listed above). | 34 mm variant meets D40 and D41 (D41 line quoted in notes). The 24 mm variant misses D41 R18 by 5 mm. The computer power board over the logic board leaves 20 mm over the logic parts (94 to 114). That is exactly the Jetson-fuse minimum, and it blocks screwdriver access to the logic screw terminals. Board cooling unchecked [P]. | Same on both frames. Frame A's bent floor needs the same 34 mm pocket, and its end-wall gate also needs opening [P]. | Rear cover is 37 mm taller, so lidar rear view is unverified. Pack withdrawal (+Y) is unaffected. Leg swap is by unplugging through the door. |
| **(b)** Posts as drawn (three pads, D62). The breakout sits 10 mm below the core edge, with PCB Z 70.8..72.4. | Fit needs +14 mm of length (256 vs 242 [P]). | Three M5 posts, no cable. | Link 0. T ≈ 250 [E], through a deck slot. Hips FL 475, RR 492 and FR 401 exceed. | **Misses** the fit by 14 mm. Under-plug clearance is 70.8 − 52.4 = 18.4 vs 20, a miss of 1.6 mm. Fuse tops at 91.4 fit under the cover. | Same. | Plugs beside the core are hand-gripped from above, so the cover must come off. |
| **(b′)** Breakout over the core. | Post 41.5 mm. Cover crown to ≥149.1, a rise of +39 at the crown, +42 at \|Y\| 65 and +48 at \|Y\| 81. Over X -70..105 and \|Y\| ≤ 62 [E]. | The 10 mm standoffs become 41.5 mm. | T ≈ 290–320 [E]. Nine of 12 leads exceed 0.4 m: 4 knees, 4 hips and RR roll. | Stack: core top 105.5 + 20 under-plug = PCB bottom 125.5, which also clears the core's own 40 mm (84.0 + 40 = 124.0). Core fuse clearance is kept, with 41.5 mm above the core board. Cover would need the roof raise. | Same on both frames. | The lidar's rear view is blocked by the tall roof. Cooling for the core is worse. |
| **(c1)** Upright on the -Y door side, as the previous report did. | Needs 119 mm of height, bay is 95.25, so 23.75 short (33.75 with R18 bends) [P]. The computer power board must also move (21 mm overlap) [P]. | n/a | Same as (a). | **Misses** by 23.75 mm. The plug zone is 25 mm per side (10 plug + 15 cable room). Fitting 95.25 would leave 13.1 mm per side, which is 3 mm of cable room after the plug. | Same. | Same as (a). |
| **(c2)** On the bay's end walls (X ±96). | None can host it. | n/a | n/a | **No wall exists** at X ±96: only the floor edge, the keeper and the receiver. Behind it is a pocket 36.45 deep, 57.4 wide and 95.25 tall. The board does not fit any orientation: 163 vs 95.25 along Z, plus 69 vs 57.4 across. | Frame A's end walls are at 132.45..145.45, 3/8 in. | n/a |
| **(c3)** On the +Y pack door side. | None remains. | n/a | n/a | Packs fill \|X\| ≤ 94.6, Y > -38, up to the door. Only a 15.6 mm gap between them and 6.35 mm above remain [facts]. | n/a | n/a |
| **(d)** Under the floor in a belly pocket, board upside down, X ±81.5, plugs at Y ≈ ±34. | Pocket about 45 mm [P] (19 fuse + 1.6 PCB + clearance). A flush pan needs the whole belly lowered 45 mm. | Pocket, pan, floor hole for the link. | Link ≈ 340–400 [E] (vertical 154 plus lateral). T ≈ 130–170 [E], the best of all. Only knees plus maybe FL/RR hip. | D58 "smooth belly pan (no box)" is missed. Hand space is met with the pan off. | Same pocket. Frame A's bent floor edge is untested. | Robot must be flipped or tilted to service. Leg clearance to a lower belly is unverified. Between the packs (15.6 mm) and above them (6.35 mm) is dead. |
| **(e1)** Behind the rear cover. | The 34.45 mm between the rear roll motors and the end frame, \|Y\| < 28.7, is too small. Beyond X -145.45 only 32.4 mm remains before the hip cups. | n/a | Link ≈ 420 [E], tight. Rear T ≈ 135. Front legs T ≈ 415, so all front roll and hip leads exceed. | Space missed by ≥130 mm. | Same. | Hip cups at X -221.9, thighs at \|Y\| > 74 and roll ±62 sweep the area [unverified]. |
| **(e2)** Under the head cradle. | Cradle pad X 146..175.5, Z ≥ 34: 32 mm deep. | n/a | Link ≈ 270 [E]. | Same shortfall as e1. Roll sweep blocks it. | Same. | Blocks the head's service path. |
| **(e3)** Pod on the cover roof. Roof Z 113 crown, PCB ≥ 133. Fuses and plugs open to air. | Cover opening and pad. | Standoffs, cover penetration. | Link ≈ 200 [E]. T ≈ 370–450 [E]. All hips exceed and the front roll leads exceed. | Hand space met (20 mm under, nothing above). | Same. | Lidar blind sector ≈ 45° rear (119 mm wide at 143 mm) [E]. Leads leave through the cover opening. Rear-face shelf at deck level conflicts with rear thighs (hip range 13–152°, unverified). |
| **(e4)** Hanging under the roof. | No fit. | n/a | Link ≈ 100. | Free height is 15.8 mm over the logic board and 4.3 over the core, vs ≥ 60.6 needed (1.6 PCB + 19 fuse + 40 access). | n/a | n/a |

**Ranking, smallest total change first**
1. **(e3) roof pod.** Needs only a cover opening, but 4 knee, 4 hip and 4 front roll leads run long. Relax D67 as above and accept the rear lidar sector.
2. **(a) swap.** A cluster of body changes (floor 34 mm, door 34 mm, cover +37 mm) but meets D40 and D41. To avoid the floor and door, give up the 24 mm variant's R18 bend. To avoid the cover, accept a blocked screwdriver on the logic board.
3. **(d) belly pocket.** One floor change of 45 mm with the best leads, but it breaks D58. The only fix is to treat the pocket as part of the pan.
4. **(b)/(c1).** (b): relax under-plug to 18.4 mm and no 14 mm relaxation exists. (c1): needs 119 vs 95.25. Relax cable room to 3 mm (not credible) or add a deck slot for the top row.
5. **(c2), (c3), (e1), (e2), (e4).** No relaxation makes them fit.
