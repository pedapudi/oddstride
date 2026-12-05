# Follow-up 10: close the harness (coordinator, 2026-12-05)

Same hard rules. Good progress: 698 poses clear at 2.09 mm. Close the rest:

1. **Full-roll tuck: 43 cable-to-part overlaps.** Fix them in the geometry (anchor positions, bow lengths, channel walls on the roll barrel), then re-run both the tuck extremes and the 698-pose sweep: zero overlaps, ≥ 2 mm everywhere. Report the worst pair in each.
2. **Knee feeds 414–534 mm against the 0.4 m Tinfox rule (`electronics/DECISIONS.md` D78, D80; read-only).** First shorten them geometrically: the knee motor sits at the hip on Tinfox, so route its power lead with the hip-pitch lead through the same crossings and anchor the breakout exits nearest each hip; state the shortest feasible length with the path. If it still exceeds 0.4 m, do not change the rule yourself: compute, for the real length, the loop inductance, the drop at the 40 A peak and the rail overshoot at the breakout for a 40 A step, compare with 0.4 m, and report it so the coordinator can decide.
3. **Apply the materials table** (ASA skins, PAHT-CF rack, thinner walls where the table allows) and re-check the 2× load stresses with each material's allowable.
4. **Close the remaining open items:** pack capture (latch to the pack rail, release button reachable, 135 mm pull path), cable seals at the pan openings, motor tails to their motor connectors, and one-cover access to the upper boards (motor core, logic) — say what opens and with how many screws.
5. Re-render `chassisD_studio.png`, `chassisD_harness.png`, `chassisD_exploded.png`. Final message under 300 words.
