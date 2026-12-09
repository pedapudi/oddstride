# Leg actuator mounts, RS06: carrier fix, strength, CNC cost (2026-12-09)

Commits on `leg-cnc-cost`: 5b262b4 (carrier rebuilt for the RS06 hip), c0075eb (strength), 2ed3a81 (cost variants and quote files). Scripts beside this file: `carrier_rs06.py`, `strength.py`, `fe_carrier.py`, `gen_variants.py`. Quote files: `releases/quote-legs-rs06/` (README there; STEP files are gitignored).

## 1. Carrier fix

**Cause.** `assemble.py` uses `chassis_d_carrier` only on frame D, and `carrier` on frames A, B, E and E_FLAT. The RS06 change (0927524) updated only the D part, so `carrier.json` stayed at its RS02 form. Its R10 saddle fillet, picked at a fixed point, no longer fit the 6.7 mm of exposed neck on the RS06 cup, and the build failed.

**Fix.** `carrier.json` now takes D's parametric RS06 construction, written by `carrier_rs06.py`:
- the saddle fillet is the smaller of R10 and the exposed neck less 1 mm (5.7), with an exact edge pick;
- D's frame-specific belt and RS02 port cuts are left out;
- the two lead windows move to the RS06 sockets at ±z. Only geometry shows that the 26 × 14 window clears a plug with puller jaws (19.8 × 10.4); no plug is modelled.

**Checks on E_FLAT lite:** static check with no carrier overlaps; the 698-pose sweep with no collisions; all four legs come out; `motor_complex.py` passes every item.

**Built with the stale RS02 carrier.** Each item below needs a rebuild or a correction:
- the assemblies `asm_lite_E_e`, `asm_lite_E_pdnb`, the E_FLAT cost-variant build, and all A and B builds;
- their 49 check files. Each shows the carrier inside its RS06 hip motor by about 20,550 mm³; the reviews never counted it because the checker files these as same-part or adjacent pairs;
- the "fits as in D" statement on line 279 of the chassis E notes;
- the MJCF and URDF export (38a5628);
- the `chassisE_*` renders and the exploded viewer;
- `quote-limbs/carrier.step` in the main tree.

## 2. Strength

The load is twice the operating leg load (500 N normal, 300 N side), with the roll and pitch moments capped at the RS06 peak of 36 N·m. The carrier was modelled with quadratic tetrahedra and the hip motor as a rigid body; regional peaks agree within 1 MPa at mesh sizes 4 and 2.5 mm, except at one sharp model corner.

Printed allowables come from the PETG HF datasheet as a stand-in, since no PETG-CF datasheet was found: ×0.7 as printed (24 MPa along the layers, 16 across) and about 0.2× strength for creep. The project's earlier "15 MPa at 2×" figure is not used (see `scratch/chassis_e/neck/REPORT.md`).

| Part | Worst section | Stress | 6061 margin | Verdict |
|---|---|---|---|---|
| Carrier | neck corner (FE, sharp model corner) | 50–54 MPa | 5.1× | metal |
| | cup ring (FE) | 14.5 MPa | 19× | |
| | stop root at the hard stop | 58.6 MPa | 4.7× | |
| Roll housing | ear root | 34 MPa | 8× | metal |
| Input crank | arm at the hub | 52 MPa | 5.3× | metal |
| | pin bearing | 37 MPa | 7.5× | |
| Roll retainer | outer-ring land | 0.6 MPa | | metal: it sits in the preloaded roll-stator screw stack, so creep rules out printing |

All four parts stay 6061.

**Two flags outside these parts**, both found at the stacked 2× envelope:
- the 6810 bearing pair reaches its static rating (s0 0.96);
- the hip ear M4 joint opens (4.6 kN against 3.75 kN preload).

## 3. Cost

| Part | Current | Proposed variant | Change | Estimate |
|---|---|---|---|---|
| Carrier | 6 setups (3+2), 3D crown and saddle; never quoted for RS06 | `carrier_2p5d` | 4 setups (−X, +X, +Y, −Y), straight stepped cup, neck on a flat land, rim notches cut along Y, no 3D surfacing; FE peak 31 MPa | 25–40 % lower, low confidence |
| Roll housing | 2 setups, crowned barrel and R3 ear root by ball end mill; $68.63 for 1, $271.00 for 4 | `roll_housing_2p5d` | straight barrel R45.2; Ø65 H7 bearing bore kept | 10–25 % lower, low confidence |
| Roll retainer | lathe + 1 setup, domed; $28.54 for 1, $85.36 for 4 | `roll_retainer_flat` | flat 90.4 × 5 ring, a plate part with no side features; fits the subsidy's 200 × 200 × 15 class | $2–7 on the subsidy |
| Input crank | 3 setups, Ø6 H7 pin bore; $55.63 for 1 | `input_crank_sub` (and `_R`) | pin bore drilled 5.8 to ISO 2768-m and reamed 6 H7 at assembly | $2–7 on the subsidy |

`roll_housing_2p5d` pairs with `roll_retainer_flat`; both are R45.2 at the joint.

**Checks with the variant carrier, housing and retainer on E_FLAT:** static clean; the 698-pose sweep has no collisions; all four legs come out. The carrier comes closer to the brow (on the `neck-strength` branch): 1.19 mm in the sweep and 0.37 mm on removal.

## JLCCNC instant quotes (coordinator, 2026-12-09)

All quoted at quantity 1, in 6061 with bead blast and anodize, ISO 2768-m, on the standard build. This was a normal order, not the subsidy.

| Part | Current | Variant |
|---|---|---|
| Carrier | manual quote (no instant price) | `carrier_2p5d`: manual quote |
| Roll housing | $68.63 | `roll_housing_2p5d`: $64.61 (−6 %) |
| Roll retainer | $28.54 | `roll_retainer_flat`: $23.00 (−19 %) |
| Input crank | $55.63 | `input_crank_sub`: $55.63 (the bore change matters only for the subsidy) |

The straight barrel saves little, because the housing's price is machining-dominated even without the crown. The carriers need a signed-in manual quote.
