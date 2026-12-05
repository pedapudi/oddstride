**Free volumes for a 90 x 70 board (M = measured from builds, E = estimated).** Frame B and A bodies read from `build/asm/body_group.sc` and `build/asm_A/body_group.sc`; roll motors from `build/asm/tinfox.sc` (RS02: X 98..143.4, |Y| 28.8..107.3, Z +-39.2 [M], rear mirrored). Packs X +-94.2, Y -36.2..98.4, Z -46..42.9 [M]. Bay: door inner Y -94, bracket Y -80..-58.4 on X +-96, comp power board X -62.5..52.5, Z +-45 [M]. Vertical room under deck is Z -46..49.25 (95.25) [M].
"Rear same?" compares with the front. T = trunk to the hip bottom gates (|X| 139, |Y| 40, Z -38); limits roll <= ~290, hip RR <= 158, FL <= 175, FR/RL <= 250-265, knee fine (E, +-40).

| # | Location | Frames | Free box X / Y / Z (mm) | Board it takes | Access | Rear same? | Link / T (near gate, far gate) | Misses; largest that fits |
|---|---|---|---|---|---|---|---|---|
| 1 | -Y bay ends beside comp board | A,B | front 52.5..96 / -94..-58.4 / -45..49 (bracket bounds); rear -96..-62.5 | none | -Y door | rear 33 vs 43 long | ~300 / 170, 250 | 90 long misses by 47 (front), 57 (rear). Max 43 x 70 (front), 33 x 70 (rear) |
| 2 | -Y bay instead of comp board (board upright, parts to the door) | A,B | front 6..96 / -94..-41 (packs at -36.2) / -46..49; rear mirror | 90 (X) x 70 (Z), one 90 edge carries 6 plugs facing up or down; 70+25 = 95 vs 95.25 | -Y door off (plugs and fuses) | Same; rear X -96..-6 (comp board must move) | ~300 / 170 (own side), 250 (far side) | Fits with 0.25 mm Z slack and no second plug row. Far-side legs FL (front) and RR (rear) T 250 gives hip 475+ (miss) |
| 3 | +Y side above/beside packs | A,B | X +-94.6 packs to Y 98.4 (door 94); above packs Z 42.9..49.25 | none | n/a | same | n/a | 6.35 high, 15.6 wide (between packs) |
| 4 | Under cover, front of core | A,B | 99..101 / +-93 / 52..100 | none | cover | n/a | n/a | 2 mm (inner wall X 101 [board_stack notes]) |
| 5 | Under cover, rear of logic | A,B | -141..-133 / +-93 | none | cover | n/a | n/a | 8 mm, holds USB bend room |
| 6 | Above boards, under roof | A,B | core 105.5..106.6; logic 94..~100-107 | none | cover | n/a | n/a | 1 to 13 mm |
| 7 | Under cover, side strips | A,B | +Y of logic X -91.7..-23 / 56..93 / 52.4..~100; core sides Y 65..93, X 62..99 (screw wells) | about 60 x 35 flat or 65 x 40 upright, no plug zones | cover off | rear: XT60 zone X -132..-92 occupied | ~100 / 250+ (E) | 90 x 70 misses by 30 and 30 |
| 8 | Deck outside cover, front | B: 112..145.45 / 48..97 (cradle +-48); A: 112..132.8 | none | head side | no rear deck | ~200 / 120 (E) | 33 (B) or 21 (A) wide; max 33 x 49 |
| 9 | Between roll motors / end frame or wall inner face | A,B | front 98..132.45 (A 132.7) / +-28.8 / -46..46.4; rear mirrored (rear block, A: X -132.8..-116.9, Z 36.5..49.2 [M]) | upright YZ: 55 (Y) x 67 (Z) with one plug row on a Z edge facing up or down | cover and deck slot, or from below with belly pan | same | ~270 / 90, 90 (E) | Plug hand room only 14 to 34 in X, misses 20 by about 6; 90 x 70 misses by 33 in Y |
| 10 | Under floor, each end | B: -112..112 / +-45 / below -49.2 (thighs sweep |Y|>49 E); A: floor bend near end unverified | 90 x 70 flat, plugs facing +-Y, board upside down; pocket about 45 deep (E) | belly pan off | same | ~290-340 / 190, 190 (E) | D58 pan needs a pocket, A bent floor unchecked; fits otherwise |
| 11 | Inside side doors | A,B | pack to Y 98.4 beyond door 94 on +Y; -Y inner face is row 2 | none | door | same | n/a | none |

**Recommendation**
1. Best front and rear: row 2, one board each end, mirrored, upright on the -Y bay (front X 6..96, rear X -96..-6); the comp power board must move.
2. Fallback with the best leads: row 10 (belly pocket) at each end, centred, T about 190 (E), but with a pocket in the belly pan.
3. Envelope for both ends and both frames: 90 (X) x 70 (Z) x 25 (Y thick incl. 19 fuse + 1.6 PCB), plugs on one 90 mm edge only (facing up or down), 6 outlets.
4. Nothing else is big enough: rows 4 to 9 and 11 miss by 30 mm or more (rows 4 to 6 by 80 mm or more); row 9 takes only 55 x 67.

## Check against the designer's envelope (A: 86 x 119 in plane, +40/-8; B: 157 x 67 in plane)
Link lengths lug to lug are E, +-50; limit 500.

| Location | A fits? | B fits? | Misses (mm) | Link |
|---|---|---|---|---|
| 1 Bay beside comp board | no | no | A 43 (front) / 53 (rear) short in X; B 113 | n/a |
| 2 Bay replacing comp board, upright | Plug edges facing up/down: no, Z 119 vs 95.25 (miss 24). Plug edges facing +-X (86 along Z, 9 spare): yes for ONE board (X 119 of 192); two need 238 (miss 46) | One board only (X 157 of 192, 42 + 25 = 67 in Z); second board misses 122 | A: 24 or 46 | front ~260, rear ~300; 40 above to -Y door needs Y 49.6 of 53 (door off), closed door 20 ok |
| 3 +Y / above packs | no | no | 6.35 high | n/a |
| 4 5 6 Under cover front, rear, above boards | no | no | 1 to 13 mm thick | n/a |
| 7 Under-cover side strips | no | no | A 30+ (Y 37); B 39 in X and 30 in Y | ~100 |
| 8 Deck outside cover (front only) | no | no | 33 x 49 | n/a |
| 9 Between roll motors, end frame face | no | no | A 28 (Y 57.6 vs 86) and 27 (Z 92 vs 119); B 65 (157 vs 92) | ~270 |
| 10 Under floor, one per end | Yes, plug edges facing +-Y, 86 along X: X 6..92 front, -92..-6 rear (within +-112). Y 119 needs +-59.5 vs thigh sweep est. +-49: miss about 10 (E, unverified) | Yes on its own (157 along X, 67 in Y); two overlap in X so need Y offset 134 vs 98 (miss 36, E) | A 10 (E); 86 along Y variant: X 119 each, overlap 14 | ~340 |
| 11 Inside doors | no | no | none | n/a |

**Answer to the designer**
1. Choose A. It fits in the belly pocket at both ends (row 10): board plane horizontal, components down, plug edges facing +-Y, 86 along X, link end (short edge) facing body centre; rear is the front turned 180 deg about Z. Link ~340 each.
2. Conflicts: pocket about 45 deep (8 below + 1.6 + 40 above, E) breaks the smooth belly pan (D58); thigh sweep at |Y| 49..59.5 must be verified (miss about 10, E); pan off to reach plugs and fuses.
3. Bay (row 2) takes A at only one end (plug edges facing +-X, one board), so it cannot give one design at both ends.
4. Hole pattern: four M3 corner holes only (180 deg symmetric); a fifth hole would break the front/rear identity unless it is mirrored.
