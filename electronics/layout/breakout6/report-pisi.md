# Breakout power-integrity check

The six-outlet board retains front-side reliefs for hand soldering under D48. Outlet power pins, fuse clips and C_BRK_BULK now inherit solid joins on the back and on any inner plane serving their net. The six isolated fused outlet nets have no inner plane. No parts changed.

| Finding | Before | After |
|---|---:|---:|
| XT30 positive joins | Three nominal 1.0 mm spokes on each outside layer | Nominal 1.5 mm front spokes and solid back joins |
| Fuse clips and C_BRK_BULK | Relief wherever the zone met a pad | Nominal 1.5 mm front spokes and solid joins below |
| Outlet 3 minimum copper section at 15 A | 0.2768 mm² | 0.4188 mm² |
| Outlet 3 drop at 15 A | 10.07 mV | 8.83 mV |
| Total copper loss with outlets 3 and 6 at 15 A each | 0.854 W | 0.797 W |
| Peak copper rise in that case | 8.01 K | 7.32 K |

KiCad 9.0.8 reports zero errors, unconnected items and parity differences, with six existing silk warnings. Placement passes 25 of 27 checks. The fixed link lands leave 4.02 mm at H_BRK_1 and H_BRK_2 against 4.60 mm, and the outlet-4 fuse clip to resistor gap is 2.89 mm against 3.00 mm. The board retains the assembly conditions in [NOTES.md](NOTES.md).

To update an existing board, run `tools/.venv/bin/python layout/breakout6/build_copper.py --joins-only tools/out/breakout6/breakout6.kicad_pcb` from `electronics/`. The full copper build applies the same join rules.
