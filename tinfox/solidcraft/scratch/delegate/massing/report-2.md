A, B, and C retain today’s **443.8 mm wheelbase**. The **+129 mm wheelbase** version appears once, in the side comparison.

[Three-quarter](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_studio.png) · [Side](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_side.png) · [Sections](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_section.png) · [Plan](/home/sunil/git/oddstride/tinfox/solidcraft/renders/massing_plan.png) · [Script](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/massing/massing.py)

| Measure | A | B | C |
|---|---:|---:|---:|
| Pack-top Z / belly Z, mm | +144.1 / −52.1 | +139.1 / −52.1 | +135.9 / −69.1 |
| Ground gap stand / tuck / sit, mm | 245.2 / 49.9 / 159.4 | 245.2 / 49.9 / 159.4 | 228.3 / 33.0 / 142.7 |
| Closest leg gap at ±62°, mm | 4.1 | 4.1 | 4.1 |
| Lidar bay L × throat W × H, mm | 206.2 × 68.0 × 71.2 | 206.2 × 68.0 × 66.2 | 206.2 × 68.0 × 63.0 |
| Usable tapered bay, litres | 1.33 | 1.23 | 1.17 |
| ΔCoM Z vs. packs-on-top, mm | +1.24 | +0.47 | −1.13 |

The removable lid spans **208 mm** at the shoulders. Roll-motor crowns set the floor, the rolled thigh envelope tapers the sides, and the packs and head/neck chase bound the length. The lidar seat sets the lid height, with the level scan plane 2 mm above the packs.

**PDN2 fits** in the wider part of the bay with 4 mm per edge. The remaining boards still need two body levels plus the raised shelf. Even crediting the bay area, one level is **7,134 mm² short** with today’s logic board and **4,670 mm² short** after the 20% cut.

A’s electronics stack sets its floor. B gains **5 mm** of recess by routing receiver leads forward. C reaches **8.2 mm** before rearward withdrawal over the hips binds, while retaining **33 mm** in level tuck. Both packs have 22 mm finger lanes and clear a 135 mm rearward slide in stand. CoM uses constant ledger masses. Exported leg meshes may predate current edits.

```bash
../.venv/bin/python -B scratch/massing/massing.py
```