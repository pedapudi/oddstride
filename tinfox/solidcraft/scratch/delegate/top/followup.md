# Follow-up: studio render of the updated chassis proposal (owner, 2026-12-05)

## Hard rules (unchanged)
**Work only in `scratch/top/` (and a new `scratch/topD/` if you prefer) and write renders only as `renders/chassisD_*.png`. Delete nothing. No git. No sudo. Never stop processes by name.** Do not touch `parts/`, `frames/`, `build/`, `params.json`, `export/`, Fusion files or `electronics/`. Fundamentals, not fitting. No design-brand names. No attribution text.

## Why
The owner can't judge the look from the massing model (`scratch/massing/massing.py`, boxes). They want a **studio render of the current proposal**, built as real sculpted SolidCraft parts like your first packs-on-top study, at today's wheelbase.

## What the proposal is now (read `scratch/delegate/massing/report-2.md` and `report-3.md`, and `scratch/massing/massing.py` for the numbers)
- Today's wheelbase (443.8 mm). Hips, legs, head and neck unchanged.
- **One continuous roll-centred tube** from front hips to rear hips (your BellyMaster form), kept visibly continuous along its whole top line.
- **Two FORGE 8.0 packs inverted** (terminals up into the receiver, pack base on top) in a **shallow saddle** in the tube's crown: variant D's recess depth and pack-top Z. Rails, withdrawal direction and 22 mm finger lanes as in the massing report.
- **Full-length belly pan** under the tube, hip to hip, as a usable volume; it blends into the tube with a matched round or a reveal, not a box.
- **Lidar platform** widened to the shoulders at the front, with the lidded bay under it; the lidar on top at the seat Z from the massing report. It should read as part of the same body: the platform grows out of the tube's crown.
- Boards inside per the massing plan (shown only in the open view).

## Form method
- Build the exterior as one primary solid from one tangent master profile per part (plan outline + side crown, or the tube's section swept along X). Do not join separate boxes, discs or bosses onto the exterior.
- Apply one continuous R1 perimeter round before shelling and cuts; if it fails, fix the profile. Use one radius family (R1, R2, R3) stored as parameters.
- Split lines on flat boundaries or in reveals, never across a crown. Counterbores only on flat lands.
- Iterate in the fast loop: build the changed part, one render beside the reference, look, edit. No strength or interference sweeps for this render; just keep the legs clear in the standing pose and say so.

## Output
- `renders/chassisD_studio.png`: three-quarter studio render at the same camera and lighting as `renders/top_studio.png`, with today on the left and the proposal on the right.
- `renders/chassisD_side.png` (side), `renders/chassisD_open.png` (lid and pack removed, boards visible).
- Final message under 200 words: what was built, the radius family, pack-top Z, and anything simplified for the render.
