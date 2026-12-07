# Working guide for agents building Tinfox parts in SolidCraft

Read this whole file, then `INTERFACES.md`, before modeling. The tool's own guides are
in `tool-guides/` (`modeling-SKILL.md`, `modeling-reference.md` are required reading for
part work; `mechanisms-*.md` for assemblies; `sheetmetal-*.md` for sheet parts).

## Standing rule (owner): fundamentals before brute force

"Never approach problems with a brute force approach at the cost of foundational and fundamental
approaches." Derive every value from a stated requirement: what the part houses, kinematics,
swept-envelope clearance, loads, interfaces, plus a few named look parameters. Never fit, sample or
optimise against a reference (mesh, outline points, an old model) to generate geometry: references
are checks only. If a script or part keeps growing (hundreds of commands, dense point tables,
optimisers), stop and find the underlying structure. This applies to shape and layout work and
equally to board placement and harness routing: derive positions from the rules and envelopes;
do not search exhaustively.

## Standing rule (owner): requirements carry their reasons

Every value and limit in a brief, in `INTERFACES.md` or in this guide exists for a purpose. Where a value has no stated basis, or is marked provisional, treat it as a starting point. If it gets in the way, judge from its purpose and report what you relaxed and why. Do not add margins or limits of your own without a reason you can state. See "Requirements carry their reasons" in the project's AGENTS.md.

## Tool

- SolidCraft CLI 0.55.0, always called as `/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc`
  (a wrapper; never name the binary's real path anywhere).
- `bin/sc commands --id solid.extrude` prints one command's parameters. `bin/sc commands FILTER`
  lists ids. Do not print the unfiltered list.
- Work only inside `/home/sunil/git/oddstride/tinfox/solidcraft/`. Scratch files go in
  `scratch/<your-part>/`. Do not touch Fusion, do not edit anything under `fusion_native/`,
  no git commits, no web requests naming the project or people, no sudo.

## One part = one command script

`parts/<name>.json` is the source of truth:

```json
{"meta": {"bodies": ["BodyName"], "mirror_y": false,
          "material": "...", "process": "...", "setups": "tool directions, one line each"},
 "commands": [ {"command": "...", "params": {...}}, ... ]}
```

- Build with `./build.py parts/<name>.json`. It adds every entry of `params.json` as a
  design parameter first, runs the commands, and writes `build/<name>.sc` and
  `build/step/<name>.step`. A failing step is named in the output; fix it and rerun.
  A build takes about a second, so iterate freely.
- `meta.mirror_y: true` also builds the right-hand part `build/<name>_R.sc` (mirror
  about the leg XZ plane). Use it only for leg parts that are not symmetric.
- Use the shared parameters from `params.json` in expressions wherever an interface
  dimension appears (`"hx0 - 6 mm"`). Add part-local parameters with `parameters.add` at
  the top of your script, prefixed with a short part tag (`th_`, `sh_`, `ef_` ...). Do not
  edit `params.json`; if an interface number is missing or wrong, say so in your report.
- Model every part **in place** in its assembly frame (leg frame or body frame, see
  `INTERFACES.md`), so the assembly inserts it with no offset.
- Name every feature and every body. Finish with `material.assign` (Aluminum, Steel,
  PLA for printed PETG-CF stand-in, ...) and `appearance.assign` with the colour given.

## Modeling rules that worked in the spike

- Prefer sketches with expression dimensions, `solid.extrude`, and `solid.cylinder` /
  `solid.box` with expression coordinates. All of these follow parameters when the saved
  design is edited (`bin/sc run --in build/x.sc --param hip_px=225 --save /tmp/..`).
- Sketch planes: `XY` (x,y -> +X,+Y, normal +Z), `XZ` (x -> +X, y -> **-Z**, normal +Y),
  `YZ` (x -> +Y, y -> +Z, normal +X). `offset` moves along the normal and takes expressions.
- Do not put overlapping closed curves in one sketch; use one sketch per profile or one
  closed polyline (`sketch.line {"points":[...],"closed":true}`), then separate joins/cuts.
- A cut that misses still reports success. After each stage run
  `bin/sc eval build/<name>.sc --quiet --json-out /dev/stdout` and compare volume, bbox and
  face count with numbers you computed. Look at the part:
  `bin/sc snapshot --in build/<name>.sc --out scratch/<part>/v.png --view iso --no-grid`
  (also `top`, `front`, `right`, `--section z=10`), then Read the PNG.
- Fillets pick edges by points. One pick takes a whole tangent chain. On a visible part,
  round the unbroken outer perimeter (R1) right after the primary solid, before shelling
  or cuts, when the loop is still one chain. Test parameter edits on the saved `.sc`
  (`bin/sc run --in build/x.sc --param ...`), not by replaying the script. Detail fillets
  (R3 breaks) come last. On plain structural parts, draw rounded corners in the sketch.
- Circular patterns: cut one hole with `solid.cylinder ... operation cut`, then
  `solid.pattern.circular {"features":[...],"axis":"X"|"Y"|"Z"|{origin,dir},"count":n}`.
- To delete a body use `solid.remove`. To move one use `solid.move`.

## Design rules (from the project's AGENTS.md; they apply to every part)

- No undercuts, in printed parts too. Every feature must be reachable by a straight end
  mill, drill or tap from a documented setup direction; list the setups in `meta.setups`.
  No trapped grooves, roofed pockets or reverse-facing ledges. Inside corners R3 or more
  where a cutter runs around them.
- DFMA: fewest pieces, fastening operations and hardware variants; broad walls, ribs and
  bosses rather than necks; keep the assembly sequence and tool access workable and say
  what it is.
- Fasteners: ISO 4762 socket-head cap screws, M3 and M4, common lengths. Clearance holes
  3.4 and 4.5 mm; head counterbores 6.5 x 3.4 (M3) and 8.5 x 4.4 (M4). No special
  low-profile fasteners. Printed parts take load through sleeves or broad lands, not
  screw threads in plastic.
- Styling words: precision-instrument look, restrained surfaces, legible labels,
  functional colour. Never name design brands.
- Hip roll uses two sealed 6810 bearings (50 x 65 x 7) at 14 mm centre spacing. Knee uses
  two 6001 (12 x 28 x 8).

## Acceptance for a part

1. `./build.py parts/<name>.json` passes, the body is closed, no timeline error.
2. Interface features sit at the coordinates in `INTERFACES.md` (check cylinder axes with
   `bin/sc exec --in build/<name>.sc inspect.holes "{}"` (centre, axis, diameter, depth, counterbore of every hole) or by measuring; state how).
3. One shared parameter that the part depends on can be changed on the saved design and
   the part rebuilds without error (`bin/sc run --in ... --param ... --quiet`; report the time).
4. Snapshot reviewed by you. Report: files written, volume and mass, bbox, the setups,
   what is simplified or unverified, any tool failure with the exact error text and the
   smallest script that reproduces it.

Do not write extra markdown reports; reply with the report text.

## Phase 2 additions (several agents edit the model at once)

- Edit only the part files your brief assigns to you. Build them with `./build.py parts/<name>.json`
  (others read `build/<name>.sc`, so do not leave a broken build of a shared part for long:
  develop risky changes under a temporary name such as `parts/<name>_wip.json`, then copy over).
- Never run plain `./assemble.py`: the orchestrator owns `build/asm*`. For your own assembled
  checks set a private tag: `TINFOX_ASM_TAG=<yourtag> ./assemble.py groups`, `... leg`, `... tinfox`
  (add `--lite` for motion checks, `--frame=A` for the frame A body). Outputs go to
  `build/asm[_lite][_A]_<yourtag>/`. `TINFOX_ASM_TAG=<yourtag> checks/leg_motion.py` runs the knee,
  hip and roll sweeps of one leg on your private lite build (about 3 minutes).
- The body of each frame variant is listed in `frames/B.json` and `frames/A.json`
  (`{"part", "name", "matrix" | "rot_z_deg", "reuse"}` entries, body-frame coordinates).
- Interface coordinates in `INTERFACES.md` and `params.json` stay fixed unless your brief says
  otherwise. If you need a change, make it work with the current value and ask in your report.
- Sculpting rules: keep every interface feature, wall, boss and rib; no undercuts (each face
  reachable by a straight tool from a listed setup; a ball end mill along a setup direction may
  finish a crowned or rounded face); printable orientation stated; inside corners R3 or more
  for cutters; ISO 4762 M3/M4 only. **Load the `elegant-part-design` skill before any visible
  part.** The method:
  - Build the exterior as ONE primary solid from one closed, tangent master profile sketch that
    includes the hub and end rounds. Extrude it to a (possibly slanted) plane, or loft it with
    2–4 sections and rails.
  - Never join separate revolved discs, spheres or bosses onto the visible exterior; primitives
    are for cutting tools and hidden internals only.
  - Apply one R1 perimeter round before cuts.
  - Make caps shallow, blended features on that body.
  - Put counterbores only on flat lands.
  - Use one R1/R2/R3 radius family.
  - Share joint geometry with neighbouring parts through parameters.
  The recipes are in the skill's `solidcraft.md`; the leg case study is in
  `design-notes/leg-form-review.md`. If SolidCraft cannot make a surface
  well, stop, keep the best honest approximation, and report the exact command, error text and a
  minimal reproducer. Do not fake a look with decals or overlapping bodies.
- Visual target: the Fusion exports in
  `/home/sunil/git/oddstride/tinfox/proposals/sculpted/model/fusion_native/exports/fusion11_*.png`
  (read-only). Precision-instrument look: restrained continuous surfaces, crisp consistent radii,
  legible labels, colour used for function. Never name design brands.
- Shape work uses the skill's fast loop. One agent owns a whole part family (for example, the leg's thigh, shin and foot) from one master layout. Each loop: build only the changed part, make one coarse render from the reference view beside the reference, look, edit; each loop should take minutes, so a change is seen quickly. Keep slow checks out of the loop unless a specific doubt needs one. Re-run stress only when walls, plates, the spine, seats or the load path change; clearance only when an interface or the envelope moves. The review gate runs once per candidate (reference views, neighbours at the poses, a full-boundary overlay, the static check, one parameter edit); the orchestrator then runs one integration pass. Size parallel work to the machine's free memory and cores.
- After your parts pass, write before/after snapshots to `scratch/<yours>/` and list them.
