# Round 11: rulings on the second full reviews

Reviewers: Codex and Fable, each alone on the same frozen files (162 files, hashes checked). Codex: 0 critical, 1 major, 4 minor. Fable: 0 critical, 0 major, 9 minor. Both found no fault on board 2 or the logic board that should stop layout; Fable said the same of board 1, Codex asked for C1 first. Evidence: `REVIEW.md` in each frozen copy. C = Codex, F = Fable.

| ID | Finding | Ruling |
|---|---|---|
| C1, F1 | DONE divider fails at both ends: too low to read near 30 V, up to 5.76 V near 58.8 V | Fix: one 2N7002 and a 10k pull-up to the expander's supply in place of the two resistors (bit inverted, record in `CONTRACT.md`). Check both levels from 30 to 58.8 V, after sag, with the zener at its limits and the expander's supply at its limits and off |
| C2, F5 | P09 was mistaken for brake bias. LM393 input current missing in the start logic; re-arm wait can be 2.79 s against 3 s; capacitor minimum differs between two checks | Fix: S1, plus bias current, 5.35 V rail and one capacitor minimum in both the check and the simulation; use 73.8 ms in the start check. If 3 s is still missed, change one value |
| C3 | Brake ripple counts four capacitors after a stop; only three are on the rail | Fix the check (39 % by Fable, 29.6 % idealized by Codex: show both states with one stated method) and the bench item. No capacitor added |
| C4, F8 | PCH_DRAIN class says 6.2 A for 0.14 s; really 24.8 A for up to 0.23 s; a fifth resistor was counted; stale rating rows | Fix the numbers and the checks. Add the switch-on surge at low capacitor resistance |
| C5, F6 | Overload heat is checked at 177 A; some boards can carry 242 A for the full wait | Evaluate at the highest short trip, with the heatsink credit stated. If it fails without the heatsink, the fix may not lower the 100 A path or any motor peak (D42) |
| F2 | Timer capacitor: leakage has no source, hot place, a short disables the overload trip silently | Read the maker's insulation resistance and use it hot. Place off the hot copper, away from plugs, edges and screws. Remove the substitute unless it passes |
| F3 | Datasheet retry time is 83 min with 220 uF | Fit a 100k across the capacitor (the sheet's latch-off wiring) if the trip stays guaranteed with the leak of F2; re-check the trip times. Bench item: trip, then re-arm at once |
| F4 | P08: 82.3 V needs a stated battery loop | Count the link capacitor, state the rules (link and its fuse in before a 12S to 14S battery; loop about 2 uH or less), keep OPEN |
| F7 (closed by D45) | With an RS04 and a 50 A fuse, the fuse does not protect wire or plug against a 50 to 100 A partial short | Recorded consequence of D42, reported to the owner. Give the XT30 rating rows the RS04 case. No part change: the motor's own plug is of the same family |
| F9 | Weak-side pull current is at the edge of the sheet's condition | Fit 1k pull-ups if the display's own pull-ups keep the total under 3.5 mA and every low level still passes; else record why not |
| S1 | LM2903B in the four LM393 places | Accept |
| S2 (Codex) | 2N7002DW for Q_V5_OK/Q_V5_KILL and Q_PCOFF/Q_PCOFF_BLK | Accept only if one failed package cannot defeat the E-stop path or join two independent protections |

## Fuses closed (D45)

One clip type on all outlets: the 30 A clip already used on the XT30 outlets replaces the 40 A clip (48 in stock). No motor draws more than 26 A steady. Fuse and wire analysis stops here; checks that only study fuse curves, let-through or wire heat behind a fuse become one short table in `CHANGES.md` and bench items. C5/F6 covers the transistors only, not fuses or wire.

After these fixes: each gets a check that fails on the old design. Then a delta review of the changed parts only, by both families, ends the circuit loop (LOOP.md). Reviewers may stop layout only for something that cannot work, can damage hardware in normal use, or cannot be built. Everything else goes on the bench list.
