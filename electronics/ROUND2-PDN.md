# Power board, round 2

The first corrected power board is safer than v8.6 but is **not accepted**. It has 260 fitted parts (v8.6: 129), 43 extended types (33), needs about 160 x 165 mm (v8.6: 95 x 78) and carries 30 A. Arbiter items, by priority.

| # | Problem | What is wanted |
|---|---|---|
| R1 | Main path is 30 A. The v8.6 specification asks for 100 A. The XT90 limit is the cause; its rating has a margin of 1.0, while D3 asks for 2x on contacts | Raise the main path. Show what limits it at 30, 60 and 100 A (connector, fuse, FET, shunt, copper, via). Options: solder pads or the QS8 pads already drawn, parallel contacts, a larger fuse. Give the part, the margin and the price. State what is lost at each level |
| R2 | 160 x 165 mm will not fit the space reserved in Tinfox: its electronics envelope is 130 x 135 x 32 mm for everything | Give the smallest board you can justify, with the area of each block. Try both sides (Standard assembly allows it), smaller connectors, and smaller supplies |
| R3 | The sequencing block has 59 parts, the largest of any block | Justify each or replace it with fewer. Compare again against one protection controller. Nothing removed may weaken a safety check |
| R4 | SW3526 is reported out of stock | Choose a USB-C chip that can be bought now with the same two outputs; say what changes |
| R5 | Rows with a margin of 1.0 are marked PASS | Report the margin against the D3 target, and fail or flag any row below it |
| R6 | The short-circuit safety of the hot-swap FETs, the precharge resistor pulse and the start-up sequence are unproven | Simulate them with SPICE (libngspice is installed) over tolerance and temperature, at 30, 42 and 58.8 V |

Keep the owner decisions in `DECISIONS.md`. Do not add parts except to fix a proven fault, and say which fault each added part fixes. Owner choices still open: 12 V supply, 14S charge limit, heavy robots.
