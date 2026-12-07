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
the collar's lower rear edge against the front thigh at full forward swing: seat x 313.6 gives 5.43, at 5.25
required. Raising the head buys little (z 46: 312.8; z 58: 308.9) and would rise above the roof. The
lidar's view is not the limit: its lowest ray (6° past its base plane, from the window centre) meets the
ground at x 235.5, 20.8 behind the front toes (was 239.7). The camera is now the face of a nose lofted out of
the belly under the front frame.

## Fans (`fans_study.py` → `fans.svg`, `fans.json`)

Air needed (method of `../../scratch/cooling/REPORT.md`, flow from heat at a 10 K rise): 63.4 W of boards
plus 5 W per fan gives 5.7 L/s with one fan, 6.1 with two, 6.5 with three (M from the stated heats). That
report found a single 120 × 15 gives 5.5 L/s in its duct; a high-speed 120 × 25 should exceed the need
(E, check the fan sheet).

- **Two 140 × 25: no home.** Inner width 134, inner height 121; a belly pod would widen the body and fails
  the sweep (0.2).
- **Three 120 × 25: no home.** Only one fits on any face.
- One 120 under the belly, centred: sweep 6.6, no wider, **33 deeper** (height 160). Air runs under the
  face-down core, rises at both ends, crosses the boards and leaves by flank slots. Belly service gains a
  fan cover.
- One 120 on the roof: roof rises 13 to z 89, and it takes 120 of track and 144 cm² of the top.
- One 120 standing in a flank: width 166 (194 with both) and it fails the sweep (1.4).
- **Without a real cost: the present two 60 × 25 remain the largest that fit.** An 80 mm inlet beside the
  logic sink may fit; not checked.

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
tube gives 1.6 L more space (room for 80 mm fans) at the cost of two more pieces, two long joints and 229 mm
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
