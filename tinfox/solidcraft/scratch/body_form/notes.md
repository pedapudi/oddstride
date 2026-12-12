# Tinfox body v3 (concept B, keel): camera face, sensor plate (2026-12-05)

v3 replaces the v2 hood, pan and nose (below, kept as reference) with a warm-white **crown**, a graphite **band** and a
printed **nose skin** over a bent 5052 **sensor plate**. Recipe: `gen_body_b.py` → `body_b.json`, `body_b_params.json`,
`body_b.sc`. One XZ master profile (`head_cut`) sets the face; YZ sections (`section`) set the crown and nose.

## Camera face (derive_cam.py → derive_cam.json)

For each lens height the lens X is the largest of four lower bounds: the folded legs at roll −45..+60 (the 100 × 30 × 30
reserve keeps guard 5.25 + wall), the R70 fold lane, the view cone, and the static poses (sphinx, tuck −45, tuck +60).

| Option | Lens X | Lens Z | Face X | Body length vs v2 face (241.8) | What moves |
|---|---|---|---|---|---|
| v2 head (post) | 233.1 | 93.9 | 241.8 | 0 | — |
| Head on the crown, view-bound | 198.5 | 94 | ≈ 207 | −35 | camera stays above the crown (a post) |
| **Band height, chosen** | **289.7** | **66** | **310.5** | **+69** | nose floor up to Z 90, cap hangs to Z 48.7 |
| Hip axis height | 306.4 | 0 | ≈ 320 | +78 | — |

At band height the front hip actuators fill X 177–270 down to |Y| 12–20 whatever the inward roll stop (`facemap.json`),
so a 100 mm camera cannot sit between the drums. Up to Z 66 the legs bind; above it the sphinx binds; the fold lane
never binds (≤ 254), so moving the fold gains nothing. Z 66 is the minimum: the face ends 69 mm ahead of v2.

## Form

- Crown: one level, Z 112, from the pack dock to the face. Shoulder R1. Band: parting at Z 47.2, slot grilles both flanks.
- Nose: the chest facets (28°) run into a cap with vertical sides (±63.4) up to a knee at Z 92 (R2), then an upper facet
  leaning in 38° to the crown (R1). The facet is set by the sphinx foot (Z 101 needs the wall ≤ 58).
- Face: flat, square to the camera axis (tilt 17.9°), R1 rounds to the crown and chin; flush visor land 104 × 26 (R2).
- Radius family = 2 × the limbs: R1 10 (limb r1 5), R2 6.4 (limb r2 3.2), concave 15 (1.5 R1), R3 0.8.
- Deviations: face side edges sharp (every radius 1.2–6.4 refused on the side-silhouette chain at the cap knee);
  collar root blend omitted (R0.8–6.4 refused); the cavity side edge is sharp so the square camera reserve fits.

## Sensor plate (plate_calc.py → plate_calc.txt)

5052-H32, 0.250 in (6.35 mm), laser-cut and bent three times: foot on the end-frame flange (2 × ISO 4762 M4 × 16 into
the flange taps at X 138.7, |Y| 40), riser at X 114, deck under the crown (lidar seat, Z 109.1), flange square to the
camera axis. Flat blank ≈ 325 × 112, deck trimmed to ±39. Three bends, not one: the flange is at Z 49 and the lidar seat
at Z 109, so a single bend cannot join them.

| Check | Assumption | Result |
|---|---|---|
| 3 g walking | lidar–camera relative rotation over the deck; target 0.05° (4.4 mm at 5 m) | **0.032°**; camera 0.31 mm, 0.14° vs body; 4 MPa |
| Face-plant | 16.7 kg pivots about the rear feet, nose from 336 mm: E = m g h / 2 = 27.5 J onto rigid ground | first yield at 552 N on the face (18.8 mm); stores 5.2 J |
| Skin crush 2.9 mm | E / d | 9.5 kN mean → 3.3 GPa root stress vs 193 MPa: **plate yields** |
| To stay elastic | crush element at ≤ 552 N | 40 mm stroke |
| Plastic | Mp 152 N·m | ≈ 8° permanent bend at the riser: the plate is a replaceable fuse |
| Frontal hit | load along the deck, riser lever 57 | first yield 1.77 kN |

Cost estimate (not quoted): 5052 0.250 in, 325 × 112 blank, 3 bends, single quantity ≈ US$40–70 at a laser-and-bend
service. Bending 0.250 in 5052 at that service is not verified.

## Checks (v3 build; stops −45/+60)

| Check | Tool | Result |
|---|---|---|
| Motion set, roll −45..+60 | `clear.py` → `clear_B.txt` | min **5.58** (cap side, X 256, Z 58); 0 points under 5.25 |
| Sphinx (roll 40, hip ∓90, knee −154) | `rest.py` → `rest_B.txt` | nose **5.37**, camera reserve 9.76 |
| Belly rest | same | nose 8.8; legs 3.1 above the wear-strip plane |
| Interior fit | `interior.py` → `interior_B.txt` | camera reserve in nose 0.02; plate carries the lidar (contact); other gaps as v2 (0.5–1.9) |
| Hip-pitch stops | `stops.py` → `stops_B.txt` | see below |

**Hip-pitch hard stops.** Folded knee (−156..−120), every roll −45..+60:

| Leg | Working range | Proposed stop | Folded-knee contact at the stop |
|---|---|---|---|
| Front | −88..81 | −90 / +83 | −90: nose facet at roll ≥ 41; +83: crown at roll ≥ 53 (+78 is clean at every roll) |
| Rear | 13..152 | +11 / +154 | none within 12 mm |

Hip stops alone cannot keep a folded front leg off the nose: the contact depends on roll, and at hip −90 it starts at
roll 41, just above the sphinx (roll 40, 5.37 mm). Closing it fully needs a coupled limit: outward roll stop ≤ 40, or a
knee stop at ≥ −120 when the hip is forward. Both are owner decisions. The stop features belong on the carrier and the
thigh (a lug at r ≈ 45 meeting two faces), which are outside this proposal's write scope; they are specified here only.

**Roll-stop pad.** Shore 90A polyurethane, 3/16 in (4.76 mm), bonded on the 10 × 11.4 mm stop-block face. Gent's
relation gives E ≈ 21 MPa; at 30 % strain it stores 0.51 J at 713 N (33 N·m, 2 × the RS02 peak, 1/10 of the block's
318 N·m capacity) and adds 1.8° of travel. A power-off fall onto the stop is 0.33 J upright (leg 1.6 kg, 0.1 m, from
+60 to −45), up to 2 J with the robot on its side; the side case bottoms the pad onto the metal stop. Motor-driven
approach: limit the speed near the stop to ω ≤ √(ω_p² + 2 α Δθ) with ω_p = 4.8 rad/s (extended leg, I 0.045) and
α = 264 rad/s² (0.7 × peak torque): 10.7 rad/s at 10° from the stop, 17.3 at 30°. This is a speed envelope, not a range limit.

**Cooling.** Band grilles: 8 slots 4.5 × 170 each flank = 6,120 mm² free per side (duct.py needs 6,000 at K 2.0 for
15 L/s). Fan reserve on +Y at X 6, Z 21; intake +Y, exhaust −Y. Logic sink: Wakefield-Vette 910-40-2-12-2-B-0 pin fin,
40 × 40 × 12 (fins 11.6), 1.36 °C/W at 600 LFM (Wakefield) vs 3.67 K/W needed at 3 m/s; DigiKey lists 2.80 °C/W at
200 LFM. Footprint 40 × 40 differs from the 41.5 × 38.5 reserve (re-check the clamp holes). Attachment differs between
sources (clip vs push pin). Stock and lead time not verified (DigiKey CA showed 298, 12–16 weeks).

## Plug access, panels off (`access_b.py` → `accB/`; run 1 log `accB/run1.log`)

Crown, band and nose skin removed; the sensor plate stays. Same approaches and harness model as `access68.py` (roll_y 68
world). Joints turned by hand within the hard stops.

| Plugs | Result | Pose that exposes them (roll, hip, knee) |
|---|---|---|
| 4 logic CAN | A (fingers) in every pose | any |
| 15 roll and hip mates | A | Service (0, 60, −110) |
| FR hip 2 | A | (+30, 60, −150) or (−45, 0, −60) |
| 4 knee mates | blocked only by the adjacent hip fan-out cable (contact from the seated position; rear knees also touch the puller); no rigid part blocks them | unchanged from v2: a leg-harness item, not a body item |

The harness model solves (the service loop has the length) at Stand, Service, (±30..60, 60, −150), (−45, 0, −60),
(−20, 0, −60). It does not solve at (+30, −60, −100) or (0, 120, −150); those poses are not needed.

## Files (v3)

- Recipe `gen_body_b.py` → `body_b.json`, `body_b_params.json`, `body_b.sc`; frame taps moved to |Y| 40 in `gen_frame_trim.py`.
- Assemblies `group_B`, `tinfox_B`, `tinfox_B_open` (panels hidden), `tinfox_B_sphinx` (.json/.sc).
- Checks `derive_cam.py`, `facemap.py`, `clear.py`, `rest.py`, `interior.py`, `stops.py`, `access_b.py`, `plate_calc.py`; runner `checks_b2.sh`.
- Renders `renders/body_form_v3_{studio,side,front,rest,access,cooling,compare}.png`.

## Counts

| | v2 | v3 |
|---|---|---|
| Fabricated pieces | 17 (frames 2, spine 2, bridge, receiver, rack, gates and pins 4, hood, pan, nose, grommet halves 2, logic sink) | **17**: hood/pan/nose → crown/band/nose skin; + sensor plate; logic sink → stock Wakefield 910-40-2-12-2-B-0 (purchased, not fabricated); the visor prints in the nose skin as a second filament |
| ISO 4762 screws | 32 + 4 (camera 2, fan 2) | **32 + 4**: crown and band rear 2 M3 (shared, into the bridge rivet nuts), band bottom 4 M3, plate foot 2 M4 × 16 (replaces the nose M4 × 40); crown front tabs clamped under the plate foot; nose skin clamped by the camera screws and a lap under the crown |
| Purchased items added | — | logic sink (replaces the machined one) |

# Tinfox body form: hood, pan and nose derived from leg motion (2026-12-05, v4)

This proposal starts from the space the legs sweep. Every surface near a leg either stays fixed as the leg rolls, or is a plane at a roll stop. The skeleton is unchanged except for the proposed end-frame changes below. The proposal replaces the crown, access door, bay shell, lid, head and collar, pan and the ten split glands with three printed parts: hood, pan and nose.

Frame of reference: X forward, Y left, Z up. The roll axes run along X at Y ±`roll_y` = ±78, Z 0. Positive roll splays a hanging leg outward. The hip-roll hard stops are **inward −45° and outward +60°** (owner, 2026-12-05). They are physical stops that hold with power off. There is no software roll limit anywhere in the recipe.

## What changed

**v3.** The camera was pulled back to the shortest position the legs allow. The lidar collar grows out of the head top. The camera window is a recess in a rounded face. The nose screws are ISO 4762 M4 × 40. Variant B and all tuck-roll windows were removed.

**v4, inward stop −45°:**
- **Lower body re-derived.** The keel steepens from 25° to 42°. The belly is now a flat with two R62 rounds. The pan carries two wear strips.
- **End frame.** It gets the −45° stop faces.
- **Clearance.** Rerun for −45/+60.

## Lower body from the −45° stop

`freelow.py` (`freelow.json`) gives the free half-width below the roll axes. It is the largest |Y| that keeps the 5.25 guard to every leg, over every motion-set posture, at every X of the pan (−100..100), at roll_y 78:

| Z (mm) | −62.2 | −54 | −45 | −35 | −25 |
|---|---|---|---|---|---|
| Stops ±62 (old) | 37 | 52 | 69 | 92 | 106 |
| Stops −45/+60 | **66** | 74 | 83 | 94 | 106 |

The new boundary runs at about 45°, the inward limit face of the tucked shin. Each parameter follows from it:

| Parameter | Value | How it is set |
|---|---|---|
| `bf_rb` | Barrel R36.5 | Leg r_min 43.0 less 6.5. Unchanged, because r_min does not depend on the roll range. |
| `bf_kap` | Keel 42° | The steepest line tangent to the barrel that stays inside the free boundary (bound 42.6°). The previous value was 25°. |
| `bf_zb` | Belly flat at Z −62.2 | 2 mm over the −64.2 depth limit. |
| `bf_bw` | Flat half-width 40 | Carries the wear strips. |
| `bf_rbel` | Round R62.3 | Tangent to the flat and to the keel. It meets the keel at \|Y\| 82. The sharp corner it replaces, at \|Y\| 64.3, is already inside the 66 bound. |
| Wear strips | \|Y\| 29–37, X ±88, 1 mm proud, rounded ends | The contact plane is Z −63.2. The pan screw heads sit 2 mm above it in counterbores. |

## Roll stop −45° (proposal on the end frame; `gen_frame_trim.py`)

The carrier already has two stop lugs, at ±108° from the vertical, with fingers at r 44.5–47.5. They land on radial faces of the end-frame stop bar, 10° above and below the inboard horizontal, which gives ±62.

For −45° only the frame changes. A sector block under each end of the stop bar carries a new lower face 27° below the inboard horizontal (108 + 45 = 153° from the vertical):
- The block spans r 45–55 and X 165.5–176.9, the lug length.
- It is rooted on the old 10° face.
- Its faces are radial planes parallel to X, cut by the side of an end mill along X like the existing faces. No undercut.
- It stays at |Y| ≥ 23.8, so it clears the frame-face screw counterbores (|Y| ≤ 17) and their straight access.
- The carrier and the outward stop are unchanged.

A carrier-side alternative was tried and rejected: rotating the lower lug to 125° separated it from the carrier body.

**Load.** The contact patch is 2.5 × 10 mm (r 45–47.5 over the finger length) at r 46.3.

| Case | Assumption | Result |
|---|---|---|
| Motor pushing on the stop | RS02 peak 17 N·m | 368 N; bearing 15 MPa |
| Yield-limited capacity | 6061-T6, 276 MPa on 25 mm² | 6.9 kN = 318 N·m (19 × motor peak); block root in compression 60 MPa |
| Power-off fall onto the stop | ≈ 1.6 kg leg, 0.1 m lever, 105° | ≈ 3 J |
| Full-speed hit | 42.9 rad/s (RS02 ≈ 410 rpm, datasheet value not verified here); leg roll inertia 0.012 (tucked) to 0.045 kg·m² (extended), estimated | **11–41 J** |

The lug and block store about 0.01 J elastically at yield. A metal stop at r 46 therefore cannot absorb a full-speed hit. The leg and the RS02 gear train would take the energy, at far above the gear rating. The stop is sized to hold statically at 19 × motor peak and to take power-off falls. Motor-driven approaches to −45 need controlled deceleration. This is a property of any compact hard stop, not a software range limit.

## Head: camera position and form

The lens X is the largest of three lower bounds (`derive_head.py`): legs 150.2, view 196.6, fold reserve **233.1**. The fold reserve binds. The head top is the lidar seat, Z 121.29, and the lens is at Z 93.9.
- The face front is at X 241.8, 58 mm shorter than v1 (X 300).
- One XZ master profile defines the head: a flat top, a face square to the camera axis pitched 19°, and R1 face rounds.
- The window is 92 × 20, cut in a 0.8 mm land of 104 × 26.
- The lidar is centred at X 166.
- The collar is a 45° cone 8 mm high, the lidar's stationary base height. It is blended into the top with R16.2 and rounded on top with R2.

Radius family: R1 = 10.77, derived from the face round that keeps wall + 1 mm around the camera reserve. Concave = 16.15, R2 = 4.5, R3 = 0.8. The limbs use r1 5 / r2 3.2.

Deviations:
- The nose-post counterbores are spot-faced: their rims sit 0–1.3 mm into the collar root blend.
- The face edge round is R2, not R1 (kernel limit).

## Checks (v4 build, stops −45/+60)

| Check | Result |
|---|---|
| Legs, continuous roll −45..+60, all 701 motion-set postures (`clear.py`) | Min **5.60 mm**. 0 of 138,278 samples are under the 5.25 guard. The closest point is the pan keel at X 53, \|Y\| 88, Z −40. |
| Tuck (hip 80, knee −150) at roll −45..+60 (`tuckroll2.py`) | Hood 6.67, nose 8.30, pan 5.95 (at −45), camera reserve 12.86. Trimmed frame with the stop blocks: 13.61. Published frame: **0.0** at rolls 35–59. |
| Static fit (`interior.py`) | No overlaps. The only contacts are bearing faces: hood tabs and pan sleeves on the frame, lidar on its seat, sink on the board. Camera reserve to nose: 0.92. |
| Belly rest: roll +60, hip 80, knee −154 (`rest.py`) | Lowest leg Z −60.1, **3.1 mm above** the wear-strip contact plane (−63.2), so the pan lands first. Skin ≥ 7.04, frame ≥ 12.75. |
| Sphinx: roll +40, thighs horizontal, knee −154 | Lowest Z −59.3 (3.9 above contact). Front legs to nose: **3.04** (static, under the 5.25 guard). All else ≥ 14. |
| Folded knees (−156..−120), every hip −90..200 at 5°, roll −45..+60 (`fullgrid.py fold`) | See the next section. |
| Parametric edit `roll_y=68` | Rebuilds, except the collar root blend: at 68 the head is too narrow for the R62.6 collar footprint. The access screen used that build. |

## Full joint space with the knees folded

These are the minimum clearances from FL and RL to the skins, by hip band. FR and RR are mirror images.

| Hip band | Front legs | Rear legs |
|---|---|---|
| −90..−60 (front thigh forward: sphinx side) | Nose/camera reserve **contact** at roll +48..60 | Hood contact at roll +46 |
| −60..0 | ≥ 7.34 | Hood 2.17 (rear corner, X −100, \|Y\| 100, Z 47) at roll +60 |
| 0..60 | ≥ 7.34 | > 12 |
| 60..90 (includes the standard tuck, which clears by ≥ 5.95) | Hood/nose contact at roll +59..60 at other folded postures in the band | > 12 |
| 90..200 (thigh over the body) | Contact | > 12 |

Contact in this table means the thigh, folded above the axis, swings inward over the body under outward roll. With hip beyond about ±60 from vertical toward the body, any body that encloses the bay is reached. The motion set, the tuck, the belly rest and the sphinx pose all clear. A power-off fall that leaves a front hip beyond +60, or a rear hip beyond −60, with the leg at the outward stop, can land a thigh on the skin. The hip joints need hard stops of their own to close this. That is not a body-form fix.

## Cooling (airflow.md; inlet 35 °C)

The fan is one 60 × 25 high-speed unit: 18 L/s free air and 135 Pa shut-off, on a linear curve (`duct.py`).

| Duct | Derived cross-sections (mm²) | Flow | Velocities | Bay air |
|---|---|---|---|---|
| Series, 3 passes | Grille 1,515; pdn2 band 1,880; side plenums 2,706; logic layer 3,546; pdn fins 1,282 | 6.0 L/s, 90 Pa | Logic **1.7 m/s** (fails), pdn2 3.2, pdn fins 4.7 | 43.2 °C |
| Parallel, one transverse pass, 6,000 mm² openings each side, splitter 76/15/9 % | Same branches | 15.0 L/s, 23 Pa | Logic **3.21 m/s**, pdn2 2.24 L/s (1.19 m/s), pdn fins 1.53 m/s | **38.3 °C** |

The parallel duct meets the targets, but it needs three changes:
- each side opens 6,000 mm² (the recipe's grilles give 1,338);
- the pdn spine hat opens 25 mm under the half-brick core (4.1 mm today);
- the rack stays open.

The hat and the rack are not my parts.

The logic sink is the reserve `LogicPlate`: 41.5 × 38.5 footprint, face at Z 22.75 on a 1 mm pad, 12.5 mm fins down to Z 7.25, clamped by H_LOGIC_HS_M3_1/_4/_7. The fins should run along Y. A stock US-supplied extrusion is **not yet verified**.

## Stress (`strength.py`, ASA screen 27 MPa)

| Case | Result |
|---|---|
| Pan, 80 N handling (1,200 N·mm on a 60 mm strip) | **23.4 MPa** at X 90, the bare flat beyond the wear strips. Passes with 15 % margin. |
| Crown, 40 N | 10.0 MPa |
| Nose roof beside the lidar bore, 40 N on a 30 mm strip | 20.0 MPa |
| Nose at 3 g (lidar, camera, self weight 166 g) | ≤ 0.03 MPa in the section. The two M4 posts react 14.3 N and 633 N·mm, about 17 N at the hood-tab bearing. |

## Plug access (roll_y 68 world, `access68.py`)

The grades are A (reachable), B (needs one skin off) and Open (blocked). Each plug takes its best grade over the standing and service poses.

| Plugs | Grade |
|---|---|
| Roll FL1/FL2, FR2, RL1, RR1 | A |
| Hip, all eight | A |
| FR roll 1 | **Open**: blocked above by the hood, and by the nose even with the hood off. Today's body is also Open here. The FL plug is A because the port clocks differ. |
| RL and RR roll 2 | **Open**: blocked below by the brake closure and hat. With the pan off, the skeleton still blocks it. Today: A. This is a regression to resolve with the harness owner. |
| Knees, all four | Open, as in every baseline (tail draw) |
| Logic CAN 1–4 | B (hood off) |

The obstacle lists are saved per approach in `acc68/access.json`.

## Assembly and counts

1. Build the skeleton: frames 4 M4 each, bridge and receiver 4 M4 each, rack 4 M3, boards, and the logic sink on its board screws.
2. Fit the fan to the +Y hood wall (2 M3).
3. Lower the hood. Its front tabs rest on the frame flange. Fit 2 M3 at the rear into rivet nuts in the pack bridge.
4. Fit the pan from below: 4 M3 × 25 into the end-frame bottom tabs.
5. Prebuild the nose with the lidar (4 M3) and the camera (2 M3).
6. Fit 2 ISO 4762 M4 × 40 down the nose-post bores into flange taps. They clamp the nose and the hood front.
7. Fit the packs last.

| | Today | v4 |
|---|---|---|
| Fabricated body pieces | 27 | **17**: frames 2, spine 2, bridge 1, receiver 1, rack 1, gates and pins 4, hood 1, pan 1, nose 1, grommet halves 2, logic sink 1. A splitter makes 18 if the parallel duct is adopted. |
| ISO 4762 screws, same scope | 44 | **32**: frames 8, bridge and receiver 8, rack 4, hood 2, pan 4, nose 2 M4 × 40, lidar 4. Camera and fan add 2 each (36). Hardware also adds 2 rivet nuts. |
| Skin mass (ASA) | — | Hood 274 g, pan 191 g, nose 200 g |

## Files

- **Recipe:** `gen_body.py` → `body_form.json`, `body_params.json`, `params_table.md`, `body_form.sc`.
- **Derivations:** `derive_head.py`, `freelow.py`.
- **Frame proposal** (facet trim, M4 taps, −45 stop): `gen_frame_trim.py` → `frame_trim.json`, `frame_trim.sc`.
- **Assemblies:** `group_A.json`, `tinfox_A.json`, `tinfox_A_tuck.json` (tuck at +60), `tinfox_rest_belly.json`, `tinfox_rest_sphinx.json`.
- **Checks:**
  - `clear.py` (`clear_v4.txt`), `tuckroll2.py` (`tuckroll_v5.txt`), `interior.py` (`interior_v4.txt`), `rest.py` (`rest_v5.txt`);
  - `fullgrid.py` (`fullgrid_fold_v4.log`), `strength.py` (`strength.json`);
  - access: `access68.py` → `acc68/access.json`.
- **Renders:** `renders/body_form_{studio,side,front,top,tuck,rest,rest_front,pan,exploded,cooling,compare,rollstop}.png`.

## v4 (gen_body_c.py → body_c.sc)

**Face position.** Lens-height curves, 1 mm steps (`derive_cam.py`, `run_cam80.sh`). The lens X bound is the largest of four bounds: legs, R70 lane, view cone and static poses.

| Lens Z | 80 | 81 | 82 | 83 | 84 | 85 | 86 | 87 | 88 | 89 | 90 | 91 | 92 | 93 | 94 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Reserve 100 × 30 × 30 + 20 USB (`derive_cam_80_94.txt`) | 305.9 | 306.5 | 306.5 | 306.9 | 307.5 | 307.5 | **241.0** | 237.3 | 222.0 | 201.9 | 201.4 | 200.6 | 199.8 | 199.3 | 198.5 |
| D435i 90 × 25 × 25 + USB-C to \|Y\| 57 (`derive_cam_d435.txt`) | 238.1 | 234.6 | 232.0 | 229.4 | 226.2 | 222.8 | 220.7 | 203.5 | 202.7 | 201.9 | 201.4 | 200.6 | 199.8 | 199.3 | 198.5 |

- **Reserve module.**
  - At lens Z 80–85, the sphinx sets the bound: the module comes within 8.8–9.2 mm of the leg against the 8.65 mm guard plus wall, so the lens moves forward to X ≈ 306.
  - At Z ≥ 89 the view cone binds.
  - The lowest lens Z whose bound is behind the thigh disc front (X 265.9) is Z 86, at lens X 241.0.
  - The reserve with its USB plug spans |Y| 70 plus the wall. That is wider than the R66 and R77 scoops leave at the module's lower edge, so this module cannot close inside the shell.
- **D435i.**
  - The face top is the frontmost point of the face; it sits about 12 mm ahead of the lens.
  - At lens Z 76 the lens is at X 252.0 and the face top at X 264.1, so the face is behind the disc front.
  - At Z 74 the face top would be at X 270.4, ahead of the disc front.
  - Z 76 is therefore used. The built face top is at X 264.7.

**Form.**
- **Envelope nose.** The nose is one constant section from bf_xk to the face: side plane |Y| 54 at Z 60, leaning 28°, with the floor at Z 43.3.
- **Graphite lower shell.** It is revolved about each roll axis, with these features in order from the rear:
  - a 45° root cone rising out of the floor;
  - R77 over the harness lane;
  - a 45° step at X 218.3;
  - R66 ahead of the step.
- **Rounds.** One R2 fillet runs on the scoop edges. A tangent R2 loop runs around the face, and an R2 round runs on the cheek edges.
- **Cheek facets.**
  - The nose has a vertical cheek facet on each side, yawed in plan at bf_gam, the chest-facet yaw (20°).
  - Each passes through |Y| 60.4 at X 246.2, the front end of the USB-C plug. That is the plug at 57 plus a 0.5 gap, the 2.4 wall and 0.5.
  - The facet is placed by the sphinx foot: at Z 95–104, the foot sits at |Y| 69.8, 65.7 and 63.3 at X 240, 250 and 260 (`foot_env_c.py`).
  - Without the facets the sphinx foot touched the nose shoulder (0.0 mm).
- **Parting line.** One line runs on three planes:
  - Z 74 at the R77 scoop junction;
  - X 223.8, the middle of the step cone;
  - Z 56 under the visor.
- **Collar.** It is revolved by construction: a concave root of 1.5 × R2, a 45° flank and an R2 top round.

**Checks** (skins out_C_*; `checks_c.sh`, swept checks via sweptdist3):

| Check | Result |
|---|---|
| Motion set, roll −45..+60 (`clear3.py`) | Min **5.39 mm**; 0 of 117,671 samples under 5.25. The closest point is the keel scoop at X 241, \|Y\| 49, Z 59. |
| Sphinx | Nose **7.92 mm**, keel 16.1 mm, camera reserve 16.5 mm |
| Belly | Skin ≥ 7.03 mm; legs 3.1 mm above the wear-strip plane |
| Interior fit (`interior.py`) | The camera reserve is 0.5 mm inside the nose. The keel bears on the end-frame top flange at Z 49.2. The plate seats the lidar. Other gaps are as in v3. |
| Hip stops, front, folded knee (`stops_c.py`) | Hip −90 contacts at roll ≥ 39 (v3: ≥ 41). Hip +80 contacts only at roll 59. +78 is clean. |

**Folded front leg at outward roll ≥ 39°.**
- The contact is the folded foot on the cheek and shoulder, about 100 mm from the roll axis.
- **Robot upright, power off.** The leg's centre of gravity is outboard, so gravity rolls the leg inward and away from the contact. The contact load is 0.
- **Robot on its side.** The load is the leg's own weight: 1.6 kg × 9.81 × an estimated CG radius of 0.07 m, over 0.10 m, gives about **11 N**.
- **Body weight.** It cannot pass through this contact. With the robot on its back, it rests on the lidar and the pack tops, which stand above the foot (Z 104).
- **Motor-driven.** The RS02 peak of 17 N·m over 0.10 m gives about 170 N.
- **Bumper.** The skin can serve as the bumper for the leg-weight case. No limits are added.

**Plate** (`plate_calc_c.py`; 5052-H32, 4.83 mm, riser ±16):
- At 3 g: 6.1 MPa, camera deflection 0.41 mm, rotation 0.23°.
- Frontal first yield at 437 N.
- **Forward fall.** The plate's face-plant yield case remains, but in v4 it is unlikely to apply. A forward fall about the rear feet lands on the front thigh discs first, and the face stays at least 78 mm above the ground line.

**DFMA.**
- 17 fabricated pieces. The nose and keel are one two-filament print, and the visor is a second filament in the same print.
- ISO 4762 screws: **34 + 4**, which is two more than v2.
  - The two extra are the nose M3 screws at the crown reveal.
  - Proposed fix, not built: clamp a keel lip under the two plate-foot M4 screws (M4 × 16) and drop the two M3. That restores 32 + 4.

**Renders.** `renders/body_form_v4_{studio,side,front,rest,under,compare}.png`.
