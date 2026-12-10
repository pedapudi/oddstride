# Logic board: parts the owner fits by hand

JLC charges a loading fee for every Extended part type in an order. These through-hole parts have few joints, so the owner solders them instead, and JLC does not load their types. That saves four types, $12 per order. This amends D64 ("no hand soldering on the logic board", 2026-12-04). The owner's words on 2026-12-07 were "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder most SMD parts." `verify.py` now accepts an unfitted plug or header only if it is through-hole and listed in the table below.

Each part has `populate` 0 in `parts.csv`. On the board, each footprint carries the DNP and exclude-from-position-file attributes. `tools/fab.py` exports only parts with `populate` 1, so the JLC BOM and CPL leave these out. Buy them in the same LCSC cart as the boards. To return a part to JLC, set its `populate` back to 1.

JLC still fits the XIAO socket rows (70 joints), the USB-C receptacles, the spring contacts and every surface-mount part, including the JST GH plugs.

| Ref | Part | LCSC | Qty | Joints | Fitting |
|---|---|---|---|---|---|
| `J_UMBILICAL_LOGIC` | XT30PW-M30.G.Y, right angle, 12 V input | C431092 | 1 | 4 | Two contacts and two pegs. Mate the pdn2 cable while soldering so the plug sits square at the edge |
| `J_FAN_1` | Molex 470531000, 4-pin fan header | C240840 | 1 | 4 | Seat the plastic peg in the 1.25 mm unplated hole. Check that the housing sits flat before soldering the four contacts. [Molex SD-47053-001 rev C4 p. 1](https://www.digikey.tw/htmldatasheets/production/763701/0/0/1/470531000.pdf) |
| `J_FAN_2` | Molex 470531000, 4-pin fan header | C240840 | 1 | 4 | As `J_FAN_1` |
| `J_ARGB` | HX PZ2.54-1x2P ZZ, 1×2 pin header (ARGB 5V, DATA) | C32713268 | 1 | 2 | With `J_ARGB_GND`, it forms the 4-position ARGB header. Plug an ARGB cable onto both while soldering so the pins stand square |
| `J_ARGB_GND` | 2.54-1*1PPin, 1×1 pin (ARGB GND) | C81276 | 1 | 1 | Fit with `J_ARGB`, as above |
| `J_SBC_SYNC` | HX PZ2.54-1x2P ZZ, 1×2 pin header (SYNC) | C32713268 | 1 | 2 | The short pin end goes into the board |

Total per board: 6 parts and 17 joints. Each robot carries one logic board.

## Soldering

- All six parts sit on the top side. Solder them from the bottom; no surface-mount part lies within 2.9 mm of any of their pads on either side.
- These pads join pours without thermal relief: both XT30 contacts, pins 1 and 2 of each fan header, pin 1 of `J_ARGB` (5 V), `J_ARGB_GND`, and pin 1 of `J_SBC_SYNC` (ground). The ground pins of `J_FAN_1` and `J_SBC_SYNC` join all six layers, and `J_UMBILICAL_LOGIC`'s ground pin joins three planes. Its + is the west contact, beside the moulded +. Use an iron of 80 W or more with a chisel tip sized to the pin. Preheat the board from below to about 100 °C. Use flux. Check that solder shows on the top side of every plated hole.
- The order does not matter: no part blocks another's pads.
