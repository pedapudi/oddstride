# Placement notes, test board

One two-layer board, 1 oz copper, HASL, 1.6 mm (TEST-PLAN.md). Six sections share one ground. The layout is built by `layout/testbed/build.py`.

```pcb-layout
{"size_mm": [100, 90], "copper_layers": 2, "copper_oz": [1, 1], "zones": [], "corner_radius_mm": 3}
```

- HOTSWAP (west): bench-supply and load terminals on the west edge; three TOLLs in a column with the controller and its parts east of them; the load-step TOLL below. Test pads at the shunt's Kelvin pads for a DMM.
- ACTBUS and CHOPPER (east): supply and dump-resistor terminals on the north edge; D_IN, D_BRAKE_FW and Q_CHOP in a row under them; the bus spine runs south on F.Cu to the two ASR shunts, and the two XT30(2+2) ports face out of the east edge. Power pours are on F.Cu only, so B.Cu stays one ground plane; signals cross the spine on B.Cu. The comparator, its backup divider and REF_CHOP sit west of the spine; the rev B relative trigger (input filters, blocking diodes, matched pairs Q_BK and Q_BKC) sits between them and the spine, next to the bus and supply pours it reads. Its test pads (BSN, BKO, REF, CHN, VCH) are in a row with a ground pad at the west end.
- MEASURE (south-west): the XIAO's USB faces out of the south edge; the transceiver and CAN pads west of it, I2C pull-ups and NTC inputs east. Each INA237 sits beside its own shunt.
- SENSE (west, under the hot-swap's load switch): the precharge-ready stage (Q_PR, U_REF, U_CMP_B) and the weak-pack stage (U_CMP_MID, the lower-pack string as a two-column ladder with its bottom leg and C_MID by U_CMP_MID, the presence stage Q_LWEAK by the XIAO), with J_MID for the middle-wire supply at the west edge. Since P62 the upper-pack level shifter (U_TOP, Q_TOP and the R_TOP_E string) sits in the free strip north of the hot-swap beside VIN_HS, and U_TOP's supply (Q_TOPN, D_TOP, R_TOP_BIAS and the switch Q_TOPS, Q_TOPG, R_TOPS_E, R_TOPS_B) west of the hot-swap TOLLs on the VIN_HS feed: both take the pack and feed only U_TOP, and moving them leaves the sense block room to route. Its test pads run in one row above J_MID with a ground pad below it, so a DMM reaches every threshold node from one place.
- LINK (centre): the two BSS138 level shifters beside the XIAO's bus, the far-end INA237 with its 4.7 kohm pull-ups and 100 ohm feed above them, and the near-end and far-end cable pads (J_LINK_N, J_LINK_F) side by side, so the test cable leaves the board and returns next to where it left.
- All parts on the top side.
