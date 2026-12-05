[Three-quarter comparison](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_studio.png) · [Side comparison](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_side.png) · [YZ sections and electronics plan](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_section.png) · [Python script](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/massing/massing.py)

| Variant | Pack-top Z | Belly Z | Ground gap stand / tuck / sit | Min. leg gap at ±62° | Finger lane | ΔCoM Z |
|---|---:|---:|---:|---:|---:|---:|
| A | +144.1 | −63.6 | 233.8 / 38.5 / 144.0 | 6.6 | 22 | −1.12 |
| B | +105.1 | −63.6 | 233.8 / 38.5 / 144.0 | 6.6 | 22 | −7.14 |
| C | +99.6 | −69.1 | 228.3 / 33.0 / 138.6 | 1.6 | 22 | −8.42 |

Dimensions are in mm. ΔCoM uses the packs-on-top ledger with constant part masses. Each variant fits **50,750 mm² of bare boards on one 70,726 mm² level**. That layout adds **129 mm to the wheelbase** while retaining track width.

- **A** drops the belly 14.4 mm. The common board plane sits below the Z0 body split, with the core heatsink setting the floor.
- **B** keeps A’s floor. Electronics and receiver wiring set the **39.1 mm recess**.
- **C** uses a belly pan and the adopted **33 mm level-tuck ground reserve** for a **44.5 mm recess**. The front thigh comes within **1.6 mm** at −62°.

Opposed Y slides clear 135 mm of withdrawal in stand. Recessed X slides hit the fixed hip housings. The model allows an 8 mm receiver stack and 3 mm button stroke. Exported leg meshes may predate the latest edits.

Run either command from `solidcraft`. The full comparison took about four seconds.

```bash
../.venv/bin/python -B scratch/massing/massing.py
../.venv/bin/python -B scratch/massing/massing.py --variant C --pose tuck-in
```