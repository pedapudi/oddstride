# Round 5B: the rest of the capability audit

Source: `CAPABILITIES.md` (Codex). Arbiter decisions. Sent once F1 to F6 are back, as one batch. No layout.

| # | Board | Item | Done when |
|---|---|---|---|
| G1 | pdn | Four heavy outlets are 15 A (20 A fuses); v8.6 claimed 60 A, unproven. Raise as far as plugs and available fuses allow, sized from `ROBOTS.md` leg loads | Amps per outlet with fuse, plug and copper arithmetic |
| G2 | pdn | Main path 60 A; v8.6 claimed 100 A, unproven. Cost the steps 60, 80 and 100 A (D21: 100 A if it costs little) | Table for the owner: parts, price, area, heat |
| G3 | pdn | A two-wire 10S battery cannot start the motors, because no middle wire means 14S. Conflicts with D1 (mostly battery agnostic). Also 11S to 13S | A safe setting for each; a wrong setting damages nothing (D1a) |
| G4 | pdn | Restore INA238 and motor-rail voltage reading | Netlist and check |
| G5 | pdn | Restore the master and 5 V indicators | Netlist and check |
| G6 | pdn, pdn2 | Software control of the 12 V supply is gone. Restore it if software cannot cut power to the computer unsafely; else show why not | Netlist, or evidence |
| G7 | pdn | 20 s startup wait | Shortest safe wait, from simulation |
| G8 | logic | CAN end-resistor settings for one or three joined buses (80 ohm today) | Tested settings for 1, 2, 3 and 4 buses |
| G9 | pdn2 | Murata allows 100 mA when off; Mornsun allows 10 mA | Real off-state drain budget for a stored robot, and a cut-off if needed |
| G10 | pdn | Four 100 ohm link resistors or one rated part; single-sided assembly; every added part type must name the fault it fixes | Table; remove what cannot |
| G11 | all | Correct decisions wrongly marked owner: logic L1, L2, L5, L6; pdn2 P4. Remove stale 7.5 W, 120 W and 12.5 W text and checks | No stale text |

The audit disputes one review claim: v8.6's motor-data choke shorting H to L. Its winding drawing must be checked before anyone calls it a fault.

## Added after the F4 to F5 report

| # | Board | Item | Done when |
|---|---|---|---|
| G12 | pdn2 + logic | USB-C gets 38 W alone and 20.5 W each because every other load is held at its limiter maximum, while real loads are about 8 to 12 of 25 A. Study: offers follow the measured 12 V total, with a hardware cut of USB-C first if the total nears the supply's limit. The guaranteed floor stays 38 / 20.5 W; only the spare is shared. A dropped offer must be a clean renegotiation where possible | Watts typical and guaranteed, parts, failure cases, what a device sees when power is taken back. Study only, for the owner |
| G13 | logic | The Jetson limiter passes up to 6.97 A for a 5.4 A load. Find a tighter one; each amp saved is about 10 W of USB-C | Datasheet tolerance and the new table |
| G14 | pdn2 | A device without PD gets 5 V 1.5 A (3 A in v8.6). Restore 3 A if the budget holds it (both ports at 15 W are inside 20.5 W each) | Setting and check |
| G15 | logic | Restore a backup fuse on the Jetson output (v8.6 had one; a limiter that fails shorted has nothing behind it) | Fitted and checked |
| G16 | logic | 12 V screw terminal: use the TPS259470A so a short there cannot shut off 12 V | Simulation or datasheet time against the 26 A trip |
| G17 | logic | 100k pull-ups put 5.4 V on power-switch pins meant for 5 V. Fix to the datasheet's value | Check |
| G18 | pdn2 | Limiter at the 12 V outlet to the logic board, so a short on the cable or logic input cannot shut off 12 V. It must carry 13.6 A | Circuit if it fits the shared table; else evidence |
| G19 | logic | Bring the Jetson limiter start-up surge case to a simulation; it has no delay | Largest surge that passes |
| G20 | pdn, logic | D31. Sixteen fuses are one-time parts soldered to the boards: `F_BAT`, `F_X30_1..8`, `F_X60_1..4`, `F_BRAKE`, `F_AUX`, `F_ORIN`. Compare, per fuse: plug-in fuse and holder rated above 58.8 V DC with enough breaking capacity, electronic switch, fuse moved to the harness or battery adapter. Give voltage and breaking ratings from datasheets (many blade fuses are 32 V or 58 V only), price, area, height, stock, US supply, spare-fuse availability | Choice per fuse. Any soldered fuse that stays must be one that opens only after another part on the board has already failed |
| G21 | pdn | Does the electronic main trip (about 72 A) act before the motor-port fuses on a short? If so a port short needs only a reset. Show fuse I2t against the trip's let-through, at minimum and maximum tolerance, 30 to 58.8 V | Table |
| G22 | all | For every electronic limiter and latch: does it retry by itself, or how does a person reset it | Table in CHANGES.md |
| G23 | logic + pdn2 | The 12 V screw terminal guarantees 0.54 A. v8.6 names 8 A terminals (unfused, on an overloaded supply). Same for the 5 V and 3.3 V terminals. Include them in the G12 shared-power study; state the amps each can give in a real setup and guaranteed | Table for the owner |

## Arbiter notes after the 5B power report

- G3: battery identity lives in the battery's own adapter (M18 sled, or a harness fixed to one battery type), never in a loose cable a person can swap. A resistor pair in a swappable 10S cable is not accepted: a nearly empty 12S to 14S pack on it breaks D1a.
- G21 settles that motor-port fuses can open on a real short, so D31 applies to them: they must be replaceable without soldering. Size is not a reason to keep them soldered (D26). Compare clips on this board, a separate fuse board, and fuses in the harness, once `ACTUATORS.md` is final.
- G18: 28.7 A worst case against a 26 A supply trip stays OPEN until closed or shown to the owner.
- Overvoltage: motors trip at 60 V at once; the board cutoff and brake must act below that, including tolerance.
- CAN: early RS02 and RS03 motors carry 240 ohm; termination settings must cover 0 to 3 such motors per bus, or state the limit and how to find out.
