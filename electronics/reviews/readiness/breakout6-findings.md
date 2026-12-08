# breakout6 (six-outlet motor power breakout, fitted twice per robot): readiness findings

Board: `tools/out/breakout6/breakout6.kicad_pcb` at main 96f7057. Sources: `pdn/breakout6/`. Layout: `layout/breakout6/` (built by `build_copper.py`). Parts and pads: `reviews/readiness/data/breakout6-*.csv`.
Checker output: `PIN-AUDIT-breakout6.csv` (22 PASS, 42 REVIEW, 0 FAIL). Net table: `nets-breakout6.csv`.
Evidence used:
- Amass XT30PW(2+2)-M spec (LCSC C19268030) p.3.
- RobStride RS02 manual p.5 (motor port face).
- XFCN T508 fuse clip drawing (LCSC C41355742).
- `DECISIONS.md` D74, D76, D77, D97.

## Which breakout is current
**breakout6 is current.** D77 replaced the single 163 × 69 mm breakout (`pdn/breakout`) with two copies of the six-outlet breakout6. The old board stays only as a reference. D97 sets the breakout6 stackup: 4 layers, 2 oz outer, 1 oz inner. Do not order `pdn/breakout`.

## Does `tools/out/breakout6` match the `pdn/breakout6` sources?
**Yes, electrically.** The board can be ordered from the committed `.kicad_pcb`.
- **Netlist inputs.** `parts.csv`, `netlist.csv`, `subsystems.csv`, `netclasses.csv` and all five `lib.pretty` footprints hash identically to the input hashes in `tools/out/breakout6/manifest.json`. The `lib.pretty` copies under `tools/out` are byte-identical to the sources.
- **Board against netlist.** Every PCB pad net equals the netlist net. The only exceptions are the 12 deliberately unconnected XT30(2+2) signal pads (pins 3 and 4, D74). `layout/breakout6/NOTES.md` records DRC with schematic parity at 0/0/0 on 2026-12-06.
- **What is stale.**
  - `placement_notes.md` differs from its manifest hash in prose only. That covers the link-wire-size note after the D77 split and the 25 mm hole guide made soft.
  - The `pcb-layout` block in that file still says `size_mm [91.0, 69]`. The board is 95.95 × 67 mm (outline y 1–68), set by `layout/breakout6/build_copper.py` in b8a4dda. The manifest predates that commit and records no output hash.
  - Running `tools/gen.py` alone would therefore not reproduce the board. Make the fab files from the committed `breakout6.kicad_pcb`, or from `build_copper.py` as NOTES.md describes, not from a fresh `gen.py` run.
  - This is provenance only, not a board defect.

## Must fix before ordering
None found.

## Should fix (cheap, before ordering)

### 1. The link posts have no polarity marking on the silk
- **What is wrong.** P_IN_PLUS (VBUS_MOTOR, at 12.6, 57.5), P_IN_MINUS (PWR_GND, 12.6, 34.5) and P_IN_MINUS_2 (PWR_GND, 12.6, 11.5) are three identical 14 mm pads in a line. Each carries an M5 standoff and a cable lug. The `LINK_M5_STANDOFF` footprint draws only a silk circle; its reference text is hidden. No board text near the posts says +, -, VBUS or GND. The silk scan of `breakout6.kicad_pcb` finds only the outlet legends, the fuse-rating marks and the XT30 "+" marks.
- **Consequence.** The link cable is owner-made: one + wire and two ground wires, D54/D62. Bolting the + lug to a MINUS post puts up to -58.8 V across six motor ports, the polymer capacitors and the LED/diode strings. Lost hardware, not a respin.
- **Sureness:** high that the marking is absent. The consequence follows directly.
- **Cheapest fix.** Add silk text "+ VBUS" beside P_IN_PLUS and "- GND" beside P_IN_MINUS and P_IN_MINUS_2. Put it outside the 7.5 mm keep-free ring, on both sides if it fits. The coordinator should check that the core's P_OUT posts get the same marking.

### 2. Confirm the XT30(2+2) signal-hole numbering on the first part (low)
The footprint description says which signal hole is contact 3 or 4 "is NOT verified". On breakout6, pins 3 and 4 are both unconnected (D74), so this cannot cause a fault here. No change is needed for this board.

## Outlet pin map (board side, for the cross-board check)
**J_LIMB_XT30_2P2_1..6**, XT30PW(2+2)-M, right angle:

| Pad | Net | Notes |
|---|---|---|
| 1 | VBUS_X30_k (+, VBAT+) | Square end |
| 2 | PWR_GND (-) | Chamfered end, next to the signal pins |
| 3, 4 | NC | No copper but their own pads (D74, no CAN). The silk "POWER PINS ONLY, NO STOCK 4-WIRE LEADS" is on both edges |

- Outlets 1–3 sit on the south edge at y = 12.23, rotated 180°, facing -y. Outlets 4–6 sit on the north edge at y = 56.77, facing +y.
- The housings stand 0.5 mm proud of each edge (adcf6d4). Courtyards reach y = -0.04 and 69.05; the outline is y 1–68.

**Link posts:** P_IN_PLUS = VBUS_MOTOR, then P_IN_MINUS and P_IN_MINUS_2 = PWR_GND. They are on one line, 23.0 mm apart, in the same order and on the same vector as the core's P_OUT_PLUS, P_OUT_MINUS and P_OUT_MINUS_2 (placement notes, D49/D62).

No I2C or other logic signals on this board.

## Checked, fine
- **XT30(2+2) polarity.**
  - On outlet 1, pad 1 (+) is at board x 36.5 and pad 2 (-) at x 31.5, beside the signal pads at x 27.65. This matches the RS02 port face (manual p.5): VBAT+ at the square end, GND at the chamfered end next to CAN_L/CAN_H.
  - A stock motor lead mates pin for pin. Hole sizes and positions match the Amass installation drawing: 2 × Ø1.9 at 5.00 pitch; signals 3.85 mm from pad 2, at 1.23 and 3.23 mm.
- **Fuse clips (T508).**
  - Each clip footprint has two Ø1.7 holes 3.4 mm apart. The `_1` and `_2` clips of a fuse are 13.5 mm apart (for example XF_X30_1_1 at x 25.33 and XF_X30_1_2 at x 38.83), matching the XFCN drawing: 13.5 standard blade, 3.4 mm legs.
  - The L and R variants put the closed back outward (silk bar on the outer side).
  - Nets: `_1` clip both pads on VBUS_MOTOR; `_2` clip both pads on VBUS_X30_k.
  - The clip's 30 A rating is above the XT30 outlet's 15 A continuous (30 A for 1 min), so the 40 A fuse rating never sets the clip current.
- **Blown-fuse indicator (D76), per outlet.** Polarity is correct on all six cells; the netlist is the same in each.
  - R_FUSE_X30_k (100 kΩ 1206, 200 V) runs from VBUS_MOTOR to FLED_X30_k.
  - LED_FUSE_X30_k (NCD0805R1): anode (pad 2) on FLED, cathode (pad 1) on VBUS_X30_k.
  - D_FUSE_X30_k (1N4148W SOD-123): cathode (pad 1) on FLED, anode on VBUS_X30_k. It is antiparallel to the LED.
  - Fuse intact: the LED has 0 V across it and is dark.
  - Fuse open with a motor plugged in: about 0.57 mA at 58.8 V flows through the LED into the motor's input, so the LED is lit.
  - When the outlet is above FLED (at plug-in or fuse replacement), the 1N4148W clamps the LED reverse voltage to about 0.7 V, under its 5 V rating.
  - The resistor sees at most 96.8 V fault against 200 V; 35 mW against 250 mW.
- **Polarized capacitors.** C_BRK_BULK (220 µF), C_BRK_BULK_2 (22 µF) and C_OUT_1..6 (22 µF) all have pad 1 (square, +) on VBUS_MOTOR or VBUS_X30_k and pad 2 on PWR_GND. That is the KiCad CP_Radial convention. All are 100 V parts.
- **Silk.**
  - The fuse ratings are printed per cell ("20" for RS02, "40" for RS03/RS04/RS06) and in the legend "58 V ONLY".
  - Every outlet has "LIT = FUSE OPEN" and a "+" at pad 1.
- **checker REVIEW rows** (all false alarms or hand-checked):
  - XT30 name spellings (VBAT+ vs +, GND vs -, NC vs S1/S2).
  - The 1N4148W rows are UNSURE in the pdn agent's table.
  - D reverse voltage is at most the LED Vf (about 2 V) against 75 V. LED reverse voltage is at most 0.7 V against 5 V.

## Could not verify
- **1N4148W (C81598) and NCD0805R1 maker sheets.** Not opened by me (pdn-owned types). The pad-1 = cathode convention is assumed, as in KiCad SOD-123 and LED_0805.
- **NCD0805R1 brightness at about 0.5 mA.** Expected to be dim but visible indoors. Not measured.
- **Which XT30(2+2) signal hole is contact 3.** Irrelevant here, because both are unconnected.
