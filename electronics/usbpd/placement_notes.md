# USB-C PD accessory placement

- **Status (owner, 2026-12-06): not optimized, and no intended use yet.** "no, just make a note that the USB-PD board is unoptimized. there is no intended use for this board yet." The adopted board is 114.5 × 52 mm (the line below gives the 96 mm it was planned at; nothing records why it grew), parts cover about 48 % of it, and it keeps pdn2's 6 copper layers. Shrinking it and checking whether 4 layers carry its heat wait until it has a use.
- **Open before any order: J_IN polarity (2026-12-09).** `usbpd/lib.pretty/XT30PW-M.kicad_mod` puts pad 1 (+12 V) at the +x contact, the one Amass moulds - beside. pdn2's 12V EXT outlet follows the moulded marks, so a stock XT30 lead from it would reverse this board's supply. Use the corrected `logic/lib.pretty/XT30PW-M.kicad_mod` (pad 1 at -x) and swap the input copper as `layout/boards_finish.py umbilical-polarity` did for the logic board (Neon pin review, logic E1).
- The board is 96 × 52 mm, 6 layers like pdn2. The right 54 mm is the pdn2 USB-C power section moved 50 mm left with its footprints, copper, pours, thermal-pad mask windows and silk unchanged (`layout/usbpd/build.py` copies them from `layout/pdn2/ref-before-ext`). The two USB-C ports keep their right-edge position and 0.5 mm overhang.
- The left edge carries the XT30 12 V input (mating face toward −x, 0.5 mm inside the edge, like the pdn2 outlet) and the PROG USB-C. The input reverse-polarity PMOS and the 220 µF bulk sit behind the input plug; the protected 12 V reaches the PD stages on an In3.Cu pour along the bottom edge.
- The ESP32-C3-MINI-1 antenna faces the top edge with no copper under it on any layer. The radio stays off; the keepout follows the module datasheet anyway.
- Two M3 holes: one at the former pdn2 H_MOUNT_5 position and one near the input plug (soft guide, about 25 mm), so plug forces go straight into a screw.
- The heartbeat cutoff and the port thermistor comparator moved from pdn2 sit between the buck and the PD stages; the two port NTCs keep their places at the converters.

```json
{
  "size_mm": [114.5, 52],
  "bom_from_footprint": true,
  "keep_tracks": true,
  "thermal_vias": true,
  "max_expansions": 30000000,
  "zones": [
    {"net": "GND", "layer": "In1.Cu", "rect_mm": [0.5, 0.5, 114.0, 51.5]},
    {"net": "GND", "layer": "In4.Cu", "rect_mm": [0.5, 0.5, 114.0, 51.5]},
    {"net": "GND", "layer": "F.Cu", "rect_mm": [0.5, 0.5, 114.0, 51.5]},
    {"net": "GND", "layer": "B.Cu", "rect_mm": [0.5, 0.5, 114.0, 51.5]}
  ],
  "keepouts": [
    {"name": "ESP32-C3 antenna copper keepout", "rect_mm": [18.9, -0.6, 33.1, 5.5]},
    {"name": "H_MOUNT_1 copper keepout", "rect_mm": [77.9, -0.6, 87.1, 8.6]},
    {"name": "H_MOUNT_2 copper keepout", "rect_mm": [0.0, 16.4, 9.2, 25.6]}
  ],
  "close": [
    {"ref": "C_MCU", "target": "U_MCU", "pad": "3", "max_mm": 6},
    {"ref": "C_3V3_HF", "target": "U_3V3", "pad": "5", "max_mm": 4},
    {"ref": "C_3V3_CB", "target": "U_3V3", "pad": "1", "max_mm": 4},
    {"ref": "C_IN_BULK", "target": "Q_IN_RP", "pad": "1", "max_mm": 12}
  ]
}
```
