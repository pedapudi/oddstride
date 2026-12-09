# Board data files

Each board folder (`pdn/`, `logic/`) holds the files the KiCad generator reads. `source/` and `*/connections.csv` and `*/bom.csv` are the unchanged v8.6 reference.

- `parts.csv`: `ref,value,mpn,lcsc,footprint,subsystem,populate,class,notes`. `footprint` is `library:name`: `board:` means `<board>/lib.pretty`, any other library is KiCad's own (`/usr/share/kicad/footprints/<library>.pretty`). `populate` is 1 (fitted by the assembler), 0 (bare or hand fitted). `class` is JLCPCB Basic, Extended or none.
- `netlist.csv`: `ref,pad,pin_name,net`. `pad` is the exact pad number in that footprint. Every footprint pad appears once, with an empty net when unconnected on purpose. Repeated pads of one number are one row.
- `subsystems.csv`: `subsystem,title,edge,neighbors,notes`. Where it belongs on the board (N,S,E,W,C) and which subsystems it must sit beside.
- `netclasses.csv`: `class,nets,current_a,track_mm,clearance_mm,via_drill_mm,via_dia_mm,method,pair,impedance_ohm,notes`. `nets` is a space-separated list with `*` wildcards. `method` is track, pour or plane. High-current nets are pours.
- `placement_notes.md`: must-be-close pairs (decoupling, feedback, Kelvin, hot loops, crystals), keep-outs, isolation gaps with the nets on each side, connectors that must face an edge, heat areas, and parts that must stay apart.
- `lib.pretty/`: checked footprints that KiCad lacks.
- `CHANGES.md`: every difference from v8.6: what, why, evidence, and whether it is a fix or a design choice the owner should confirm.

## Motors-on bit (DONE)

Board 1's I2C expander (0x21), pin P2. **0 means the motors are on. 1 means they are off.** It was the other way round before Round 11.

| State | What the pin does | What to conclude |
|---|---|---|
| Normal, battery 30 to 58.8 V | on: 0.01 V, off: 4.7 to 5.35 V. The expander reads low under 0.3 and high over 0.7 of its own supply | read the bit |
| Logic board 5 V missing, or logic on its backup cell | no change: the inverter and the expander run from board 1's own 5 V. The supervisor side of the isolator needs 3.0 V and keeps 3.04 V or more | read the bit |
| Board 1 5 V missing | the pin is at 0 V and the expander does not answer. Hardware turns the motors off within 100 ms | unknown: no answer is never "motors off" |
| Isolator or cable unpowered | no answer. A read that ignores the missing answer gives 0xFF, which looks like "off" | unknown |

Firmware rule: check that the chip answered. Cross-check the motor rail voltage from the RS02 `VBUS` reports (the motor-core INA237 reads the battery side, D99).

## Battery middle wire

The adapter carries a 1 kohm, 1 %, 1 W resistor in the middle wire, at the pack joint, and no fuse. If the wire is shorted to either battery wire (21 V at most) it carries 21 mA and the resistor makes 0.45 W. The board's divider (253.3 kohm, core rev B, P62) reads 0.39 % low because of it, which the lower pack's band includes: it stops between 12.60 and 12.83 V (12.5 needed: 2.5 V per cell, Milwaukee's M18 cutoff as the owner reports it, source pending). A two-wire 10S adapter carries a stand-in instead: 49.9 kohm from battery + to the middle pin and 61.9 kohm from the middle pin to battery −, both 0.1 % thin film with a life shift of 0.1 % or less (Vishay TNPW0603 e3, C844267 and C1870282; core rev B, P62), with no 1 kohm resistor in that path; the earlier 47k/82k, 49.9k/82k and 49.9k/73.2k stand-ins must be rebuilt. Such a battery stops at 25.20–25.89 V; firmware sets the INA237's cutoff at 2.61 V per cell or more for it.
