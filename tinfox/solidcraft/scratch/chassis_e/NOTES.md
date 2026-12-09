# Chassis E: small body, symmetric shoulder extension

Working method: the elegant-part-design skill (invoked), applied to every exterior piece.

## Form (current: one master skin, exposed actuators, split afterwards)

The earlier two rounds (blocky extrusions, then section-swept lobes that wrapped the roll drums) are kept in `superseded/NOTES_round2.md.old`.

**One master form, split afterwards.** `forms/masters.py` holds the side, plan and section master curves (lines and cubic Béziers, the same curves in SolidCraft and in Python). `forms/skin.py` lofts one skin from them: the body on 7 rails through 4 sections, and the neck from a root sharing the body's roof and upper shoulder to a D-section on the L2 collar. `split.py` makes every printed piece from that skin by flat cuts, so the pieces cannot drift apart in form.

**Exposed actuators (owner: "evaluate if it gets simpler if the actuators are more exposed").** The body side runs straight at the 70 half width past the roll cans; it does not swell over them. Each can passes through a haunch opening (can radius 44.11 + 1.1) in the lid (front) or the dock (rear) and stays outside the skin. Compared with the arch-liner variant (A), the exposed variant (X) has the same pieces, screws and leg-removal steps; it is 9.5 narrower per side over the front shoulders (plan |y| 70 against 79.5), and its pieces have a constant section along x, which is what lets the lid, dock, belly and nose print on end with no support. A is kept at form stage (`CHASSIS_E_FORM=arch`).

**Form datums and language.**
- Flat roof at z 76 (logic parts + track + skin), flat band |y| ≤ 46 carrying the flush T-tracks.
- Waist widest at z 54, a shoulder under-curve tucking to the straight flank at z 10, the flank straight at |y| 70 down to one R 23 lower round into the flat belly (|y| ≤ 47), and the belly rising to both hips. The round's tangent line follows the belly line R 23 above it (z −61 under the fan). R 23 is the largest round tangent to the flank and the belly that keeps the skin plus 1 mm of air outside the belly fan's lower outer edge (y 60, z −75.5): `masters.R_LOW`, solved from that edge (limit 23.3). Above the round the flank must stay at full width: the core plate, PDN2 (|y| 66) and the booster fan (66.5) stand there. The core board's corners are not binding (they sit 12 inside the round), so no core corner radius is asked of the board. The round replaced a 12 × 36 corner below a flat flank to z −48.
- The roof falls 12 through the neck into the head (no saddle); the collar is pitched 15° with the L2.
- Metal stays inside the skin. Piece colours in the renders only tell the pieces apart; colour is not a design choice.

**Split (H2D-driven, every piece has one flat bed face).**
- One horizontal plane at the deck top, z = `e_split` 52.4: lid and dock above, the lower body below.
- The lower body is split by where each part can go. A piece that wraps a roll can above and below can leave only inboard, so the four can tunnels stay on two fixed **tunnel ends** (x ±116.85..159.6, between the split planes), one per end frame, fitted before the legs and never removed in service. Everything between them comes off downward as one piece, the **belly**: its bottom from the rear face to x 116.45, and both flanks between the tunnel ends, cut from the skin as one U. The **nose** is the bottom ahead of x 117.25 (below the floor top, z `e_split_lo` −47.7), with the camera.
- Above the frame band the lid (front) and dock (rear) keep a short eave down to z 43.
- **Every piece is the master skin cut at these planes, then hollowed and detailed**: nothing is rebuilt from an outline, so the pieces together are the form-stage skin with 0.8 reveals (`renders/chassisE_vs_form_*.png`).

**Can tunnels (the haunch reveal).** Each roll can sits in a tunnel lined by its tunnel end piece: a half pipe the skin's thickness (2.4), concentric with the can at a 1.0 gap, closed above and below the can and capped at its inboard end by the piece's end wall (x ±116.85..119.65). From the side the flank stops 1.0 above and below the can; from the front quarter the liner shows as a ring concentric with the can. The leg slides out straight (+y), so the liner can close under the can: there is no removal band and no dust path into the body at the cans. The new vertical seams at the belly flanks' ends (x ±116.45..117.25) are ordinary 0.8 reveals, like every other piece joint; they are not at the cans. Each tunnel has a lead passage at its frame end, where the roll leads rise along the frame's lead relief (|y| 35..47).
- Vertical planes: x = `e_fo` (lid | brow, brow root on the post), x = `e_pack_x1` (lid | dock), x = ±`e_nose_x0` 116.85 (belly flanks | tunnel ends; belly | nose).
- Every split is a flat plane with a 0.8 reveal.

**Inner bounds the skin is checked against** (`forms/check.py`, `forms/removal_cloud.py`): boards, fans, packs, camera, frames, spine and tracks; the RS06 cans and roll housings; the 698-pose leg sweep cloud; the leg-removal path (legs slide straight out along +y; the 0.35 mm/mm fall inherited from chassis D's check is not needed on E, where the straight path clears every metal part by 0.5 or more).

## Structure and the frame-top tie

**The frame-top tie is the spine.** It is cut from 1/4 in 6061 plate (6.35 thick, 38.1 wide) in the same 2D order as the floor and deck, with R 3.5 corners and every hole in the cutting program. Its purpose is the top chord's lateral stiffness (width 38.1, thickness irrelevant to it) and flat seats for the dowels; a sawn bar gives the same section but its corners stay square and its 10 holes are drilled by hand, so plate is chosen: rounds and hole positions come free with the cut, at about the same price as a shop sawing and drilling a bar. It runs under the lid between the T-tracks, at z 61.4..67.75, from the deck tongue to the front-frame outer face.
- It bolts to the front-frame post with 4 M4 and 2 dowels.
- It bolts to the deck's bent riser tongue with 4 M4 from above and 2 dowels.
- The lid takes it with 4 M3 through flat-land counterbores.

**Assembly order.** Frames and floor; the two tunnel ends (2 M3 × 10 each, down through foot blocks between the tunnels into floor taps); the legs (each can slides into its tunnel along ∓y); the deck, with the booster bracket screwed under it on the bench (2 M3 × 10); the boards and fans (the core hangs parts-down on 8 M3 standoffs from the floor; the PDN2 booster fan slides into its bracket from the right); the spine; the belly with its fan from below (4 M3 × 30) and the nose with the camera (4 M3 × 30); the lid (tracks fitted to it first); the brow with the L2; the dock and the packs.

**Service from below (the lower body).** Take out the belly's 4 M3 × 30 (at x −110, y ±35 and x 100, y ±30) and it drops straight down with its fan, both flanks and all four legs on; the flank tops slide out of the tongue grooves in the lid and dock (checked to 170 down, no contact). The nose's 4 M3 × 30 drop it the same way. Nothing else moves: no board, frame, leg or other skin piece. With them off, every core connector, post, fuse, switch and the brake terminal faces down through a floor window (Core, below). PDN2's top plugs, the logic board and the computer are still serviced from above with the lid off.

**The cost.** The spine covers the logic board's centre 38 mm. To remove the logic board, take the spine off first. Keep the logic top plugs out of |y| < 22.

**Stiffness check (beam model with a plane-stress model of the floor).**
- Torsion of the frame pair is carried by lateral bending of two chords between the end frames:
  - the top chord is the spine;
  - the bottom chord is the floor sheet, now a full-width sheet with windows under the core's service items instead of one 116 × 90 opening with two 19 mm strips beside it.
- Both chords are fixed at both ends, h ≈ 112 apart: k_t = (k_s k_f / (k_s + k_f)) h².
- The spine over about 200 gives about 3,000 N/mm (hand estimate, unchanged).
- The floor's lateral stiffness k_f comes from `lower/floor_fe.py`: a 1 mm grid of plane-stress quads (6061, E 69 GPa, ν 0.33, 3.175 thick), the frame lap (|x| ≥ 160.8, |y| ≤ 30) held at one end and moved sideways at the other. On the old sheet it gives 929 N/mm against the 800 hand estimate, so the hand model was slightly conservative. On the new sheet (windows of `gen.FLOOR_WINDOWS`, R 3.5 corners, the 8 core standoff holes) it gives 2,158 N/mm: the strips were the weak link, and the sheet now carries shear across its middle.
- **Revised 2026-12-08 (section "Cost variants" below): E twists about 2.0°, not 0.12°.** This rigid-frame model leaves out the end frames' own twist about z between the motor windows, the deck tongue's Z-bend and the joint springs; the 0.5° limit is replaced by a physical limit of about 2°.
- Together: 1/(1/3,000 + 1/2,158) = 1,255 N/mm, × 112² = 275 N·m/deg: **0.12° at the 33.8 N·m case**, against the 0.5° limit (0.24° before). Confidence: medium. The floor number is good to about 10 % for the sheet itself; the spine figure and the joint compliance (below) are the uncertain part. Even with k_f halved the result stays under 0.2°.
- The chord-end moment does not change with the sheet's stiffness (V = T/h ≈ 302 N, × L/2 ≈ 48 N·m), and the frame joints are unchanged, so the dowel analysis below still holds. The new joints (tunnel ends, belly, nose, booster bracket) are skin joints outside the torsion path.
- This assumes moment-rigid joints. A 4-M4 group alone holds about 30–50 N·m by friction (3.75 kN preload each, μ 0.2, bolt radius 10–17 mm), against chord-end moments of 30–48 N·m, so it could slip at the design torque.
- **Each frame joint therefore has 2 Ø4 dowels** (ISO 8734 hardened, m6, in H7 reamed holes), placed diagonally 12–35 apart. In bearing (about 2.5 kN per pin on the 3.175 sheet and 5 kN on the 6.35 bar, at 200 MPa, a conservative bearing stress for 6061-T6) a pair holds 30–90 N·m on its own. Friction plus dowels give 60–140 N·m per joint against at most 48: 1.4× at the tongue joint (dowels 12 apart inside the 38 tongue), 2× or more elsewhere. Confidence: medium on the demand, medium on the bearing allowable; an FE run or a twist test should settle it.
- The dowel holes are reamed in the CNC frames. In the sheets and the bar they are drilled and reamed through the frame at first assembly (the frame is the jig), so no positional tolerance stacks between laser and CNC parts.
- Vertical bending: the chord force is about 170 N, which is trivial.

**End frames are reshaped to the body:**
- the 194-wide top beam is cut back to the lead-gate floor (|y| ≤ 46);
- the bottom bar meets the floor sheet;
- the actuator windows, hip taps, roll-stop bar and lead reliefs are unchanged;
- the front frame grows a post for the spine and the brow;
- the rear frame has a deck land.

They are two different machined parts, a stated DFMA trade: a post on the rear frame would hit the packs. They share stock, profile and most of the program; the rear skips the post.

**Brake resistor.** The front frame's inner face carries 4 M3 taps as a land (y ±10, z −30 and −12), between the front cans inside the front tunnel end; there is no part yet. It moved from the rear frame because the core's brake terminal sits at the board's front (Core, below). Its leads pass the tunnel end's wall through a 10 mm grommet hole at y 10, z 38, over the front breakout and under the logic board.

## Core (power board, parts down)

**Mapping, checked against the layout** (`lower/core_map.py` reads `electronics/tools/out/pdn/pdn.kicad_pcb`): body x = 65 − board x, body y = 58 − board y, parts facing −z. This is a rotation, not a mirror (the parts-side normal maps to −z). Of the two rotations that put the parts down, this one keeps the heatsink clear of PDN2's tall lower band; the other overlaps it. The mapping NOTES used before (body x = board y − 58) put the link plug facing the tub wall 2.6 mm away and is withdrawn. `lower/core_map.json` holds every courtyard in body coordinates with each service item's mating or tool direction.

**What faces down, where** (body x, y):
- battery posts BAT+ (56, −31) and BAT− (56, 14); output posts at x −53.5, y 43, 20, −3 (M5, lug on the post end, M5 × 8 from below);
- brake terminal (KF950) x 50.5..64.5, y 29..50, screws facing down, wires entering along −x from the board's front edge;
- fuses F_BRAKE (16, 45) and F_AUX, the link fuse (−32.5, −31), each pulled straight down;
- link plugs at the rear edge: XT30 (2+2) at x −66, y −45..−22 and GH5 at (−62, −51), both mating along −x;
- the right edge (y −58): power-button GH2, master and arm slide switches, e-stop GH3 and the pack-midpoint GH4, all mating along −y.

**Floor windows** (`gen.FLOOR_WINDOWS`, R 3.5 corners) open under each of them with room for the hand or tool, and one air window under the core's middle; the 8 core standoffs keep 3 mm of land. The core hangs on 8 M3 × 22 female-female aluminium hex standoffs (the floor-to-PCB gap; the owner orders them at 22), screwed into the floor's clearance holes and the board.

**Reach from below** (`lower/core_access.py`, belly and nose off): the five M5 posts keep 4.5–7 mm around a 12 mm lug-and-bit cylinder; F_BRAKE pulls down with 4 mm beside the puller jaws; the KF950's two screws and its wire entry are clear; every right-edge GH latch and switch takes a fingertip from below (0.5–9.5 mm) and its plug withdraws along −y with 10 mm to PDN2; the GH5 withdraws 8 mm along −x and its latch is reachable. The XT30 link plug (taken as 16 mm long) withdraws 7.75 mm along −x before it meets the rear breakout, past the 6 mm its contacts need, and then drops out through its window. F_AUX: the damping capacitor (Ø12.5, 25 tall) stands 1.2 mm from the fuse's broad face over its middle, so puller jaws grip the fuse's outer 6 mm (y −27.5..−21.4), which is clear.

**Spanner on the posts** (`lower/spanner_check.py`, `checks/fastcheck-spanner-asm_lite_E_e.json`). Each post is an M5 × 10 brass hex standoff, 8 across flats (electronics/pdn/parts.csv), standing down from the board to z −35.33. The check lays an 8 mm open-end spanner flat on the flats, just above the lug. It finds the longest spanner that fits over a whole 30° range of handle directions, because a flipped 15° jaw meets any hex rotation within 30°. Obstacles are every body with the belly and nose off, the cables, and the core's parts that hang into that band. The figures are lengths from the jaw centre.

| Post | Room over the best 30° | Standard 8 mm (115 long) | Short 8 mm (about 85–90) |
|---|---|---|---|
| P_OUT_PLUS (−53.5, 43) | over 200, handle out of the left side | fits | fits |
| P_BAT_PLUS (56, −31) | 90, handle over the centre floor window | 25 short | fits, held from below through the window |
| P_BAT_MINUS (56, 14) | 87, handle over the centre floor window | 28 short | at the limit |
| P_OUT_MINUS (−53.5, 20) | 41 | no | no: about 45 short |
| P_OUT_MINUS_2 (−53.5, −3) | 41 | no | no: about 45 short |

At the two middle output posts, the rear breakout's face is 36 behind the post. The neighbouring posts are 23 to either side, and the bulk capacitors are 12 ahead. No spanner with a handle fits there.

A socket alone is enough to fit a lug. The lug screw's thread friction drags the post in the direction that tightens it on its own board screw. That drag is only part of the 2 N m applied, so it stays below the torque already holding the post. This is reasoned from the thread directions and the usual split of tightening torque between thread and head (medium confidence), not measured. Undoing a lug drags the post toward loosening, so the post may turn then. The two middle output posts then need a holding tool of about 40 reach, or the rear breakout taken out first. The parts list gives 10 for the post length, and `core_access.py` keeps 14 as before, which leaves more room below the post than the post needs.

**Cables** (`lower/routes.py`; modelled by `fit.py` as `chassis_e_cables`; checked by `lower/route_check.py`). Each cable is a centre line. Fixed bends are at 2 × the cable's outer diameter (D41): 8 AWG at 13, 10 AWG at 10.6, 12 AWG at 7.6, the link bundle at 12 and GH leads at 2.5. Each lug or plug keeps a straight run past its barrel and heat-shrink before the first bend: 26 for 8 AWG and 22 for 10 AWG. The check tests each cable against every body and the core's underside parts, and against the other cables. Lengths run from the post or plug to the far end:

| Cable | Before: 5 × OD | Now: 2 × OD | Route now |
|---|---|---|---|
| battery − (8 AWG) | 279 to the dock | 209 to the pack tab | lug toward the board's left edge, along the left wall (y 61.5), up through the deck at the left pack's inner B tab |
| battery + (8 AWG) | 261 to the dock | 264 to the deck, 322 to the tab | lug −x, diagonally to the right channel, back past the link plug, up behind the booster (x −110), then forward in the dock's upper layer to the right pack's inner B tab |
| series jumper (8 AWG) | not modelled | 184 | from the left pack's outer B+ tab to the right pack's outer B− tab, in the dock's lower layer under battery + |
| out +, −, −2 rear (10 AWG) | 38 each | 36 each | straight −x to the rear breakout's face |
| out + front | 215 | 165 | lanes y 0, −10 and −20 under the board, between the BAT− and BAT+ posts, to the front breakout's face |
| out − front | 145 | 155 | as above |
| out −2 front | 148 | 148 | as above |
| link (2 × 16 AWG + GH5) | 284, ended over PDN2 | 324 to the plug, provisional | wires turn at once (4.6) clear of the rear breakout, right channel to x −20, inboard under the board (y −50) clear of the right-edge plugs, up at x 64, over to PDN2's top plug |
| brake (2 × 12 AWG) | 204 | 198 | slanting up before the front breakout, through the end wall's grommet, slanting down to the resistor land |
| pack mid (GH4) | not modelled | 290 | from the right pack's J tabs with battery +, down behind the booster, in the GH lane to J_BAT_MID |
| E-stop (GH3), power button (GH2) | not modelled | 183, 206 | from the right-edge plugs up into one taped GH lane over the plugs (y −61.5, z −17.5..−23.1), up in front of PDN2, across under the tongue |
| computer (USB-C) | not modelled | 70 | logic board bank-2 port, right-angle plug, to the Orange Pi |
| camera ribbons (2 FFC) | not modelled | 298, 285 | under the floor slot, up between the front cans, through the end wall's ribbon slot, under the logic board to the Orange Pi |

The "before" lengths are the 2026-12-06 routes plus the 26 or 22 lug run they started past, so they are comparable to the new ones.

Only battery − gains from the tighter bends. It is 70 shorter, which saves about 10 mV and 0.75 W at 72 A (8 AWG, 2.06 mΩ/m). Battery + is set by the obstacles, not by the bends. PDN2 and the booster fill the right side from z −15 to 49 between x −98 and 46, so the lead has to go behind the booster. The 57 inside the dock is the run to the pack's contact block, which the old route did not reach. All three 8 AWG pieces together come to 715, which drops about 106 mV and dissipates about 7.6 W at 72 A.

## Fit-out (packs, controls, camera, cable ends)

`fit.py` places the purchased and small parts with their cables. It runs from `gen.py` and writes `chassis_e_pack`, `chassis_e_sled`, `chassis_e_controls`, `chassis_e_camera` and `chassis_e_cables`. The dock, lid, belly, nose, deck, spine, floor and front tunnel end carry the matching seats and openings. "Assumed" marks a size that is not measured.

- **Packs:** two M18 FORGE 8.0 packs, upside down. Their sizes come from electronics/M18-DIMENSIONS.md. The hump and head lengths are photo-scaled, so confidence is low.
- **Sleds:** each pack sits on a sled of two printed L rails (PETG-CF or ASA, printed on end) with the latch pockets cut in their inner faces. Each rail is held by 2 M4 × 16 (ISO 4762) in slotted counterbores (±1 for the latch) into M4 heat-set inserts in the dock pads. This departs from the body's no-insert rule because the outer rails stand past the deck edge with no metal under them, and all four rails use the same fixing.
- **Contact blocks:** a generic 4-pin M18 terminal block under each pack head (Amazon B0FM61LMCD, about 32 × 27 × 26). Its shape is assumed. The blade order is B−, J2, C, J1, B+ (medium confidence), and B+ is on each pack's +y side.
- **Pack wiring:** battery − leaves the left pack's inner B− tab and battery + leaves the right pack's inner B+ tab. The series jumper joins the two outer tabs. The leads run in grooves open on the dock's underside, which the deck closes.
- **E-stop:** Schneider Electric XB5AS8442 (Harmony XB5, 22 mm, red 40 mushroom, turn to release, 1 NC). It is listed by Zoro, Mouser and DigiKey; stock was not checked. It sits on the deck tongue at x −20 (3.175 panel, inside its 1–6 range). Its head stands 8 to 24 above the roof, through a Ø41.6 lid opening. From above or behind, it is the highest point between the packs and the brow, so it is quick to reach. Hands lifting the robot by its sides or ends do not pass over it. The body behind the panel is taken as 42 × 32 × 46 (assumed), with its long side fore-aft so that it clears the T-track trough walls by 4.1.
- **Power button:** a 16 mm momentary vandal-resistant button, 1 NO, flat stainless face. Several makers sell it on Amazon, and McMaster-Carr lists vandal-resistant pushbuttons; its dimensions are unverified. It sits on the tongue at x 16, with its face 3 below the roof in a Ø21 opening, so a palm on the lid does not press it.
- **Master and arm switches:** these stay on the core (SW_ONBOARD_MASTER_PWR at x 11, SW_ONBOARD_ARM at x 32). They are reached with a small tool through two 14 × 4 slots in the right belly flank at z −30.5..−26.5.
- **Camera:** a Waveshare IMX219-83 stereo camera (85 × 24, sensors 60 apart) stands in two printed slots in the nose's front wall, with no screws. It comes off with the nose. Its two ribbons rise through a 6 × 44 floor slot behind it.
- **Cable ends now modelled:** the pack tabs, the right-edge GH plugs and their cable plugs, the core link plugs, PDN2's link plug (XT30 2+2, mating up at x 34.2), the logic and Orange Pi USB plugs, and the camera's FFC sockets (assumed). The breakouts' input posts are not landed (open items).

## Changes from the small-body layout (and why)

- **Packs raised 5.2** (underside z 57.1). They now sit on the deck plus the 4.675 dock tray; the layout's 51.9 overlapped the deck.
- **Camera reserve moved 5.8 forward** (x 174.3..192.3) so it clears the floor sheet.
- **PDN2, now 100 × 64, upright.** Its position follows from the board, not from the lid:
  - Its bottom stays at z −15.1, so the fin band still covers the booster fan's 60 mm face (z −11..49). The fin channel has not moved and the fan pocket is unchanged.
  - Its top is at 48.9, below the split. Its front edge is 1 mm behind the logic board (x 46), because its top is above the logic PCB underside. Its rear edge is then at x −54, 8 mm ahead of the booster face, which leaves room for the shroud.
  - The five plugs mate upward and have 24.7 mm to the lid ceiling, which is room for XT30 grip and cable bends. Plug service is with the lid off.
- **Core C_PROT_DAMP** (330 µF, Ø12.5 × 25) sits at body (−45, −34.5) by the checked mapping (Core).
  - It hangs 4.5 below the other core parts, to z −50.3, which is 0.2 above the belly-fan frame.
  - It passes through the floor's link-fuse window.
  - It is modelled as `CoreCap` in both board sets.
- **The rear closure is dropped.** The region behind the rear frame holds the stop bar, the hip ears and the carrier fingers. The channel ahead of it is closed by the belly, deck, rear tunnel end and dock.
- **Belly pod → belly.** The lower body deepens to z −83.7 with the 120 fan inside; the belly (with both flanks) and the nose hang from the floor sheet on M3 × 30 from below (heads seated at z −78, 2.5 of thread, about 5 turns, in the 3.175 sheet: enough for skin loads, short of full screw strength). The fan sits on four corner seats in the belly with pins in its holes and is held against the floor sheet by the belly; it has no screws of its own (0 to about 0.3 of play from print tolerance; a 0.5 foam pad on its top takes that up if it rattles).
- **Belly flank tongues.** Each flank's top edge carries a 2 × 2 tongue standing 0.4 inside the lid wall and in a groove under the dock tray, so the flank tops cannot spring outward; the belly slides down out of them. The right tongue skips PDN2 and the booster bracket, which stand 1.1 inside the flank there. The deck is narrowed to |y| 64.8 to clear the tongues.
- **PDN2 booster fan in a bracket** *(superseded 2026-12-07 by the PDN2 unit, below)*. The fan's pocket was moulded into the tub; with the flank now leaving downward, a small printed bracket hung under the deck (2 M3 × 10, fitted on the bench) carries it: rear cheek, ledge and front cheek, each bored for the air. The fan slides in from the right with the belly off; the belly flank keeps it there.
- **PDN2 unit: board, machined heatsink and fan (2026-12-07)** *(superseded later on 2026-12-07 by "PDN2 bare on a printed carrier", below; the part files are in `parts/superseded/`)*. Owner: "can you configure the PCB so that it can be mounted to a CNC heatsink and a 60mm fan can be mounted to that assembly?" Design, thermal numbers and reasons: `electronics/layout/pdn2/heatsink/README.md`.
  - Parts: `parts/pdn2_heatsink.json` (6061, 100.5 × 64.3 × 19, 163 g, 11 slots cut by a Ø3 end mill) and `parts/pdn2_fan_adapter.json` (printed plenum, 9.7 g), both generated by `scratch/pdn2_heatsink/gen.py` and placed in `frames/E.json` with the board-frame matrix (x = 46 − X, y = −47 − Z, z = 48.875 − Y). The fan stays at the air study's position; the booster bracket went to `parts/superseded/`.
  - Retention: the unit hangs from an ear of the deck sheet (x −59.35..−24, y −64.8..−48) on two M3 × 8 into the heatsink's top rail (x −52 and −30, y −58), from above with the lid off. The front end is a cantilever (bottom 1 mm above the core); check it for rattle on the first build.
  - Airflow: the right flank is plain over the fins (x −54.5..46) and closes the channels 1.6 beyond the fin tips; its louvre field now runs x 49..110, ahead of the fin outlet, where the fin air and bay air leave. The left field is unchanged.
  - Service: lid off, unplug the five PDN2 plugs and the fan at logic FAN 2, remove the two ear screws, belly off, slide the unit out along −y (checked clear; 0.05 to the deck underside it slides along).
  - Checks (fastcheck on `asm_lite_E_e`, `checks/fastcheck-*-asm_lite_E_e-hs.json`, `-belly-hs`, `-lid-hs`, `-pdn2unit-out`, `-hang_*`): no new overlaps; the belly drop and lid lift unchanged; the ear screws free from above with the lid off. The link plug's lid conflict is on the parts side and unchanged.
  - Assembly order: the unit is built on the bench (board on the heatsink, adapter, fan) and goes in from the right with the belly off, after the deck; it replaces the booster bracket sub-assembly (same 2 M3 × 10, at the adapter), and adds 2 M3 × 8 at the ear.
- **Shoulders: exposed actuators.** The roll cans stay outside the skin (Form, above), so **every leg slides out with all the skin on**; no shoulder piece comes off for a leg.
- **Lid/brow split kept, at x = e_fo with the 0.8 reveal**, on a flat plane:
  - The lid lifts for board and plug service without disconnecting the L2 or its cable.
  - The L2 load goes into the front-frame post through the brow's root, not through the M3 lid-to-spine joint. The root is a 6 mm bulkhead closing the neck, on 2 M4 × 12 into the post's middle taps (y ±4, z 57), driven with a 3 mm hex driver about 150 long through a slot in the collar's seat disc, L2 off. Strength check and the reasons (an open root bent the neck's bottom wall across the layers; the earlier 4 bolts could not be reached): `neck/`.
  - The brow prints best lip-down along the L2 axis; joined to the lid it would print badly in any orientation.
- **Head.** The collar lip top sits 12 below the roof (`e_head_drop`); the L2 seat follows from it at the 15° pitch.
- **Outlets are louvre fields**, not windows (`split.louvre_band`): slots running along x that climb 45° inward through the wall, 1.8 tall at a 3.5 pitch, on a land recessed 0.5 with R3 corners and ribs every 28. No horizontal or downward line of sight passes through, so the boards do not show. Open area normal to the flow is 36 % of the slotted area (the study's windows with ribs and insect mesh were 54 %).
  - Belly flanks: one field per flank, x −56..110, z −14..47, covering the study's flank windows: 3,375 mm² open per side, 6,750 in all against the study's 6,589.
  - Lid: a two-row band per flank just above the split (x 50..155, z 54.6..60), level with the logic top-face air (PCB top 48.4, part tops 60.9): 252 mm² open per side, 504 in all against the study's 497 for the logic top. This replaces the front-face windows (the face beside the neck root is too small) and the leg slots.
  - Louvres have a lower discharge coefficient than plain windows; the areas match the study, the flow resistance is somewhat higher (not re-run).

## DFMA count (E, after the lower-body split)

Before = the exposed-actuator split with one tub; after = the lower body split by removal direction (Split, above).

| | Before | After |
|---|---|---|
| Fabricated metal | 5: 2 CNC frames, floor (laser), deck (laser, 2 bends), spine (bar, sawn and drilled) | 5: same; spine cut from 1/4 plate with the floor and deck |
| Printed | 6: lid, brow, tub, belly, nose, dock | 8: lid, brow, dock, belly (with the flanks), nose, 2 tunnel ends, booster bracket; fit-out: + 4 sled rails |
| Purchased | 2 T-tracks, 3 fans, inlet filter, 10 Ø4 dowels | same, + 8 M3 × 22 F-F aluminium core standoffs (the core's own mounting holes); fit-out: 2 contact blocks, E-stop, power button, camera, 8 M4 heat-set inserts |
| Skin screws | 56 in 3 variants | 52 in 3 variants (+ the L2's own 4 M3) |
| Fan screws | belly fan 4 (through the belly posts) | 0 (fan captured by the belly) |
| Printed pieces needing support | brow (inside the L2 bore), tub (inside the can tunnels) | brow (inside the L2 bore), belly (its flanks' rear seam faces), nose (two post faces): all hidden |
| Pieces off to remove a leg | none | none |
| Pieces off to remove the lower body | all four legs, then the tub (8 screws) | the belly: 4 screws, one move down, legs on |
| Pieces off to reach the core's plugs from below | not reachable (floor strips over the posts; link plug against the tub wall) | belly (4 screws), nose (4) if the front is wanted |

The two extra printed pieces are what the removal directions cost: the tunnels must stay fixed (each wraps a can) and the flanks must leave downward, so they cannot be one piece; and the booster fan's pocket cannot stay in a flank that drops away. Merging the booster bracket into the rear tunnel end was weighed: the arm would cross the cable column behind the booster (battery + and the link), so it stays separate.

**Screws after:**

| Variant | Count | Joints |
|---|---|---|
| M4 × 12 | 22 | frame–floor 8, front post–spine 4, rear frame–deck 4, tongue–spine 4, brow root 2 (the post's outer brow taps, y ±16, are unused) |
| M3 × 10 | 18 | lid–spine 4, tracks 8, tunnel ends 4, booster bracket 2 |
| M3 × 30 | 10 | belly 4, nose 4, dock 2 |
| M4 × 16 | 8 | sled rails into the dock's heat-set inserts (fit-out) |

**Assembly operations (after), 11 stages and one bench sub-assembly:** frames + floor (8 M4, 4 dowels); tunnel ends (4 M3); deck (4 M4, 2 dowels), with the booster bracket screwed under it on the bench (2 M3); boards and fans (core on 8 standoffs, booster fan slid into its bracket); spine (8 M4, 4 dowels); belly with fan (4 M3); nose with camera (4 M3); tracks onto the lid (8 M3) and the lid (4 M3); brow and L2 (2 M4 + 4 M3); dock (2 M3), with the sled rails (8 M4 into inserts) and contact blocks fitted and the pack leads laid in its grooves on the bench; packs (tool-less). The E-stop and power button go into the deck tongue with the deck, before the spine. Dowel holes in the sheets and the spine are reamed through the frames at first assembly.

**Mass: about 2.10 kg (PLA for the printed pieces).**
- Metal about 1,070 g: front frame 249, rear frame 231, floor 300, deck about 148, spine about 139.
- Tracks 98 g.
- Printed 946 g (PLA; ASA 816): lid 139, brow 173 (ASA 149, with the root bulkhead), dock 131, belly 288 (now with the flanks), nose 56, tunnel ends 72 + 74, booster bracket 13.

**DFMA options weighed (metal):**

| Option | Verdict | Reason |
|---|---|---|
| Spine from 1/4 × 1.5 in bar | Superseded by plate | A bar saves the profile cut but leaves square corners and 10 hand-drilled holes; cut from 1/4 plate in the floor and deck order it gets R 3.5 corners and programmed holes for about the same price. Width 38.1 kept (lateral stiffness is what the chord needs) |
| End frame as laser-cut and bent sheet | Rejected | The frame is the hip mating face: hip taps with sleeve counterbores and the roll-stop bar need the 13 thickness for thread depth and bearing; a sheet frame needs a doubler or nuts, adding pieces |
| End frame 2D (waterjet profile from plate, stop bar bolted on) | Not now | Saves CNC setups, adds a stop block and 2 screws per frame; worth quoting against CNC at volume |
| One common frame | Rejected as one part; shared program kept | A front-style post on the rear frame hits the packs; a rear-style frame at the front needs a 12 spacer under the spine (a piece) |
| Floor and deck merged | Rejected | The web joining them (100 tall at the rear frame) would cross the rear roll cans (y ±68, r 44) and the frame's lead reliefs; outside the frame is the hip |
| A skin piece doing structure | Not for the chords | Printed PLA/ASA is about 20× less stiff than 6061 and creeps; the skin already locates (lid carries the tracks, dock is the pack tray, belly carries the fan, brow carries the L2) |
| 4-M4 friction torsion joint | **2 Ø4 dowels per joint** | Cheapest fix that holds the moment in bearing; reamed through the frame at assembly, no tolerance stack |

**Rough cost per part (qty 2–5, online quote services, low confidence, not quoted):**

| Part | Process | Each |
|---|---|---|
| End frame (×2) | CNC 6061, 3 setups | $90–180 (CNC); a 2D waterjet + drill version about $60–80 plus the stop block |
| Floor | Laser 1/8 6061, tapped holes | $30–45 |
| Deck | Laser 1/8 6061, 2 bends, tapped holes | $30–45 |
| Spine | 1/4 6061 plate, laser or waterjet, tap | about $20–30 in the same order as the floor and deck |
| Printed set | H2D, about 0.94 kg | about $20 of filament, about 21 h of printing |
| Dowels | ISO 8734 Ø4 | a pack, about $10–15 |

**Walls and cutters.**
- The printed skin is 2.4; minimum wall 2.0 on the fan-pocket ribs.
- No undercuts. Each opening is a straight through-cut along X, Y or Z, or a pocket open to the print or parting face. The lid's track troughs end in a 45° face so they print without support.
## Printability (Bambu H2D, single nozzle 325 × 320 × 325)

Measured on the built pieces by `forms/print_pieces.py` (results in `forms/printability_pieces.json`). Mass is the solid shell at PLA 1.24, PETG 1.27, ASA 1.07 g/cm³; hours are at 10 mm³/s, an estimate (slicer times will differ). "Visible" means on the outer form.

| Piece | Orientation | Extent (mm) | Support | Stair-stepping at 0.2 | Mass PLA / ASA (g) | Hours |
|---|---|---|---|---|---|---|
| Lid | on end, front face down | 140 × 33 × 229 | none (trough ends and boss gussets at 45°; louvre slots run along the build axis) | none visible: the section is in the layer plane | 139 / 120 | 3.1 |
| Tunnel end (×2) | on end, the end wall's inboard face down | 140 × 99 × 42 | none (0.3 cm² hidden) | none | 72 + 74 / 63 + 63 | 1.6 each |
| Dock | on end, front face down | 140 × 31 × 136 | none (boss undersides, hidden) | none | 131 / 113 | 2.9 |
| Brow | collar lip face down, along the L2 axis | 137 × 87 × 161 | inside the L2 bore under the seat disc (about 50 cm², covered by the L2) | none | 173 / 149 | 3.6 |
| Belly | on end, rear face down (290 tall) | 140 × 138 × 290 | hidden: each flank's rear seam face (2.4 × 100, it starts over air at x −116.45) and post and seat undersides, about 35 cm²; 0.7 cm² touches the outer edge of those seam faces | 0.2 cm² | 288 / 248 | 6.5 |
| Nose | on end, front face down | 140 × 35 × 57 | hidden: the two plain posts just behind the camera and the 10 tall end faces of the rear pair's gussets, which stop 0.5 short of the camera | none | 55 / 48 | 1.2 |
| Booster bracket | on its side, every plate a wall | 63 × 38 × 62 | none (the fan bores' crowns bridge) | none | 13 / 11 | 0.3 |

**Why it prints well.** The exposed-actuator skin has a constant section along x over most of its length, so four pieces stand on end with the section in the layer plane: the outer curves are drawn by the nozzle, not stepped by layers, and nothing visible faces down. The split planes are the bed faces. The brow is the one piece whose form turns through the print axis; lip-down puts its only downward face inside the L2 bore.

**Brow seat.** The seat disc is an L2 datum. Print its support with a breakaway interface (the H2D's second nozzle, e.g. PETG support under PLA or the matching support material) and check the seat flat after removal; if it is not, face it with a file or print the seat with three raised 0.5 pads. Root-down printing instead leaves about 42 cm² of support scar on the visible chin.

**Warping.**
- PLA: low risk for all pieces.
- PETG: low; the belly (290 tall on end) wants a brim.
- ASA: moderate for the tall on-end pieces; print in the closed, heated chamber with a brim. The on-end pieces (lid 229 tall on 14 cm², belly 290 on 22 cm²) need a brim or mouse ears mainly for stability, not warp.
- Creep: the skin carries no structural load, and every screw clamps printed material against metal over a counterbore land, so creep only relaxes skin-screw preload; recheck after the first warm runs.

**How screws are held.** No heat-set inserts: every skin screw goes into a tap in the metal (spine, floor, deck, front-frame post) or into the L2's own threads. The printed side has a through hole (3.4 / 4.5) and a counterbore on a flat land.

**Post-processing.** Remove the brow bore support; clear the elephant's foot on the bed faces (they are the reveal faces); deburr holes; optional light sanding of seam lines on the light pieces.

**Total:** about 0.93 kg PLA (0.81 kg ASA), about 21 h of printing, 7 plates (the two tunnel ends and the bracket share one); supports only on hidden faces (brow bore, belly seam faces, nose posts).

## Open items and limits

- **PDN2's link plug has no room under the lid.** The XT30 (2+2) and GH5 on PDN2's top edge mate upward at z 48.9, under the right T-track trough (floor at 63.9). That leaves 15, where a plug and its cable need about 35. The link route is drawn to the plug and passes through the trough, and the lid cannot go on as designed. A plug on PDN2's lower or rear edge would let the link stay below the plate; that is a board change, so it is left to the owner.
- **Right channel is crowded.** The channel between the core edge (y −58) and the belly flank's inner louvre slats (|y| 65.2) carries battery +, the link (to x −20) and the three GH leads. Each GH lead turns up at its plug back (y −64) and reaches y −66. As the belly drops, its slats pass the GH4's turn at J_BAT_MID (x 52) with 0.8 overlap; the GH2 and GH3 turns clear. The wire is thin, so the slats brush it rather than jam. Leaving out the flank slats over x 47..57, z −32..−20 removes the contact.
- **Breakout input posts not landed.** At the rear, the three 10 AWG leads have 25 between the core's output posts and the breakout's post column. That is room for one riser after a 22 lug run and a 10.6 bend, and the column's order is reversed, so the leads must cross. At the front, each lug tongue lies in the breakout's face. The top post (MINUS_2, z 15.2) can take its lug only toward +y, because the logic sink fan blocks −y and the post below blocks −z, so that lead crosses the other two. Both leads end at the breakout faces for now.
- **Middle output posts can't be held with a spanner** (Spanner, above). Only a socket is needed to fit the lugs. To undo them without turning the posts, take the rear breakout out first or use a holding tool of about 40 reach.
- **Assumed sizes:** the contact block's shape, the E-stop body behind the panel, the camera's FFC sockets and the Orange Pi's USB-C and camera port positions. Check each at the fit test.
- **F_AUX puller.** The damping capacitor stands 1.2 mm from F_AUX's broad face over the fuse's middle; a puller grips the fuse's outer 6 mm. Fine for a narrow-jaw puller; a board-side note, not a body change.
- **Louvre flow resistance.** Louvre open areas match the air study's (flank 6,750 against 6,589 mm²; logic top 504 against 497), but 45° slots discharge less freely than the study's ribbed windows; the air model has not been re-run with them.
- **Brow seat support.** The L2 seat disc inside the bore is printed on support (Printability). Verify flatness on the first print.
- **Dock print face is not marked** in its part file (the kernel refused the pick on the on-end face); its print orientation is in the part notes.
- **Joint slip.** The dowel answer rests on a hand estimate (Structure); an FE run or a twist test should confirm it.
- **Arch-liner variant (A)** is kept at form stage only; it is not split.
- **Colour.** Render colours only separate the pieces for review; there is no colour decision to make. `renders/chassisE_colour_*.png` are two render palettes, not options.
- **Fillet picks are numbers taken at the default parameters** in a few places; a large parameter edit may need them re-read.

## Review gate (2026-12-07)

Assembly `build/asm_lite_E_e/tinfox.sc` (`TINFOX_ASM_TAG=e ./assemble.py --lite --frame=E all`, fastcheck cache `e2e2199e45edde7c`), checks by `checks/fastcheck.py` and the two core scripts in `lower/`, all run by `scratch/chassis_e/integration.sh`; results in `checks/fastcheck-*-asm_lite_E_e*.json`. The core outline is the committed one with rounded corners (R3, R2 at the corner by the link plug); it sits well inside the R 23 lower round, so it sets nothing in the body.

**Static:** no overlaps between body parts (the leg-internal carrier, retainer and RS06 fits are as in D; the fan sits in the belly's seats by design). Closest pairs: lid–T-track 0.15 (the track sits in its dado), belly–booster 0.175, end frame–lid 0.2.

**Sweep** of 698 kit poses: no non-adjacent contacts; the closest skin is 5.87 from any swept leg, above the 5 mm margin. Run on cache `af8559edcf51fcc4`, before the last nose change (gussets inside the nose bottom, away from every leg).

**Leg removal, all skin on, straight out along ±y after 1.5 off the frame:** FL, FR, RL, RR all clear, minimum 0.5 (roll housing past the end-frame face); the cans leave their tunnels with no contact. Same cache as the sweep.

**Service paths**, all with no overlap:

| Path | Minimum (mm) |
|---|---|
| Packs (rear 60, then up 150), each | 0.5 |
| Lid with its tracks, up 120 | 0.2 |
| Belly with its fan, down 170, all four legs on | 0.175 |
| Nose, down 120 | 0.5 |
| Brow, forward 60 (L2 with it) | 0.4 |
| Dock, up 120, packs off | 0.3 |

**Tool access** (straight Ø3.5 driver, 80 long): hip bolts 8 of 8; lid 12 of 12; tunnel-end foot screws 4 of 4; dock 2 of 2 with the packs off; belly 4 of 4 and nose 4 of 4 from below.

**Core from below, belly and nose off** (`lower/core_access.py`, `checks/fastcheck-core-access-asm_lite_E_e.json`): every post, fuse, switch, plug and the brake terminal clear; smallest margins F_AUX 0.4 (puller on its +y end, beyond the capacitor), J_BAT_MID latch 0.5, link plug 7.75 free withdrawal and 1.0 from the rear breakout as it drops.

**Thick cables** (`lower/route_check.py`, `checks/fastcheck-core-routes-asm_lite_E_e.json`): battery −/+, three rear and three front outputs, link and brake all routed with clearance; smallest battery+ 0.45 to the belly, link 0.5 to the rear breakout (bend about 2 × diameter there, Open items), out− front 0.81.

**Printability:** all eight pieces fit the H2D; supports only on hidden faces except about 0.7 cm² at the edge of the belly's seam faces (Printability).

**Views:**
- underside with the belly and nose off: `renders/chassisE_core_from_below.png` (3D, rendered before the PCB corner rounding) and `renders/chassisE_core_from_below_plan.png`;
- exploded lower body: `renders/chassisE_exploded_lower.png` (`forms/explode_lower.json`);
- the rounder lower half beside the previous body: `renders/chassisE_lower_round_vs_before_{q3front,side,front}.png`;
- current views `renders/chassisE_{side,top,front,q3front,q3rear,haunch,under}.png`.

### Fit-out round (packs, controls, camera, cable ends)

The fit-out round re-ran the checks it touches on fastcheck cache `9d4a7237ea8e5f5d` (143 bodies). The cables are included as bodies.

**Static:** the fit-out adds no new overlaps between solid parts. The one exception is the lid against PDN2's link plug (Open items). The cables touch only their own end items, the inside of the core envelope, and, for the link, the lid and the T-track (Open items).

**Leg removal** (cache `f3478e4301059c1d`): FL, FR, RL and RR clear, minimum 0.5.

**Service paths:**

| Path | Result |
|---|---|
| Packs, each | 0.25, no overlap |
| Dock with the sled rails and contact blocks | 0.3 |
| Nose with the camera | 0.3 |
| Lid | 0.2 to the end frame; it overlaps only the link and PDN2's link plug (Open items) |
| Belly | 0.175 to the core capacitor; one overlap, the GH4 lead's turn at J_BAT_MID (0.8, Open items) |

**Core from below** (`lower/core_access.py`): all ok, with each item's own plug and cables left out. The smallest margins are:
- J_MASTER_PWR fingertip, 0.31 to battery +;
- J_BAT_MID fingertip, 0.5;
- link plug, 7.75 withdrawal and 1.0 drop clearance.

**Cables** (`lower/route_check.py`): every cable is ok except the link. The closest pairs are battery + to the jumper 0.10, GH4 to GH3 0.20, GH3 to GH2 0.39, and the two FFCs 0.28.

**Spanner** (`lower/spanner_check.py`, `checks/fastcheck-spanner-asm_lite_E_e.json`): see Spanner on the posts.

**Views:** `renders/chassisE_fit_{q3rear,q3rear_open,controls,side,under,camera}.png`.

The exploded viewer is in `viewers/exploded/site/`.

## Fans

The fan set and the outlets are read from one place, `design-notes/chassis-ideas/small-body/fans_e.json`, which the air-path study wrote:
- `envelopes` gives each fan's size, centre, axis and flow.
- `outlets` gives the windows.

The generator makes these from it:
- `chassis_e_fans` holds one envelope per fan.
- A fan below the belly line gets 4 corner seats with pins at its hole pitch in the belly, which hold it against the floor sheet, and a slotted grille under its disc. The woven filter sits in the 5.8 plenum.
- The PDN2 fan no longer gets a bracket. Since 2026-12-07 it is not needed at all, because PDN2 runs bare ("PDN2 bare on a printed carrier"). Its envelope stays in `chassis_e_fans` until the air study is rerun without it.
- The flank outlets are the belly flanks' louvre fields (Changes).
- The lid outlets are the two front-face windows beside the neck root and the two slots per side over the cans (Changes).

The first entry is the 120 × 25 belly fan.

## PDN2 bare on a printed carrier (2026-12-07)

**No heatsink and no fan.** Tinfox carries no Jetson, so PDN2 runs bare. At Tinfox's worst 12 V load (7.34 A) the
high-side junction is 104.2 °C in still air at the 50.3 °C ceiling, against 125 °C (with the belly fan's bay
flow, 96.6 °C; 114.0 and 105.8 °C before the PDN2 loss-model correction of 2026-12-07). Model and table: `electronics/layout/pdn2/heatsink/README.md`, sections 0 and 7.

**What changed.**
- The machined heatsink and its fan adapter moved to `parts/superseded/`.
- `frames/E.json` places the new `parts/pdn2_carrier_e.json` with the heatsink's old matrix. It is generated by
  `scratch/pdn2_bare_e/gen.py`.
- The board is unchanged and stays where it was.

**The carrier.**
- One PETG or ASA print, 28 g, standing 6 to 18 mm behind the board, inside the old 19 mm fin space.
- Its top rail bears on the deck ear, with two M3 heat-set inserts for the existing two M3 × 8 ear screws.
- The rail, a tab and a front stile take the four H_MOUNT holes. Each hole has an M3 F-F hex standoff, 6 mm long.
  An M3 × 6 goes through the board into the standoff, and an M3 × 8 from outboard through a counterbore.
- The rest of the board's back face is open air.

**DFMA.**
- 1 made piece, plus 4 standoffs, 4 M3 × 6, 4 M3 × 8 and 2 inserts.
- 8 screws and 2 insert pressings, all on the bench.
- The ear screws are unchanged.
- Fitting the $4 SK 630 instead would add a drilled and tapped sink, 3 pad pieces, 12 washers and 8 more screws,
  and it would still need a printed hanger, for no thermal need.

**PDN2 fan (the booster envelope in `fans_e.json`, FAN 2): not needed.**
- With it the junction is about 3 K cooler.
- It, its tub pocket and the "right PDN2 window" outlet remain in the fan list until the air study is rerun
  without them. That is an open item.

**Checks** (`build/asm_lite_E_pdnb`, fastcheck, chord 0.05):
- Static: no new overlaps (31, as before). The carrier is 0.05 from the deck, where it bears; 0.68 from the GH2
  cable; 1.0 from the core and the logic board.
- With the belly off, the unit slides out along −y for 80 mm, clear.
- Both ear screws are reachable straight down with the lid off.

Renders: `scratch/pdn2_bare_e/renders/`.

## Cost variants: E-flat and E-cnc2 (2026-12-08)

The owner asked for a flat-plate alternative to the CNC frames and for the CNC frame "re-engineered ... much more cost effectively"; E stays the reference. Summary and owner decisions: `COST-VARIANTS.md`. Generator: `cost/gen_variants.py` (parts `chassis_ev_*`, frames `frames/E_FLAT.json`). Models and checks: `cost/torsion.py`, `cost/wall_fe.py`, `cost/twist_limit.py`, `cost/checks.py`.

**Twist.** Under torsion the floor and top chord bend sideways in opposite directions, so each end frame takes opposite moments about z at its foot and top and twists about z through the 45-wide column between the windows. With that, the deck tongue's Z-bend (a 38 × 3.175 strip twisting about z) and the joint springs, E twists 1.98° at 33.8 N·m (17.1 N·m/deg); the column's hand spring agrees with a 3D solid model within 5 %. The same model with every frame, joint and riser rigid gives 0.19°.

**Limit, about 2° (k ≥ 16–17 N·m/deg), low to medium confidence.** The failure it guards against is a structural mode in or just above the joint loops' band. With the legs on their roll servos (MJCF masses and inertias, stand pose) the twist mode is lowest at low gain; 40 Hz, twice the 20 Hz top of the band, at kp 20–50 N·m/rad needs 17.1–16.3 N·m/deg. At 2° the legs' roll resonance drops 4 % at kp 50 and 7 % at kp 100 (28 % at the RS06 ceiling, kp 500), and a foot moves 2.4 mm vertically.

**One part, two routes.** E's frame costs come from the integral stop bar (31 mm proud: a 45 mm block, about 78 % removed) and the blind features (a fourth setup from −X). The variants' walls are E's profile, hip interface and laps on 1/2 in 6061 plate (outer face the hip face, inner face 161.1), with the lead reliefs and the resistor taps through, and a printed stop block on two M4 × 30. E-flat cuts them by laser or waterjet (face holes tapped by the vendor; lap holes, dowels and sleeve seats made at first assembly); E-cnc2 mills them in three setups (+X, +Z, −Z). Twist 2.06°.

**Joints stay E's laps.** The chord-end moment about z (41–61 N·m at the case) lies in the chord's plane, so it is carried by a lap on the wall's edge: friction on four M4 plus two dowels. Worst pins: the spine lap, 2.0 kN each, 159 MPa pin shear, 89 MPa bearing, ligament shear-out 2.3×. A 1/8 in flange bent onto the wall's face carries it as plate bending at 110–400 MPa (yield 276), so that version (built, interference-clean) is kept only in `cost/superseded/`.

**Hip mount.** At twice the operating leg load (500 N normal, 300 N side, both legs of one end) the column between the hips bends out of plane at 18 MPa (front) and 13 MPa (rear); E at 13 mm: 17 and 13. Side-load couples: 14 MPa.

**Stop block** (PETG-CF, fin 12 × 60 in the 14-wide slot between the roll housings, E's lens head): 10.1 MPa at 590 N and 12.5 MPa at 735 N against 15 (margins 1.5 and 1.2). Printed standing on the fin's bottom face so the layers carry both bending directions; washers under the screw heads and light torque, since the plastic creeps under clamp load.

**Counts against E:** metal pieces 5 (same) plus 2 printed blocks; M4 in metal joints 24 (E 20; M4 × 30 is already in the leg's hardware); dowels 10 (same); metal 929 g against 1,029 g, plus about 70 g of blocks.

**Option, not built:** 3/4 in plate with the column kept 19.05 between the windows (post and foot faced to 12.7 from −X, window stepped to r 48.5 for the tunnel liners) gives 1.52°; one more setup, only worth it for stiff roll gains.

## Parameter table

Generated by `gen.py` from PARAMS (values in mm unless noted; angles in deg).

| Parameter | Expression | Value | Requirement / basis | Waits on |
|---|---|---|---|---|
| `e_dl` | `56.7 mm` | 56.70 | wheelbase stretch of the small-body layout: the boards between the roll cans need x +-119 (small-body README) |  |
| `e_hip_x` | `hip_px + e_dl/2` | 250.25 | front hip axis x; the legs keep their leg-frame parts |  |
| `e_fo` | `e_hip_x + hx0` | 173.80 | end-frame outer face (hip mating face, INTERFACES) |  |
| `e_fi` | `e_fo - frame_t` | 160.80 | end-frame inner face |  |
| `e_can_x0` | `e_hip_x - 129 mm` | 121.25 | RS06 roll-motor rear cap, inboard end of the roll can |  |
| `e_hw` | `70 mm` | 70.00 | half width of the skin (forms/masters.py HW): core 130/2 + 2.6 air + 2.4 skin; the exposed-actuator form keeps it over the whole body |  |
| `e_roof` | `76 mm` | 76.00 | flat roof: logic parts 60.9 + track boss 3 + dado 9.725 + skin 2.4 |  |
| `e_sheet` | `3.175 mm` | 3.17 | 1/8 in 6061 sheet: floor and rear deck |  |
| `e_belly` | `-50.5 mm` | -50.50 | belly outer face: core parts -45.825 - 1.5 air - sheet |  |
| `e_belly_in` | `e_belly + e_sheet` | -47.33 | floor sheet top |  |
| `e_skin` | `2.4 mm` | 2.40 | printed wall (soft, practice) |  |
| `e_shell_x` | `119 mm` | 119.00 | shell ends of the earlier parametric lower body (form reference for the lobe flare), 2.25 inboard of the roll cans (can_x0 121.25) |  |
| `e_zup` | `47 mm` | 47.00 | lid underside over the cans: can top 45.2 + 1.8 |  |
| `e_reveal` | `0.8 mm` | 0.80 | reveal between neighbouring printed pieces |  |
| `e_split_lo` | `e_belly_in - e_reveal/2` | -47.73 | lower split at the floor top: tunnel ends above, belly bottom and nose below; the tunnel ends' foot blocks land on the floor sheet |  |
| `e_shoulder_x` | `e_can_x0 - 2 mm` | 119.25 | start of the can tunnels (haunch openings), 2 inboard of the roll cans: the tunnel ends' walls close the body there |  |
| `e_tub_x` | `e_fi - 0.8 mm` | 160.00 | outer ends of the tunnel ends: the frame-band edge of the skin (forms/masters.py FI - 0.8) |  |
| `e_deck_hw` | `e_hw - e_skin - 2.8 mm` | 64.80 | rear deck half width: 0.4 inside the belly flank's top tongue (y 65.2..67.2), which drops past the deck edge when the belly comes off |  |
| `e_seat_z` | `e_belly - 30 mm + 2.5 mm` | -78.00 | head seat of the M3 x 30 screws from below (belly and nose): 2.5 of thread in the floor sheet, tip under its top face |  |
| `e_R1` | `9 mm` | 9.00 | primary perimeter round: roof shoulder, plan corners, lower body bottom edge, nose; 0.15-0.25 x local depth and the lid is 20 deep, so 9 keeps a flat flank band under the round (12 read as a pillow) |  |
| `e_R2` | `3.5 mm` | 3.50 | feature blends (collar lip, window and slot ends), internal milled corners: >= 3 for a 6 mm cutter |  |
| `e_R3` | `0.8 mm` | 0.80 | edge breaks on openings |  |
| `e_pack_x1` | `-56.35 mm` | -56.35 | pack front faces (two M18 FORGE 8.0, layout) |  |
| `e_pack_x0` | `e_pack_x1 - 134.6 mm` | -190.95 | pack rear faces |  |
| `e_deck_z0` | `frame_z1` | 49.25 | rear deck underside on the rear frame top land |  |
| `e_deck_z1` | `e_deck_z0 + e_sheet` | 52.42 | rear deck top |  |
| `e_split` | `e_deck_z0 + e_sheet` | 52.42 | upper split: lid and dock above, belly flanks and tunnel ends below, on one plane at the deck top, so every piece has one flat bed face (printability study); the lid and dock drop to the haunch openings over the shoulders |  |
| `e_dock_t` | `4.675 mm` | 4.67 | dock tray (receiver) thickness, as chassis D's twin receiver |  |
| `e_pack_z0` | `e_deck_z1 + e_dock_t` | 57.10 | pack underside on the dock tray |  |
| `e_spine_z0` | `61.4 mm` | 61.40 | spine underside: logic and PDN2 part tops 60.875 + 0.5 |  |
| `e_spine_t` | `6.35 mm` | 6.35 | 1/4 in 6061 plate |  |
| `e_spine_hy` | `19.05 mm` | 19.05 | spine half width: 1/4 x 1.5 in 6061 bar stock, cut to length and drilled (no profile cut); between the T-tracks (track edge |y| 22.5) |  |
| `e_post_hy` | `22 mm` | 22.00 | front-frame post half width (spine and brow joints) |  |
| `e_tongue_x0` | `-50 mm` | -50.00 | deck tongue riser, ahead of the pack front and the PDN2 start |  |
| `e_tongue_x1` | `46 mm` | 46.00 | deck tongue end: the tongue runs forward from the riser as the top chord and the panel of the E-stop and power button (3.175 sheet, inside the 1-6 mm clamping range of 22 mm operators, which the 6.35 spine is not), then laps 18 over the spine (four M4, two dowels) ahead of them |  |
| `e_spine_x0` | `e_tongue_x1 - 18 mm` | 28.00 | spine rear end: 18 of lap under the tongue, as before; the void under the tongue (x -47..28, |y| < 22, z 17..67) takes the E-stop and button bodies |  |
| `e_estop_x` | `-20 mm` | -20.00 | E-stop axis on the tongue: the body behind the panel (Schneider XB5AS8442, 42 fore-aft x 32 across, assumed envelope) clears the deck riser (x -46.8) by 5.8 and the T-track trough walls (|y| 20.1) by 4.1 |  |
| `e_pwr_x` | `16 mm` | 16.00 | power button axis on the tongue: its lid opening (21) keeps 4.7 of roof to the E-stop head's opening (41.6) |  |
| `e_ef_top` | `42.8 mm` | 42.80 | end-frame top edge outboard of the post: lead gate floor (chassis D) |  |
| `e_tub_fz` | `45.2 mm` | 45.20 | front tunnel end's wall top: logic PCB underside 46.775 - 1.5 |  |
| `e_lip_w` | `7 mm` | 7.00 | floor lip width of the earlier parametric lower body (kept for its generator; the split pieces do not use it) |  |
| `e_floor_hw` | `64 mm` | 64.00 | floor sheet half width: 3.6 inside the belly flank (inner face 67.6), so the belly drops past it |  |
| `e_fan_d` | `25 mm` | 25.00 | belly fan depth (NF-F12 industrialPPC-3000, 120 x 25; fans_e.json) | owner's yes on the 120 belly fan (fallback 2 x 60 would drop the belly line by 33 less) |
| `e_plenum` | `5.8 mm` | 5.80 | inlet plenum and woven filter under the belly fan (fans.json belly_z -83.7) | owner's yes on the belly fan |
| `e_bot_z` | `e_belly - e_fan_d - e_plenum - e_skin` | -83.70 | belly line: the body deepens by the belly fan (33.2) instead of gaining a pod | owner's yes on the belly fan |
| `e_bot_hw` | `66 mm` | 66.00 | belly-line half width: slight inward chamfer of the lower flank; the R1 bottom round must clear the fan corners (inner R9.6 holds the 120 fan corner at 7.6 from its centre) |  |
| `e_bar_r` | `700 mm` | 700.00 | lower-body flank: one large arc from (e_hw, split) to (e_bot_hw, belly line), a slight barrel (about 2 mm) on the dark sides; used by the earlier parametric lower body; the split pieces take their section from the master skin (forms/masters.py) |  |
| `e_bar_L` | `sqrt((e_bot_hw - e_hw)^2 + (e_bot_z - e_split)^2)` | 136.18 | flank arc chord |  |
| `e_bar_h` | `sqrt(e_bar_r^2 - (e_bar_L/2)^2)` | 696.68 | flank arc centre distance from the chord |  |
| `e_bar_cy` | `(e_hw + e_bot_hw)/2 + e_bar_h*(e_bot_z - e_split)/e_bar_L` | -628.38 | flank arc centre y (+y side) |  |
| `e_bar_cz` | `(e_split + e_bot_z)/2 - e_bar_h*(e_bot_hw - e_hw)/e_bar_L` | 4.83 | flank arc centre z |  |
| `e_trk_y` | `32 mm` | 32.00 | T-track centre lines (owner: flush track on a flat top) |  |
| `e_trk_x0` | `-49 mm` | -49.00 | track run ahead of the packs |  |
| `e_trk_x1` | `110 mm` | 110.00 | track run end |  |
| `e_trk_w` | `19.05 mm` | 19.05 | 3/4 in T-track |  |
| `e_trk_h` | `9.525 mm` | 9.53 | 3/8 in T-track |  |
| `e_dado_w` | `e_trk_w + 0.4 mm` | 19.45 | dado width |  |
| `e_dado_d` | `e_trk_h + 0.2 mm` | 9.72 | dado depth |  |
| `e_crown_r` | `400 mm` | 400.00 | roof crown radius across Y (section master; look, >= 350): 6 mm fall from the centre to the waist edge |  |
| `e_roof_c` | `e_roof + (e_trk_y + e_trk_w/2 + 1 mm)^2/(2*e_crown_r)` | 78.26 | crown apex: the crown passes through e_roof at the track spot faces' outer edges, so the flush tracks sit in planar spot faces at e_roof |  |
| `e_crn_zc` | `e_roof_c - e_crown_r` | -321.74 | crown arc centre z |  |
| `e_head_dx` | `126.5 mm` | 126.50 | L2 dome front ahead of the front hip axis | head position from the plans study (current: dome front 126.5 ahead of the front hip axis) |
| `e_l2_pitch` | `15 deg` | 0.26 | L2 axis pitched down | L2 mount pitch (study value 15 deg) |
| `e_l2_h` | `65 mm` | 65.00 | L2 overall height (lidars.json) |  |
| `e_l2_x` | `e_hip_x + e_head_dx - e_l2_h*cos(e_l2_pitch)` | 313.96 | L2 seat centre x |  |
| `e_col_r` | `43.5 mm` | 43.50 | collar outer radius: L2 base 37.5 + 3 air + 3 wall |  |
| `e_col_ri` | `40.5 mm` | 40.50 | collar bore: L2 base 37.5 + 3 air (L2 manual: leave air around it) |  |
| `e_col_s0` | `6 mm` | 6.00 | collar back disc thickness behind the seat |  |
| `e_col_s1` | `12 mm` | 12.00 | collar ring length ahead of the seat |  |
| `e_head_drop` | `12 mm` | 12.00 | collar lip top below the roof: the roof falls through the neck into the head (forms/masters.py HEAD_DROP) |  |
| `e_l2_z` | `e_roof - e_head_drop - e_col_r*cos(e_l2_pitch) + e_col_s1*sin(e_l2_pitch)` | 25.09 | L2 seat centre z: the collar ring's top at its lip sits e_head_drop under the roof (forms/masters.py l2_frame) |  |
| `e_lobe_hw` | `roll_y + 45.7 mm + 2 mm + e_skin` | 118.10 | shoulder shrouds over the roll drums: roll-housing rim r 45.7 about the roll axis + 2 air + skin; they stop at the end-frame faces, ahead of everything that rolls |  |
| `e_skirt_z` | `0 mm` | 0.00 | shoulder skirt lower edge: down to the drum axis, the drum's lower half shows below the shoulder. The skirts cover the drums' sides, so a leg slides out only after its shoulder piece is off (front: lid; rear: packs and dock); checked with the removal path |  |
| `e_flare_x0` | `e_shell_x - (e_lobe_hw + e_R1 + 1 mm - e_hw)*tan(30 deg)` | 85.46 | lobe S-flare start, so the flare (60 deg to the axis) ends at e_shell_x |  |
| `e_flare_x1` | `e_shell_x` | 119.00 | lobe S-flare end at the tub end: the whole flare lies below the lid, which stops at the split, so its round ends on the split face; the lobes run full width from e_shell_x over the drums |  |
| `e_lobe_r` | `e_lobe_hw - roll_y` | 50.10 | shoulder lobe outer radius about the roll axis: the lobes are shells concentric with the drums (rim 45.7 + 2 running gap + skin) |  |
| `e_flank_a` | `50 deg` | 0.87 | shoulder flank angle below horizontal (section master; look): tangent from the crown's R1 shoulder onto the drum-concentric lobe, so the shoulder wraps the drum over its upper 40 deg |  |
| `e_T_y` | `roll_y + e_lobe_r*sin(e_flank_a)` | 106.38 | flank-to-lobe tangent point y |  |
| `e_T_z` | `e_lobe_r*cos(e_flank_a)` | 32.20 | flank-to-lobe tangent point z |  |
| `e_plan_hw` | `e_lobe_hw + e_R1 + 1 mm` | 128.10 | plan master half width at the lobes: its R1 corners stay outside the section, so the section shapes the lobe sides and the plan only ends them |  |
| `e_plan_r` | `2*e_R1` | 18.00 | convex plan corners, and the shoulder of the rear (flat-topped) section where the flank turns 50 deg: twice the perimeter round, so R1 can run around and across them (equal radii degenerate) |  |
| `e_flare_r` | `40 mm` | 40.00 | S-flare radii (look; concave >= 1.5 R1) |  |
| `e_lobe_x1` | `e_fi - e_reveal` | 160.00 | lobe front face at the end-frame inner face (both ends): the concave root and the start of the nose taper then lie inside the lid, so the perimeter round runs along the nose sides and ends square on the lid/brow split |  |
| `e_root_r` | `1.5*e_R1` | 13.50 | concave root from the lobe front into the nose (>= 1.5 R1 so the perimeter round survives) |  |
| `e_nose_hw0` | `52 mm` | 52.00 | nose half width at the root (look: nearly the body width; front windows need the lobe face beside it) |  |
| `e_nose_x1` | `e_l2_x + 14 mm` | 327.96 | nose plan ends at the collar crest (x l2 + 14), so the roof runs into the collar top and stays behind the front lip; the L2 bore is cut back out after the union |  |
| `e_nose_hw1` | `22 mm` | 22.00 | nose half width at the collar: its R1 top corners then lie on the ring's outer surface (in-plane radius 43.6 against 43.5) |  |
| `e_brow_zb` | `e_split` | 52.42 | nose underside over the hip-pitch motors: motor top 47 + 9 at stand; at roll 44 the motor top edge sweeps the line z = |y| - 1.6, 6+ under the nose corner |  |
| `e_cam_l` | `18 mm` | 18.00 | camera reserve depth |  |
| `e_cam_x0` | `e_fo - e_skin - 1 mm - e_cam_l` | 152.40 | stereo camera rear: the camera sits in the nose behind its front wall (1 air), under the floor sheet | stereo camera choice (reserve 85 x 24 x 18) |
| `e_cam_hy` | `42.5 mm` | 42.50 | camera reserve half width | stereo camera choice |
| `e_cam_z0` | `-74.8 mm` | -74.80 | camera reserve bottom | stereo camera choice |
| `e_cam_z1` | `-50.8 mm` | -50.80 | camera reserve top (24 tall, under the floor) |  |
| `e_nose_x0` | `e_shoulder_x - e_skin` | 116.85 | belly/nose split, on the front tunnel end's inner face: the belly (bottom from the rear face, flanks between the tunnel ends) is 290.6 long and prints on end (H2D 325); the nose is the bottom under the front tunnel end and frame |  |
| `e_nose_hw` | `e_cam_hy + 0.5 mm + e_skin` | 45.40 | nose half width |  |
| `e_core_l` | `130 mm` | 130.00 | core power board along body x (board x 0..130 -> body x 65..-65; scratch/chassis_e/lower/core_map.py) | PDN2/core merge decision (then drop the PDN2 envelope: chassis_e_boards_merged) |
| `e_core_w` | `116 mm` | 116.00 | core power board along body y (board y 0..116 -> body y 58..-58) |  |
| `e_core_z0` | `e_belly_in + 1.5 mm` | -45.83 | core face-down parts bottom |  |
| `e_core_top` | `e_core_z0 + 29.7 mm` | -16.13 | core plate top (parts 20.5 + PCB 1.6 + gap 6 + plate 1.6) |  |
| `e_pdn2_y0` | `-66 mm` | -66.00 | PDN2 outboard face of its envelope, 1.6 inside the belly flank (67.6); since 2026-12-07 the bare board's carrier (parts/pdn2_carrier_e.json) stands in Z 6..18 of the old 19 mm fin space, the rest is air |  |
| `e_pdn2_d` | `41 mm` | 41.00 | PDN2 depth: parts 20.5 + PCB 1.6 + 19 behind the board (was the machined heatsink, now parts/superseded/; the bare board's standoffs and carrier use 18 of it and the open gap is the board's back-face air path, electronics/layout/pdn2/heatsink/README.md sections 0 and 7) |  |
| `e_pdn2_h` | `64 mm` | 64.00 | PDN2 height on edge: 100 x 64 board (pdn2.kicad_pcb, 2026-12-07 re-placement) |  |
| `e_pdn2_z0` | `-15.125 mm` | -15.12 | PDN2 bottom edge: kept where it was so the fin band covers the booster's 60 face (z -11..49); the top (48.9) is now under the split and 2 under the logic PCB |  |
| `e_logic_x0` | `47 mm` | 47.00 | logic board rear | logic board layout |
| `e_logic_l` | `112 mm` | 112.00 | logic board length | logic board layout |
| `e_logic_hw` | `55 mm` | 55.00 | logic board half width | logic board layout |
| `e_logic_z0` | `46.775 mm` | 46.77 | logic PCB underside: 1.5 over the front roll can |  |
| `e_pdn2_l` | `100 mm` | 100.00 | PDN2 board length (100 x 64) | PDN2/core merge decision (drop the envelope if merged) |
| `e_pdn2_x0` | `e_logic_x0 - 1 mm - e_pdn2_l` | -54.00 | PDN2 rear edge: front edge 1 behind the logic board (the PDN2 top at 48.9 is above the logic PCB underside 46.8, so they must not overlap in x); 7.5 ahead of the booster fan face (x -62) for the shroud |  |
| `e_pdn2_plug` | `e_roof - e_skin - (e_pdn2_z0 + e_pdn2_h)` | 24.72 | room above the PDN2 top edge for the five upward plugs (XT30 x 3, GH x 2) and their cable bends, to the lid ceiling near |y| 45..66; the lid comes off for plug service |  |
| `e_cap_x` | `-42.5 mm` | -42.50 | core C_PROT_DAMP (330 uF, 12.5 x 25) at board (107.5, 92.5): body x = 65 - board x, body y = 58 - board y (lower/core_map.py, checked against the layout); it hangs 25 below the PCB, 4.5 below the other core parts | core layout (C_PROT_DAMP position) |
| `e_cap_y` | `-34.5 mm` | -34.50 | see e_cap_x | core layout |
| `e_cap_d` | `12.5 mm` | 12.50 | C_PROT_DAMP can diameter |  |
| `e_cap_z0` | `e_core_z0 + 20.5 mm - 25 mm` | -50.33 | C_PROT_DAMP bottom: PCB underside -25.3 minus 25 = -50.3; passes through the floor's link-fuse window and sits 0.2 over the belly fan frame top (-50.5) |  |

Fan set and outlets: `design-notes/chassis-ideas/small-body/fans_e.json` (envelopes: Belly fan, PDN2 booster, Logic sink fan); waits on the owner's yes to the belly fan and on the air-path study.
