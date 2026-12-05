# Logic board, round 2

Batch from the Codex review (`reviews/logic-round2-codex.md`) and the arbiter. The review is evidence, not orders: check each item, fix it, or reject it with numbers.

## Faults to close

| # | Fault |
|---|---|
| L1 | Verifier passes broken boards (reproduced by the arbiter where noted in the session). Tests must use the real connectivity, values and cross-board loads, and read `../pdn/`. Add a test that breaks each important input and must fail |
| L2 | 12 V total about 248 W with the Jetson port at 120 W (205 W at 78 W) against 150 W. Shared with the power board; owner picks from costed options |
| L3 | Jetson port is 78 W, not 120 W (fuse derating). Restore 120 W or show the cost of doing so |
| L4 | Orange Pi supply can fall to 4.745 V at 3 A before cable loss. Check the voltage delivered at the far end of the cable |
| L5 | In computer mode the port advertises as a power source, so a normal cable gets the wrong USB data role. Keep the one-cable function; give a design that works without special wiring, or state it needs a test and why |
| L6 | In backup mode the supervisor can push power into the unpowered hub through USB (hub pin limit 0.4 V when off). Disconnect or block it |
| L7 | CAN 5 V limit can fall to 337 mA against a 367 mA need. The power board has this item; agree one number |
| L8 | Camera ports give 7.5 W each, not 15 W. Restore, or cost it |
| L9 | Cable tie on every module, JP1 cut, and removing two harness resistors for one-module operation all reduce service. Find a way to hold a module and to end the bus without tools, or say why not |
| L10 | Supervisor BOOT goes to GPIO42, not GPIO0. RGB logic level margin. D3 contact margins below 2x at two connectors. Stale isolation note |
| L11 | Size 100 x 90 mm with no completed placement. Show by placement what the real size is |

Simplify only where nothing the owner kept is lost. Two 909 Ohm resistors for the four eFuse limit resistors is accepted if the tolerance check passes.
