# Power boards, round 4: split in two

Owner decision D27. Follow LOOP.md. Batch, then freeze.

| # | Item | What is wanted |
|---|---|---|
| S1 | Folders | `pdn/` becomes board 1 (motor power); new `pdn2/` is board 2 (computer power). Same file set in each, each with its own verify.py. Keep a copy of the single-board files as reference |
| S2 | Division | Board 1: BATIN, HOTSWAP, SEQ, PRECHARGE, MOTORBUS, LIMB, CHOPPER, AUX, MONITOR, CAN. Board 2: 12 V supply, isolator, FANS, USBPD, 12 V plug, telemetry. Show any part that should sit elsewhere, with the reason |
| S3 | Links | About 6 wires: VBAT_AUX, PWR_GND, +5V_PRI, SDA, SCL, ISO_CTRL. Real connectors and wire sizes; each feed protected at its source; one connector unplugged, reversed, or shorted must not start a fire, power the wrong side, or leave motors armed. Check I2C over the cable |
| S4 | Isolation | Board 2 holds the 8 mm band. No wire between boards may join motor ground to logic ground |
| S5 | Cross-board check | One check reads both boards' files and fails on wrong pin order, missing ground, unfused feed, or a mismatched net. Prove it on broken copies |
| S6 | USB-C | Keep today's USB-C circuit until the PPS study is judged. Make that block easy to swap |
| S7 | Size and heat | Smallest size you would trust to route for each, plug edges, heat path for the 12 V supply, mounting holes |
| S8 | Cost | Parts per board, types (shared types counted once across all boards), and the added joining plugs and wires |
| S9 | Main path | Board 1 stays 60 A; do not cut part margins to shrink |
