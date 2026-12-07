# Brief: ideate chassis and body plans for the Tinfox quadruped

## Hard rules (read first)
- **Write only inside this folder: `/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/codex-chassis/out/`.** Everything else is read-only for you, including the git repository `/home/sunil/git/oddstride` and every other scratchpad folder.
- **Never run git commands that change anything. Never delete, move or overwrite files outside `out/`.**
- **No `sudo`, `pkill` or `killall`. Never kill a process you did not start.**
- **Do not run SolidCraft (`bin/sc`), KiCad or any heavy job.** Other agents hold the machine's single heavy-job lock, and the machine was recently killed for running out of memory. This is a thinking and sketching task; plain Python for arithmetic and SVG is fine.
- **No network.** Do not order, upload or post anything.
- **Never name other companies' robots or design brands.** Describe a look in plain features (AGENTS.md).
- **Quota is nearly exhausted.** Write `out/IDEAS.md` early and update it as you go, so a cut-off run still leaves a useful document.

## Goal
Ideate, from first principles, several distinct body and chassis plans for Tinfox that are elegant rather than boxy and bulky. The coordinator and the owner will use them to choose the direction for the real CAD.

Done means:
- `out/IDEAS.md`, under 1800 words, with 3 to 5 distinct plans and a recommendation;
- for each plan, three SVG sketches drawn to scale from the real numbers: a side elevation, a plan view and one cross-section at the body middle. Name them `out/<plan>_side.svg`, `out/<plan>_plan.svg` and `out/<plan>_section.svg`. Simple outlines are enough: packs, legs at the stand pose as outlines, internal deck stack as boxes, shell and head.

## Owner words (verbatim, 2026-12-06, newest first)
- "design tinfox's chassis to look elegant and not so boxy and bulky. the packs are what they are, but that shouldn't be an excuse to make the rest of the chassis as inelegant as it is now. you need to be able to support both C1 and L2, but you can design a L2 mount that is in front of the front limbs and attaches with an elegant neck (like the older front fascia / visor attaches)."
- "the model for the L2 is wrong. look at reference images and make the model a bit more accurate so i can tell the difference."
- On the round 3 concept: "the form is still way, way too boxy and bulky."
- On v10: "v10 looks really boxy and bulky. the upside down lidar mount is unwieldy. more elegant design. also, were you not able to binpack the boards? the body is so large."
- On v9: "the color split doesn't matter, remember? don't overindex on the color. focus on the shape. i don't like the saddle look. flatter surfaces have more utility. also, model standard t-slots instead of the aluminum extrusions." Then: "i mean t track."
- On v8: the hinged-lid bay with boards hanging from a lid was rejected as "too boxy / tall". The long wedge head read as a snout and did not flow from the body.
- Earlier: the owner wants the lidar off to the side, near the front-right roll actuator, so the space beside it can hold radios. The head ahead of the front limbs is "a great place to put the L2 lidar". "Design for C1 or L2 but not both simultaneously mounted."
- On plugs: "the PDN board plugs can rely on pliers and not fingers. the board side doesn't count as frequent service. disconnecting the leg is also infrequent, and as long as the leg can be removed from the chassis and then unplugged, that's fine ... withdrawl room behind a plug is important, but you should consider in what configuration they will be disconnected."
- On rules: "don't be so rigid about made-up rules like the 25mm". Physical, electrical and manufacturing limits are hard; our own heuristics are soft.

## Reading list (in this order; read, do not restate)
1. `/home/sunil/git/oddstride/AGENTS.md`: design-for-assembly, no undercuts, ISO 4762 screws, US hardware sources.
2. `/home/sunil/.claude/skills/elegant-part-design/SKILL.md`: the form method (master profile, radius family, section language). Plans must be buildable this way.
3. The owner's design memory, in `/home/sunil/.claude/projects/-home-sunil-git-oddstride/memory/`: `tinfox-shape-flat-ttrack.md`, `tinfox-body-panels-rail.md`, `tinfox-peripheral-bay-side-lidar.md`, `plug-access-by-disconnect-mode.md`, `peripherals-packing-airflow.md`, `robot-batteries.md`, `orange-pi-primary-computer.md`, `limits-at-the-physical-bound.md`, `sculpt-from-master-profile.md`.
4. `/home/sunil/git/oddstride/electronics/DECISIONS.md`: D40 (service tiers), D77 (two six-outlet breakouts), D95.
5. The current concept and its numbers, in `/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/neon-v10concept/work/`:
   - `REPORT.md` and `body_v10_params.json`;
   - `gen_v10.py`: every body dimension is derived in comments;
   - the round 3 renders in `round3/`, which the owner rejected (look at the images);
   - `FEEDBACK4.md`: the direction another agent is building now. Critique it, and do not just copy it.
   - `ref4/`: the real L2 photos and the old lofted neck and fascia the owner likes.
6. Internal packing: `/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout_compact.json`.
   - Its keys `boxes` (about 1000 named boxes with kind and board), `growth`, `heights`, `packing`, `top_profile`, `c1`, `camera`, `rail`, `radio`, `gnss` and `ports` hold every internal item's position in mm.
   - The x origin is the chassis middle at DL 0; this compact layout is the DL 46.05 variant.
   - The generator is `layout.py`, beside it.
7. `/home/sunil/git/oddstride/tinfox/solidcraft/lidars.json` (C1 and L2) and `/home/sunil/git/oddstride/electronics/M18-DIMENSIONS.md` (the packs).
8. Earlier renders, for what was tried: `/home/sunil/git/oddstride/tinfox/solidcraft/renders/`. See `sculpt_head.png`, `sculpt_cover_on_body.png`, `body_v7_l2head.png`, the `body_v6_*`, `body_form_v4_*` and `head_concept_*` files, and `body_v10_*`.

## Key numbers (the frame is x forward, y left, z up, in mm, round 3 at DL 56.7)
- **Packs:** two M18 FORGE 8.0 packs sit side by side on top at the rear: x about -191 to -56, y ±11 to ±97, z 52 to 141. They are fixed in size and hot-swapped from above.
- **Front legs:** hips at x ±250.25, roll axis y ±68. Front end frame faces at x 160.8 and 173.8. RS06 actuators throughout. The swept leg envelope is `free9.npz` in the v9 body folder (`/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9/`). Clear it by 5.25 mm.
- **Round 3 body:**
  - about 200 wide and 202 tall (belly z -77, top z 124.93);
  - vertical sides, R8 edges;
  - its top was set by the forward L2 in the nose;
  - the boards alone need a top of about 86 (Orange Pi header pull) to 96 (rail top, `top_profile`).
- **Internal stack:** four levels, about 148 mm of height in all.
  - leg breakouts at z about -51, below that the bottom panel;
  - PDN core at z about -37;
  - PDN2 at z about 27;
  - the logic board and Orange Pi at z about 57.
  - Plates and webs carry them, and the deck is 194 wide.
  - Board packing density is 0.31.
- **Pending board changes:**
  - the PDN2 board (146 × 76) is being shortened, probably by 25 to 30 mm;
  - the leg breakouts may widen from 69 to about 74;
  - the logic board's plug positions are being regrouped.
  Treat the board outlines as a little mobile.
- **Lidars:** one is fitted at a time.
  - The L2 sees the hemisphere above its base; the plan is forward-facing, pitched down 10 to 20°, in a head ahead of the front limbs on a neck.
  - The C1 is a level 2D scan plane 29.8 above its seat, on the front-right shoulder by the roll actuator.
- **Stereo camera:** in the belly front, looking forward and down. It must work in both lidar builds.
- **Service panels:** a removable top shell (frequent service: peripherals and expansion plugs) and a bottom access panel. Accessories mount on flush T-track (3/4 in, 1/4-20) set into the flat top.
- **Cooling:** two 60 mm fans, an inlet on one side and an exhaust on the other.

## What to think about
Start from the structure, not from round 3's box. The question is where the bulk really comes from and which plan removes it.
- The square section.
- The four-level board stack.
- The 194 deck width.
- The tall top.
- The packs as a block.
- The head.

Consider plans that change the internal arrangement as well as the skin. Examples:
- move the breakouts into the end frames beside the leg plugs they serve;
- stand a board on edge;
- narrow the deck;
- let the packs set a lower body.

Say which hard limit stops each idea. For each plan, give:
- the one-sentence idea and its primary gesture (the silhouette that ties it together);
- the master cross-section with its radius family;
- what sets the body's width, height and length, with numbers;
- the head and neck for the L2, and how the C1 build looks;
- how the packs read as part of the form;
- the service openings and the assembly order;
- the fabricated-part count against today's;
- the risks, and what must be checked in CAD (clearance with the leg sweep, the lidar field of view, the camera view).

Then recommend one plan, or a hybrid, and list the concrete inputs the CAD builder needs: named parameters with their values and their basis.

## Final message
Under 250 words: the plans in one line each, the recommendation, and the paths of `IDEAS.md` and the SVGs.
