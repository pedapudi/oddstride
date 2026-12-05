I could not place the breakout board in the current body, in either frame A or frame B; every candidate breaks a hand-space rule. I've chosen a layout that needs body changes from other agents and built it as a private copy. `parts/board_stack.json` is unchanged. The new `parts/harness.json` builds, and the checks ran on private frame B and frame A robots. Many bends are still below the minimum radius, and the pitch loops collide at self-right and sit poses. Fusion was not used, nothing outside my brief was edited, and there were no commits.

**1. Breakout board placement**

Rejected candidates, with the rule each one breaks:
- **Flat under the cover:** it needs 163 × 119 mm of free deck (board plus 25 mm plug zones). The free strips beside the boards are 23–38 mm wide, about 81–96 mm short.
- **Stacked over the logic board:** the board would sit at Z ≥ 114 with fuse tops at 134.6, so the cover's inner roof must reach 137.6. That is +31 mm at the crown and +40 mm at the shoulder. It also blocks screwdriver access to the logic board's screw terminals and may block the lidar's rear view (scan height unverified).
- **Over the core board:** the core's fuses need 40 mm clear above, so the breakout would sit at Z ≥ 124 and the cover would need about +41 mm.
- **Upright under the cover:** needs 119 mm of height; 57 mm is available.
- **Bolted to the core on posts:** needs 256 mm of length; 242 mm is available.
- **Upright in the -Y bay:** needs 119 mm; the bay is 95.25 mm, 23.75 mm short. With room for the D41 bend radius it needs 129 mm, 33.75 mm short.
- **Flat in the -Y bay:** needs 119 mm of depth; 53 mm is available.
- **Two boards facing each other in the bay:** about 20 mm short in depth, with no grip room behind the plugs.
- **Under the deck above the packs:** 6.35 mm available; at least 42 mm is needed.
- **Under the floor:** needs a belly box about 45 mm deep, which breaks the owner's smooth-belly decision (D58).
- **Inside the -Y panel:** the same 23.75 mm height shortfall, plus 21 mm overlap with the computer power board's parts.
- **Split across two faces:** two identical boards (allowed by D49) each still need 119 mm across their plug rows, and a 145 × 49 mm deck slot would cut the deck.

**Smallest change found that makes all four boards and the wiring work:** swap the breakout and the computer power board.
- The breakout stands upright in the -Y bay: X ±81.5, Z −50..19, board face at Y −72..−70.4, fuses toward the door.
  - The bay must be 34 mm deeper (floor from Z −46 to −80) over X ±96, Y −94..−41.
  - 24 mm would be enough only if the leads bend at about R13 inside the electronics notes' 15 mm cable room, which is below D41's 5 × diameter (R18).
- The computer power board moves over the logic board: board at Z 114, X −123..−33, Y ±57.5.
  - This needs a raised rear cover: inner roof at least 143.6 over X −126..−30 and |Y| ≤ 61, and at least 130 out to |Y| 92 (+37 mm at the crown).
- **Cheapest single-part alternative:** raise only the cover (+31/+40) and stack the breakout over the logic board. I rejected it because its 12 motor leads would have no free route through the deck: every deck region has a board above it or the receiver, bay bracket or computer power board's plug zones below.

**2. Connector and bus counts** (paths relative to `electronics/`)
- **Breakout:**
  - 12 XT30(2+2) outlets, 6 on each long edge at 23.5 mm pitch (`pdn/breakout/placement_notes.md:12`, D71 at `DECISIONS.md:83`).
  - No CAN (D74, `pdn/CHANGES.md:53-61`).
  - 3 link pads for the core link cable (`placement_notes.md:19`).
- **Logic board:** 4 CAN buses, `J_CAN_BUS_1..4`, JST XH 3-pin on the E edge (`logic/positions.csv:25-28`, `logic/placement_notes.md:43`).
- **Harness, D74 table** (`pdn/CHANGES.md:72-76`):
  - 4 chains of three RS02 motors.
  - 12 × 14 AWG power leads.
  - 8 Y harnesses.
  - 4 terminations inside the knee motor's power-lead plug.
  - 4 header-to-Y cables and 8 XT30(2+2) CAN-only links.
- **Motor ports:** 5 of the 6 per leg are used, 20 in total.
- **Battery:**
  - posts `P_BAT_PLUS`/`P_BAT_MINUS`, 45 mm apart (`pdn/placement_notes.md:5`);
  - the two packs are in series (`M18-SLED.md:24`).

**3. Harness runs** (all in `runs.json`)

Body-fixed runs are in `parts/harness.json`. Leg-mounted pieces are in `scratch/harness/loops/`.
- **Trunk, one per leg:**
  - Ø11.5 bundle: roll, hip and knee pairs plus the logic CAN cable.
  - 178–201 mm long; bends R12–13 against R22.
  - Route: breakout plug row → bay end, or for the top row through the bay bracket and the gap behind it → lower corridor at |Y| 40–42, Z −41.
  - Left legs cross between the roll motors at X ±102.
- **Roll motor feed:** Ø8, 49–97 mm. Bends at the port are R4–5 against R20, because the radial connector stubs leave no straight run.
- **Roll motor CAN link:** Ø4, 118–155 mm, R6 against R20. I dropped the top-gate route because it hit the roll housing and end frame.
- **Gate run:** Ø10, 26 mm, R21.2. Meets the radius.
- **Roll crossing loop:** Ø10, 89–94 mm, crossing the roll joint.
  - The gap from gate to carrier clamp is 36.1–74.8 mm over roll ±62° (38.5 at 0°, 46.4 at the working maximum of 47°).
  - Length is 1.12 × 74.8 + 5 mm, giving 50 mm of slack at neutral and a sag of 29 mm.
  - Clamp bends are R7.5 against R21/R27: not met, because the space is too short.
- **Carrier runs:**
  - hip feed: Ø8, 14–105 mm, R3–10;
  - knee run: Ø7.2, 51–164 mm, R19.8, which meets the radius.
- **Pitch crossing:** a rolling U-loop on a 49 mm radius around the hip axis.
  - The two strands run 27 mm either side of the carrier/thigh seam; the U turns at R27.
  - The carrier part is 111 mm, the thigh part 115–165 mm, and the length is constant (the U moves half the joint angle).
  - The joining points have estimated radii of R7–14.
- **Logic CAN cable:**
  - Ø9.2 bundle, 232 mm, R11 against R23.
  - Route: logic board → under the core → deck slot H2.
  - Front and rear branches are 55 mm (R21) and 219 mm (R17).
  - Each CAN chain is roughly 0.5–0.65 m, well under the 4 m limit.
- **Battery, one pair per pack:** Ø13, 229 and 378 mm, R11–16 against R36 (the 30 mm gap under the core cannot take R36).
- **Breakout-to-core link cable:** Ø14, 283 mm (limit 500), R21 against R36.
- **Motor lead lengths** (roll / hip / knee, before service slack): FL 298/426/606, FR 244/329/768, RL 250/335/721, RR 292/420/654 mm.
- No loop meets the 14 AWG wire's flexing bend radius (R54, from the wire datasheet cited in the Fusion review).

**4. Check results**
- **Static, frame B** (`fastcheck-static-asm_lite_hb-harness.json`, assembly hash `74f6e89d`, 150 bodies): no existing overlap changed. Expected overlaps, which are the changes requested in section 5:
  - floor;
  - deck slot;
  - bay bracket windows;
  - block keeper (412/442 mm³).
- **Real static overlaps:**
  - the knee run hits the FR and RL carriers (780 mm³);
  - the pitch loop's entry into the thigh port hits the thigh (38–148 mm³);
  - the hip-to-knee CAN stub hits the carrier on all four legs (34 mm³), because there is no window at 315°.
- **Sweep, frame B, 698 poses:** contacts on 690 poses. Apart from 8 existing touches between motors and adjacent leg parts, all of them involve harness pieces.
- Two contact types are artefacts of attaching whole loops rigidly to the carrier or thigh in the sweep:
  - the roll loop meets its own gate run;
  - the pitch loop's carrier and thigh halves touch each other (6 poses).
- **Real pinches:** pitch loops at self-right and sit poses.
  - The RR thigh strand enters the carrier by 3.0 mm at hip 147°.
  - The RL and RR strands enter the roll retainer by about 1.0 mm.
  - FL/FR overlap by up to 0.6 mm at hip −85°.
  - The FR knee run hits the sensor fascia by 0.65 mm at self-right.
- **Gaps:** smallest gap 0.0034 mm, between the FL pitch loop and the sensor fascia during a turn. Walk and trot are otherwise clear. The closest pair of existing parts is still the thigh and pushrod at 1.25 mm.
- **Frame A** (assembly hash `4ad1cd42`): the same leg results, plus:
  - the gate run hits the frame A end wall foot (488 mm³, 3.3 mm deep);
  - the A floor overlaps the trunks and feeds (up to 1,700 mm³);
  - the roll loop touches the A floor by 0.9 mm on 439–508 poses.

**5. Changes needed from others**
- **Floor and frame A floor (`a_floor`):** a smooth pocket 34 mm deep at the -Y bay.
- **-Y side door:** 34 mm taller over the bay.
- **Bay bracket:**
  - extend 34 mm down;
  - open windows in the web over X ±72 in both plug bands (Z −80..−50 and 19..49), keeping the end columns and a top flange, so there is 20 mm of grip room behind the plugs;
  - a window near X −90 for the link cable;
  - mounting bosses for the breakout.
- **Cover:** a rear step for the computer power board, as in section 1.
- **Deck:** one slot H2 at X 76..96, Y −57..−41, for the 4 CAN cables, both battery pairs and the link cable.
- **Block keeper:** notches 28 mm wide at X ±51 (Y −41..−36.7, full height). Today it covers the receiver's battery lead exits.
- **Carrier:**
  - a lead window at 315°, for the hip motor's forward port;
  - a clamp boss at the lower window;
  - a channel for the knee run, or a new route.
- **Frame A end walls:** open the bottom gate at |Y| 36..48 below Z −34, or the harness moves to |Y| ≥ 52.
- **Thigh:** the cable port (20 × 16.3 mm) is too tight for a Ø8 bundle plus its plug.
- **Head (sensor fascia, cameras):** about 1 mm more clearance from the front pitch loops.

**6. Assumptions and unverified items**
- Connectors are assumed to plug in radially, not axially.
- The chain order is assumed to be roll, hip, knee.
- Positions of the core's link pads, the battery posts (assumed X 10/55, Y 56) and the breakout's mounting holes are assumed.
- The computer power board's cooling above the logic board (it needs a metal plate or about 300 LFM of air) is unchecked.
- The lidar scan height is unknown.
- The series jumper between packs is modelled as two pairs, which overstates the space it takes.
- Cable sizes: 14 AWG Ø3.6, CAN Ø4, 8 AWG Ø6.5; bundles assume 75% fill.
- The electronics notes' 15 mm cable room is about 5 mm short of D41's bend radius.
- The rear-leg pitch loop orientation is unverified over the 13–152° hip range.

**7. Tool problems**
- **Pipe along a 3D spline refused:** the kernel rejects the sweep with "SMLib… Control Net doubles back". My estimated minimum radius is 7.6 mm against a 5 mm pipe radius (my estimate, not the kernel's curve). Reproducer: `scratch/harness/repro/pipe_spline_sag.json`. Straight segments with fillets work.
- **3D-sketch fillet ids:** fillets need the `w` wire ids; using `l1` gives "`a` must be a line".
- **No way to add bodies to group designs:** `assemble.py` has no hook for this, so I re-ran copied private scripts with `scratch/harness/make_asm.py`.
- **Slow static check:** 146 s at 150 bodies.

**Breakout board and wiring** (for the project report)
No location in the current body meets the breakout board's service rules: every candidate falls 24 to 96 mm short. The selected layout swaps two power boards. The breakout stands upright in a -Y bay deepened by 34 mm, and its fuses are reached through the side door. The computer power board stacks above the logic board under a raised rear cover. All twelve motor power leads run through the lower corridors and leave through the end-frame bottom gates. Each roll joint is crossed by a 90 mm slack loop sized for ±62°. Each hip pitch joint is crossed by a rolling loop on a 49 mm radius. A 698-pose clearance sweep passes for walking and trotting. Self-righting and sitting pinch the pitch loops by up to 3 mm. Several bends remain below five times the cable diameter.

Files are in `/home/sunil/git/oddstride/tinfox/solidcraft/`:
- `parts/harness.json`
- `scratch/harness/gen_harness.py`
- `scratch/harness/gen_board_stack_hb.py`
- `scratch/harness/board_stack_hb.json`
- `scratch/harness/make_asm.py`
- `scratch/harness/runs.json`
- `scratch/harness/loopsize.json`
- `scratch/harness/loops/`
- `checks/fastcheck-static-asm_lite_hb-harness.json`
- `checks/fastcheck-sweep-asm_lite_hb-harness.json`
- `checks/fastcheck-static-asm_lite_A_hb-harness.json`
- `checks/fastcheck-sweep-asm_lite_A_hb-harness.json`