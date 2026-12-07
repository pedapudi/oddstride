# Circuit board cost audit (2026-12-07)

Scope: the motor core (`pdn`), PDN2, the logic board and the motor breakout (`pdn/breakout6`, two per robot). Analysis only; no design file was changed. Parts lists and boards were read as of 2026-12-07 while two other agents were editing them. The scripts and catalogue snapshot are in the session scratchpad (`costaudit/model.py`, `scen.py`, `panel.py`, `cat.json`).

## How the numbers were made

| Element | Source | Confidence |
|---|---|---|
| Parts | Live JLC catalogue price for every fitted LCSC number, at the order quantity, with JLC's minimum purchase and attrition | High (prices move daily) |
| Extended fee | $3 per charged Extended type, per board, per order; the four Preferred types are free (flag read from the catalogue) | High |
| Assembly setup | JLC Economic: $8.18 setup + $1.53 stencil + $0.45 placement check per board design per order. Economic allows 6 layers, 1.6 mm and one-sided parts (every board here is one-sided) | High for the fee schedule; 2 oz under Economic not confirmed |
| SMT / through-hole | $0.0016 per SMT joint; $3.58 per order + $0.0164 per hand-soldered joint (JLC price page) | High |
| Bare boards | **Estimated, not quoted.** Fitted to the owner's 2026-12-02 cart prices in `quotes.md` (6-layer, 2/1 oz, ENIG): about $94 fixed per design for boards near 100 mm, $116 for larger ones, plus $226 per m² ordered. The panel series (5 to 30 pieces) fits that line closely; the fixed charge for other sizes is inferred | ±20 % |

Not included: shipping (about $25 per order), US import duty, hand-fitted parts bought outside JLC, cables, hardware.

The boards are all 6-layer (4-layer for the breakout), 2 oz outer and 1 oz inner copper, ENIG, through vias only (0.3 mm smallest drill), and one-sided assembly.

## 1. Cost model

**Per robot (one core, one PDN2, one logic board, two breakouts)**

| Element | 5 sets | Share | 10 sets | Share | (2 sets, for D5) |
|---|---|---|---|---|---|
| Bare boards | $92.6 | 28 % | $51.6 | 22 % | $228 (38 %) |
| Setup and stencil | 8.1 | 2 % | 4.1 | 2 % | 20 |
| Extended fees | 66.6 | 20 % | 33.3 | 14 % | 166 (27 %) |
| Parts | 152.8 | 46 % | 138.4 | 58 % | 176 (29 %) |
| SMT joints | 3.2 | 1 % | 3.2 | 1 % | 3 |
| Through-hole | 8.2 | 2 % | 6.7 | 3 % | 13 |
| **Total** | **$331.5** | | **$237.3** | | **$607** |

**Per board, per robot**

| Board | Size, stack | Fitted / types / charged Extended | Boards | Fees | Parts | Total at 5 | Total at 10 |
|---|---|---|---|---|---|---|---|
| Core | 130 × 116, 6L 2/1 | 261 / 97 / 52 | 26.6 | 31.2 | 57.2 | 119.7 | 84.1 |
| PDN2 | 100 × 64, 6L 2/1 | 111 / 63 / 29 | 20.2 | 17.4 | 34.5 | 75.8 | 52.2 |
| Logic | 110 × 112, 6L 2/1 | 267 / 55 / 26 | 26.0 | 15.6 | 47.5 | 95.2 | 71.5 |
| Breakout × 2 | 96 × 67, 4L 2/1 | 44 / 7 / 4 | 19.9 | 2.4 | 13.6 | 40.9 | 29.5 |

The fee is large, but it is not the largest element. At 5 sets the parts cost 2.3 times the fees and the bare boards 1.4 times. Even at 2 sets the bare boards cost more than the fees. The core's 6-layer 2 oz board costs about $133 for 5 pieces, close to its own $156 of fees, and its parts cost more than both.

Fees and bare boards are both **per design per order**, so both shrink with quantity. Most of each bare-board price is the fixed charge per design: the area term for the whole core order is about $17 of $133. Board size and layer count are therefore weak levers at this volume. The number of separate designs in an order, and the number of Extended types on each, are strong ones.

The largest part costs per robot:
- core: four main FETs $9.62, precharge FET $4.36, ADR02 $3.87, TPS2490 $3.80, chopper FET $3.66, TPS48111 $3.40;
- logic: 32 pogo pins $17.46 (330 in stock), four TCAN1042 $6.36;
- PDN2: LM5146 $7.09, two TPS259827 $6.31.

Each of these has a reason on file (D2, D34/D96 14S window, L1/L40 plug-in modules, D81, P8). The catalogue offers no much cheaper part with the same ratings.

## 2. Levers, ranked by dollars per robot

| # | Lever | Saves per robot at 5 / 10 sets | Cost in function or margin | Confidence |
|---|---|---|---|---|
| 1 | **Order quantity.** Going from 5 to 10 sets saves $94; from 2 to 5 saves $275 | 94 / — | More money committed before the bench tests (D5) | High |
| 2 | **Put the core, PDN2 and logic board on one 6-layer 2/1 panel, assembled as one Standard order (one parts list).** This is the D6 option, re-costed. It removes two fixed bare-board charges, about $196 per order (the 2-design cart in `quotes.md` showed $70 saved per merged design, so at least $140). The eight Extended types shared by the core and PDN2, and three shared by PDN2 and logic, are charged once. Standard costs more per order: $77 setup for three designs, $8 stencil, $16 fixtures, and $1.53 per type. Read conservatively, that $1.53 applies to all 173 types; if it applies only to Extended types, the saving rises to $60 / $28 | 36 / 17 (up to 60 / 28) | None. PDN2 stays a separate board after snapping out. Needs tab routing (V-cut does not suit mixed sizes) and edge-plug clearance at the tabs. The whole panel must stay 2 oz, which rules out lever 4 | Medium-low: the price structure is inferred. The owner should check it in the JLC cart; no quote was requested here |
| 3 | **Hand-fit through-hole parts with few joints on the core and PDN2.** The core types are C_PROT_BULK, C_PROT_DAMP, the PAC05, the two SK12D07 switches, the 47 µF polymers, J_LINK_PWR, the T508 clips and the KF950. KF950 leaves anyway with the M5-post change. The PDN2 types are its 220 µF and 330 µF capacitors, two XT30 and the XT30(2+2). That is 12 types and 54 joints per robot | 8.8 / 4.8 (about 4 / 2.4 if panelled) | Owner labour; joints on 2 oz plane-connected pads need a hot iron. Parts bought separately (LCSC shipping) | High on fees; labour is the owner's call |
| 4 | **1 oz outer copper on the logic board and PDN2** (only if not panelled). The owner's cart showed 2/1 → 1/1 oz saving $36–38 per design for 5 pieces | 14.5 / 8.5 | Re-run `post.py` copper rise and the floor-plate thermal cases (P38, P41, L69). The logic board carries 7.25 A in and up to 6 A per 5 V bank, and PDN2 12.5 A out. D6's 2 oz is marked provisional, not an owner choice | Medium-low |
| 5 | **Hand-fit the logic board's through-hole parts** (XT30, two fan headers, the 1 × 2 and 1 × 1 headers: 4 types, 17 joints) | 2.7 / 1.5 | Relaxes D64 (JLC fits the logic board's through-hole parts on the first sets) | High |
| 6 | **Remaining Basic swaps** from `PARTS-ALTERNATIVES.md`: 2N7002DW to two 2N7002 (core), the bicolour LED to separate red and green, TLV1117 to AMS1117 (logic) | 1.8 / 0.9 | Bench checks listed there (AMS1117 stability, LED visibility) | High |
| 7 | **Hand-fit the whole breakout** (4 types) | 5.2 / 3.0 | 128 heavy joints per robot; relaxes D48's "first sets by JLC" | High on dollars; poor value per joint |
| 8 | **Merge 0.1 % resistor values** (12 Extended types: core 4, PDN2 5, logic 3) | up to 7 / 3.6 if all merged; realistically 1–2 | Each value sets a verified threshold (L35, L73, P29, P42). Only shared ratios merge | Low |

**Functions duplicated across boards.** These produce little.

| Function | Core | PDN2 | Same fault? | Verdict |
|---|---|---|---|---|
| Over-voltage cutoff | Motor rail at 60.2–61.9 V: pack or regen over-voltage (D34) | 12 V output if the buck's high side fails (D81) | No: different rails and faults | Both needed |
| Hot-swap, precharge | Yes | No | — | Not duplicated |
| Battery undervoltage | 10S start test only | 24 V UVLO protects the pack from the computer load while the motors are off | No | Needed |
| Comparators, LM4040 | Local thresholds | Local thresholds | Sharing one would put 44 mV of ground offset (P38) across the cable | Keep; $1–2 in parts |
| TMP1075 | FET temperature | Buck temperature, first stage before the thermistor (D107) | Different places | Optional on PDN2: $1 per robot, relaxes D107 |
| Expander, TCA9517 | Arm, AUX_EN | Local fault and status bits; the 5-wire link has no spare pin | — | Keep. Running the link at 3.3 V would drop the TCA9517 ($1.3), but changes P13/P23 |

Repeating a function on two boards costs parts, not fees: fees are charged per board, and the parts are $0.4–3.40 each. What the split itself costs is the second fixed bare-board charge, plus a fee on each type that appears on both boards: about $27 per robot at 5 sets for PDN2. Lever 2 recovers most of it without merging the boards.

**Layers, copper and size against current.** The core needs 6 layers and 2 oz copper for 60 A continuous with rise of 20 K or less (D79). That rating is set by the load quadruped's 45–50 A plus the D3 margin, not by Tinfox's 15–20 A, and D43 keeps the boards common to all robots, so the reason holds. Shrinking the core 20 % would save under $1 per robot. Going from 6 to 4 layers saves about $8.50 per design per order ($1.70 per robot) and costs routing room. Neither is worth doing.

**Order quantity.** Fees and bare boards are fixed per order: $333 of fees and about $460 of bare boards per order, whether 5 or 10 sets.

**Core with microcontroller (`pdn_mcu`).** It has 58 charged Extended types against the core's 52: about $18 more per order, or $3.60 per robot at 5 sets. Its parts cost about the same.

## 3. Recommended package

**A. Keeps every requirement: levers 2, 3 and 6.**

| | 5 sets | 10 sets |
|---|---|---|
| Before | $331.5 | $237.3 |
| After | about $290 (as low as $266 if Standard charges $1.53 only for Extended types) | about $218 (as low as $206) |

If the cart check rejects the panel, use levers 3, 4 and 6 instead, provided the thermal re-check passes: about $307 at 5 sets and $223 at 10.

**B. Needs the owner to relax a requirement** (on top of A):

| Change | Requirement and its reason | Saves per robot at 5 / 10 |
|---|---|---|
| Order 10 sets instead of 5 | D5: build 2 sets (4 if confident), so money waits on bench evidence | 94 |
| Hand-fit logic through-hole | D64: no hand soldering on the logic board on the first sets | about 1.5 / 0.8 (panelled) |
| Drop PDN2's TMP1075 | D107: a readable first thermal stage before the hardware trip | about 0.6 / 0.3 |
| Hand-fit the breakouts | D48: first sets assembled by JLC | 5.2 / 3.0, for 128 joints |

Not recommended, though they are larger:
- Dropping 14S (D96; the owner wants it "for certain"), which drives the 100 V parts, the ADR02 window and the ±70 V CAN transceivers.
- A Tinfox-only lighter core (D43).
- Soldered limb modules instead of pogo pins (L1). The owner could not hand-fit those SMD modules.

**Bottom line.** Design changes that keep every requirement take about 12 % off the boards at 5 sets. The single largest design lever is ordering the three 6-layer boards as one panel. The largest lever of all is quantity: the per-order fixed charges, about $800, are the expense, and at 2 sets they make up about two-thirds of the cost.
