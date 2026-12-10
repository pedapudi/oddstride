# Critical pin-by-pin review: logic

## Rules (read first)
- **Do not delete, move or rename any file. Do not run git commit, push, reset, checkout, clean or rebase.** This directory is a throwaway copy of the repository; the only file you create is `REVIEW-logic.md` in this directory's root (plus scratch files under `scratch-neon/` if you need them).
- Do not sign in anywhere, buy anything, submit forms or post anything. Reading public web pages and datasheets is fine.
- No sudo. Do not kill processes you did not start.
- Refer to the board's owner as "the owner" (they/them).

## Purpose (the owner's words)
"for each PCB, give neon ample context on the components, what subsystem they add up and the relevant functionality, and have neon check every component pin-by-pin for the intended subsystem. this is a critical review that everything is both wired up correctly and that the subsystems achieve their goal."

The owner will order this board from JLCPCB (assembled) and wants it to work the first time; a respin of the core costs about $800 and weeks. Earlier the owner ruled that wiring and pin maps "must be validated entirely before an order is placed", not on a bench. You are the independent reviewer: trust nothing in the repository's own notes or checks without confirming it against the part maker's datasheet. Earlier checkers missed real errors, so look hard.

## What you have
- `REVIEW-CONTEXT.md` (this directory): the board's purpose, each subsystem's goal, and **every part grouped by subsystem with its value, MPN, LCSC number, footprint, the designers' notes, and every pad -> pin name -> net**. Generated from `electronics/logic/parts.csv`, `electronics/logic/netlist.csv` and `electronics/logic/subsystems.csv` (those files are the design's source of truth; the layout is built from them).
- Board design notes: electronics/logic/DECISIONS.md, electronics/logic/CHANGES.md (latest sections), electronics/reviews/readiness/MCU-PINS.md, electronics/reviews/readiness/logic-findings.md, electronics/CONTROLLERS.md, electronics/COMPUTE.md. Project-wide decisions: `electronics/DECISIONS.md`.
- Aids, not authorities: `electronics/reviews/readiness/pins/*.csv` (pin tables extracted earlier; some rows are marked UNSURE), `electronics/reviews/readiness/PIN-AUDIT-*.csv`, `electronics/reviews/readiness/FOOTPRINT-AUDIT.csv`, `electronics/reviews/readiness/data/logic-pads.csv`.
- Boards this one connects to: pdn2 (electronics/pdn2: 12 V feed, J_PDN_TELEM_QWIIC), the XIAO ESP32 supervisor and XIAO STM32C5 limb modules (pinouts per Seeed), the RobStride motor CAN harness (electronics/ACTUATORS.md), the Orange Pi Zero 3W (electronics/COMPUTE.md).

## What to do
1. **Every component, pin by pin.** For each part with more than two pins, and every polarised two-pin part (diodes, electrolytic/polymer capacitors, LEDs, connectors), get the maker's datasheet (maker's site preferred; LCSC's copy of the maker's PDF if the maker's site refuses; cite document number, revision and page). For each pin: datasheet pin number and function for **the exact package of the MPN/LCSC part** -> the footprint pad number -> the net it is on -> is that the right connection for what this subsystem must do? Check unconnected pins against the datasheet's instructions (float, tie, or must-connect; exposed pads; NC vs DNC). Check that the footprint named matches the MPN's package. Check the LCSC number is that MPN.
2. **Every passive in its role.** Value, voltage/power rating and dielectric against what the circuit needs at this board's worst case (10S-14S packs up to 58.8 V on the core and pdn2 inputs; plug-in and regeneration spikes where relevant).
3. **Each subsystem achieves its goal.** From the values and the datasheets, work out the key behaviour (thresholds, set points, timing, gains, enable logic, default states at power-up and when the controlling MCU is off or in reset, fault behaviour) and say whether it does what the goal in REVIEW-CONTEXT.md says. Recompute rather than accept the notes' numbers. Name any mismatch between the notes and what the parts actually give.
4. **Interfaces.** Each connector's pinout against the mating board or cable (open the other board's parts.csv/netlist.csv), signal levels across the boundary (3.3 V vs 5 V tolerance, pull-ups on both ends), and power/ground return.
5. **Nets as a whole.** Nets with only one connection, power nets with no source, outputs fighting outputs, inputs left floating, pull-ups to the wrong rail, swapped differential pairs, swapped I2C SDA/SCL, CAN H/L.

## How to report
Write `REVIEW-logic.md` with:
- A findings table first, most severe first: **Error** (board will not work or will be damaged: must fix before ordering), **Risk** (works only in some cases, or margin thin), **Note** (documentation mismatch, cosmetic). Each finding: part ref(s), pin(s)/net(s), what is wrong, evidence (datasheet doc, rev, page/table/figure), and the fix.
- Then, per subsystem: a pin-by-pin table for every multi-pin part (ref, pad, datasheet pin name, net, OK/finding), and a short verdict on whether the subsystem meets its goal with the numbers you computed.
- A list of anything you could not verify and why (datasheet unavailable, ambiguous package), so the owner knows what is still open.
Say how sure you are of each finding. Be thorough: cover every part, not a sample. Finish every step before replying.

## Final message
Under 600 words: counts (parts checked, errors, risks, notes, unverified), and every Error and Risk in one line each.
