# Tinfox limb parts for quotes (price checks, 2026-12-04)

STEP files copied from `build/step/` (millimetres). Quantities are per robot (four legs). Printed parts (thigh and shin
shells, feet) are made in-house and are not listed. The leg form is still being iterated, so treat these as price checks
and re-export before ordering.

| File | Material | Process | Qty |
|---|---|---|---|
| `carrier.step` | 6061-T6 | CNC, 3+2 axis | 4 |
| `roll_housing.step` | 6061 | CNC 3 axis, 2 setups (or turn first) | 4 |
| `roll_retainer.step` | 6061 | Turned, then one 3 axis setup | 4 |
| `input_crank.step`, `input_crank_R.step` | 6061-T6 | CNC 3 axis, 3 setups | 2 + 2 |
| `pushrod.step` | 6061-T6 6.35 mm plate | Laser/waterjet or 2.5D CNC; 2 x 8 mm bores | 4 |
| `shin_spine.step` (+ `shin_spine.dxf`) | 6061-T6 0.500 in plate | Laser/waterjet profile, deburr | 4 |
| `thigh_fork_plate.step` | 6061-T6 5 mm plate | Laser/waterjet profile, deburr | 8 |
| `knee_stator_ring.step` | 6061 4 mm sheet | Laser/waterjet profile | 4 |
| `roll_stock.step` | Spacers 6061 tube; clamp washer steel plate | Spacers cut from tube; washer laser cut | 4 sets |

- Flat plates (shin spine, fork plate, stator ring, pushrod) are cut normal to the sheet, so the right-leg mirror is the
  same profile turned over: order one part number in the full quantity.
- Not listed: the knee axle sleeve and spacer, and the pivot sleeves, which are cut from 6063 or steel tube to length.
