# Chassis E brow root: strength check (2026-12-09)

The owner asked whether the front wall has mounting points for the neck (the brow, which carries the L2 lidar), and whether the neck needs a CNC part for strength. This check derives the load cases from physics, measures the root on the built geometry, and compares three fixes. Scripts beside this file: `loads.py`, `fall_geometry.py`, `root.py`, `access.py`. Commits on `neck-strength`: 858e094 (analysis), 5d23afd (bulkhead prototype).

## Answers

- **The front-wall mounting points are adequate.** The post's M4 taps carry about 200 N each at the design load, a small fraction of what an M4 thread carries.
- **The printed root was not.** Its 4 mm flange joined only the neck's 2.4 mm bottom wall, and the roof ended free. The whole moment therefore bent that wall across the print layers: 35–69 MPa at the design load, against about 25 MPa allowed.
- **The root could not be assembled.** The notes said the four bolt heads were reached through the L2 bore, but the collar's seat disc closes the bore, and no straight tool line reaches any head.
- **No CNC part is needed, and none is wanted.** A stiffer neck would pass a fall's force into the L2.

## Inputs and how sure they are

| Input | Value | Source; confidence |
|---|---|---|
| Robot | 20.6 kg; CG x −12.5, z −3.3; I_yy 0.92 kg·m² | `asm_lite_E_e` (sha 023de031); ±1 kg. The FL and RL thighs have open meshes, so they take their mirror legs' I_yy |
| L2 | 230 g; CG x 341.8, z 17.6 | Mass: Unitree L2 manual v1.1, p. 15. CG: the CAD envelope's centroid, ±10 mm |
| Brow (before the change) | 160 g PLA (138 g ASA); CG x 263.4, z 47.8 | CAD |
| Root moment | 0.52 N·m per g vertical; 0.10 N·m per g fore-aft | `loads.py` |
| Landing model | mean force mg(1 + drop/0.10 m); peak π/2 × mean | Roll study; medium confidence |

## Load cases (`loads.py`)

| Case | Head load | Root moment |
|---|---|---|
| Trot, duty 0.5 / 0.35 | 1.57 / 2.24 g | 0.82 / 1.17 N·m |
| 15 cm drop, four feet / front pair first | 3.93 / 4.47 g | 2.04 / 2.32 N·m |
| 30 cm drop, four feet | 6.28 g | 3.26 N·m |
| 30 cm drop, front pair first (the roll study says this needs a landing strategy) | 7.15 g | 3.71 N·m |
| **Design: 30 cm drop on four feet × 1.15** | **7.23 g** | **3.75 N·m** |

The landing pulse lasts about 0.1 s, much longer than the brow's natural period, so the brow sees it as a static load. Standing carries 0.52 N·m continuously.

## Falls (`fall_geometry.py`)

The robot is modelled pitching nose-down about its rear feet, on the built meshes.

- **Stand pose:** the front feet are already on the ground. With the front legs limp, the thighs land at 17°.
- **Front legs swept forward:** the feet land at 9°.
- **Thighs folded flat back (hip 90°):** the feet land at 24.3°, just before the L2 at 24.6°.
- **Thighs folded past flat (hip 135°):** only here does the L2 land first, at 24.6°, with 25.7 J to absorb. It moves 12.5 mm before the thighs share the load at 25.8°.
- **Tripping over the front feet:** this needs more than 2.0 m/s. The L2 then lands after 68° of pitch, with at least 9 J.
- **Walking into a wall:** the L2 dome is the most forward point at stand. Hitting a wall at 0.5 / 1.0 / 1.5 m/s brings 2.6 / 10 / 23 J. A head-on bump is therefore the plausible head strike.

## L2 limits

Unitree publishes no shock or vibration rating. The manual says the housing "cannot bear additional loads" (p. 7). Its other notes are that strong vibration degrades performance and that impacts should be avoided in transport. In the design case the L2 carries only its own 16 N of inertia, on its four M3 screws. Stopping 10–26 J within millimetres means forces in the kN range, so the brow should be the part that breaks.

## Allowables

| Basis | Along layers | Across layers |
|---|---|---|
| ASA, Bambu TDS V2.0 (annealed coupons; HDT 92 °C) | 52 MPa | 35 MPa |
| As printed, factor 0.7 (judgement; plausible range 0.5–0.85) | 36 MPa | 25 MPa |
| Sustained creep limit, about 0.2 × strength (judgement) | 10 MPa | 7 MPa |

The project's earlier "15 MPa at 2× operating load" first appears as a PETG-CF screen in a delegate brief (commit 406ab9f) with no datasheet behind it. It stacks a 2× load factor on a reduced strength, so this check does not use it.

## Root, measured on the built geometry (`root.py`)

The root-face material spans z 51.0–61.0, and the roof (z 73.4–76.0) is unsupported. The bolt row sits 4.7 mm above the bottom wall's mid-plane.

| Root | Stress at the design load | Notes |
|---|---|---|
| As drawn | 35–69 MPa across the layers (5–10 standing) | 798 N total bolt load |
| Bulkhead, 4 bolts | 15.0 MPa | |
| **Bulkhead, 2 bolts (built)** | **21.6 MPa in the layer plane (3.0 standing)** | 399 N per bolt; head bearing 17.7 MPa |

With 2 bolts the root breaks at about 6.3 N·m, 1.7× the design load. That is about 36 N on the L2's lower rim or 143 N on its dome. Only 2 bolts are used because a driver slot reaching the outer bolts at y ±16 would leave about 0.2 mm of wall at the collar's outer skin.

## Options

| | A: printed bulkhead (built) | B: spine extended into the neck | C: CNC neck bracket |
|---|---|---|---|
| Pieces and fasteners | No new piece; 2 fewer M4 | The spine becomes 200 × 38.1 × 6.35 with face holes only, so it fits the JLCCNC subsidy ($2–7; about $25–35 normally); 2 M4 driven down through the neck roof | One more piece and 6–8 more screws |
| Strength | 21.6 MPa in the layer plane | The 2.4 mm roof bends at about 100 MPa unless webs are added | High |
| Service | L2 off, then a long driver through the seat-disc slot | Brow and L2 come off as one unit; the spine cannot come off without the brow | As now |
| L2 in a head strike | The root breaks first | Stiffer path; unclear what breaks first | The L2 takes the hit |
| Cost | No metal change | See above | About 150 × 80 × 50 with an inclined seat face: outside the subsidy's size limits, about $50–90, not quoted |

**Recommendation: A, built in 5d23afd.**

- A 6 mm bulkhead closes the neck at the post.
- It is fixed by 2 M4 × 12 into the post's middle taps, driven with a 3 mm hex driver about 150 mm long through a new slot in the seat disc. The post's two outer taps are now unused and can go in the next frame revision.
- It has a cable opening beside the post and a 0.5 relief at the spine end.
- **Print the brow in ASA.** The L2's base can reach 85 °C, above PLA's 54 °C and PETG HF's 62 °C. The brow is 173 g in PLA, 149 g in ASA.

**Checks on the prototype:**
- Static interference check: `checks/fastcheck-static-asm_lite_E_neck.json`. The brow touches only the post and the L2 seat, as designed; it is 0.5 from the spine and keeps the 0.8 reveal to the lid.
- The driver line to both bolt heads is clear. A bolt head carried on the driver rides about 0.1 mm over the neck's bottom wall as it passes the slot, so it slides along that wall.
- The exterior form is unchanged; the bulkhead sits wholly inside the skin.
- The bulkhead bridges about 20 mm in print.
- Render: `renders/chassisE_neck_root_section.png`.

## Open

- Whether the L2's window survives 36–143 N is unknown.
- A printed skid under the head is an option.
- The L2 cable route is not modelled.
- The bulkhead's effective width is a hand estimate, good to about ±50 %.

## Sources

- Unitree, *4D LiDAR L2 User Manual* v1.1, pp. 7 and 15: https://oss-global-cdn.unitree.com/static/Unitree%204D%20LiDAR%20L2%20User%20Manual.pdf
- Bambu Lab, *ASA Technical Data Sheet* V2.0: https://cdn.shopify.com/s/files/1/0584/7236/6216/files/Bambu_ASA_Technical_Data_Sheet.pdf
- Bambu Lab, *PLA Basic Technical Data Sheet*: https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf
- Bambu Lab, *PETG HF Technical Data Sheet*: https://store.bblcdn.com/3a230e260a3a47c2b0db0156e07eef91.pdf
