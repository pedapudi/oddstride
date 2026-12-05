# Round 6: use the motor facts

Source: `ACTUATORS.md` (final). All its battery currents are estimates; efficiency, capacitance and inrush are not given by the maker. No layout. Rules as in `LOOP.md`.

| # | Board | Item | Done when |
|---|---|---|---|
| H1 | pdn | Motor outlets. The maker's power board gives 20 A per branch, 40 A peak. XT30 plugs are 15 to 20 A; RS04 needs 18 to 23 A at rated torque and top speed. Size the XT30 and XT60 outlets and fuses; show ports per leg for each robot | Amps per outlet, steady and peak time, against plug and fuse |
| H2 | pdn | Replaceable motor-port and brake fuses (D31). Compare clips on this board, a separate fuse board, fuses in the harness: size, price, assembly, how a person changes one, spares in the US, what a wrong spare does | Table and one pick, not yet drawn |
| H3 | pdn | Main path: prepare 60 and 100 A with the main fuse in the battery cable or adapter, which the owner may pick. One board with parts that can be left out is allowed | Parts, price, heat, plugs for both, margins for both |
| H4 | pdn | Overvoltage. Motors trip at 60 V at once (including charge, regeneration and tolerance). Cutoff, brake and clamp must act below it, with a 58.8 V pack still usable. If that cannot work at 14S, state the highest pack voltage that does | Worst-case table |
| H5 | pdn | Precharge and startup with capacitance unknown: show the largest motor capacitance that starts safely, and that a slow rise does not break enable on old firmware | Simulation sweep |
| H6 | pdn | Battery identity in the adapter (arbiter note in ROUND5B) | Circuit and interface |
| H7 | logic | CAN with 0, 1, 2, 3 early motors (240 ohm) per bus, mixed; settings and how to find out | Simulation and settings table |
| H8 | logic | I2C: expander moved to 0x21, monitors at 0x40 and 0x41, link pin 14 is `AUX_EN`. Match both boards and remove clashes | Cross-check passes |
| H9 | pdn2 | G18: 28.7 A worst case against a 26 A supply trip | Closed, or exact condition stated |
