# Round 3 feedback: the last round (coordinator review of round2/)

The same hard rules as in BRIEF.md apply. Render with `bash render.sh 3`. This is the final round, so leave the model building cleanly.

## Good, keep
- `ZT` 124.93.
- The L2 eye.
- The belly-front stereo camera, with its sight line as reported.
- The front cover.
- The rectangular top that chamfers into the nose (`top.png` reads well).
- The tracks and blocks.

## Fix
1. **Front side facet.**
   - In `studio.png` there is a large sloped triangular facet on the side skin, between the vents and the front motor. It is the `KZ_TAP` bevel. It is the one element that breaks the calm flat-sided form.
   - Make the side below the shell vertical planes that follow the plan outline exactly: the full-width side, then the same straight chamfer seen in `top.png`, then the nose side, each going straight down.
   - If the front leg sweep needs relief low down, use one horizontal flat step whose edges run parallel to the body's long edges. Do not use a diagonal facet.
   - Keep the sweep clearance at 5.25 or more and report it.
2. **One shell side line.**
   - The shell's lower edge (`ZSB` 84) should run as one straight horizontal line from the packs to the nose face. That includes along the chamfer, so the chamfer is a vertical face from `ZT` down to the skin.
   - In `side.png`, the front part of the shell and the cowl show a different face and edge height from the rear part. Line them up.
3. **The rear end.**
   - Check the rear with a view using the `rear` preset in `snap.sh`. Add it to `render.sh` for this round.
   - The body behind and under the packs should close cleanly: no exposed frame edges or screws on the rear face. Treat it like item 5 of the last round.
4. **Nothing else.** No new features.

## Report
Update `REPORT.md` for round 3, under 200 words:
- items 1–3;
- sweep clearances;
- `ZT`;
- a final parts list of the body pieces: name, material if stated, and count.
