# Parts alternatives and Basic-catalogue consolidation

This covers four boards: pdn, pdn2, logic and pdn/breakout6. The USB PD board is excluded. The JLC catalogue was read on 2026-12-07.

`PARTS-ALTERNATIVES.csv` has one row for each fitted LCSC number. Each row gives:
- the part's function and the requirement behind it;
- any Basic or Preferred replacement;
- up to two alternatives, with the checks each one needs.

Counts reflect the last read; the boards were being edited.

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
  - R_CW_T becomes Basic 1M, which makes the re-arm wait about 33 % longer.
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
