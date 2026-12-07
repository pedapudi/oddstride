# JLCPCB board and assembly prices (read 2026-12-07)

These are the web prices from JLCPCB's online quote form (cart.jlcpcb.com/quote) with the owner's account logged in, read on 2026-12-07. The bare-board matrix was read without files; the assembly quotes below used each board's Gerber, BOM and placement files, uploaded with the owner's permission. No order was placed and nothing was saved to the cart. Reuse these figures instead of quoting again; re-read only a configuration not listed here, or when they are a few months old.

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

## Assembly quotes (5 boards made, 2 assembled)

Two assembled boards is JLC's minimum, so these are the prices for an order of 1 or 2 robot sets. Files: the current committed boards exported by `tools/fab.py` (`fabrication()`), all fitted SMD parts plus the through-hole parts D110 leaves with JLC (the core's ten radial brake capacitors, the logic board's 32 pogo pins). Hand-fit parts (each board's `HAND-FIT.md`) are not included, nor is shipping (about $25).

| Board | Stack quoted | Assembly type | Bare boards | Setup | Stencil | Parts | Extended-type fee | Joints and other | Assembly | **Order total** |
|---|---|---|---|---|---|---|---|---|---|---|
| Core | 6L 2/1 oz OSP | Standard (forced) | 99.42 | 25.75 | 8.27 | 117.91 (89 lines) | 132.33 (feeder loading) | 9.81 | 294.07 | **393.49** |
| PDN2 | 6L 1/0.5 oz ENIG | Economic | 49.30 | 8.24 | 1.55 | 67.22 (58) | 71.07 | 6.16 | 154.24 | **203.54** |
| Logic | 6L 1/0.5 oz ENIG | Economic | 59.00 | 8.24 | 1.55 | 107.85 (50) | 61.80 | 15.13 | 194.57 | **253.57** |

"Joints and other" is SMT joints, the hand-soldering charge ($3.61 a board, for the D110 through-hole parts JLC still fits), manual assembly (logic $7.59, the pogo pins) and packaging or nitrogen reflow (under $1).

**What decides the assembly type.** JLC's Economic assembly on 6 layers takes only ENIG and a standard stack-up, 1.6 mm, green ([PCBA capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)). Checked in the form on the core: Economic is offered at 1/0.5 and 1/1 oz ENIG and refused at 2/1 oz ENIG and with OSP. So 2 oz outer copper, or OSP, forces Standard assembly.

**What Standard costs over Economic**, read from the two types: setup $25.75 against $8.24, stencil $8.27 against $1.55, so about $24 more per design. Standard's feeder-loading fee ($3.01 per Extended type on the core) matches Economic's Extended fee ($2.96 per type on PDN2), so the per-type charge is the same either way.

**Consequences**
- The core stays 2/1 oz (D79, 60 A) and so stays on Standard; with Standard already forced, OSP saves the $18 ENIG charge at no cost in assembly.
- PDN2 and logic, if their copper passes at 1/0.5 oz, save the bare-board copper and the Standard premium together: PDN2 about $76 and logic about $78 per order against 2/1 oz ENIG with Standard. Moving them to OSP would bring back Standard and lose about $7 against ENIG, so ENIG is the right finish for them.
- Against today's stacks (2/1 oz ENIG on all three, all on Standard) the three quoted configurations save about $172 per order. The 1/0.5 oz copper on PDN2 and logic still needs the copper current and heating check.
- `COST-AUDIT.md` assumed Economic assembly for every board. That was never available at 2 oz; these quotes replace its setup figures.

**Order preparation found by the upload** (not price-relevant): JLC reported the placement file offset from the board and offered to re-align it, so the placement origin must be checked against the Gerber origin before a real order, along with every part's rotation (the export flags all of them as unverified). BOM lines that share one LCSC number under different comments (for example the two B5819W diodes, the two TPS259827 e-fuses) are left unselected by JLC until confirmed by hand.

The breakout was not quoted: its fabrication export reports a stale contract and needs `gen.py` rerun.

## Not checked here

- Colours other than green, other thicknesses, impedance control, and faster builds (2–3 days cost $66 more on a 4-layer board).
