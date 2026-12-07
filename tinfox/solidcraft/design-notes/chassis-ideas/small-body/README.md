# Small body: upright PDN2 with end-frame breakouts, four exterior forms

The owner chose the upright PDN2 and the end-frame breakouts ("both look good") and asked for the plans on
the smaller body. This folder packs those boards into one layout, derives the narrowest section and lowest
roof they allow, and redraws the crowned-shoulder, continuous-keel and shoulder-extension forms on it,
plus the tube body. The earlier wide-body sheets in `..` are unchanged.

All dimensions are in mm, in the robot frame (x forward, y left, z up, hip-roll axes at z = 0). The legs
are the current RS06 legs at stand, DL 56.7. **M** marks a number measured by the scripts here; **E** an
estimate.

## The body

| | Small body | Earlier rounded tray |
|---|---|---|
| Width at the mid-body section | **138.8** M (core board 130 + 2 clearance + 2.4 skin per side) | 200.6 |
| Roof (flat top, T-track face) | **z 76** M | z 88 |
| Belly | **z −50.5** M | z −76.6 |
| Height | **126.5** M | 164.6 |
| Shell between the end walls | x −119 to +119 M; packs reach −191, end frames ±173.8 | −191 to +190.5 |
| Camera nose front | x 187.8 M | 190.5 |
| L2 dome front | x 376.8 M, **126.5 ahead of the front hip axis** | 384.8, 134.5 ahead |

Width and depth are set by the core power board lying face down across the belly; the roof is set by the
PDN2 standing on edge and the logic board's tallest fuse under the track bosses. Codex's upright concept
was 170 wide, the earlier end-breakout layout 190.

Layout (`small_body.py` → `layout_side.svg`, `layout_plan.svg`, `layout_section.svg`, `layout.json`):
core board face down at the belly, x −58..58; PDN2 upright on the right side, x −55..45, fins outboard
forming the duct wall, plugs and parts facing inboard; logic board across the front bay at z 47, its sink
turned to the right half; breakouts inboard of the roll cans, rear x −115..−90 under the pack deck, front
x 90..115; Orange Pi above the core on the left; inlet fan front-left under the logic board, exhaust fan
rear-right under the deck; packs on the deck at the rear.

**Rear corner.** PDN2 is 76 tall on edge and its top (z 60.9) is above the pack deck's underside (z 49.25),
so it cannot run under the packs as in Codex's concept (x −118..+3). It starts at the pack front instead,
and the rear breakout keeps the corner under the deck. This is a hard result (heights), not a choice.

**PDN2 length** (`pdn2_length.svg`, `--pdn2 L`): at 90 the body is unchanged with 12 to the logic board;
at 100 (start value) 2 mm; at 121 it runs 19 under the logic board, so either the logic board rises 15 (roof
91) or it slides forward through the front frame. The body above is sized for 100.

## Clearance checks (all M, `checks.json`, `forms_sweep.json`)

- **Leg sweep**, continuous roll −45..+60 against the 5.25 requirement: every form passes with no point
  under 5.25. Body minimum: crown 20.1, keel 20.2, shoulder extension 6.3, tube 6.4. Brow 9.4 (left-shoulder
  brow 6.5), collar 5.8, L2 9.4, camera nose 7.9.
- **Boards**: no overlaps; closest pairs 1.0 (core sink to Orange Pi, logic to inlet fan, core to exhaust
  fan, core to PDN2); logic over the front roll can 3.5; logic's tall fuse 6.2 under the roof inside;
  Orange Pi header pull 29.8 under it.
- **Plug withdrawal room**: breakout leg outlets 32 each; PDN2 face above the core sink 47, but only 4 in
  its lowest 17 mm band, so no plugs there; core plugs open downward with the belly panel off; logic plugs
  open upward with the top off.
- **Pack release**: forward is blocked by the 24.1 step from the pack top to the roof, so the receivers must
  release rearward; the rearward slide (58) clears the rear thigh silhouette at stand by only 2.2.

## Rules used

Hard: the leg sweep (5.25), board and part sizes, pack size and release path, plug withdrawal room, the
roll-can radius. Soft, from our own practice: 1.0–1.5 board-to-board air, 2.4 skin, 1 mm air around the
PDN2 in the tube. Owner-set: no saddle (so the roof does not rise over the head), flat tops, flush T-track.
Relaxed: the earlier 12-forward collar rim limit and the tapered collar; the flat-backed collar lets the head
sit 8 closer.

## Forms on this body

Sheets: `form_<form>_{iso,side,front,plan}.svg` for `crown`, `keel`, `shoulder`, `tube_half`, `tube_full`;
`forms_compare.png` (all forms, same views, same scale); `crown_old_vs_new.png`.

| | Crowned shoulders | Continuous keel | Shoulder extension | Tube, outer-half tubes |
|---|---|---|---|---|
| Flat top, pack front to brow (M) | 220 cm², band 100 at x 0 | 226 cm², 102 | **255 cm², 115** | 216 cm², 99 |
| T-track | 2 × 159 at y ±32, all forms (M) | same | same | same; band just holds both |
| Flank for the inlet grille at the fan (M, within 30° of vertical × 60) | 67 cm² | 68 cm² | 69 cm² | 42 cm², curved |
| Lid split and service | lid to the chine at z 30; top off reaches logic, Orange Pi, PDN2 plugs; belly off reaches core plugs | split follows the keel line rising forward, so the lid is deeper over the logic board | asymmetric lid; the brow rises from the left shoulder and must stay a separate piece | lid is the band between the tube crowns; the tubes wrap the drums and stay fixed; access from top and belly only |
| Pieces (E) | 8: lid, 2 side skins, belly, brow with collar, nose, 2 end closures | 8; simplest side tooling (one straight split line per side) | 8, plus a left-biased brow land that carries torsion | 8; two long curved tube pieces print on end or split at the frame |
| Leg sweep, body (M) | 20.1 | 20.2 | 6.3 | 6.4 |
| Width at the drums (M) | 138.8 body, drums outboard | 138.8 | 138.8 | **229.2** |
| Look | calm; reads as one tray with rounded shoulders | a single rising line; most directional | asymmetric, most purposeful head line | sleekest flanks; front-on it reads wide |

The shoulder extension gives the most flat top because its right side stays square to the C1 land; it pays
with the smallest sweep margin and an asymmetric head load. The crown and keel keep a 20 mm sweep margin,
which is room to reshape the end frames (open item). The keel is the cheapest to make.

## Tube body and the neck

Yes: the tube body takes the centred brow and collar unchanged (same sweep results). The tube radius is set
by the drums: 46.6 = PDN2 half-diagonal 43.2 + 1 air + 2.4 skin, 1.4 proud of the 45.2 drum barrel, on the
roll axes (y ±68), so it spans 229.2 overall. Codex's renders used 80 tubes, smaller than the real Ø90.4
drums.

- **Outer-half tubes** (`tube_half`): the tubes show only outboard of their axes; the body side sits at
  |y| 69.4, 1.4 outboard of each axis, so the small-body internals fit unchanged.
- **Full tubes** (`tube_full`): a keel 44 wide joins the tubes; the 130-wide core and the PDN2 at y −66 do
  not fit (drawn red). The tube holds the upright PDN2 only if PDN2 lies coaxial in it at x 30..120 (≤ 90
  long) and the core moves back to x −88..28. Not drawn further.

## Head

The neck is now a short broad brow (68 wide, 11 deep) whose top continues the roof, landing on a
flat-backed collar. The dome front sits 126.5 ahead of the front hip axis, down from 134.5. The limit is
the collar's rear edge against the front hip-pitch motors: seat x 313.6 gives 5.43, at 5.25 required.

The owner asked whether the full-tuck roll limits would let the head come back. They would not (M,
`rollprobe.py`, on the leg cloud the sweep uses). The full tuck is roll ±62 at hip 80,
knee −150 (`../../../REPORT.md` harness tables; `scratch/rs06_fit/cloud_variant.py` uses −62). That is
wider than the −45 to +60 already swept. The contact also happens at roll 0. The leg part nearest the
collar is the hip-pitch motor, a body of radius about 47 about the hip axis. Its front reaches x 297 and
its inner face sits at |y| 23 to 26 in every pose, standing included. The distance grows with roll either
way: 6 at roll 0, 9 at −35, 11 at +35. No roll limit and no pitch limit moves the head back. Tucking the
dome between the hip drums, as in the studio render, would need it in the 46 to 52 gap between the two
motors, against an 87 collar and a 75 lidar base. The only ways back are a collar above the motors (seat
about z 95, roughly 20 above the roof, which is a saddle) or a smaller sensor. Raising the head buys little (z 46: 312.8; z 58: 308.9) and would rise above the roof. The
lidar's view is not the limit: its lowest ray (6° past its base plane, from the window centre) meets the
ground at x 235.5, 20.8 behind the front toes (was 239.7). The camera is now the face of a nose lofted out of
the belly under the front frame.

## Fans (`fans_study.py` → `fans.svg`, `fans.json`)

Air needed (method of `../../scratch/cooling/REPORT.md`, flow from heat at a 10 K rise): 63.4 W of boards
plus 5 W per fan gives 5.7 L/s with one fan, 6.1 with two, 6.5 with three (M from the stated heats).

Where they fit (M, from the layout boxes and sections):
- **Two 140 × 25: no home.** Inner width 134, inner height 121; a belly pod would widen the body and fails
  the sweep (0.2).
- **Three 120 × 25: no home.** Only one fits on any face.
- **One 120 under the belly, centred:** sweep 6.6, no wider, **33 deeper** (height 160). Air runs under the
  face-down core, rises at both ends, crosses the boards and leaves by flank slots.
- One 120 on the roof: roof rises 13 and takes 120 of track. One per flank: width 166, fails the sweep (1.4).
- **80 × 25: no home without growing the body.** Above the 30-deep core layer an 80 needs z −15 to 65. Under
  the logic board there is 62.9; on the flanks the shoulder corner and the track bosses (z 60.9 at
  |y| 22 to 42) stop it at about 60. This holds even if PDN2 goes. The outer-half tubes take a 60, not an
  80: an 80 square needs Ø113 and the tube is Ø93.
- **60 × 25:** two fit (present slots).

Airflow (E: linear fan curves from the makers' maximum flow and pressure; duct taken as the earlier
cooling study's, 10.8 Pa at 5.06 L/s, so k = 0.42 Pa per (L/s)²):

| Fans | Max flow, pressure | Operating point | Against 5.7 to 6.1 L/s |
|---|---|---|---|
| 2 × NF-A6x25 PWM, both blowing in (parallel) | 17.1 m³/h, 2.28 mmH2O each | 5.0 L/s, 10.6 Pa | short; 12.1 K rise at 5 W per fan, about 11 K at the fans' real draw (about 1 W each, E), against the logic board's 12.8 K allowance |
| 2 × NF-A6x25, inlet and exhaust (series, as drawn) | same | 4.0 L/s | short |
| 2 × NF-A8 PWM (2200 rpm), if there were room | 55.5 m³/h, 2.37 mmH2O | 6.6 (parallel), 7.5 (series) | enough |
| 1 × NF-F12 industrialPPC-3000 PWM, belly | 186.7 m³/h, 7.63 mmH2O, 3.6 W | about 11.7 L/s at full speed | ample; can run slow |

**Recommendation:** one NF-F12 industrialPPC-3000 in the belly pod, blowing in through the filter and
exhausting by flank slots. It is the only option that meets the need with margin in this body. Its cost
is 33 of depth. The two 60s are the fallback only if that depth is unacceptable. They must then both
blow in, and their margin to the logic board's rating is about 5 %, below our 10 to 20 % rule.

### Air paths in chassis E (2026-12-07; `fans_e.py` → `fans_e.json`)

The owner doubts one fan reaches every part. They are right: traced on chassis E (shoulder extension,
120 belly inlet, PDN2 upright), three places get no through-flow from the belly fan alone.
- **PDN2 fins.** The core plate closes the bottom of the fin channel (1 mm gap) and the flank slots cover
  only part of it.
- **Logic 5 V sink.** It hangs under the logic board, and the board and the front breakout shadow it.
- **Logic top face.** It sits in a pocket closed by the lid and the front frame.

The core sink sits low while the flank slots sit high, so most air passes over it.

**The path.** The 120 blows in through a filtered pod under the belly into the core's face-down parts layer.
From there:
- The air leaves at both ends of the core board and rises past each breakout's part face.
- It crosses the bay and leaves by windows below the lid split.
- Two small internal boosters turn the dead zones into through-flow.

Fans (E = lumped estimate, basis in the JSON):

| Fan | Model | Where (centre x, y, z; axis) | Job | Flow |
|---|---|---|---|---|
| Belly | NF-F12 industrialPPC-3000 PWM, 120 × 25 | 0, 0, −63; up | filtered inlet | 12.1 L/s at 67 % speed, 21.9 Pa; bay at 8.3 Pa |
| PDN2 booster | NF-A6x25 PWM, 60 × 25 | −74.5, −36.5, 19; +x, in a tub pocket under the deck | blows the rear-rise air along the PDN2 fins and parts side | 3.8 L/s: fins 1.6 L/s (2.2 m/s), parts side 2.2 L/s |
| Logic sink | NF-A4x20 PWM, 40 × 20, screwed to the sink's fin tips | 69.5, −23, 21.3; up | impinges on the 5 V sink; air leaves both fin ends | 1.5 L/s, 2.3 m/s at the fin exits |

A 60 cannot reach the logic sink. Under the sink the room runs only from the PDN2 front end (x 45.5) to
the front breakout (x 90), 44 mm.

Windows replace the nine slots per flank. Open area is gross × 0.9 ribs × 0.6 insect mesh.

| Window | Size | Flow (E) |
|---|---|---|
| Left mid | x −44..40, z 0..48 | 5.3 L/s |
| Left front and right front | x 50..118, z 31..54, each | 2.0 L/s each |
| Right, over the PDN2 fins | x −44..40, z −10..50 | 1.6 L/s, fed only through the fins |
| Lid front, beside the brow root | 2 × 23 × 20 | 1.2 L/s |
| Belly pod inlet | 120 × 120, behind a woven filter | about 6,500 mm² open |

What each heat source sees (E; inlet 35 °C, bay air out 39.7 °C):

| Source | Air |
|---|---|
| Core parts layer | 3.0 m/s at the board ends, 36.4 °C |
| Core sink | about 1.0 m/s (needs 0.46) |
| PDN2 | 1.6 L/s on the plate at 36.7 °C. It needs 1.24 L/s at 40 °C bay air; about 46 °C is allowed at this flow |
| Logic 5 V sink | 2.3 m/s at 36.4 °C. **Short of the stated 3 m/s.** By `layout/logic/airflow.md` its ceiling falls from 55.5 to about 46 °C (interpolated), still above the 35 °C inlet. A 40 × 28 high-speed fan (Sunon or Delta class) or confirmed impingement data would close it |
| Logic underside | about 1.9 m/s toward the front windows |
| Logic top face | about 0.7 m/s to the lid front windows (weak) |
| Breakouts and their fuses | 1.4 m/s rising past their part faces |
| Orange Pi | its own fan, in bay air |
| Future Jetson | its own fan; above the Orange Pi, exhausting at the left mid window |

CAN PHYs follow whichever board they sit on.

**Electrical.**
- FAN 1: the belly fan alone (0.30 A), leaving one place free for a later Jetson-bay fan.
- FAN 2: the two boosters at full speed (0.08 A and about 0.05 A).
- Both headers are well under the 1.02 A hold.
- The belly fan runs throttled while the boosters run at full speed, which is why they are on separate headers.

**Confidence.** Moderate for the arrangement and which zones are dead. Low for the numbers, which are
lumped estimates with assumed fin gaps, part blockage and mesh. The board teams' sink and fin geometry and
a smoke or anemometer test on the first print will settle them.

### If PDN2 merges into the core (not drawn)

- The right-side bay, x −55 to 45 and |y| 25 to 66, from z −15 to 61 (0.31 L), becomes free, along with
  PDN2's 47 of plug room.
- The rear-corner conflict and the Jetson's block on PDN2 plug withdrawal both go.
- A core 176 × 130 (x ±88, up to the breakouts) fits the same floor. It adds about as much board area as
  PDN2 had (7,800 against 7,600 mm²).
- The roof stays at 76; the logic board's tall fuse and the head still set it. The width stays 138.8,
  set by the core.
- The duct loses PDN2's fins as its right wall, so the tub wall takes that job.
- It does not make room for an 80 mm fan.

## Open items

- End frames are 194 wide, wider than this body; reshape them (structural, drawn dashed).
- Pack receivers must release rearward; 2.2 over the rear thigh at stand is thin.
- Ray-check the L2 against the collar and legs in 3D; the C1 scan plane drops to about z 106.
- Logic board orientation and its sink, the 6.5 offset between the paired breakouts, and PDN2's final
  length (121 costs 15 of roof).
- Choose a fan option with the owner: belly 120 (deeper) or the two 60s.

## Build and assembly (DFMA review of the studio renders)

The studio renders read every form the same way: a light lid carrying the flat top, a dark lower tub, a dock
tray under the packs, a centred brow and collar, and a camera nose. Their shoulder extension is symmetric, so
it shares the crown's head and load path. This review takes the forms as rendered, built on this body
(`dfma_study.py` → `dfma.json`; sequence sheet `assembly_shoulder.svg`).

Assumed: a 256 × 256 × 256 mm printer bed; metal frame set common to all forms (two end frames, the 1/8 in
floor sheet that is the belly, the rear deck); printed shells; ISO 4762 M3, M4 for the head.

| | Shoulder extension | Continuous keel | Crowned shoulders | Tube, outer-half tubes |
|---|---|---|---|---|
| Split, lid / tub (M) | level, z 56; lid 20 deep, tub 106.5 | sloped plane z 16 to 38; lid 38 to 60 deep | level, z 30; lid 46 deep | z 46.6; tub widest at z 0, below the split |
| Fans, duct, board mounts | all inside the tub, below the split | split crosses both fans and grilles | split crosses both fans and grilles | inside, but the tub must split |
| Print support, per side (M, best face) | lid 5.3, tub 5.5 | lid 10.5, tub 5.3 | lid 10.1, tub 4.2 | lid 13; one-piece tub 90 |
| Undercuts | none; widest line on the split | none | none | one-piece tub traps the tube's inner wall; split into two flanks (each reachable from ±y) |
| Printed pieces (E) | 6 + belly hatch | 6 + hatch, + logic and PDN2 supports above the rim | as keel | 8 + hatch |
| Body screws (E) | about 32, 3 variants | about 36–40 | about 36–40 | about 42 |
| Interior / free volume (M) | 3.50 / 2.02 L | 3.53 / 2.02 L | 3.50 / 2.02 L | 5.16 / 3.62 L |
| Leg sweep, body (M) | 18.8 (symmetric) | 20.2 | 20.1 | 6.4 |

All pieces fit the 256 bed: lid 230 × 139, tub 238 × 139, dock tray 135 × 200, brow 154 long; the tube
flanks (242 long) print on end. Pieces: lid, tub, dock tray, brow with collar, nose, rear closure; the
belly hatch is in the floor sheet.

**Ranking.** 1 shoulder extension, 2 continuous keel, 3 crowned shoulders, 4 tube. The owner's read
holds, for a reason beyond its flat faces: the level split at z 56 sits above every board mount, both fans
and the whole sealed air path. The tub is then one carrier that locates the core, PDN2, breakouts, logic
ledge, fans and filters, and the lid is a 20-deep cover that carries only the tracks. In the crown and keel
the split crosses both fan grilles, so the duct seals across a joint, and the logic board and PDN2 top
need supports above the tub rim. Confidence: high that the shoulder beats the crown and keel and that the
tube is last; low between keel and crown (the keel's flat faces against the crown's level split). The
tube gives 1.6 L more space (room for 60 mm fans, not 80) at the cost of two more pieces, two long joints and 229 mm
width.

**Usable volume.** The three tray forms leave the same 2.02 L free; the bay ahead of the packs has 0.59 L.
A 100 × 79 Jetson carrier fits there above the Orange Pi, about 33 under the track bosses (module height
not checked). It blocks withdrawal of the PDN2 plugs, so it comes out first, or those plugs move to the
PDN2 top edge.

**Load paths.** Head: brow and collar to the metal front-frame land (4 M4) in every form, ahead of the lid
edge, so lifting the lid leaves the L2 aligned. T-track: track into the lid, lid to the deck front edge and
the front-frame land (4 M3). The 20-deep lid is the least stiff of the lids; anyone lifting the robot by a
track would load it, so tie the track ends to metal (estimate, not calculated). End frames: tied only by
the floor sheet and the rear deck. Ahead of the deck nothing metal joins the tops of the frames, because
the PDN2 and logic board rise above the deck plane. This is common to all forms and is the main open
structural item.
