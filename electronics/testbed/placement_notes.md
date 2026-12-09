# Placement notes, test board

One two-layer board, 1 oz copper, HASL, 1.6 mm (TEST-PLAN.md). Four sections share one ground. The layout is built by `layout/testbed/build.py`.

```pcb-layout
{"size_mm": [100, 90], "copper_layers": 2, "copper_oz": [1, 1], "zones": [], "corner_radius_mm": 3}
```

- HOTSWAP (west): bench-supply and load terminals on the west edge; three TOLLs in a column with the controller and its parts east of them; the load-step TOLL below. Test pads at the shunt's Kelvin pads for a DMM.
- ACTBUS and CHOPPER (east): supply and dump-resistor terminals on the north edge; D_IN, D_BRAKE_FW and Q_CHOP in a row under them; the bus spine runs south on F.Cu to the two ASR shunts, and the two XT30(2+2) ports face out of the east edge. Power pours are on F.Cu only, so B.Cu stays one ground plane; signals cross the spine on B.Cu. The comparator block sits west of the spine.
- MEASURE (south-west): the XIAO's USB faces out of the south edge; the transceiver and CAN pads west of it, I2C pull-ups and NTC inputs east. Each INA237 sits beside its own shunt.
- All parts on the top side.
