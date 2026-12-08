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

## Heatsink kit (robots that carry the Jetson)

**Which robots get it, and why.**
- **Heavy robots carrying the Jetson:** they fit this kit. Bare, at their worst 12 V load (12.54 A), the high-side
  MOSFET would reach 140 °C at 40 °C bay air, against a 125 °C target. With the kit it is 115.0 °C at 150 W,
  58.8 V and the 50.3 °C ceiling (loss model as corrected on 2026-12-07, P46).
- **A heavy robot without its Jetson fitted:** it still uses the kit, because its body is designed for the full
  load.
- **Tinfox and the agile biped:** they carry no Jetson and mount PDN2 bare on four M3 standoffs.

The reasons and numbers are in `../layout/pdn2/heatsink/README.md`, sections 0, 6 and 7.

Mark and drill the sink from the 1:1 template, `../layout/pdn2/heatsink/sk630-template.pdf`. Check its 50 mm scale
bar after printing. The template has every hole with its drill and tap, and the three pad pieces.

| Item | Part | Source | Qty per board | Notes |
|---|---|---|---|---|
| Heatsink | Fischer Elektronik SK 630 100 AL, 59.69 × 15 × 100 mm extrusion | DigiKey 5496-SK630100AL-ND, sold through DigiKey Marketplace and shipped by Fischer (about 10 days), $4.00 each in fives | 1 | Fin count is not published: measure the first part and rerun `sk630.py` |
| Gap pad | Bergquist Gap Pad TGP 10000ULM, 1.016 mm (0.040 in) sheet | DigiKey or Mouser, the smallest sheet stocked (part number not verified here) | 3 pieces | Cut A 28.5 × 17.0 (windows 1 and 3), B 13.5 × 8.0 (window 2), C 8.3 × 8.0 (window 4), as on the template |
| Board to sink, mounting | M3 × 6 ISO 4762 socket head (owner holds these) | Amazon.com | 4 | At H_MOUNT_1..4. On a heavy robot, M3 male-female hex standoffs, at least 25 mm long, take their place and carry the unit to the chassis |
| Pad stops, mounting | ISO 7093 M3 steel washer, 3.2 × 9 × 0.8 mm | Amazon.com | 4 | Between the board back and the sink at H_MOUNT; they set the pad to 0.8 mm |
| Board to sink, clamps | M2 × 6 ISO 4762 socket head | Amazon.com | 4 | At H_THERM_1..4 |
| Nylon washers | Essentra 16M02050080, M2 nylon, 2.15 × 5 × 0.8 mm | DigiKey | 8 | One under each M2 head and one as the stop at each H_THERM, between the board and the sink |
| Fan | Noctua NF-A6x25 PWM, 60 × 25 mm, 12 V | Amazon.com | 1 | Lead to the logic board's FAN 2 header; PDN2 has no fan header |
| Fan screws | Self-tapping fan screws supplied with the fan | With the fan | 4 | Into the shroud's bosses |
| Shroud | Printed, PETG or ASA, 28 g (`tinfox/solidcraft/parts/pdn2_sk630_shroud.json`) | Printed | 1 | Closes the fin tips and carries the fan at the board's x = 0 end |
| Shroud screws | M2 × 6 ISO 4762 | Amazon.com | 2 | Into M2 taps in the base's end face |

**Tools to buy (the owner owns no taps):**
- Taps: M3 × 0.5 and M2 × 0.4, a plug and a bottoming tap of each. The bottoming tap is for holes that end blind
  under a fin root.
- A tap wrench.
- HSS drills: Ø2.5 (M3 tap drill) and Ø1.6 (M2 tap drill).
- A 4–20 mm step drill for the Ø6, Ø8 and Ø12 lead clearance holes.
- A centre punch, and a drill press with a depth stop. The tapped holes in the base are 3.9 mm deep and the two
  end-face M2 holes 6 mm deep.

**Order of work.**
1. Tape the template to the base face and centre-punch every hole.
2. Drill and tap the eight board holes.
3. Drill the lead clearance holes, small ones first and the Ø12 last.
4. Drill and tap the two M2 holes in the end face.
5. Deburr.
6. Fit the pad pieces and the stop washers, then the board, then the four M2 clamps and four M3 screws.
7. Fit the shroud and the fan.
