# Front roll crossing: wider roll spacing and an inboard fold

Date: 2026-12-05. Scratch only. Nothing in `parts/`, `frames/`, `assemblies/`, `params.json` or `build/` was changed.

## Method

- The geometry is the checker world from harness-opus2 `loop.py`, with the HeadCradle removed because its swan neck is being deleted. The N2b nose from `scratch/sensor_bay/n2b/module.sc` is exported to `nose.stl` and treated as a body-fixed obstacle. Its floor is at Z 80.9, and its mounting post comes down to the end-frame top pad at Z 42.8 (X 146–177, |Y| < 40).
- Motion set: standing, both tucks and the 698 poses (701 configurations). FL and FR are evaluated together, and each fold is set by its own leg's roll.
- Widening by d per side models these changes:
  - The front legs and roll stacks move ±d.
  - The housing ears and the end-frame web stretch, because their inner ends stay at |Y| 7 and Y 0.
  - The centre parts and the nose stay where they are.
- Fold kinematics follow `harness_crossings.axial_fold`:
  - Both lanes sit on radius R about the roll axis. The fixed lane is at X = s_F on the body. The moving lane is at s_M = s_F + 2e on the carrier.
  - A flat U of radius e joins the lanes. For a carrier roll φ, the bight sits at B0 + φ/2.
  - Roll travel is ±62°, with a 5° land and D 7.22.
  - Each member is tracked over its exact travel. In particular, the moving lane sweeps from B0 − g(93 + 5)° to B0 + g·31°.
- Rules:
  - Lanes may touch the part that carries them.
  - Anything moving relative to a lane must stay at least 2 mm from it (+0.35 mm allowance on the grid).
  - The FR fold is the mirror image of the FL fold.
- Scripts:
  - `section.py`: occupancy and labelled body points.
  - `maps.py`: grids about the FL roll axis for each d.
  - `fold2.py` and `cases.py`: grid feasibility and the maximum roll travel each case supports.
  - `fold_check.py`: real-geometry gaps over all 701 configurations, plus the hip plug-stroke and jaw-access boxes at standing.
  - `standoff.py`: support standoff along each lane.
  - `render.py`, `figure.py` and `compare.py`: figures.
- The grid is conservative (4°, 2 mm cells, union over poses). The real-geometry check samples surfaces, with about 1 mm of error.

## 1. Internal looms (body-fixed corridor)

| | today | +10 | +20 | +30 |
|---|---|---|---|---|
| between housing barrels (X 139–173, Z ±43.5) | 48.8 | 68.8 | 88.8 | 108.8 mm |
| between roll motors behind the end frame (X 98–132) | 57.5 | 77.5 | 97.5 | 117.5 mm |
| over the end-frame top, end frame Z 49.25 to nose floor Z 80.9 | 160 × 31.7 | same | same | same |

- The gap between the barrels is structure. The housing ears (|Y| 7–24.4) and the end-frame web fill it, and widening only stretches them.
- Behind the end frame, the 50 × 24 spine hat sits at Z −29.5..−5.5. About 57 × 45 mm is free above it.
- Today's corridor does not limit the internal looms. The largest body-fixed bundles are the 7.22 mm roll riser and the 6.31 mm comb run, and every open corridor is at least 31.7 × 49 mm.
- Every failure is in the moving roll crossing.
- The corridor height over the end frame is set by the nose floor, so widening does not change it.

## 2. Inboard crossing

### Free roll travel against the 62° needed

The figures are the grid's maximum roll travel each way, with the N2b nose included. The free arc equals the travel + 5° + D/R (≈ 7°). The need is about 74°.

| d per side | any height | fold and bight above the axis | with an unlimited end-frame relief (any / above) |
|---|---|---|---|
| 0 | 45° (arc ≈ 57°) | 24° (≈ 36°) | 51° / 28° |
| +5 | 54° | – | – |
| +10 | ≥ 98° | 61° on the grid's strict Z ≥ 0 test (the R70 fold's clip end sits at axis height, centre Z 2.4) | ≥ 98° / 68° (2 mm stop-bar scallop) |
| +20 | ≥ 98° | 70° | ≥ 98° / 70° |
| +30 | ≥ 98° | 79° | ≥ 98° / 79° |

At today's spacing, no end-frame relief closes the gap. Three things limit it:

- The mirror FR fold: the plane Y = 0 leaves R + D/2 ≤ 68 at the inboard horizontal.
- The FL carrier's sweep: its cup corners reach |Y| 2.6.
- The inboard face of the hip cup: in the carrier frame it occupies r 55–61 at X 202–218.

### Real-geometry results (all 701 configurations; gaps in mm)

**Today, best attempt** (R64, e 13.35, s_F 185, s_M 211.7, g −1, B0 138; fold Z ≥ 0):

- The FL and FR moving lanes are 0.78 apart. Both are at Y ±4 near standing, and the gap is 0.86 at standing.
- The bight clears the FL upper hip plug box by 1.86.
- At standing, the bight crosses the FL upper hip plug's stroke box (−3.0) and jaw-access box (−5.0).
- Fails.
- Staggering the two folds in X (FL e 13.35, FR e 20) removes the moving-lane clash. The 1.86 to the hip plug box and the plug-path crossing remain. Not compliant.

**+10 mm per side** (R70, e 13.35, s_F 185, s_M 211.7, g −1, B0 142):

- FR fold: 8.78 (moving–moving), 8.87 (fixed–fixed).
- FL upper hip plug box: 7.81.
- FL carrier: 7.96.
- N2b nose: 10.89.
- Tucked thighs: 31.07 (bight to ThighInner, Tuck62).
- Plug-access boxes at standing: stroke 4.47, jaw 2.2.
- End frame: 4.49. This is the fixed lane's support side.
- Passes.
- Height:
  - The bight centre stays at Z ≥ 8.5; its tube bottom is at least 4.9 above the axis height.
  - The fixed lane's inboard clip is at Z 2.4.
  - At +62 roll, the moving lane, which is clipped to the carrier, reaches Z ≈ −60 inboard. It is inside the body between the housings and above the belly at −69.06. It does not hang.

**Threshold:** the mirror gap grows 2 mm for each 1 mm per side.

- R70 measures −1.22 at +5 and +0.78 at +6, so the 2 mm rule needs at least +6.6 mm per side.
- +10 leaves 8.8.

**+20 and +30:** the same R70 fold passes, and every gap is equal to or larger than at +10 (`check_d20_R70.json`, `check_d30_R70.json`). R74 at +20 also passes.

### Supports at +10

- **Fixed lane:** an arc saddle on the end-frame front face and top pad at X 185.
  - Standoff 4.5–10.7 along the lane.
  - At full travel the lane runs from α 111° (Y 53, Z 65) to 178° (Y 8, Z 2).
  - The nose post is 10.9 away.
  - No end-frame relief is needed.
- **Moving lane:** an arc rib on the hip-cup back of a front carrier variant (front pair, mirrored) at X 212, R70, carrier α 111–178°. Standoff 8.0–20.9.

### End-frame relief

- At +10 the as-built placement needs none.
- A variant 4.6 mm higher (s_F 179) needs a 2 mm scallop in the stop-bar front face near the root (|Y| 8–12, Z 2–14).
  - Hand check at the 590 N stop load: the bar is 11.4 × 21.9 mm at the root, with a 17.7 mm lever, giving σ ≈ 11.4 MPa.
  - With the scallop: 13.9 MPa. At +10 spacing with the longer bar: about 13.3 MPa.
  - 6061-T6 yield is 276 MPa.
  - Not needed.

## 3. Cost of widening by d per side (front)

- **Front track:** +2d (+20 / +40 / +60 mm).
- **Mass:** from `sc eval` of `build/` parts with `--param roll_y`, which reads them without writing:
  - End frame: 332 g today; +76 / +149 / +225 g. This keeps frame_half_y at 97; a true widening also moves the outline.
  - Roll housing: +12.8 g each at +10 (205 → 218 g). It does not rebuild at roll_y 88 or 98, so the ears need rework.
  - Wider crown, pan and skin rims (rim = roll_y + 49.25) add more, not computed.
  - Total at +10, front only: roughly +100 to +150 g.
- **Parts that change:**
  - `params.roll_y`, which is shared by all four corners.
  - `chassis_d_end_frame`, which is the same part front and rear. A front-only change needs a separate front part; otherwise the rear widens too.
  - The roll-housing ears.
  - The crown, pan and access-door rims, and the sensor fascia width.
  - The bay walls derived from the tucked thighs, which may gain d per side.
  - Roll leads, +d.
  - Plus the new front-carrier lane rib and the end-frame lane saddle.
- **Re-runs needed:**
  - The 698-pose sweep and both tucks, for body–leg and FL–FR checks: bay walls, scallops, door/skin, fascia and camera, nose.
  - Plug access, harness routes and the outline.
  - Leg-internal and carrier-frame checks (pitch fold, knee) are unchanged and can be reused.

## 4. Recommendation

**At today's spacing**, an inboard crossing is not compliant, with or without an end-frame relief. **Widening alone does nothing for the internal looms.**

**The smallest geometric change that gives a compliant front roll crossing** is to widen the front roll axes by +10 mm per side and use the inboard fold:

- Fold: R70, e 13.35, fixed lane at X 185 on an end-frame saddle, moving lane at X 211.7 on a front-carrier rib.
- No end-frame relief.
- The slack bight stays above the axis.
- The upper hip plug stays reachable.
- +6.6 is the floor; +10 leaves 8.8 mm against the mirror fold.

Compare this against the front keep-out that the other agent is sizing. If that keep-out is small, it is the cheaper change, because it needs no hardware and no re-runs.

## Open items

- The riser to the fixed clip, and the moving clip to the hip fanout throat, are not routed. The lead length is not yet known; the fold itself is 130 mm (R·72° + πe).
- The rendered housing ears are only shifted, so they show a 2d gap at their tips. In the model they stretch.

## Figures

- `renders/front_inboard_space.png`: section.
- `renders/front_inboard_{today,wide}_{stand,tuck62}_{q3,front}.png`: studio renders. The nose is ghosted at 25% opacity.
- `renders/front_inboard_compare.png`: comparison.

## Round 2: Y ±78 at all four corners (owner: "widen both")

The rear is modelled the same way as the front:

- The rear roll stacks move ±10.
- The housing ears and the end-frame web stretch.
- The pack and the centre parts stay where they are.

### Maps

`rollspace78.py` writes `rollspace78_FL.npz` and `rollspace78_RL.npz`, plus a baseline `rollspace68_RL.npz`.

- **Format and conventions:** the same as harness-opus2 `rollspace_{leg}.npz` (alpha 4°, s 2 mm, r 2 mm), with `roll_y` stored in the file.
- **Body occupancy:** `occ_fixed` uses the N2b nose instead of the HeadCradle, PrintBay and old fascia. `occ_stack` holds the leg's own roll stack.
- **New field:** `occ_legW_mirror` is the opposite leg of the same end over all 701 configurations.
- **Unchanged in each leg's own frame:** `occ_legW`, `occ_legC` and `occ_car`.
- **Cross-check:** rerunning harness-opus2 `abovecheck.py` on `rollspace68_RL` reproduces its result (68° against 77° needed).

### Rear above-axis Z-fold

`abovecheck78.py pair` on `rollspace78_RL` gives a best arc of 76° against 77° needed, at R90, α 0–76°.

- That fold reaches Y ≈ 168, well outside the silhouette, so it is not a usable option.
- The inboard Z ≥ 0 variant (g +1, R70, B0 132) passes the grid but fails on real geometry:
  - It comes 0.55 mm from ThighInner at Tuck62 (needs 2).
  - It enters the RL upper hip plug's stroke box (−2.1 mm) and jaw-access box (−7.5 mm).
  - Its outer reach is |Y| 139.6.

### One shared inboard fold for all four corners

The fold is R70, e 13.35, s_F 185, s_M 211.7, g −1, B0 142. In the grid (`fold3.py`), 7 placements are feasible at both ends; this one also passes the real-geometry check over all 701 configurations.

Minimum gaps (mm) from `check_all78_{front,rear}.json`:

| | front (FL/FR) | rear (RL/RR) |
|---|---|---|
| mirror fold, moving lanes | 8.78 | 8.78 |
| upper hip plug box | 7.81 | 7.79 |
| carrier | 7.96 | 7.96 |
| tucked thigh | 31.1 | ≥ 30 (not limiting) |
| nose / pack | 10.9 | 18.7 |
| end frame (support side) | 4.49 | 4.49 |
| plug access at standing (jaw / stroke) | 2.2 / 4.47 | 2.54 / 4.86 |

**Height and position**, the same at every corner:

- The lowest tube bottom is Z −64.23, at Tuck62 (the carrier-clipped moving lane at +62° roll).
- The floor (pan bottom) is at −69.06, so the margin is 4.83 mm.
- The bight stays above the axis in every configuration.
- The fold's envelope over all configurations is |Y| ≤ 69.0 and Z −64.2 to 73.7. That is inside the end-frame width (±97 + 10) and below the nose floor (Z 80.9), between and over the roll housings.
- Rear silhouette: the inboard fold replaces the outboard Z-fold, which today sticks out 5.15 mm, so the crossing no longer adds to the outline. `audit_outline` was not re-run because it writes to the shared build folder.

### Part and cost delta at Y ±78 everywhere

| | today (68) | all four at 78 | front only at 78 |
|---|---|---|---|
| End-frame designs | 1 (×2, identical) | 1 (×2), +76 g each | 2 |
| Roll-housing designs | 1 (×4); a rear hood variant was needed for Round 3 | 1 (×4), +12.8 g each | 2 (front ears longer) + rear hood variant |
| Carrier designs | 1 (×4); a rear outer-hood variant was needed for Round 3 | 1 (×4) with the moving-lane rib | 2 (front rib, rear hood) |
| Crossing designs | – | 1 fold, 1 saddle (on the end frame), 1 rib | 2 |

- The number of physical pieces does not change: 2 end frames, 4 housings, 4 carriers. The lane saddle is machined into the end frame, and the rib into the carrier.
- Mass: about +203 g (2 × 76 + 4 × 12.8), plus wider crown, pan and door rims (rim = roll_y + 49.25, +10 per side; not computed).
- Track: +20 mm at both ends.
- `releases/quote-chassisD` keeps its "2 identical end frames / 4 identical carriers" structure. Its files would need reissuing at roll_y 78 (end frame, carrier, crown, pan, bay shell, door).
- No new prices are available. The only quote on record is about USD 108 per machined end frame, from the belly follow-up. Front-only adds 2–3 extra CNC designs (an end frame, a housing and a carrier), each a separate CAM setup and quote line.
