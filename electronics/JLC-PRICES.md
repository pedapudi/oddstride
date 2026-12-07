# JLCPCB bare-board prices (read 2026-12-07)

These are the web prices from JLCPCB's online quote form (cart.jlcpcb.com/quote) with the owner's account logged in, read on 2026-12-07. No files were uploaded and no order was placed. Reuse these figures instead of quoting again; re-read only a configuration not listed here, or when they are a few months old.

**Fixed for every row:** FR-4, 5 boards (JLC's minimum), 1.6 mm, green solder mask, white silkscreen, 3–4 day build, single design and single boards unless the row says panel, standard tolerances, no impedance control, 0.3 mm minimum via. Prices in US dollars for the 5 boards, before shipping (about $25 by UPS) and coupons.

## What sets the price

Board area and layer count matter little. The copper weight and the finish are what you pay for. Each is a charge per design and order, nearly the same at every board size here:

| Charge | 6 layers | 4 layers | 2 layers |
|---|---|---|---|
| Engineering fee (or the "special offer" base for boards up to 100 × 100) | $33 (core, logic); $32 base (PDN2, breakout) | $25; $8 base | $4 |
| 2 oz outer copper instead of 1 oz | $35–38 | $35–38 | $35–38 |
| 1 oz inner copper instead of 0.5 oz | $17 | $17 | — |
| ENIG finish | $17–18 | — | — |
| Lead-free HASL | not offered on 6 layers (only ENIG or OSP) | $5 | $1.20–1.40 |
| Epoxy-filled and capped vias | free (6 layers are upgraded to it) | $17–18, the 4-layer default; tented vias are free | tented, free |
| Board area | $8–10 for 5 boards of 64–150 cm² | $8–9 | $6–7 |

The 6-layer price for a board up to 100 × 100 mm (PDN2, breakout) is a $32 flat base that includes the engineering fee and area.

## Prices per board design (5 boards)

| Board, size | 6L 2/1 oz ENIG (current) | 6L 2/1 OSP | 6L 1/1 OSP | 6L 1/0.5 OSP | 4L 2/1 lead-free HASL* | 4L 1/1 HASL* | 4L 1/0.5 HASL* | 2L 2 oz HASL | 2L 1 oz HASL |
|---|---|---|---|---|---|---|---|---|---|
| Core, 130 × 116 | 116.36 | 98.06 | 59.96 | 42.80 | 116.87 | 78.77 | 61.61 | 54.30 | 16.20 |
| Logic, 110 × 112 | 113.25 | 95.25 | 58.05 | 41.00 | 113.68 | 76.48 | 59.43 | 52.06 | 14.86 |
| PDN2, 100 × 64 | 101.41 | 84.11 | 48.81 | 32.00 | 86.04 | 50.74 | 33.93 | 43.89 | 8.59 |
| Breakout, 96 × 67 (current: 4L 2/1) | 101.41 | 84.11 | 48.81 | 32.00 | 86.04 | 50.74 | 33.93 | 43.89 | 8.59 |

\* With the 4-layer default of epoxy-filled vias ($17–18 of each 4-layer price). Tented vias would take that off, if no via sits in a pad.

Where the boards stand: the core has 510 vias inside SMD pads, PDN2 102 and logic 29 (thermal vias under power parts); the breakout has none. So a 4-layer core, PDN2 or logic would keep the filled vias.

## Three boards as one panel (core, PDN2, logic)

Panel by customer, 245 × 186 mm, 3 different designs, 6 layers, 5 panels:

| Copper and finish | Price | Against three separate boards |
|---|---|---|
| 2/1 oz ENIG | 184.11 (engineering 33, panel fee 33.08, ENIG 21.90, outer copper 48.20, inner copper 18.43, area 29.50) | 331.02 |
| 2/1 oz OSP | 162.21 | 277.28 |
| 1/0.5 oz OSP | 95.58 | 115.80 |

A panel pays the copper, finish and engineering charges once instead of three times. Its whole stack has to be the same, so one board needing 2 oz puts 2 oz on all three. This covers the bare boards only: assembly pricing for a mixed panel was not checked.

## Not checked here

- Assembly (PCBA). Its price needs the Gerber, BOM and placement files uploaded to the quote form. `COST-AUDIT.md` uses JLC's published fee schedule: Economic assembly $8.18 setup, $1.53 stencil and $0.45 placement check per design, $3 per Extended part type, $0.0016 per SMT joint.
- Colours other than green, other thicknesses, impedance control, and faster builds (2–3 days cost $66 more on a 4-layer board).
