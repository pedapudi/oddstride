# Tinfox interfaces for the SolidCraft build

All numbers are mm and come from `params.json` (names in backticks). If a number here and
`params.json` disagree, `params.json` wins; report the mismatch.

## Frames

- **Body frame:** X forward, Y left, Z up. Origin at the body centre, Z = 0 on the four
  hip-roll axes. (The Fusion reviews use the same numbers; they call -Y "left".)
- **Leg frame:** same axes; origin at the front-left hip point, the crossing of the roll
  axis (the X axis) and the hip-pitch axis (the Y axis). In the body frame the FL hip
  point is (`hip_px`, `roll_y`, 0) = (221.9, 68, 0). +y is outboard. Leg parts are modeled
  in the leg frame with the leg **straight down** (hip pitch 0, knee 0): knee axis at
  z = `knee_z` = -170, foot centre at z = `foot_z` = -318.
- Joint angles are right-handed about +Y (pitch) and +X (roll). Hip +30 swings the knee
  backward; knee is negative in use (range -156 to -48, nominal stand 0 / 30 / -60).
- Other legs reuse the FL parts: roll-group parts are symmetric about z = 0 and are placed
  by rotation; thigh, crank and shin parts get mirrored right-hand builds (`mirror_y`).

## Purchased parts

| Part | Geometry |
|---|---|
| RobStride RS02 | Body Ø78.5 (`motor_r` 39.25) x 45.4 deep (`motor_depth`). Front face carries 9 x M3 stator threads on a 73 mm circle (`stator_bc_r` 36.5) and the output flange with 6 x M4 threads on a 24 mm circle (`output_bc_r` 12). Rear cap is smaller (about Ø72 x 12) with connectors at its rim. |
| 6810-2RS | 50 x 65 x 7 (`brg_id`, `brg_od`, `brg_w`). Inner ring OD about 54.5, outer ring ID about 60.5. |
| 6001-2RS | 12 x 28 x 8 (`knee_brg_id`, `knee_brg_od`, `knee_brg_w`). |

## Hip roll group (leg frame; roll axis = X axis)

| Item | Position |
|---|---|
| End-frame mating face | x = `hx0` = -76.45 (body X 145.45). The frame is behind it (x < hx0). |
| Roll motor | Axis X, front face at x = `mface` = -78.5 facing +x, body back to x = -123.9. Stator holes at 0, 40, ... 320 deg from +y toward +z; output holes at 0, 60, ... |
| `roll_housing` | Barrel `barrel_r` 43, x hx0 .. hx0+21. Bearing bore Ø65 over the same length. Pilot flange `pilot_r` 41, x hx0-6 .. hx0, pocketed for the motor from the rear, 2.05 web at x mface .. hx0 with a Ø60 passage. 9 x Ø3.4 on r 36.5. Ears to y = `ear_y` = -53, z = +-`ear_z` = +-25, 16 thick (`ear_t`) from the mating face, Ø8.04 sleeve bores (6 mm land, then Ø8.5). |
| Bearings | x hx0 .. hx0+7 and hx0+14 .. hx0+21. Outer spacer Ø65 x Ø61 x 7 and inner spacer Ø54 x Ø50 x 7 between them. |
| `roll_retainer` | Flat ring x hx0+21 .. hx0+21+`retainer_t`, OD `barrel_r`, ID Ø60, 9 x Ø3.4 on r 36.5. M3 x 30 screws clamp retainer and housing to the motor face. |
| `roll_clamp_washer` | Ø56 x 2 at x mface .. hx0, 6 x Ø4.5 on r 12; clamps the inner rings against the motor output. |
| `carrier` journal | Ø50, x hx0 .. hx0+21, then a Ø56 shoulder. 6 x Ø4.5 on r 12 along X, head seats at x = `journal_seat_x` = -53.5 (M4 x 30 into the motor output). A window in the +x cup wall on the roll axis gives a straight 3 mm key access. |
| `carrier` cup | Axis = Y axis (pitch). Wall `cup_r_in` 39.6 to `cup_r_out` 44, y `cup_back_y` -48.4 .. 0, open at the back for motor insertion and leads. Flange y 0 .. `cup_flange_t` 6, hole `cup_hole_r` 29, 9 x Ø3.4 on r 36.5 at 20, 60, ... 340 deg (from +x toward +z), counterbored Ø6.5 x 3.4 from +y so M3 x 8 heads sit flush. Carrier is 6061, symmetric about z = 0. |
| Hip motor | Axis Y, front face at y = 0 facing +y, body y -45.4 .. 0. |

## Thigh group (leg frame, leg straight; rotates about the Y axis)

| Item | Position |
|---|---|
| Hip output | Face y = 0, 6 x M4 on r 12 at 0, 60, ... deg (from +x toward +z). |
| `thigh_inner` hub | Disc `hub_r` 27, y 0 .. `hub_t` 12, passes the carrier flange hole with 2 mm radial clearance. Everything of the thigh outside r 27 stays at y >= 6.8 (0.8 above the carrier flange). |
| Knee motor | Coaxial with the hip motor. Back at y = `knee_motor_back_y` 12, front face y = `knee_motor_face_y` 57.4 facing +y. Stator holes at 20, 60, ... 340 deg. Leads leave at the rear rim. |
| `knee_stator_ring` | Flat ring y 57.4 .. 61.4 (`stator_ring_t`), ID Ø58, OD R44, 9 x Ø3.4. |
| `thigh_outer` | Plate y `cheek_out_y0` 88 .. `cheek_out_y1` 96 with four bosses down to y 61.4 at stator positions 20, 60, 300, 340 deg (long M3 through plate, boss and ring into the motor). The five rear positions take short M3 x 8 through the ring only. |
| Thigh cheeks at the knee | Inner cheek y `cheek_in_y0` 46 .. `cheek_in_y1` 54, outer cheek y 88 .. 96. Open toward +x below the motor so the shin can fold forward (at knee -156 the shin centreline passes x = 44 at z = -70). |
| Knee axis | Parallel to Y through (0, -170). M8 bolt through both cheeks; Ø12 sleeve y 54 .. 88. |
| Crank pin | Parallel to Y at radius `crank_r` 28 from the motor axis, at angle 78 deg - knee angle (from +x toward +z): (5.82, 27.39) with the leg straight, sweeping 126 .. 234 deg over the knee range. |
| `input_crank` | Hub R18 on the knee output (6 x M4 on r 12), fork centred on y = `rod_y` 73: gap `fork_gap` 8.75, seat faces `fork_seat_span` 18.6 apart. Pivot: M4 x 25 through a Ø6 x Ø4 sleeve 18.6 long. |
| `pushrod` | 6.35 plate centred on y = 73, eyes Ø15 with Ø8 bores for flanged bushings (6 ID), 170 between centres, stem 9.5 wide. Always parallel to the thigh line. Its x ranges from -28 to -16.5 over the knee range. |

## Shin group (leg frame, leg straight; rotates about the knee axis)

| Item | Position |
|---|---|
| Shin halves | `shin_inner` y `shin_y0` 54.6 .. `shin_split_y` 71, `shin_outer` y 71 .. `shin_y1` 87.4. |
| 6001 seats | y 55 .. 63 and y 79 .. 87 (1 mm shims to the cheeks), 16 mm inner spacer between. Shoulders on the inside. |
| Rocker pin | Radius 28 from the knee axis at (5.82, -170 + 27.39) with the leg straight; same fork as the crank, centred on y = 73. |
| Foot | Sphere `foot_r` 22 centred at (0, 71, -318). |
| Clamp screws | Two M4 with Ø8 sleeves through both halves, about 37 and 105 below the knee. |

## Body frame parts

| Item | Position |
|---|---|
| `end_frame` (x2; rear copy turned 180 deg about Z) | 6061 plate 13 thick (`frame_t`), X 132.45 .. 145.45, Y +-97, Z -46 .. 49.25. Motor window R42.8 at each hip (Y +-68, Z 0) open outboard as a leg-path slot. Lead gates: bottom (\|Y\| > 30, Z < -34) and top centre (\|Y\| < 46, Z > 42.8). Inside corners R3. Hip joint per side: two M4 taps with Ø8.06 x 1.15 sleeve counterbores in the +X face at Y = +-15, Z = +-25. Cradle pad X 145.45 .. 175.5, \|Y\| <= 40.8, Z 34 .. 42.8. Floor foot (8 thick, \|Y\| <= 24) inner face at X 118.78, which gives hand space for the rear breakout's outer XT30 pair in the two-deck layout (2026-12-06; was X 112; 118.78 after the core-to-breakout tolerance stack). Deck taps in the top face. Floor taps (M4) in the bottom face at X 125.3 and 139, Y +-14 (X 125.3 was 118). The v8 belly pan uses the X 139 taps through its tab lands under the plate. |
| `deck` | 6061 sheet `sheet_t` 3.175 at Z 49.25 .. 52.425, X +-145.45, Y -100 .. 97. |
| `floor` | 6061 sheet at Z -49.175 .. -46, X +-96 x Y +-100, tongues \|Y\| <= 24 out to the end frames. Also the pack tray. |
| Packs | Two Milwaukee M18 8 Ah packs on the floor, \|X\| <= 94.6, withdrawn along +Y. |
| Enclosure | On the deck, X -145 .. 114, about 43 tall, holds the boards. |
| Head | Cradle on the front frame pad, two root screws from +Z. |

## Chassis and motor-complex contract

The chassis (end frames, deck, floor, body) is fixed. A motor complex is everything from the roll
housing outward: roll motor, roll housing and retainer, carrier, hip and knee motors, thigh, crank,
pushrod, shin and foot. Any complex that meets this contract fits the same chassis.

**Fixed interface** (params.json; `checks/motor_complex.py` fails a variant that changes one):

- Mating face at leg x = `hx0` (body X 145.45). Two M4 taps per hip with Ø8.06 sleeves at
  Y ±15, Z ±25 in the end frame's +X face (`ear_y`, `ear_z`, `sleeve_od`).
- Roll axis at (`roll_y`, Z 0). Paired 6810 bearings (`brg_*`) in the roll housing.
- Motor window R42.8 (`frame_window_r`) with the bottom and top lead gates. The roll motor and
  housing pilot must pass it with 1.5 mm radial clearance: roll motor r ≤ 41.3.
- Frame, pad and deck planes (`frame_*`, `pad_*`, `deck_z`, `floor_z`).

**Allowed envelope:**

- The hip motor rear stays at or outboard of leg y = `hip_back_y` (−45.4). This keeps the FL–FR
  motor gap and the head package. A deeper motor moves outboard: `hip_out_y` = max(0, depth − 45.4)
  shifts the hip output plane and the whole thigh group outward by that amount.
- The carrier cup stays clear of the end-frame stop bar (X 165.5..176.9 inboard of
  |Y| = `roll_y` − 45 cos 10°). It must end 1 mm short of the bar in X, or keep its back rim
  1 mm outboard of the bar's inner edge (`cup_back_y` ≥ −43.32).
- The legs' swept volume over roll −45..+60, at all postures of the motion set, keeps the 5.25 mm
  guard to the body skin.

**Motor model.** Each model is a small named set in `motors.json`: r, body_r, depth, proud, bc_r, n,
thread, pilot_r, cap_r, cap_len, port_z, port_a, and a canonical envelope part. `params.json`
`_motors` selects one model per joint, which expands to `<joint>_m_<field>`. The cup bore, the
flange pattern and port windows, `thigh_head_r`, the knee cradle bore and bosses, the knee stator
ring holes, `knee_motor_face_y`, `ysh` (the knee linkage and shin planes) and the motor clocking
all derive from those values. There is one master construction per part and no per-model copies.

**To add a motor model:**

1. Measure the maker's STEP. Add a `motors.json` entry and an envelope part in the canonical
   frame (output face at z 0, body toward −Z).
2. Write an overlay `params_<name>.json` with `_motors`. If the hip round (`thigh_head_r`)
   changes, add `thigh_rod_R` and `thigh_fold_R` from `scratch/leg_layout/clearance.py`, run on
   that variant's shin and foot. Add `cup_back_y` if the cup reaches the stop bar.
3. Build: `TINFOX_PARAMS=params_<name>.json ./build.py <parts>` writes to `build/v_<name>/`.
   Assemble with `TINFOX_PARAMS=… TINFOX_ASM_TAG=… ./assemble.py --lite groups|leg|tinfox`.
4. Check: run `TINFOX_PARAMS=params_<name>.json checks/motor_complex.py` for the interface. Add
   `--cloud` with the leg clouds from `scratch/rs06_fit/cloud_variant.py` for swept clearance.

**Open item.** The construction mounts each motor on its output plane. The real stator face sits
behind it by `proud`: 4.0 mm on RS02, 1.5 mm on RS06. The carrier flange and the knee stator ring
must stand off by that amount before release. This affects both motors and is not applied yet.

## Colours

Orange accents `#c4622d` (thigh outer, foot detail), dark `#1e211f` (housing, carrier, crank),
ivory `#e9e2d0` (thigh inner, enclosure, head), aluminium `#9a9b98`, steel `#b8bcc0`,
rubber `#111111`.
