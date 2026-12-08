# PDN2: parts the owner fits by hand

JLC charges a loading fee for every Extended part type in an order. These through-hole parts have few joints, so the owner solders them instead, and JLC does not load their types. That saves four types, $12 per order. They are the board's only through-hole parts, so JLC's through-hole soldering charge also falls away ($3.58 per order plus $0.0164 per joint, `../quotes.md`, 2026-12-02).

Each part has `populate` 0 in `parts.csv`. On the board, each footprint carries the DNP and exclude-from-position-file attributes. `tools/fab.py` exports only parts with `populate` 1, so the JLC BOM and CPL leave these out. Buy them in the same LCSC cart as the boards. To return a part to JLC, set its `populate` back to 1.

| Ref | Part | LCSC | Qty | Joints | Fitting |
|---|---|---|---|---|---|
| `C_BUCK_IN` | PA100V220M12X17, 220 µF 100 V polymer, 12.5 × 17 mm | C54915544 | 1 | 2 | Pad 1 (square, silk +) is +. The − lead goes to the damping resistors, not ground |
| `C_RAW_2` | PA100V220M12X17, 220 µF 100 V polymer, 12.5 × 17 mm | C54915544 | 1 | 2 | Pad 1 (square, silk +) is +; the − pad is ground |
| `C_RAW_3` | PA100V220M12X17, 220 µF 100 V polymer, 12.5 × 17 mm | C54915544 | 1 | 2 | As `C_RAW_2` |
| `C_RAW_1` | LKML2502A331MF, 330 µF 100 V electrolytic, 12.5 × 25 mm | C443153 | 1 | 2 | As `C_RAW_2`. It is the tallest part, so fit it last |
| `J_UMBILICAL_PDN` | XT30PW-F20.G.Y, right angle, 12 V to the logic board | C2913282 | 1 | 4 | Two contacts and two pegs. Mate a plug while soldering so the socket sits square at the top edge |
| `J_PDN_EXT_XT30` | XT30PW-F20.G.Y, right angle, 12V EXT outlet | C2913282 | 1 | 4 | As `J_UMBILICAL_PDN` |
| `J_LINK_PWR` | XT30PW(2+2)-M.G.B, right angle, link power and arm loop | C19268030 | 1 | 4 | Fit before `C_BUCK_IN`; the capacitor body sits 2.2 mm from this plug's pads |

Total per board: 7 parts and 20 joints. Each robot carries one PDN2.

## Soldering

- All seven parts sit on the top side. Solder them from the bottom; no surface-mount part lies within 3 mm of any of their pads on either side.
- The ground pads, and pad 1 of `C_BUCK_IN` and of the XT30s, join copper pours without thermal relief. Some of them join all six layers of this six-layer board (1 oz outer, 0.5 oz inner copper), which draws heat away fast. Use an iron of 80 W or more with a large chisel tip. Preheat the board from below to about 100 °C with a hot plate or hot air. Use flux. Check that solder shows on the top side of every plated hole.
- Fitting order: the XT30 plugs, `J_LINK_PWR` before `C_BUCK_IN`, then the 17 mm polymer capacitors, then `C_RAW_1`.
- XT30 pin order comes from the KiCad mated pair and has not been checked on a real part (open item in `verify.py`). Before soldering the first set, compare the plug's + marking with the board silk.
