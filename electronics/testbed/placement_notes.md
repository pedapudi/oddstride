# Placement notes, test board

One two-layer board, 1 oz copper, HASL, 1.6 mm (TEST-PLAN.md). Four sections share one ground. The layout is built by `layout/testbed/build.py`.

```pcb-layout
{"size_mm": [100, 90], "copper_layers": 2, "copper_oz": [1, 1], "zones": [], "corner_radius_mm": 3}
```

- HOTSWAP (north-west): bench-supply and load terminals on the west edge; the shunt's Kelvin lines run as a pair to the filter parts, as on the core.
- ACTBUS and CHOPPER (east and north-east): the two XT30(2+2) ports face out of the east edge; supply and dump-resistor terminals on the north edge; Q_CHOP, D_BRAKE_FW and two 100 nF capacitors in one tight loop.
- MEASURE (south-centre): the XIAO's USB faces out of the south edge. Each INA237 sits beside its own shunt; the I2C bus runs between them.
- All parts on the top side.
