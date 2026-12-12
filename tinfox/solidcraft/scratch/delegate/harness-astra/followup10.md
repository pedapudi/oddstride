# Follow-up 10: slack loops above the actuators (owner, 2026-12-05)

Owner: "For the harness: the main slack loops for the actuators needs to be above (not below) the actuators. Harness hanging down means it might drag against the ground and get caught on things."

Same rules as follow-up 7 (shared model). Requirement and basis: no harness part may hang below the actuators or the belly pan, in any pose, because a low loop drags on the ground and snags. Concretely: every moving loop (roll and pitch bows) and every slack reserve sits above the hip actuators' axis line and above the roll housings, routed over the top of the actuators; in all 698 poses and both tucks, no cable point is lower than the lowest point of the body/actuator envelope at that corner (state that height per corner), and no loop protrudes outside the body/leg silhouette where a branch could catch it.

1. Re-route the roll and pitch crossings over the top of the actuators (from the upper body exits, over the roll barrel's upper half, down to the motor ports only as fixed tails). Keep bend radii, D86 lengths and the relative-motion rules.
2. Re-run standing, both tucks, the 698-pose sweep and withdrawal (0.80 mm stack-up). Report the lowest cable point per corner against the envelope, and the snag check.
3. Update REPORT/STATUS, `chassisD_harness.png`. Final message under 150 words.
