# Tinfox in SolidCraft: evaluation report

Date: 2026-12-04. Tool: SolidCraft CLI 0.55.0 (official Linux x86_64 release, checksum
verified; source at `~/git/solidcraft`, tag v0.55.0, commit 021f715). Host: 24 cores,
122 GB RAM. All work was headless through command scripts; no GUI was used.
Fusion was not touched; the Fusion model remains the source of truth for Tinfox.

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
| Harness, standing, ±62° tucks and 698 working poses | Zero rule failures. Minimum moving-hardware clearance is 2.017 mm at the front-left pitch bow/carrier, and minimum clearance between unprotected moving runs is 2.257 mm at the rear-right power run/pitch bow. The shortest verified bend radii are 11.70 mm power and 13.00 mm CAN. |
| Connector withdrawal | All 20 installed plug strokes clear with the pan installed. Minimum mate clearance is 1.613 mm. The rear-right knee withdrawal clears by 0.911 mm and the minimum across the robot is 0.856 mm at the rear-left knee, against a 0.800 mm limit. The front-left hip radial puller has 1.318 mm clearance and the front-right hip pull-eye hook has 3.759 mm. |

The rear-right knee power bundle passes below the plug withdrawal stroke. Its centre path is 0.704 mm lower along the straight run, with the same anchors and R11.7 minimum power bend. The printed-feature allowance is ±0.30 mm, and the connector body drawing specifies ±0.30 mm across its profile. The withdrawal check uses 0.80 mm by pairing the 0.30 mm print allowance with the larger 0.50 mm axial terminal allowance at the end of the stroke. The rear-right withdrawal improved from 0.199 mm to 0.911 mm. [Connector drawing](https://www.china-amass.com/ueditor/php/upload/image/20241017/1729135722891554.png) · [Rear-knee envelope checks](build/chassis_d_withdrawal/rear-knee-tolerance.json) · [Revised native route](build/chassis_d_withdrawal/RR_knee_power_route.sc)

The full assembly places the purchased motor STEP at the release clockings. The standard lite assembly uses the existing motor envelopes for rigid hardware. The harness check uses the vendor port geometry and the revised machining and print solids. The legacy B integration wrapper remains specific to the superseded body. [Standing check](build/chassis_d_match/static-saddle.json) · [Sweep](build/chassis_d_match/sweep-saddle.json) · [Harness](build/chassis_d_withdrawal/results.json) · [Connector tools](build/chassis_d_match/connector-tools_saddle.json)

The unchanged spine, pan and pack bridge retain their prior analytical checks. Estimated twist is 0.261° at 33.8 N·m. Pan stress is 9.09 MPa at 80 N. At 6 g the bridge, fingers and receiver reach 23.40, 15.42 and 9.07 MPa. Bench work covers actual pack capture, seam slip, mounted thigh load sharing, printed guide and gland wear, connector puller tolerances and the 40 A harness test. Confirm brake tooling and formed hole seating before cutting the quote flats. [Quote files and orientations](releases/quote-chassisD/README.md) · [Studio render](renders/chassisD_studio.png)
