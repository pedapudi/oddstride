# Round 4: a new body form (owner review of round 3)

The hard rules in BRIEF.md still apply: write only in this folder, run SolidCraft only through `render.sh`, one job at a time, delete nothing (rename to `.old`), no git, no network, no brand or robot names. Render with `bash render.sh 4` into `round4/`. Keep `round3/` as it is. Add a C1-build render set too (see item 5).

## Owner words (verbatim, 2026-12-06)
- On round 3: "the form is still way, way too boxy and bulky."
- Now: "the model for the L2 is wrong. look at reference images and make the model a bit more accurate so i can tell the difference. design tinfox's chassis to look elegant and not so boxy and bulky. the packs are what they are, but that shouldn't be an excuse to make the rest of the chassis as inelegant as it is now. you need to be able to support both C1 and L2, but you can design a L2 mount that is in front of the front limbs and attaches with an elegant neck (like the older front fascia / visor attaches)."
- Earlier and still true: flat useful top with flush T-track; no saddle (no dip between the packs and the front that rises again); colour does not matter, judge shape only.

This replaces BRIEF.md's earlier line "not a thin neck": the owner now asks for an elegant neck carrying the L2 ahead of the front limbs.

## Reference images (look at them first): `ref4/`
- `l2_closeup.png`, `l2_whole.png`: the real L2. `old_neck_fascia.png`, `old_neck_on_body.png`, `old_l2_neck_v7.png`: the older lofted neck the owner means. `round3/`: what the owner rejected.

## Why round 3 is boxy (numbers from the model)
- The section is a square: about 200 mm wide and 202 mm tall (belly -77 to top 124.93), with vertical sides the full height and 8 mm edges.
- The top was raised to 124.93 only for the nose-mounted L2. The boards need about 86-96 (`Z_HDR`, and the layout's top profile, 95.98 set by the rail, in `layout_belly_top.json` `top_profile`).
- The nose is a straight-sided chamfered box.

## What to build
Read `/home/sunil/.claude/skills/elegant-part-design/SKILL.md` and follow it (sections 1-6 and 9). Key lines:
- "Build the exterior as one primary solid from one tangent master profile. Do not join separate discs, bosses, spheres or boxes onto the exterior."
- "Apply one continuous R1 perimeter round before shelling and cuts. If it fails, fix the profile; do not ship a sharp-edged or unrounded form."
- Counterbores only on flat lands. Render the part with its neighbours.
Write the five-line form brief (primary gesture, datums, section language, radius family, joints/splits) at the top of REPORT.md before modelling, and keep to it.

1. **Lower top, set by the boards.** `ZT` = the highest of the header pull (`Z_HDR` + wall) and the internal top profile; no lidar term. Report what sets it. The packs stay where they are and stand above the top as their own block on the rear deck; the top meets the pack front face squarely.
2. **Section, not just faces.** Derive one master cross-section from what is inside at each height (the internal boxes' envelope plus wall and clearance) and the swept legs (`free9.npz`, 5.25 mm minimum):
   - a flat top band carrying the T-track;
   - one large shoulder round R1 (about 16-20 mm) into the sides;
   - sides that lean inward going up where the internal envelope allows, and a belly that tucks in toward the bottom panel (128 mm wide) below the widest line, so the widest line is one clean horizontal crease low on the body, not the top edge;
   - the same section language along the whole body. Report, per height band, what sets the width.
   Plan outline: parallel sides, then a tangent-arc taper into the front (no straight chamfer). The skin and shell split stays on one straight horizontal line.
3. **The L2 head and neck, ahead of the front limbs.**
   - A compact head that holds the L2 forward-facing (axis forward, pitched down by `L2_PITCH`, 10-20°; choose and justify by the ground it sees ahead of the feet), placed ahead of the front leg sweep (clear `free9.npz` by 5.25 mm at every pose).
   - The head is a crowned collar or cup around the L2 base with an air gap (the maker forbids covering the window, even with glass, and asks for air space on all four sides). Only the base is held; the rotating head and window stand fully clear. The -6° cone behind the optical plane must not hit the head, neck or body.
   - One lofted neck, tangent to the body's shoulder at its root, sweeping forward to the head, like the old fascia arm in `ref4/old_neck_fascia.png`: one continuous section that tapers smoothly, R1 all round, no joined pipes or discs.
   - The head and neck are one removable module on the body's front, bolted at one flat land with ISO 4762 screws and one grommeted cable pass-through for the L2 lead. Two flat M4 lands on the head for a later guard.
   - Keep the stereo camera in the belly front where round 2 put it (it must work in both builds).
4. **The L2 model.** Rebuild it from the reference images and `lidars.json` (L2): total height 65.
   - Base: matte black cylinder Ø75 × 24, with a thin foot ring at the bottom carrying the four 3.5 mm locating notches (PCD 60), and a fine groove line near its top.
   - Head (z 24 to 65), glossy black: a vertical Ø75 cylinder intersected with a horizontal half-cylinder of radius 37.5 whose axis lies across the head at z = 65 - 37.5 = 27.5, so from one side the head reads as a rounded arch and from the other as a flat-topped round. Across the arch runs the U-shaped window band, 32 mm wide, recessed about 2 mm, with a narrow raised rib (about 3 mm wide, about 1 mm proud) along each edge of the band. A thin flat deck ring at z 24-26 between base and head.
   - Use booleans of primitives for this bought-part model only (it is hardware reference geometry, not our exterior).
   - Make one close-up render of the L2 alone beside `ref4/l2_closeup.png` at a similar angle (`round4/l2_check.png`).
5. **The C1 build.** Check the C1 model against `lidars.json` (C1: square base 55.6 × 23.1, rotor about Ø50 × 18.2, scan plane 29.8 above the seat, a 2D plane that must stay level).
   - Seat it on the front-right shoulder near the front-right roll actuator (the owner's long-standing choice), level, with its scan plane horizontal. Shape the seat as a low pad grown from the shoulder, not a box stuck on.
   - In the C1 build the head and neck module is removed and the neck root is closed by a flush cap that continues the body's front; the front must look finished.
   - Report the C1's blocked arc in its scan plane (packs, track blocks, anything else) in degrees and by which item.
   - Render the C1 build into `round4/cap_studio.png` and `round4/cap_front.png` (add to `render.sh`; `gen_v10.py cap` already exists).
6. **Keep:** the T-track runs and blocks, the rear cover, the bottom panel, the front closure under the front (the end frame screws hidden), the cooling inlet and exhaust, all sweep clearances ≥ 5.25 mm.

## Report (REPORT.md, round 4, under 300 words)
The form brief; `ZT` and what sets it; the section and what sets the width per band; the head position, `L2_PITCH` and the L2 optical-centre height with the ground distance it first sees; the neck module interface; the C1 blocked arc; all sweep clearances; the parts list (name, material, count); anything you could not meet and why.
