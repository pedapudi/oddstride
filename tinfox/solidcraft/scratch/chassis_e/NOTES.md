# Chassis E: small body, symmetric shoulder extension

Working method: the elegant-part-design skill (invoked), applied to every exterior piece.

## Form (current: one master skin, exposed actuators, split afterwards)

The earlier two rounds (blocky extrusions, then section-swept lobes that wrapped the roll drums) are kept in `superseded/NOTES_round2.md.old`.

**One master form, split afterwards.** `forms/masters.py` holds the side, plan and section master curves (lines and cubic Béziers, the same curves in SolidCraft and in Python). `forms/skin.py` lofts one skin from them: the body on 7 rails through 4 sections, and the neck from a root sharing the body's roof and upper shoulder to a D-section on the L2 collar. `split.py` makes every printed piece from that skin by flat cuts, so the pieces cannot drift apart in form.

**Exposed actuators (owner: "evaluate if it gets simpler if the actuators are more exposed").** The body side runs straight at the 70 half width past the roll cans; it does not swell over them. Each can passes through a haunch opening (can radius 44.11 + 1.1) in the lid (front) or the dock (rear) and stays outside the skin. Compared with the arch-liner variant (A), the exposed variant (X) has the same pieces, screws and leg-removal steps; it is 9.5 narrower per side over the front shoulders (plan |y| 70 against 79.5), and its pieces have a constant section along x, which is what lets the lid, dock, belly and nose print on end with no support. A is kept at form stage (`CHASSIS_E_FORM=arch`).

**Form datums and language.**
- Flat roof at z 76 (logic parts + track + skin), flat band |y| ≤ 46 carrying the flush T-tracks.
- Waist widest at z 54, a shoulder under-curve tucking to the straight lower side at z 10, the lower side straight to z −48, and the belly rising to both hips.
- The roof falls 12 through the neck into the head (no saddle); the collar is pitched 15° with the L2.
- Light pieces: lid and brow. Dark pieces: tub, dock, belly, nose. Metal stays inside the skin.

**Split (H2D-driven, every piece has one flat bed face).**
- One horizontal plane at the deck top, z = `e_split` 52.4: lid and dock above, tub below.
- One horizontal plane at the floor top, z = `e_split_lo` −47.7: tub above, belly and nose below.
- The tub runs end frame to end frame (x ±159.6, 319 long, on the H2D's 325 axis) and carries the four can tunnels; above the frame band the lid (front) and dock (rear) keep a short eave down to z 43.
- **Every piece is the master skin cut at these planes, then hollowed and detailed**: nothing is rebuilt from an outline, so the pieces together are the form-stage skin with 0.8 reveals (`renders/chassisE_vs_form_*.png`).

**Can tunnels (the haunch reveal).** Each roll can sits in a tunnel lined by the tub: a half pipe the skin's thickness (2.4), concentric with the can at a 1.0 gap, closed above and below the can and capped at its inboard end by the body's end wall (x ±116.85..119.25). From the side the flank stops 1.0 above and below the can; from the front quarter the liner shows as a ring concentric with the can. The leg slides out straight (+y), so the liner can close under the can: there is no removal band and no dust path into the body. Each tunnel has a lead passage at its frame end, where the roll leads rise along the frame's lead relief (|y| 35..47).
- Vertical planes: x = `e_fo` (lid | brow, brow root on the post), x = `e_pack_x1` (lid | dock), x = 78 (belly | nose).
- Every split is a flat plane with a 0.8 reveal.

**Inner bounds the skin is checked against** (`forms/check.py`, `forms/removal_cloud.py`): boards, fans, packs, camera, frames, spine and tracks; the RS06 cans and roll housings; the 698-pose leg sweep cloud; the leg-removal path (legs slide straight out along +y; the 0.35 mm/mm fall inherited from chassis D's check is not needed on E, where the straight path clears every metal part by 0.5 or more).

## Structure and the frame-top tie

**The frame-top tie is the spine.** It is 1/4 × 1.5 in 6061 bar (6.35 × 38.1), cut to length and drilled, with no profile cut. It runs under the lid between the T-tracks, at z 61.4..67.75, from the deck tongue to the front-frame outer face.
- It bolts to the front-frame post with 4 M4 and 2 dowels.
- It bolts to the deck's bent riser tongue with 4 M4 from above and 2 dowels.
- The lid takes it with 4 M3 through flat-land counterbores.

**Assembly order.** Frames and floor, then the tub (its 8 M3 go down into the floor; the rear four sit under the deck and one under the PDN2 booster, so the tub precedes them), the legs (each can slides into its tunnel along −y), the deck, the boards and fans, the spine, the belly and nose from below, the lid (tracks fitted to it first), the brow with the L2, the dock and the packs. **The tub comes off only after all four legs**, because its tunnels close under the cans; it is a closure piece and every board is serviced from above with the lid off.

**The cost.** The spine covers the logic board's centre 38 mm. To remove the logic board, take the spine off first. Keep the logic top plugs out of |y| < 22.

**Stiffness check (E: hand estimate, beam model, not FE).**
- Torsion of the frame pair is carried by lateral bending of two chords between the end frames:
  - the top chord is the spine;
  - the bottom chord is the floor sheet: two 19 mm strips beside the 116 × 90 opening.
- Both chords are fixed at both ends, h ≈ 112 apart: k_t = (k_s k_f / (k_s + k_f)) h².
- The bar spine over about 200 gives about 3,000 N/mm (the 40-wide plate gave 3,500; stiffness goes with width cubed). The floor strips give about 800 N/mm.
- Together that is about 140 N·m/deg: 0.24° at the 33.8 N·m torsion case, against the 0.5° limit (frame A torsion model).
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

**Brake resistor.** The rear frame's inner face carries 4 M3 taps as a land; there is no part yet.

## Changes from the small-body layout (and why)

- **Packs raised 5.2** (underside z 57.1). They now sit on the deck plus the 4.675 dock tray; the layout's 51.9 overlapped the deck.
- **Camera reserve moved 5.8 forward** (x 174.3..192.3) so it clears the floor sheet.
- **PDN2, now 100 × 64, upright.** Its position follows from the board, not from the lid:
  - Its bottom stays at z −15.1, so the fin band still covers the booster fan's 60 mm face (z −11..49). The fin channel has not moved and the fan pocket is unchanged.
  - Its top is at 48.9, below the split. Its front edge is 1 mm behind the logic board (x 46), because its top is above the logic PCB underside. Its rear edge is then at x −54, 8 mm ahead of the booster face, which leaves room for the shroud.
  - The five plugs mate upward and have 24.7 mm to the lid ceiling, which is room for XT30 grip and cable bends. Plug service is with the lid off.
- **Core C_PROT_DAMP** (330 µF, Ø12.5 × 25) sits at body (34.5, −42.5). This uses the board-to-body mapping from the heatsink patch; **verify it against the core layout.**
  - It hangs 4.5 below the other core parts, to z −50.3, which is 0.2 above the belly-fan frame.
  - It passes through a notch in the floor opening, |y| to 49.75 over 15.5 mm. That leaves a 14 mm floor strip locally and has a negligible effect on the tie.
  - It is modelled as `CoreCap` in both board sets.
- **The rear closure is dropped.** The region behind the rear frame holds the stop bar, the hip ears and the carrier fingers. The channel ahead of it is closed by the belly, deck, tub and dock.
- **Belly pod → belly.** The lower body deepens to z −83.7 with the 120 fan inside; the belly and nose hang from the floor sheet on M3 × 30 from below (heads seated at z −78, 2.5 of thread, about 5 turns, in the 3.175 sheet: enough for skin loads, short of full screw strength).
- **Shoulders: exposed actuators.** The roll cans stay outside the skin (Form, above), so **every leg slides out with all the skin on**; no shoulder piece comes off for a leg.
- **Lid/brow split kept, at x = e_fo with the 0.8 reveal**, on a flat plane:
  - The lid lifts for board and plug service without disconnecting the L2 or its cable.
  - The L2 load goes into the front-frame post through the brow's 4 M4 root, not through the M3 lid-to-spine joint.
  - The brow prints best lip-down along the L2 axis; joined to the lid it would print badly in any orientation.
- **Head.** The collar lip top sits 12 below the roof (`e_head_drop`); the L2 seat follows from it at the 15° pitch.
- **Outlets are louvre fields**, not windows (`split.louvre_band`): slots running along x that climb 45° inward through the wall, 1.8 tall at a 3.5 pitch, on a land recessed 0.5 with R3 corners and ribs every 28. No horizontal or downward line of sight passes through, so the boards do not show. Open area normal to the flow is 36 % of the slotted area (the study's windows with ribs and insect mesh were 54 %).
  - Tub: one field per flank, x −56..110, z −14..47, covering the study's flank windows: 3,375 mm² open per side, 6,750 in all against the study's 6,589.
  - Lid: a two-row band per flank just above the split (x 50..155, z 54.6..60), level with the logic top-face air (PCB top 48.4, part tops 60.9): 252 mm² open per side, 504 in all against the study's 497 for the logic top. This replaces the front-face windows (the face beside the neck root is too small) and the leg slots.
  - Louvres have a lower discharge coefficient than plain windows; the areas match the study, the flow resistance is somewhat higher (not re-run).

## DFMA count (E, after the split and the DFMA pass)

Before = the round-2 arch layout (lobe shoulders, z 56 split); after = the exposed-actuator split.

| | Before | After |
|---|---|---|
| Fabricated metal | 5: 2 CNC frames, floor (laser), deck (laser, 2 bends), spine (CNC profile plate) | 5: same, spine now bar stock cut and drilled |
| Printed | 6: lid, brow, tub, belly, nose, dock | 6: same names, new split |
| Purchased | 2 T-tracks, 3 fans, inlet filter | same, + 10 Ø4 dowels (8 × 12, 2 × 8) |
| Screws | 60 in 3 variants | 56 in 3 variants (+ the L2's own 4 M3) |
| Printed pieces needing support | lid (crown pad), brow (chin, visible) | brow (inside the L2 bore) and tub (inside the can tunnels), all hidden |
| Skin pieces off to remove a leg | lid + tracks (front), packs + dock (rear) | none |
| Inserts in plastic | 0 | 0 (every skin screw goes into a metal tap or the L2) |

**Screws after:**

| Variant | Count | Joints |
|---|---|---|
| M4 × 12 | 24 | frame–floor 8, front post–spine 4, rear frame–deck 4, tongue–spine 4, brow root 4 |
| M3 × 10 | 20 | lid–spine 4, tracks 8, tub–floor 8 |
| M3 × 30 | 12 | belly 6 (4 through the fan corners), nose 4, dock 2 |

**Assembly operations (after), 11 stages:** frames + floor (8 M4, 4 dowels); tub (8 M3); deck (4 M4, 2 dowels); boards and fans; spine (8 M4, 4 dowels); belly with fan (6 M3); nose with camera (4 M3); tracks onto the lid (8 M3) and the lid (4 M3); brow and L2 (4 M4 + 4 M3); dock (2 M3); packs (tool-less). Dowel holes in the sheets and bar are reamed through the frames at first assembly.

**Mass: about 2.10 kg (PLA for the printed pieces).**
- Metal 1,055 g: front frame 249, rear frame 231, floor 288, deck 148, spine 139.
- Tracks 98 g.
- Printed 943 g (PLA; ASA 813, PETG 965): lid 139, brow 160, tub 278 (now end frame to end frame, with the can tunnels), dock 133, belly 146, nose 87.

**DFMA options weighed (metal):**

| Option | Verdict | Reason |
|---|---|---|
| Spine from 1/4 × 1.5 in bar | **Done** | No profile cut; 38.1 wide costs 14 % of the spine's lateral stiffness, 3 % of body torsion stiffness (0.24° at 33.8 N·m, limit 0.5°) |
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
| Spine | Bar 1/4 × 1.5 6061, saw and drill | $5 material by hand, about $20 by a shop (was $40–70 as a CNC profile) |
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
| Tub | foot down | 319 × 140 × 99 | hidden only: each can tunnel's ceiling (about 15 cm², behind the can, reached from the open outboard side) and the underside of each liner inside the body (about 12 cm²); about 107 cm² in all. Louvre roofs lean 45° | none | 278 / 240 | 6.2 |
| Dock | on end, front face down | 140 × 31 × 136 | none (two < 1 cm² boss undersides) | none | 133 / 114 | 3.0 |
| Brow | collar lip face down, along the L2 axis | 137 × 87 × 161 | inside the L2 bore under the seat disc (about 50 cm², covered by the L2) | none | 160 / 138 | 3.6 |
| Belly | on end, rear face down | 140 × 37 × 251 | none (post gussets at 45°) | 0.2 cm² | 146 / 126 | 3.3 |
| Nose | on end, front face down | 140 × 36 × 95 | none (post gussets at 45°) | none | 87 / 75 | 2.0 |

**Why it prints well.** The exposed-actuator skin has a constant section along x over most of its length, so four pieces stand on end with the section in the layer plane: the outer curves are drawn by the nozzle, not stepped by layers, and nothing visible faces down. The split planes are the bed faces. The brow is the one piece whose form turns through the print axis; lip-down puts its only downward face inside the L2 bore.

**Brow seat.** The seat disc is an L2 datum. Print its support with a breakaway interface (the H2D's second nozzle, e.g. PETG support under PLA or the matching support material) and check the seat flat after removal; if it is not, face it with a file or print the seat with three raised 0.5 pads. Root-down printing instead leaves about 42 cm² of support scar on the visible chin.

**Warping.**
- PLA: low risk for all pieces.
- PETG: low; the tub (319 long) wants a brim.
- ASA: real for the tub (319 long on 40 cm² of foot) and moderate for the tall on-end pieces; print in the closed, heated chamber with a brim. The on-end pieces (lid 229 tall on 12 cm², belly 251 on 24 cm²) need a brim or mouse ears mainly for stability, not warp.
- Creep: the skin carries no structural load, and every screw clamps printed material against metal over a counterbore land, so creep only relaxes skin-screw preload; recheck after the first warm runs.

**How screws are held.** No heat-set inserts: every skin screw goes into a tap in the metal (spine, floor, deck, front-frame post) or into the L2's own threads. The printed side has a through hole (3.4 / 4.5) and a counterbore on a flat land.

**Post-processing.** Remove the brow bore support; clear the elephant's foot on the bed faces (they are the reveal faces); deburr holes; optional light sanding of seam lines on the light pieces.

**Total:** about 0.94 kg PLA (0.81 kg ASA), about 21 h of printing, 6 plates; supports only on hidden faces (brow bore, tub tunnels).

## Open items and limits

- **Tub removal needs the legs off.** The tunnels close under the cans (the dust seal), so the tub lifts out only with all four legs removed. Boards, fans and plugs are serviced from above with the lid off, so this only matters if the tub itself is damaged.
- **Louvre flow resistance.** Louvre open areas match the air study's (flank 6,750 against 6,589 mm²; logic top 504 against 497), but 45° slots discharge less freely than the study's ribbed windows; the air model has not been re-run with them.
- **Brow seat support.** The L2 seat disc inside the bore is printed on support (Printability). Verify flatness on the first print.
- **Camera mounting.** The camera reserve has a window in the nose face but no mount yet.
- **Dock print face is not marked** in its part file (the kernel refused the pick on the on-end face); its print orientation is in the part notes.
- **Joint slip.** The dowel answer rests on a hand estimate (Structure); an FE run or a twist test should confirm it.
- **Arch-liner variant (A)** is kept at form stage only; it is not split.
- **Colour.** The built pieces are light down to the floor line (lid, brow, tub, dock light; belly and nose dark). The darker alternative (tub and dock dark) is rendered beside it in `renders/chassisE_colour_*.png`; the owner chooses.
- **Fillet picks are numbers taken at the default parameters** in a few places; a large parameter edit may need them re-read.

## Review gate (2026-12-07, after the form-faithful split)

Assembly `build/asm_lite_E_e/tinfox.sc` (`TINFOX_ASM_TAG=e ./assemble.py --lite --frame=E all`), checks by `checks/fastcheck.py` through `scratch/chassis_e/integration.sh`; results in `checks/fastcheck-*-asm_lite_E_e*.json`.

**Static:** no overlaps between body parts (the leg-internal carrier, retainer and RS06 fits are also present in D). Closest body pairs: lid–T-track 0.15 (the track sits in its dado), belly fan–core cap 0.175, end frame–lid 0.2, tub–PDN2 booster 0.3, tub–RS06 cans 0.96–0.98 (the 1.0 tunnel gap on the mesh).

**Sweep** of 698 kit poses: no non-adjacent contacts; no skin piece within the 5 mm sweep margin.

**Leg removal, all skin on, straight out along ±y after 1.5 off the frame:** FL, FR, RL, RR all clear, minimum 0.5 (roll housing past the end-frame face); the cans leave their tunnels with no contact.

**Service paths**, all with no overlap:

| Path | Minimum (mm) |
|---|---|
| Packs (rear 60, then up 150), each | 0.5 |
| Lid with its tracks, up 120 | 0.2 |
| Belly with its fan, down 120 | 0.175 |
| Nose, down 120 | 0.5 |
| Brow, forward 60 (L2 with it) | 0.4 |
| Dock, up 120, packs off | 0.4 |

**Tool access** (straight Ø3.5 driver, 80 long): hip bolts 8 of 8; lid 12 of 12; belly and nose 10 of 10 from below; dock 2 of 2 with the packs off; tub 7 of 8 in the finished body (the eighth is under the PDN2 booster, which goes in after the tub).

**Parameter edits on the saved pieces** (`bin/sc run --in build/chassis_e_<part>.sc --param ...`): tub `e_tub_x` 158 (ends move to ±157.6), lid `e_split` 55, dock `e_reveal` 1.2, and from the previous gate nose and belly `e_seat_z` −77: each rebuilds to one watertight body.

**Views:** split against the form stage `renders/chassisE_vs_form_{q3front,side,haunch}.png`; the two colour splits `renders/chassisE_colour_{q3front,side,q3rear}.png`; `renders/chassisE_{side,top,front,q3front,q3rear,haunch,under}.png`; exploded `renders/chassisE_exploded_{a,b}.png` (`forms/explode.json`).

## Fans

The fan set and the outlets are read from one place, `design-notes/chassis-ideas/small-body/fans_e.json`, which the air-path study wrote:
- `envelopes` gives each fan's size, centre, axis and flow.
- `outlets` gives the windows.

The generator makes these from it:
- `chassis_e_fans` holds one envelope per fan.
- A fan below the belly line gets 4 belly posts at its hole pitch, 4 M3 taps in the floor sheet and a slotted grille under its disc. The woven filter sits in the 5.8 plenum.
- A fan whose grille note says "pocket" gets two ribs with the fan bore and a ledge in the tub. It drops in from above after the tub and before the deck.
- The flank windows are ribbed slots with R2 ends in the tub's straight flank, clipped to the tub between the split planes.
- The lid outlets are the two front-face windows beside the neck root and the two slots per side over the cans (Changes).

The first entry is the 120 × 25 belly fan.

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
| `e_shell_x` | `119 mm` | 119.00 | tub ends, 2.25 inboard of the roll cans (can_x0 121.25) |  |
| `e_zup` | `47 mm` | 47.00 | lid underside over the cans: can top 45.2 + 1.8 |  |
| `e_reveal` | `0.8 mm` | 0.80 | reveal between neighbouring printed pieces |  |
| `e_split_lo` | `e_belly_in - e_reveal/2` | -47.73 | lower split (tub/belly and tub/nose): the tub foot lands on the floor sheet top, so its screw blocks print on the bed |  |
| `e_shoulder_x` | `e_can_x0 - 2 mm` | 119.25 | start of the can tunnels (haunch openings), 2 inboard of the roll cans: the tub's inner end walls close the body there |  |
| `e_tub_x` | `e_fi - 0.8 mm` | 160.00 | tub ends: the frame-band edge of the skin (forms/masters.py FI - 0.8); the tub runs between the end frames, carries the can tunnels, and its length 2*(e_tub_x - e_reveal/2) = 319 fits the H2D's 325 |  |
| `e_deck_hw` | `e_hw - e_skin - 1 mm` | 66.60 | rear deck half width, 1 inside the skin wall |  |
| `e_seat_z` | `e_belly - 30 mm + 2.5 mm` | -78.00 | head seat of the M3 x 30 screws from below (belly and nose): 2.5 of thread in the floor sheet, tip under its top face |  |
| `e_R1` | `9 mm` | 9.00 | primary perimeter round: roof shoulder, plan corners, lower body bottom edge, nose; 0.15-0.25 x local depth and the lid is 20 deep, so 9 keeps a flat flank band under the round (12 read as a pillow) |  |
| `e_R2` | `3.5 mm` | 3.50 | feature blends (collar lip, window and slot ends), internal milled corners: >= 3 for a 6 mm cutter |  |
| `e_R3` | `0.8 mm` | 0.80 | edge breaks on openings |  |
| `e_pack_x1` | `-56.35 mm` | -56.35 | pack front faces (two M18 FORGE 8.0, layout) |  |
| `e_pack_x0` | `e_pack_x1 - 134.6 mm` | -190.95 | pack rear faces |  |
| `e_deck_z0` | `frame_z1` | 49.25 | rear deck underside on the rear frame top land |  |
| `e_deck_z1` | `e_deck_z0 + e_sheet` | 52.42 | rear deck top |  |
| `e_split` | `e_deck_z0 + e_sheet` | 52.42 | upper split: lid/tub and dock/tub on one plane at the deck top, so every piece has one flat bed face (printability study); the lid and dock drop to the haunch openings over the shoulders |  |
| `e_dock_t` | `4.675 mm` | 4.67 | dock tray (receiver) thickness, as chassis D's twin receiver |  |
| `e_pack_z0` | `e_deck_z1 + e_dock_t` | 57.10 | pack underside on the dock tray |  |
| `e_spine_z0` | `61.4 mm` | 61.40 | spine underside: logic and PDN2 part tops 60.875 + 0.5 |  |
| `e_spine_t` | `6.35 mm` | 6.35 | 1/4 in 6061 plate |  |
| `e_spine_hy` | `19.05 mm` | 19.05 | spine half width: 1/4 x 1.5 in 6061 bar stock, cut to length and drilled (no profile cut); between the T-tracks (track edge |y| 22.5) |  |
| `e_post_hy` | `22 mm` | 22.00 | front-frame post half width (spine and brow joints) |  |
| `e_tongue_x0` | `-50 mm` | -50.00 | deck tongue riser, ahead of the pack front and the PDN2 start |  |
| `e_tongue_x1` | `-25 mm` | -25.00 | deck tongue end (overlap with the spine, four M4) |  |
| `e_ef_top` | `42.8 mm` | 42.80 | end-frame top edge outboard of the post: lead gate floor (chassis D) |  |
| `e_tub_fz` | `45.2 mm` | 45.20 | tub front wall top: logic PCB underside 46.775 - 1.5 |  |
| `e_lip_w` | `7 mm` | 7.00 | tub floor lip width (screw land, outboard of the breakouts) |  |
| `e_floor_hw` | `64 mm` | 64.00 | floor sheet half width: under the tub lip, inset from the flank |  |
| `e_fan_d` | `25 mm` | 25.00 | belly fan depth (NF-F12 industrialPPC-3000, 120 x 25; fans_e.json) | owner's yes on the 120 belly fan (fallback 2 x 60 would drop the belly line by 33 less) |
| `e_plenum` | `5.8 mm` | 5.80 | inlet plenum and woven filter under the belly fan (fans.json belly_z -83.7) | owner's yes on the belly fan |
| `e_bot_z` | `e_belly - e_fan_d - e_plenum - e_skin` | -83.70 | belly line: the body deepens by the belly fan (33.2) instead of gaining a pod | owner's yes on the belly fan |
| `e_bot_hw` | `66 mm` | 66.00 | belly-line half width: slight inward chamfer of the lower flank; the R1 bottom round must clear the fan corners (inner R9.6 holds the 120 fan corner at 7.6 from its centre) |  |
| `e_bar_r` | `700 mm` | 700.00 | lower-body flank: one large arc from (e_hw, split) to (e_bot_hw, belly line), a slight barrel (about 2 mm) on the dark sides; it meets the lid at e_hw so lid and tub share the plan at the split |  |
| `e_bar_L` | `sqrt((e_bot_hw - e_hw)^2 + (e_bot_z - e_split)^2)` | 136.18 | flank arc chord |  |
| `e_bar_h` | `sqrt(e_bar_r^2 - (e_bar_L/2)^2)` | 696.68 | flank arc centre distance from the chord |  |
| `e_bar_cy` | `(e_hw + e_bot_hw)/2 + e_bar_h*(e_bot_z - e_split)/e_bar_L` | -628.38 | flank arc centre y (+y side) |  |
| `e_bar_cz` | `(e_split + e_bot_z)/2 - e_bar_h*(e_bot_hw - e_hw)/e_bar_L` | 4.83 | flank arc centre z |  |
| `e_open_hx` | `58 mm` | 58.00 | floor opening half length (core plugs and fan air) |  |
| `e_open_hy` | `45 mm` | 45.00 | floor opening half width: keeps 19 mm floor strips for the tie |  |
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
| `e_flare_x0` | `e_shell_x - (e_lobe_hw + e_R1 + 1 mm - e_hw)*tan(30 deg)` | 85.46 | lobe S-flare start, so the flare (60 deg to the axis) ends at the tub end |  |
| `e_flare_x1` | `e_shell_x` | 119.00 | lobe S-flare end at the tub end: the whole flare lies over the tub, where the lid stops at the split, so its round ends on the split face; the lobes run full width from the tub end over the drums |  |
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
| `e_nose_x0` | `78 mm` | 78.00 | belly/nose split: belly from the rear face (x -173.8) is 252 long; it prints on end (H2D 325 tall) |  |
| `e_nose_hw` | `e_cam_hy + 0.5 mm + e_skin` | 45.40 | nose half width |  |
| `e_core_l` | `116 mm` | 116.00 | core power board length (176 if PDN2 merges into it) | PDN2/core merge decision (176 if merged; then drop the PDN2 envelope: chassis_e_boards_merged) |
| `e_core_w` | `130 mm` | 130.00 | core width |  |
| `e_core_z0` | `e_belly_in + 1.5 mm` | -45.83 | core face-down parts bottom |  |
| `e_core_top` | `e_core_z0 + 29.7 mm` | -16.13 | core plate top (parts 20.5 + PCB 1.6 + gap 6 + plate 1.6) |  |
| `e_pdn2_y0` | `-66 mm` | -66.00 | PDN2 fin face, 1 from the tub wall |  |
| `e_pdn2_d` | `41 mm` | 41.00 | PDN2 depth: parts 20.5 + PCB 1.6 + fins 19 | PDN2 back-plate fin height (19 assumed) |
| `e_pdn2_h` | `64 mm` | 64.00 | PDN2 height on edge: 100 x 64 board (pdn2.kicad_pcb, 2026-12-07 re-placement) |  |
| `e_pdn2_z0` | `-15.125 mm` | -15.12 | PDN2 bottom edge: kept where it was so the fin band covers the booster's 60 face (z -11..49); the top (48.9) is now under the split and 2 under the logic PCB |  |
| `e_logic_x0` | `47 mm` | 47.00 | logic board rear | logic board layout |
| `e_logic_l` | `112 mm` | 112.00 | logic board length | logic board layout |
| `e_logic_hw` | `55 mm` | 55.00 | logic board half width | logic board layout |
| `e_logic_z0` | `46.775 mm` | 46.77 | logic PCB underside: 1.5 over the front roll can |  |
| `e_pdn2_l` | `100 mm` | 100.00 | PDN2 board length (100 x 64) | PDN2/core merge decision (drop the envelope if merged) |
| `e_pdn2_x0` | `e_logic_x0 - 1 mm - e_pdn2_l` | -54.00 | PDN2 rear edge: front edge 1 behind the logic board (the PDN2 top at 48.9 is above the logic PCB underside 46.8, so they must not overlap in x); 7.5 ahead of the booster fan face (x -62) for the shroud |  |
| `e_pdn2_plug` | `e_roof - e_skin - (e_pdn2_z0 + e_pdn2_h)` | 24.72 | room above the PDN2 top edge for the five upward plugs (XT30 x 3, GH x 2) and their cable bends, to the lid ceiling near |y| 45..66; the lid comes off for plug service |  |
| `e_cap_x` | `34.5 mm` | 34.50 | core C_PROT_DAMP (330 uF, 12.5 x 25) at board (107.5, 92.5): body x = board y - 58, body y = 65 - board x (mapping from the main-MOSFET heatsink patch); it hangs 25 below the PCB, 4.5 below the other core parts | core layout (C_PROT_DAMP position) |
| `e_cap_y` | `-42.5 mm` | -42.50 | see e_cap_x | core layout |
| `e_cap_d` | `12.5 mm` | 12.50 | C_PROT_DAMP can diameter |  |
| `e_cap_z0` | `e_core_z0 + 20.5 mm - 25 mm` | -50.33 | C_PROT_DAMP bottom: PCB underside -25.3 minus 25 = -50.3; passes through a floor-opening notch and sits 0.2 over the belly fan frame top (-50.5) |  |

Fan set and outlets: `design-notes/chassis-ideas/small-body/fans_e.json` (envelopes: Belly fan, PDN2 booster, Logic sink fan); waits on the owner's yes to the belly fan and on the air-path study.
