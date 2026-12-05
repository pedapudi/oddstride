# Round 7: owner answers of 2026-12-03

Read D32 to D37 first. Rules as in `LOOP.md`. No layout. Draw, simulate and check; update tables and prices. Simplify wherever an answer allows it.

| # | Board | Item | Done when |
|---|---|---|---|
| J1 | pdn | Main path 100 A, fitted: third FETs, second shunt, trip, plug(s), wire, copper, heat. F_BAT leaves the board. Changeable main fuse for 100 A continuous, rated above 58.8 V. Leads: MEGA 80 V 125 or 150 A (Victron, sold by US dealers), MIDI 70 V 150 A. Prefer one plug of 150 A class over two, if sold in the US | Parts, margins, heat and short behaviour at 30, 42, 58.8 V |
| J2 | pdn | 60 V limit (D34). A full 58.8 V pack always starts and runs. Brake always on before 60 V if stocked parts allow; if not, give the spread and what the motors do. Cutoff nominal 60 V, never below 58.8 V plus margin. 10S setting reviewed the same way. Clamp and part ratings still hold | Worst-case table; simulation at 58.8 V |
| J3 | pdn | Smaller fuses (D37). Check ANM80 and any second maker: DC voltage, breaking current against the real short current, time curve, holder current when hot, size, US and JLC stock, price. Compare with the 505 clips for board size. A wrong 32 V MINI fits the same holder: state the danger and the guard. Look also at 80 V blade types one size up (ANR80, ANX80) for the XT60 outlets. Use for brake and F_AUX too if one type can do all | Table, pick, drawn, new board size |
| J4 | pdn | D35. Remove parts, limits and checks that exist only to police motor current or overload. Keep short protection, precharge, E-stop, brake. Fuses must hold each motor's firmware peak for its allowed time | List of what went and what stayed, with reasons |
| J5 | logic | Add INA301A1 (D33). Rebalance the 12 V table with pdn2. Keep the 65 W guarantee at the Jetson | Table, checks |
| J6 | logic | D36. Drop early-motor settings, plugs, limits and simulation cases. Recount: does any part, jumper or plug go away? Keep one line: how to spot a 240 ohm motor | Smaller settings table; checks |
| J7 | pdn2 | USB-C offer with J5: expected 45 W one port, 23.5 W each with both. No sharing (D33) | Settings and checks match the logic board |

**J3 updated 2026-12-03:** ANM80 is out (owner: too hard to source). Use D37. Done when: values chosen per outlet, breaking current proved (ABC-30's 1000 A at 75 V against the real worst fault), clip current hot, wrong-fuse danger and guard (32 V AGC glass fuse fits), tightest honest packing, one fuse part number per value sold by US retailers.
