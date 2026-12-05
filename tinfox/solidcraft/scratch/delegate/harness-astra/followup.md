# Follow-up: finish the harness (coordinator, 2026-12-05)

Same hard rules. Good work: every cable clears hardware by ≥ 2.019 mm in all 701 checks and all leads meet D86. Close the rest:

1. **Lead-to-lead overlaps are a modelling choice, not a defect.** Conductors that share a route are one bundle and touch by design. Merge leads that share a path into bundles (bundle OD from the conductor ODs with a stated packing factor), re-check bundles against hardware (≥ 2 mm), and check lead-to-lead or bundle-to-bundle only where two runs move relative to each other or belong to different routes (≥ 2 mm, or a stated sleeve/abrasion guard where they must cross). The rear-left fixed hip feed crossing the knee-positive lead is such a case: fix it.
2. **Undo the 11.69° rotation of the front-right stator hole pattern** unless the identical change applies to all four corners from one common part definition; corner-unique frame geometry breaks part commonality. Solve its route another way.
3. **Three blocked connector withdrawals** (lower front-left roll, both lower front hip-pitch): re-route those leads so the withdrawal axis and puller space are clear, or show withdrawal with the belly pan off as the service step (state which and why).
4. **Rear-left knee CAN guide 139° tangent discontinuity:** make it tangent-continuous at its bend radius.
5. Re-run standing, both tucks, the 698-pose sweep; render `chassisD_harness.png`. Final message under 200 words.
