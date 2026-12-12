# Harness closeout (opus) progress notes

Start 2026-12-05. Baseline: follow-up 13 candidate `build/chassis_d_upper_release/candidate.py`
(results `scratch/topD/port_harness/upper13_signed_*.json`): 45 moving-hardware pairs, 7 relative-run pairs,
rear roll bows +11.14 mm silhouette, knee-power hip turn without finite radius.

Run env: from tinfox/solidcraft, `ulimit -v 24000000`, PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
RAYON_NUM_THREADS=2 TINFOX_STOCK_KNEE_PORTS=1 CABLE_DESIGN=window TINFOX_ASM_TAG=<tag>
`../.venv/bin/python build/chassis_d_upper_release/candidate.py clearance --label <l> [--range a b]`.

## Findings 1 (geometry of the failures)
- Nominal checker reproduces baseline in 15 s (`work/baseline_nom.log`).
- Pitch axis: body Y line at x=±221.9, z=0. Thigh cup r 44 (y 74.8–129), carrier flange r 44 (y 68–74).
  Carrier journal shoulder has a concave face at r≈46 about the pitch axis facing the thigh (y 40–96, |z|<25);
  retainer face x=±172.95 = 48.95 from the pitch axis (ring r 30–43.5 about the roll axis).
  Sensor fascia back rim x=274.4 (52.5 from the front pitch axis), shell spans y ±100; bezel to y ±89.
- Thigh-fixed point at standing angle a0 (from +X toward +Z) sees a=a0-(h-30); front h∈[-88,81] -> 169° sweep,
  rear h∈[13,152]. Stock top knee port (a0=90) faces the carrier/retainer at front h=-60 / rear h=120.
- The XT30U(2+2)-F exits radially: housing+terminals end at r=43.6, so the first R11.7 bend reaches r≈56-59.
  `work/probe.py` swept a plug+bend envelope over all 18 knee-port clockings (9 stator positions x 2 ports):
  rear legs clear for ports at -111..9° (incl. stock lower port, -89°); every front clocking meets either the
  carrier/retainer (inboard) or the fascia/bezel lateral end (forward). Front conflict with the fascia is at
  y≥91 (bend r≥53) up to y≈107: physical, not a clip-position issue.
- Roll bow at r≈63-66 above the roll axis is what reaches the head cradle, end frame and tucked thigh.
- Note: once used `pkill -f` on my own field.py runs (pattern matched only my processes); later runs are
  tracked by PID in `work/pids.txt`.
- `work/field.py`: swept clearance field (min signed distance over 701 configurations to solids moving
  relative to the chosen frame), cylindrical grids about the roll or pitch axis. Analysis only.

## Findings 2 (pitch-crossing budget from the swept fields; 6° / 2 mm grid)
Field values are min signed distance over standing, both tucks and the 698 poses (`work/f_*.npz`).
Threshold for a D 5.67 run against relatively moving hardware: 2 + 2.835 = 4.84 mm.
- Carrier journal face: concave at r = 52 about the pitch axis (thigh-frame field gives 8.0 at r 44,
  6.0 at r 46, 4.0 at r 48, 2.0 at r 50), y <= 96, body angle 147..213°. The retainer takes over at y >= 96.
- Thigh-rigid points at r 46 (y 81–93) are free at every angle (6.0 mm). A thigh-fixed run snug on the
  thigh cup (centre r 46.84) therefore clears the carrier by 5.16 mm all round.
- Thigh-rigid points at r >= 48 are free only for a0 in [-96, 30] (front, y 84–90; 126°) and
  [-90, 24] at r 56–60 (114°). Rear: [-132..-138, 24..30] (~160°), [-126, 24] at r 56–60.
  Width = 360 - hip range (front 165° in sweep+tucks, rear 133°) - journal face band (66°).
- Carrier-rigid points at r 48–50, y 51–90 are free at every angle except forward: CamL 5.5 at r 49
  (y 49–71), fascia lateral end 2.5–3.3 at r 50 for y >= 92. Front fascia also blocks any thigh-borne
  r >= 52 path at y >= 90 (f_FL_thigh vs f_FL_thigh_nofascia).
- The radial XT30 knee exit (plug to r 43.6, R13 bend) reaches r 56.6–58.1 and occupies 12.9° + 3.3°
  of thigh angle beyond the port centre line.

### Rolling U-fold (lanes in y, U-turn R13 in the tangent plane, r 49 = 44 + 2 + 2.835 + 0.17)
Bight moves half the relative rotation in each frame: front 82.5°, rear 66.5°; U-turn footprint
(13 + 2.84) / 49 rad = 18.5°. Topology fixes the order along the thigh: bight travel, then the thigh
anchor, then the plug transition (the transition cannot overlap the bight's travel in angle because it
must reach the lane from the far side).
- Equal radii (both lanes r 49): plug bend 16.2° + S-step r 56.6->49 and y 88->80.3 (offset 10.8 mm,
  two R13 arcs of 54°, 21 mm, ~23°) = 39°. Front need 82.5 + 18.5 + 39 = 140° > 126° available: short by 14°
  (~12 mm). Rear need 66.5 + 18.5 + 39 = 124° < ~160°: fits.
- Unequal radii (carrier lane r 49 over the hip cup y ~54, thigh lane r 56.6 at the port y 88, so the
  plug bend runs straight into the lane): thigh travel 165 x 49/105.6 = 76.6°, footprint ~17°, plug
  bend 16.2° -> 110° against 114° at r 56–60. Margin ~4° (~4 mm) is below the 6° field resolution; it
  needs an exact build-and-sweep before it can be claimed. Carrier travel 88.4°, forward of the hip cup,
  lowest point z ~ -38 to -45 depending on the phase (wrapped on the actuator face, not hanging).
- Bight phase must also keep the carrier lane off the forward fascia band for y >= 90 and keep all moving
  parts at y <= ~90 (retainer from y 96).

## Stopping state
Shared assembly, parts/ and frames/ unchanged. No route module was written: the front pitch crossing is
the binding constraint and its only remaining candidate (unequal-radius fold) is within the field
resolution of failing. Open items with numbers: see the final report in the parent conversation.

## Round 2 (coordinator: keep 165° front hip range)

### Step 1, unequal-radius fold (carrier lane r 49, thigh lane r 58.5): rejected by geometry
With R13 from the plug end (r 43.6), the smallest concentric thigh lane is r = 13 + sqrt(43.6^2 + 13^2) = 58.5.
Bight phase: thigh-frame travel 165 x 49/107.5 = 75°, carrier-frame travel 90°; thigh-lane bounds fix the
bight's carrier-frame angle to psi0 + [-27, +63] with psi0 in [-18.6, -15.3], so it passes body angle 0 (forward).
The carrier-frame field there (y 65-86, r 54-58, |a| <= 12°) is -3.5 to +4.7 mm (CamL, SensorFascia), against
4.84 needed. A swept build would fail on that; not built.
### Step 2, carrier lane relief (built in scratch only: work/carrier/build_variant.py)
Second turn about the pitch axis, r 53.87 = (44 + 2 + 2.835 + 0.1) + 2.835 + 2 + 0.1, for carrier-local
y >= 17 (body |y| >= 85). It removes only the neck sliver outboard of the M4 roll-output heads (cbores at
local y 7.75-16.25 untouched, seat x -53.5 untouched) and leaves a 1.58 mm land ahead of the bearing step
(x -55.45). Open to +Y: straight end mill along Y with circular interpolation, no undercut. Removal only:
no clearance anywhere (rear included) can decrease. Volume 118534.8 -> 117887.3 mm3.
Enables a thigh-rigid lane at r 48.94, body y 90 (jacket 87.1-92.9) that clears the journal face by 2.09 mm
at every angle (band it crosses: body angle 180 +/- 21°, the r 28 neck chord at local y 17-28).
Journal sections (recipe method, 250 N vertical, +/-150 N lateral, 17 N m), X station: area mm2,
equivalent MPa, min principal I mm4 (shared -> relief):
- X -60.0: 1867 -> 1867; 0.87 -> 0.87 MPa; 299298 -> 299322
- X -55.6: 1985 -> 1985; 0.80 -> 0.80 MPa; 305151 -> 305120
- X -53.6: 2485 -> 2371; 0.58 -> 0.66 MPa; 481062 -> 419088
- X -53.0: 2241 -> 2041; 0.61 -> 0.80 MPa; 462159 -> 349316
- X -52.0: 2241 -> 1968; 0.61 -> 0.87 MPa; 462465 -> 306526
- X -50.0: 1768 -> 1710; 1.06 -> 1.13 MPa; 249698 -> 212196
- X -46.0: 2110 -> 2110; 1.11 -> 1.11 MPa; 165468 -> 165454
Bearing-seat stations (X -60, -55.6) unchanged. Peak journal stress 1.13 MPa against the governing
31.5 MPa window section (local Y -33, untouched by the relief).
### Not done (stopping state)
parts/, frames/, assemble.py unchanged. Still to build: the y-lane fold on the relieved carrier (thigh lane r 48.94
y 90, carrier lane y 64, U-turn R13), stock lower knee port exit outside the bight travel, front fascia narrowing
(lane at y 90 meets the fascia lateral end at y >= 92: 0.7 mm at body angle 0; plug bend r 58 needs it too),
then roll bows, risers, fascia runs and knee-power radius, sweeps and promotion.

## Round 3 (coordinator accepted carrier relief and fascia trim) - stopping state
- Not applied to parts/: the pitch loop on the relieved carrier is not built or swept, and the brief requires the
  shared assembly unchanged unless everything passes. Carrier relief recipe ready: work/carrier/build_variant.py
  (insert after NeckBlend; parameters ca_lane_d/c/r/y0).
- Fascia trim derived: lateral end must stop 2 mm inside the knee-plug bend jacket (y 88 - 2.835 = 85.16) ->
  half-width 83 mm (100 -> 83, 17 mm per side). The lane at y 90 needs <= 85.16 too. Bezel (89) and window (84)
  must move inside it. fs_rh = (fs_hw^2 + fs_ch^2)/(2 fs_ch) = 629 mm is tied to fs_hw, so changing fs_hw alone
  changes the crown; the trim must freeze fs_rh at 629 mm and trim the outline. Camera field of view through a
  narrower window (wn_hw 84 -> ~74) is not yet verified.
