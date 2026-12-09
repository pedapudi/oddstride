# Parts alternatives and Basic-catalogue consolidation

This covers four boards: pdn, pdn2, logic and pdn/breakout6. The USB PD board is excluded. The JLC catalogue was read on 2026-12-07.

`PARTS-ALTERNATIVES.csv` has one row for each fitted LCSC number. Each row gives:
- the part's function and the requirement behind it;
- any Basic or Preferred replacement;
- up to two alternatives, with the checks each one needs and whether each is a drop-in.

Counts reflect the last read; the boards were being edited.

## Choosing an alternate for an order

JLC loads parts by LCSC number, and an Extended part's stock can vanish within days. This file is the record of each part's alternates; an order picks among them in a selection file, so a swap needs no design edit.

Each alternate's `altN_drop_in` column says how it may be used:
- `yes`: same land and function; it needs no re-analysis.
- `no`: it fits the same land, but the check in `altN_check` must be done first.
- `unfit`: it needs a footprint or circuit change, or it fails a requirement. It is a design change in `parts.csv`, never an order-time swap.

An alternate equal to the fitted part is not an alternate; the tools ignore it. Rows whose LCSC number no longer fits on their board are kept for reference and never match.

A selection file is a CSV with the header `board,lcsc,alternate,check_done`. `board` is the board folder name (`pdn`, `pdn2`, `logic` or `breakout6`), `lcsc` the fitted part's number, and `alternate` one of its recorded alternates. `check_done` stays empty for a drop-in. For a `no` alternate it records the check and its evidence, for example `gate charge rerun in the LM5146 loss model, 2026-12-10`.

`fab.py` applies the selection to the JLC BOM:

    python electronics/tools/fab.py electronics/pdn2 --alternates order-2026-12.csv

The BOM line keeps its comment, designators and footprint, and takes the alternate's LCSC and MPN. The export lists each swap on the console and in `manifest.json` under `alternates`. It refuses an alternate that is not recorded for that part on that board, an `unfit` alternate, a `no` alternate without `check_done`, and a selected part that is not fitted. Without `--alternates` the BOM is unchanged.

`stock_sweep.py` lists each part under the stock threshold with its alternates' live stock, class and drop-in status, then the fitted parts that have no recorded alternate. `--write FILE` saves a selection with the best-stocked drop-in for each thin part, where that drop-in has more stock than the fitted part:

    python electronics/tools/stock_sweep.py 1000 --write order-2026-12.csv

Review the suggested file before passing it to `fab.py`.

On 2026-12-07, five fitted part numbers have no recorded alternate: pdn Q_CHOP (no other 150 V TOLL part at JLC), breakout6's XT30 2+2 (Amass is the only listing), and three Basic 0402 resistors on logic (R_BUCK5_EN_T, R_BUCK5_EN_B, R_BUCK5_B1_FB_RT). A further 27, counted per board, have only `unfit` alternates; on pdn these include the 0.1 % dividers, the TPS48111, Q_PCH and the current shunt.

## Counts

Counts are distinct LCSC numbers that JLC fits (`populate` 1), from each board's `parts.csv` on 2026-12-07. "Extended" includes Preferred parts, which are Extended in the catalogue but carry no fee. The charged count, in brackets, is what JLC bills at $3 per type per order.

| Board | Before the 2026-12-07 fee pass | Now |
|---|---|---|
| pdn | 55 (52) | 47 (44) |
| pdn2 | 29 (29) | 24 (24) |
| logic | 28 (27) | 23 (22) |
| breakout6 | 4 (4) | 4 (4) |
| All four, distinct | 101 (97) | 88 (84) |

The fee pass removed types in two ways:
- **Hand fitting.** The owner solders through-hole parts with few joints, so JLC never loads their types. Each board lists them in its `HAND-FIT.md`, and their rows below are marked "User fitted, no JLC fee (HAND-FIT.md)".
  - pdn: eight types, 34 joints.
  - pdn2: four types, 20 joints.
  - logic: four types, 17 joints.
- **Merges into a type the board already uses, or into a Basic part.** On pdn, `R_CHOP_HYS` 10M Basic was tried and reverted; see its row.
  - pdn2: the stop divider moves to 6.9k on the 28k type.
  - logic: the supervisor CAN transceiver moves to TCAN1042HGV.

Rows whose part no longer fits on any board are marked SUPERSEDED and have empty `refs`; they are kept for their alternatives.

Three hand-fitted types on pdn and pdn2 are still loaded by JLC on breakout6: the 220 µF polymer, the XT30 2+2 and the fuse clip.

Six changes were adopted while the first version of this file was being written:
- BAW56 to 1N4148WS
- LBSS84 to MMBT5401
- TS5A3167 removed
- film capacitor to Basic X5R
- TPS56C215 to RT6243B
- R_STOP_GND to C705720, since superseded by the 28k type

## Replacements

The pdn and pdn2 changes passed `verify.py` on a scratch copy. The logic verify could not run because that board was mid-edit, so the logic changes are hand-calculated.

**Drop-in, or a value or footprint change only**
- pdn:
  - R_VZ becomes two Basic 10k 1206 resistors in series.
  - R_CW_T stays Preferred (680k since rev B's 555-form window, 2026-12-09): with R_CW_DIS it sets both the re-arm wait and the first-start window, and 1M misses the first-start window (G7).
  - MMBTA42 becomes MMBT5551.
  - BAT46WS becomes BAT46W, which is Preferred. It needs a new footprint and an updated verify flag.
- pdn2:
  - BAV21W becomes SM4007PL.
  - C_BUCK_VCC becomes a Basic 1206 capacitor.
- logic:
  - The bank 1 feedback resistor changes from 46.4k to 47k, giving 5.074–5.223 V. First confirm why bank 1 was set to 5.090 V ("USB margin").
  - The SN74LVC1G17 becomes an SN74LV1T34.
  - The TJA1051 becomes a TCAN1042HGV. That removes a part type but lowers the stock behind the part, from 141,691 to 2,911.

**Circuit change needed**
- Each 2N7002DW becomes two 2N7002.
- The TLV1117 becomes an AMS1117. Check the output capacitor's value and ESR.
- The bicolour LED becomes separate Basic red and green LEDs.

**Not counted in the table**
- TLV1702 to LM2903B, with divided inputs.
- The ARGB 1×2 header as two 1×1 headers.
- One shared 330 µF capacitor type.

## Consolidation already in place

Already one part number across the boards: LM2903B, TMP1075, TCA9534, TPS48111, the 220 µF polymer, XT30(2+2), the GH connectors and the fuse clips. LM2903B stays because the brake needs its 4 mV offset, and the Basic LM393 is rated only to 0–70 °C.

## No Basic route

- **0.1 % dividers.** The Basic catalogue has no 0.1 % resistors, and the 1 % trials fail:
  - midpoint reading: 12.07 V
  - over-voltage cutoff: 58.66–63.45 V
  - chopper threshold
  - pdn2 valley limit: 28.9 A against 28.36 A
- **CJ431 reference.** It fails at 1.2 %.
- **Core precise guards (P62, 2026-12-09).** The core's voltage guards need a ±0.15 % reference (REF3425, C187836) and
  0.1 % thin film with a small life shift (Vishay TNPW0603 e3, 0.38 % on the stability basis; Yageo RT0603's 0.5 %
  life term breaks the 10S window). To keep the fee count low every leg is built from three TNPW values: 10k (C844890),
  13.7k (C2075559, 4,513 in stock, the thinnest) and 100k (C844888). The upper-pack op amp is an LM358B (C1850238):
  no Basic op amp takes a 34 V supply over −40..85 °C. Net +2 Extended types on the core.
- **Parts the Basic catalogue does not carry:**
  - polymer and electrolytic capacitors
  - MLCCs above 100 nF at 100 V
  - power MOSFETs and inductors
  - resistors above 0.25 W
  - zeners
  - connectors, where pin count also keys the cables (D104)
  - controller ICs
- **Parts fixed by verify flags:** C_HS_TMR, C_CB, C_BUCK_FF and R_CHOP_G.

## Supply risks

Low-stock parts; the CSV lists alternatives for each:

| Part | Stock |
|---|---|
| PAC05 | 98 |
| brake choke | 320 |
| pogo pins | 330 |
| LM5146 | 514 |
| IPB017 | 842 |
| SRP1265A | 1,042 |
| MBRB30150CT | 1,114 |
| TLV1702 | 1,132 |
| MTP2915 | 1,187 |

Each Basic part lists a same-value second source; all are Extended.

## Bench checks

- AMS1117 stability
- visibility of the paired LEDs
- SN74LV1T34 edges, since it drives 8 mA where the current buffer drives 32 mA
- the re-arm wait
- bank 1 output voltage
- gate-bias shutdown with SM4007PL
