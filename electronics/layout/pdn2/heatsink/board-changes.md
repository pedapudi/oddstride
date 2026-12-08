# PDN2 board changes for its heatsink (machined part superseded by the stock SK 630, 2026-12-07)

## Current mounting (2026-12-07): no board changes

Two mounts now use the board's holes as they are. Neither needs a hole, copper or rule-area change.

- **Robots that carry the Jetson: stock SK 630 100 AL** (README section 6).
  - **Stops in place of lands.** The flat base has no lands. Four ISO 7093 M3 steel washers (Ø9 × 0.8) at
    H_MOUNT_1..4 and four nylon M2 washers (Ø5 × 0.8, Essentra 16M02050080) at H_THERM_1..4 set the pad to
    0.8 mm.
  - **Washer clearances.** The steel washers sit inside the existing 9.2 mm all-layer keep-outs. The nylon stop at
    H_THERM_3 reaches 0.2 mm over the edge of window 4's copper. Pad piece C stops at its rim, so that copper is
    covered by pad or nylon and the floating sink stays insulated.
  - **Screws.** The M3 heads still sit on keep-out laminate, and the M2 heads on nylon washers.
  - **Through-holes in place of pockets.** Every through-hole lead and peg passes a clearance hole drilled through
    the base, with its edge at least 1.5 mm from the pad. The tail-trim rule (2.5 mm at most) still applies, and
    the bound is no longer critical. A new through-hole part needs a new hole on the template: re-run
    `board_features.py` and `template.py`.
  - **Pad and windows.** The pad is the same TGP 10000ULM in three pieces cut from the template. It covers only
    the four windows tabled below; the windows are unchanged.
- **Tinfox and other robots without the Jetson: bare board** (README sections 0 and 7).
  - Four M3 female-female hex standoffs, 6 mm long, at H_MOUNT_1..4 on the back face, with M3 × 6 ISO 4762
    through the board. Their 5.5 mm hex sits inside the 9.2 mm keep-outs.
  - The back-face windows stay bare and exposed to air. They carry no potential the chassis can touch: the
    carrier is printed, and it stands 6 mm off the board.
- **The rule areas below still apply.** The H_THERM back keep-out exists for the stop washers' flatness. The
  H_MOUNT keep-outs exist for the steel washers and standoffs.

The text from here on is the record for the machined heatsink (`tinfox/solidcraft/parts/superseded/pdn2_heatsink.json`).
Its hole table, windows and electrical notes still hold. Its lands, pockets and four-piece pad cut are superseded
by the section above.


Board read: `electronics/tools/out/pdn2/pdn2.kicad_pcb` in the main checkout after merge 0b106e5 (sha256
`8fdf59ff4850…`). It has the second disconnect MOSFET Q_OVP_FWD_2 and no output cans. All positions come from
`board_features.py` → `board_features.json`, in millimetres from the outline's upper-left corner, y down (KiCad).
The heatsink was `tinfox/solidcraft/parts/pdn2_heatsink.json` (now in `parts/superseded/`), generated from the same file.

**The heatsink fits the board as it is: no holes to add, move or remove, and no copper to move.** The changes
below are rule areas that protect what the heatsink relies on, an assembly note, and stale notes to retire.

## Holes: keep all eight

| Hole | x | y | Drill | Fastener (ISO 4762) | Heatsink side | Why it is enough |
|---|---:|---:|---:|---|---|---|
| H_MOUNT_1 | 4.0 | 60.0 | 3.2 NPTH | M3 × 6 | Ø7 land at the board-back plane, M3 tap 5 deep | 9.2 mm copper keep-out on every layer: the head and the land touch only laminate |
| H_MOUNT_2 | 76.3 | 21.4 | 3.2 NPTH | M3 × 6 | as above | nearest copper 4.7 mm (F), 4.85 mm (B) |
| H_MOUNT_3 | 48.9 | 9.6 | 3.2 NPTH | M3 × 6 | as above | nearest copper 5.3 mm; J_PDN_EXT courtyard 3.7 mm clears the Ø5.5 head |
| H_MOUNT_4 | 4.0 | 37.8 | 3.2 NPTH | M3 × 6 | as above | nearest copper 4.86 mm |
| H_THERM_1 | 11.0 | 31.0 | 2.2 NPTH | M2 × 6, nylon M2 washer (OD 5) under the head | Ø4 land, M2 tap 5 deep | F copper 4.28 mm, D_BUCK_VIN courtyard 3.57 mm |
| H_THERM_2 | 21.0 | 60.55 | 2.2 NPTH | as above | as above | D_GATE_BIAS courtyard 3.26 mm; B copper 3.23 mm |
| H_THERM_3 | 70.3 | 60.6 | 2.2 NPTH | as above | as above | C_RAW_1 courtyard 2.66 mm; window 4 copper 2.3 mm |
| H_THERM_4 | 58.0 | 32.2 | 2.2 NPTH | as above | as above | L_BUCK courtyard 2.95 mm; F track (PROT_5V) 2.23 mm under the washer |

- **Why the clamp holes stay M2.** An M3 head with its insulating washer is Ø7 (3.5 radius); part bodies sit
  2.66–3.57 mm from three of the four clamp holes, so M3 would mean moving H_THERM_2, _3 and _4 among parts that
  were just re-placed. The M2 head and washer (2.5 radius) fit all four. That is the stated reason for the second
  screw size.
- **Why the clamps are needed at all.** The compressed gap pad is stiffer (about 110 N/mm over the four windows)
  than the 1.6 mm board spanning between the mounting holes (about 20 N/mm at the windows), so without clamps
  near the windows the board would bow away and the pad would be under-compressed where the heat is.
- **Insulation, without shoulder washers.** The heatsink is electrically floating. Every land touches only bare
  laminate or mask inside a copper keep-out, and the gap pad covers the windows. A screw is at the heatsink's
  potential: its head sits on a nylon washer over the front copper, and its shank passes a non-plated hole whose
  inner-layer copper is pulled back at least 0.8 mm from the wall (nearest: a +12V_SUP via 1.93 mm from the
  H_THERM_3 axis, 0.83 mm from the wall). The insulated shoulder washers of the old spec do not fit a 2.2 mm hole
  with an M2 screw, and they are not needed.
- Pad compression is set by the lands, not by screw torque. The raised contact faces stand 0.914 mm behind the
  board back (TGP 10000ULM, 1.016 mm, at 10 %).

## Backside keep-outs (rule areas to add)

The board meets all of these today; the rule areas keep a later re-route from breaking them.

1. **H_THERM_1..4:** a Ø4.6 keep-out for copper and mask openings on B.Cu (the Ø4 land plus 0.3 mm). The nearest
   back copper today is 5.13, 3.23, 2.30 (window 4) and 3.08 mm from the four axes.
2. **H_MOUNT_1..4:** keep the existing 9.2 mm square keep-out on all layers.
3. **No parts on the back.** There are none now. The general face sits 1.5 mm behind the board back, so mask,
   silk and capped vias clear it by 1.5 mm.
4. **Through-hole tails:** trim to at most 2.5 mm protrusion (J-STD-001). The heatsink has 3.5 mm deep pockets,
   1.5 mm beyond each pad, at C_BUCK_IN, J_LINK_PWR, J_PDN_EXT_XT30, J_UMBILICAL_PDN, C_RAW_3 and C_RAW_1/2. A new
   through-hole part needs a pocket in the heatsink (re-run `board_features.py` and the heatsink generator).

## Backside copper windows (regenerated)

From the B.Mask openings of the board above, merged per contact rectangle (`replace_150w.CONTACTS`). This table
replaces the one in `layout/pdn2/NOTES.md` "Floor plate interface", which belongs to the old 120 mm board.

| Window | Contact rectangle (x0, y0, x1, y1) | Exposed copper bounds | Exposed area |
|---|---|---|---:|
| 1. Controller and buck switches | 10.5, 40.95, 32.6, 57.45 | 11.0, 40.95, 32.6, 57.0 | 164.3 mm² |
| 2. High-side drain and input copper | 19.2, 32.95, 32.6, 40.95 | 20.0, 33.0, 32.5, 40.95 | 50.25 mm² |
| 3. Inductor terminals | 32.3, 41.6, 38.6, 57.4 | 32.3, 42.0, 38.5, 57.0 | 66.1 mm² |
| 4. Output disconnect Q_OVP_FWD | 59.8, 56.0, 69.0, 63.6 | 60.0, 56.0, 68.0, 63.0 | 44.75 mm² |
| Total | | | 323 mm² |

The heatsink's raised contact faces are the four contact rectangles. Cut the TGP 10000ULM pad as four pieces to
the exposed bounds plus 0.5 mm all round. Each piece then covers its copper and the gaps between nets and stays
at least 0.5 mm off the clamp lands (window 4 ends 2.3 mm from the H_THERM_3 axis; the land edge is at 2.0 mm).

**Q_OVP_FWD_2 needs no window.** Its drain (78.55–83.25 × 31.62–36.62, 16 vias in the pad) has no back copper or
mask opening. At full load it dissipates about 0.47 W, and `thermal.py` puts its junction at 79.5 °C at the
50.3 °C ceiling without a window. A window over a BUCK_RAW island there would give 72.0 °C and lower the high-side
junction by 0.3 K. That is not worth a layout change against a 125 °C target.

## The fan, electrically

The fan stays on the logic board's FAN 2 header, and PDN2 should not carry a fan connector now. The fan feeds
were taken off PDN2 on 2026-12-06 (NOTES, "150 W supply, no fan feeds"), and the fan's PWM and tach come from the
logic board, which also reads PDN2's TMP1075 over the link. A header on PDN2 would need either a fan circuit, which
is not wanted, or a pass-through from the logic board, which adds a plug instead of removing one. Cost of the
present choice: the unit's removal includes unplugging the fan's 4-pin lead at FAN 2 (lid off), beside the five
PDN2 plugs. Fan control: PWM it down at light load from the TMP1075; do not stop it while the buck carries load.

## Notes to retire in `layout/pdn2/NOTES.md` "Floor plate interface"

The heatsink replaces: the 60 × 50 × 2.2 mm spreader and its added raised faces; the 0.10 mm bondline; the
insulated shoulder washers; the old contact and clamp tables; the 1.9 K/W floor-to-inlet budget; and the duct
cover. The copper strap paragraphs are already marked as 240 W only. The pad, its compression and the
material limits stay.
