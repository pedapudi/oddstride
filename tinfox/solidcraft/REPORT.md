# Tinfox in SolidCraft: evaluation report

Date: 2026-12-04. Tool: SolidCraft CLI 0.55.0 (official Linux x86_64 release, checksum
verified; source at `~/git/solidcraft`, tag v0.55.0, commit 021f715). Host: 24 cores,
122 GB RAM. All work was headless through command scripts; no GUI was used.
Fusion was not touched; the Fusion model remains the source of truth for Tinfox. (Superseded 2026-12-11: SolidCraft is now the source of truth; see `AGENTS.md`.)

## Phase 1 result in short

A complete, jointed, parametric Tinfox was built from scratch in about 70 minutes of
wall time by one orchestrator and eight parallel modeling agents. It has 29 custom
part scripts, 4 purchased-part stand-ins, 141 solid bodies and 24 joints; the four knee
linkages are closed loops. The whole robot rebuilds from its JSON sources in under
30 seconds, static interference of the whole robot takes 1 second, and the model
exports to URDF and MJCF that load in Isaac Sim and MuJoCo. SolidCraft iterated much
faster than the Fusion workflow for this kind of geometry (prismatic, turned and
plate-like parts). It has not yet been asked to make sculpted surfaces; that is phase 2.

## What was built

| Group | Parts (script in `parts/`) | Notes |
|---|---|---|
| Body frame (frame B layout) | `end_frame` (x2, one part), `deck`, `floor` | 13 mm 6061 end frames, 3.175 mm sheets; matches the FUSION-10 description. The deck carries the tapped and clearance holes for receiver, boards, cover and bracket. |
| Hip roll | `roll_housing`, `roll_retainer`, `roll_stock` (spacers, clamp washer), `carrier` | Sealed 6810 pair at 14 mm spacing; housing ears take the sleeved M4 hip bolts; the carrier is one 6061 piece (journal and hip-motor cup). All symmetric about z = 0, so one part serves four hips. |
| Thigh | `thigh_inner`, `knee_stator_ring`, `thigh_outer`, `knee_stock` | Inner part: hub, motor cradle, inner cheek, rear spine. Outer part: cover plate with four stator bosses. |
| Knee drive | `input_crank`, `pushrod`, `pivot_sleeve` | 28 mm cranks, 170 mm rod, forks as in `design/knee-linkage-pivots.md`. |
| Shin and foot | `shin_inner`, `shin_outer`, `foot` | Two halves split at y 71 with 6001 seats and the rocker fork; R22 foot. |
| Battery bay | `pack_receiver`, `block_keeper`, `side_door` (x2, one part), `m18_pack` stand-in | Two M18 8 Ah packs slide out of the +Y door. |
| Electronics | `enclosure`, `board_stack`, `bay_board_bracket` | Core and logic boards on the deck under a lift-off cover; computer power board upright in the -Y bay. |
| Head | `head_cradle`, `sensor_fascia`, `lidar_puck` stand-in | One printed cradle over the hips to a fascia in front. |
| Purchased | `rs02_envelope` (405 g), `brg_6810`, `brg_6001`; vendor RS02 STEP in `purchased/` | The STEP imports in 2.5 s; the simple envelope is used in assemblies. |

File organization is described in `README.md`. In brief: one shared `params.json`,
one JSON command script per part, generated rigid groups (one per moving link), and
generated top-level assemblies. Everything that defines the design is plain text.

## Checks and results

| Check | Result | Tool, time |
|---|---|---|
| Static interference, whole robot at stand | 0 interferences; 141 bodies, 465 candidate pairs | `inspect.interference`, 1.0 s |
| Knee sweep -48 to -156 (hip 30), one leg | Clear, 55 samples | `motion.interference`, 54 s |
| Hip sweep -90 to 200 (knee -130), one leg | Clear, 59 samples | `motion.interference`, 51 s |
| Roll sweep -60 to 60 at stand, one leg | Clear. Smallest gap to the end frame: carrier 2.4 mm at -46 deg (pad corner), thigh 17.7 mm | `motion.interference` 56 s; `joint.sweep` with gaps 0.1 s |
| Knee loop kinematics | Crank follows the knee to 1e-8 deg; no loop conflicts in any of the four legs | `joint.drive`, milliseconds |
| Leg swap, packs, doors, head and cover installed | Clear. Path: +1.5 mm X, then outward in Y descending 0.35 mm per mm, 225 mm. Smallest gap 0.54 mm (barrel to pad corner at the start), then 3.5 mm or more | `inspect.sweep_clearance`, 91 positions, 9 s |
| Pack withdrawal, 140 mm along +Y, door off | Only the intended sliding contacts (floor, rails); 6.35 mm to the deck underside | `inspect.sweep_clearance`, 7 s per pack |
| Cover lift-off along +Z | Clear, minimum 2.7 mm | 13 steps |
| Head against rolled hips, -60 to 60 deg | Clear, minimum 4.4 mm at 28 deg | stand-in sweep, 20 angles |
| Straight-tool access (no undercuts) | Every custom part reports 0 undercuts with its listed setups | `inspect.machinability` |
| Hex-key reach | Hip-output, carrier, receiver and door screws reachable by a straight key | `inspect.socket_reach` |
| MuJoCo fast check (MuJoCo 4.1.0) | Mass 16.71 kg. Stands at 0.29 m hip height, tilt 0.2 deg, peak torque 4.9 N m. Trot in place: peak 10.7 N m (limit 17), highest RMS 5.9 N m (rated 6), loop error 0.02 mm, no unexpected contacts | `checks/mujoco_check.py`, 0.5 s |
| Isaac Sim 6.2.0-rc.14 | URDF converts to USD with the installed importer, no errors | `checks/isaac_import.sh`, 13 s |

The knee actuators in the MuJoCo check drive the cranks, so knee torque reaches the
shins through the pushrod loops. The trot is an open-loop foot trajectory, not a gait
controller; the 5.9 N m RMS is close to the RS02 rated torque and is worth watching.
Not checked in phase 1: the 698-pose whole-robot sweep, door swing, and a physics run
inside Isaac Sim (only the import was run).

## Timings against Fusion

Fusion figures come from the 1,248 `*-timing.json` records in `fusion_native/audits/`
(summary in `checks/fusion-timings-summary.json`). They are whole scripted calls, so
the categories are approximate.

| Operation | Fusion (median / p90) | SolidCraft |
|---|---|---|
| Any call | 5.7 s / 127 s | 0.05 to 2 s for nearly everything below |
| Read state, measure a part | 0.6 s / 7 s | 0.06 s (`eval` of a saved part) |
| Build one part from nothing | 7 s / 220 s (native builds; worst 1,003 s) | 0.6 to 2.2 s |
| Edit a parameter in a leg part | 18 s / 227 s (3 to 5 min for the Leg document) | 0.1 to 1.4 s on a saved part, early or late in the history |
| Rebuild every part and assembly after a shared-parameter change | not practical in one step | 17 s (parts 6.6 s on 8 workers, assemblies 10 s) |
| Assemble the robot (insert, 24 joints, pose) | minutes | 2.0 s; reopen 0.4 s |
| Static interference, whole robot | 4 s / 17 s | 1.0 s |
| Removal or pose sweep | 11 s / 179 s (40 s to 3 min typical) | 9 s (91-position removal), 0.1 s (roll sweep with gaps), 54 s (55-sample all-pairs motion study) |
| STEP import of the RS02 (2 MB) | n/a | 2.5 s; reopen 1.8 s |
| URDF / MJCF export | not available | 7 s / 20 s |

The speed comes from three things: no GUI process or cloud round trip, parts that are
small independent files (a part has 15 to 60 features, not 2,600), and plain files with
no editable-document limit. A fair caveat: the Fusion parts are sculpted and much
heavier; these parts are not.

## Agreement with the Fusion design

| Item | Fusion (v74 reviews) | This model |
|---|---|---|
| Hip roll axis | Y +-68, Z 0 | same |
| End frame | 13 mm, X 132.45 to 145.45, Y +-97, Z -46 to 49.25, R42.8 windows, gates, pad, foot | same; 111.7 cm3 against 122.8 (no roll-stop lip yet) |
| Hip joint | 2 x M4 with 8 mm sleeves at Y +-15, Z +-25, 1.15 counterbores | same |
| Deck, floor | 3.175 mm; deck 12 x M4, floor 8 x M4 | same, plus holes for receiver, boards and cover |
| Roll bearings | 2 x 6810, 14 mm spacing | same |
| Hip pitch axis X | about 222 (from motor position and images) | 221.9 |
| Thigh / shin / foot | 170 / 148 / R22 | same |
| Knee linkage | 28 mm cranks, 170 rod, 78 deg phase, 6.35 plate, 8.75 fork gap, 18.6 sleeve | same |
| Knee motor and everything outboard of it | back face at y 9 | y 12: moved 3 mm outboard so the printed hub web is 5.2 mm thick instead of 2.2 (robot 6 mm wider) |
| Roll housing barrel | about R40 | R43, for wall around the M3 stator screws |
| Mass used for loads | 17 kg (hand estimate) | 16.7 kg from the model's materials |
| Roll stops, rail feet, lead relief, long cover (v79) | present | not yet (phase 2) |
| Exterior | sculpted shells | flat plates and prisms (phase 2) |

## Design findings worth carrying back, whichever tool is used

- The breakout board (163 x 69) has no location that meets the hand-space rules inside
  the current envelope; core, logic and computer power fit. Under-plug room on the deck
  boards is 16.6 mm against the 20 mm rule unless the cover rises to about Z 99.5.
- Three board standoff studs (logic L3, L4, L7) land on the pack receiver's top plate;
  they need recesses there or flush clinch standoffs.
- The M18 latch buttons cannot be reached by hand with the packs side by side between
  the roll motors, so the receiver uses a detent and the door is the retention.
- The knee stator ring's short screws at 140, 180 and 220 deg would hit the crank fork;
  the ring is held by the four long screws and two short ones (100 and 260 deg).
- The knee-motor reaction passes through four M3 x 40 in printed bosses (estimated 15 to
  30 MPa bending at 17 N m): a keyed ring or larger bosses are needed.
- Stator screw engagement is 3.95 mm (M3 x 30 through the roll housing) against 8 mm
  available; M3 x 35 would be better.
- The cradle pad corner is 0.54 mm from the roll housing barrel.

## Gaps and bugs found in SolidCraft 0.55.0

No issues were filed upstream; these are for the record.

| Area | Finding |
|---|---|
| Motion checks | Mesh-based checks report line-to-line fits (journal in bearing, sleeve in bearing) as collisions of 0.03 to 0.14 mm. Workaround: assemblies without bearings and sleeves (`./assemble.py --lite`). |
| Motion checks | `motion.interference` on all pairs is slow (about 1 s per sample) and fails immediately without `budget_s`; `joint.find_limits` and all-pairs `joint.sweep` run out of their work budget on these meshes. Targeted `occurrences`/`against` sweeps are fast. |
| MJCF export | No mesh tolerance option (a `chord` parameter is accepted and ignored); the default meshes exceed MuJoCo's 200,000-face limit. Workaround: reuse the URDF meshes, which have the same names and frames. |
| MJCF in MuJoCo | Loop constraints on light links stretch by 20 mm with MuJoCo's default softness; the check script stiffens them. Not a SolidCraft fault, but the export gives no hint. |
| `inspect.holes` | Wrong depth and centre (pi x diameter) for holes that are inner loops of an extruded profile, and for some cylinder cuts (reproducer: `scratch/head/repro_holes_profile.json`). |
| `inspect.machinability` | Does not enforce the minimum inside radius when another setup direction can see the corner, and accepted a setup that cannot reach a deep corner. It confirms face visibility, not cutter fit. |
| Sketch | `sketch.slot.overall` rejects expressions for its points; `rectangle.rounded` accepts them (reproducer: `scratch/enclosure/repro_slot_expr.json`). A centre-point arc with the wrong `clockwise` flag silently draws the long way round. |
| Fillets | A fillet picked by coordinates loses its edge when a parameter moves the geometry (`the reference ... no longer exists as it was picked`). Rounded corners drawn in the sketch are robust. |
| Imported STEP | The vendor M18 terminal STEP has edge tolerances just over the kernel's limit; booleans with it fail and interference lists the pair as unchecked. |
| Mirror | Renaming a mirrored body to the removed original's name is refused; `build.py` renames first. |
| CLI | `body_topology` is an MCP tool, not a CLI command, although the built-in guide suggests it. `--timings` needs a script. `snapshot --section` with an origin/normal plane gives a misleading error. |
| Mass | `component.physical_override` mass is accepted but `eval` still reports density mass; custom-density materials were used instead. |
| Not available | No CAM, no FEA, no drawings. Structural margins in this report are hand estimates from the agents. |

Nothing blocked the build. The kernel did not fail on any custom-part feature.

## Recommendation after phase 1

SolidCraft is a strong fit for the agent-driven part of this project: frame plates,
turned parts, brackets, linkage, fits, motion and removal checks, parameter studies and
simulator export all worked, at roughly 10 to 100 times the iteration speed, with
sources that diff in git. It should not replace Fusion yet: it is two months old, its
command schemas change between releases (pin the CLI version; this model is tied to
0.55.0), it has no CAM, FEA or drawings, and its ability to make the sculpted exterior
is untested. A sensible split for now is to do layout, interfaces, mechanism and
check work here and keep Fusion for the sculpted shells and manufacturing output,
then revisit after phase 2 shows what SolidCraft can do with sculpted surfaces.

## Phase 2 chassis D

Chassis D is the default shared body. The rectangular electronics bay sits ahead of two packs over the rear roll housings. Two CNC end frames tie into a folded 5052-H32 spine and pack bridge. The pan, crown and access door incorporate the harness races, combs and split glands. The nominal body has **17 fabricated pieces**, **44 ISO 4762 screws**, four locating dowels and about **1.93 kg** CAD mass. The planning estimate is **$406 with new frames or $190 with reworked frames**, excluding electronics, limbs and wiring. [Body manifest](frames/D.json) · [Cost and load basis](scratch/topD/CHASSIS-D.md)

One CNC 6061-T6 hip carrier serves all four legs. It has windows for both approved RS02 positions on the original bolt pattern and narrow upper CAN exits. The eccentric contour restores section on the journal side and preserves the front pitch-bow clearance. At carrier-local Y = −33.0 mm, the section area is **777.4 mm²** and its torsion constant is **3,843 mm⁴**, compared with 755.1 mm² and 3,085 mm⁴ for stock. At 17 N·m hip peak and the 250 N vertical and 150 N lateral reaction cases, the calculated peak section stress is **31.5 MPa**, down from **39.0 MPa**. This sectional calculation uses elastic bending and free warping on a 0.20 mm target mesh. The journal section is unchanged within mesh precision. [Carrier recipe](parts/chassis_d_carrier.json) · [Section calculation](build/chassis_d_match/carrier-section.json)

Native checks found the jamb and bridge clashes in the private release at identical installed datums. The door jamb now follows the R46.25 inside skin with 0.30 mm radial clearance and 4.1 mm minimum axial pilot land. The rack rear guide clears the raised bridge tongue, and the inside door lip clears the rail finger. The KiCad board outlines matched the chassis datums. The revised PCB solids use the installed XT30PW body geometry and height, the ATO case, the offset circular bulk capacitor and the 6 × 7.2 mm terminal blocks. [Private fixed fits](build/chassis_d_match/private-static-body.json) · [Corrected fixed fits](build/chassis_d_match/body-fit-exact.json) · [PCB sources](build/chassis_d_match/pcb-source-comparison.json) · [Corrected PCB fits](build/chassis_d_match/pcb-fit-exact.json)

| Shared check | Result |
|---|---|
| Standing, standard lite assembly | Zero overlaps across 186 solids. The crown, door and rack native solid Booleans also cleared. The five flagged PCB pairs have disjoint keep-ins. |
| Standard 698-pose sweep | Zero overlaps. The leg-to-body minimum is 1.345 mm at the front inner thigh/roll housing in curb transfer. The overall 1.199 mm minimum is the stock outer thigh/pushrod pair. |
| Harness relative motion, standing, ±62° tucks and 698 working poses | Zero relative-motion rule failures. The installed roll bows fail the later floor and snag limits. Minimum moving-hardware clearance is 2.017 mm at the front-left pitch bow/carrier, and minimum clearance between unprotected moving runs is 2.257 mm at the rear-right power run/pitch bow. The shortest verified bend radii are 11.70 mm power and 13.00 mm CAN. |
| Connector withdrawal | All 20 installed plug strokes clear with the pan installed. Minimum mate clearance is 1.613 mm. The rear-right knee withdrawal clears by 0.911 mm and the minimum across the robot is 0.856 mm at the rear-left knee, against a 0.800 mm limit. The front-left hip radial puller has 1.318 mm clearance and the front-right hip pull-eye hook has 3.759 mm. |

The rear-right knee power bundle passes below the plug withdrawal stroke. Its centre path is 0.704 mm lower along the straight run, with the same anchors and R11.7 minimum power bend. The printed-feature allowance is ±0.30 mm, and the connector body drawing specifies ±0.30 mm across its profile. The withdrawal check uses 0.80 mm by pairing the 0.30 mm print allowance with the larger 0.50 mm axial terminal allowance at the end of the stroke. The rear-right withdrawal improved from 0.199 mm to 0.911 mm. [Connector drawing](https://www.china-amass.com/ueditor/php/upload/image/20241017/1729135722891554.png) · [Rear-knee envelope checks](build/chassis_d_withdrawal/rear-knee-tolerance.json) · [Revised native route](build/chassis_d_withdrawal/RR_knee_power_route.sc)

The full assembly places the purchased motor STEP at the release clockings. The standard lite assembly uses the existing motor envelopes for rigid hardware. The harness check uses the vendor port geometry and the revised machining and print solids. The legacy B integration wrapper remains specific to the superseded body. [Standing check](build/chassis_d_match/static-saddle.json) · [Sweep](build/chassis_d_match/sweep-saddle.json) · [Harness](build/chassis_d_withdrawal/results.json) · [Connector tools](build/chassis_d_match/connector-tools_saddle.json)

The unchanged spine, pan and pack bridge retain their prior analytical checks. Estimated twist is 0.261° at 33.8 N·m. Pan stress is 9.09 MPa at 80 N. At 6 g the bridge, fingers and receiver reach 23.40, 15.42 and 9.07 MPa. Bench work covers actual pack capture, seam slip, mounted thigh load sharing, printed guide and gland wear, connector puller tolerances and the 40 A harness test. Confirm brake tooling and formed hole seating before cutting the quote flats. [Quote files and orientations](releases/quote-chassisD/README.md) · [Studio render](renders/chassisD_studio.png)

### Upper harness clearance

The harness must stay at or above the belly-pan floor at Z −69.06 mm and within the guarded silhouette. Each moving roll anchor sits at 90° at standing and travels from 28° to 152° in the tucks. Angles are measured from the outboard horizontal toward +Z. The roll wrap occupies that upper sector. Fixed motor tails may descend to their ports within the same floor and guard limits.

The envelope check includes the cable jacket and evaluates standing, both 62° tucks and all 698 working poses. A cable outside any of the convex plan, side and end projections protrudes past the actual outline. A cable inside the projections can still be exposed between parts. A fresh 701-pose rerun of the shared harness confirms zero relative-motion rule failures, 0.856 mm minimum withdrawal clearance and maximum knee leads of 398.16 mm front and 497.80 mm rear. Its roll bows fail both the floor and snag limits. [Rerun results](build/chassis_d_upper_half/installed-results.json)

| Corner | Lowest installed cable Z | Below Z −69.06 | Installed fixed / moving roll anchors at standing | Installed moving anchor, tucks −62° / +62° | Largest projected protrusion |
|---|---:|---:|---:|---:|---:|
| Front left | −83.63 mm | 14.57 mm | −104° / −104° | −166° / −42° | 23.39 mm |
| Front right | −83.63 mm | 14.57 mm | −104° / −104° | −166° / −42° | 23.39 mm |
| Rear left | −76.58 mm | 7.52 mm | −43° / −40° | −102° / 22° | 30.35 mm |
| Rear right | −76.58 mm | 7.52 mm | −43° / −40° | −102° / 22° | 30.35 mm |

The compact upper roll trial uses two circumferential tracks and a translating R13.50 mm return. At all four corners, the trial jacket reaches a minimum Z of +0.67 mm, 69.73 mm above the floor. The fixed anchor stays at 90° and the moving anchor reaches 28° and 152° in the tucks. The return itself reaches 4.78°, outside the specified sector. The jacket sits at least 5.70 mm inside the front convex projections and 9.52 mm inside the rear projections. The trial covers the roll spans only. Installed pitch bows and fixed tails require an integrated check once a new roll route fits. [Installed envelope](build/chassis_d_upper/installed-envelope.json) · [Roll angles](build/chassis_d_upper_half/roll-angles.json) · [Compact wrap envelope](build/chassis_d_upper_half/roll-profile.json)

The compact wrap intersects the carrier at standing and in the −62° tuck. It also intersects the inner thigh and knee motor in the +62° tuck. The sweep records 12 distinct moving-hardware failures and a minimum gap of 0 mm. A direct front bow from the bay edge to the outside of the roll retainer clears standing but intersects the end frame, head cradle and inner thigh in tuck. At the rear the standing pack floor is only 8.39 mm above the barrel crest. A 7.22 mm round roll bundle with 2 mm clearance to both surfaces requires 11.22 mm there. The fold starts beyond the pack edge to avoid that restriction. [Compact wrap at standing and tucks](scratch/topD/port_harness/upper_half_roll_fold_nominal.json) · [Compact wrap sweep](scratch/topD/port_harness/upper_half_roll_fold_0_698.json) · [Direct front bow](scratch/topD/port_harness/upper_half_front_retainer_bow_nominal.json)

The four opposing upper knee receptacles each give 1.83 mm of standing withdrawal clearance against the bare hardware meshes. With a pitch bow routed to these receptacles, the compact roll fold still requires front knee leads of at least 434 mm against the D86 limit of 400 mm. With the direct front bow, the lower bounds drop to 392.03 and 392.14 mm before routing the transfers around obstacles. The trial pitch bow hits the common carrier and blocks the two upper rear hip withdrawals. The installed harness remains the shared routing. [Upper knee receptacle check](build/chassis_d_upper_half/upper-knee-access.log) · [Knee lead calculation](build/chassis_d_upper_half/upper_pitch.py) · [Pitch clearance trial](scratch/topD/port_harness/upper_half_upper_pitch_nominal.json) · [Compact fold comparison](build/chassis_d_upper_half/chassisD_harness.png)

### Carrier-mounted upper harness and plug access

This earlier study used the former 400 mm front lead limit. The follow-up 13 section below gives the current 550 mm limit and candidate results.

**Harness release remains open.** On the upper-route candidate, all jackets clear the body floor and all 20 motor plugs clear the axial withdrawal gauge. The pitch bows still protrude beyond the guarded outline. The front knee leads exceed 400 mm, several runs intersect hardware, and the service checks leave plugs without a verified hand or tool path. The production assembly retains the lower route documented above.

The front roll crossings wrap around the barrels from separate body exits to a top-dead-centre carrier clip. Each rear crossing uses two R13.35 quarter turns beyond the roll retainer. The return follows the carrier through roll travel, independently of the thigh. Its endpoint agrees with the carrier transform within 0.001 mm throughout the sweep. The modeled clip centres sit 7.70 mm above the nearest front carrier surface and 13.16 mm above the rear surface. Production clip retention remains open.

The candidate bay shell and lid have aligned, straight puller openings for the front-right roll CAN plug. The openings measure 18.96 × 6.66 mm with R1.5 corners. The operator can introduce the puller from above with the two printed parts installed. This opens the front roll socket where the original bay blocked the shaft in both poses. The service-channel solids remain study parts. [Bay shell](build/chassis_d_service_route/roll_service_bay_shell.sc) · [Bay lid](build/chassis_d_service_route/roll_service_bay_lid.sc) · [Before and after](build/chassis_d_service_route/bay-channel-check.json)

The hip power pair and incoming CAN now enter the upper hip receptacle. A single CAN pair leaves the lower receptacle for the knee. At the front, the hip and knee power leads exit through the upper surfaces of backshells centred on the breakout headers. The two front knee exits sit 3.95 mm forward of the housing centre. The 4.68 mm bundle leaves 1.71 mm of cap wall and clears the lower return of the front-left logic cable. The pitch bundle wraps around the outside of the stock thigh cup and ends at the upper knee receptacle. An earlier planar pitch return occupied 946.42 mm³ of the stock front-left thigh and 692.92 mm³ of its carrier in standing. [Native solid intersections](build/chassis_d_service_route/native-pitch-intersection.json) · [Pitch routing](build/chassis_d_service_route/shell_pitch.py) · [Hip routing and breakout caps](build/chassis_d_service_route/upper_hip_power.py)

Floor heights include the jacket radius. The fixed power-distribution link bottoms at Z +3.60 mm. Roll angles are centreline angles measured from the outboard horizontal toward +Z. The final column measures the jacket beyond the whole robot’s convex projections in plan, side and end view. A positive value proves exposure. The local corner projection reaches 9.95 mm at the rear. [701-pose envelope](build/chassis_d_service_route/window-transfer-envelope.json) · [Harness cutaway](renders/chassisD_harness.png)

| Corner | Lowest Z (mm) | Above floor Z −69.06 (mm) | Body clip | Carrier clip at −62° / standing / +62° | Protrusion (mm) |
| --- | --- | --- | --- | --- | --- |
| FL | -64.04 | 5.02 | 97.9° | 28° / 90° / 152° | 6.05 |
| FR | -64.04 | 5.02 | 82.1° | 28° / 90° / 152° | 6.05 |
| RL | -56.30 | 12.76 | 90.0° | 28° / 90° / 152° | 9.79 |
| RR | -57.65 | 11.41 | 90.0° | 28° / 90° / 152° | 9.79 |

The roll bows remain between 28° and 152° across all 701 configurations. The minimum roll jacket height is Z +22.31 mm at the front and +24.87 mm at the rear. Each pitch bight transfers cable between two concentric tracks as the thigh rotates. The shortest power and CAN bends meet their 11.70 and 13.00 mm limits.

| Corner | Roll lead (mm) | Hip lead (mm) | Knee lead (mm) | D86 knee limit (mm) |
| --- | --- | --- | --- | --- |
| FL | 147.25 | 309.82 | 417.81 | 400 |
| FR | 152.33 | 314.24 | 421.80 | 400 |
| RL | 162.15 | 359.19 | 416.35 | 550 |
| RR | 162.29 | 358.49 | 416.08 | 550 |

The table uses the longer conductor of each power pair and includes the 26.70 mm terminal allowance. The roll and hip limit is 400 mm on every leg. The front knee leads exceed D86 by 17.81 and 21.80 mm. The compact pitch route placed the bight inside the stock thigh. Both routes use the same motor mounting pattern. With the current anchors, bows and terminal bends, even the shortest transfers allowed by the end tangents would require at least 407.58 and 411.36 mm. [Front knee length bounds](build/chassis_d_service_route/knee-cut-bound.json)

Counts are unique failing pairs per check. Standing uses 0° roll, 30° hip pitch and −60° knee. Both tucks use 80° hip pitch and −150° knee. The working sweep contains 698 clamped poses. The worst pair is taken across the applicable checks. [Standing and tucks](scratch/topD/port_harness/outside_cup_service_nominal.json) · [Sweep 0–348](scratch/topD/port_harness/outside_cup_service_0_349.json) · [Sweep 349–697](scratch/topD/port_harness/outside_cup_service_349_698.json)

| Clearance rule | Standing | −62° | +62° | Sweep | Minimum | Worst pair |
| --- | --- | --- | --- | --- | --- | --- |
| Fixed run to fixed hardware | 41 | 41 | 41 | 41 | Overlap | FLComb2 → UpperComb / CrownWithTail |
| Run to relatively moving hardware | 26 | 26 | 43 | 51 | Overlap | FLPitchFixed → PitchMoving / Carrier |
| Shared anchor, outside the clip | 15 | 15 | 15 | 15 | Overlap | FLComb2 → UpperComb / FLComb2 → RollFanout |
| Other runs moving together | 3 | 3 | 3 | 3 | Overlap | FLKneeOutlet → UpperComb / RRLogicHeader → UpperRoll |
| Runs moving relative to each other | 20 | 22 | 20 | 40 | Overlap | FLHipFanout → HipCAN / FLPitchFixed → PitchMoving |
| Seated motor plugs | 0 | — | — | — | 1.630 mm | MateRLHip1 / Carrier (3) |
| Motor withdrawal | 0 | — | — | — | 1.630 mm | MateRLHip1 / Carrier (3) |

The front roll bows intersect the end frame. The front pitch bows approach the camera modules in tuck. The rear face loops intersect the hip motors in the inward tuck and the knee motors and inner thighs in the outward tuck. These purchased-motor intersections survive removal of a carrier clip or skin. Each fixed return was checked against the independently pitching thigh.

#### Plug service

The inventory covers eight occupied roll sockets, eight hip sockets and four knee sockets, plus twelve power outlets on the two breakout boards and four CAN origins on the logic card. The service pose has 0° roll, 60° hip pitch and −110° knee at all four corners. Support the chassis clear of the bench for access from underneath. The standing check includes the foot contact plane. The folded check assumes an open support fixture. Each approach starts outside the robot. The model checks a two-finger grip of at least 20 mm across the housing and 25 mm reach, a 60 × 24 × 75 mm palm, and a straight puller with two 1.5 mm jaws and a 110 mm shaft. Alternative fork tips and the front-right eye hook were also checked. [Service cutaway](renders/chassisD_plug_access.png) · [Standing approaches](build/chassis_d_service_route/window-access-Stand0.json) · [Folded approaches](build/chassis_d_service_route/window-access-Service.json)

The PCB header drawing specifies 1.2–3.5 kgf (12–34 N) insertion and extraction. Tool retention and deflection at that load remain bench checks. The XT30 gauge translates 12.70 mm along the socket axis, the full drawing length including solder terminals. The drawing gives an 18.00 ± 0.50 mm mated stack. The 12.70 mm gauge conservatively covers contact disengagement. The required free margin is 0.80 mm. For the logic plugs, the model allows 6 mm of withdrawal, the 5.00 × 4.15 mm housing, the 7.30 mm mated board height, and fingertip pressure on the positive latch. The board file specifies three-position GH connectors. D74 names two-position XH connectors. The populated card needs identification before building the harness. [Female XT30 drawing](build/chassis_d_withdrawal/connector-spec.pdf) · [PCB header drawing](https://atta.szlcsc.com/upload/public/pdf/source/20240112/A815AE62CB016131F8636555ECBDABF7.pdf) · [GH assembly drawing](https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf)

**A geometry** means a hand or tool and the full housing stroke clear with all covers in place, and the cable is at least as long as the withdrawn end-to-end distance. **B geometry** meets the same checks with one cover removed. The remaining elastic cable motion and grip force still require verification. **Open** means the tests have yet to establish an A or B sequence. A C rating would require evidence that more than one cover must come off. The one-cover checks used the belly pan, side service door or crown, each with four M3 screws, and the bay lid with two M3 screws. Directions below give the side an operator reaches from in body coordinates.

| Plug | Class | Standing approach | Folded approach | Access limit or service condition |
| --- | --- | --- | --- | --- |
| FL roll 1 · power/CAN | A geometry | Tool left | Tool below | Housing grip clears. Cable deformation remains open. |
| FL roll 2 · CAN | A geometry | Tool left | Tool left | Housing grip clears. Cable deformation remains open. |
| FL hip 1 · CAN | A geometry | Blocked below | Tool below | Use the folded pose to clear the support plane or adjacent leg. |
| FL hip 2 · power/CAN | A geometry | Tool front | Tool front | Housing grip clears. Cable deformation remains open. |
| FL knee 1 · power/CAN | Open | Hand above | Hand above/front | Closed clip leaves the tail 3.70 mm short. |
| FR roll 1 · CAN | A geometry | Tool above | Tool above | Puller passes through the new bay shell and lid openings. |
| FR roll 2 · power/CAN | Open | Blocked below | Blocked below | Its own lower CAN takeoff obstructs the jaws. |
| FR hip 1 · CAN | A geometry | Blocked below | Tool below | Use the folded pose to clear the support plane or adjacent leg. |
| FR hip 2 · power/CAN | Open | Blocked front | Blocked front | The carrier obstructs the forward jaw approach. |
| FR knee 1 · power/CAN | Open | Hand above | Hand above/front | Closed clip leaves the tail 3.61 mm short. |
| RL roll 1 · power/CAN | A geometry | Tool left/below | Tool left/below | Housing grip clears. Cable deformation remains open. |
| RL roll 2 · CAN | Open | Blocked below/right | Blocked below/right | The folded brake hat and closure enclose the inboard approach. |
| RL hip 1 · CAN | A geometry | Tool front (pan off) | Tool below | Use the folded pose to clear the support plane or adjacent leg. |
| RL hip 2 · power/CAN | A geometry | Tool above | Tool above | Housing grip clears. Cable deformation remains open. |
| RL knee 1 · power/CAN | Open | Hand above | Tool left | Closed clip leaves the tail 3.61 mm short. |
| RR roll 1 · power/CAN | A geometry | Tool right/below | Tool right/below | Housing grip clears. Cable deformation remains open. |
| RR roll 2 · CAN | Open | Blocked below/left | Blocked below/left | The folded brake hat and closure enclose the inboard approach. |
| RR hip 1 · CAN | Open | Blocked below | Tool below | The closed lower CAN tail is 0.60 mm short. |
| RR hip 2 · power/CAN | A geometry | Tool above | Tool above | Housing grip clears. Cable deformation remains open. |
| RR knee 1 · power/CAN | Open | Hand above | Tool right | Closed clip leaves the tail 3.70 mm short. |
| FL breakout roll power | Open | Blocked left | Blocked left | PCB edge, 0.35 mm nominal. The clipped lead is 1.72 mm short. |
| FL breakout hip power | Open | Blocked left | Blocked left | PCB edge, 0.35 mm nominal. |
| FL breakout knee power | Open | Blocked left | Blocked left | PCB edge, 0.35 mm nominal. |
| FR breakout roll power | Open | Blocked right | Blocked right | PCB edge, 0.35 mm nominal. The clipped lead is 1.72 mm short. |
| FR breakout hip power | Open | Blocked right | Blocked right | PCB edge, 0.35 mm nominal. |
| FR breakout knee power | Open | Blocked right | Blocked right | PCB edge, 0.35 mm nominal. |
| RL breakout roll power | Open | Blocked left | Blocked left | PCB edge, 0.35 mm nominal. Plus the side skin and pan. |
| RL breakout hip power | Open | Blocked below | Blocked below | PCB edge, 0.35 mm nominal. |
| RL breakout knee power | Open | Blocked below | Blocked below | PCB edge, 0.35 mm nominal. |
| RR breakout roll power | Open | Blocked right | Blocked right | PCB edge, 0.35 mm nominal. Plus the side skin and pan. |
| RR breakout hip power | Open | Blocked below | Blocked below | PCB edge, 0.35 mm nominal. |
| RR breakout knee power | Open | Blocked below | Blocked below | PCB edge, 0.35 mm nominal. |
| Logic CAN 1 · FL | A geometry | Tool left | Tool left | The puller reaches through the side-door opening with the card seated. |
| Logic CAN 2 · FR | Open | Blocked left | Blocked left | The first housing and its wire obstruct individual access. |
| Logic CAN 3 · RL | Open | Blocked right | Blocked right | An adjacent housing and wire obstruct each side. |
| Logic CAN 4 · RR | B geometry | Tool right (crown off) | Tool right (crown off) | From the right, remove the crown (four M3). From the left, park plugs 1–3. |

Sixteen motor housings have a clear grip and stroke in at least one pose. The four knee tails are 3.61–3.70 mm short with the last clip closed. The lower rear-right hip CAN tail is 0.60 mm short. Eleven motor plugs meet both the no-cover approach check and the necessary cable-length check. An opened outer guide can feed the required length from the pitch bow at constant cable length in front standing and rear folded poses. The check sampled 27 positions along the stroke and found contact with the adjacent hip fanout. [Clipped tail lengths](build/chassis_d_service_route/window-terminal-reach.json) · [Released guide and pitch bow](build/chassis_d_service_route/knee-sliding-service.json)

All twelve breakout sockets sit 0.50 mm inside the board edge. With a 5.20 mm board header and a centred 4.50 ± 0.30 mm mating housing, the rectangular withdrawal gauge clears the PCB face by only 0.35 mm. It misses the stated stack by 0.45 mm even with the enclosure open. The earlier backshell datum was 4.40 mm below the header centreline. Verify the seated female profile over the PCB lip and the populated pin centre height. Changing an enclosure window cannot increase this board-to-plug gap. [As-built PCB outline and footprints](build/chassis_d_match/pcb-source-comparison.json)

The side door has a straight 11.51 × 11.66 mm opening for the logic-card latch tool. It leaves 3.60 mm to the nearest M3 clearance hole. With the card seated, the tool reaches CAN 1 through the closed door. CAN 4 can be reached independently from the opposite side by removing the four-screw crown. The internal plugs lie behind their neighbors. With the door in place, the tool can reach all four in order from 1 to 4 if each released plug and its first cable bend are parked clear. Reconnect in reverse order. The sequence retains the rest of every lead in its installed position. The parking motion remains unverified. During the 6 mm plug stroke, the front CAN leads pay out by moving the lower bend 3 mm. At all 13 positions in each pose, both leads preserved length and bend radius and cleared the solids and latch jaws. [Front CAN cable through the stroke](build/chassis_d_service_route/logic-wire-stroke.json) · [Side-door solid](build/chassis_d_service_route/logic_service_door.sc) · [Both poses and both orders](build/chassis_d_service_route/seated-logic-access.json)

With the door removed, the first logic latch also admits fingers after a 72.96 mm card slide. The connected front-right lead has only 0.84 mm above straight-line reach at that station. A sliding card still needs confirmed CAN payout and clearance for the other card tethers. Bench checks include latch force, a pull on the housing through the full stroke, and access to the terminal clips. [Staged card slide](build/chassis_d_service_route/logic-service-sequence.json)

The candidate checker loads the shared solids and substitutes the three service-window study parts. From the SolidCraft directory, use the project Python with `CABLE_DESIGN=window`, `TINFOX_STOCK_KNEE_PORTS=1`, a private assembly tag and the 24,000,000 KiB virtual-memory limit. Run the checker once for standing and tucks and once for each sweep slice, `--range 0 349` and `--range 349 698`. The separate service check uses `--upper-transfer`. [Harness checker](build/chassis_d_service_route/service_candidate.py) · [Service checker](build/chassis_d_service_route/access_action.py)

### Upper harness and connector service, follow-up 13

The upper route remains a private candidate. The moving roll anchors lie at 90° standing, 28° at −62° tuck and 152° at +62° tuck. The pitch jackets fit inside the three guarded projections. The complete harness still protrudes, and some moving runs intersect hardware. Promotion and shared-assembly qualification remain pending.

The rear feed turns one bend radius before the end of its pack. Both feed jackets now clear the pack. The printed crown and service door have edge-open cable slots. The printed belly pan has two 9.78 mm tool slots, 16.09 and 16.46 mm long. The formed hat and closure retain the section used for the 0.261° spine result at 33.8 N·m. [Pan dimensions](build/chassis_d_upper_release/service-pan-dimensions.json)

A 3.2 mm flange on each thigh guards the pitch bow. Two service openings in the common flange profile follow the swept knee cable. The stock thigh section is intact. An independent check of the full flange envelope found zero intersections or gaps below 2 mm to other body and leg solids across 701 configurations. [Guard against installed solids](build/chassis_d_upper_release/guard-hardware.json)

#### Cable height, guard coverage and cut lengths

All dimensions are in millimeters. Negative projection means the jacket stays inside all three whole-robot projections. Positive means it crosses an outline. The projection test can detect protrusion but cannot prove a branch cannot enter a recess. Each power entry is the longer conductor from its own outlet and includes the modeled 26.70 mm terminal allowance. D86 allows 550 mm for every motor.

| Corner | Lowest jacket Z | Above floor | Roll angles (°) | Pitch projection | Whole-harness projection | Roll lead | Hip lead | Knee lead |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FL | -64.81 | 4.25 | 28–152 | -3.82 | +1.56 | 147.25 | 401.42 | 527.74 |
| FR | -64.81 | 4.25 | 28–152 | -3.82 | +2.92 | 152.33 | 417.73 | 543.29 |
| RL | -56.30 | 12.76 | 28–152 | -4.06 | +11.14 | 159.21 | 426.16 | 547.68 |
| RR | -57.89 | 11.17 | 28–152 | -4.07 | +11.14 | 159.34 | 425.52 | 546.87 |

The moving ends follow their carrier and thigh datums within 0.001 mm. Every modeled section meets its bend limit. The knee power pair arrives at each upper hip distributor pointing inboard and leaves pointing outboard. That 180° change at the clip has no finite-radius centerline. The cut lengths above therefore describe the modeled sections only. A separate pitch guide removed the reversal but put the longest rear knee lead at 558.52 mm and obstructed two front knee withdrawals. [Floor, angles and silhouettes](build/chassis_d_upper_release/outline.json) · [Separate-guide comparison](scratch/topD/port_harness/upper13_outboard_nominal.json)

#### Clearance across standing, tucks and working poses

Counts are unique failing pairs within each column. The union counts each pair once across all 701 configurations. Minima are jacket or housing surface gaps in millimeters. The checker clips penetrations at zero, shown as overlap. Only the shared portion inside a clip is excluded. [Standing and tucks](scratch/topD/port_harness/upper13_signed_nominal.json) · [Sweep 0–348](scratch/topD/port_harness/upper13_signed_0_349.json) · [Sweep 349–697](scratch/topD/port_harness/upper13_signed_349_698.json)

| Pair class | Limit | Stand | −62° | +62° | 698 sweep | Union | Minimum | Worst pair (pose) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Run and co-moving hardware | 0 | 0 | 0 | 0 | 0 | 0 | 0.291 | FLComb2ToRollFixed / VendorMotorFLRoll (Stand0) |
| Run and moving hardware | 2 | 0 | 4 | 13 | 40 | 45 | Overlap | FLHipFanoutToPitchMoving / RollRetainer (474) |
| Co-moving runs outside their common clip | 0 | 0 | 0 | 0 | 0 | 0 | 1.008 | FLComb2ToRollFixed / FLComb2ToRollFanout (Stand0) |
| Other co-moving runs | 0 | 0 | 0 | 0 | 0 | 0 | 0.833 | FLComb2ToRollFixed / FLRollFanoutToRollCAN (Stand0) |
| Runs moving relative to each other | 2 | 0 | 2 | 3 | 4 | 7 | Overlap | FLRollMovingToHipFanout / FLHipFanoutToPitchMoving (475) |
| Seated motor plugs | 0 | 0 | — | — | — | 0 | 1.630 | MateRLHip1 / Carrier (3) (Stand0) |
| Motor plug withdrawal | 0.80 | 0 | — | — | — | 0 | 1.532 | MateRLHip2 / RLLowerHipToHipFanout (Stand0) |

The left front riser now leaves the comb outboard of the fixed roll branch. The right rises beside the PCB until it clears the fixed power link. The crown and door open toward the free edge at these tracks. In the tucks the front pitch bows approach the sensor fascia, the front roll bows approach the head cradle and the two rear roll reserves meet. At peak pitch, the knee clip and the roll bearing or retainer compete for the same volume.

At the seated knee exit itself the jacket reaches the carrier and roll retainer at all four corners. The rear-left jacket extends 1.13 mm into the retainer envelope. Moving the clip alone cannot clear this point. A second model with a side exit at the supplier’s 12.70 mm housing depth and a separate knee guide clears the 180° junction, but its thigh and purchased knee motor occupy that lane. Its longest modeled lead is 588.29 mm. [Seated exit witnesses](build/chassis_d_upper_release/seated-knee-exit-sweep.json) · [Shorter exit and separate branch](scratch/topD/port_harness/upper13_flush_split_nominal.json)

#### Service access at the 36 occupied plugs

Standing uses 0° roll, 30° hip pitch and −60° knee, with the feet on a support plane. The folded service pose uses 0°, 60° and −110° on an open fixture. The XT30 housing travels 12.70 mm and the logic plug 6 mm. The finger model reserves a 20 mm pinch and 25 mm grip depth. The hand envelope measures 60 × 24 × 75 mm. Tool passes include the jaws or shoulder, shaft and hand through their approach and draw.

Class A and B here describe access geometry in at least one pose. A uses all covers installed. B removes one cover. Of 36 plugs, 24 have A geometry, 0 have B geometry and 12 remain open. The four knee and four logic leads have constant-length cable models through withdrawal. Other entries require enough cable to reach the withdrawn housing and still need the elastic draw and retention force verified. The below-body approaches require a fixture with access from underneath.

| Plug | Access class | Standing | Folded service | Limiting feature or service action |
| --- | --- | --- | --- | --- |
| FL roll 1 (power/CAN) | A | Jaws, left | Jaws, below | Clear from the indicated side. |
| FL roll 2 (CAN) | A | Jaws, left | Jaws, left | Clear from the indicated side. |
| FL hip 1 (CAN) | A | Blocked below | Shoulder tool, below | The lower CAN takeoff crosses the ordinary jaw path. |
| FL hip 2 (power/CAN) | A | Jaws, front | Jaws, front | Clear from the indicated side. |
| FL knee 1 (power/CAN) | A | Fingers, above | Fingers, above/front | Closed clip. The reserve pays out through the full stroke. |
| FR roll 1 (CAN) | A | Jaws, above | Jaws, above | Clear from the indicated side. |
| FR roll 2 (power/CAN) | A | Blocked below | Shoulder tool, below | The CAN lead crosses ordinary jaws. A straight M2 draw screw engages the split cap from below. |
| FR hip 1 (CAN) | A | Blocked below | Jaws, below | Clear from the indicated side. |
| FR hip 2 (power/CAN) | A | Shoulder tool, front | Shoulder tool, front | The carrier blocks parallel jaws. The shoulder is on the opposite face from the leads. |
| FR knee 1 (power/CAN) | A | Fingers, above | Fingers, above/front | Closed clip. The reserve pays out through the full stroke. |
| RL roll 1 (power/CAN) | A | Jaws, left/below | Jaws, left/below | Clear from the indicated side. |
| RL roll 2 (CAN) | A | Blocked below/right | Shoulder tool, below/left | The hat and closure block an axial grip. The offset tool enters through the pan slot. |
| RL hip 1 (CAN) | A | Jaws, front (pan off) | Jaws, below | Clear from the indicated side. |
| RL hip 2 (power/CAN) | A | Jaws, above | Jaws, above | Clear from the indicated side. |
| RL knee 1 (power/CAN) | A | Fingers, above | Blocked rear/above | Closed clip. The reserve pays out through the full stroke. The folded puller touches the wire. |
| RR roll 1 (power/CAN) | A | Jaws, right/below | Jaws, right/below | Clear from the indicated side. |
| RR roll 2 (CAN) | A | Blocked below/left | Shoulder tool, below/right | The hat and closure block an axial grip. The offset tool enters through the pan slot. |
| RR hip 1 (CAN) | A | Blocked front | Shoulder tool, below | The lower CAN takeoff crosses the ordinary jaw path. |
| RR hip 2 (power/CAN) | A | Jaws, above | Jaws, above | Clear from the indicated side. |
| RR knee 1 (power/CAN) | A | Fingers, above | Blocked rear/above | Closed clip. The reserve pays out through the full stroke. The folded puller touches the wire. |
| FL breakout roll | Open | Blocked left | Blocked left | 0.35 mm to PCB. Closed clip is 1.72 mm short. Side skin also obstructs the grip. |
| FL breakout hip | Open | Blocked left | Blocked left | 0.35 mm to PCB. Closed clip is 8.60 mm short. |
| FL breakout knee | Open | Blocked left | Blocked left | 0.35 mm to PCB. Closed clip is 6.14 mm short. |
| FR breakout roll | Open | Blocked right | Blocked right | 0.35 mm to PCB. Closed clip is 1.72 mm short. Side skin also obstructs the grip. |
| FR breakout hip | Open | Blocked right | Blocked right | 0.35 mm to PCB. Closed clip is 8.60 mm short. |
| FR breakout knee | Open | Blocked right | Blocked right | 0.35 mm to PCB. Closed clip is 6.08 mm short. |
| RL breakout roll | Open | Blocked left | Blocked left | 0.35 mm to PCB. Side skin also obstructs the grip. |
| RL breakout hip | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| RL breakout knee | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| RR breakout roll | Open | Blocked right | Blocked right | 0.35 mm to PCB. Side skin also obstructs the grip. |
| RR breakout hip | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| RR breakout knee | Open | Blocked below | Blocked below | 0.35 mm to PCB. |
| Logic CAN 1 (FL) | A | Latch tool, left | Latch tool, left | Straight jaws clear the side-door opening. |
| Logic CAN 2 (FR) | A | Latch tool, left/rear | Latch tool, left/rear | Oblique jaws pass behind CAN 1 through the side-door slot. |
| Logic CAN 3 (RL) | A | Latch tool, right/rear | Latch tool, right/rear | Oblique jaws pass behind CAN 4. The return rises within the board slot. |
| Logic CAN 4 (RR) | A | Latch tool, right | Latch tool, right | Straight jaws pass through the crown. The cable fold shortens between the bay wall and the adjacent lead. |

Each closed knee clip retains a constant-length U during the 12.70 mm draw. All four reserves have at least 13.55 mm bend radius at the 27 measured stations in each pose. The dedicated rear puller approaches the shoulder with a 3 mm pilot and an 8 mm shaft, clear of the folded torsion box. [Standing grips and cable motion](build/chassis_d_upper_release/access-Stand0.json) · [Folded grips and cable motion](build/chassis_d_upper_release/access-Service.json) · [Cable reach](build/chassis_d_upper_release/terminal-reach.json)

Logic CAN 2 enters through a 15.13 × 10.66 mm door slot. The crown openings are 13.65 × 10.66 mm for CAN 3 and 9.81 × 11.66 mm for CAN 4. The straight and angled tools pass with open jaws, press the latch, then lift the plug 6 mm with all neighbors seated. Each measured half-millimeter station preserves the cut length and at least a 13.00 mm bend radius. [Eight logic strokes](build/chassis_d_upper_release/oblique-latches.json) · [Tool windows](build/chassis_d_upper_release/logic-window-dimensions.json)

The model of each captive backshell sweeps its full stroke. The minimum is 1.017 mm from the front-right roll socket to its CAN branch. Allowing 0.09 mm for the mesh leaves 0.927 mm against the 0.80 mm requirement.

The front-right roll draw screw engages a 4 mm across-flats, 1.6 mm thick M2 nut. Its split pocket holds a 1.2 mm retaining wall between the nut and the pulling tool. Verify insulation from the solder cups and retention under the measured extraction load on the bench. [Nut dimensions](https://www.hardwarespecialty.com/Product/900882)

The installed backshell shoulders clear their cables and surrounding hardware in the supplemental 701-pose sweep. [Installed shoulder sweep](build/chassis_d_upper_release/backshell-sweep.json)

The common board has six outlets and is fitted twice. Its edge extends 0.50 mm past each header. The supplier’s female nose mesh extends 2.25 mm below the pin axis at the mating face. The corresponding right-angle header places that axis 2.60 mm above the board. During withdrawal the nose crosses the lip at 0.35 mm nominal, 0.45 mm short of the 0.80 mm stack. A change to the board edge or to the mating interface is required to certify the specified clearance. [Measured geometry and PCB revision](build/chassis_d_upper_release/board-withdrawal.json) · [Female supplier model](https://easyeda.com/component/cdbdb6555a78431a86829ba2b1155e1c) · [Female drawing](build/chassis_d_withdrawal/connector-spec.pdf)

Bench work remains for keeper retention, shoulder pull load, latch force with all neighbors installed, actual cable stiffness at the pitch fold, and a snag probe around the clips. The revised crown, service door, pan and each guarded thigh have one connected manufactured solid. The crown’s critical 60 mm strip has section modulus 27.51 mm³ and stress 21.81 MPa under the 40 N handling load against a 27 MPa through-layer allowable. The new clip roots still need a load check. [Crown section check](build/chassis_d_upper_release/crown-section-check.json) · [Harness cutaway](renders/chassisD_harness.png) · [Plug service cutaway](renders/chassisD_plug_access.png)
