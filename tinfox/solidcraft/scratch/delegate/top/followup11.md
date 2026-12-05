# Follow-up 11: motor tails and terminal bends (coordinator, 2026-12-05)

Same hard rules. The coordinator accepted rear knee leads up to 0.55 m on your computed comparison (`electronics/DECISIONS.md` D86); keep the front ones within 0.4 m.

Close the last harness items:
1. **16 motor-tail overlaps in the standing check:** route each tail from its last anchor to the motor connector using the RS02 connector's real position and mating direction, with the tail's bend radius per its cable. Then re-run standing, both tuck extremes and the 698-pose sweep: zero overlaps, ≥ 2 mm.
2. **Front terminal bends below R11.7:** move the anchor or turn the exit so each bend meets its cable's minimum radius (state the radius rule used per cable).
3. List what remains for bench only (rail capture, seal compression, side-exit mates), each with the measurement that closes it.
4. Re-render `chassisD_harness.png`; final message under 200 words.
