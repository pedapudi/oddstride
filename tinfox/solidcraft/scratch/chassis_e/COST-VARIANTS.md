# Chassis E metal: cost variants (2026-12-08)

This page compares three ways to make chassis E's end frames: E as it is, a flat-plate variant (E-flat) and a cheaper machined frame (E-cnc2). The owner asked for the plate design "as an alternative to the CNC based design" and for the featureful CNC frame to be re-engineered "much more cost effectively", without overengineering, for 1–5 robots. E stays the reference design. Prices are low-confidence estimates; nothing has been quoted.

The first version of this page (commit c91bead) proposed a 1.5° twist limit, flanged floor and deck joints, and a thicker E-cnc2. This version replaces all three, for the reasons given below.

## The twist, recomputed

The NOTES model (0.12° at 33.8 N·m) treats both end frames as rigid. Under torsion, though, the floor and the top chord bend sideways in opposite directions. Each end frame then takes one moment about z at its foot and an opposite one at its top. That pair of moments twists the frame about z. Between the two motor windows the frame is only a narrow column, 45 wide at z 0 and 13 thick, and its twist alone is worth about 1.2°.

Two other links that the NOTES model left out add to it. The deck tongue's Z-bend at x −50 is a 38 × 3.175 strip, and it twists about z too. The screwed joints also give a little.

- `cost/torsion.py` is a plan-view model of the two chords, the wall columns, the riser and the joints.
- `cost/wall_fe.py`, a 3D solid model of the wall, agrees with the hand spring of the column within 5 %.
- On that model, E twists **about 2.0°** (17 N·m/deg). With the frames, joints and riser all taken as rigid, the same model gives 0.19°.

The stiffness goes with the cube of the frame's thickness, so the thickness sets the body's stiffness. The hip face fixes the outer face (x 173.8). The inner face is limited by the logic board (1.8 mm behind the front post) and by the tunnel liners.

## Twist limit, from physics

The limit is about **2° at 33.8 N·m (k ≥ 16–17 N·m/deg)**. Confidence is low to medium. It is calculated in `cost/twist_limit.py` from the model's link masses and inertias (MJCF export, legs at stand).

**The failure the limit guards against** is a structural mode inside, or just above, the joint loops' band, where the loops would excite it.

- Each leg hangs on its roll servo, so the body's twist mode is lowest at the lowest roll gain.
- The limit asks for that mode at 40 Hz, twice the 20 Hz top of a joint loop band, at kp 20–50 N·m/rad (the low end of learned-policy gains on legs of this size).
- That needs k ≥ 17.1 N·m/deg at kp 20 and k ≥ 16.3 N·m/deg at kp 50. At higher gains the mode rises: E's is 55 Hz at kp 500.

**What 2° costs elsewhere:**

- **Leg roll resonance.** The body adds compliance in series with each roll servo. It lowers the leg's roll resonance by 4 % at kp 50 and 7 % at kp 100. At kp 200 the loss is 13–14 %, and at the RS06's ceiling of kp 500 it is 28 %; only very stiff roll gains would ask for a stiffer body.
- **Foot placement.** At 2° a foot moves 2.4 mm vertically and 4.9 mm sideways under the full case, small beside uneven ground.
- The 30 Hz reading for E with rigid legs (and the 1° it suggested) would need locked servos, which do not occur.

The 1.5° on the first version was a 10 % loss of leg roll resonance at kp 200. That is a judgement, not a failure, and is withdrawn.

## The variants

What made E's frame expensive is the integral roll-stop bar and the blind features. The bar stands 31 mm proud of the 13 mm frame, so the stock is a 45 mm block with about 78 % machined away. The blind features (lead-relief pockets and the resistor taps) need a fourth setup from −X. Take those away and the frame is a 1/2 in plate with E's profile.

E-flat and E-cnc2 are that same part made by two routes, so they share one set of STEP files and one frames file (`frames/E_FLAT.json`).

| | E (reference) | E-flat | E-cnc2 |
|---|---|---|---|
| End frame process | 3-axis CNC | laser or waterjet, face holes in the cut and tapped by the vendor | 3-axis CNC |
| Stock | about 45 mm block, about 78 % removed | 1/2 in (12.7) 6061 plate, faces as bought | same plate |
| Setups per frame | 4 (+X, +Z, −Z, −X) | none (2D) | 3 (+X profile, sleeve seats and face holes; +Z and −Z the lap holes) |
| Work at first assembly | ream 10 dowel holes | ream 10 dowel holes; drill and tap the 16 lap holes in the frames' edges through the sheets; counterbore the 8 sleeve seats | ream 10 dowel holes |
| Roll stop | integral bar | printed PETG-CF block, one design for both ends, 2 M4 × 30 each | same block |
| Floor, deck and spine joints | laps on the frames' edges, 4 M4 and 2 dowels each | the same laps; the sheets are E's with the lap holes moved 0.15–0.3 mm | same as E-flat |
| Metal pieces + printed blocks | 5 + 0 | 5 + 2 | 5 + 2 |
| M4 in the metal joints, dowels | 20, 10 | 24, 10 | 24, 10 |
| Frame mass, both ends | 476 g | 376 g + 70 g of printed blocks | 376 g + 70 g |
| Twist at 33.8 N·m | 1.98° | 2.06° | 2.06° |
| End frames, estimated price per pair | $180–360 | $60–120 | $100–200 |

**The joints stay E's laps.** Every joint between a chord and a wall carries a moment about z, 41–61 N·m at the case, and that moment lies in the floor's, deck's and spine's own plane.

- A lap on the wall's edge carries it in shear: friction on four M4 plus two dowels (`cost/checks.py`).
- A sheet flange bent onto the wall's face would carry it as plate bending of the 1/8 in leg. It reaches 110–400 MPa depending on the effective width, against a yield of 276 MPa. So "everything through faces" does not hold for these joints.
- The flanged version was built, checked clean for interference, and kept in `cost/superseded/`.

**The option of more stiffness costs one setup.** On the CNC route, a 3/4 in plate keeps a 19 mm column between the windows. The post and foot are faced from −X back to 12.7 for the logic board and the floor, and the window is stepped to r 48.5 for the tunnel liners. That gives 1.5°. It is worth doing only if the owner wants the higher roll gains.

## What needs the owner

1. **The twist limit of about 2°** and its basis. E's real figure is about 2.0°, not 0.12°.
2. **The route.** E-flat moves work to the bench: 16 edge holes drilled through the sheets and 8 counterbored seats, which needs a drill press. E-cnc2 leaves the bench work as it is in E. The quotes decide between them.
3. **The printed stop blocks**, at margins of 1.5 at 590 N and 1.2 at 735 N on the 15 MPa allowable. A 6061 block is the fallback.

## JLCCNC instant quotes (2026-12-09)

The parts were uploaded to jlccnc.com's CNC page with no sign-in and no order. Every part was quoted in 6061 with the default finish (bead blast and natural matte anodize), ISO 2768 medium, quantity 1 unless stated, and standard 6-day build. The STEP files are in `releases/quote-chassisE/`. These are JLCCNC's instant prices; it states that the final price is subject to review.

| Part | Envelope (mm) | Price |
|---|---|---|
| E end frame, front (`chassis_e_end_frame`, integral stop bar) | 108.7 × 84.5 × 44.5 | no instant price: sent to manual quote |
| E end frame, rear (`chassis_e_end_frame_rear`, integral stop bar) | 96.6 × 84.5 × 44.5 | $72.15 |
| E-cnc2 wall, front (`chassis_ev_wall_front`) | 108.7 × 73.1 × 12.7 | $29.35 |
| E-cnc2 wall, rear (`chassis_ev_wall_rear`) | 96.6 × 73.1 × 12.7 | $26.85 |
| Stop block (`chassis_ev_stop`), 6061 fallback | 52.8 × 44.5 × 31.5 | $51.86 for 1; $85.84 for 2 |

One stop block breaks down as material $4.47, engineering fee $11.33, machining $35.39 and finish $0.67.

- **E-cnc2 with printed stop blocks: $56.20 for both walls.** The rear wall costs $26.85 against $72.15 for E's rear frame, so removing the bar cuts the rear frame's price by 63 %.
- **E-cnc2 with 6061 stop blocks: $142.04**, or $126.89 on the 11-day build. A machined block costs about as much as the bar it replaces ($26.85 + $42.92 = $69.77 against $72.15 for the rear), so the saving comes from printing the blocks.
- Shipping was estimated at $29.88 (UPS, 2–4 days).
- The older frame B end frame was $107.80 each.
