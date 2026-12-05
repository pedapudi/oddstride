# Round 10: rulings on two full reviews of the Round 9 files

Reviewers: Fable 5.2 and Codex (gpt-6.1-sol), each working alone on frozen copies. Three Fable majors, one Codex critical and six Codex majors. Coordinator checks: the netlist rows behind F02, F04, F05, F06 and B1-1, the stale case list of F07, the exit status of F08, and the wire model of F01.

| ID | Finding | Ruling |
|---|---|---|
| B1-1 | Precharge FET wired as source follower | Fix: resistors on drain side |
| B1-2, F03 | Brake switches too fast; supply transistor and FET too hot | Fix together, fewest parts; peak rail under 60 V if possible, else show the spread |
| B1-3 | 10S cutoff too close to the brake | Fix: start condition only, or remove R_OV_10S and Q_OV_14S |
| F01 | 14 AWG PVC wire can overheat before a 30 A fuse opens | Fix by wire rule: 200 °C silicone wire, 14 AWG minimum, 12 AWG where the plug takes it. The coordinator's model gives 109 to 125 °C for 12 AWG and 195 to 235 °C for 14 AWG at 60 A for 120 s from 70 °C. Also list a smaller fuse per motor type where the motor allows it |
| F02 | Reversed battery drives the brake comparator input to -5 V | Fix, fewest parts; add a reverse-input case |
| F04 | CC-to-VBUS short puts 21 V on a 5.5 V switch | Fix; fail-off CC disconnect stays. First check whether a transistor pair already stocked does it, then a protection chip |
| F05 | Laptop ground bypasses the USB-C current shunts | Fix: measurement must not depend on cable grounds |
| F06, F07, F08 | Stale copper currents, stale copper case list, sim exit status | Fix; add checks that compare them with the netlist and load table |
| F09 | Upper motor currents omit +10 % | Show honestly; D35 stays (firmware trusted). Not a redesign |
| F10 | D40 checks too narrow | Fix |
| F11, B1-x | Comparator bias missing | Fix threshold math |
| S01 | Remove unfitted R_ISO_TRIM_OPT | Accept |
| S02 | Use MCSF2512DR010Q9 for the USB-C shunts | Accept if placement allows; F05 may replace it |
| S1, S2 (Fable) | Remove R_OV_10S; remove F_BRAKE | S1 allowed as a fix of B1-3; S2 rejected (D2) |
| Via rule | Fable 30 A/mm², Codex 0.5 to 0.75 A per 0.3 mm | 0.5 A per 0.3 mm via (about 27 A/mm² at 20 µm), 1.25 sharing allowance, heat check afterwards |
| Neck rule | Blanket 0.2 mm exception is unsafe on the main path | Necks need the current and heat check |

## Added after the pin checks and the first trial layouts

| ID | Finding | Ruling |
|---|---|---|
| LAY-1 | Board 2's data isolator cannot meet the 8 mm gap (its pads are 3 mm apart) | The 8 mm was our own choice, not a requirement, and the two sides differ by at most about 60 V. v8.6 used 2.5 mm. Use 2.5 mm minimum copper gap on board 2, every layer; keep more where it is free |
| LAY-2 | Net classes on board 2 ask 60 A, 12 A and 0.5 mm spacing where the parts cannot give it | Set each class from its real current; spacing inside part footprints follows the voltage (0.2 mm is enough for low-voltage fine-pitch pins) and the fab limit |
| LAY-3 | USB-C shell pad rings 0.200 mm | Enlarge the pads, keep the slots |
| D42 | No motor limits | See DECISIONS.md |
| P01 to P13 | Pin check of the power boards | Rulings sent to the power designer; see `pins_power/PINS.md` findings |
