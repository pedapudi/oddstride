# Harness closeout (opus2) notes

Start 2026-12-05. Scratch only: `work/loop.py` (route patch), `work/variants.py` (carrier relief + fascia trim
built from parts/*.json with named-parameter edits, swapped into the checker world), `work/fails.py`,
`work/witness.py`. Env: `source work/env.sh` (same flags as harness-opus; tag opus2). Results land in
`scratch/topD/port_harness/opus2_<label>_{nominal,0_349,349_698}.json`. Background PIDs in `work/pids.txt`.

## Pitch crossing: rolling U-fold (loop.py), all four legs
- Thigh rotation over standing, both tucks and the 698 poses: front theta -115..+50 (165 deg, = PITCH_LIMITS),
  rear -119..+13.95 (133 deg). Thigh point at alpha0 appears at alpha0 - theta (alpha from the outboard
  longitudinal direction toward +Z).
- Lanes on R = 44 + 2 + D/2 + 0.35 = 49.19 (D 5.67; 0.35 = checker chord .09 + tube tessellation .10 + facet .16);
  equal radii so the fold length is exactly constant (harness_crossings.axial_fold, reused).
  Thigh lane s = |y| 90; carrier lane s 63.3 (= 90 - 2E); flat U radius E 13.35 (>= 13.0 CAN).
- Topology forced by the stock lower knee port (alpha -89/-90): both lanes run from their clips toward +alpha to
  the bight; the plug transition sits on the far (-alpha) side of the thigh clip, outside the bight's travel.
  The opposite hand would need the knee plug at alpha >= 86 deg, i.e. the upper port that runs into the journal.
- Thigh clip alpha_T0 = -32 deg: tangency of the R13.35 bend leaving the plug radially (12.70 housing + 1.0 boot,
  0.5 mm land) with the lane tangent. Carrier clip alpha_C = alpha_T0 - (tmin+tmax)/2: front +0.5 deg, rear +20.2 deg.
  Bight travel theta/2: front 82.5, rear 66.5 deg; ARC_ALLOWANCE 8 deg of lane kept at each clip.
- Closure: moving end follows the thigh clip within 2e-13 mm over all 701 configurations.
- Seated knee plug box modelled as 12.70 housing + 1.0 boot = 13.7 (was 20.22 from the upper-port design).

## Fold vs roll bundle (relative motion)
- Sweep c: fold bight vs RollMovingToHipFanout 0.97-1.51 mm at pose 476 (bight apex alpha ~103, s 66, r 50 vs the
  roll bundle descending at alpha ~107, s 61, r 54). Fix: keep LAND = 5 deg of lane at each clip instead of
  axial_fold's 8 deg (window - 2*(8-5)), which pulls the apex 3 deg away. Centre distance now FL 9.07, RL 8.92 mm
  vs 8.54 needed (>= 2 mm jacket gap). Closure still 1.7e-13 mm.

## Hip fanout throat (step 3, finite knee-power turn)
- Old feed carried PITCH_CORES (CAN + power) out of the throat; it hit the hip tails (shared-anchor HIT) and the
  upper hip plug's withdrawal box, and its tangent_link fell to R 10.85-11.22 < 13.0.
- Now: the feed carries knee power only (PWR['Knee'], rule R11.7): tangent_link from the throat continuing the
  arriving roll-bundle direction to the feed lane at alpha_throat - 24 deg, s_F = S_C - 2E + 2 = 38.6, R_F 47.19,
  then lane and fixed U to the carrier clip. Finite turn R 11.85 >= 11.7.
- Knee CAN: the LowerHip CAN no longer climbs back to the throat; it wraps the outer quadrant at R 45.65 and makes
  an axial developed S (13.18 in 3D >= 13.0) to the carrier clip, where it joins the knee power.
- Nominal (standing + both tucks): shared-anchor 0, withdrawal/mates 0 failing (worst 1.505 mm), no radius below
  rule. Knee leads 676-694 mm (D86 leads are 550 mm: +126..+144 mm, open electronics item).

## Fascia (step 2)
- fascia_depth.py: sweep the front knee transition, carrier lane and fold over all 701 configurations
  (roll +-62 with pitch), take need-x = jacket + 2 mm along +X per (y, z) and compare with the first fascia
  surface. Roll swings the plug bend (r ~60.5 from the pitch axis) on a ring about the roll axis, so the band is
  diagonal: y 49.5-100, from (y 70-80, z 30-35) down to (y 100, z -25).
- Stock: 10.04 mm intrusion max (y 97, z -2), 2800 cells.
- (a)/B uniform trim to half-width 82.8 (crown R629, R24 kept): still 12.68 mm at the new end wall (y 82.5, z 14.5).
  Trimming was derived at roll 0; it fails once roll is included.
- (c)/C coordinator geometry (scratch/fascia_alts, scallops at |y| >= 84.4, lower-rear): 8.48 mm at y 75, z 32
  (top rear edge, inboard of the scallop), 2570 cells. Extending the relief to the band needs x 287.3 at
  y 85-91 where the front face outer is 288.2: 0.9 mm skin, i.e. it cuts through the visible face.
- (b) moving lane/clip cannot change the plug-bend reach (set by the stock radial knee port + R13.35).
- (d) rigid forward move of fascia, bezel, cameras and the optics-carrier face: hd_fx + 10.04 + 0.35 = +10.39 mm.
  Face shape and camera field unchanged (cameras move with the face; bezel hole O22.4 still limits the field to
  ~130 deg HFOV; window edge 13 mm clear of the camera hole at stock wn_hw 84).

## Sweep f (standing, both tucks, 698 poses; relieved carrier, LAND 5, power-only feed, rerouted knee CAN, fascia +10.39)
Results: scratch/topD/port_harness/opus2_f_{nominal,0_349,349_698}.json.
- Pitch crossing, feed, knee CAN, fascia/bezel: 0 failures in every class. Fixed min 0.216 (RRLowerHip/Carrier),
  shared-anchor min 1.008, co-moving 0.833, withdrawal/mate min 1.505 mm, no radius below rule.
- Fold vs roll bundle now >= 2 mm (was 0.97-1.51). Old 45 run-vs-moving / 7 relative pitch pairs: 0.
- Lowest jacket of the new runs over all poses: knee transition -63.8 (plug fixed under the knee motor), fold -51.4,
  lower CAN -58.7, feed -29.7; floor -69.06. Whole-robot silhouette audit not re-run (audit_outline writes to the
  shared build folder).
- Still failing, all in the untouched roll crossing (route.roll / Comb2 risers):
  FL/FR RollFixedToRollMoving vs HeadCradle (HIT, poses 439/522; -4.80 at Tuck62), FR roll vs EndFrame (-0.92),
  ThighInner/Outer(2) (-5.07) at Tuck62; Comb2ToRollFixed vs tucked thighs FR -4.62, RL -3.95, RR (HIT);
  RL/RR roll reserves touch at Tuck62. Rear roll bows 11.14 mm outside silhouette (from brief, not re-run).
- Not promoted: parts/, frames/, assemble.py and the shared assembly unchanged.
- Plug access: withdrawal geometry passes for all plugs (min 1.505). Hand/tool access study (service_check.py) is
  wired to the old upper knee port and writes to the shared folder; not re-run. Knee plug now on the stock lower
  port facing -Z at standing: draw downward, from below (robot on a stand).

## Round 2 (coordinator: leads <= 700 mm, fascia +10.39 accepted, close the roll crossing)
- Checker fix: route.setup's port() maps the knee 'lower' port to the stock upper port, so sweeps c-f modelled the
  seated knee plug in the UPPER port. loop.activate now sets motion_check.frontrear to the stock lower knee port.
  Rechecked nominal (opus2_g): MateKnee2 seat/withdrawal pass; overall withdrawal min 1.505 mm. Pitch result unchanged.
- Leads (opus2_g, standing): knee FL 663.9, FR 679.4, RL 667.0, RR 664.8; hip 401.6-427.1; roll 143.6-159.7 mm.
  All <= 700.
- Fascia move (+10.39): only parts/head_cradle-family parts use hd_fx (sensor_fascia, chassis_d_optics_carrier,
  head_cradle - the last is not in frame D). Lidar is placed by hd_lx/hd_lz (unchanged). No other frame-D body
  reaches x > 230, so the crown/pan/skin are unaffected. Optics carrier stretches 117..284.79 (was ..274.4).

## Roll crossing: free-space analysis (rollspace.py, rollband.py, rollfeas.py)
Occupancy about the roll axis on (alpha 4 deg, s 2 mm, r 2 mm) cells: body-fixed parts; every leg part over all 701
configurations (world); the carrier; parts moving relative to the carrier (carrier frame).
- The tucked thigh sweeps alpha -92..+96 (outboard half and top) at r 42-68 over s 92-196 (FL).
- Body structure (end frame / head cradle / housing flange 66.6) fills top-inboard alpha 96-180 at r 42-98 over
  s 132-172, and alpha 108-150 at r 62-98 over s 172-188.
- A rolling fold for +-62 roll needs each lane free over 62 + land 5 = 67 deg (+ tube) in its own frame, the bight
  free over the same range in both frames, bend R >= 13.35.
- Result (FL): no placement with the fixed lane on a body-fixed surface. The only free placements are in open air
  at s 178-222, R 68-72, bottom-inboard (alpha -176..-100), i.e. below the roll axis (owner rule 1) and with no
  body surface to carry the fixed lane. One marginal cell at s 162, R 58, alpha -172..-105 (also below).
- Therefore the roll bows cannot be closed by re-routing alone. Needed decision: a body-fixed lane saddle above the
  roll axis requires opening the head cradle / end frame at top-inboard (alpha ~100-170, s ~172-200, r ~56-80), or
  accepting a loop below the roll axis.
- Shared assembly unchanged; nothing promoted.

## Round 3: rear roll crossing (work/rear.py, OPUS2_REAR=1)
- Rolling Z-fold about the rear roll axis: lanes on R 70, fixed lane at s 140 (body), moving lane at s 170
  (carrier), clips at alpha 44 (outboard-top, below the pack edge at 55), lanes run down toward the axis height;
  two developed R13.6 quarter turns (3D >= 13.35) and an axial run at alpha b = (A_F+A_M+delta)/2 - C,
  C = (rho+land)/R + 31 deg. Length constant (closure 3e-14 mm). Riser arrives along the lane from above; the
  roll-moving run leaves the moving clip upward to the fanout throat.
- Placement derived from the occupancy maps: outboard gap between housing (r <= 43.5) and the pack/end frame,
  s 100-174; S_M 170 = beyond the pack (s <= 163) and end frame when rolled +62; R 70 = thigh fork envelope in
  the carrier frame at s 166-174 (r <= 64) + D/2 + 2.35. R 64 at S_M 162 hit the pack at +62 roll (opus2_r8).
- Pitch fold clip land reduced 5 -> 3 deg (2.6 mm at R 49) so the bight clears the new roll-moving approach
  (centre distance 9.05 vs 8.54 needed).
- opus2_r7 (standing, both tucks, 698 poses): rear 0 failures in every class; rear reserves no longer meet,
  risers clear the tucked thighs; worst rear relative-motion 2.43 mm (RL roll-moving run / pitch fold, pose 476).
  Remaining failures are front roll only (waiting for the head redesign).
- Outline (outline_r7.log): rear silhouette excess 5.15 mm (was 11.14), at the fixed lane, Tuck-62, y-z view;
  roll clock -31..106 deg; floor -63.8 (knee transition). Rear leads: knee 684-686, hip 447-450, roll 158-160 mm.
- Lane supports (not built; free space checked on the maps):
  fixed lane: under-saddle r 60-64 or outer hood r 76-80, alpha -40..52, s 136-148, free of body and leg in all
  configurations -> a feature on a rear roll-housing variant (front housing cannot carry it: the front tucked thigh
  sweeps alpha -92..96 at r 42-68).
  moving lane: under-saddle blocked by the thigh fork (r up to 62-64 at s 166-174); an outer hood r 76-80,
  alpha_c -40..52, s 164-175, rooted by a web at alpha_c 44-52 (or -48..-40) to the carrier arm, is free of the
  thigh and of the body over +-62 roll -> a rear carrier variant (front thigh occupies that carrier-frame zone).
  Symmetric about local +y, so one rear carrier and one rear housing serve RL and RR; the four-corner carrier is
  no longer common (front/rear pair).

## Round 4
Rear fold above the axis (abovecheck.py, saved maps, Z-fold span 62 + (rho+land)/R + tube = 77-80 deg):
- Lanes and run inside alpha 0..180, all frames: only fit is R 90, alpha 92..180, s 178-206 (top-inboard, beyond
  the housing, no body surface). It reaches y -22, i.e. across the centreline into the mirrored RR fold.
- Keeping RL and RR apart (each fold inboard of y = +-4.6): best above-axis arc 68 deg at R 90 (alpha 0..68,
  s 86-164) vs 77 needed: short 9 deg. Above-axis rear fold for +-62 roll does not exist in this body; it needs
  ~18 deg less rear roll travel, or the pack / end frame moved off alpha 55-120.
- Silhouette 0 mm with the beside-axis fold needs R <= 64.8 (hull support at alpha 17); the rear thigh fork in the
  carrier frame needs R >= 70 at S_M 170, and S_M < 169 hits the pack at +62 roll. Not reachable either.
Front keep-out (keepout_maps.py per-configuration leg occupancy, keepout.py):
- 6717 above-axis placements satisfy the body/carrier rules (fixed lane s <= 174, moving lane s >= 164). Every one
  is blocked in all 701 configurations including Stand0: the leg occupies the body-frame bight in 700 and the
  thigh the carrier-frame moving lane in 691-701. The front thigh sits beside the roll housing at standing, so no
  roll (or roll+hip+knee) keep-out region makes the front fold fit above the axis.

## Round 5: front option renders (work/front_renders.py -> renders/front_roll_opt{1,2}_{34,front}.png,
renders/front_roll_options_compare.png; raw views in work/render/)
- Option 1 explainer: least-blocked above-axis placement (R 56, s 146/178, alpha 16..104) as green lanes and run;
  thigh group red. The thigh sits beside the roll housing at standing and over it in the +62 tuck.
- Option 2 below the axis: the earlier rollfeas placement (alpha -176..-100) breaks the floor (lowest jacket about
  -72.5 at alpha -100, R 70). With the floor enforced (abovecheck.py FL below) the bottom-inboard arc is
  -180..-108 at R 68 = 72 deg vs 82 needed (short 10). The only floor-compliant fit wraps inboard from +112 through
  180 to -112 (R 70, s 200-228) and crosses the centreline into the FR fold (the lidar-nose concept studied
  elsewhere). Drawn: the 72 deg floor-limited lanes, the missing 10 deg in red, the floor plane in tan.
- Both renders also show the current rear fold (beside the axis) and pitch folds.
