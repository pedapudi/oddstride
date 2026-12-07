# Circuit board cost audit (2026-12-07, priced for 1 to 5 sets)

Scope: the motor core (`pdn`), PDN2, the logic board and the motor breakout (`pdn/breakout6`, two per robot). Prices are for orders of 1, 2 and 5 robot sets; Tinfox will not be built in larger numbers, and the cost of one or two boards of a design is what matters. Parts lists are those after the hand-fit change (D110), read on 2026-12-07 with a fresh catalogue snapshot. The model script and snapshot are in the session scratchpad (`costaudit2/model2.py`, `cat.json`); it is not kept in the repository.

**Superseded in part by JLC's own quotes (`JLC-PRICES.md`, 2026-12-07).** Uploaded files gave real prices for an order of 1 or 2 sets: core $393.49, PDN2 $203.54 and logic $253.57 (bare boards and assembly, before hand-fit parts and shipping). Three assumptions below were wrong:
- Economic assembly is not available at 2 oz outer copper or with OSP on 6 layers, so every board at today's 2/1 oz stack is assembled as Standard, at about $24 more per design than the Economic setup used here.
- The bare-board figures were fitted estimates; the quoted matrix replaces them.
- Lever 1, the three-board panel, is dropped. A 2/1 oz OSP panel costs $162. The three boards ordered separately on their own stacks cost $171: the core at 2/1 oz, PDN2 and logic at 1/0.5 oz, all OSP. The panel would also force Standard assembly on all three.

Lever 2 now reads: 1/0.5 oz ENIG on PDN2 and logic, which keeps them on Economic, saves about $154 per order, pending the copper current check. Adding OSP on the core takes the total to about $172.

## How the numbers were made

| Element | Source | Confidence |
|---|---|---|
| Parts | Live JLC catalogue price for every fitted LCSC number, at the order quantity, with JLC's minimum purchase and attrition | High (prices move daily) |
| Extended fee | $3 per charged Extended type, per board, per order; the four Preferred types are free (flag read from the catalogue) | High |
| Minimum quantities | JLC fabricates at least 5 of a design and assembles at least 2, so an order for 1 robot still pays for 2 assembled boards of each design | High |
| Assembly setup | JLC Economic: $8.18 setup + $1.53 stencil + $0.45 placement check per board design per order. Economic allows 6 layers, 1.6 mm and one-sided parts (every board here is one-sided) | High for the fee schedule; 2 oz under Economic not confirmed |
| SMT / through-hole | $0.0016 per SMT joint; $3.58 per order + $0.0164 per hand-soldered joint (JLC price page) | High |
| Bare boards | **Estimated, not quoted.** Fitted to the owner's 2026-12-02 cart prices in `quotes.md` (6-layer, 2/1 oz, ENIG): about $94 fixed per design for boards near 100 mm, $116 for larger ones, plus $226 per m² ordered. The panel series (5 to 30 pieces) fits that line closely; the fixed charge for other sizes is inferred | ±20 % |

Hand-fitted parts with an LCSC number are included, priced as an LCSC purchase at the order quantity. Not included: shipping (about $25 per JLC order, plus the LCSC order), US import duty, the ATO fuses, M5 posts and other bought hardware, cables.

The boards are all 6-layer (4-layer for the breakout), 2 oz outer and 1 oz inner copper, ENIG, through vias only (0.3 mm smallest drill), and one-sided assembly.

## 1. Cost model

**Per order and per robot (each robot: one core, one PDN2, one logic board, two breakouts)**

| Element | 1 set | 2 sets | 5 sets |
|---|---|---|---|
| Bare boards | $456 (40 %) | $456 (40 %) | $464 (29 %) |
| Assembly setup and stencil | 41 (4 %) | 41 (4 %) | 41 (3 %) |
| Extended fees (93 charged types) | 279 (25 %) | 279 (24 %) | 279 (18 %) |
| Parts fitted by JLC | 316 (28 %) | 330 (29 %) | 718 (45 %) |
| SMT and through-hole joints | 20 (2 %) | 22 (2 %) | 42 (3 %) |
| Hand-fit parts | 15 (1 %) | 23 (2 %) | 51 (3 %) |
| **Order total** | **$1,128** | **$1,151** | **$1,593** |
| **Per robot** | **$1,128** | **$575** | **$319** |

An order for one robot costs $23 less than an order for two, because the minimum quantities already pay for the second set's bare boards and assembly, and the fixed charges are the same. Ordering a single set is never worth it.

**Per board**

| Board | Size, stack | Charged Extended types | Order of 1 set | Each, 2 sets | Each, 5 sets |
|---|---|---|---|---|---|
| Core | 130 × 116, 6L 2/1 | 44 | $409 | $205 | $114 |
| PDN2 | 100 × 64, 6L 2/1 | 24 | $261 | $132 | $72 |
| Logic | 110 × 112, 6L 2/1 | 21 | $323 | $162 | $92 |
| Breakout (two per robot) | 96 × 67, 4L 2/1 | 4 | $136 for two | $38 | $20 |

At 1 or 2 sets about 70 % of each order is fixed per design: the bare-board charge (about $94–116 per design), the Extended fees and the setup. A board's own parts are a minority of its cost. So the strong levers at this volume are the number of separate designs in an order and the number of charged Extended types on each; the parts list matters less.

The largest part costs per board, at 2 sets:
- core: four main FETs $10.94 together, precharge FET $4.36, ADR02 $3.87, TPS2490 $3.80, chopper FET $3.66, TPS48111 $3.40;
- logic: 32 pogo pins $20.08, five TCAN1042 $7.95;
- PDN2: LM5146 $7.09, two TPS259827 $7.40 together.

Each of these has a reason on file (D2, D34/D96 14S window, L1/L40 plug-in modules, D81, P8). The catalogue offers no much cheaper part with the same ratings.

## 2. Levers, ranked by dollars per order at 2 sets

| # | Lever | Saves per order (2 sets) | Cost in function or margin | Confidence |
|---|---|---|---|---|
| 1 | **Put the core, PDN2 and logic board on one 6-layer 2/1 panel, assembled as one Standard order.** It removes two fixed bare-board charges and charges each shared Extended type once. Standard costs more per order: about $77 setup for three designs, $8 stencil, $16 fixtures and $1.53 per type. Read conservatively, that $1.53 applies to all 157 types | $151 (up to $269 if the $1.53 applies only to the 80 Extended types); $76–134 per robot | None in function. Needs tab routing and edge-plug clearance at the tabs. The whole panel stays 2 oz, which rules out lever 2 | Medium-low: the price structure is inferred. The owner should check it in the JLC cart; no quote was requested |
| 2 | **1 oz outer copper on the logic board and PDN2** (only if not panelled). The owner's cart showed 2/1 → 1/1 oz saving $36–38 per design for 5 pieces | about $74 | Re-run `post.py` copper rise and the floor-plate thermal cases (P38, P41, L69). The logic board carries 7.25 A in and up to 6 A per 5 V bank, and PDN2 12.5 A out. D6's 2 oz is marked provisional, not an owner choice | Medium-low |
| 3 | **Breakout on the same panel** (needs a 6-layer stack for the breakout, or the panel at 4 layers) | roughly $85 (its fixed charge and setup, less the added area) | The breakout carries the motor current on 4 layers today; a stack change needs its copper re-checked | Low: not modelled in detail |
| 4 | **Remaining Basic swaps** from `PARTS-ALTERNATIVES.md` | $3 per type removed, a few types | Bench checks listed there | High |
| 5 | **Merge 0.1 % resistor values** | $3 per merged value; realistically 1–2 values | Each value sets a verified threshold (L35, L73, P29, P42). Only shared ratios merge | Low |

Already done: the through-hole hand-fit (D110) took 112 charged types to 93, about $57 per order.

**Functions duplicated across boards.** These produce little.

| Function | Core | PDN2 | Same fault? | Verdict |
|---|---|---|---|---|
| Over-voltage cutoff | Motor rail at 60.2–61.9 V: pack or regen over-voltage (D34) | 12 V output if the buck's high side fails (D81) | No: different rails and faults | Both needed |
| Hot-swap, precharge | Yes | No | — | Not duplicated |
| Battery undervoltage | 10S start test only | 24 V UVLO protects the pack from the computer load while the motors are off | No | Needed |
| Comparators, LM4040 | Local thresholds | Local thresholds | Sharing one would put 44 mV of ground offset (P38) across the cable | Keep; $1–2 in parts |
| TMP1075 | FET temperature | Buck temperature, first stage before the thermistor (D107) | Different places | Optional on PDN2: $1 per robot, relaxes D107 |
| Expander, TCA9517 | Arm, AUX_EN | Local fault and status bits; the 5-wire link has no spare pin | — | Keep. Running the link at 3.3 V would drop the TCA9517 ($1.3), but changes P13/P23 |

Repeating a function on two boards costs parts, not fees: fees are charged per board, and the parts are $0.4–3.40 each. What the split itself costs is the second fixed bare-board charge, plus a fee on each type that appears on both boards: about $100 per order for PDN2. Lever 1 recovers most of it without merging the boards.


**Layers, copper and size against current.** The core needs 6 layers and 2 oz copper for 60 A continuous with rise of 20 K or less (D79). That rating is set by the load quadruped's 45–50 A plus the D3 margin, not by Tinfox's 15–20 A, and D43 keeps the boards common to all robots, so the reason holds. Board area is a weak lever at these quantities: the area term of the whole core order is about $17 of $133. The owner's cart put 6 → 4 layers at about $8.50 per design per order.

## 3. Recommended package

**Keeps every requirement:** order 2 sets (never 1), and order the core, PDN2 and logic board as one panel if the cart confirms the Standard pricing (lever 1). That takes an order for 2 sets from about $1,151 to $880–1,000 ($440–500 per robot). If the cart rejects the panel, use lever 2 after the thermal re-check: about $1,077 ($538 per robot).

**Needs the owner to relax a requirement:**
- Dropping 14S (D96; the owner wants it "for certain"), which drives the 100 V parts, the ADR02 window and the ±70 V CAN transceivers.
- A Tinfox-only lighter core (D43).
- Soldered limb modules instead of pogo pins (L1). The owner could not hand-fit those SMD modules.
- Hand-fitting the breakouts (D48): 128 heavy joints per robot for $12 of fees per order.
