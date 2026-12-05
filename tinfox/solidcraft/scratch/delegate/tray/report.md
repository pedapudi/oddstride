The PCB top-view orientation puts the fan-header edge at body X = −54.5. Connector heights are modeled estimates. All dimensions below are in mm.

The four [install JSONs](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/elec_layout/install) are ready. The [gen_parts.py copy](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/elec_layout/gen_parts.py) regenerates `a_deck.json` from the revised B deck. [Refreshed tray render](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/elec_layout/renders/elec_layout_tray.png).

| Bolt pair, body (X, Y) | Placement |
|---|---|
| (−72.08, ±62) | Rear shoulder before the first breakout cable lane, with 2.5 mm sleeve clearance to logic |
| (88.83, ±69) | Ears between front cable lanes two and three, with 0.5 mm sleeve clearance to core |

All four heads are accessible from above. Minimum footprint clearance is **19.06 mm**.

| M3 hole | Body (X, Y) |
|---|---|
| H1 | (−50.5, −67) |
| H2 | (17.5, −67) |
| H3 | (−51, 9) |
| H4 | (18, 44) |
| H5 | (−50.5, 39) |
| H6 | (−7.7, 67) |

| Support result | Rear | Front |
|---|---:|---:|
| Overhang from bolt axis | 73.42 | 23.67 |
| Deflection at outer plug, 40 N downward | 0.34 | 0.23 |

Bolt axes span 160.91. Unit-load bending with \(E=69\) GPa and \(I=bt^3/12\) gives 0.238 mm band flex plus 0.099 mm support flex at the worst rear plug. If 0.23 mm is required there, the additional support location is near (−133.58, ±34.5), at the lower logic PCB edge.

| Private gate | B | A |
|---|---:|---:|
| Static overlaps, excluding four bolt engagements | 0 | 0 |
| +Z 120 lift overlaps, cover removed | 0 | 0 |
| Hand-space overlaps across 39 zones | 0 | 0 |

Lift clearance was **4.5 mm**. The capacitor tops out at **Z 152.125**, with **17.51 mm** minimum cover clearance. No final checks failed.

**For the electronics team**

| Board (x, y) | Body (X, Y) |
|---|---|
| (9, −17.58) | (−72.08, −62) |
| (133, −17.58) | (−72.08, 62) |
| (2, 143.33) | (88.83, −69) |
| (140, 143.33) | (88.83, 69) |