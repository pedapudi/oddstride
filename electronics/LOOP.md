# Review loop

Both boards repeat this loop until it has nothing left to fix. The designer of a board never reviews it alone.

1. **Fix.** The designer closes every open item in `CHANGES.md`: fixed, rejected with evidence, or a choice for the owner.
2. **Check by script.** `verify.py`, KiCad ERC and DRC with schematic parity, netlist match, part-number checks, switch ratings.
3. **Simulate.** SPICE for startup, precharge, short circuit, emergency stop, braking, hot plug and supply stability, over tolerances and temperature. After layout: DC voltage drop, copper heat and via current from the real copper; supply impedance against a target; loop area of switching supplies; impedance, skew, return path and termination for USB and CAN pairs; isolation distance on every layer.
4. **Review.** Independent reviewers from different model families, who do not see each other's findings.
5. **Simplify.** Reviewers propose part, part-type and net removals. A proposal is accepted only if function, safety margin, ease of use and the checks above are kept.

A finding counts only when it has evidence: a datasheet value, arithmetic, a simulation or a layout measurement. Rejected findings keep their reason, so they are not argued again without new evidence.

## How the loop converges

- **One arbiter.** The coordinator settles disputes between reviewers and designers, using the priority order in `DECISIONS.md`. Reviewers report; they do not redesign.
- **v8.6 is the floor for function.** Every stated v8.6 function and rating (watts, amps, ports, cables, data rates, sizes) is listed in `CAPABILITIES.md` beside ours. A lower number is a fault unless the owner chose it, or evidence shows v8.6 could not deliver it. "Parts only go down" never outranks this.
- **Budget by real robot setups too.** Add up real loads for each robot beside the everything-at-maximum sum. Name whatever reservation squeezes a feature before shrinking the feature.
- **Owner means the owner's own words.** A decision is marked owner only with a message that says it. Anything else is provisional and is listed for the owner.
- **Both ends of an interface change together.** A mismatch between boards is a fault; a cable that hides it is not a fix.
- **Faults and preferences are different.** A fault breaks a requirement, a rating or a check, and shows the failing numbers. Anything else is a preference and changes nothing.
- **Settled stays settled.** A settled choice reopens only with new evidence that meets its "reopen if" condition. "Another way is also good" is not evidence.
- **No going back.** A change that undoes an earlier one must show the new fact the earlier decision lacked.
- **Parts only go down.** A part may be added only to fix a proven fault. A simplification is accepted only if it removes parts or part types and is no worse on every higher priority.
- **Every fix gets a check.** Each fixed fault adds a test to `verify.py` or a simulation, so it cannot return unseen.
- **Batch and freeze.** A round's accepted changes go in together, then the files freeze for the next review. Order: circuit, then parts, then placement, then routing. A frozen stage reopens only for a proven fault, not a simplification.
- **Later rounds narrow.** Round 1 reviews everything. Later rounds review what changed and what it touches. The final round reviews everything once more.
- **Oscillation stop.** If one question flips twice, work on it stops. The arbiter runs one decisive calculation or simulation. If that cannot settle it, the safer option stands and the owner is told.

**Stop when** every script and simulation passes and a full review on frozen files, by two different model families, finds no valid fault and no acceptable simplification. A valid CRITICAL or MAJOR finding restarts that full review. A MINOR fix gets a focused recheck of what it touched.

**Limits.** The loop does not weaken a check, skip a failing case or drop a margin to finish. Passing means no known problem remains in what was checked. It does not replace bench tests of a built board. Values that must be measured stay listed as open.
