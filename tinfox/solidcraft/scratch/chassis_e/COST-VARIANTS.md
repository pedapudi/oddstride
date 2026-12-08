# Chassis E metal: cost variants, sketch level (2026-12-08)

This page compares three ways to make chassis E's end frames before any CAD: E as it is, a flat-plate variant (E-flat) and a cheaper machined frame (E-cnc2). The owner asked for the plate design "as an alternative to the CNC based design" and for the featureful CNC frame to be re-engineered "much more cost effectively", without overengineering, for 1–5 robots. E stays the reference design. Prices are low-confidence estimates; nothing has been quoted.

## The twist, recomputed

The NOTES model (0.12° at 33.8 N·m) treats both end frames as rigid. Under torsion, though, the floor and the top chord bend sideways in opposite directions. Each end frame then takes one moment about z at its foot and an opposite one at its top. That pair of moments twists the frame about z. Between the two motor windows the frame is only a narrow column, 45 wide at z 0 and 13 thick. Its twist alone is worth about 1.2°.

Two other links that the NOTES model left out add to it. The deck tongue's Z-bend at x −50 is a 38 × 3.175 strip, and it twists about z too. The screwed joints also give a little. `cost/torsion.py` is a plan-view model of the two chords, the wall columns, the riser and the joints. `cost/wall_fe.py`, a 3D solid model of the wall, agrees with the hand spring of the column within 5 %. On that model, E twists **about 2.0°** (17 N·m/deg). With the frames, joints and riser all taken as rigid, the same model gives 0.19°.

The frame's thickness therefore sets the body's stiffness: the stiffness goes with the cube of the thickness. Two things fix the thickness. The hip face sets the outer face (x 173.8). The logic board, 1.8 mm behind the front post, and the tunnel liners set the inner face. A flat plate can therefore be at most 13 thick. A machined frame can be thicker only in the column below the post.

## Twist limit, from physics

The limit is about **1.5° at 33.8 N·m (k ≥ 23 N·m/deg)**. Confidence is low to medium. It is calculated in `cost/twist_limit.py` from the model's link masses and inertias (MJCF export, legs at stand).

- **Vibration.** With the legs held rigidly on the ends, the twist mode is 24 Hz for E and 30 Hz at 1.3°. In practice each leg hangs on its roll servo. For any gain up to the RS06's maximum (kp 500 N·m/rad), the twist mode is then 41 Hz or more, even for E. That is far above a joint loop of 10–20 Hz and the body attitude loop of a few hertz.
- **What the twist does cost.** For diagonal loads the body is a spring in series with the roll servos, so it lowers each leg's roll resonance. At kp 200, where the leg roll resonance is 16.5 Hz (the top of a typical joint band), the drop is 12 % at 2.0°, 10 % at 1.5° and 6 % at 1°. The limit is set at a 10 % loss. That figure is a judgement: no Tinfox controller or gain exists yet.
- **Foot placement.** At 1.5° a foot moves 1.8 mm vertically and 3.7 mm sideways under the 33.8 N·m case. That is small beside uneven ground.

The coordinator's figure of about 1° rested on legs held rigidly. With the legs on realistic servos, about 1.5° holds the same purpose.

## The variants

| | E (reference) | E-flat | E-cnc2 |
|---|---|---|---|
| End frame process | 3-axis CNC | waterjet or laser, vendor-tapped holes; one counterbore operation for the 8 hip sleeve seats per wall | 3-axis CNC |
| Stock | about 45 mm block: the integral stop bar stands 31 mm off the 13 mm frame, so about 78 % of the block is removed | 1/2 in (12.7) 6061 plate | 3/4 in (19.05) 6061 plate: the plate faces are the part faces |
| Setups per frame | 4 (+X, +Z, −Z, −X) | none (2D cut); counterbores as a secondary operation | 2: +X for the profile, counterbores and all holes; −X for two open pockets that face the post and foot down to 12.7, plus the window steps |
| Roll stop | integral bar | printed PETG-CF block, one design, 2 M4 | same printed block |
| Floor and deck joints | floor and deck sheets screwed up and down into the frame's edges, with 6 dowels | the floor bends up onto the wall's inner face and the deck bends down onto the rear wall's outer face; screws pass through the faces; tension couples, no dowels | same as E-flat |
| Spine joint | spine on the post top, 4 M4 and 2 dowels | unchanged; its 4 taps and 2 dowel holes in the post top are drilled through the spine at first assembly, as E already does for its dowels. No face is free: the logic board is behind the post and the brow root is on its front | unchanged, drilled as in E-flat |
| Metal pieces, printed blocks | 5, 0 | 5, 2 | 5, 2 |
| M4 screws in the metal joints, dowels | 20, 10 | 24, 4 | 24, 4 |
| Frame mass, both ends (estimate) | 476 g | about 385 g | about 540 g |
| Twist at 33.8 N·m (`cost/torsion.py`) | 2.0° | 2.1° | 1.5° (1.2° if the deck riser is stiffened) |
| End frames, estimated price per pair | $180–360 | $60–120 | $100–200 |

The shared sheet parts change little in cost: the floor gains 2 bends and the deck gains 1 (+$5–10 each).

**E-cnc2 converges toward the plate.** E's frame is expensive because the stop bar stands 31 mm proud: the stock becomes a 45 mm block, and the edge joints add setups. Move the stop to a block and turn the joints, and the frame becomes a plate with one-sided features. What the machining buys over E-flat is a thicker column (19 mm), cut only where the envelope allows, which is worth 0.5° of twist.

## What needs the owner

1. **The twist limit.** Is about 1.5° right, and does E's real figure (about 2.0°, not 0.12°) change anything? If 2° is acceptable, E-flat is the cheap answer at E's stiffness. If 1.5° is required, E-cnc2 meets it, and so would a stiffer deck riser on either variant.
2. **The printed stop blocks**, which carry the 590 N stop load (checked with the CAD).
3. **The spine-to-post joint** stays on the post top: E-flat needs 4 taps and 2 reamed holes there at assembly.

Next: CAD for both variants (`frames/E_FLAT.json`, `frames/E_CNC2.json`), checks, renders and STEP files for quotes.
