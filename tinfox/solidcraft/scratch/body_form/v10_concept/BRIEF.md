# Brief: concept studio renders of a slimmer, more elegant Tinfox body

## Hard rules (read first)
- **Write only inside this folder:** `/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/neon-v10concept/work/`
  - Everything under `/home/sunil/git/oddstride` is read-only for you: never edit, move, delete or create files there.
- **Never run `git` commands that change anything.**
- **Do not delete files.** If a file is replaced, rename the old one with a `.old` suffix.
- **No `sudo`, no `pkill` or `killall`.** Never kill processes you did not start.
- **Run SolidCraft one job at a time, only through `render.sh`.** It holds the shared lock and a 16 GB memory cap. Never run SolidCraft jobs in parallel: the machine was recently killed for running out of memory.
- **No network use.** Do not order, upload or post anything.
- **Describe the look in plain features.** Never attribute it to a design brand or name other robots.

## Goal
Make concept studio renders of the Tinfox body (a 16.5 kg four-legged robot) for the owner's review, built on the real geometry and parameters. Done means:
- `round1/` holds `studio.png`, `side.png`, `front.png` and `lowfront.png`, made by `bash render.sh 1`;
- `REPORT.md` exists.

The coordinator reviews the images and may send up to two more feedback rounds (`round2/`, `round3/`).

## Files in this folder
| File | What it is |
|---|---|
| `gen_v10.py` | The body generator: a SolidCraft command script built in Python. Every dimension is derived from a requirement in its comments. **This is what you edit.** |
| `asm_v10.py` | Places the body with the legs, battery packs and internals. Edit it only if a body name changes. |
| `render.sh` | `bash render.sh N` regenerates and renders round N in about 25 s. |
| `snap.sh` | Camera presets. |
| `ref/` | The current v10 renders, which the owner rejected. |
| `round1_stopped/` and `gen_v10.neon1.py` | An earlier attempt with an outdated brief. Ignore them. |

The SolidCraft command reference: `/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc skill solidcraft-modeling reference.md`. Read it only as needed.

Lidar facts: `/home/sunil/git/oddstride/tinfox/solidcraft/lidars.json`, model `L2`.

## Owner feedback (verbatim)
- On v10: "v10 looks really boxy and bulky. the upside down lidar mount is unwieldy. more elegant design."
- Earlier:
  - "focus on the shape. i don't like the saddle look. flatter surfaces have more utility."
  - Colour does not matter.
  - Accessories mount on standard flush T-track (woodworking, 3/4 in wide, 1/4-20), set into grooves in the flat top.
  - The head must flow from the body: not a snout, not a bill, not a thin neck.

## What makes v10 bulky, and what to do
1. **The top is too high.**
   - In `gen_v10.py`, `ZT` jumps to the pack top (140.8) because `Z_CAMR` (the camera, about 139.5) and `Z_L2R` (the L2 bracket, about 131) are high. Both come from the hung-under-the-chin lidar geometry.
   - The real board limit is `Z_HDR`, 86.0: the computer's header plus its pull room.
   - Target: the flat top at the header-limited height (about 86, from `Z_HDR` plus the wall). The battery packs stand above it at the rear as their own block. The top meets the packs' front face squarely.
   - That is a single step down from the packs to one flat top that runs to the nose, with no rise at the nose. It is not a saddle, because nothing rises again at the front.
2. **The lidar mount.** Replace the upside-down chin mount with a forward-facing "face" mount.
   - The L2 sees the hemisphere above its base plane: its optical plane is 44.5 mm above the mounting face, with 6° below that plane in negative-angle mode.
   - Mount its base on the nose's front face, with its axis pointing forward and pitched down by a small named angle `L2_PITCH`. Start at 10°, in the range 0–20°.
     - With the axis horizontal, it sees from straight down to straight up across the whole forward hemisphere.
     - Pitching it down trades useless sky for ground behind the nose.
   - Recess the base and the lower head into the nose, so that only the rotating head with its window stands proud. Everything behind the optical plane, minus the 6°, may be buried; the head must stand out enough that the shell does not enter the cone 6° behind the optical plane.
   - It should read as a single eye set into the nose face.
   - Keep two flat M4 lands on the face beside the L2 for a later guard.
3. **The camera.** Put the stereo camera window in the same nose face, above or below the L2, square to the face.
   - The camera points forward and down. Keep its current tilt rule (`TILT`) if it still applies; otherwise use a named angle.
4. **Nose shape.** The nose is the body's box section, shortened and finished with one flat front face, raked if that suits the L2 pitch. Its top and sides continue straight from the body.
   - Make it only as long as the L2 recess needs, and as low as the flat top.
   - No chin lip and no hood ahead of the L2.
5. **Sides.** One flat side plane from the top edge down to the belly, with no outboard step between the top shell and the side skin. The leg-clearance taper (`TAPER`) stays as plain flat facets.
6. **Edges.** One consistent edge round (`R_E`), larger than now if the counterbore lands allow: try 8. If the model rejects it, keep the largest that works and say why.
7. **Seams.** Only functional splits: the removable top shell, the nose part, the side skins and the bottom panel. No cosmetic seams.
8. **Peripherals.** The radio and GNSS become low flat-bottomed blocks on the T-track, each under 20 mm tall with one T-bolt and knob. The tracks run the full length of the flat top.
9. **C1 build.** If the C1 seat or cap code breaks with the new nose, put the C1 seat on the flat top just behind the nose and fit a plain cover over the L2 recess. Do the L2 build first; the C1 build only if time allows.

Do not change:
- the side half-width `YS`;
- the bottom panel and keel;
- the chassis length `DL`;
- the internals and legs.

If one of the targets above conflicts with a stated requirement in the code comments, report the conflict and its reason rather than overriding it.

## Method
- Edit the parameters and the profile in `gen_v10.py`, run `bash render.sh 1`, and look at `round1/*.png` as images.
- Iterate within the round, up to about 8 render loops, until items 1–8 read correctly.
- Derive the shapes from the geometry. Don't fit to a picture.
- If SolidCraft rejects a fillet, fix the profile; don't drop the round.
- Judge the side view for proportion: a low, long, calm body with the packs as a clear rear block and a short nose with the lidar "eye" at the front.

## Final report: `REPORT.md`, also your final message, under 250 words
- the image paths;
- the final `ZT` and its derivation;
- `L2_PITCH` and how far the head stands proud of the face;
- items 1–9: what you changed, with the parameter names;
- anything you could not do, and why;
- any SolidCraft errors still printed by `render.sh`.
