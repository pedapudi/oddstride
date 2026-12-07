# Brief: concept studio renders of the Tinfox v10 body

## Hard rules (read first)
- **Write only inside this folder:** `/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/neon-v10concept/work/`
  - Everything under `/home/sunil/git/oddstride` is read-only for you: never edit, move, delete or create files there.
- **Never run `git` commands that change anything.** No commit, push, reset, checkout or stash.
- **Do not delete files.** If a file is replaced, rename the old one with a `.old` suffix.
- **No `sudo`, no `pkill` or `killall`.** Never kill processes you did not start.
- **Run SolidCraft one job at a time, through `render.sh`.** It holds the shared lock and a 16 GB memory cap. Never run SolidCraft jobs in parallel: the machine was recently killed for running out of memory.
- **No network access is needed.** Do not order, upload or post anything.
- **Describe the look in plain features.** Never attribute it to a design brand or name other robots.

## Goal
Make studio renders of the Tinfox v10 body as it should look once the form is right. Tinfox is a 16.5 kg four-legged robot. These are concept renders for the owner's review, built on the real geometry and parameters, not a painting. Done means:
- `round1/` holds `studio.png`, `side.png`, `front.png` and `lowfront.png`, made by `bash render.sh 1`;
- `REPORT.md` exists (format at the end).

The coordinator reviews the images and may send up to two more rounds of feedback. Each round goes in `roundN/`.

## Files in this folder
| File | What it is |
|---|---|
| `gen_v10.py` | The body generator: a SolidCraft command script built in Python, with every dimension derived from a requirement in its comments. **This is what you edit.** |
| `asm_v10.py` | Places the body with the legs, battery packs and internals. Edit only if a body name changes. |
| `render.sh` | `bash render.sh N` regenerates and renders round N in about 25 s. |
| `snap.sh` | Camera presets. |
| `ref/` | The current v10 renders: the starting point to improve. |
| `round0/` | The same as `ref/`, made by this pipeline. |

The SolidCraft command reference: `/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc skill solidcraft-modeling reference.md`. Read it only as needed.

## What the owner asked for (verbatim)
- "focus on the shape. i don't like the saddle look. flatter surfaces have more utility." Colour does not matter; don't spend effort on it.
- Accessory mounting uses standard flush T-track (the woodworking kind, 3/4 in wide, 1/4-20 bolts), set into grooves in the flat top. The current model already has two tracks.
- The body line runs continuously from the battery packs to a compact lidar head. The head must not read as a snout or a bill, and must not hang on a thin neck.
- A removable top shell and a removable bottom panel.

## What is still wrong in `ref/` (fix these)
1. **The nose has a hood or chin.** The flat top runs forward past the lidar (the L2 dome) and overhangs it like a visor, with a raked underside. The lidar hangs under that lip.
   - Target: the box section ends in a short nose whose front is one clean face. A slight rake is fine.
   - The lidar sits in that front face or at its lower front corner, in a recess or flush cut-out.
   - No part of the shell may overhang ahead of the lidar's window.
   - Keep the lidar's position and tilt (`P_LO`, `P_HI`, `LENS`, `TILT`, `BETA` in the code). Its view is checked elsewhere, so don't move it. Shape the shell around it.
2. **Too many vertical seams on the top shell.** Use one split line between the removable top shell and the fixed nose, at a sensible place. Remove any other cosmetic seams.
3. **Stepped sides.** The light top shell's side face and the dark skin below do not line up into one side plane; at the front the shell's side stands outboard of the skin.
   - Target: one flat side plane from the top edge down. The leg-clearance taper (`TAPER`) stays as plain flat facets.
4. **Edge treatment.** Use one consistent round on all the long edges and nose edges (parameter `R_E`, currently 4). Try 6–8 mm if it fits the counterbore lands; otherwise keep 4 and say why.
5. **Peripherals.** The radio and GNSS blocks on the tracks should be low, plain flat-bottomed blocks, each held by one T-bolt and knob. Keep them under about 20 mm tall.
6. **T-track length.** Extend the tracks forward as far as the flat top allows; it is one flat surface now.

Do not change:
- the top height `ZT` (140.8, set by the pack top and the camera);
- the side half-width `YS`;
- the bottom panel and keel;
- the internals and legs.

These are derived requirements. If a fix above conflicts with one, report the conflict rather than overriding it.

## Method
- Edit the parameters and the profile in `gen_v10.py`, run `bash render.sh 1`, and look at `round1/*.png` (open them as images).
- Repeat within the round until all six items read correctly, but no more than about 6 render loops per round.
- Derive the shapes from the geometry. Don't fit to a picture.
- If SolidCraft rejects a fillet, fix the profile; don't drop the round.

## Final report: `REPORT.md`, also your final message, under 250 words
- the image paths;
- a numbered list matching items 1–6 above: what you changed and the parameter names;
- anything you could not do, and why;
- any SolidCraft errors still printed by `render.sh`.
