# Round 5: restore function lost in the rework

Read `LOOP.md` (four new rules) and D28 to D30 first. The v8.6 source is `source/architecture-v8.6.md`.

| # | Board | Item | Done when |
|---|---|---|---|
| F1 | logic | One 12 V input; remove `J_UMBILICAL_ORIN_XT60`. Feed the Jetson branch from the same input | No splitter; both ends match; contact margin computed at the new total |
| F2 | logic | Hardware limit on the Jetson output: delivers 65 W continuous at worst tolerance, stated maximum current, trips before the 12 V supply's 26 A shutoff on a short. Datasheet values and simulation | Short cannot shut off 12 V, or the remaining case is stated |
| F3 | logic | Both downstream USB-C ports 15 W at once. Start from v8.6's split (bank 1: Orange Pi and logic; bank 2: both ports) and show the load per bank. v8.6's 5 A bank could not carry 2 x 3 A, so compare: larger buck on one bank, third buck, feeding the ports from 12 V directly. Choose by fewest parts and types | 5 V at each port in USB limits at 3 A each |
| F4 | pdn2 | Fast-charge ports: more power, PD and PPS. A controller on the logic side writes settings at each startup; ports stay off until then and turn off if it stops. Compare with other in-stock chips and the v8.6 SW3526 (stock recheck) | Stated watts per port alone and together, at worst case |
| F5 | pdn2 + logic | One shared 12 V budget, with limiter maximums, Jetson 65 W, cameras 15 W each, fans 3 A each. Second table: real loads per robot (Orange Pi only; Jetson) | Both boards' files show the same table, total no more than 25 A |
| F6 | study only | Two ports that each do fast charge and data, replacing the four ports (2 charge, 2 data). Parts, types, area, what is lost. Do not build | Table for the owner |

Parts may rise for these. Do not loosen a check. Do not start layout. Every item gets a check in `verify.py`. List any other function that is below v8.6.
