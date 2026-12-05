# Follow-up 3: the clearance rule by relative motion (coordinator, 2026-12-05)

Same hard rules. (Your last run exited 1 only because it could not write report-3.md; the report is fine.) Many remaining "failures" come from applying one 2 mm rule to every pair. The requirement is about abrasion and pinching, which only happen between things that move relative to each other. Apply:

| Pair | Rule |
|---|---|
| Fixed segment vs body-fixed hardware (pan, combs, carriers) | Clipped runs may rest on the surface: no interpenetration (≥ 0 mm), lying in a raceway/channel where the pan provides one. Add the pan raceway depth where the bundle needs it (the pan is printed). |
| Any segment vs hardware moving relative to it (legs, motors on the other side of a joint, cams) | ≥ 2 mm |
| Two segments sharing an anchor | excluded at that anchor (they meet by design); ≥ 0 mm elsewhere if they ride together |
| Segments that move relative to each other | ≥ 2 mm, or a stated abrasion sleeve where they must cross |
| Connector mate envelopes (MateXXHip1 …) | clear at rest, so the plug can be withdrawn |

1. Classify each pair by this table (motion from the joint each segment's ends attach to), re-evaluate standing, both tucks and the 698 poses, and fix only the real failures: the mate-envelope intersections at the front hips, the left/right UpperHip crossing, the roll-moving vs knee feeds at the hip fan-outs (0.12–0.93 mm, relative motion), and any pan interpenetration (deepen the raceway).
2. Report a table: rule class, count, minimum, worst pair, before and after. Re-render. Final message under 200 words.
