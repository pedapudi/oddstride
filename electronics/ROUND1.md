# Round 1: what to change

From six board reviews and two simplification reviews (`reviews/simplify-fable.md`, `reviews/simplify-astra.md`). Arbiter decisions. Accepted items go in as one batch. Items marked OWNER stay as they are until the owner answers.

## Accepted

| # | Change | Board | Note |
|---|---|---|---|
| A1 | Feed the bus side of the four ISO1042 from the PDN 5 V rail; remove the logic board's isolated CAN supply and its bulk capacitor | both | Shared interface: 10-pin CAN cable pin 9 becomes +5 V, pin 10 stays CAN_ISO_GND. A short in that cable must not disable braking: current-limit the branch. Each PHY must get 4.5-5.5 V at idle, all four buses dominant, and after insertion |
| A2 | Divider cleanup: one 1% resistor per divider leg; chopper 4 to 2, each 5 V feedback 3 to 2 | both | Same values at the corners, checked over tolerance |
| A3 | Fixed termination: one 120 Ohm resistor at each true bus end, no half-open switches; keep room for the far end | logic | Replaces the v8.6 bank that leaves 60.4 Ohm and 4.7 nF on one line when off |
| A4 | Latched over-temperature trip. The v8.6 sensor re-arms motor power by itself at 75 C, which must not happen | pdn | Keep a separate trip on the heatsink; do not replace it with the INA238 die sensor, which sits at the shunt |
| A5 | Chopper gate supply from the motor bus at 10-12 V, with on-time or temperature limit | pdn | 5.3 V is below the FET's 6 V specification. Braking must work with the master switch off |
| A6 | Battery fuse (58 V DC or more), one fuse per motor port, one for the isolated supply; motor-bus clamp and bleed | pdn | Already required; stated here so both reviews close |
| A7 | 10 kOhm pull-up on each ISO1042 TXD | logic | Only if not already present; an empty socket must not hold the bus dominant |

## Rejected

| Proposal | Why |
|---|---|
| Wire the board for 10S only (Fable row 2) | Owner wants 30-58.8 V |
| Remove the CAN choke and ESD diodes (Fable row 7) | Removes protection without a bench test. Reopen after the ESD and bus-to-42 V short test |
| Replace TMP1075 with the INA238 sensor (Fable row 9) | See A4 |
| Soldering the limb modules | Owner wants easy service |

## Study, then decide once

S1. One switch controller with resistor precharge (TPS48111-Q1 class) versus the LM74700 plus corrected LM5069. The designer compares them at 58.8 V on safety, then parts, then cost, and picks one before freezing. The LM5069 foldback at 58.8 V is about 477 W (338 W + 2.36 W/V) against 438 W at 42 V, so it is worse. Default if unproven: keep the ideal diode, because it stops braking current reaching a pack that may refuse it, and size the chopper for all braking energy. Precharge energy at 58.8 V and 2.1 mF is 3.6 J.

## Owner answers, 2026-12-02

| # | Answer |
|---|---|
| O1 USB-C Power Delivery on the PDN | **Keep.** It is a core power output of the design. Fix its supply: v8.6 asks 5.5 A from a 5 A part (two 60 W ports) |
| O2 Joining the motor buses | **Keep the function.** 1, 2, 3 or 4 limb XIAOs, or the supervisor alone, must be able to drive all four limbs (architecture section 5.4). The arbiter's "rejected" line for joining the buses is withdrawn. Fix the signal problem instead: too many terminators and star stubs at 5 Mbps |
| O3 Computer connection | **One USB-C cable** carrying power and data to the Orange Pi Zero 3W |
| O8 Sets | Two by default; four only if confidence is high at order time |

| O5 Computer | Keep the Jetson 12 V port as well as the Orange Pi |
| O6 Fans | Two 12 V 4-pin PWM headers, 3 A each, like a modern motherboard header; full speed if control is lost |
| O7 Backup battery | **Keep it and make it work.** In v8.6 the LiPo feeds only the supervisor; the display and both CAN controllers are on +3V3_CLEAN, which loses power with the main supply (checked in the v8.6 netlist). Debug pins stay |
| Camera ports | Keep both USB-C data ports |
| O3 (again) | Single USB-C cable confirmed by the owner; the board's hub carries the data. The host-role bench test stays on the measure list |

Open: O4 motor connectors per leg. The 12 V supply: Jetson 120 W, 5 V bank 56 W and two fans 72 W total about 248 W against a 150 W supply; a larger supply or an enforced limit, owner to choose from costed options.

Orange Pi Zero 3W facts (reported, not from its manual): two USB-C ports that differ. One is the power port, 5 V 3 A, listed as USB 2.0. The other is USB 3.1 with DisplayPort. Whether the power port can be a USB host while powered decides whether one cable works. Not confirmed; test on one of the owner's boards.
