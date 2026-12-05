# Close the Tinfox chassis D motor harness

## Hard rules (read first)
- **Write only in `scratch/topD/`, `scratch/sweepD/`, `scratch/delegate/harness-astra/` and `renders/chassisD_harness*.png` under `/home/sunil/git/oddstride/tinfox/solidcraft`. Never write `parts/`, `frames/`, `build/`, `params.json`, `checks/`, `fusion_native/`, or anything under `/home/sunil/git/oddstride/electronics/` (read-only). Delete nothing; move superseded files to a `superseded/` subfolder.**
- **No git commands. No sudo. Never stop processes by name.** No orders or uploads. No design-brand names. No personal or project names in web queries.
- SolidCraft CLI only through `bin/sc`; heavy runs under `ulimit -v 24000000`. Private assemblies with `TINFOX_ASM_TAG`. `checks/fastcheck.py` refuses components placed twice: use the 698-pose sweep step the previous agent used (`scratch/sweepD/joint_range.json` and its sweep script).
- AGENTS.md rules apply: no undercuts on machined parts, DFMA, ISO 4762 M3/M4, fundamentals not fitting.

## Why you
A Sol agent took the harness from 33 overlaps to a clean 698-pose sweep with modelled bows, then failed when the motor tails were routed to the real RS02 connector ports: standing and ±62° tuck give 22/22/26 overlaps and the sweep 41 pairs. The hip connector mate envelope intersects all four cable carriers, the rear roll CAN returns hit the pack supports, the rear knee bypass is 0.38 mm from a roll retainer, and the front-left outbound hip CAN tail has no route.

**The structural cause:** the carriers and anchors were placed from the breakouts outward, before the motor connector envelopes were known. Rebuild the harness the other way: **start at each motor port** (RS02 STEP port datum, its mating direction and the full mate/unmate envelope reserved as a keep-out for the connector and a hand or tool), then the tail's bend at 5× OD (R11.7 power, R13.0 CAN), then the joint bows (roll and pitch crossings, which pass today), then the fixed runs to the breakout outlets. Move carriers, anchors and pack-support details to fit that path; small body edits are allowed if they keep the approved silhouette, the twist (0.26°), stresses and the pack pull path.

## Read first
`scratch/delegate/top/report-9.md` … `report-12.md`, `scratch/topD/close_harness_notes.md`, `scratch/topD/motor-tail-fit.md`, `scratch/topD/harness_release_notes.md`, `scratch/topD/dfma_assembly.md`, `/home/sunil/git/oddstride/electronics/DECISIONS.md` D74, D78, D80, D86 (front knee leads ≤ 0.4 m, rear ≤ 0.55 m, CAN daisy-chains from the hip).

## Done means
- Standing, tuck −62° and +62°, and the 698-pose sweep: **0 overlaps, ≥ 2 mm** for every cable segment against every solid, with the connector mate envelopes kept clear at rest.
- Every bend ≥ its 5× OD radius; lead lengths within D86.
- Every motor connector can be mated and unmated with the leg installed (state the hand/tool access).
- Report: `scratch/delegate/harness-astra/report.md`, also the final message, under 300 words: per check the minimum and worst pair, lengths, what moved, bench items left. Re-render `renders/chassisD_harness.png`.
