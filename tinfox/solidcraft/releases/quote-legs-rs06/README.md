# Leg actuator mounts, RS06, for quotes (2026-12-09)

STEP files from `build/step/` (millimetres, leg frame). Quantities are per robot (four legs). 6061, bead blast and
anodize, ISO 2768-m unless a line says otherwise. The STEP files are not committed (`*.step` is ignored); rebuild
with `./build.py parts/<name>.json` and copy from `build/step/`. Reasons and checks: `scratch/legs_cnc/REPORT.md`.

| File | What | Setups | Qty | Notes |
|---|---|---|---|---|
| `carrier.step` | current carrier, rebuilt for the RS06 hip | 6 (3+2), 3D contoured cup and saddle | 4 | baseline; never quoted for RS06 |
| `carrier_2p5d.step` | cost variant: straight stepped cup, neck on a flat land, rim notches | 4 (-X, +X, +Y, -Y), no 3D surfacing | 4 | same interfaces and functions |
| `roll_housing.step` | current housing | 2, crowned barrel and R3 ear root by ball end mill | 4 | quoted $68.63 for 1, $271.00 for 4 |
| `roll_housing_2p5d.step` | cost variant: straight barrel R45.2 | 2, no 3D surfacing | 4 | O65 bearing bore H7 (controlled fit) |
| `roll_retainer.step` | current domed retainer | lathe + 1 | 4 | quoted $28.54 for 1, $85.36 for 4 |
| `roll_retainer_flat.step` | cost variant: flat ring 90.4 x 5 | 2, plate part | 4 | fits the subsidy class 200 x 200 x 15, no side features |
| `input_crank.step`, `input_crank_R.step` | current crank, left and right | 3 | 2 + 2 | quoted $55.63 for 1; O6 H7 pin bore |
| `input_crank_sub.step`, `input_crank_sub_R.step` | the same crank with the pin bore drilled 5.8 | 3 | 2 + 2 | all ISO 2768-m, for the subsidy; ream 6 H7 at assembly |

Pair `roll_housing_2p5d` with `roll_retainer_flat` (both R45.2 at the joint).
