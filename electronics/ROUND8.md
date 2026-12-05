# Round 8: shrink board 1

Round 7 checks rerun by the arbiter: all pass. Board 1 grew to 170 x 170 mm with 36 fuse clips, against the owner's aim of a simpler board. Arbiter settles:

| # | Item | Arbiter decision |
|---|---|---|
| K1 | Two ABC-30 per XT60 | Removed. D35: fuses are for wiring shorts. A single fuse per outlet. The 78 A for 10 s RS04 case is one motor at full torque and top speed together; two M18 packs give about 60 A for 10 s to the whole robot. Record it as accepted: in that case the fuse may open and is changed by hand |
| K2 | R_OV_T2 | 10k. The brake must always come on before the cutoff; cutoff about 60.2 to 61.8 V is within D34 |
| K3 | 8 RS04 on 4 XT60 | RS04 may use XT30 as well. D35: firmware holds it to the plug. State the plug's steady limit beside the outlet; no board change |
| K4 | Main fuse | Class T with block is $110 to $176. Compare MIDI 70 V 150 A (2500 A at 70 V) and Littelfuse MEGA 70 V types with holders sold in the US and a stated breaking current above the pack's 1.0 to 1.4 kA. Pick the cheapest common one that is proven; Class T stays if none is |
| K5 | Outlet protection study, not drawn | Honest packing (same method) and parts count for: (a) one fuse per outlet on board, 14 total with brake and link; (b) no outlet fuses, main trip and main fuse only; (c) fuses in the motor cables, none on board; (d) one resettable electronic switch per leg (four), no outlet fuses, tripping on shorts. For each: board size, parts, price, hand work, what a partial short between the plug rating and the trip does, and what the owner must do after a short. State the limit of a 16 AWG wire for the trip you choose |
