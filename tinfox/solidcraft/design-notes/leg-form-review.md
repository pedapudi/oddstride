# Designing Elegant Mechanical Parts in Parametric CAD

This report diagnoses why the SolidCraft leg reads as bolted-together primitives, defines a precision-instrument design method, gives a SolidCraft thigh recipe, and sets review and briefing rules.

## 1. Diagnosis: One Designed Object vs. Assembled Primitives

Comparing the rejected SolidCraft leg (`leg_compare_side.png`, `leg_compare_studio.png`, `current_leg.png`, `foot_stance.png`) with the Fusion reference (`fusion10_side.png`, `fusion11_front_three.png`) and the studio target (`studio-reference.png`, `12-studio-view.png`, `14-limb-profile.png`) exposes six geometric defects.

- **Silhouette flow.** The Fusion thigh and studio target follow one tangent-continuous contour in the sagittal (XZ) plane. The hip arc (`R = 44 mm`) sweeps smoothly along the front edge and concave waist into the knee arc (`R = 21.5 mm`). In `thigh_outer.json`, the SolidCraft thigh joins three solids: a revolved hub (`Hub`), a 17-section loft (`Limb`, `Sec0`–`Sec16`), and a revolved knee ring (`KneeHub`). The loft bulges past the hip radius (`x = -45.6 mm` at `Sec4`) and pinches at the waist, colliding into both drums at hard G0 creases.
- **Section shape.** The Fusion thigh pairs a planar outboard face with a constant-width perimeter round; the studio target uses a taut, lightly crowned fairing with crisp shoulder highlights. In contrast, `thigh_outer.json` lofts 24-point periodic splines that bow continuously from parting rail to crown, creating pillowy shading next to flat-rimmed cylindrical drums.
- **Edge treatment.** The Fusion model runs one unbroken perimeter fillet around hip, limb, and knee, creating one continuous highlight. `thigh_outer.json` contains zero `solid.fillet` commands; edges are either baked into revolve sketches or left as sharp 0 mm boolean seams.
- **Transitions.** In the studio target, the thigh fairing grows tangentially out of the hip drum and narrows into a dark knee boss matching the shin top (`R = 21 mm`). In SolidCraft, `Hub` protrudes 3 mm outboard of `Limb` (`cheek_out_y1 + 3 mm`), and `KneeHub` protrudes 5 mm (`cheek_out_y1 + 5 mm`) with an oversized Ø20 mm bore (`KneeHeadRecess`), reading as a glued-on puck and a pipe end. At the ground, `foot.json` lofts onto 30°-tilted planes trimmed by an R60 sphere and R6 rim fillet; in `foot_stance.png`, slight pitch changes drop contact onto the rear corner rather than rolling tangentially on a compact domed sole.
- **Proportion.** The studio leg tapers cleanly at a 2:1 diameter ratio from hip (`Ø88 mm`) to knee (`Ø43 mm`), pairing a light upper fairing with a slender dark shin and a compact foot (~1.5× ankle width). The SolidCraft thigh looks bulbous through the waist, and the foot (`46.5 × 35 mm`) reads as a heavy boot.
- **Joints, caps, screws, and split lines.** In Fusion, socket-head screws sit at uniform perimeter offsets on flat faces perpendicular to each bolt axis. In the studio target, fasteners sit recessed on flat lands or dark housings, and a crisp ~0.8 mm shadow reveal separates the rotating hip drum. In SolidCraft, four Ø9.6 mm stator counterbores pierce the curved `Hub` dome (leaving lopsided crescent rims), and the Ø12.6 mm `ClampCbore` gouges a deep teardrop crater into the curved loft wall.

### Critique of the cover, head, and hip renders

- **Top cover (`sculpt_cover.png`).** Closest to target: one unified volume, consistent corner rounds, recessed display bezel, ordered vents, and one functional orange accent. Defects: two screw pockets slice through the corner fillet, the rear skirt cutout has sharp notches, and in `current_iso.png` it sits like a separate lid on flat side plates.
- **Head (`sculpt_head.png`).** The visor is well proportioned, but the part reads as three colliding solids—conical lidar cup, bent arm, and flat paddle—with a pinched crease at the cup junction.
- **Hip housing (`sculpt_hip.png`).** The barrel and planar cheek with a continuous perimeter fillet prove SolidCraft builds crisp forms from extrusion plus filleting. Defects: a horizontal seam across the flat face, an angular lower drop, and counterbores crowded against the fillet tangent.

## 2. Design Method for Precision-Instrument Parts

A precision-instrument aesthetic relies on restrained continuous surfaces, crisp consistent radii, aligned fasteners on flat lands, legible labels, and functional colour. Twelve rules make this repeatable for AI agents under 3-axis CNC and FDM constraints.

1. **State design intent before geometry.** Write a five-line form brief first: unbroken primary silhouette, flat mounting and printing datums, radius family, joint reveal strategy, and functional colour assignments.
2. **Drive parts from master profile sketches.** Two orthographic sketches cover most parts: a primary silhouette sketch (XZ plane for a leg) and a depth/thickness sketch (XY or YZ). Add a third planform sketch only for doubly curved shrouds. Constrain every silhouette curve joint with Tangent (`G1`) constraints.
3. **Separate primary, secondary, and tertiary forms.** Build one continuous outer volume enclosing every zone (primary), then architectural reveals, openings, and hollowing (secondary), then internal bosses, metal-plate pockets, holes, and edge breaks (tertiary).
4. **Follow one fixed build order.** Build parameters and datum planes first, then constrained master sketches, then one primary solid, then the primary perimeter fillet `R1`. Hollow from the parting face next, add internal bosses and plate pockets, cut openings and reveals, drill bores on flat lands, and finish with `R3` edge breaks.
5. **Enforce a three-tier radius family.** Parameterize three linked radii and avoid arbitrary intermediates:
   - `R1` (primary shoulder): `0.15–0.25 ×` local depth (`4–6 mm` on limbs, `8–16 mm` on body covers).
   - `R2` (secondary / internal): `0.4–0.5 × R1`, always `>= 3.0 mm` (`3.2 mm` preferred for Ø6 mm end mills).
   - `R3` (edge break): `0.15–0.25 × R1` (`0.6–1.0 mm`) on openings, reveals, and bore lips.
6. **Apply G0, G1, and G2 continuity deliberately.** Allow G0 only at deliberate steps, reveals, and pocket rims—never across one exterior skin. Require G1 minimum at every sketch joint and rolling-ball fillet (`sketch.constraint.tangent`, `solid.fillet`, `solid.loft` with `leave`). Use G2 (`solid.fillet` `curvature_continuous`, splines, `surface.patch`/`surface.boundary` `g2`) on broad visible outer rounds to eliminate hard highlight transitions.
7. **Coordinate transitions across joints.** Lock shared diameters and reveal gaps in `params.json`. Keep the thigh hub coaxial and flush with the hip cup (`R = th_head_r`) across a `0.8 mm` reveal, and match the thigh knee outer boss (`R = th_knee_r`) to the shin hub (`R = sh_hub_r`) with concentric swing clearance.
8. **Hide structure inside shells.** Cut metal-plate pockets, bearing bores, and sleeves strictly from the `-Y` parting face, leaving `>= 3 mm` of unbroken outer shell over inserts and routing clamp loads through metal sleeves rather than plastic threads.
9. **Design split lines and fasteners explicitly.** Place parting planes on flat boundaries or inside `0.8 mm` shadow reveals, never across curved crowns. Every exterior counterbore must enter a planar face perpendicular to the bolt axis with `>= 2 mm` of flat land inside any fillet tangent edge. Align screws on shared bolt circles or constant perimeter offsets, and place structural screws inboard where access allows.
10. **Reserve colour for function.** Keep primary shells neutral (off-white, warm grey, or matte charcoal) and restrict high-chroma accents to latches, controls, and index marks.
11. **Keep fillets generous and parametrically robust.** SolidCraft resolves an edge pick once and tracks that edge across parameter edits on the saved `.sc` file. Round the unbroken G1 perimeter with one tangent-chain pick (or one face pick) *before* hollowing and cutting. Keep `R1 <= 0.7 × R_min_concave`, and test edits on `.sc` rather than replaying raw coordinate picks.
12. **Integrate FDM and 3-axis CNC DFM from step one.** Keep every outer face drafted `>= 0°` along `+Y` and every internal pocket, rib, and bore open along `-Y` (zero undercuts; ball end mills may finish crowned faces along `+Y`). Enforce `>= R3.0 mm` internal milled corners, a planar `-Y` print face aligned with sagittal bending loads, and ISO 4762 M3/M4 screws only.

## 3. Concrete SolidCraft Recipe for the Thigh

This builds `ThighOuter` as one unified shell in the leg frame (`+Y` outboard, `-Z` hip to knee).

1. **Define parameters (`parameters.add`).** Retain shared interfaces (`th_head_r = 44 mm`, `th_knee_r = 21.5 mm`, `to_skirt_y0`, `cheek_out_y1`, `th_wall = 3 mm`, `th_pl_t = 5 mm`). Add `th_r_primary = 5 mm`, `th_r_internal = 3.2 mm`, `th_r_break = 0.8 mm`, `th_reveal_w = 0.8 mm`, and `th_reveal_d = 0.7 mm`.
2. **Create the outboard plane (`construct.plane`).** Use parallel offset `cheek_out_y1` for the flat Fusion look, or a slanted plane (`OutboardPlane`) through `(0, cheek_out_y1 + 2 mm, 0)` and `(0, cheek_out_y1, knee_z)` for a subtle hip-to-knee thickness taper. Keeping this face strictly planar preserves analytic fillets, shelling, and flat screw lands.
3. **Draw the master profile (`ThighMasterXZ`).** Sketch on `{"plane": "XZ", "offset": "to_skirt_y0"}` (sketch `y` maps to `-Z`). Draw one closed tangent-constrained loop of lines and arcs: hip arc at `[0, 0]` (`R = th_head_r`), smooth front tangent arc, knee arc at `[0, "-knee_z"]` (`R = th_knee_r`), and a two-arc rear waist with concave radius `>= 25 mm`. Confirm `sketch.solve` gives `dof: 0` and 1 profile.
4. **Extrude one primary solid (`solid.extrude`).** Extrude `ThighMasterXZ` (`operation: "new"`, `body_name: "ThighOuter"`, `to: {"plane": "OutboardPlane"}`). Do not join separate `Hub` or `KneeHub` revolves.
5. **Apply the unified perimeter fillet (`solid.fillet`).** Pick one point on the outboard loop (e.g., `[0, cheek_out_y1, th_head_r]`) with `radius: "th_r_primary"`, `tangent_chain: true`, and `curvature_continuous` if supported (else constant radius). Confirm the face count rises cleanly in `measure`.
6. **Cut an optional hub reveal.** Sketch a circle at `[0, 0]` of radius `th_head_r - th_r_primary - 2 mm` inside the flat land and cut with `solid.extrude` (`thin: true`, `thickness: "th_reveal_w"`, `distance: "th_reveal_d"`, `operation: "cut"`).
7. **Hollow from the parting face (`solid.shell`).** Remove the `-Y` face (by name from `body_topology`, e.g., `faces: ["F1:-y"]`) with `thickness: "th_wall"`, `direction: "inside"`. Analytic faces allow `solid.shell` to follow `R1` automatically, replacing all 12 `Cav0`–`Cav11` spline lofts.
8. **Add internal columns (`solid.extrude` join).** Sketch `StatorBoss1..4`, `ClampBoss`, and `DowelBoss1..2` on `to_skirt_y0` and extrude `join` to `OutboardPlane` (`to_offset: "-th_wall/2"`), keeping internal corners `>= R3.2 mm`.
9. **Cut fork slot, hidden 6061 plate pocket, and parting rebate.** Cut `ForkArch` from `to_skirt_y0` to `cheek_out_y0` (`R >= 3.2 mm` corners). Cut `PlatePocket` (`depth = th_pl_t + 1 mm`) from `cheek_out_y0 - 1 mm` using lines and tangent arcs (`R >= 3.2 mm`), concealed behind the outer wall. Cut the `0.25 mm` parting rebate via `sketch.offset` of `ThighMasterXZ`.
10. **Drill bores and counterbores (`solid.hole` or `solid.cylinder` cut).** Cut four stator holes on the flat hub datum, the clamp bore on the flat mid-limb land (`>= 2 mm` inside `R1`), two `-Y` dowel bores, and the knee bolt bore. Size `KneeHeadRecess` tightly to the M8 socket head (`Ø14.5 mm`, not `Ø20 mm`) so the knee reads as a solid flush pivot.
11. **Apply tertiary breaks (`solid.fillet`).** Round the fork opening and knee recess rims by `th_r_break` (`0.8 mm`), then assign material and finish (`appearance.assign`).

### Kernel limits and fallbacks

| Step | Likely kernel limit | Fallback |
|---|---|---|
| Step 5: G2 perimeter fillet | Refusal at tight waist or slanted plane | Switch to constant-radius G1 fillet (`4–5 mm`) and keep concave waist `R >= 1.5 × th_r_primary`. |
| Step 7: `solid.shell` | `only bodies with planes, cylinders, cones, spheres and tori` (on splines or curved-to-curved fillets) | Keep `ThighMasterXZ` strictly lines and tangent arcs; otherwise cut an inward `sketch.offset` (`-th_wall`) pocket from `to_skirt_y0` and fillet the floor `R3.2 mm`. |
| Optional crowned skin | Curved-to-curved intersection fillet fails | Use a 3-section `solid.loft` with 2 silhouette `rails` from `ThighMasterXZ` and rounded-rectangle sections embedding `R1`; hollow via offset pocket. |
| Step 8: Boss join near fillet | `Boolean retry` warning or trim error | Stop bosses `th_wall / 2` inside the outer wall thickness, avoiding tangent grazing on inner rounds. |

## 4. Automated Review Practice

Judge form with a repeatable inspection pack rather than one iso render.

- **Views:** Render side (`+Y`), front (`+X`), top (`+Z`), mating face (`-Y`), and three-quarter iso views with tangent edges shown and with edges hidden to expose bulges and G0 creases.
- **Zebra reflection proxy:** Export a `<= 0.05 mm` mesh and shade reflection bands (`sin(k * dot(n, view_dir))`) from `+Y` and iso; kinks expose G0 seams and bullseye rings expose bloated pillows.
- **Cross-section stack and lengthwise plots:** Slice every `15–20 mm` along the limb axis to check wall uniformity and flat-land width, and plot width $w(z)$, area $A(z)$, and silhouette curvature $\kappa(s)$.
- **Articulated joint views:** Render neighbouring parts (`hip + thigh + shin + foot`) at nominal stance, full fold, and full extension, plus foot contact at nominal and `±15°` pitch.

| Failure mode | Metric | Pass criterion |
|---|---|---|
| Colliding primitives / G0 seams | Max turning-angle jump $\Delta\theta$ along exterior silhouette | `< 2°` at every non-corner station across 100% of the boundary |
| Unblended hub or knee steps | Area-slope jump $\max |\Delta(dA/dz)|$ | No spike `> 3×` median slope outside documented steps |
| Pillowed cross-section | Flat-land fraction of outboard mid-limb width | `>= 50%` planar (or crown `R >= 300 mm`), framed by `R1` |
| Fragmented edge radii | Distinct exterior fillet radii | `<= 3` radii matching declared `R1 / R2 / R3` |
| Scalloped counterbores | Axial height runout around each counterbore rim | `<= 0.05 mm` (strictly planar entry face) |
| Foot corner contact | Distance from contact point to sole rim fillet | Contact stays strictly inside domed sole across `±15°` |

**Report:** Volume, mass, bbox, `R1 / R2 / R3`, face counts before and after `R1`, min internal radius, counterbore rim runout, max silhouette angle jump, saved-`.sc` rebuild result, and diagnostic images. **Avoid:** Masked outline tolerances (*"within X mm RMS excluding hubs, waist, and fork"*), *"fewest fillets"*, and *"loft N sections"*.

## 5. How to Brief AI Modelling Agents

| Expected failure mode | Brief wording that prevents it |
|---|---|
| **Assembling separate primitives** | *"Build the exterior envelope as one continuous primary solid from one tangent-constrained master sketch before any cuts. Do not union separate hub or knee cylinders onto the exterior."* |
| **Dropping fillets to avoid errors** | *"Apply one continuous primary perimeter fillet (`R1 = 5 mm`) before shelling and cuts. If it fails, fix the profile geometry; do not submit a sharp unfilleted shell."* |
| **Gaming masked outline tolerances** | *"Evaluate silhouette continuity across 100% of the outer boundary, including hub, waist, and knee transitions. Exclude zero zones."* |
| **Scalloped counterbores on curves** | *"Every exterior counterbore must enter a planar face perpendicular to the bolt axis (`<= 0.05 mm` rim runout) with `>= 2 mm` flat land inside any fillet tangent edge."* |
| **Spline tables blocking `solid.shell`** | *"Use lines and tangent arcs on the master profile so faces stay planar/cylindrical and `solid.shell` works. Justify any loft and drive it with guide rails."* |
| **Designing one part in isolation** | *"Render the part assembled with neighbouring parts across nominal, folded, and extended poses, matching joint diameters and reveal gaps."* |
| **Single-angle foot geometry** | *"Verify tangent rolling ground contact across nominal stance angle `±15°` with zero contact on the rim fillet."* |
| **Brittle post-cut coordinate fillets** | *"Fillet the clean pre-cut solid with one tangent-chain or face pick, then verify a `±10%` parameter edit on the saved `.sc` design."* |
