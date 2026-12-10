# Motor core: parts the owner fits by hand

JLC charges a loading fee for every Extended part type in an order ($3 per type). These through-hole parts have few joints, so the owner solders them instead, and JLC does not load their types. That removes nine Extended types, $27 per order. Two of the types (the 220 µF polymer and the XT30 2+2) are also hand-fitted on PDN2. The eleven 22 µF polymer capacitors were the last through-hole parts at JLC (owner, 2026-12-07: "sure, i can do that"), so JLC no longer charges its through-hole soldering fee for the core either.

Each part has `populate` 0 in `parts.csv`. On the board, each footprint carries the DNP and exclude-from-position-file attributes. `tools/fab.py` exports only parts with `populate` 1, so the JLC BOM and CPL leave these out. `verify.py` checks that the parts left out are exactly the ones in this table and that all of them are through-hole. It still counts them as fitted in the electrical checks. Buy them in the same LCSC cart as the boards. To return a part to JLC, set its `populate` back to 1.

| Ref | Part | LCSC | Qty | Joints | Fitting |
|---|---|---|---|---|---|
| `C_PROT_BULK` | PA100V220M12X17, 220 µF 100 V polymer, 12.5 × 17 mm | C54915544 | 1 | 2 | Pad 1 (square, silk +) is +; the − pad is ground |
| `C_PROT_DAMP` | ERE1KM331W25OT, 330 µF 100 V electrolytic, 12.5 × 25 mm | C383057 | 1 | 2 | As `C_PROT_BULK`. It is the tallest part, so fit it last |
| `C_VBUS_BULK_1` | PA100V47M8X11, 47 µF 100 V polymer, 8 × 11 mm | C49233039 | 1 | 2 | Pad 1 (square, silk +) is +; the − pad is ground |
| `C_VBUS_BULK_2` | PA100V47M8X11, 47 µF 100 V polymer, 8 × 11 mm | C49233039 | 1 | 2 | As `C_VBUS_BULK_1` |
| `R_PCH_CS` | PAC500001008FAC000, 1 Ω 5 W pulse resistor, vertical | C1366639 | 1 | 2 | Either way round. LCSC had 98 in stock on 2026-12-07, so buy spares when they are available |
| `SW_ONBOARD_ARM` | SK12D07VG3 slide switch | C431547 | 1 | 5 | Three pins and two shell tabs. Press it flat against the board while soldering one shell tab, then do the rest |
| `SW_ONBOARD_MASTER_PWR` | SK12D07VG3 slide switch | C431547 | 1 | 5 | As `SW_ONBOARD_ARM` |
| `J_LINK_PWR` | XT30PW(2+2)-M.G.B, right angle, link power and arm loop | C19268030 | 1 | 4 | Mate a plug while soldering so the socket sits square at the edge |
| `XF_AUX_1` | T508 30 A blade fuse clip | C41355742 | 1 | 2 | The two clips of a fuse are a left and right pair (`FUSE_CLIP_ATO_L`/`_R`). Push a fuse into both clips while soldering so they line up |
| `XF_AUX_2` | T508 30 A blade fuse clip | C41355742 | 1 | 2 | As `XF_AUX_1` |
| `XF_BRAKE_1` | T508 30 A blade fuse clip | C41355742 | 1 | 2 | As `XF_AUX_1` |
| `XF_BRAKE_2` | T508 30 A blade fuse clip | C41355742 | 1 | 2 | As `XF_AUX_1` |
| `J_BRAKE_DUMP` | KF950-9.5-2P screw terminal, brake resistor | C475106 | 1 | 2 | Seat it flat on the board before soldering |
| `C_VBUS_BULK_3` | PA100V22M6X9, 22 µF 100 V polymer, 6.3 × 9 mm, 2.5 mm pitch | C49233038 | 1 | 2 | Pad 1 (square, silk +) is +; the − pad is ground. The core reservoir can, beside `R_CORE_DAMP` |
| `C_BRAKE_BULK_1` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_2` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_3` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_4` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_5` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_6` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_7` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_8` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_9` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |
| `C_BRAKE_BULK_10` | PA100V22M6X9, 22 µF 100 V polymer | C49233038 | 1 | 2 | As `C_VBUS_BULK_3`. The ten brake cans sit along the north edge |

Total per board: 24 parts, 9 types and 56 joints. Each robot carries one motor core. The 20 A and 30 A blade fuses (`F_AUX`, `F_BRAKE`) plug into the clips and were already owner-supplied.

## Soldering

- All parts sit on the top side, and no surface-mount part is on the bottom. Solder every joint from the bottom.
- Both pads of the brake terminal, the four fuse clips and pins 1 and 2 of `J_LINK_PWR` join their pours solidly. A thermal-relief trial narrowed the brake and link paths (`layout/pdn/hand_fit.py`). The original 30 A sizing check at 20 K rise, including the D3 current margin, calls for 21.5 mm of combined spoke width on the fitted 1 oz copper. The core uses 1 oz outer and inner copper on all six layers (P53). Solid pads can join several layers, which draw heat away fast. Use an iron of 80 W or more with a large chisel tip. Preheat the board to about 100 °C with a hot plate or hot air. Use flux. Check that solder shows on the top side of every plated hole.
- These pads join the pours through 0.6 mm thermal-relief spokes with a 0.5 mm gap, so an ordinary iron heats them:
  - `C_PROT_BULK`, `C_PROT_DAMP` and `R_PCH_CS`;
  - the ground pins and shell tabs of the switches;
  - both pins of the 22 µF polymers, except the + pins of `C_BRAKE_BULK_3` and `C_VBUS_BULK_3`, which join one 1 oz inner pour.

  The PAC05 precharge resistor has at least 2.4 mm of connected 1 oz copper at each pad. The 22 µF cans also have at least 2.4 mm of connected 1 oz copper per pad, summed over the connected layers. The per-layer widths come from the filled board, measured with `layout/pdn/hand_fit.py` and `layout/pdn/core_cuts.py`. The 2.8 A check in `polymer-pads.json` sizes the copper for the can's rated ripple at 108% and a 20 K rise, which calls for 0.82 mm at 1 oz.
- On each 47 µF capacitor, the + pin joins one 1 oz inner pour. The − pin has the ground planes' standard relief. Both solder easily.
- The 22 µF cans sit outside the heatsink area on the underside, so every joint is open to the iron from below. Fit them before the taller 47 µF and 220 µF cans beside them.
- Fitting order:
  1. the switches;
  2. the fuse clips, with a fuse pushed into each pair;
  3. `R_PCH_CS`, `J_LINK_PWR` and `J_BRAKE_DUMP`;
  4. the eleven 22 µF capacitors;
  5. the 47 µF and 220 µF capacitors;
  6. `C_PROT_DAMP` last.
- XT30 pin order comes from the KiCad mated pair. It has not been checked on a real part (an open item in `verify.py`). Before soldering the first set, compare the plug's + marking with the board silk.
