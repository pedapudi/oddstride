# Tinfox interfaces for the SolidCraft build

All numbers are mm and come from `params.json` (names in backticks). If a number here and
`params.json` disagree, `params.json` wins; report the mismatch.

**Default motors (2026-12-06): RS06 on hip roll, hip pitch and knee.** Overlays:
`params_rs02roll.json` (RS02 roll, RS06 hip and knee) and `params_rs02.json` (all RS02, the legacy
build). Rows marked "(RS02 values)" still quote the legacy numbers; evaluate the default with
`tinfox_params.values()` (for example, RS06: `knee_motor_face_y` 62.5, `rod_y` 78.1, `hip_out_y` 5.1).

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
| RobStride RS06 (default, all joints) | Barrel R41, stator lugs to r 44 (`roll_m_r`), 50.5 deep. Output pilot R26 stands 1.5 proud of the stator face. 8 x M3 stator taps on r 41 (8 deep) at 22.5 + k 45 deg, 6 x M4 output taps on r 12 (4.2 deep, `out_thread`). Rear cap R35 x 16 with the two sockets on flats at +-33.1. |
| 6810-2RS | 50 x 65 x 7 (`brg_id`, `brg_od`, `brg_w`). Inner ring OD about 54.5, outer ring ID about 60.5. |
| 6001-2RS | 12 x 28 x 8 (`knee_brg_id`, `knee_brg_od`, `knee_brg_w`). |

## Hip roll group (leg frame; roll axis = X axis)

| Item | Position |
|---|---|
| End-frame mating face | x = `hx0` = -76.45 (body X 145.45). The frame is behind it (x < hx0). |
| Roll motor | Axis X, output face at x = `mface` = -78.5 facing +x, stator face at `roll_seat_x` = mface - `roll_m_proud` (RS06 -80.0). RS06 body back to x = -129.0 (body X 92.9). Stator holes at 180/n - 90 + k 360/n deg from +y toward +z (RS06: 22.5 + k 45). |
| `roll_housing` | Barrel `barrel_r` 45.2 (crown 44.2 at the frame face to 45.7), x hx0 .. hx0+21. Bearing bore Ø65 over the same length. Web from `roll_seat_x` to hx0 (RS06 3.55 thick, RS02 6.05) with a Ø60 passage, seated on the roll stator face. Spigot ring `pilot_r` 44 from the back plane `roll_seat_x` - 2.45 (RS06: hx0-6) to the web, pocketed R(`roll_m_body_r` + 0.15) over the motor barrel with a relief r 3.4 about each stator tap for the RS06 lugs and an open slot (`rib_w` + 0.6 wide, at +z) for the RS06 barrel rib (14 x 2.6 from r 41, corners at r 44.16). `roll_m_n` x Ø3.4 on `roll_m_bc_r`. Ears to y = `ear_y` = -53, z = +-`ear_z` = +-25, 16 thick (`ear_t`) from the mating face, Ø8.04 sleeve bores (6 mm land, then Ø8.5). |
| Bearings | x hx0 .. hx0+7 and hx0+14 .. hx0+21. Outer spacer Ø65 x Ø61 x 7 and inner spacer Ø54 x Ø50 x 7 between them. |
| `roll_retainer` | Domed ring from x hx0+21, crown `barrel_r` + 0.5, ID Ø60, `roll_m_n` x Ø3.4 on `roll_m_bc_r`, spot faces to `rr_t` (RS06 3.45, RS02 1.5). ISO 4762 M3 x 35 (`roll_scr_l`) clamp retainer and housing to the roll stator: 7.0 mm engagement on RS06, 6.45 on RS02. |
| `roll_clamp_washer` | Ø56 x 2.05 at x mface .. hx0, 6 x Ø4.5 on r 12 at `carrier_os_a` + k 60; clamps the inner rings against the motor output. |
| `carrier` journal | Ø50, x hx0 .. hx0+21, then a Ø56 shoulder. 6 x Ø4.5 on r 12 along X at `carrier_os_a` + k 60 (RS06 hip: 30, 90, ...; RS02 hip: 0, 60, ...), head seats at x = `journal_seat_x` = mface + 26 = -52.5 (M4 x 30, 4.0 mm into the 4.2 mm RS06 output taps). Ø8.5 head counterbores run through the -x cup wall only; the pair at +-`carrier_tr_a` whose head path crosses the flange keeps a full-length trough. A window in the +x cup wall (top at min(`hip_out_y` - 3, flange underside)) and two Ø5 key bores at +-`carrier_os_a` give straight key access. |
| `carrier` cup | Axis = Y axis (pitch). Wall `cup_r_in` to `cup_r_out` (RS06 44.35 .. 48.75), y `cup_back_y` .. flange, open at the back for motor insertion and leads. Flange seats on the hip stator face: y `hip_seat_y` .. + `cup_flange_t` 6 (RS06 3.6 .. 9.6), hole `cup_hole_r` 29, `hip_m_n` x Ø3.4 on `hip_m_bc_r` at 180/n + k 360/n (from +x toward +z), counterbored Ø6.5 x 3.4 from +y; ISO 4762 M3 x 10, 7.4 mm engagement. Stop fingers r `barrel_r` + 1.5 .. + 4.5. Carrier is 6061, symmetric about z = 0. |
| Hip motor | Axis Y, output face at y = `hip_out_y` (RS06 5.1) facing +y, stator face at `hip_seat_y`, rear at y -45.4. |

## Thigh group (leg frame, leg straight; rotates about the Y axis)

| Item | Position |
|---|---|
| Hip output | Face y = 0, 6 x M4 on r 12 at 0, 60, ... deg (from +x toward +z). |
| `thigh_inner` hub | Disc `hub_r` 27, y 0 .. `hub_t` 12, passes the carrier flange hole with 2 mm radial clearance. Everything of the thigh outside r 27 stays at y >= 6.8 (0.8 above the carrier flange). |
| Knee motor | Coaxial with the hip motor. Back at y = `knee_motor_back_y` 12, front face y = `knee_motor_face_y` 57.4 facing +y. Stator holes at 20, 60, ... 340 deg. Leads leave at the rear rim. |
| `knee_stator_ring` | Flat ring on the knee stator face: y `knee_seat_y` .. + `stator_ring_t` 4 (RS06 61.0 .. 65.0), ID Ø58, three lugs into the cradle collar notches, six Ø3.4 at +-a, +-3a, +-5a (a = 180/n). |
| `thigh_outer` | Plate y `cheek_out_y0` .. `cheek_out_y1` with four bosses down to the ring at +-a, +-3a: ISO 4762 M3 x 40 through plate, boss and ring into the stator, head seat `th_m3_seat` = `knee_seat_y` + 33 (7.0 mm engagement). The +-5a positions take M3 x 10 through the ring only (6.0 mm engagement). |
| Thigh cheeks at the knee | Inner cheek y `cheek_in_y0` 46 .. `cheek_in_y1` 54, outer cheek y 88 .. 96. Open toward +x below the motor so the shin can fold forward (at knee -156 the shin centreline passes x = 44 at z = -70). |
| Knee axis | Parallel to Y through (0, -170). M8 bolt through both cheeks; Ø12 sleeve y 54 .. 88. |
| Crank pin | Parallel to Y at radius `crank_r` 28 from the motor axis, at angle 78 deg - knee angle (from +x toward +z): (5.82, 27.39) with the leg straight, sweeping 126 .. 234 deg over the knee range. |
| `input_crank` | Hub R18 on the knee output (6 x M4 on r 12, M4 x 10 with 3.7 mm engagement), fork centred on y = `rod_y`: gap `fork_gap` 8.75, seat faces `fork_seat_span` 18.6 apart. Pivot: hardened ground pin 6 g6 x 18 (`crank_pin_l`, part `pivot_sleeve`) in Ø6 H7 bores, retained with retaining compound. |
| `pushrod` | 6.35 plate centred on y = `rod_y`, eyes Ø15 with Ø8 bores for PTFE-lined steel-backed flanged bushings 6 x 8 x 4, flange 12 x 1 (SKF PCMF 060804 E; replaces iglide G GFM-0608-04, same envelope), two per eye. 170 between centres, stem 9.5 wide. Always parallel to the thigh line. Its x ranges from -28 to -16.5 over the knee range. |

## Shin group (leg frame, leg straight; rotates about the knee axis)

| Item | Position |
|---|---|
| Shin halves | `shin_inner` y `shin_y0` 54.6 .. `shin_split_y` 71, `shin_outer` y 71 .. `shin_y1` 87.4. |
| 6001 seats | y 55 .. 63 and y 79 .. 87 (1 mm shims to the cheeks), 16 mm inner spacer between. Shoulders on the inside. |
| Rocker pin | Radius 28 from the knee axis at (5.82, -170 + 27.39) with the leg straight, centred on y = `rod_y`. Hardened ground pin 6 g6 x 24 (`rocker_pin_l`, part `rocker_pin`) trapped between the shin halves in blind Ø6 bores drilled from the rod gap faces (0.2 end float); no screw, nut or sleeve. |
| Foot | Sphere `foot_r` 22 centred at (0, 71, -318). |
| Clamp screws | Two M4 with Ø8 sleeves through both halves, about 37 and 105 below the knee. |

## Body frame parts

| Item | Position |
|---|---|
| `end_frame` (x2; rear copy turned 180 deg about Z) | 6061 plate 13 thick (`frame_t`), X 132.45 .. 145.45, Y +-97, Z -46 .. 49.25. Motor window R45.5 (`frame_window_r`) at each hip (Y +-68, Z 0) open outboard as a leg-path slot. Lead gates: bottom (\|Y\| > 30, Z < -34) and top centre (\|Y\| < 46, Z > 42.8). Inside corners R3. Stop bar end arc r `barrel_r` + 2 = 47.2 about each roll axis; cradle pad relief r 47.2 over the housing and r `barrel_r` + 6 = 51.2 from X 164.5 for the carrier finger sweep (4.05 mm left to the root taps). Hip joint per side: two M4 taps with Ø8.06 x 1.15 sleeve counterbores in the +X face at Y = +-15, Z = +-25. Cradle pad X 145.45 .. 175.5, \|Y\| <= 40.8, Z 34 .. 42.8. Top-gate land (D frame, belly-top body, 2026-12-06): \|Y\| <= 20 (`ef_land_hy`) raised from Z 42.8 to the frame top Z 49.25 (`ef_land_z`) with R3 roots, two M3 taps (2.5 x 12 from +Z) at Y +-12 (`ef_land_tap_y`), X 138.95: the rear deck (3.175) and the front raised upper plate tongue (1.6, underside 49.25) each take two ISO 4762 M3 x 10 (6.8 / 8.4 engagement). These are the only deck fixings on the D frame; the beam taps at Y 56 / 72 / 88 were removed (Y 56 broke into the window, 72 and 88 sat in the 3.75 beam). \|Y\| 20 .. 46 of the gate stays open. No floor foot and no floor taps on the D frame: the belly trough panel (\|Y\| <= 50, floor Z -73.45 inner) ends at the frame inner faces and the breakouts run to 1.5 mm of them. Frame B (`end_frame`) keeps its foot and floor taps (X 125.3 and 139, Y +-14) for the `floor` sheet. |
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
- Motor window R45.5 (`frame_window_r`) with the bottom and top lead gates, sized for the RS06 roll
  motor (lugs r 44; the barrel rib corners reach r 44.16, 1.34 mm from the window). The roll motor and the housing spigot ring (`pilot_r` 44) must pass it with
  1.5 mm radial clearance: roll motor r ≤ 44. Housing barrel `barrel_r` 45.2 (RS06 stator holes on
  r 41 keep 1.5 mm of wall); the stop bar and pad relief follow it.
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

**Stator seating (closed 2026-12-06).** Each motor's stator face sits `proud` behind its output plane
(4.0 mm on RS02, 1.5 mm on RS06). The carrier flange seats at `hip_seat_y` = `hip_out_y` - `hip_m_proud`,
the knee stator ring at `knee_seat_y` = `knee_motor_face_y` - `knee_m_proud` and the roll housing web
at `roll_seat_x` = `mface` - `roll_m_proud`. The output-side parts (thigh hub, crank, clamp washer,
journal) stay on the output planes. `checks/motor_complex.py` checks the stator screw engagements
(ISO 4762, 6 mm minimum, 0.5 mm short of the tap).

## Colours

Orange accents `#c4622d` (thigh outer, foot detail), dark `#1e211f` (housing, carrier, crank),
ivory `#e9e2d0` (thigh inner, enclosure, head), aluminium `#9a9b98`, steel `#b8bcc0`,
rubber `#111111`.
