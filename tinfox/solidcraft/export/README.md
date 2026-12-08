# Tinfox MuJoCo / URDF export (all RS06)

Exported 2026-12-08 from the chassis E lite assembly with RS06 on all 12 joints.

## What was exported

- Assembly: `build/asm_lite_E_sim/tinfox.sc` (sha256 dc316243b2bc26e86cf4c1cc6e9a8370b3b83340de02206255de8df893b6aaa9), built in this worktree at commit ad71dfb (frames/E.json, params.json and motors.json hashes: see below).
  Chosen because `assemble.py` defaults to chassis D, but the RS06 robot the owner means is chassis E (STATUS.md, "Chassis E (small body)"; the roll report's 20.6 kg is the E lite build `asm_lite_E_e`). Lite leaves out bearings, spacers and sleeves (a few grams; their line-to-line fits read as contact).
  `asm_lite_E_e` in the main checkout predates the PDN2 change (bare board on a printed carrier replaced the 0.17 kg heatsink and fan adapter), so it was rebuilt rather than reused. `pdn2_carrier_e.sc` was missing from this worktree's build/ and was built first.
- SolidCraft 0.55.0, MuJoCo 4.1.0.
- Source hashes (sha256): `frames/E.json` 25176656528b85fdce5e3bfb30066f71ce8e0584b993f93c339cba591226d66c, `params.json` 90aaaa8148e9674e16f18d31b028a555a3755041245a2d7cc0340401a29b8d6d, `motors.json` 9a1c947cea96e258729bd258e5e8f54628c6cd494b8d0f3c0c054429e5e162a6.
- Output hashes (sha256): `export/mjcf/tinfox_sim.xml` 2dedd1f8c74d6a84a3573380325e09cbdf0d12187c416cb8bf1d6d4d99cd707b, `export/mjcf/tinfox.xml` 0f90c52452c48a80d7bdae159be152fefc271165b60bbb2b2fbe029034113a78, `export/urdf/tinfox.urdf` 6a24cec22990f5da89f75d50d3c52b8c5492a847b17cf5e4bd45512a19f3eba2.
- The earlier RS02 export is in `export/superseded/rs02/`.

## Commands

    cd tinfox/solidcraft
    ./build.py parts/pdn2_carrier_e.json
    TINFOX_ASM_TAG=sim ./assemble.py --frame=E --lite all          # about 40 s
    TINFOX_URDF_CHORD=0.6 TINFOX_ASM_TAG=sim ./assemble.py --frame=E --lite export
    .venv/bin/python checks/mujoco_check.py                        # writes export/mjcf/tinfox_sim.xml

`TINFOX_URDF_CHORD` is new in assemble.py (default 0.3 mm as before). Chassis E's body mesh has 226 000 faces at 0.3 and MuJoCo refuses more than 200 000; 0.6 gives 155 000. The chord only affects the meshes, not masses or inertias.

## Mass

Per-body masses and inertias are SolidCraft's, from the CAD solids. All 12 RS06 envelopes are 0.621 kg (RS06 CAN manual, p9 [2]; the spec sheet gives 0.615 kg [1]).

| | kg |
|---|---|
| CAD total (`assembly.mass_properties`) | 20.463 |
| Exported tinfox.xml, as written | 20.037 |
| Left out by the exporter | 0.426 |
| tinfox_sim.xml (after mirror repair below) | 20.435 |
| Roll report (build before the PDN2 change) | 20.602 |

Per group, one leg (FR): rollfixed 0.923, carrier 0.948, thigh 1.097, crank 0.032, rod 0.030, shin 0.275 (3.304 kg per leg; 13.2 kg for four); Body 7.218 kg.

Why 0.426 kg is missing: SolidCraft drops a body from the inertia when its mesh does not close. `ThighInner` on FL and RL (0.199 kg each) and `Pdn2Carrier` (0.028 kg) do not close; the FR/RR thighs are complete. `mujoco_check.py` gives the FL and RL thigh the inertial of the FR/RR thigh mirrored about the thigh's local z (the legs are mirrors; derived from the carrier-frame mirror), which restores 0.398 kg with the right centre of mass. `Pdn2Carrier` (0.028 kg, 0.14 %) is not restored. The proper fix is a closed ThighInner and Pdn2Carrier mesh in the CAD; then the repair does nothing. CAD 20.463 against the roll report's 20.602: the PDN2 heatsink (0.163) and fan adapter (0.010) were removed, carrier and standoffs (0.032) added.
Remaining uncertainty: the CAD total is +-1 kg (envelope blocks of boards, fans, lidar and skin at "Default" density 1.29 g/cm3; see scratch/roll_actuator/REPORT.md).

## Values in tinfox_sim.xml that are not CAD

| Value | Source | Confidence |
|---|---|---|
| Actuator force limit +-36 N m (position actuators, `forcerange`) | motors.json `peak_Nm` = RobStride command limit ±36 N m from the RS06 manual [2], read in electronics/ACTUATORS.md:219 (ours); the spec sheet's peak torque is also 36 N m (p31 [1]). The exporter's own `<motor ctrlrange>` (from the CAD envelope) also reads 36; the script asserts they agree and then drops that block | High |
| Armature 0.012 kg m2 on roll, hip, crank | Maker's output-side equivalent inertia (低速端等效惯量) 0.012 kg m2, spec sheet p31 [1], read in electronics/ACTUATORS.md:81 (ours). RS02 0.0042 stays in the ARMATURE table | Medium: a datasheet figure for the reflected rotor and gear, not measured; the knee motor drives the crank, so it sits on the crank, 0 on the knee and rod pin |
| Joint damping 0.05 N m s/rad | Assumption inherited from the first model, for numerical calm | Low; not measured |
| kp 80, kv 2 | Assumption (position gains of the check, not the robot's controller) | Low |
| Floor, friction 0.9 | Assumption | Low |
| Collision shapes: foot sphere r 22 mm at the shin end, shin capsule r 12 mm, torso box | Foot radius and leg lengths from params.json (foot_r, thigh_len 170, shin_len 148; not motor dependent, so unchanged from RS02). Capsule radius and torso box half-widths x 0.145, y 0.10 are rough proxies; box height from deck_z and floor_z. The CAD meshes do not collide | Medium for the foot; low for capsule and box |
| Loop equalities stiffened (solref 0.002 1, solimp 0.9995 0.9999 0.0001) | Tuned so the 30 g rod and crank do not stretch under knee torque; loop error stays under 0.02 mm | Medium |
| Stand height 0.275 m hip to foot centre at hip 30 deg, knee -60 deg | (thigh + shin) cos 30 deg from params.json | High |

## mujoco_check.py results (RS06, kp 80)

Stand 2 s: upright, base height 0.288 m (start 0.298), tilt 0.3 deg, peak 6.3 N m (RL crank), RMS up to 4.7 N m.
Trot in place 4 s: upright, height 0.273 to 0.298 m, tilt 3.9 deg, peak 13.3 N m (RL crank), RMS up to 7.1 N m (crank), no actuator at the 36 N m limit, none above the 11 N m rated torque in RMS, loop error 0.017 mm, no unexpected contacts. Full numbers: checks/mujoco_check-results.json.

## References

1. RobStride, RS series product specification (灵足时代RS系列产品规格介绍(2026.010.09).pdf), 2026-10-09, RS06 pages p31-32. https://github.com/RobStride/Product_Information, commit 9dcbce6d.
2. RobStride, RS06 user manual (CAN), RS06使用说明书261023.pdf, 2026-10-23: mass p9, phase currents p7-8, command limits. Same repository and commit.
3. Ours: `electronics/ACTUATORS.md` (how the RobStride documents were read; command limits at line 219, constants table at lines 72-96). A claim to check, not outside truth.
4. SolidCraft 0.55.0 mass properties (`assembly.mass_properties`) from the CAD solids; MuJoCo 4.1.0 for the model compile and checks.
