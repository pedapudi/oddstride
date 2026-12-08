# Motor core main switch: overload rating error and the options (2026-12-07)

**Owner's choice, 2026-12-08: "go with D" (P51).** The board now has three HYG015N10NS1TA per stage. With 3 + 3 the busiest transistor reaches 149.9 °C after the longest 6.18 s wait at the highest 242 A short trip, and does not reach 175 °C within 7 s at any current from 142 to 242 A (`tools/out/pdn/overload-transient/design.json`, same model and settings as below). `verify.py` C5, F6 passes on that figure. The tables below are the 2 + 2 analysis that led to the choice.

## The error

The TPS48111 lets any current between its overload level and its fast short trip flow until its overload timer ends:

| Setting | Range (verify.py) | Set by |
|---|---|---|
| Overload level (IWRN) | 112–142 A | R_HS_IWRN 47k, R_HS_SET 100 Ω, R_SHUNT 0.2 mΩ |
| Overload wait | 1.55–6.18 s | 4 × 47 µF X7R on TMR, 39k across them |
| Fast short trip (ISCP), acts in 1.2 µs | 177–242 A | R_HS_ISCP 2.2k |

The old check (C5, F6 in `verify.py`) divided the battery current among three transistors per stage. The board has two (D79 went from 3+3 to 2+2). It also assumed a lumped 2.1 J/K heat mass, which was a guess. `sim.py`'s main-switch model was likewise three devices in parallel. Both now model two.

## What limits the junction

These are the HYG015N10NS1TA datasheet figures:

- **Transient thermal impedance (figure 4).** The curve is 0.35 K/W × a normalised factor, measured with the case held still. It reaches 0.9 × RthJC by 0.1 s. On the 1–7 s scale of the timer, the package therefore stores nothing useful, and the junction sits 0.35 K/W × P above the drain tab.
- **SOA chart (figure 9).** It is drawn for a 25 °C case. On the RDS(on) line it is the same RthJC limit. It says nothing about a case that heats.
- **What stores the heat.** The tab copper, the board under it and the heatsink. So the junction is limited by the board's own heat storage and path, with the 175 °C maximum junction temperature as the physical bound.

**The model: `layout/pdn/overload_transient.py`.**

- **Network.** It is the same two-half sheet network as `toll_tab_thermal.py` and `pisi_brake_thermal.py`: six copper layers, FR4 and barrels, a 0.5 mm 6 W/mK pad to the 61 × 58 mm heatsink, and the heatsink at 1.8 K/W to air.
- **Heat storage added.** FR4 2.0 MJ/m³K and copper 3.45 MJ/m³K for each 0.25 mm cell, which totals 51.5 J/K of board. The heatsink base is 34 J/K (no fins). The package copper is 0.2 J/K, an estimate for a TOLL drain lead frame of about 10 × 10 × 0.5 mm.
- **Heat input.** Each transistor dissipates I² × 1.5 mΩ (the maximum at 25 °C) × the datasheet figure 7 temperature factor: 1.0 at 25 °C, 1.6 at 125 °C and 2.0 at 175 °C.
- **Current share.** Each parallel pair shares by its hot RDS(on), with the project's 1.3× static mismatch on the busier one.
- **Start.** Steady 60 A (D79) in 40 °C air: heatsink 65.6 °C, junctions 77–78 °C.
- **Integration.** Implicit Euler in 10 ms steps.

**Corrected busiest-junction temperatures** (`tools/out/pdn/overload-transient/design.json`):

| Battery current | Tj at 1.55 s (shortest wait) | Tj at 6.18 s (longest wait) | Reaches 175 °C at |
|---|---|---|---|
| 142 A (highest overload level) | 110.5 °C | 124.0 °C | not within 7 s |
| 160 A | 123.4 °C | 144.5 °C | not within 7 s |
| 177 A (lowest short trip) | 138.0 °C | 168.9 °C | not within 7 s |
| 190 A | 150.9 °C | 193.0 °C | 3.51 s |
| 200 A | 162.0 °C | 215.5 °C | 2.26 s |
| 220 A | 187.8 °C | 271.2 °C | 1.25 s |
| 242 A (highest short trip) | 224.1 °C | 337.9 °C | 0.80 s |

**Bounds.**

| Model case | Time to 175 °C at 242 A | At 200 A | At 177 A |
|---|---|---|---|
| Fixed 1.3× share, no package copper (pessimistic: RDS(on)'s rise moves current to the cooler transistor) | 0.27 s | 0.73 s | 2.3 s |
| Design case, as above | 0.80 s | 2.26 s | not within 7 s |
| 0.5 J/K package copper | 1.39 s | 3.61 s | not within 7 s |

The JSON for each 2 + 2 case is in `superseded-2plus2/` beside `design.json`.

**In short:**

- The transistors carry up to about 177 A for the full 6.18 s wait.
- From about 185 A up to the highest 242 A short trip, they pass 175 °C before the timer ends.
- The board's thin margin lies between the timer's tolerance (4:1) and the short trip's tolerance (1.37:1).

**One constraint on any fix.** `sim.py` shows the precharge hand-off at switch-on reaching about 153 A for under 5 µs. The lowest fast short trip must stay above it.

## Options, cheapest first

| | Change | Parts and cost per order (2 boards) | What it does to the motors | Result in the design model |
|---|---|---|---|---|
| **A** | Shorter overload wait: one 22 µF on TMR and 100k across it, in place of 4 × 47 µF and 39k. | Saves money: −3 parts per board and one Extended type (C2932479, $3.01). Use a Basic X7R if one exists. Otherwise use the board's 22 µF X5R 1206 (C12891) at a site under 75 °C. | Above the 112–142 A overload level, the motors are cut after 0.16–0.58 s instead of 1.55–6.18 s. 100 A for 10 s (D79) is below the level and unchanged. Single-motor peaks are unchanged. Only simultaneous peaks summing over 112 A are affected; the maker's own power board cuts at 80 A after 30 ms. | Longest wait 0.58 s against 0.80 s to 175 °C at 242 A (1.38×). It fails the fixed-share bound (0.27 s). With 10 µF and 100k (0.07–0.26 s), it passes that bound too. |
| **B** | Lower fast short trip only. | One resistor value. | Not workable alone. A maximum near 177 A (where the 6.18 s wait passes) puts the minimum near 130 A. That is under the 153 A switch-on step and under the 142 A overload level, so some boards would trip on every arm. | — |
| **A+B** | ISCP 170–232 A with a wait of at most about 0.9 s. | One resistor value plus option A's capacitor. | As A, slightly longer wait. | Small gain over A; it needs the switch-on step checked at 170 A. |
| **C** | A current-dependent trip. It uses the TPS48111 IMON output (now grounded): RIMON, an RC of about 0.5 s, and a comparator against REF25 at about 165 A, pulling FAULT_N. FAULT_N clears DONE, which turns the main switch off through INP. Trip time τ·ln(I/(I − 165 A)): 0.6 s at 242 A, 0.95 s at 200 A, 1.6 s at 177 A, never below 165 A. | About 6 Basic parts and one more LM2903B (existing type, no fee; no spare channel on the board). Layout near U_HOTSWAP. | Bursts of 112–165 A keep the 1.55–6.18 s wait; above that the cut comes sooner as the current rises. | Passes at every current with the existing timer. It rests on the IMON accuracy (±2 % at 30 mV) and the RC tolerance. A current fed into TMR instead is not specified by TI, so not that. |
| **D** | A third transistor per stage (the pre-D79 3+3). | 2 × HYG015N10NS1TA ($2.73 each, existing type) and 2 gate resistors per board: about $11 per order. Main FET block re-laid under the heatsink; the 1 oz copper study would rerun. | None. | 242 A in three is 160 A in two: 144.5 °C at 6.18 s, 30 K under 175 °C. |
| **E** | Remote temperature sense on the TPS48111 DIODE pin (now grounded): one MMBT3904 on ground copper beside the busiest tab. The chip latches off at 140–160 °C sensed. | 1 Basic part. | None in normal use. | It does not fix the error alone: in the fast cases the junction runs 20–30 K ahead of the tab, and the sensor sits further away. It catches slow overloads and a missing heatsink, and gives a latching hardware trip (D10). It complements A or C. |

**Recommendation.**

- **A**, with E added if the owner wants a latching hardware temperature trip. A removes an Extended type, adds nothing, and passes the design model with 1.38× time margin. What it gives up is seconds-long simultaneous peaks above 112 A, which D79 does not ask for.
- If those peaks matter, **C** keeps them up to about 165 A for a few Basic parts.
- **D** is the most robust and costs about $11 per order, plus a layout round.

**Open in every option.** This is the bench test: an overload at the trip with a thermocouple on the busiest tab, and a fast re-arm after a trip (TI does not specify the TMR discharge).
