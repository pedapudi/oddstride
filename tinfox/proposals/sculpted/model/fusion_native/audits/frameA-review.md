# Frame A, version 3: laser-cut body frame review and handover

Frame A is a proposal for the Tinfox body frame. It is built from laser-cut aluminium sheet and plate ordered from
SendCutSend: one bent floor, one flat deck and two flat hip posts. The owner does no tapping or drilling. Frame A
takes the place of frame B's bodies only (two machined end frames, deck, floor and their 20 screws). It keeps
frame B's deck and floor planes and outlines, so the shells, rails, packs and doors see frame B's interfaces.
Nothing in this work was written to Fusion. Frame A and frame B work now moves to SolidCraft; the last section is
the handover.

Source, DXF flat patterns, STEP files and the parts list are in [`../../frame_a/`](../../frame_a/README.md)
(`frame_a.py` SHA-256 `2d642c9acbc446fb…`). Version 2 is kept in `../../frame_a/v2/`. Renders:
[`exports/frameA_v3_three_quarter.png`](../exports/frameA_v3_three_quarter.png) and
[`exports/frameA_v3_closeup.png`](../exports/frameA_v3_closeup.png).

Coordinates are the Tinfox assembly frame in mm: X forward, Y left, Z up. "2× load" means 34 N·m of roll torque
and 63 N·m of bending at each hip.

## Inputs and versions

Final checks ran on meshes exported read-only from the saved `Tinfox` v79, which references `Tinfox - Chassis`
v38, `Tinfox - Leg module` v46 and `Tinfox - Head` v27 (record `frameA-frameA-v3-mx79-*-rpc.json`; the version
read is in `frameA-frameA-v3-state2-rpc.json`). These versions include the FUSION-11 changes: the cover raised by
12 mm and extended forward, the fans raised to Z 94.2–104.2, four rail-tie screws through the deck, and an outward
roll-stop lug on each hip cup. Mesh SHA-256 values:

- Chassis v38: `1cbb7ecba8a458c1b7ba082eb395cbeb178d7424b948b6a09b483b2a2efe855d`
- Head v27: `c8cf6fadbe428878e259e15eceaaf115618a81499682b0f73d4d63d7b1d8ee4f`
- Leg module v46: `bd5e4da3a5475a38aa617ab8b104c1c0ff4b33fd9a8f1ef76bd60d4dcd4418aa`

Frame B's end frames, deck, floor, their 12 deck and 8 floor screws, and its hip hardware were excluded; frame A's
parts and hardware were evaluated in their place. The FUSION-11 rail-tie screws stay as obstacles. Leg poses use
the roll axis at X ±216.9, Y ±68, Z 0 and the 698-pose set. All checks are local mesh checks (python-fcl and
trimesh) on these exports; none is a native Fusion check of frame A.

## What version 3 changed

| Item | v2 | v3 |
|---|---|---|
| Leg swap | Shoulder enclosure off, 7 mm pull | **No cover off.** 4 mm pull along X, then outward along Y descending 0.35 mm/mm (frame B's path) |
| Hip stack | ear, floor flange, post, deck flange (8 PEM nuts) | ear, floor flange, post; the hip screws thread into the 0.375 in 6061 post (tapped by SendCutSend) |
| Post location | Friction clamp (3 screws) | **Positive.** Bottom tab in a floor slot, shoulders on the floor bridge, top tab in a deck slot; held by the hip bolts |
| Deck | 5052, 3 bends, 10 PEMs | 6061, flat, 2 tapped rail-tie holes, held down by one M4 × 8 per post |
| Inner wall, −Y wall, clamp screws | present | removed |
| Pieces (aluminium) | 5 | 4 (floor, deck, 2 posts) |
| Bends | 10 | 4 |
| PEM nuts | 33 | 4 (2 used by the cradle; the 2 rear ones are optional) |
| Frame screws | 25 in three lengths | 12: ten M4 × 40, two M4 × 8 (owner stock) |
| Mass (aluminium) | 1.18 kg | 1.15 kg |

## Checks (local, v79 meshes)

| Check | Result |
|---|---|
| Static fit | **Pass.** The deck and floor touch only the same seats as frame B: enclosure, both rails (including the FUSION-11 rail-tie posts) and lower shell. The two rail-tie screws at Y +91 pass through the deck's tapped holes, as intended. Post 0.63 mm to the cradle feet, 2.3 mm to the mounts. Stops 3.5 mm. Washers 0.10 mm (intended float). The only overlaps are the intended ones: sleeves in the ears, screws in tapped holes and the cradle root screws in the PEMs. |
| Leg swap, fully assembled | **Pass, all four legs, roll 0° and 30°. No cover and no fastener other than the leg's two hip bolts is removed.** Minimum 0.82 mm (sleeve tip past the floor flange). Nearest other body: FL 0.91 mm to the sensor hood, RL/RR 1.52 mm to the lower shell. Frame A parts, other legs and their hardware count as obstacles. |
| Motion, 698 poses | **Pass.** Minimum 5.1 mm (roll cup to bump stop, standing). |
| Inward roll stop | **Pass.** Lands on the printed stop at −7.5° (working limit −3°). Clearance over the +60° range: 2.87 mm. |
| Outward roll stop (FUSION-11 lug) | **Not provided by A.** The lug lands on frame B's end frame at +51°. With frame A, nothing is touched up to +60°. See open problems. |
| Packs | **Pass.** 140 mm withdrawal, 2.25 mm minimum (to the deck, as frame B). |
| Doors | **Pass.** Swing 0–95°: 8.54 mm (+Y), 5.9 mm (−Y, deck at 62°). |
| Tool access | Hip bolts: 3 mm L-key at all 8, clear by 1.45–2.6 mm; a straight driver is blocked at one front hole (Y +15, Z −25). Stop retainers: straight driver through the fin bore. Deck retainers: a straight key along X is clear for 28 mm before the v79 enclosure; treat it as a service step with the enclosure lifted. A leg swap does not need it. |
| Flat patterns | The DXF flats and the 3D solids come from the same outlines; the panel volumes have no overlap. The K-factor (0.42) is assumed. |

Not verified: native Fusion interference of frame A, CNC or laser vendor DFM review, the K-factor, the
deck-to-cover front edge (the cover now ends at about X 100 and does not reach the deck tongue), and harness routing.

## Hand calculations (6061-T6 yield 276 MPa; 5052-H32 yield 193 MPa)

| Item | Calculation | Margin |
|---|---|---|
| Hip screw thread in the post | 9.5 mm engagement in 6061: about 6.9 kN against a 2.43 kN peak | ×2.8 |
| Sleeve end on the post face | 61 MPa against 276 MPa | ×4.5 |
| Sleeve bearing in the floor flange | 26.8 MPa against 193 MPa | ×7 |
| Post as a beam between the floor and deck slots | 63 N·m as a couple at Z ±25, supports 95 mm apart: reactions 663 N, 16 N·m, Z = 756 mm³, 21 MPa | ×13 |
| Post tabs | Top tab in the deck slot: 663 N on 38 mm², 17 MPa. Deck ligaments beside the slot: 27 MPa. Bottom tab in the floor slot: 9 MPa. Roll torque of both legs as a Y-couple on the top tab: 24 MPa | ≥ ×7 |
| Torsion | Box closed at each end by the post and floor flange; estimated about 0.13° at 35.8 N·m (frame B 0.077°) | limit 0.5°, about ×4 (estimate) |

### PEM nuts (PennEngineering bulletin CL-20, S-M4-0)

| Item | Value | Frame A |
|---|---|---|
| Minimum sheet | 0.8 mm | 3.175 mm |
| Mounting hole | 5.40 +0.08 mm (SendCutSend draws 0.212 in, 5.38 mm) | 5.38 mm |
| Minimum hole-centre edge distance | 6.9 mm (SendCutSend 0.272 in) | 7.0 mm |
| Thread length | about 2.77 mm | — |
| Pushout / torque-out in 5052-H34 | 300 N / 2.37 N·m (H32 is slightly softer; treat as a small reduction) | load is into the sheet; tighten the cradle screws to 1.5 N·m (×1.58 on torque-out) |
| SendCutSend offer | S-M4-0 in aluminium 0.040–0.500 in | matches |

All other threads are tapped by SendCutSend in 6061-T6 (offered from 0.063 to 0.750 in).

## Cost estimate per robot (SendCutSend, unverified)

SendCutSend publishes no per-bend, per-tap or per-PEM prices and no prices for parts like these. The figures below
are scaled from their published examples: a 5052 0.100 in part of 5.4 × 6.3 in costs $19.51 cut only and $37.49 bent;
a 5052 0.063 in part with bending, hardware and finish costs $55.24 at quantity 1 and $16.06 at quantity 100; a
small CNC 6061 part starts at $19.51; bends are "as low as $0.70" in bulk; US shipping is free over $39. No upload
or quote was made.

| | Frame A | Frame B |
|---|---|---|
| Parts | floor (bent, 4 PEMs), flat deck (2 taps), 2 flat posts (6 taps each) | 2 CNC end frames (4 setups, windows, counterbores, about 20 taps each), flat deck and floor |
| Estimate, quantity 1 | about $130–200 | about $350–750 (end frames dominate) |
| Estimate, 4 robots ordered together | about $80–130 per robot | about $250–500 per robot |

Assumptions: floor $60–100, deck $30–45, posts $20–30 each at quantity 1, end frames $150–350 each. The owner
already has a frame B quote that is much higher than A; run the instant quote with the DXF files to replace these
ranges.

## Boards

Frame A uses the same deck plane and outline as frame B, so it costs no board area. Under the v79 cover the
inside ceiling is about Z 106 over X −120 to 85 and |Y| ≤ 85, which is 53.5 mm above the deck. A single tier with
20 mm plug room above and below fits there (about 35,000 mm²), but the four boards need about 49,000 mm² before
hand and plug room. Two full tiers need the ceiling at about Z 136. The −Y bay (52 mm net width) cannot take the
breakout or the computer power board with edge-plug room. This remains a cover and layout question, not a frame
question.

## Open problems

1. **Outward roll stop.** The FUSION-11 lug has nothing to land on in frame A. Add a landing face, for example by
   extending the floor return wings outward under the lug path, or a printed block on the return. Check that it
   stays clear of the leg-swap path.
2. **Deck retention.** One M4 × 8 per post holds the deck down under its head (0.175 mm gap). It is reached with
   the enclosure lifted. A tighter clamp would need a deck flange or another fastener.
3. **Torsion stiffness** is an estimate. The box closes through 50 mm wide posts, not 194 mm end frames.
4. **Straight-driver access** is blocked at one front hip bolt; an L-key works.
5. **Boards** do not fit at one level (see above).
6. **Not verified:** native interference, K-factor, vendor DFM, harness routing, the rear PEMs (no rear cradle;
   they can be dropped).

## Handover to SolidCraft

| Interface | Location (front; the rear mirrors about X = 0) |
|---|---|
| Ear mating face | X 145.45. The floor hip flange outer face lies on it; flange 3.175 mm (5052-H32), \|Y\| ≤ 25 |
| Hip holes | (Y ±15, Z ±25). Ø8.10 in the floor flange for the 8 × 5 sleeves, M4 tapped in the post |
| Hip post | 6061-T6 0.375 in, X 132.75–142.275, \|Y\| ≤ 25, Z −61 to 62. Bottom tab \|Y\| ≤ 12 through the floor slot; top tab \|Y\| ≤ 6 through the deck slot. M4 taps: 4 hip, stop retainer (Y 0, Z −54), deck retainer (Y 0, Z 56.1) |
| Floor | Z −49.175 to −46 (frame B plane), outline X ±96, Y ±100 with tongues \|Y\| ≤ 25 to the hips. Bends at X ±139.1 (\|Y\| 18–25) and the top bend at Z 36.45 (\|Y\| ≤ 17). Return under the cradle at Z 39.625–42.8, X 145.5–160.5, \|Y\| ≤ 31 |
| PEM nuts | 4 × S-M4-0 at (±152.5, ±24, 39.625), bodies downward, for the cradle root screws |
| Deck | Z 49.25–52.425, frame B outline, tongue \|Y\| ≤ 10 to X 146.5. Slots for the post tabs at X 132.65–142.375, \|Y\| ≤ 6.1. Rail ties: M4 tapped at (−80, 91) and (30, 91); Ø4.5 at (−80, −91) and (30, −91) |
| Bump stops | PETG, below the floor over each post tab, X 129.15–230, \|Y\| ≤ 15.6, Z −61 to −33.5; M4 × 40 retainer along X |
| Leg-swap path | Pull 4 mm along X, then outward along Y descending 0.35 mm/mm; keep it clear when adding the outward stop |
