# Chassis E: small body, symmetric shoulder extension

Working method: the elegant-part-design skill (invoked), applied to every exterior piece.

## Form brief

1. **Primary gesture:** one body silhouette. A crowned light roof runs from the pack front over the front shoulders, whose flanks slope down and wrap the roll drums, and on into the tapering nose and the dome collar. The rear shoulders repeat the same flank and drum wrap under the packs. One dark lower body with a slightly barrelled flank runs the full length below.
2. **Datums:**
   - The z 56 level split is the lid/tub parting face.
   - The roof crown passes through z 76 at the track edges, so the flush T-tracks sit in planar spot faces. The screw counterbores sit on spot faces at the crown apex.
   - The brow root sits on the end-frame front plane, x = e_fo, with a 0.8 reveal.
3. **Section language:** a gently crowned roof (R 400), then an R1 shoulder, then a straight 50° flank. The flank runs tangent onto a lobe arc concentric with each roll drum (drum rim 45.7 + 2 air + skin). The dark flank is one R 700 arc: about 2 mm of barrel, meeting the lid at e_hw. Below it is an R1 bottom round. The same sections hold from the rear shoulders to the nose.
4. **Radius family** (parameters):
   - `e_R1` 9 is the perimeter round on every plan cut and the crown shoulder in the section.
   - `e_plan_r` = 2·R1 is used for the convex plan corners and the flat-topped rear shoulder, so that R1 can roll around and across them.
   - `e_R2` 3.5 is for feature blends, window corners and milled inside corners.
   - `e_R3` 0.8 is for edge breaks.
   - Concave plan curves are at least 1.5 R1.
5. **Joints, splits and colour:**
   - Light pieces: the lid, and the brow with its collar.
   - Dark pieces: the tub, the belly, the nose and the dock.
   - Every split is on a flat boundary with a 0.8 reveal: z 56, z −50.5 and the plane x = e_fo.
   - Metal stays inside the skin.

## Form masters (what the exterior is built from)

The earlier exterior was built differently. The small-body clearance polygons were extruded vertically and given constant rounds, which made boxes. That was the wrong set of sketches: those polygons are inner bounds, not form curves. They are now kept as checks. The exterior is now built from these masters, all made of tangent (G1) lines and arcs. Arcs, not splines, because the defining conditions are exact tangencies: the flank tangent to the drum-concentric lobe, and the crown through the track edges. A fitted spline would only approximate them.

| Master | Where | Curves | Driven by |
|---|---|---|---|
| Upper section | `upper_section()`, YZ | bottom line, 2 lobe arcs, 2 flank lines, crown arc, 2 R1 shoulders (8) | `e_crown_r`, `e_roof_c`, `e_flank_a`, `e_lobe_r`, `roll_y` |
| Rear section | same, `flat=` | 2 lobe arcs, 2 flanks, flat top, 2 shoulders at 2·R1, bottom (8) | as above, plus the pack seat `e_pack_z0` |
| Front plan | `front_plan()`, XY | 12 lines + 12 tangent arcs: waist, 60° S-flare (R40/R40), lobe ends, R13.5 roots, nose taper, nose end | `e_hw`, `e_flare_*`, `e_lobe_x1`, `e_nose_*` |
| Side | `upper_master()`, XZ | 8 lines + 2 R20 arcs: the underside rising over the hip-pitch motors | `e_zup`, `e_brow_zb` |
| Lower section | `lower_section()`, YZ | top line, 2 barrel arcs R700, bottom line, 2 R1 rounds (6) | `e_hw`, `e_bot_hw`, `e_bot_z`, `e_bar_r` |
| Collar | `collar()`, revolved | half-section: back disc, ring, R1 back round, R3 lip | L2 size and pitch |

**How the pieces are built:**
- **Lid and brow:** front plan ∩ upper section ∩ side, followed by each piece's split cuts, then the R1 perimeter round (one tangent chain per side), then a hollow.
- **Dock:** the rear section, ended by its two planar faces, each rounded as one chain.
- **Tub, belly and nose:** bands of the lower section. The tub's ends take an R1 round; the nose lofts from the lower section to the camera face.
- **Hollowing:** the plan and section masters are offset inward by the skin and cut out. `solid.shell` refuses the blended faces.

**Loft and rails are not used for the upper body.** The upper section is constant along x over the shoulders, so extruding it is exact, and the plan only bounds it. A loft would reproduce the same surfaces with more sections.

**Inner bounds that the masters are checked against (static check):**
- the boards, fans, packs and camera;
- the drums, with the lobe skin concentric at 2 mm;
- the end frames, which are cleared by the DrumClear and FrameClear cuts.

## Structure and the frame-top tie

**The frame-top tie is the spine.** It is a 6061 plate, 6.35 × 40, under the lid between the T-tracks, at z 61.4..67.75.
- It bolts to the front-frame post with 4 M4.
- It bolts to the deck's bent riser tongue with 4 M4 from above.
- The lid takes it with 4 M3 through flat-land counterbores.

**Assembly order.** The frames, floor and deck go on first. The boards and tub follow, then the spine, then the lid. So the lid stays removable and the boards go in from above before the spine.

**The cost.** The spine covers the logic board's centre 40 mm. To remove the logic board, take the spine off first. Keep the logic top plugs out of |y| < 22.

**Stiffness check (E: hand estimate, beam model, not FE).**
- Torsion of the frame pair is carried by lateral bending of two chords between the end frames:
  - the top chord is the spine;
  - the bottom chord is the floor sheet: two 19 mm strips beside the 116 × 90 opening.
- Both chords are fixed at both ends, h ≈ 112 apart: k_t = (k_s k_f / (k_s + k_f)) h².
- The spine over about 200 gives about 3,500 N/mm. The floor strips give about 800 N/mm.
- Together that is about 145 N·m/deg: 0.23° at the 33.8 N·m torsion case, against the 0.5° limit (frame A torsion model).
- This assumes moment-rigid joints. Each joint is a 4-M4 group with a couple capacity of about 30–48 N·m at friction μ 0.2 (E), so a joint can slip at the design torque.
  - Two remedies: dowel pins (2 × Ø4 per joint), or bonded and screwed joints.
  - Confidence: medium on the order of magnitude, low on the joint slip; an FE run or a twist test should settle it.
- Vertical bending: the chord force is about 170 N, which is trivial.

**End frames are reshaped to the body:**
- the 194-wide top beam is cut back to the lead-gate floor (|y| ≤ 46);
- the bottom bar meets the floor sheet;
- the actuator windows, hip taps, roll-stop bar and lead reliefs are unchanged;
- the front frame grows a post for the spine and the brow;
- the rear frame has a deck land.

They are two different machined parts, a stated DFMA trade: a post on the rear frame would hit the packs.

**Brake resistor.** The rear frame's inner face carries 4 M3 taps as a land; there is no part yet.

## Changes from the small-body layout (and why)

- **Packs raised 5.2** (underside z 57.1). They now sit on the deck plus the 4.675 dock tray; the layout's 51.9 overlapped the deck.
- **Camera reserve moved 5.8 forward** (x 174.3..192.3) so it clears the floor sheet.
- **PDN2, now 100 × 64, upright.** Its position follows from the board, not from the lid:
  - Its bottom stays at z −15.1, so the fin band still covers the booster fan's 60 mm face (z −11..49). The fin channel has not moved and the fan pocket is unchanged.
  - Its top is at 48.9, below the split. Its front edge is 1 mm behind the logic board (x 46), because its top is above the logic PCB underside. Its rear edge is then at x −54, 8 mm ahead of the booster face, which leaves room for the shroud.
  - The five plugs mate upward and have 24.7 mm to the lid ceiling, which is room for XT30 grip and cable bends. Plug service is with the lid off.
- **Core C_PROT_DAMP** (330 µF, Ø12.5 × 25) sits at body (34.5, −42.5). This uses the board-to-body mapping from the heatsink patch; **verify it against the core layout.**
  - It hangs 4.5 below the other core parts, to z −50.3, which is 0.2 above the belly-fan frame.
  - It passes through a notch in the floor opening, |y| to 49.75 over 15.5 mm. That leaves a 14 mm floor strip locally and has a negligible effect on the tie.
  - It is modelled as `CoreCap` in both board sets.
- **The rear closure is dropped.** The region behind the rear frame holds the stop bar, the hip ears and the carrier fingers. The channel ahead of it is closed by the belly, deck, tub and dock.
- **Belly pod → belly.** The lower body deepens to z −83.7 over its full length, with the 120 fan inside.
- **Shoulders.** These are the drum-concentric lobes of the section master.
  - At the front they belong to the lid, from the tub end to the end-frame inner face.
  - At the rear they belong to the dock, under the packs, with a flat top at the pack seat (57.1) instead of the crown.
  - The lobe skins run 2 mm outside the drum rims. They also cover the drums' sides, so **a leg comes out only after its shoulder piece is off**: the lid (4 M3 + the track screws) for a front leg, and the packs and dock (4 M3) for a rear leg. Both are checked below.
- **Lid/brow split kept, at x = e_fo with the 0.8 reveal**, on a flat plane. There are three reasons:
  - The lid lifts for board and plug service without disconnecting the L2 or its cable.
  - The L2 load goes into the front-frame post through the brow's 4 M4 root, not through the M3 lid-to-spine joint.
  - One piece would be about 392 long, beyond a 256 bed.
- **Head.** The nose underside over the hip-pitch motors is at z 56. The nose tapers from 52 at the lobe root to 22 at the collar. The L2 seat is at z 36.7, so that the collar crest meets the crown apex (78.3).
- **Lid front windows → flank windows.** On drum-wrapping lobes the front faces leave almost no flat area above the drums. So there is now one 30 × 12 R2 window per side in the shoulder flank over the front drums, cut square to the flank. That is about 360 mm² per side against the study's 590.

## DFMA count (E)

**Fabricated pieces: 11.**
- Metal (5): front frame, rear frame, floor sheet, deck (2 bends) and spine.
- Printed (6): lid, brow with collar, tub, belly, nose and dock.

**Purchased:**
- 2 T-tracks, cut to length;
- 3 fans: 120 × 25, 60 × 25 and 40 × 20;
- the woven inlet filter.

**Screws: 60 in 3 variants, plus the L2's own 4 M3.**

| Variant | Count | Joints |
|---|---|---|
| M4 × 12 | 24 | frame–floor 8, frame top–spine/deck 8, tongue–spine 4, brow root 4 |
| M3 × 10 | 24 | lid–spine 4, tracks 8, tub lip 8, dock 4 |
| M3 × 35 | 12 | belly 8 (4 of them through the fan corners); nose 4 |

**Body mass: about 2.10 kg (PLA stand-in for the printed pieces).**
- Frames 481 g, floor 289 g, deck 155 g, spine 151 g.
- Tub 206 g, lid 167 g, tracks 98 g, dock 149 g, brow 141 g, belly 146 g, nose 120 g.

**Walls.**
- Minimum wall: 2.0, on the fan-pocket ribs. The printed skin is 2.4 elsewhere, thicker at the rounds.
- No undercuts. Each opening is a straight through-cut from a stated direction:
  - the flank windows along the flank normal;
  - the other windows and holes along X, Y or Z;
  - the rest are pockets open to the print or parting face.
- **Print orientation:**
  - Lid: roof down on a 2.3 mm crown support pad, skirts up.
  - Dock: top down.
  - Tub: foot down.
  - Belly and nose: open face down.

## Open items and limits

- **Nose-to-collar junction is unblended.** The kernel refuses 2–3.5 mm blends on the edges where the rounded nose meets the collar's back round. The crest is flush along the centreline (G1 there); the sides meet at an edge. The fix is a lofted or boundary-surface transition from the nose section into the ring.
- **No R3 break on the flank-window rims.** A round there builds but does not certify on insert (SMLib net check), and a chamfer does not close. The window corners keep R2.
- **Camera face edge is crisp.** It is G0 and reads as the camera bezel. The fillet does not certify on the lofted nose.
- **The rear shoulder is straight in plan.** The front's 60° flare would cross the flat top's shoulder at a grazing angle, where no R1 can roll. Its front end, a 12 mm tray edge under the pack fronts, is rounded R2.
- **The packs overhang the dock's waist** by up to 28 mm per side over the first 63 mm, carried on their rails.
- **Fillet picks are numbers taken at the default parameters.** These are the tub window rims and the dock and lid round picks. They are expressions where possible; a large edit may need them re-read.
- **Flank front windows** in the tub are clipped to x ≤ 105, 19 % less area than the study.
- **Parameter edits** (on saved .sc files, at the review gate):
  - These rebuild clean: `e_nose_hw0` 48 (brow), `e_flank_a` 45° (dock), `e_bar_r` 760 (tub).
  - The lid's R1 perimeter round fails at `e_crown_r` 450/500 and at `e_flank_a` 55°. It fails in the flare, where the plan cut crosses the crown's shoulder round at a shallow angle (tolerance, surface computation, or a lost pick).
  - The tub's window R3 breaks fail at `e_bar_r` 900.
  - So the crown and flank look parameters are editable in the generator (rerun `gen.py`), but not yet as live edits of the lid's saved .sc file.
  - The fix to try first: start the flare's convex arc beyond the shoulder round, so the plan cut never grazes it.

## Review gate (2026-12-07, after the form rebuild)

**Static check** (fastcheck, assembly `build/asm_lite_E_e/tinfox.sc`): no body overlaps. The only overlaps are the leg-internal carrier, retainer and RS06 fits, which are also present in D.

**Sweep** of 698 kit poses, with the leg ranges in force: no non-adjacent contacts. Closest pairs:

| Pair | Clearance (mm) | Pose |
|---|---|---|
| ThighInner–RollRetainer | 0.2 | leg-internal |
| ThighOuter–Pushrod | 1.2 | |
| Carrier–EndFrame | 2.99 | lie and rise |
| ThighInner–Lid (front shoulder skirt) | 3.46 | curb transfer |

**Leg removal** (shoulder piece off first): FL, FR, RL and RR all clear, minimum 0.5.

**Service paths**, all with no overlap:

| Path | Minimum clearance (mm) | Note |
|---|---|---|
| Packs (rear 60, then up 150) | 0.5 | |
| Lid lift | 0.025 | sliding contact on the spine sides, within mesh tolerance |
| Belly drop | 0.175 | |
| Dock lift, packs off | 0.325 | |

**Tool access:** hip bolts 8 of 8 free; lid screws 12 of 12 free.

**Views:** `renders/chassisE_*.png`; legs at both ends of travel in `scratch/chassis_e/poseA.png` (roll 44, hip 20) and `poseB.png` (hip −85, knee −151).


## Fans

The fan set and the outlets are read from one place, `design-notes/chassis-ideas/small-body/fans_e.json`, which the air-path study wrote:
- `envelopes` gives each fan's size, centre, axis and flow.
- `outlets` gives the windows.

The generator makes these from it:
- `chassis_e_fans` holds one envelope per fan.
- A fan below the belly line gets 4 belly posts at its hole pitch, 4 M3 taps in the floor sheet and a slotted grille under its disc. The woven filter sits in the 5.8 plenum.
- A fan whose grille note says "pocket" gets two ribs with the fan bore and a ledge in the tub. It drops in from above before the deck goes on.
- The flank windows are ribbed slots with R2 ends and R3 rim breaks, kept inside the flat flank, x <= e_shell_x - R1 - 2. The front windows lose 13 of their 68 mm because of that limit.
- The lid front windows sit on the flat lobe front faces.

The first entry is the 120 × 25 belly fan.

## Parameter table

Generated by `gen.py` from PARAMS (values in mm unless noted; angles in deg).

| Parameter | Expression | Value | Requirement / basis | Waits on |
|---|---|---|---|---|
| `e_dl` | `56.7 mm` | 56.70 | wheelbase stretch of the small-body layout: the boards between the roll cans need x +-119 (small-body README) |  |
| `e_hip_x` | `hip_px + e_dl/2` | 250.25 | front hip axis x; the legs keep their leg-frame parts |  |
| `e_fo` | `e_hip_x + hx0` | 173.80 | end-frame outer face (hip mating face, INTERFACES) |  |
| `e_fi` | `e_fo - frame_t` | 160.80 | end-frame inner face |  |
| `e_can_x0` | `e_hip_x - 129 mm` | 121.25 | RS06 roll-motor rear cap, inboard end of the roll can |  |
| `e_hw` | `69.4 mm` | 69.40 | half width: core 130/2 + 2 air + 2.4 skin |  |
| `e_roof` | `76 mm` | 76.00 | flat roof: logic parts 60.9 + track boss 3 + dado 9.725 + skin 2.4 |  |
| `e_split` | `56 mm` | 56.00 | lid/tub split, above every board mount and the air path (DFMA study) |  |
| `e_sheet` | `3.175 mm` | 3.17 | 1/8 in 6061 sheet: floor and rear deck |  |
| `e_belly` | `-50.5 mm` | -50.50 | belly outer face: core parts -45.825 - 1.5 air - sheet |  |
| `e_belly_in` | `e_belly + e_sheet` | -47.33 | floor sheet top |  |
| `e_skin` | `2.4 mm` | 2.40 | printed wall (soft, practice) |  |
| `e_shell_x` | `119 mm` | 119.00 | tub ends, 2.25 inboard of the roll cans (can_x0 121.25) |  |
| `e_zup` | `47 mm` | 47.00 | lid underside over the cans: can top 45.2 + 1.8 |  |
| `e_reveal` | `0.8 mm` | 0.80 | reveal between neighbouring printed pieces |  |
| `e_R1` | `9 mm` | 9.00 | primary perimeter round: roof shoulder, plan corners, lower body bottom edge, nose; 0.15-0.25 x local depth and the lid is 20 deep, so 9 keeps a flat flank band under the round (12 read as a pillow) |  |
| `e_R2` | `3.5 mm` | 3.50 | feature blends (collar lip, window and slot ends), internal milled corners: >= 3 for a 6 mm cutter |  |
| `e_R3` | `0.8 mm` | 0.80 | edge breaks on openings |  |
| `e_pack_x1` | `-56.35 mm` | -56.35 | pack front faces (two M18 FORGE 8.0, layout) |  |
| `e_pack_x0` | `e_pack_x1 - 134.6 mm` | -190.95 | pack rear faces |  |
| `e_deck_z0` | `frame_z1` | 49.25 | rear deck underside on the rear frame top land |  |
| `e_deck_z1` | `e_deck_z0 + e_sheet` | 52.42 | rear deck top |  |
| `e_dock_t` | `4.675 mm` | 4.67 | dock tray (receiver) thickness, as chassis D's twin receiver |  |
| `e_pack_z0` | `e_deck_z1 + e_dock_t` | 57.10 | pack underside on the dock tray |  |
| `e_spine_z0` | `61.4 mm` | 61.40 | spine underside: logic and PDN2 part tops 60.875 + 0.5 |  |
| `e_spine_t` | `6.35 mm` | 6.35 | 1/4 in 6061 plate |  |
| `e_spine_hy` | `20 mm` | 20.00 | spine half width between the T-tracks (track edge |y| 22.5) |  |
| `e_post_hy` | `22 mm` | 22.00 | front-frame post half width (spine and brow joints) |  |
| `e_tongue_x0` | `-50 mm` | -50.00 | deck tongue riser, ahead of the pack front and the PDN2 start |  |
| `e_tongue_x1` | `-25 mm` | -25.00 | deck tongue end (overlap with the spine, four M4) |  |
| `e_ef_top` | `42.8 mm` | 42.80 | end-frame top edge outboard of the post: lead gate floor (chassis D) |  |
| `e_tub_fz` | `45.2 mm` | 45.20 | tub front wall top: logic PCB underside 46.775 - 1.5 |  |
| `e_lip_w` | `7 mm` | 7.00 | tub floor lip width (screw land, outboard of the breakouts) |  |
| `e_floor_hw` | `64 mm` | 64.00 | floor sheet half width: under the tub lip, inset from the flank |  |
| `e_fan_d` | `25 mm` | 25.00 | belly fan depth (NF-F12 industrialPPC-3000, 120 x 25; fans_e.json) | owner's yes on the 120 belly fan (fallback 2 x 60 would drop the belly line by 33 less) |
| `e_plenum` | `5.8 mm` | 5.80 | inlet plenum and woven filter under the belly fan (fans.json belly_z -83.7) | owner's yes on the belly fan |
| `e_bot_z` | `e_belly - e_fan_d - e_plenum - e_skin` | -83.70 | belly line: the body deepens by the belly fan (33.2) instead of gaining a pod | owner's yes on the belly fan |
| `e_bot_hw` | `66 mm` | 66.00 | belly-line half width: slight inward chamfer of the lower flank; the R1 bottom round must clear the fan corners (inner R9.6 holds the 120 fan corner at 7.6 from its centre) |  |
| `e_bar_r` | `700 mm` | 700.00 | lower-body flank: one large arc from (e_hw, split) to (e_bot_hw, belly line), a slight barrel (about 2 mm) on the dark sides; it meets the lid at e_hw so lid and tub share the plan at the split |  |
| `e_bar_L` | `sqrt((e_bot_hw - e_hw)^2 + (e_bot_z - e_split)^2)` | 139.74 | flank arc chord |  |
| `e_bar_h` | `sqrt(e_bar_r^2 - (e_bar_L/2)^2)` | 696.50 | flank arc centre distance from the chord |  |
| `e_bar_cy` | `(e_hw + e_bot_hw)/2 + e_bar_h*(e_bot_z - e_split)/e_bar_L` | -628.60 | flank arc centre y (+y side) |  |
| `e_bar_cz` | `(e_split + e_bot_z)/2 - e_bar_h*(e_bot_hw - e_hw)/e_bar_L` | 3.10 | flank arc centre z |  |
| `e_open_hx` | `58 mm` | 58.00 | floor opening half length (core plugs and fan air) |  |
| `e_open_hy` | `45 mm` | 45.00 | floor opening half width: keeps 19 mm floor strips for the tie |  |
| `e_trk_y` | `32 mm` | 32.00 | T-track centre lines (owner: flush track on a flat top) |  |
| `e_trk_x0` | `-49 mm` | -49.00 | track run ahead of the packs |  |
| `e_trk_x1` | `110 mm` | 110.00 | track run end |  |
| `e_trk_w` | `19.05 mm` | 19.05 | 3/4 in T-track |  |
| `e_trk_h` | `9.525 mm` | 9.53 | 3/8 in T-track |  |
| `e_dado_w` | `e_trk_w + 0.4 mm` | 19.45 | dado width |  |
| `e_dado_d` | `e_trk_h + 0.2 mm` | 9.72 | dado depth |  |
| `e_crown_r` | `400 mm` | 400.00 | roof crown radius across Y (section master; look, >= 350): 6 mm fall from the centre to the waist edge |  |
| `e_roof_c` | `e_roof + (e_trk_y + e_trk_w/2 + 1 mm)^2/(2*e_crown_r)` | 78.26 | crown apex: the crown passes through e_roof at the track spot faces' outer edges, so the flush tracks sit in planar spot faces at e_roof |  |
| `e_crn_zc` | `e_roof_c - e_crown_r` | -321.74 | crown arc centre z |  |
| `e_head_dx` | `126.5 mm` | 126.50 | L2 dome front ahead of the front hip axis | head position from the plans study (current: dome front 126.5 ahead of the front hip axis) |
| `e_l2_pitch` | `15 deg` | 0.26 | L2 axis pitched down | L2 mount pitch (study value 15 deg) |
| `e_l2_h` | `65 mm` | 65.00 | L2 overall height (lidars.json) |  |
| `e_l2_x` | `e_hip_x + e_head_dx - e_l2_h*cos(e_l2_pitch)` | 313.96 | L2 seat centre x |  |
| `e_col_r` | `43.5 mm` | 43.50 | collar outer radius: L2 base 37.5 + 3 air + 3 wall |  |
| `e_col_ri` | `40.5 mm` | 40.50 | collar bore: L2 base 37.5 + 3 air (L2 manual: leave air around it) |  |
| `e_col_s0` | `6 mm` | 6.00 | collar back disc thickness behind the seat |  |
| `e_col_s1` | `12 mm` | 12.00 | collar ring length ahead of the seat |  |
| `e_l2_z` | `e_roof_c - e_R1 - (e_col_r - e_R1)*cos(e_l2_pitch) + (e_R1 - e_col_s0)*sin(e_l2_pitch)` | 36.71 | L2 seat centre z: the crest of the collar's R1 back round is flush with the crown apex, so the roof runs into the collar |  |
| `e_lobe_hw` | `roll_y + 45.7 mm + 2 mm + e_skin` | 118.10 | shoulder shrouds over the roll drums: roll-housing rim r 45.7 about the roll axis + 2 air + skin; they stop at the end-frame faces, ahead of everything that rolls |  |
| `e_skirt_z` | `0 mm` | 0.00 | shoulder skirt lower edge: down to the drum axis, the drum's lower half shows below the shoulder. The skirts cover the drums' sides, so a leg slides out only after its shoulder piece is off (front: lid; rear: packs and dock); checked with the removal path |  |
| `e_flare_x0` | `e_shell_x - (e_lobe_hw + e_R1 + 1 mm - e_hw)*tan(30 deg)` | 85.11 | lobe S-flare start, so the flare (60 deg to the axis) ends at the tub end |  |
| `e_flare_x1` | `e_shell_x` | 119.00 | lobe S-flare end at the tub end: the whole flare lies over the tub, where the lid stops at the split, so its round ends on the split face; the lobes run full width from the tub end over the drums |  |
| `e_lobe_r` | `e_lobe_hw - roll_y` | 50.10 | shoulder lobe outer radius about the roll axis: the lobes are shells concentric with the drums (rim 45.7 + 2 running gap + skin) |  |
| `e_flank_a` | `50 deg` | 0.87 | shoulder flank angle below horizontal (section master; look): tangent from the crown's R1 shoulder onto the drum-concentric lobe, so the shoulder wraps the drum over its upper 40 deg |  |
| `e_T_y` | `roll_y + e_lobe_r*sin(e_flank_a)` | 106.38 | flank-to-lobe tangent point y |  |
| `e_T_z` | `e_lobe_r*cos(e_flank_a)` | 32.20 | flank-to-lobe tangent point z |  |
| `e_plan_hw` | `e_lobe_hw + e_R1 + 1 mm` | 128.10 | plan master half width at the lobes: its R1 corners stay outside the section, so the section shapes the lobe sides and the plan only ends them |  |
| `e_plan_r` | `2*e_R1` | 18.00 | convex plan corners, and the shoulder of the rear (flat-topped) section where the flank turns 50 deg: twice the perimeter round, so R1 can run around and across them (equal radii degenerate) |  |
| `e_flare_r` | `40 mm` | 40.00 | S-flare radii (look; concave >= 1.5 R1) |  |
| `e_lobe_x1` | `e_fi - e_reveal` | 160.00 | lobe front face at the end-frame inner face (both ends): the concave root and the start of the nose taper then lie inside the lid, so the perimeter round runs along the nose sides and ends square on the lid/brow split |  |
| `e_root_r` | `1.5*e_R1` | 13.50 | concave root from the lobe front into the nose (>= 1.5 R1 so the perimeter round survives) |  |
| `e_nose_hw0` | `52 mm` | 52.00 | nose half width at the root (look: nearly the body width; front windows need the lobe face beside it) |  |
| `e_nose_x1` | `e_l2_x + 14 mm` | 327.96 | nose plan ends at the collar crest (x l2 + 14), so the roof runs into the collar top and stays behind the front lip; the L2 bore is cut back out after the union |  |
| `e_nose_hw1` | `22 mm` | 22.00 | nose half width at the collar: its R1 top corners then lie on the ring's outer surface (in-plane radius 43.6 against 43.5) |  |
| `e_brow_zb` | `e_split` | 56.00 | nose underside over the hip-pitch motors: motor top 47 + 9 at stand; at roll 44 the motor top edge sweeps the line z = |y| - 1.6, 6+ under the nose corner |  |
| `e_cam_x0` | `e_fo + 0.5 mm` | 174.30 | stereo camera rear (moved 5.8 forward of the layout so it clears the floor sheet) | stereo camera choice (reserve 85 x 24 x 18) |
| `e_cam_l` | `18 mm` | 18.00 | camera reserve depth |  |
| `e_cam_hy` | `42.5 mm` | 42.50 | camera reserve half width | stereo camera choice |
| `e_cam_z0` | `-74.8 mm` | -74.80 | camera reserve bottom | stereo camera choice |
| `e_cam_z1` | `-50.8 mm` | -50.80 | camera reserve top (24 tall, under the floor) |  |
| `e_nose_x0` | `90 mm` | 90.00 | belly/nose split: belly from the rear frame (x -160) is 250 long, inside a 256 bed |  |
| `e_nose_hw` | `e_cam_hy + 0.5 mm + e_skin` | 45.40 | nose half width |  |
| `e_core_l` | `116 mm` | 116.00 | core power board length (176 if PDN2 merges into it) | PDN2/core merge decision (176 if merged; then drop the PDN2 envelope: chassis_e_boards_merged) |
| `e_core_w` | `130 mm` | 130.00 | core width |  |
| `e_core_z0` | `e_belly_in + 1.5 mm` | -45.83 | core face-down parts bottom |  |
| `e_core_top` | `e_core_z0 + 29.7 mm` | -16.13 | core plate top (parts 20.5 + PCB 1.6 + gap 6 + plate 1.6) |  |
| `e_pdn2_y0` | `-66 mm` | -66.00 | PDN2 fin face, 1 from the tub wall |  |
| `e_pdn2_d` | `41 mm` | 41.00 | PDN2 depth: parts 20.5 + PCB 1.6 + fins 19 | PDN2 back-plate fin height (19 assumed) |
| `e_pdn2_h` | `64 mm` | 64.00 | PDN2 height on edge: 100 x 64 board (pdn2.kicad_pcb, 2026-12-07 re-placement) |  |
| `e_pdn2_z0` | `-15.125 mm` | -15.12 | PDN2 bottom edge: kept where it was so the fin band covers the booster's 60 face (z -11..49); the top (48.9) is now under the split and 2 under the logic PCB |  |
| `e_logic_x0` | `47 mm` | 47.00 | logic board rear | logic board layout |
| `e_logic_l` | `112 mm` | 112.00 | logic board length | logic board layout |
| `e_logic_hw` | `55 mm` | 55.00 | logic board half width | logic board layout |
| `e_logic_z0` | `46.775 mm` | 46.77 | logic PCB underside: 1.5 over the front roll can |  |
| `e_pdn2_l` | `100 mm` | 100.00 | PDN2 board length (100 x 64) | PDN2/core merge decision (drop the envelope if merged) |
| `e_pdn2_x0` | `e_logic_x0 - 1 mm - e_pdn2_l` | -54.00 | PDN2 rear edge: front edge 1 behind the logic board (the PDN2 top at 48.9 is above the logic PCB underside 46.8, so they must not overlap in x); 7.5 ahead of the booster fan face (x -62) for the shroud |  |
| `e_pdn2_plug` | `e_roof - e_skin - (e_pdn2_z0 + e_pdn2_h)` | 24.72 | room above the PDN2 top edge for the five upward plugs (XT30 x 3, GH x 2) and their cable bends, to the lid ceiling near |y| 45..66; the lid comes off for plug service |  |
| `e_cap_x` | `34.5 mm` | 34.50 | core C_PROT_DAMP (330 uF, 12.5 x 25) at board (107.5, 92.5): body x = board y - 58, body y = 65 - board x (mapping from the main-MOSFET heatsink patch); it hangs 25 below the PCB, 4.5 below the other core parts | core layout (C_PROT_DAMP position) |
| `e_cap_y` | `-42.5 mm` | -42.50 | see e_cap_x | core layout |
| `e_cap_d` | `12.5 mm` | 12.50 | C_PROT_DAMP can diameter |  |
| `e_cap_z0` | `e_core_z0 + 20.5 mm - 25 mm` | -50.33 | C_PROT_DAMP bottom: PCB underside -25.3 minus 25 = -50.3; passes through a floor-opening notch and sits 0.2 over the belly fan frame top (-50.5) |  |

Fan set and outlets: `design-notes/chassis-ideas/small-body/fans_e.json` (envelopes: Belly fan, PDN2 booster, Logic sink fan); waits on the owner's yes to the belly fan and on the air-path study.
