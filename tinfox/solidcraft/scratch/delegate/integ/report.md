Both frames rebuilt. **Neither 698-pose sweep evaluated a pose.** The checker requires the protected `joint_range.json`, so sweep collisions, minimum gaps, pairs and poses are unavailable. Wall time was **20m 04s**.

| Check | Frame B | Frame A |
|---|---|---|
| Static overlaps | 4 expected tray bolts, 0.200–0.202 mm | 4 expected tray bolts, 0.206 mm |
| Leg removal FL/FR/RL/RR | All clear, 0.500 mm each, housing–end frame | All clear, 0.500 mm each, housing–floor |
| Pack R/L | Both clear, 0.1399 mm each | Both clear, 0.1399 mm each |
| Cover / door / panel | Clear, 0.500 / 0.300 / 0.300 mm | Clear, 0.500 / 0.300 / 0.300 mm |
| Tool paths blocked, hip / deck / cover | 0/8 · 5/20 · 0/4 | 0/8 · 11/14 · 0/4 |
| Native pairs returned | 149/149, zero overlaps | 152/153, zero overlaps |
| Frame mass | **1510.53 g**, floor, deck, 2 end frames | **1458.69 g**, a_floor, a_deck, front/rear end walls, 2 stop blocks, rear block |
| Screws | 28 | 24 |

Leg swaps cleared with covers installed. Native comparison left A’s `EndWall (2)`–`Floor` mesh contact unresolved. The script includes the tray as an obstacle and omits tray lift and tray-fastener access.

**A rear deck-to-bar screws, Ø4.5 mm straight tool**

| Screw coordinates X,Y (mm) | Tray installed | Tray lifted out |
|---|---|---|
| −128.75, ±28 | Both blocked. Logic/rear breakout/UpperTray | Both blocked. Logic remains |
| −120.875, ±28 | Both blocked. Logic/rear breakout/UpperTray | Both blocked. Logic remains |

Logic PCB/envelope depths were **0.81/2.13 mm** in both configurations. Rear breakout depths were **0.81/2.08 mm**. Tray depths were **2.01/1.86 mm** by X row. Five shared deck paths hit board/tray geometry, up to **1.73 mm**. A’s two front-tab flags hit `EndWall` **0.04 mm** from the wrong side.

At **590 N**, A’s stop-bar bending was **11.49 MPa**. Web bending reached **18.24 MPa** at the contact edge, above the **15 MPa** PETG-CF allowable with YZ layers. The 6061-T6 pair estimate is **$80–180**. Shared tray and spacers weigh **281.18 g**.

[Results, calculations and every blocker depth](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/integration/results.txt) · [Phase notes](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/phase2-notes.txt)