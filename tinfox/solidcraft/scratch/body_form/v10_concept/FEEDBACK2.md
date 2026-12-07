# Round 2 feedback (coordinator review of round1/)

The same hard rules as in BRIEF.md apply: write only in this folder, run SolidCraft only through `render.sh`, one job at a time, delete nothing.

## Good, keep
- The forward-facing recessed L2, which reads as an eye.
- The shorter nose with no hood.
- One step down from the packs.
- R_E 8.
- Full-length tracks and low blocks.
- `ZT` = 124.93, derived from the L2 bore clearing the cradle pad, the end frame and the leg sweep. Keep the derivation and keep it reported.

## Fix in round 2 (render with `bash render.sh 2`)
1. **The stereo camera is missing; it is required.** Find a place that keeps `ZT` ≤ 124.93 and adds no hump. Derive the placement and report which candidates you rejected, and why:
   - (a) The nose's lower 45° bevel, looking forward and down under the L2.
   - (b) The nose face beside the L2, with the nose widened toward the leg-sweep limit. Check whether the 85 mm stereo board fits beside the 81 mm bore.
   - (c) The body's front face outboard of the nose, on the shoulder that is visible in `front.png` beside the nose, either side.
   - (d) Your own option.
   - The camera must see the ground ahead of the front feet. The old rule is in `TILT`'s derivation (the `FOOT_X`, `AHEAD`, `GROUND`, `VFOV` names). The L2's rotating head must not block it. Report the camera's sight line.
2. **Plan shape.** The top shell narrows in plan with diagonal facets ahead of the packs (see `studio.png`), making a coffin-like outline.
   - Keep the flat top's plan rectangular, with straight parallel sides, as far forward as the leg sweep allows.
   - Where the taper is needed, use one straight chamfer per side, the same both sides, ending where the nose begins, so the nose and the body taper read as one line.
3. **Side skin notch.** In `side.png` and `lowfront.png`, the dark side skin has a notch and step around X 120–175, where the skin's top edge drops and a sloped facet appears.
   - Make the side one clean plane up to the shell's lower edge, with one straight lower edge line.
   - If the leg sweep forces the relief, make it one flat facet whose edges run parallel to the body's edges.
4. **Seams.** `lowfront.png` still shows two vertical seams across the top shell's side (about X 0 and X 60). Remove both unless each is a functional split; if it is, say what the split is for.
5. **The front below the nose.** `front.png` shows the front end frame and its screws, exposed between the front motor cans under the nose.
   - Close that with the nose's lower part, or a plain flat cover, leaving clearance for the leg sweep.
   - If the sweep leaves no room, say so.
6. **Proportion check.** Add `top.png` to `render.sh` using the `top` preset in `snap.sh`, so the plan outline can be judged.

## Report
Update `REPORT.md` for round 2, under 250 words:
- the camera placement chosen and its sight line;
- the rejected camera options and why;
- items 2–6;
- `ZT`.
