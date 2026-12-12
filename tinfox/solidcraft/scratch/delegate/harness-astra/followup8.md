# Follow-up 8: make the shared model match the release (coordinator, 2026-12-05)

Same rules as follow-up 7. The promotion is close; three differences from the private release remain:
1. **Hip carriers:** the shared model uses stock carriers, which block all eight hip connector withdrawals and hit four bundles. Promote the port-windowed carriers from the release (as the shared carrier definition used by all four corners, one common part), and confirm the carrier's strength is unchanged at the window (state the section and stress at the hip peak load).
2. **Standing clashes:** crown–door jamb and bridge–rack guide. Find why they differ from the release (likely a dowel/offset or a definition that did not carry over), fix at the cause, and confirm zero.
3. **PCB overlaps in simplified geometry:** check the five against the real board outlines and keep-outs (`electronics/tools/out/*/` board files, read-only); fix the placement or the simplified envelope, whichever is wrong.
Re-run the standard checks (static, 698 sweep, harness 701 poses, connector withdrawal). Update REPORT/STATUS and the quote pack if any exported part changed. Final message under 150 words.
