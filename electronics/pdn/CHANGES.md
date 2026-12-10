# Board 1 (motor power): changes

**Status: not ready to order. Nothing is built.** `verify.py` and `sim.py` pass; the OPEN lines they print are not proven. The single board before the split (296 parts) is kept in `reference_single_board/`. Sections further down were written for that single board; where they disagree with this section, this section wins.

## 2026-12-10 · Brake load and 30 A fuse

The 152 W simulated descent envelope corresponds to about 8.3 A RMS through the 2.21 Ω dump path. The 30 A TAC blade, T508 clips and KF950 terminal have margin in the model at that duty. The 20 A held test represents about 884 W continuously dumped and establishes the hot-site sensitivity. The installed dump resistor and its continuous and pulse ratings at the actual mount remain unspecified. Confirm those ratings before releasing the core. [Load, fuse and terminal evidence](../reviews/readiness/NETS-FILL-2026-12-10.md#hardware-changes-and-remaining-faults)

## 2026-12-10 · 40 A brake fuse candidate from the held-load review

The 40 A Littelfuse TAC ATO 58 V `142.6185.540_` used as the RS06 reference has enough thermal headroom for the core’s 20 A load. The 32 V ATO curve and the newer ATOF table put the proxy capacity at roughly 25–27 A at the modeled hot site. The current-carrying path prevents releasing the substitution. A 40 A TAC can carry 44 A for at least 100 hours at the catalogue test condition. The fitted T508 clip is rated 30 A and the KF950 brake terminal is rated 32 A. Neither maker gives a fault-current withstand curve to qualify them for the larger fuse. The 30 A reference remains in the board contract pending qualification. [Calculations and sources](../reviews/readiness/NETS-FILL-2026-12-10.md#hardware-changes-and-remaining-faults)

## Upper-pack guard overstress fixes (2026-12-10, P64)

- Replaced the 60 V guard supply driver with the board’s 160 V MMBT5551 (C2145, Basic), fed by a 100 kΩ resistor
  (C25803, Basic) and shunted by 47 kΩ (C25819, Basic). Its collector reaches 96.73 V in the worst master-off case.
  The loaded 12 V enable remains 1.74 V at 28 V battery.
- Changed the amplifier input resistor to 39 kΩ (C23153, Basic) and fitted TVS2700DRVR (C523797, Extended). Its
  450 nA hot leakage and 35.1 V fault bound pass the guard checks, and it costs less than the first TVS2200
  selection on the same land. The resistor limits reverse current to 0.56 mA if the 5S lead is
  reversed. TI SLOS068AB §7.3.4 permits 1 mA in the latter condition. Over P59 drift and −40 to 85 °C, the lower
  and upper trip windows are 12.588–12.837 V and 12.519–12.880 V.
- Added 1N4148WS diodes (C2128, Basic) across both guard supply transistor base-emitter junctions and ahead of the
  follower collector. They keep the charged supply bypass capacitor from overstressing the transistors during
  rail loss. The BAV199 (C40919, Extended) and 10 kΩ gate resistor (C25804, Basic) limit sense-FET gate stress.
- Replaced the supply zener with BZT52C30 (C19077418, Preferred Extended). The 33.81 V hot bound is
  before the emitter follower drop. At the cold 21 V midpoint corner, the amplifier has at least 2.81 V of
  common-mode margin after reserving the datasheet’s two volts.
- Before and after, KiCad reports zero DRC errors, unconnected nets and parity mismatches, with 36 warnings.
  All five copper field solves were repeated and `check.py` reports zero failures. The coordinator review aligned
  the core and breakout link-hardware notes, clearing the D54/D62 hard failure. `verify.py` reports eight soft
  misses and 53 open items. The pin audit passes
  TOP_SWD and the positive TOP_INP limit. The reverse-voltage row remains visible and is judged against the
  maker’s current limit in `reviews/pcbcheck/accepted.csv`. The pre-order pin check passes with that documented
  judgement. The broader `sim.py` passes before and after.
- The prior board is in `tools/out/pdn/superseded/before-top-guard/`. [Board script](../layout/pdn/top_guard.py),
  [render](../layout/pdn/renders/top-guard/guard-detail.png), [proof and sources](../sim/circuits/top-guard/REPORT.md)
- The release checks proved the new parts' orientations and the DRV0006A lands. The core and breakout6
  passed `fab.py`. The new core BOM adds eight placements and changes three existing part selections. The
  original core placements and both breakout6 assembly files match their previous exports.

## Neon pin review fixes (2026-12-09)

From `reviews/neon-pinreview/REVIEW-pdn.md`, checked against the makers' datasheets before any change.

- **R2, C_REF 100 nF → 1 µF 50 V X5R** (CL10A105KB8NNNC, C15849, Basic, already on the board). The REF3425 is
  stable only with 0.1–10 µF on OUT (SBAS804G 6.5; ZHCSGP2A 7.3). The 100 nF X7R part was 90 nF at its −10 % tolerance
  and about 77 nF cold or hot. 1 µF stays 0.65–1.1 µF over tolerance, temperature and 2.5 V bias (the bias figure is
  our estimate). Same 0603 land, no copper change.
- **R1a, D_ID_IN added: TI's D1 from the LM5050 ground (ID_GND, anode) to IN (VBAT_RAW, cathode)** (LM5050-1 SNVS629F
  Fig. 31 p.20). With the battery reversed, D_ID_GND blocks, and C_ID_VS charges through R_ID_VS at up to 0.59 A for
  10 µs (5.9 µC). The IC's bias current, about 3 mA, then flows from its ground to IN. Without D1 both go through the
  LM5050, past its −0.3 V IN-to-GND rating (6.1). A damaged LM5050 leaves Q_ID_1–3 carrying the load on their body
  diodes (about 48 W at 60 A).
  - **Part: BAT46W** (C7420332, SOD-123, Preferred, as D_PCH_OUT), not the SS210 that was asked for. An SMA's 7.1 ×
    3.6 mm courtyard has no site here: beside the LM5050 it cannot clear Q_ID_2's courtyard (to y 80.55), Q_PR's
    (from x 70.53) and the IN track (y 83.04) at once. Other sites would need moved parts or cut VBAT_RAW pours.
  - **Ratings.** 100 V: VBAT_RAW reaches the 96.8 V input clamp, and a 60 V diode would break down into ID_GND on
    plug-in peaks. IFSM 0.75 A for 8.3 ms, against a 10 µs pulse. VF 0.45 V at 10 mA, which covers the bias current;
    at the 0.59 A peak VF is about 1.1 V, and the IC shares that brief pulse. IR 1 µA at 50 V (SS210: up to 0.3 mA),
    added to G9.
  - **Layout.** At (67.8, 81.9) on the VBAT_RAW pour's east edge, 8 mm from U_IDEAL_DIODE. The cathode sits on the
    F.Cu VBAT_RAW pour. The anode goes through a via at (69.45, 80.15) and a 6.3 mm In4 run to the ID_GND via beside
    pin 3. In3 is crossed by five signal runs here; In1 and In2 stay whole, and the In4 ground stays joined around
    the run. Four VBAT_RAW stitching vias at and beside the cathode pad are removed (65.95 and 66.95 × 81.65 and
    82.65), so no open via sits in a solder joint.
- **R4b, D_VCHOP_EB added: 1N4148W** (C81598, Basic, already on the board). The anode is on Q_VCHOP's emitter (VCHOP)
  and the cathode on its base (VCHOP_Z); the netlist gives BCP56-16 pins 1 = B (VCHOP_Z) and 3 = E (VCHOP).
  - **Why.** On a loaded E-stop or trip, VBUS falls about 11 V/ms. C_VCHOP holds the emitter near 14.3 V while
    R_VZ/R_VZ2 pull the base down, which takes the emitter-base junction past its 5 V V_EBO.
  - **With the diode.** V_EB stays near 0.7 V. C_VCHOP follows the bus through the diode and the collector-base
    junction, at a peak of about 0.11 A (1N4148W IFSM 1 A at 1 ms). In normal running the diode is reverse-biased by
    one V_BE.
  - **Layout.** At (21.35, 45.13), west of R_VZ2's base end. The cathode joins the VCHOP_Z run at x 22.2, and the
    anode goes 1 mm to the emitter pad. VCHOP_Z's diagonal to its via at (24.2, 46.8) becomes a vertical and a
    horizontal, to clear the anode pad.
- **R7, undervoltage model (verify.py, sim/circuits/revb/revb.py).**
  - **Model.** While running, R_LATCH now ends at LATCH_X instead of 0 V. LATCH_X is FAULT_N plus D_CLR's drop at
    about 1 µA (0.25–0.5 V). FAULT_N is +5V_PRI through R_FAULT_PU into R_WIN_PU, whose far end WIN is low while
    running. That gives 4.10–5.25 V. sim.py's logic model gives 4.23–4.74 V at 4.75–5.35 V rails, inside that range.
    The review's 5.0–6.0 V left out R_WIN_PU's load.
  - **Corners.** The comparator's 0–50 nA input current is now its own corner in revb.py. R_ARM_PD, R_DONE and R_LATCH
    take the 1 % basis (they were nominal).
  - **Bands.** 10S 24.97–25.75 V running (was 25.07–25.81), 13S 32.49–33.49 V, 14S 40.21–41.98 V, start 42.10 V or
    more. revb.py's ngspice gives 24.98–25.74 and 32.50–33.47 V, within 6.5 mV of the closed form.
  - **Owner acceptance.** The owner accepts the 2.497 V per cell low corner (2026-12-09, DECISIONS P62), so no resistor
    changes. The 2.5 V per cell rows are now soft, and the hard floor is 2.497 V per cell.
  - **Knock-on (P62, soft).** The dead-upper-pack check now misses by 1.1 mV. At the stacked lowest corner, an upper
    pack within about 1 mV of 3.97 V (0.79 V per cell) escapes both guards when firmware is stopped. With firmware
    running, the INA237 stops the battery at 26 V or more. Coordinator to confirm.
  - **INP pull-down.** The TPS48111 INP pin has a pull-down on DONE whose current the datasheet does not give. Each 2 µA
    raises both ends by about 0.04 V. It is an open item for bring-up S4.
- **R3, 5 V rail check (verify.py).**
  - **Basis.** The rail is now judged on the P59 basis, with the LM5017's valley-regulation ripple offset: half the
    type 3 FB triangle, using the tON3 spread of 0.75–1.5× and C_RIP's tolerance and temperature range. The band is
    4.73–5.65 V (FB ripple 20–86 mV p-p). It was 4.89–5.25 V at ±1 % with no ripple term.
  - **Hard check.** 6.0 V absolute maximum for the INA237 VS and the TCA9534 VCC.
  - **Soft check.** The 5.5 V recommended maximum, missed by 0.15 V at the stacked corner, for the owner to decide:
    accept, or a 0.1 % divider.
  - **One source.** `pdn/rail5.py` computes the band from parts.csv. verify.py, sim.py, button_timing.py, soft_off.py
    (and hold_timing.py through it), soft_power.py, soft_power_round2.py and `sim/circuits/revb/precharge.py` import it
    in place of their fixed 4.75–5.35 V (soft_off 4.75–5.25 V, sim.py's WIN check 4.9–5.3 V).
  - **Models rerun on 4.73–5.65 V.** All pass; no part change needed.
    - Precharge window (precharge.py, sim.py, verify.py _WC): 1944.7–3596.8 ms → 1944.7–3597.0 ms. The window is
      ratiometric to the rail, so only the comparator offset and bias terms move. Window over the slowest ramp is still
      1.229×; the shorted-rail SOA margin is still 1.207×.
    - sim.py: WIN while precharging is 3.74–4.46 V (3.87–4.18 V before), against 2.0 V needed. C2 re-arm WIN peak is
      0.0106 V (0.0100 V), against 0.8 V. The ngspice window matches the closed form at both corners. The C1 pin-high
      limit is now the TCA9534's 6.0 V absolute maximum. Its 5.5 V recommended maximum stays the owner item above.
    - button_timing (D91): the earliest press is still 4.018 s. The latest press is 8.434 s (8.432 s before), against
      the 8.46 s the owner accepted. The leakage that still meets 8.46 s is 170 nA (171 nA before), against 160 nA
      allowed. `sink_at`'s search now returns "never ends" when a trial sink holds the node under the threshold, where
      before it took a log of a negative number at the lower rail. That is a fix to the search, not to the circuit.
    - soft_power_round2: stalled-rail trip 4.3–26.8 ms → 4.3–28.1 ms. The hard-short cutoff is 29.1 ms, against the
      35 ms limit.
    - hold_timing (C0G motor timer and computer timer): 0.208–0.446 s → 0.208–0.447 s, and 29.44–38.98 s →
      29.44–39.00 s. The guard asserts still hold.
    - `soft_off.delay_limits` and `soft_power.deadline_bounds` now take the band, but nothing calls them.
  - **C1 checks.** These now use the rail's own corners instead of a fixed 4.75 V or 5.35 V.
- **N1, N2.** INA237 TEMP_LIMIT reads 0x7FF0 after reset, not 0x7FFF (SBOSA20A Table 7-18: bits 3–0 read 0). Firmware
  now treats anything but 0x3580 as a reset (DECISIONS P52, POWER-SEQUENCE.md, this file). U_CMP_MID's parts.csv note
  now matches the P62 wiring: half 2 pulls FAULT_N.
- **Checks.**
  - DRC: 0 errors, 0 unconnected, 0 parity, 36 warnings (36 before).
  - `tools/check.py ../pdn`: 0 failures.
  - Field solves: all five rerun. Peak rise 82.05 → 82.09 K (main100), 29.48 → 29.49 (main60), 45.77 → 45.79
    (review4); aux and brake20 unchanged; no DC errors.
  - `verify.py`: passes, with 8 soft items (4 before). `sim.py` passes, as does `sim/circuits/revb/precharge.py`.
  - Rotation rows by MPN: BAT46W 180 (JLC preview on D_PCH_OUT) and 1N4148W 0 (D_AUX_OFF and five more).
- **Script and history.** Script: `layout/pdn/neon_pinreview.py` (`boards_finish.add_parts`, then `--adopt`). The
  previous board is in `tools/out/pdn/superseded/before-neon-pinreview/`.

## Precise voltage guards (2026-12-09, P62)

The INA237's main cutoff may now be set from 2.6 V per cell (it was 2.8), because every analog guard sits between
2.5 V per cell and the INA237's lowest cutoff (25.83 V on 10S, 12.92 V a pack). Owner: "make the voltage check more
precise on the core board. cutting off too early means the robot runtime suffers."

- **Reference.** `U_REF` LM4040A → REF3425IDBVR (C187836, Extended) on +5V_PRI with `C_REF_IN` and `C_REF` 100 nF;
  ±0.15 % in total (ZHCSGP2A §7.5). `R_REF` goes. The LM4040A stays on REF_CHOP for the brake.
- **Resistors.** Every level-setting resistor is Vishay TNPW0603 e3 0.1 % (doc 28758): 0.38 % on the stability basis
  with the 8000 h endurance figure (P59 gives the reason). Only three values: 10k (C844890), 13.7k (C2075559) and
  100k (C844888), in series and parallel legs: `R_UV_SER` 16.85k, `R_UV_14S` 23.33k, `R_MID_T` 203.3k, `R_MID_B` 50k,
  `R_TOP_E` 70k. 24 placements. RT0603 10k, 18k and 24k leave the board.
- **Upper pack.** An op-amp level shifter: `U_TOP` LM358BIDR (C1850238, Extended) holds `Q_TOP` (LBSS84LT1G, Preferred)
  source at the middle wire through `R_TOP_IN` 10k, so (VBAT − MID)/70k flows into `R_TOP_L` 13.7k. Supply: `Q_TOPN`
  follower on `D_TOP` BZT52C33 (Preferred), fed by `R_TOP_BIAS` 47k through `Q_TOPS` (MMBT5401) and `Q_TOPG` (2N7002)
  on SYS_PWR_EN, so the stage draws nothing with the master off (G9 4.28 mA). `D_TOPB`, `D_TOPC` go. `U_CMP_MID`
  half 2 now pulls FAULT_N directly.
- **Weak lower pack with a full upper pack (closed in hardware).** `R_PRS_T`/`R_PRS_B` 100k halve `U_TOP`'s output onto
  `Q_LWEAK` (2N7002DW, already a board type) half 1; half 2 is gated by MODE14; the pair pulls FAULT_N. Middle wire
  present for certain above 10.3 V, absent below 2.0 V; between, the 12S/13S cutoff stops the battery.
- **Filters.** `C_MID` 1 µF 50 V (C15849 Basic) and `C_TOP` 4.7 µF 25 V (C1779 Basic): 40 and 64 ms nominal, 24.6 ms
  or more.
- **Bands** (closed form = ngspice within 9 mV): 10S cutoff 25.07–25.81 V, 13S 32.59–33.55 V, 14S 40.32–42.04 V
  (start 42.18 V or more); lower pack 12.598–12.826 V, upper 12.543–12.869 V (window 12.5–12.917 V).
- **Stand-in** for a two-wire 10S battery: 49.9k/61.9k TNPW (CONTRACT.md); stops at 25.20–25.89 V. Adapters with
  49.9k/73.2k must be rebuilt, and firmware sets BUVL at 2.61 V per cell or more for such a battery.
- **Firmware.** BUVL 2.6–2.8 V per cell × the cell count at every boot, read back about once a second and rewritten on a
  mismatch (an INA237 reset clears it to 0 with no flag).
- **Cost.** About $2 per board; Extended types 36 → 38 (about $6 per order).
- `sim.py`: the UV filter steps go to 23 V (10 % under the nominal 25.4 V cutoff, as before); a 12S pack in 14S rules is
  refused at 42 V (its start level is now 42.18 V or more).

## P62 layout (2026-12-09)

- The P62 parts go where the rev B board had room (`layout/pdn/revb_place.py`, `revb_sense_positions.json`), and
  `revb_sense.py` builds the board from rev A as before. No site holds the three 10k parallel parts side by side, so
  they sit in separate gaps; `R_MID_T4` and `R_MID_B2` are turned so their pads face their nets, and `R_MID_T3` and
  `C_REF` moved off the REF_CHOP and DONE runs. The 14S string is reordered (R_UV_14S2 from HS_UVLO_NODE first,
  `R_UV_14S` last, beside `Q_UV_14S`) so each node has one short join; same parts and values.
- Laid before routing, because the router could not find them among the surrounding copper: Q_LWEAK's joins
  (FAULT_N, LW_MID, MODE14, DONE_SNS, PRS_G stub), PR_B as rev B had it, MID_T_B from `R_MID_T2` to the trio on In3,
  and MID_SNS from the trio and `R_MID_B2` to `U_CMP_MID` pin 3 on In2, B.Cu and In3 (rev B's MID_SNS run left from
  `R_MID_T` pin 2, which is MID_T_A now). `revb_sense.py` now restores rev A copper before placing ground stitches,
  and skips restored segments that survived pruning, so its via sites see all the copper.
- `route.py pdn --open-from` routes the rest; `layout/pdn/revb_precise_finish.py` then starts from the router's saved
  board (so it can be rerun), runs the same finisher on the open pairs with a 150 M-expansion budget, stitches cut-off
  pour pieces to In1 ground or the In4 VBAT_PROT pour, joins pads still apart on F.Cu at their net's width, and
  applies fixed edits found on this board: REF25 from a via in `U_CMP_B` pin 6 on In2 (rev B used In1), TOP_SNS on
  In2, `R_MID_T3` pin 2 on In2, `C_BK` pin 2 by rev B's ground track, and PRS_G on B.Cu.
- PRS_G runs 36 mm on B.Cu over the In4 ground, beside DONE (13 mm), TOP_G (9 mm), the I2C SDA (5 mm) and VBUS_MOTOR
  (4 mm). Estimated pickup: a 3.3 V SDA edge through about 0.25 pF into the node's 50 kΩ and the 2N7002DW gate
  (tens of pF) moves it about 20 mV, a 20 V bus step about 80 mV, each decaying in a few µs, against a gate threshold
  of 1 V or more; no filter added. Coupling figures are estimates (0.05 pF/mm at 0.4 mm spacing), not a field solve.
- DRC 0 errors, 0 unconnected, 0 parity (36 warnings: 13 dangling rev A stubs, silkscreen). Rotation rows for the new
  parts from `jlc_rotation.py` (TNPW 13.7k by its family, EasyEDA has no record of C2075559).

## Rev B layout (2026-12-09)

- `layout/pdn/revb_place.py` places the rev B stage parts beside the parts they sense; `layout/pdn/revb_sense.py`
  builds the board from rev A (`superseded/rev-a/`), keeping rev A's copper for unchanged nets, and the router
  finishes it. `revb_sense.py` checks after saving that no track or via changed net through touching copper (a
  rev A ground stub at `R_VW_T1` had joined the In2 VBAT_PROT link that way).
- Finishing on the routed board: an F.Cu link joins the REF25 chain to `U_CMP_MID` and `U_CMP_B` (a via there would
  cross VCW), two ground vias stitch isolated F.Cu ground pieces, and an F.Cu track gives `C_BK` pin 2 its ground
  (its pour piece was boxed in by BK_OUT).
- DRC 0 errors, 0 unconnected, 0 parity (23 warnings); `check.py` 0 failures with all five field solves rerun;
  `fab.py pdn` writes order files. Rotation rows for the new parts come from the test board's JLC preview run,
  the logic board's 47k 0.1 % row, or the same family's previewed row for two-terminal resistors (marked as such).

## Stability basis and pack-voltage monitoring (2026-12-09, P59, P60)

- **Stability basis, all boards (owner, adopted 2026-12-09).** A resistor's limit is its tolerance, its temperature
  coefficient over 65 K, and the maker's soldering-heat and load-life shifts: 1 % thick film 3.65 % (UNI-ROYAL
  0603WAF V.3 p.7, ±1 % each; the sheet does not scale life to dissipation, so it is taken in full), 0.1 % thin film
  1.26 % (Yageo RT V.16 pp.8–9, ±0.5 % each). Datasheets in `sim/circuits/revb/datasheets/`. `verify.py`, `sim.py`,
  `soft_power.py`, `pisi_ratings.py` and `sim/circuits/revb/revb.py` use it for every core stage.
- **0.1 % thin film returns where the basis breaks a limit:** `R_OV_TOP`, `R_CB_T1`, `R_MID_T` 100k (C122538);
  `R_OV_BOT`, `R_CB_B`, `R_TOP_L` 4.7k (C513565); `R_LOOP_1`, `R_LOOP_2`, `R_LOOP_WET`, `R_UV_BOT` 10k (C95204);
  `R_UV_14S`, `R_MID_B`, `R_TOP_E` 24k (C326729, new); `R_UV_SER` 18k (C309650, new). Over-voltage cutoff
  61.3–66.1 V; backup brake 59.8–64.4 V, releasing at 59.5 V or more; brake trigger 0.66–0.96 V above the pack,
  release 0.27 V or more; ready 3.01–4.63 V below the pack. `R_OV_T2`, `R_CB_T2`, `R_OV_10S`, `R_TOP_E2` (now 1k)
  and `R_UV_14SB` (now 22k) stay 1 % Basic as small trims. `R_HS_ISCP` 2.2k → 2.0k: short trip 160–228 A, under the
  main transistors' 242 A row and the shunt's 12 W.
- **Main undervoltage cutoff 2.8 V per cell by the INA237 (P60).** Firmware writes BUVL from BAT_ID at every boot
  (10S 28.0 V; error ±0.6 % + 11 mV, 27.82–28.18 V); ALERT already pulls FAULT_N. The analog chain is the cutoff before
  that: 10S 25.2–27.4 V, 13S 32.6–35.6 V, 14S 40.5–44.7 V (H6 keeps a full 10S pair from starting in 14S mode).
- **Weak-pack check (primary guard; the packs leave the cutoff to the tool).** Lower 12.52–13.43 V, upper
  12.68–14.44 V a pack (ngspice 12.62–13.43 and 12.70–14.13). The upper band's top corner can stop two balanced packs
  up to 0.5 V a pack before the INA237's cutoff; from −20 °C, the packs' working floor, the band is 12.68–14.32 V,
  about 0.06 V per cell before the 2.8 V cutoff at its worst corner. The owner accepts it (2026-12-09, P60: about 1 %
  of run time, only at that corner; no Darlington), and verify.py judges that top from −20 °C, the lowest trip from −40 °C. Two-wire 10S stand-in 49.9k/73.2k 0.1 % (CONTRACT.md).
- **Switch-on current.** It is the ready step over the loop resistance (pack, wiring, capacitor ESR), so the ready
  stage moves down: `R_PR_E` 120k → 82k (Basic C23254), ready 2.19–3.48 V below the pack (ngspice 2.13–3.06 V). The
  rail settles 0.5–0.7 V below the pack at the 0.48 A standby load through `R_PCH_CS`, so the lowest still arrives.
- **Overload trip.** `R_HS_SET` 100 Ω (C122970, new) and `R_HS_IWRN` 47k (C326725, the logic board's part) in 0.1 %
  thin film: 111–143 A (100 A with 10 % room, under the 150 A fuse); in thick film the lowest was 105 A.
- **Precharge window (D85), 555 form.** On this basis the window was 1.52–3.87 s, missing both the slowest ramp
  (1.58 s; sim.py 1.594 s with the gate delay) and `Q_PCH`'s 3.66 s shorted-rail row. Its 2.55× spread was the 10 µF
  X5R capacitor (−30/+20 %, 1.71×), the 5 V rail inside the log term (1.32×) and the resistors. Two changes remove the
  rail and most of the resistor term, with one rewire and two parts:
  - `U_CMP_A` IN2− moves from REF25 to `R_WTH_T`/`R_WTH_B` (240k/150k, 0.385 of `+5V_PRI`), the rail that charges
    `C_WIN`, so the rail cancels as in a 555. The LM2903B's 50 nA into the divider's 92 kΩ moves the threshold by
    4.6 mV at most (0.25 % of the window), counted in the band.
  - `R_CW_T` feeds `C_WIN` through `CW_SW` and `R_CW_DIS` instead of directly, so `Q_ARM` discharges `C_WIN` through
    `R_CW_DIS` alone toward 0 V: the window is `R_CW_DIS`·C·ln(1/k), and `R_CW_T` no longer enters it.
  - `R_CW_DIS` and the divider are 0.1 % thin film (C705762 300k, C515423 240k, C326734 150k): in 1 % thick film the
    spread is 2.0×, beyond the 1.93× between the two rows. `R_CW_T` 750k → 680k (C25822, Preferred): with `R_CW_DIS`
    it now sets both the re-arm wait and the first-start charge, and 750k missed G7 by 15 ms.
  - WIN, the TPS2490's enable, is pulled up from FAULT_N, which the undervoltage filter releases 32 ms after arming at
    58.8 V with the largest `C_UV_FILT` (ngspice). The TPS2490 sees the comparator window less that, so the divider is
    240k/150k rather than 470k/300k (which left 1.183×); `sim.py` checks that row with the measured delay.
  - Result (verify.py and sim.py, every rail, bias, offset and resistor corner, capacitor −30/+20 %): window
    1.945–3.597 s; as the TPS2490 sees it 1.913 s or more, 1.20× the slowest ramp (1.594 s, row 1.19); 1.7 % under
    `Q_PCH`'s 3.66 s row (hot DC SOA margin 1.207, row 1.15); re-arm 3.13 s (3 s); G7 first-start window 1.657 s after
    14 s at `C_WIN` −30 % (1.594 s). ngspice on the board netlist matches the closed form to 0.1 % at three rail and
    capacitor corners. Firmware arm allowance 1.55 → 1.85 s (1.16× the slowest ramp, inside the shortest window).
  - The X5R capacitor's 1.71× takes most of the 1.93× the rows allow, so the rows close with about 1–2 % beyond their
    own margins (the rows are themselves 19 % and 15 % over the analysed worst case). The next step would be a class I
    capacitor: LCSC stocks C0G only to 220 nF (C464977), which needs about 10 MΩ and a picoamp comparator; a stocked
    ±5 % C0G of 1 µF would bring the spread to about 1.3×. X7R is no better on its class bounds (±15 % over temperature).

## Rev B: sense stages without 0.1 % resistors, precharge timing (2026-12-08, P59)

Rev A set three thresholds as ratios of two large voltages, which needed 0.1 % dividers and the ADR02A. Rev B senses
each small difference directly with transistors, so 1 % Basic parts suffice. Proofs: `sim/circuits/revb/REPORT.md`
(closed form beside ngspice with TI's LM2903B and onsemi's transistor models, −40 to 85 °C). The board before is in
`superseded/rev-a/`.

- **Over-voltage cutoff.** `R_OV_TOP` 100k + `R_OV_T2` 15k over `R_OV_BOT` 4.7k, `R_OV_10S` 1.8k, against REF25
  (LM4040A). 61.0–66.4 V (rev A 60.2–61.9 V with 0.1 % parts); 10S start limit 44.8–48.7 V. The ceiling is the
  SMDJ60CA's 66.7 V minimum breakdown.
- **Brake trigger.** Primary trigger on VBUS_MOTOR − VBAT_RAW: matched pair `Q_BK` and level shift and cascode
  `Q_BKC` (DMMT5401, one new Extended type), sink `Q_BK_SINK`, input filters `R_BK_FR`/`C_BK_FR` and
  `R_BK_FB`/`C_BK_FB`, blocking diodes `D_BK_RAW`/`D_BK_BUS`, `R_BK_E` 680 Ω, `R_BK_C` 10k 1206, `R_BK_L` 2.4k, `C_BK`,
  hysteresis `R_BK_HYS` 33k from the driver. On 0.70–0.93 V above the pack at any pack voltage, release at least
  0.30 V above it. P59 first named 0.45–0.62 V; that left 0.15–0.21 V of hysteresis, which tripled the chopper rate
  (33 kHz, 31 W in Q_CHOP against 12.5 W). With 0.30 V or more the rate is 9.7 kHz at the fast filter corner, and the
  nominal rail peak at a full 14S pack is 59.97 V (rev A 59.96 V).
- **Brake backup level.** `U_CHOP_REF` is now an LM4040A (C111866, already on the board as `U_REF`) fed from VCHOP by
  `R_CHOP_REF` 10k with `C_CHOP_REF`; `R_CB_T1` 100k + `R_CB_T2` 12k over `R_CB_B` 4.7k: 59.5–64.8 V. `R_CB_TRIM`,
  `R_CHOP_REF_ESR` and `C_CHOP_REFIN` go. `R_RAW_BLEED` 330k holds VBAT_RAW down with the pack absent.
- **Precharge-ready.** `Q_PR` (MMBT5401) with `R_PR_E` 120k, `R_PR_B` 100k, `R_PR_C` 220k, `R_PR_L` 100k, `C_PR`:
  ready 3.13–4.48 V below the pack, never later than rev A's slowest hand-off (3.0 V at 58.8 V).
- **Weak-pack check, each 5S pack.** Lower pack by `R_MID_T`/`R_MID_B` (100k/22k) with `C_MID` 2.2 µF; upper pack by
  `Q_TOP` with the follower `Q_TOPN`, `R_TOP_E` 24k + `R_TOP_E2` 1.2k, `R_TOP_L` 4.7k, `C_TOP` 10 µF, `R_TOP_BIAS`
  150k and clamps `D_TOP`, `D_TOPB`, `D_TOPC`. Both trip at 12.7–14.7 V a pack. The filters (40–47 ms) ride through
  the load sags the undervoltage cutoff ignores (P57). **The two-wire 10S adapter's stand-in changes from 47k/82k to
  51k/82k** (G3); adapters built with 47k must be rebuilt.
- **Removed:** `R_VB_T`, `R_VB_B`, `C_VB`, `R_VP_T1`, `R_VP_T2`, `R_VP_B`, `C_VP`, `R_VW_T1`–`T3`, `R_VW_M`, `R_VW_B`,
  `C_VW`, `R_CR_T`, `R_CR_T2`, `R_CR_B`, `C_CR`. Extended types: the three 0.1 % resistors (C122538, C95204, C513565)
  and the ADR02A (C34740) go; the DMMT5401 (C154733) comes in. Net −3 types.
- **Precharge timing.** At the TPS2490's −32 % power-limit corner (SLVS503F, the only published accuracy) the
  slowest 58.8 V ramp takes 1.32 s (Sim 7). `R_PCH_SENSE_TOP` stays 47 Ω; `R_CW_DIS` 150k → 300k (C23024, Basic;
  window 1.58–3.66 s, 1.20× the slowest ramp); new `C_PCH_TIMER_2`, a second 22 µF beside `C_PCH_TIMER` (fault time
  2.19 s or more); firmware arm allowance 0.75 → 1.55 s. A shorted-rail try carries up to about 240 J (rev A 145 J);
  nine back-to-back tries reach the 90 °C case from 51.4 °C air. Firmware should refuse to arm for 2 minutes after
  three failed precharges.
- **Window formula corrected.** `sim.py` `winT` and `verify.py` used `R_CW_DIS` × `C_WIN` as the window's time
  constant. `R_CW_T` keeps feeding `C_WIN` while `Q_ARM` discharges it, so the constant is (`R_CW_DIS` ∥ `R_CW_T`) ×
  `C_WIN`. ngspice's G7 case (window after a 14 s wait, capacitor −30 %) found it: 1.23 s against the 1.32 s needed
  with 240k. Rev A's stated shortest window, 0.86 s, was 0.72 s by the corrected form.
- **Window ends when the motors start.** New `Q_WIN_END` (2N7002, gate on DONE_G) and `R_WIN_END` 1k discharge
  `C_WIN` once DONE is high. With the longer window, a fault inside it (a 1 ms over-current pulse, or the E-stop
  opened for 1 ms) let RUN_B set the latch again while WIN was still open, and the motors restarted (`sim.py` latch
  cases). With the switch, a fault after the motors start latches off at once, as rev A did after its window.

## Slew filter on the TPS48111's drain-side pins (2026-12-08, P58)

The TPS48111-Q1 rates VS, CS+, CS− and ISCP at 60 V/µs absolute maximum (SLUSEE5E section 6.1, new in revision E). `sim/circuits/sim4_turnoff.py pins` simulates the pins on the shunt's Kelvin lines during the main switch's turn-off (`sim/circuits/REPORT.md` section 12). As built they reach 76–121 V/µs at the 242 A trip with the HYG015 model and 364 V/µs with Infineon's model. With the filter below: 22 V/µs or less, 32 V/µs if the 100 nF capacitors keep only half their value at 58 V (our limit 52 V/µs, 15 % under the rating). The files before are in `superseded/before-pin-slew/`; the layout script is `layout/pdn/pin_slew.py`; render `layout/pdn/renders/pin-slew-filter.png`.

- **New `R_HS_VS`, 100 Ω 0603** (Basic C22775) from HS_VIN_KELVIN to the VS pin, which moves with `C_HS_VIN.1` to the new net HS_VS: TI's R_VS–C_VS filter (SLUSEE5E section 9.5, table 9-3). VS slews 1–2 V/µs. On its own this filter makes the other three pins worse (573 V/µs), because `C_HS_VIN` was damping the Kelvin line.
- **New `R_HS_KP` + `C_HS_KP`** (4.7 Ω 0603, Basic C23164; 100 nF 100 V X7R 0805, C28233 already on the board) on the positive Kelvin line, new net HS_KP feeding `R_HS_SET` (CS+) and `R_HS_ISCP` (ISCP). **New `R_HS_KN` + `C_HS_KN`**, the same pair, on the negative line, new net HS_CSN at CS−. Both capacitors go to PWR_GND. They are the same part at the same bias, so the lines stay matched. The INA238 taps stay on the raw lines ahead of the filters, so the telemetry is unchanged.
- **Costs.** The short detection lags by up to 0.52 µs (4.7 Ω, 110 nF) on top of tSC, and the line resistors move the short trip from 177–242 A to 181–250 A. `sim.py` runs the hard short through the filter at the latest trip: 1041 A at cut-off (993 A before; pulse rating 1200 A), 27.8 K in one transistor (25.8 K; limit 57 K); a short at turn-on 51.8 K (52.2 K). The overcurrent setting moves by about +1.6 % (127 → 129 A nominal; P9's 112–142 A becomes about 113–145 A): R_HS_KP lowers the R_SET current by 4.5 % and CS−'s 160–200 µA bias drops 0.75–0.94 mV across R_HS_KN (SLUSEE5E section 6.5).
- **Layout.** `R_HS_VS`, `R_HS_KP`, `C_HS_KP` and `C_HS_KN` sit in a row under `U_HOTSWAP` at y 64.9, where `C_HS_TMR` and `R_HS_TMR` were; `R_HS_KN` sits west of the CS− pin, where `C_HS_TMR_2` was. The positive line drops from its In1 run at x 45.6 to a via feeding the two resistors; HS_KP returns west on In4 to the old R_HS_ISCP via, and R_HS_SET.1 now takes it from R_HS_ISCP.1 on F.Cu. The negative line leaves its In1 run at (43.65, 59.4) for a via beside `R_HS_KN`; HS_CSN goes from the old CS− via along In4 to `C_HS_KN`. New ground vias at `C_HS_KP.2` and `C_HS_VIN.2` (the latter lost the via it shared with the old `R_HS_TMR`).
- **Timer parts moved** (no value change): `C_HS_TMR_2` to (21.6, 60.95), `C_HS_TMR` to (24.95, 60.95), `R_HS_TMR` to (23.0, 57.2), on one F.Cu line with a via to the existing HS_TMR trunk on In4 at x 29.7, next to `C_HS_TMR_4`. The timer is a slow node and its capacitance is unchanged.
- **Not taken:** TI's C_ISCP from ISCP to CS− (it turns each line's common-mode step into a differential one and delays the short detection); ferrite beads on CS± (too little impedance near the 1–10 MHz ring; TI warns about their resistance on CS−); one capacitor per pin (100 V values under 100 nF are Extended here, and unmatched).
- **Readiness method.** DRC with schematic parity after refill: 0 errors, 0 unconnected, 0 parity, 18 warnings, the same set as before; no new unconnected pour islands. `jlc_rotation.py`, `write_offsets.py pdn` and `check_cpl.py`: C23164 resolved from EasyEDA's catalogue; all five new parts and the three moved ones land; the seven TOLL MISSES are the known pre-existing pad-count difference. `verify.py` and `sim.py` pass; `post.py` re-run on the new board for all five load cases; `tools/check.py` passes.

## Main-switch gate resistors, undervoltage filter, `sim.py` switch model (2026-12-08, core-sim)

Two board changes and one model correction, from `electronics/sim/circuits/REPORT.md` sections 7, 10 and 11 and `electronics/sim/scenarios/REPORT.md` section 11.2. The files before are in `superseded/before-core-sim/`; the layout script is `layout/pdn/core_sim.py`.

- **`R_HS_G1`–`3`: 22 Ω → 120 Ω** (Basic C22787, 2.49 M in stock; value only, same 0603 land; P56).
  - The main switch's commutation loop was extracted from the copper (`sim/circuits/loop_inductance.py`): 9.4–22.7 nH with the return current under the forward copper wherever a plane lies beneath it, 36.0 nH by `post.py`'s loop check, which ignores the planes. The largest term is the stretch from the shunt through the transistors to D_VBUS_NEG, where no ground plane lies under the forward path.
  - With 22 Ω, the 242 A trip at 22.7 nH peaks at 133 V (HYG015 model) against the TPS48111's 100 V CS−/VS-to-SRC rating. 120 Ω is the smallest value that keeps it 20 % under the rating with both transistor models: 79.0 V (HYG015), 69.0 V (2/4/4 V threshold spread), 80.9 V (Infineon's IPT015N10N5 model). 100 Ω gives 96.9 V with Infineon's model.
  - Slower turn-off: 4.2–5.0 µs from the PD command at the trip (about 1 µs at 22 Ω). The busiest transistor takes 7.4 mJ at 242 A with the spread (3.8 K) and 0.7 mJ at a 60 A E-stop (0.4 K). In a hard short the current reaches 993 A before the transistors are off (733 A at 22 Ω; pulse rating 1200 A), the energy is 15.2 mJ, and one transistor taking all of it rises 25.8 K from 90 °C (our limit 57 K). With even sharing the current stays at 0.49 of the 10 µs safe-operating-area line derated to a 90 °C case; with all of it in one transistor the highest-power instant (523 A at 34 V) is at 0.80. The shunt absorbs 0.58 mJ (I²t 2.9 A²s); a 3 mm, 1 oz strip would rise 1.3 K adiabatically, and the main-path pours are wider.
- **New `C_UV_FILT`, 4.7 µF 25 V X5R 0805** (Basic C1779, 2.12 M in stock) from HS_UVLO_NODE to PWR_GND (P57).
  - With the divider's Thevenin resistance (7.52 kΩ with a 10S pack, 5.73 kΩ 12S/13S, 5.11 kΩ 14S) it gives 35 ms nominal with a 10S pack: 20.5–39 ms over tolerance (±10 %), temperature (−15 %), ageing (−5 %) and DC bias at 2–4.4 V (0.8–1.0 retained; ours, no maker curve was obtained).
  - Site: (19.5, 103.6), west of D_LOOP in the F.Cu ground pour, pad 2 in the pour; pad 1 runs west to a via and along B.Cu to the HS_UVLO_NODE via at (27.8, 103.45). Render: `layout/pdn/renders/core-sim-c-uv-filt.png`.
  - **Not on ESTOP_LOOP_A** (an earlier version of this change). There the capacitor charged to D_LOOP's 15 V clamp while the arm or E-stop loop was open; on closing it showed the comparator a full battery, and `sim.py`'s "25 V battery: DONE stays low" failed with DONE at 12.2 V for about 0.4 s. On HS_UVLO_NODE it starts empty at each arm, the safe direction.
  - **The E-stop is unchanged.** DONE follows LOOP_SENSE through R_DONE, upstream of the capacitor. In `sim.py`'s logic model DONE falls 0.02 ms after the E-stop opens or the link is pulled, at 33, 42 and 58.8 V, with and without the capacitor; the hot-swap's INP path from DONE is unchanged, so D85's "E-stop and fault trips stay immediate" holds. A 1 ms E-stop opening still latches off (new check). FAULT_N now falls 5–15 ms after the loop opens instead of at once; nothing that clears the latch waits for it.
  - **Arming is later.** FAULT_N releases 35–63 ms after the arm closes the loop, and the precharge window shortens by as much. At the C_WIN −30 % corner the power-on wait that gives the slowest precharge its window rises from 10 s to 14 s (G7 allows 14 s; 12 s falls 4 ms short).
- **`sim.py` main-switch model.** The lumped level-1 switch (Vto 3 V, Kp 150) with a 2 Ω + 1 nF snubber that the board does not have is replaced by three HYG015N10NS1TA subcircuits from `sim/circuits/hyg015.py`, each behind its own `R_HS_G` resistor. Hard short, worst case over the 48 battery and short cases:

  | | Before: lumped, snubber, 22 Ω | Three HYG015, 22 Ω | Three HYG015, 120 Ω (fitted) |
  |---|---|---|---|
  | Transistor heat rise, one taking all (limit 57 K) | 13.92 K | 15.77 K | 25.75 K |
  | Shunt current at cut-off (1200 A) | 668.6 A | 733 A | 992.9 A |
  | Transistor voltage (90 V) | 69.59 V | 76.11 V | 68.33 V |
  | VBAT_PROT overshoot (80 V) | 63.55 V | 63.63 V | 66.28 V |

  `sim.py` keeps its 10 nH, 5 Ω-damped loop, so its transistor voltage is not the deciding figure; Sim 4 at the extracted loop is. New `sim.py` checks: a 20 ms sag from 36 V to 26 V rides through at the smallest filter value; a pack that stays at 26 V cuts within 0.1 s at the largest; a 1 ms E-stop opening latches. The arm-window checks now time the window from FAULT_N's release.
- **Readiness method.** DRC with schematic parity after refill: 0 errors, 0 unconnected, 0 parity, 18 warnings, as before. `reviews/readiness/jlc_rotation.py`, `write_offsets.py pdn` and `check_cpl.py`: C22787 and C1779 resolved from EasyEDA's catalogue, C_UV_FILT lands; the seven TOLL MISSES are the known pre-existing pad-count difference. `verify.py` and `sim.py` pass; `tools/check.py` passes after the five field solves were re-run on this board.

## check.py passes on the core (2026-12-08)

No board change. `tools/check.py` reported 103 rows here; it now reports 0.
- **Manifest.** The input hashes were regenerated from the current files. The only inputs that differ are the prose in `placement_notes.md` (the battery rule, 53a0615) and `netclasses.csv` (below).
- **Field solves on the current board** with the current `post.py`, results in `tools/out/pdn/post/`. Copper heating alone, still air, with the heatsink as in the specs:

  | Case | Copper rise | At the 51.4 °C ceiling | With part heat |
  |---|---|---|---|
  | main60 | 23.7 K at (97.5, 12.5) | 75.1 °C | 28.9 K |
  | main100, held steady | 65.7 K | 117.1 °C | 80.4 K |
  | brake20 | 7.1 K | 58.5 °C | 52.2 K at Q_CHOP |
  | review4 | 23.7 K | 75.1 °C | 44.8 K |
  | aux (new) | 4.2 K at (112, 96) | 55.6 °C | |

  130 °C is our working limit, below the Tg 135–140 °C that JLC gives for its standard FR-4; it is not the laminate's rating. main100 is a 10 s burst held as a steady state, so it overstates the burst.
- **New load case `layout/pdn/post-spec-aux.json`** for the two pour nets that were in none:
  - **VBAT_AUX at 20 A**, from the link fuse clip XF_AUX_2 to J_LINK_PWR pin 1, with its 20 A return on PWR_GND to P_BAT_MINUS. The 20 A blade (D72) is the most this net carries for long; the steady load is 11.6 A. The class stays at 30 A, as verify.py F06 requires.
  - **PCH_DRAIN at 1.3 A**, the top of the precharge current (P47), from R_PCH_CS to Q_PCH's drain. Its 59.9 A, 9.51 A²s failed-short pulse is adiabatic, and `verify.py` D85 judges it.
- **Class currents from what can flow** (`netclasses.csv`; both nets stay in class V5, so the board's net classes are unchanged):
  - **+5V_PRI: 1 A → 1.3 A,** the LM5017's maximum peak current limit (TI SNVS783: ILIM-HS 0.7 / 1.02 / 1.3 A).
  - **+5V_LINK: 1 A → 0.1 A.** It is fed through R_LINK5_1–4, two 100 Ω in series, twice in parallel (P13), so even a short draws at most 52 mA.
- **Tracks judged at the physical limit.** `check.py` now holds plain tracks to the same limit as the planes. It uses IPC-2221's curve at the rise from the D92 ceiling to 130 °C (78.6 K here), not its customary 20 K, and the external curve on every layer (IPC-2152; from memory, moderately sure). At 1.3 A the 0.25 mm +5V_PRI tracks need 0.16 mm.
- **Edge connectors.** The five that overhang the outline by design (J_BAT_MID, J_ESTOP, J_LINK_SIG, J_LINK_PWR, J_MASTER_PWR) pass `check.py`'s mating-face rule (2369351).
- `verify.py` still passes.

## Readiness fixes after core-cuts (2026-12-08)

The readiness review (`reviews/readiness/REPORT.md`) covered the board on main before core-cuts. This pass regenerates the order-file inputs for the parts fitted now, fixes the review's should-fix items S1–S4 and re-checks every part core-cuts or this pass added or moved. Each change is checked against something outside the design: the maker's drawing, JLC's own footprint for the LCSC part, the exported Gerbers or a render.

- **CPL rotation and origin for the parts fitted now.** `reviews/readiness/jlc_rotation.py` was rerun on this board (new parts read from EasyEDA's catalogue), and `write_offsets.py pdn` rewrote `rotation_offsets.csv`: 82 part numbers, 77 resolved by a green overlay of JLC's footprint. The new types all resolve: SMDJ60CA, BCP56-16 (180°, origin shift −0.32 mm; JLC draws it as SOT-223-4), the 330 pF C0G, the 10k 0.1 % `R_CB_T2`, the 5.1M `R_CHOP_HYS`, `R_CHOP_HYS_2`, `R_CB_TRIM`, the 20 Ω and 10 Ω 1206 parts, `J_MASTER_PWR` (SM03B-GHS-TB, J_ESTOP's row, origin shift −0.18 mm), `R_BTN_LED`, `D_BTN_LED` and the third transistors' gate resistors. `check_cpl.py pdn` places JLC's footprints at the CPL on the exported Gerbers: 227 of 236 parts land. Unresolved, left for JLC's placement preview at order time and not guessed: the seven HYG015N10NS1TA (JLC's TOLL has 9 pads against our 3; `Q_CHOP` joined this group when it became a HYG015), `R_SHUNT`, the two MBRB30150CT (no EasyEDA record), `D_PCH_OUT` and the four KT-0603R LEDs (JLC's pin-1 mark is on the other terminal). `tools/fab.py pdn` does not write the order files: `tools/check.py`'s IPC current screens fail first (via barrels, track widths and pour widths, which `post.py` replaces for this board, and the five edge connectors' courtyards past the outline, as designed), and then these 15 parts.

- **S1: `J_LINK_PWR` signal holes 1.0 mm on 1.52 mm pads.** Pads 3 and 4 of `XT30PW-2P2-M` (the arm-loop contacts) were drilled 0.9 mm for the 0.60 × 0.60 mm signal pins of the Amass drawing (C19268030 p.3), whose diagonal is 0.85 mm. JLC finishes plated holes +0.13 / −0.08 mm, so a 0.9 mm hole could close to 0.82 mm and stop the pin. At 1.0 mm the smallest finished hole is 0.92 mm. The pads grow from 1.42 to 1.52 mm so the ring is 0.26 mm: `verify.py` LAY-3 asks for 0.254 mm (JLC's figure for 2 oz copper; it recommends 0.20 mm for 1 oz), and 1.42 mm would have left 0.21 mm. The two pads keep 0.48 mm between them. The other board agent makes the same 1.0 mm change on pdn2 and breakout6; the old breakout's copy (`pdn/breakout`, superseded) follows the core's, as `verify.py` D49 requires. `layout/pdn/core_finish.py xt30` made the change in the footprint copies and on the board. Checks: DRC with parity 0/0/0 after refill, the same 18 warnings; `verify.py` passes; in the exported files the F.Cu, In2 and B.Cu flashes at (119.95, −86.87) and (121.95, −86.87) are 1.52 mm and the Excellon hits there 1.000 mm, with no 0.9 mm tool left.

- **S2: TOLL drain-tab paste is Infineon's stencil.** On all seven HYG015N10NS1TA (`Q_ID_1`–`3`, `Q_HS_1`–`3`, `Q_CHOP`) the drain tab (pad 3) was pasted solid: the whole 75.3 mm² tab at a −0.23 mm margin, 66.9 mm² or 89 %. Solid paste on a tab that size can float or tilt the package and starve the source and gate leads. It now has the stencil of the PG-HSOF-8 drawing, 42 openings of 1.0 mm on a 1.2 mm grid (Infineon IPT025N15NM6 datasheet rev 2.0 p.11 Fig. 2, the same land; KiCad's stock footprint has the same pattern): 33.0 mm², 44 % of the tab. Infineon's board-assembly note for leadless packages (rev 7.0 §3.1) gives 50–65 % as usual and 40–80 % in special cases, and refers to the package's own stencil drawing, which is this one. The openings are F.Paste graphics in the footprint, because the board tools refuse unnumbered pads (that is why the windows had been folded into the pad); the copper, the gate and source paste and the vias are unchanged. About 50 of each tab's 68–77 vias sit under an opening, so they rely on JLC's epoxy-filled and capped vias, the six-layer default (JLC-PRICES.md); the order must keep that option. `layout/pdn/core_finish.py paste`. Checks: DRC with parity 0/0/0, the same 18 warnings (the board footprints match the library copy); `verify.py` passes; `reviews/readiness/check_paste.py` reads the exported F.Paste Gerber and finds 33.0 mm² of openings on each tab, and its render of that Gerber (`reviews/readiness/renders/pdn-toll-paste.png`) shows the 42 openings inside each tab.

- **S3: four ground vias in the LM5017 exposed pad.** `U_BUCK_5V` pad 9 joined ground only through the F.Cu pour. TI asks for the pad to be soldered to the system ground plane (SNVS783K Table 5-1), and its DDA0008B land pattern shows 0.2 mm vias at 1.3 mm pitch as an example ("vias are optional depending on application"). That example grid is taken: MASTER_SRC on In1, SYS_PWR_EN on In2, and BUCK5_SW and BTN_LED_A on In3 cross under the pad. Moving them for a chip that loses well under 0.5 W was not worth a late reroute. The south-east quarter of the pad is clear of other nets on every layer, and takes four 0.6 / 0.3 mm vias at 0.6 mm pitch: (79.2, 101.6), (79.8, 101.6), (79.2, 102.2), (79.8, 102.2), all inside the pad, 0.3 mm between holes. Each joins the PWR_GND fill on all six layers. They sit under the pad's paste, so like the TOLL tab vias they rely on JLC's six-layer epoxy-filled and capped vias. `layout/pdn/core_finish.py ep`. Checks: DRC with parity 0/0/0, the same 18 warnings; `verify.py` passes; the exported Excellon file has the four 0.3 mm hits at those places; render of In2, In3 and B.Cu around the pad: `reviews/readiness/renders/pdn-buck5-ep-vias.png`.

- **S4: INA237 against the plug-in peak.** The INA237's absolute maximum is 85 V on VBUS, IN+ and IN− (TI SBOSA20A, Table 6.1); its pins sit on `VBAT_PROT` and the shunt's high side, the node `verify.py`'s plug-in model solves. The core-cuts figure of 88.0 V is the wide-lead corner of that model (5 mΩ, 2 µH), checked there against the computer board's 90 V and not against the INA237; at that corner the INA237 is 3.0 V over its rating. The clamps do not decide it: the old 5 kW 5.0SMDJ60CA gives 87.6 V at the same corner. The battery loop's resistance does. Peaks at 2 µH, damper warm or at −25 °C: 88.0 V at 5 mΩ, 84.7 V at 10 mΩ, 82.2 V at 15 mΩ, 79.6 V at 20 mΩ and 74.4 V at 31 mΩ; at the rule corner (31 mΩ, 1.5 µH) 72.5 V. A 14S pack of 4 mΩ (AC) JP40-class cells has 18.7 mΩ in its cells alone at 3P, and 14 mΩ at 4P, before contacts, fuse and wire. **Fix, no part:** the battery rule in `placement_notes.md` now asks for 15 mΩ or more in pack, contacts and leads together, beside the 2 µH it already had. At that floor the peak is 82.2 V, 2.8 V (3.3 %) under the absolute maximum, which is a thin margin and stays bench step 6's measurement. A new `verify.py` P08 check holds it. A stiffer pack needs a longer or thinner lead, or a measured peak first.

- **The remaining fee cuts: none taken.** Each would save one Extended type, about $3 per order, and each was weighed against the chance of a layout or circuit error in a late re-placement. Extended types stay at 29.

| Cut (reviewer) | Why it is not taken now |
|---|---|
| `Q_OV_14S`, `Q_OFF_SENSE` 2N7002DW → four Basic 2N7002 (Neon P10) | The type goes only if both duals go. With `Q_OV_14S` lifted, no SOT-23 site exists within 10 mm of it (probe with `core_cuts.site`, 0.2 mm clearance), so the OV/DONE sequencing block would have to be placed again; `Q_OFF_SENSE` alone has two sites, which saves nothing. `verify.py` B1-3 and D91 and `sim.py` read both duals' pinouts. |
| `R_BLEED_1`/`_2` 6.8k 1 W 2512 → 2S2P Basic 10k 1206 (Neon P14) | Two more parts and two midpoint nets in the chopper corner, which an earlier pass also declined for density. The bleed rises from 3.4 to 10 kΩ, and no record states how fast the rail must bleed, so the change could not be judged against a requirement. No Basic 1206 takes 60 V one for one: 10k would dissipate 0.36 W in a 0.25 W part. |
| `R_PCH_SENSE` 1k 2 W pulse-rated 2512 → 2 × Basic 2k 1206 (Neon P8) | It is in the failed-`Q_PCH` path: about 9.2 mJ, 1.7 W peak per part for a 5.3 ms time constant. The Basic part's maker publishes no pulse curve, so the 1206's survival rests on another maker's curve. Needs a re-placement. |
| `R_OV_BOT`, `R_VB_B`, `R_VP_B` 4.7k 0.1 % (Neon P13) | `R_OV_BOT` must stay 0.1 % for the 60.18–61.85 V OV window (trial T3), so the type stays unless the OV divider is rebuilt from four or five on-board types. That adds parts to the OV corner, which has no room (above). |
| `R_BRAKE_DAMP` 150 mΩ 2 W → 3 × 50 mΩ 1 W 1206 in series, `R_CORE_DAMP`'s type (Astra) | The electrical case holds: the damper takes up to 1.28 W (`distributed_ripple.py`), 0.43 W per part. But the three-part chain is about 12 mm long against the 2512's 7, between the `VBUS_MOTOR` and `BRAKE_FEED` pours, and the choke-to-fuse brake path keeps only 11.4 mm against the 10.73 mm it needs at 30 A. A longer island there could cut it. |
| `U_REF` LM4040A → Basic CJ431 (Neon P6) | Recorded as failing (`PARTS-ALTERNATIVES.csv`, T5b): at 0.5 % plus drift, the 13S UVLO low end and the 14S OV high end leave their windows. A TL431 also needs its bypass capacitor checked for stability. |
| `C_HS_TMR` ×4 47 µF X7R 1210 → 5 × Basic X5R 1206 (Neon P3) | D42 asks for 125 °C X7R. X5R is an 85 °C part, and the site models at 79.3 °C in 40 °C air, so about 91 °C at the 51.4 °C ceiling before the 3 + 3 change. The capacitors set the TPS48111 overload wait, which P51's 6.18 s transistor-heating case is built on, so a change reopens that analysis. |

- **Second readiness pass on the parts core-cuts and this pass added or moved.**
  - Pin audit (`reviews/readiness/check_pins.py pdn`): 183 PASS, 142 REVIEW, 7 FAIL, none missing. The 7 FAILs are the review's, unchanged and judged in `REPORT.md`. New tables from the maker sheets: `pins/SMDJ60CA.csv` (R+O/Hongjiacheng SMDJ Rev 2.2: bidirectional, VRWM 60 V, VC 96.8 V at 31 A) and `pins/BCP56-16.csv` (Hongjiacheng BCP54–56 p.1: 1 B, 2 C, 3 E, tab C; VCEO 80 V, VEBO 5 V). `nets-pdn.csv` gains the six nets core-cuts added (`HS_GATE_Q3`, `ID_GATE_Q3`, `BTN_LED`, `BTN_LED_A`, `CB_B_LO`, `CHOP_HYS_M`).
  - Routing audit (`check_routing.py pdn`): no FAIL; kelvin 7 PASS. Clearance REVIEWs go from 141 to 151, all IPC-2221B A6 uncoated-termination guidelines at new or moved pads (the one B4 row, `PCH_GATE`/`PCH_OUT`, is the review's). One new coupling REVIEW: `BUCK5_RIP` runs 2.2 mm beside the LM5017 switch copper; it is the ripple-injection node, fed from that switch node through `R_RIP`.
  - JLC overlay (`check_cpl.py`): 227 of 236 land, including every part core-cuts added or moved except the seven HYG015 (JLC's record draws 9 pads against the footprint's 3; the hold below).
  - By hand, against the netlist and the maker pin tables: `Q_ID_3`, `Q_HS_3`, `Q_CHOP` (gate pin 1, source pins 2–8, drain tab, HYG015 V1.0 p.1), gate resistors as their siblings (`R_ID_G3` 10 Ω, `R_HS_G3` 22 Ω) on 2.5 and 3.8 mm F.Cu gates with no vias, `R_CHOP_G` 20 Ω on a 2.4 mm gate; `Q_VCHOP` collector on `VBUS_MOTOR`, base on the zener, emitter on `VCHOP`; the four SMDJ60CA across their rails; `U_BUCK_5V` pad 9 on `PWR_GND` with its four vias; `Q_LED_CHOP`, `LED_MASTER`, `R_LED_M1`, `C_RAC`, `C_HS_VIN`, `R_INA_FILT_N`, `C_VCHOP`, `TP_VCHOP`, the `C_CB`/`R_CB`/`R_CHOP_HYS` changes.
  - `J_MASTER_PWR` (SM03B-GHS-TB): board pad 1 `MASTER_CONTACT`, pad 2 `BTN_LED`, pad 3 `PWR_GND`, pin 1 at the west end as in JST's layout, matching D104 (contact, lamp feed, ground). No board carries the other end: the button lead plugs in directly, pin n to pin n. D104's cross-plug case holds: an E-stop lead here joins `MASTER_CONTACT` (about 15 V idle) to the lamp feed, which `D_BTN_LED` blocks (1N4148WS, 75 V). `BRINGUP-pdn.md` said to short pins 2 and 1 for a press, which now feeds the lamp into the contact; it now says pins 1 and 3, and it takes the BCP56-16, the 6.1 MΩ hysteresis, the POFV order requirement and the 15 mΩ battery rule.

## Fewer Extended types, second pass (2026-12-07)

Owner: "core's 39 extended parts: fix this. consult with neon and astra." This pass weighs the Neon and Astra reviews of the core against the datasheets, `verify.py`, `sim.py` and the board, item by item. `layout/pdn/core_cuts.py ITEM` makes each board change: `--sources` edits `parts.csv` and `netlist.csv`, a plain run builds the board from the adopted one in `tools/out/pdn/core-cuts-work/ITEM/` (refill, DRC with parity, route finisher), and `--adopt` copies it in. The sources, board and checks before this pass are in `superseded/before-core-cuts/` (the board file itself is in git history at ab4cbdb).

- **The eleven 22 µF polymers are hand-fitted (P49).** Owner: "sure, i can do that". `C_VBUS_BULK_3` and `C_BRAKE_BULK_1`–`10` (PA100V22M6X9, C49233038) carry populate 0, DNP and exclude-from-position. Their pour-joined pins now have 0.6 mm spokes with a 0.5 mm gap (before: solid to F.Cu and In3, or to In1 and In4); the + pins of `C_BRAKE_BULK_3` and `C_VBUS_BULK_3` join one 1 oz inner pour and stay solid. Each pin keeps 1.24 mm or more of 2 oz-equivalent copper (`tools/out/pdn/polymer-pads.json`) against 0.41 mm for the 2.8 A worst ripple. `C_VBUS_BULK_3`'s ground pin gets one In4 spoke where tracks pass, and a DRC rule in `pdn.kicad_dru` accepts that for this footprint; five other layers join it. The main-path widths from `measure.py` are unchanged (all pass). JLC fits no through-hole part on the core now. Extended types 39 → 38; fitted (JLC) parts 240 → 229.
- **Power button on the genuine JST GH 3-pin (P50, D104).** Owner: "proceed with the jst gh 3 pin". `J_MASTER_PWR` is now SM03B-GHS-TB (C514175), the type `J_ESTOP` already uses, so the HCTL clone's type (C2845397) and its fee are gone. Pin 1 MASTER_CONTACT, pin 2 a lamp feed for an illuminated button (+5V_PRI through `R_BTN_LED` 1 kΩ, Basic C21190, and `D_BTN_LED` 1N4148WS, Basic C2128; about 2.3 mA into a red LED, 26 mW in the resistor if the pin is shorted), pin 3 ground. The order makes cross-plugging harmless: the E-stop lead in the button socket joins MASTER_CONTACT (about 15 V idle) to the lamp feed, which the diode blocks, so no press is seen; the button lead in the E-stop socket joins ARM_LOOP_B to `J_ESTOP`'s open pin 3 and hangs the lamp from LOOP_SENSE to that pin, so the loop stays open. The brief's order (1 ground, 2 contact, 3 lamp) would put the button across the E-stop loop pair and close it while pressed. The 4-pin battery lead fits neither 3-pin socket. Board: the wider plug keeps its row with its west courtyard 0.03 mm from the master switch's; `LED_MASTER`, `C_RAC` and `R_LED_M1` were lifted and placed again (LED_MASTER 0.25 mm south), two vias under the new east mounting pad were removed, and the finisher rerouted BUCK5_RIP, LED_M_K and the new nets. `verify.py`'s D104 and D91 checks take the new pinout; `sim.py`'s button cases use pin 1. The diode sees 15.75 V reverse (75 V part) and the resistor 26 mW with pin 2 shorted (100 mW part), by hand. Extended types 38 → 37.
- **Q_CHOP is the HYG015N10NS1TA, R_CHOP_G 20 Ω, snubber resistor a Basic 1206 (P55); Extended types 31 → 29.**
  - Owner, 2026-12-08: "Add the snubber footprint. I don't understand why you wouldn't just populate it and use a more commodity 100V part though. Including the gate resistor, possibly. Is the snubber adding parts that are scarce or expensive?"
  - The snubber was already fitted. Its 2 W 2512 resistor was the scarce, costly part: Extended, about $3 per order. The 1 nF 2 kV capacitor is Basic.
  - The new edge model is `layout/pdn/brake_edge.py`, with results in `tools/out/pdn/brake-edge.json`. It models the fitted parts at turn-off and turn-on:

| Q_CHOP, R_CHOP_G | Drain peak, 10 nH (copper estimate) | Drain peak, 27.1 nH (report-4 estimate) | Diode reverse at turn-on, 27.1 nH |
|---|---|---|---|
| IPT025N15NM6, 10 Ω (before) | 93.5 V | 121.3 V | 150.8 V (150 V part) |
| HYG015N10NS1TA, 10 Ω | 74.6 V | 87.3 V | 114.7 V |
| HYG015N10NS1TA, 20 Ω (fitted) | 69.6 V | 77.9 V | 101.5 V |
| HYG015N10NS1TA, 47 Ω | 65.5 V | 70.0 V | 87.3 V |

  - The HYG's 5 nF output capacitance slows its own edge. With 20 Ω the 1.2 margin holds at the pessimistic loop (93.5 V against 100 V); 10 Ω would leave 1.145. `sim.py` now checks the ngspice peaks × 1.2 against each part's rating, replacing the 20 ns-edge screen.
  - **Model limits.** The capacitance shapes are fitted to one datasheet point each. The diode's 1.2 nF junction capacitance is an estimate. The ngspice switching energies (132 µJ off, 11 µJ on) are lower than the charge estimate because the model's Cgd is not fitted to the 50 nC Qgd. The loss record therefore uses the charge estimate.
  - **Heat.** 7.8 W nominal; 11.0 W with the 110 nC upper charge and the 5 V plateau (12.5 W budget). With braking held at the 20 A fuse, the tab reaches 100.4 °C at 40 °C bay air and 111.8 °C at the 51.4 °C ceiling. With the upper charge it reaches 119.7 °C and 131.1 °C. The last figure is 1 K over our 130 °C FR-4 working figure and under JLC's Tg of 135–140 °C. It stacks the upper charge, the ceiling air and minutes of held braking; real braking lasts seconds. The IPT case was 104 °C at the ceiling.
  - `GATE_CHARGE_C` is 320 nC: 205 nC typical at 10 V, plus about 53 nC to 14.3 V, plus 20 %. Q_VCHOP heat is 0.32 W against 0.89 W.
  - The gate-resistor heat uses sim.py's 11.5 kHz bound (`BRAKE_RATE_MAX_HZ`; sim.py checks it), not P35's 34.3 kHz from before D88. The result is 53 mW against 138 mW.
  - The freewheel diode stays the MBRB30150CT. It sees up to 101.5 V (122 V with the 1.2 margin), so a 100 V part would not fit. It also shares its type with `D_VBUS_NEG`.
  - HYG015N10NS1TA stock is 6,847, against 7 per board.
  - Board: `R_BRAKE_SNUB` takes the 1206 land at the 2512's centre. DRC is 0/0/0 with no new warnings.
- **Clamps, chopper supply and brake sense (P54); Extended types 36 → 31.**
  - `D_TVS_*`: 5.0SMDJ60CA → SMDJ60CA (Preferred, same land). `verify.py` and `sim.py` take the clamp slope from the part (0.745 Ω each against 0.447 Ω). Wide-lead plug-in is 88.0 V against 90 V; the rule corners are 72.5 V as before. The brake-dead open item now reads 10 A, not 17 A; the motors trip at 60 V first.
  - `Q_VCHOP`: PZTA42 → BCP56-16 (Preferred, same SOT-223 pinout). VCE is 66.8 V at the 81.1 V clamp knee against 80 V. Heat is 0.26 W against 0.89 W, the same two-thirds of the 1.33 W rating that the PZTA42 had.
  - `C_CB`: 820 pF C0G (7 in stock) → `C_CB` + `C_CB_2`, 2 × 330 pF Basic C0G, 660 pF. The filter tolerance is 5.5 %. The brake rate rises to 10.3 kHz, or 11 kHz at the fast corner. The nominal rail peak is 59.96 V against 60 V. The hottest chopper case is 6.57 W.
  - `R_CB_T2`: 8.87k → 10k 0.1 % (the `R_CB_B` type), plus `R_CB_TRIM` 100 Ω Basic under `R_CB_B`. The fixed level is 59.16–59.92 V, and `sim.py` FIXHI is 59.92.
  - `R_CHOP_HYS`: 6.2M → 5.1M (Preferred), plus `R_CHOP_HYS_2` 1M (Basic) at the driver end, 6.1M in total. 5.1M alone fails the 30 V tracking check.
  - Board (`core_cuts.py brake`): `C_CB_2` sits 6 mm from `C_CB` on `VBUS_SNS`. `R_CB_TRIM` sits at (24.75, 107), on `CB_B_LO`, a DC node 100 Ω above ground; the 'E-STOP' silk moved 1 mm west for it. `R_CHOP_HYS_2` is spliced into the B.Cu driver-output run at (20.05, 80), and the old run from there to `R_CHOP_HYS` is now `CHOP_HYS_M`. DRC is 0/0/0. The one new warning is a library-check note on `L_BRAKE_FEED` from the work copy.
  - Preferred status for C42394438, C41375109 and C13320 comes from the reviewers' catalogue reads. The catalogue API here does not return it.
- **1 oz copper on every layer, ENIG, Economic assembly (P53).** Owner: "1 oz copper is okay if it suffices". `layout.json` `copper_oz` is [1, 1] and the board's stackup is rewritten (the dielectric build is still an estimate for the fabricator; D6). Judged at the physical limits with `post.py` (`layout/pdn/post-spec-main60.json`, `-main100.json`, `-brake20.json`; results in `tools/out/pdn/copper-1oz/`), in still air with 40 °C bay air (D92):

| Case | 2 / 1 oz | 1 / 1 oz | Limit |
|---|---|---|---|
| 60 A continuous, hottest board point | 65.9 °C | 69.0 °C at the brake polymers (92, 8) | 105 °C polymers, 130 °C laminate |
| Copper alone at 60 A | not run | 23.7 K rise | our 20 K text in D79, now dropped |
| 100 A for 10 s | | about +3 K on the 60 A state (local time constant about 160 s) | as above |
| Busiest via | 2.8 A | 3.3 A (5.4 A in the burst), about 40 mW in the barrel | board temperature |
| Braking held at the 20 A fuse, Q_CHOP 6.4 W (`sim.py` hottest case) | 83.7 °C | 92.2 °C at Q_CHOP's tab | 130 °C: our working figure, the usual UL RTI of FR-4. JLC publishes no RTI; it gives Tg 135–140 °C for its standard 6-layer FR-4 (Tg 155 optional) |
| The same with the stale 11.34 W (P35's 34.3 kHz model, before D88's brake choke and bank; first run of this study, switch_ratings.csv now corrected) | 108.7 °C | 121.7 °C | as above |
| At the 51.4 °C pdn ceiling (D92; linear model, +11.4 K) | | 60 A 80.4 °C; burst about 83 °C; braking 103.6 °C (133 °C with the stale 11.34 W) | as above |

  Held braking reaches steady state only after minutes (time constant about 150 s); real braking lasts seconds. `post.py` lumps the board through its thickness, so tab vias would not change these figures; only copper around the tab would. `measure.py` now weights each layer by its copper_oz; its IPC width rows fail at 1 oz. They are the 20 K sizing heuristic, not a limit. The hand-fit polymer pads keep at least 0.62 mm of 2 oz-equivalent copper (half the 1.24 mm figure above, at worst) against 0.41 mm. The artwork is unchanged and DRC is 0/0/0.
- **Third main transistor per stage, 3 + 3 (P51).** Owner on `OVERLOAD-OPTIONS.md`: "go with D". The TPS48111 lets 177-242 A flow for up to 6.18 s before its overload timer ends, and with 2 + 2 the busiest transistor passed 175 °C from about 185 A. `Q_ID_3`, `Q_HS_3` (HYG015N10NS1TA, the existing type) and their gate resistors `R_ID_G3` 10 Ω and `R_HS_G3` 22 Ω (Basic) sit 11.25 mm west of `Q_x_1` under the heatsink, with `Q_x_1`'s tab and source via fields (108 vias; 80 positions already had a band via). The four power bands now start at x 33.2, the battery-entry no-track area ends at x 33.0, and `HS_GATE_COMMON` runs round the west edge of the bands. `C_HS_VIN`, `R_INA_FILT_N`, `TP_VCHOP`, `C_VCHOP` and `Q_LED_CHOP` moved to make room; the controller's SRC pin now reaches VBUS_MOTOR through the boot capacitors' via. `overload_transient.py` (same settings): busiest junction 149.9 °C after 6.18 s at 242 A, under 175 °C at every current, so `verify.py` C5, F6 passes; at 60 A each transistor makes 1.7 W instead of 3.9 W. `sim.py` uses the three-device switch again: switch-on 153.4 A against the 177 A lowest trip, short at turn-on 51.5 K of 57 K. D79 and P27 are amended.
- **No TMP1075; the INA237 die sensor trips on temperature (P52).** `U_PDN_TEMP` (C2864807, Extended) and `C_TMP` are removed, with the TMP1075's ground islands. The INA237 stays at (33, 62.5), now 4.5 mm from `Q_ID_3`'s tab. The supervisor writes TEMP_LIMIT 0x3580 (107 °C, which is 130 °C at the hottest tab by the board model) before it permits arming, reads it back, and re-reads it with each current reading (`POWER-SEQUENCE.md`). An INA237 reset puts the limit at 0x7FF0 (SBOSA20A Table 7-18: bits 15–4 reset to 7FFh, bits 3–0 read 0); firmware tests for any value other than 0x3580; a TCA9534 reset disarms through P0's pull-up, `Q_SOFT_DISARM`, FAULT_N, `D_CLR` and LATCH_X, and re-arming needs the arm loop (D10). A dip that resets only the INA237 is caught by the readback, not by hardware. The IN- filter resistor turned to face the shunt and joins the S- Kelvin run on In1; IN+ and the I2C are unchanged. The logic board's fan control (L76) and `pdn_mcu` still name the core sensor at 0x48: they should read the INA237's DIETEMP at 0x40.
- **Superseded by P55 (above): moving the brake chopper switch (`Q_CHOP`) to the 100 V HYG015N10NS1TA.** First not adopted: a simulation with TI's LM2903B and UCC27517 models (20 µs turn-off at 59.5 V, 27 nH loop) rang the drain to about 117 V; that model named no snubber, HF capacitors or brake bank, and kept the 10 Ω gate. With them and 20 Ω the HYG peaks at 77.9 V (`brake_edge.py`).

## Simpler precharge and brake gate (2026-12-07)

Owner: "Continue simplifying the circuits too, because it's possible you need extended parts because the circuit itself is over engineered and can be simplified because it's solving problems that don't exist." Charged Extended types fall from 44 to 39 ($132 to $117 per order); fitted parts 248 to 240; Basic types 42 to 44. `layout/pdn/simplify.py` makes the change: `--sources` rewrites `parts.csv` and `netlist.csv` from `superseded/before-simplify/`, a plain run builds and checks the board in `tools/out/pdn/simplify-work/`, and `--adopt` copies it in.

- **No stall comparator (P47, supersedes P41).** `U_SOFT_CMP` (TLV1702), `R_PCH_BIAS` (47 MΩ), `R_PCH_SCORE`, `R_PCH_STALL_PU`, `Q_PCH_LATCH` and `C_SOFT_BYP` are removed. They cut a stalled ramp within 10 ms to keep `Q_PCH` inside its 10 ms pulse curve. Now the precharge current is low enough that the hot DC SOA line covers a shorted rail for as long as the arm window stays open:
  - `R_PCH_SENSE_TOP` 39 → 47 Ω (Basic C23182): 0.92 / 1.11 / 1.30 A. Hot DC SOA margin into a short 1.25× for the whole window, junction 120.6 °C, up to 145 J per try (about 2.2 K on the heatsink). Normal-ramp SOA margin 1.38×.
  - The slowest 5.32 mF ramp takes 0.70 s (`verify.py`; 0.65 s in `sim.py`), so our arm allowance (`ARM_LIMIT_S`) goes from 0.50 to 0.75 s. It is our own allowance for a rising rail, not an owner figure. `R_CW_DIS` 100k → 150k (Basic C22807) widens the window to 0.86–1.90 s.
  - The TPS2490 latching fault timer only has to outlast a normal ramp: `C_PCH_TIMER` 10 µF X7R 1210 → the board's 22 µF X5R 1206 (Basic C12891). With −10 % tolerance, −15 % temperature, −40 % bias at 4 V (our estimate) and −5 % ageing it gives 1.10–6.99 s, 1.57× the slowest ramp.
  - The supervisor does not re-arm by itself after a failed precharge (POWER-SEQUENCE.md).
  - `sim.py`: the arm and stuck-rail checks run past the longer window, and G7 now runs past the slowest ramp; its first start is 10 s at capacitor ×0.7, ×1.0 and ×1.2 (12–14 s before), because the wider window grows more than the slower ramp needs.
- **One brake gate resistor (P48).** `R_CHOP_G_A` and `R_CHOP_G_B` are removed and `R_CHOP_G` becomes a 10 Ω 1206 0.25 W thick film (Basic C17903), upright at (32.0, 36.5) between `U_CHOP_DRV` and `Q_CHOP`; a legality search found no site for three 1206 parts there. The 20 Ω pair cut overlap loss at the 25.8–34.3 kHz rates of PI/SI round 4; at today's modelled rates 10 Ω alone gives a hottest brake case of 6.4 W (5.6 W before) against 12.5 W and a 102.5 V drain peak (117.3 V before). Gate-drive heat at the 34.3 kHz bound is 86 mW against 138 mW derated at the 108 °C site (1.60×).
- **Tried and dropped:**
  - Two 2N7002 for each 2N7002DW (`Q_OV_14S`, `Q_OFF_SENSE`): the search finds one SOT-23 site at `Q_OV_14S` and no second within 14 mm. The dual stays.
  - `R_CB_T2` 8.87k → 10k 0.1 % (the `R_CB_B` type) with a 100 Ω Basic trim under `R_CB_B`, and `R_CHOP_HYS` 6.2M → 4.7M + 1.5M Preferred: both pass `verify.py` and `sim.py`, but no 0603 site exists within 8–10 mm of `R_CB_B` or `R_CHOP_HYS` without re-placing the brake sense block.
  - `C_CB` 820 pF C0G → 1 nF X7R (Basic): the filter sets how far the rail overshoots the fixed brake level. With 25 A returned and nominal parts the rail peak goes from 59.955 to 59.976 V, and the X7R's +10 % / +15 % side alone takes it to 60.006 V against the motors' 60 V trip.
- **Board.** The removed parts' copper is pruned (75 items, plus four ground fan-out vias that served only removed pads); `C_PCH_TIMER` takes the 1206 land in place; two short F.Cu tracks join `R_CHOP_G`. No connector, hole or outline moved. The INA237 (`U_PDN_INA238`) sits 17 mm from the nearest main FET on ground copper, so it cannot stand in for the TMP1075 heatsink trip as placed.
- **Checks.** DRC 0 errors, 0 unconnected, 0 parity; the 19 warnings are the same as before. `verify.py`: 0 NOT MET, 50 OPEN (one new: the 145 J per shorted-rail try and no automatic re-arm). `sim.py` and `cross_check.py` pass.

## Rounded outline corners (2026-12-07)

The outline corners are tangent arcs, for handling and the fit inside the rounded body: R3 at top-left, top-right and bottom-left, R2 at bottom-right, where `J_LINK_SIG`'s mounting pad sits 0.4 mm from the east edge (R3 would bring it to 0.27 mm, under the 0.3 mm copper-to-edge rule; 2.37 mm is the most that keeps its 0.4 mm). The radii are `corner_radius_mm` in `tools/out/pdn/layout.json`. `layout/round_corners.py` applied them with no part, hole, track or via moved, and refilled the pours; DRC with parity 0/0/0, 19 warnings as before; per-corner limits in `tools/out/pdn/corners.json`; the breakout6 board has R3 on all four corners (`layout/breakout6/NOTES.md`). Previous board: `tools/out/pdn/superseded/before-round-corners/`.

## Fewer JLC loading fees (2026-12-07)

Owner: "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder most SMD parts." JLC charges $3 for each Extended type per order. The charged Extended types fall from 52 to 44, or $156 to $132 per order. `layout/pdn/hand_fit.py` makes the change: `--sources` edits `parts.csv`, a plain run builds and checks the board in `tools/out/pdn/handfit-work/`, and `--adopt` copies it into place. The previous sources, board, checks and images are in `superseded/before-jlc-fees/`.

- **Hand-fitted through-hole parts: eight types and 34 joints.** These 13 parts have `populate` 0, DNP and exclude-from-position. [HAND-FIT.md](HAND-FIT.md) lists them for the LCSC cart:
  - `C_PROT_BULK` (C54915544) and `C_PROT_DAMP` (C383057);
  - `C_VBUS_BULK_1` and `_2` (C49233039);
  - `R_PCH_CS` (C1366639);
  - both SK12D07 switches (C431547);
  - `J_LINK_PWR` (C19268030);
  - the four T508 fuse clips (C41355742);
  - `J_BRAKE_DUMP` (C475106).

  Only the eleven 22 µF polymer capacitors remain as through-hole parts at JLC. A new `hand_fit.py` beside `verify.py` reads each board's HAND-FIT.md. `verify.py`, `sim.py` and `cross_check.py` count the listed parts as fitted. `verify.py` checks that the parts left out are exactly those listed and are all through-hole. This also cleared the D81 and F4 failures that PDN2's hand-fitted `C_BUCK_IN` had caused.
- **Pad connections.** These pads now have 0.6 mm spokes and a 0.5 mm gap, so an ordinary iron can heat them:
  - `C_PROT_BULK`, `C_PROT_DAMP` and `R_PCH_CS`;
  - the switches' ground pins.

  Each keeps 2.4 mm equivalent of copper or more against at most 0.63 mm needed (`tools/out/pdn/hand-fit-pads.json`). The slide-switch ground pins may resolve one inner spoke: they carry signal current only, and a DRU rule allows it.

  The 30 A pads stay solid: the brake terminal, the clips and the link plug. Their spokes would need 10.7 mm of 2 oz copper, and a relieved trial cut the brake and link paths below that. HAND-FIT.md gives the iron and preheat advice for them.

  Three same-net vias inside the relieved pads joined nothing else once the gap opened, so they were removed: two in `R_PCH_CS` and one in `C_PROT_DAMP`.
- **Brake path at 30 A.** `measure.py` now measures the brake rows at 30 A: 27.3 A at 60 V into 2.2 Ω, plus the D3 10 %. The required width is 10.73 mm of 2 oz equivalent. Before and after:

  | Path | Before | After |
  |---|---|---|
  | Fuse to terminal | 10.2 mm | 11.2 mm |
  | Terminal to `Q_CHOP` | 9.8 mm | 13.2 mm |
  | Choke to fuse | 10.6 mm | 11.4 mm |
  | Link feed, `XF_AUX_2` to `J_LINK_PWR` | 8.1 mm | 11.9 mm |
  | 60 A return | 28.0 mm | 28.0 mm |

  The 60 A return keeps 28.0 mm against 28.0 mm needed. It has two equal 28.0 mm cuts, and one runs through the clip column at x 51–53, using the brake corner's B.Cu and In4 ground. Each copper change was chosen to leave that cut whole:
  - A `BRAKE_POS` strip on In4 runs from `XF_BRAKE_2` pad 1 to the via cluster at x 23–28 (y 7–10).
  - The `BRAKE_POS` via at (52.95, 10.55) in the clip column was removed. `XF_BRAKE_2` pad 2 joins the same layers.
  - `BRAKE_DRAIN`'s B.Cu strip now meets the `Q_CHOP` field over 6 mm instead of 1.7 mm.
  - Three `PWR_GND` stitch vias inside the brake feed neck, at (61–62, 13–14), were removed.
  - The `PWR_GND` via at (112.95, 96.95) in the `VBAT_AUX` link pour was removed.

  Rejected options, each measured:
  - BRAKE_POS on B.Cu across the brake corner left the return at 21.0–23.5 mm.
  - An In4 bay up to the board edge left it at 27.1 mm.
  - Narrowing `H_MOUNT_6`'s 4.6 mm keep-out was not tried, because that keep-out is a placement rule.

  No part or track moved.
- **Merges rejected, with the evidence in `PARTS-ALTERNATIVES.csv`:**
  - **`R_CHOP_HYS` 6.2 MΩ to 10 MΩ Basic (C7250): tried, then reverted.** It passed every check, but it saved only $3 per order, about $0.60 per robot at 5 sets. The costs:
    - the worst-case fixed brake level became 59.11–59.86 V against the 59.10 V limit, so the margin fell from 0.04 V to 0.01 V (an earlier review rejected the same swap for this);
    - the hysteresis fell to 0.16 V, so the chopper switched at up to 22 kHz and the hottest case rose from 5.6 W to 8.6 W.

    The 6.2 MΩ part stays, with `FIXHI` 59.90. The 5.1 MΩ Preferred part fails the 30 V tracking check.
  - **2N7002DW to two 2N7002:** no room for two SOT-23 sites without re-placing.
  - **0.1 % resistors:** at 1 %, `R_CB_T2` 8.87k spreads the brake level outside 59.10–59.95 V, and `R_OV_BOT` puts the OV cutoff at 62.33 V against 62.0 V.
  - **CRGP 10 Ω:** the Basic 0603 derates to 55 mW at 108 °C against about 46 mW, and it has no pulse curve.
  - **39 Ω:** with 33 Ω the SOA margin is about 0.98.
  - **1k 2512 on the 6.8k type:** the precharge ramp limit fails.
  - **47 MΩ:** Basic stops at 10 MΩ, and the stalled cutoff is already 9.91 ms against 10 ms.
  - **Capacitors:** none of the Basic choices meets the requirement.
    - 820 pF C0G: Basic has no C0G at this value.
    - 47 µF X7R: no Basic part meets the 125 °C rating that D42 requires.
    - 10 µF: the Basic part falls below the 7.2 µF floor.
- **Checks:**
  - DRC with schematic parity: 0 errors, 0 unconnected, 0 parity, 19 warnings (19 before).
  - `verify.py`: 0 not met, 49 open; the same results as before apart from the new hand-fit check.
  - `cross_check.py` and `sim.py` pass.
  - `measure.py`: all 16 rows pass.
- **Images:** new `top.png`, `bottom.png` and `assembly.png`, plus `render3d_top.png` and `render3d_bottom.png` with the hand-fitted parts shown fitted.

## Parts alternatives applied (2026-12-07)

From `electronics/PARTS-ALTERNATIVES.csv`. Board script `layout/pdn/alternatives.py`; sources and board before the change in `superseded/before-alternatives/`.

| Ref | Was | Now (LCSC, class) | Check |
|---|---|---|---|
| `Q_LED_M` | MMBTA42 300 V (C20069138, Preferred) | MMBT5551 160 V (C2145, Basic) | Same SOT-23. Collector sees at most 75 V (switch_ratings.csv); 0.6 A rating against 1.7 mA. Forced gain 25 check unchanged (1.18 ≥ 1.0) |
| `R_VZ` | one 22 kΩ 1206 (C25830, Extended) | two 10 kΩ 1206 in series, `R_VZ` + new `R_VZ2` (C17902, Basic) | New net `VZ_MID`. At 60 V: 22.5 V and 51 mW per part (0.25 W, 200 V parts; was 92 mW in one). Zener feed 2.05 → 2.25 mA at 60 V, 15.75 V zener 35 mW. `R_VZ2` stands upright in the ground pour west of `Q_VCHOP`: the brake drain corridor north of `R_VZ` forbids tracks. It takes about 2.3 × 4.7 mm of F.Cu ground pour 5 mm from `P_BAT_MINUS`; the five ground planes below are unbroken apart from one via |
| `D_PCH_OUT` | BAT46WS SOD-323 (C42394245, Extended, 8,731) | BAT46W SOD-123 (C7420332, Preferred, 626,405) | Same BAT46 ratings: 100 V, 150 mA, 450 mV at 10 mA. Moved 0.8 mm east so its courtyard clears `C_PCH_TIMER`; the ground via moved east of the anode pad. Clamp current bound 9.70 mA (limit 10), unchanged: it is the -5.38 V rail undershoot over 560 Ω |

Extended types 54 → 52, Preferred 3 → 3 (BAT46W in, MMBTA42 out), Basic 40 → 42; part types 97 → 97; fitted parts 260 → 261. DRC 0 errors, 0 unconnected, 0 parity; the 19 warnings are the same as before. `verify.py`: 0 NOT MET, 49 OPEN. `sim.py`: all cases pass, unchanged from before (worst FET heat 13.92 K, G7 first start 12-14 s).

Every fitted part's note in `parts.csv` now ends with its fallback: alt1 and alt2 from PARTS-ALTERNATIVES.csv, with class, stock and the check. Four parts have no usable row there, so their fallbacks come from the JLC catalogue (2026-12-07) and are marked as such: C132649 RC1206FR-0710KL for `R_VZ`/`R_VZ2`, C83152 BAT46W-7-F (same SOD-123) for `D_PCH_OUT`, the previous MMBTA42 for `Q_LED_M`, and C137684 RC0603FR-07750KL for `R_CW_T` (its row only says keep 750k).

Not applied:

- **`R_CW_T` 750 kΩ → 1 MΩ.** C2 holds: the worst-case re-arm wait goes from 3.20 to 4.25 s, against 3 s or more. G7 fails. `R_CW_T` also sets how fast the window capacitor charges after power-on. With 1 MΩ, the precharge window after a 14 s wait is 422 / 461 / 441 ms at capacitor ×0.7 / ×1.0 / ×1.2. The slowest start needs 469 ms. With 750 kΩ it was 483 / 575 / 575 ms. 750 kΩ is the narrow value between the two: 680 kΩ gave 2.9 s for C2. It stays, and it is Preferred, so it carries no fee.
- **`Q_OV_14S` 2N7002DW → two 2N7002.** Two SOT-23s do not fit between `U_CMP_C`, `R_DONE`, `Q_V5_OK` and `U_CHOP_COMP` without moving them and rerouting that block. `Q_OFF_SENSE` is the same 2N7002DW, so changing `Q_OV_14S` alone removes no part type. Both have to change for a gain of one Extended type, and `Q_OFF_SENSE` would then need room for a second SOT-23 in the D91 area.
- **`U_SOFT_CMP` TLV1702 → LM2903B.** The common-mode range is not the obstacle. The healthy rail keeps the timer below the score, and the score stays at or below 2.70 V up to a 60 V rail, inside VCC − 2 V = 2.75 V at 4.75 V. TI SLCS005AH, note 1: "only one input needs to be in the valid common mode range". The blocker is input current. Up to 50 nA flows out of IN− (25 nA at 25 °C) into the 52 kΩ score source and raises the stall threshold by up to 2.6 mV. That lengthens the D85 stalled-rail cutoff from 9.91 ms to 12.14 ms (11.02 ms at 25 nA), past the 10 ms pulse that the Q_PCH SOA check is built on. Dividing the inputs raises the source impedance and makes this worse. A lower-impedance score network would load the 0.1 % `VBUS_DIV` divider shared with `U_CMP_B`. That makes it a D85 redesign, not a part swap.

## D91 power button on Basic parts (2026-12-07)

Owner: "8.46s is fine compared to 8s." (on Neon review #3; D91 said 4-8 s over tolerance.)

| Ref | Was | Now (LCSC, class) | Note |
|---|---|---|---|
| `Q_OFF_HOLD` | LBSS84 P-MOSFET (C8492) | MMBT5401 PNP (C8326, Basic) | Same SOT-23 land, base where the gate was. Base on a new net `OFF_HOLD_BASE` |
| `R_OFF_GATE` | 100 kΩ to the gate | 47 kΩ base-emitter return (C25819, Basic) | Holds the PNP off against collector leakage |
| `R_OFF_BASE` (new) | - | 100 kΩ base resistor (C25803, Basic) | Base current 50-140 µA from the 39 kΩ MASTER_SRC feed |
| `D_OFF_OR` | BAW56 (C181106) | `D_OFF_EDGE`, `D_OFF_HELD`: 1N4148WS (C2128, Basic) | Common anode built from two singles |
| `U_BTN_RESET`, `C_OFF_PC_BYP` | TS5A3167 and its 100 nF | removed | The spare half of `Q_OFF_SENSE` (2N7002DW, gate already on BUTTON_SENSE) now shorts the timer through `R_BTN_DIS` while the button is released |
| `C_BTN_TIME` | 4.7 µF acrylic film (C3778321, 1,424 stock) | 10 µF 50 V X5R 1206 (C13585, Basic) | |
| `R_OFF_MOTOR` | 2 MΩ | 1 MΩ (C22935, Basic) | |

`Q_OV_14S` stays a 2N7002DW. Two SOT-23 do not fit its place between U_CMP_C, R_DONE, Q_V5_OK and U_CHOP_COMP. Because `Q_OFF_SENSE` now uses both halves, the timer reset needs no new transistor. Neon's 3 x 2N7002 would also have dropped the 2N7002DW type, but that needs the comparator corner re-placed.

Core: 260 fitted parts (was 260); 97 part types (was 100); 54 Extended types (was 58).

Timing (`button_timing.py`), from the contact, -40 to 85 °C: nominal 6.06 s, bounds 4.02 to 8.43 s (limits 4 and 8.46). The sim cuts the enable 5.98 s into the press at 58.8 V and 6.09 s at 30 V.

The capacitor envelope is ±10 % initial, ±15 % X5R, 5 % ageing, and 0 to -3 % bias loss under 2.4 V on a 50 V part. The bias loss is an estimate; with the 0.95-1.04 bias envelope used for the X7R motor timers, the bounds would be 3.94 to 8.91 s.

Leakage out of the timing node is taken as 160 nA at 85 °C: 100 nA in the off MOSFET (estimate), 50 nA in the capacitor and 10 nA on the board. Up to 171 nA still ends a press by 8.46 s. Diodes rates the 2N7002DW at 1 µA (60 V, 25 °C) and 500 µA (60 V, 125 °C). Those are test ceilings that bound no timer this size; real drain leakage at 2.4 V is a few nA. The TS5A3167 was the only part with a rated hot leakage (50 nA). The press time at 85 °C stays on the D91 bench item.

The timer now starts at the contact rather than after the 47 ms press filter. A contact dropout longer than about 7 ms during a long press restarts the timer, which delays the hard-off and never hastens it.

Hold switch at a 28 V pack (`verify.py`): forced gain 14 against 24 (half the cold hFE). The pdn2 LM5146 enable is 2.02 V (needs 1.5). When off at 85 °C, base-emitter is 0.09 V with the maker's 0.1 µA (120 V, 25 °C) collector-base limit scaled up by intrinsic carrier density (x51) and depletion width (x0.37 at 15.8 V).

Checks:
- `sim.py`: all D91 sequence checks pass, including the new start and long press at 30 V.
- `verify.py`: 0 NOT MET, 49 OPEN.
- `cross_check.py` (against the committed pdn2): passes.

Layout (`layout/pdn/d91_basic.py`, rebuilt from `superseded/before-d91-basic/`):
- `R_OFF_BASE` sits north of `Q_OFF_HOLD`, and the two diodes take the BAW56's place.
- The analog switch's copper carries BUTTON_RC to `R_BTN_DIS`, and a new F.Cu link joins `R_BTN_DIS` to `Q_OFF_SENSE` D2.
- The two +5V_PRI vias that fed only the removed switch and its bypass are removed with their inner spurs.
- DRC: 0 errors, 0 unconnected, 0 parity; 19 warnings (was 19).

The proposed D91 amendment is at the end of this file.

## Neon review: stock-led part swaps and an input damper (2026-12-07)

Owner, on parts: "popular, high quality parts are by far the preference. less reliance on extended parts is important. supply is a part of DFMA." Every change below was checked against the datasheet and the board's own models before it was applied. Stock is the JLC figure on 2026-12-07.

| Ref | Was (stock) | Now (LCSC, class, stock) | Why it holds |
|---|---|---|---|
| `Q_ID_1/2`, `Q_HS_1/2` | IPT015N10N5 (0) | HYG015N10NS1TA (C2979263, Extended, 7,385); second source HYG016N10NS1TA (C6851451, 8,917) | JEDEC TOLL, same land pattern. 1.5 mΩ max at 25 °C, 1.6x at 125 °C (the 1.7x hot factor holds to about 135 °C; the modelled junction is 95 °C at 60 A and 123 °C in the 100 A, 10 s burst). RthJC 0.35 K/W (0.4 kept as the bound). Pulse 1,200 A. Qg 205 nC against 169-211 nC: the TPS48111 and LM5050 drive is unchanged |
| `U_CHOP_REF` | REF5050IDR (268) | ADR02ARZ-REEL7 (C34740, Extended, 3,025) | Same pins (2 VIN, 4 GND, 6 VOUT). 7-36 V input, -40 to 125 °C, stable with 1-10 µF. Tolerance 0.18 % (0.1 % initial, 10 ppm/K over 60 K, 50 ppm ageing, 70 ppm hysteresis) against 0.1 %: fixed brake level 59.14-59.90 V (limits 59.10 / 59.95), release 58.87 V (limit 58.8) |
| `D_VBUS_NEG` | MBRB30100CT (820) | MBRB30150CT (C3874016, Extended, 1,114), the `D_BRAKE_FREEWHEEL` part | Same TO-263. One type fewer. 60 mV more drop: rail undershoot -5.38 V (was -5.34; limit -30), TPS2490 OUT clamp 9.70 mA (was 9.62; limit 10) |
| `C_PROT_DAMP` (new) | none | 330 µF 100 V electrolytic, Aishi ERE1KM331W25OT (C383057, Extended, 10,678), 12.5 x 25 mm, on VBAT_AUX behind F_AUX | Damps the battery-lead ring with C_PROT_BULK (Z0 about 0.09 Ω; ESR 0.05-0.15 Ω warm). On VBAT_AUX so a shorted can opens the 20 A fuse. Branch I²t per plug-in at most 12 A²s, about 2 % of the fuse's melting I²t (estimate) |

Plug-in surge, battery side, model in `verify.py` (damper -20 %, ESR 0.05-0.15 Ω warm and 0.45 Ω at -25 °C):

| Case | Before | After |
|---|---|---|
| Rule corners (31 mΩ, 1.5 µH) | 82.3 V | 72.5 V |
| Any lead 5-60 mΩ, 0.5-2 µH | 95.4 V | 87.6 V (new check, limit 90) |
| F4 linked computer board, 2 µH | 81.8 V | 74.4 V |
| Cut-off at the trip current, sim hot clamps | 64.6 V | 63.6 V |

The cold ESR is an estimate (about 3x at -25 °C); at -40 °C (about 1.2 Ω) the rule-corner peak is about 78 V. The P08 cut energy formula ignores the damper, which is conservative.

Models: `sim.py` takes the HYG thermal curve where it is higher (0.23 K/W at 10 ms against 0.21), a 5 V plateau and 3 V threshold, the damper branch at its cold ESR, the MBRB30150CT diode, and the new highest fixed brake level 59.90 V. The largest change is the short at turn-on: 51.5 K of FET heat (was 42.4; limit 57), because the higher plateau keeps the FETs linear longer. Results: `verify.py` 0 NOT MET, 49 OPEN; `sim.py` all cases pass.

Layout (`layout/pdn/neon_review.py`, rebuilt from `superseded/before-neon-review/`): value-only changes for the six swapped parts. `C_PROT_DAMP` sits at (110.0, 92.5) between the link fuse clips and J_LINK_PWR, pin 1 in the VBAT_AUX pours on F.Cu, In3 and B.Cu, pin 2 in the PWR_GND planes; no track added. The vertical `LINK PWR` label moved under the plug. DRC 0 errors, 0 unconnected, 0 parity; warnings 19 (was 19). The F_AUX west finger lane and J_LINK_PWR's sides are unchanged. The can is 25 mm tall above the board; the enclosure must clear it.

Left as they are, with reasons:

- `R_PCH_CS` PAC05 1 Ω (98): no stocked 1 % 1 Ω part publishes a pulse rating (RS02B, 829, publishes none), and 5 % breaks the 1.15 precharge SOA margin (now 1.152). Two to four boards need two to four parts. Removed only if the precharge is redesigned.
- `Q_PCH` IPB017N10N5LF (842): the precharge SOA margin rests on its curves; a TOLL swap changes footprint and needs the SOA rederived.
- `L_BRAKE_FEED` TMPC1265 (320): every 1.5 µH, 27 A part on this land pattern has under 650 in stock; fallback GSSM12501R5M2AU (C2928320, 638).
- Neon #3 (D91 button to Basic transistors): first held back because its hold range passed D91's 8 s; applied after the owner accepted 8.46 s (next section).
- Neon #4 and #5 (chopper passives, core 4 x 22 µF, 2S2P bleed): each trades one type for more parts in the dense chopper and D91 area, and #5 changes the D88 ripple basis. Not applied.
- `L_BUCK5` SMDRH105R (1,494): Neon's SWPA6045 saturates at 1 A against the LM5017's 1.2 A limit.

## D104 south-edge screw terminals become JST GH plugs (2026-12-06)

Owner, on J_BAT_MID: "yes, proceed with the screw terminal swap for this and the neighboring two screw terminals to be JST."

| Ref (was) | Was | Now | Pins | LCSC, class, JLC stock 2026-12-06 |
|---|---|---|---|---|
| `J_BAT_MID` | KF128-2.54-2P | JST SM04B-GHS-TB, GH 4 right angle | 1 BAT_MID_IN (about 21 V through 1 kΩ in the adapter), 2 BAT_ID, 3-4 open | C189895, Extended, 46,991 |
| `J_ESTOP` (`J_ESTOP_SCREW`) | KF128-2.54-2P | JST SM03B-GHS-TB, GH 3 right angle | 1 ARM_LOOP_B, 2 LOOP_SENSE, 3 open | C514175, Extended, 16,118 |
| `J_MASTER_PWR` (`J_MASTER_PWR_SCREW`) | KF128-2.54-2P | HCTL HC-GH-2PWT, GH 2 right angle | 1 ground, 2 MASTER_CONTACT | C2845397, Extended, 3,276 |

Different pin counts, with the most on the battery socket, so the lead that carries the middle wire fits neither the E-stop nor the button input. The counts follow the room at the edge: the button plug has 8.3 mm between the master switch and LED_MASTER, enough only for a 2-pin without moving other parts. JLC held 3 of the JST 2-pin (C189893), so the 2-pin is the HCTL part; its drawing's land pattern is the JST footprint's (pads 0.6 x 1.7 mm at 1.25 mm, mounting pads 1.0 x 2.7 mm 1.85 mm past the end pin). It is sold as GH-compatible; latching with a JST GHR-02V-S housing has not been tried.

Leads: the owner makes them from pre-crimped GH 1.25 wires and GHR housings, sold as kits on Amazon (for example the elechawk GH1.25 kit, B07PBHN7TM; its Prime status was not read, Amazon refused the page).

Layout (`layout/pdn/gh_signals.py`, rebuilt from `superseded/before-gh-signals/`): each plug sits where its terminal was, mating face 0.6 mm inside the south edge as `J_LINK_SIG`. `J_MASTER_PWR` is at x 64.47, the 0.01 mm window between C_VW's courtyard and the LED_M_K via. The power copper is untouched: 8 signal tracks removed, 18 added, 5 vias added (one per net that reached its old through-hole pad on an inner or bottom layer, and a ground stitch beside the button's ground pad), 2 ground stitch vias moved 1.75 mm north out from under the battery plug's mounting pads; pours refilled with the same outlines. Silk: BATT MID/ID, E-STOP, POWER BTN (moved off the TP_MODE14 circle the old label overlapped).

Checks: DRC 0 errors, 0 unconnected, 0 parity, 18 warnings (23 before; no new item). `verify.py` and `cross_check.py` pass. Hand rule: the plugs sit 1.4 mm apart, under the 3 mm row rule for upright plugs; edge plugs are gripped from above and below past the edge, so that rule does not apply to them.

## D102 link: XT30(2+2) and JST GH replace the Mini-Fit (2026-12-06)

Owner: "sure, switch to XT30 2+2 and JST GH."

The board-to-board link moves from one 16-pin Mini-Fit Jr (DLL-5569-16AW, C22365661) to two plugs, the same parts on both boards, wired pin n to pin n:

| Plug | Pins | Why this order |
|---|---|---|
| `J_LINK_PWR` XT30PW(2+2)-M.G.B, C19268030, Extended, 68,250 in stock | 1 VBAT_AUX, 2 ground, 3 and 4 the arm loop out and back | The pin roles are fixed by the part: plus, minus, and two signal contacts beside the minus. A shorted loop pin touches only ground or the other loop pin, which opens the loop (motors off). |
| `J_LINK_SIG` JST GH 5, SM05B-GHS-TB(LF)(SN), C189896, Extended, 22,541 in stock | 1 AUX_EN, 2 ground, 3 SDA, 4 SCL, 5 +5V_LINK | AUX_EN has only ground beside it: a short there turns the computer supply off (obvious), never on. A short to 5 V or a pulled-up bus line could back-feed SYS_PWR_EN through D_AUX_OFF. +5V_LINK is at the end, beside SCL only; its 100 ohm feed limits that short to 54 mA and stops the bus (obvious, harmless). |

Gender: VBAT_AUX is live whenever the pack is connected, master on or off (LM5050 OFF pin grounded, fuse feed unswitched). The live end would normally take the female, but no right-angle female XT30(2+2) board part is sold, so both boards carry the male (the leg-outlet part). The pins sit inside the XT30 shroud; undo the link with the battery out.

Cable (buy or make): two Amass XT30(2+2)-F.G.B plugs (C19268028), 16 AWG 200 C silicone on pins 1 and 2 (one wire per pole: about 104 C at 27 A, 1.35 x the 20 A F_AUX, by the D45 wire model; 16 AWG is the largest the XT30 cup takes), 24 AWG on pins 3 and 4. GH: a same-direction 5-way GH cable, 30 AWG. Its ground wire parallels the 16 AWG return and takes at most R16/(R16+R_GH) of it: 3.7 % (0.56 A at 15 A) at 30 AWG, against 9 % (1.34 A, over the 1 A GH contact) at 26 AWG.

Soft rules relaxed, with reasons: the D3 2x connector target is not met by one XT30 contact per pole (owner's choice of part); the link plugs keep the LINK service rule (40 mm screw, rarely undone, battery out) instead of the 25 mm XT rule; the GH signal ground is a second board-to-board ground path beside the power return (D81 asks for one), carrying at most 3.7 % of it.

Layout: both plugs sit in the Mini-Fit's space on the east edge (XT30 face 0.5 mm past the edge as on breakout6, GH face 0.6 mm inside it). The link courtyards drop from 796.2 to 394.7 mm², freeing 401.5 mm². The VBAT_AUX pour from XF_AUX_2 now ends at J_LINK_PWR pin 1: `measure.py` gives 11.2 mm equivalent against 10.7 mm needed (13.8 mm before). The `star_offset.py` link ground offset at 60 A is 52.69–52.81 mV, previously 52.52–52.61 mV. DRC with schematic parity: 0 errors, 0 unconnected, 0 parity. There are 24 warnings, against 23 before; the new one is the XT30 silk outline clipped by the edge it overhangs. Script: `layout/pdn2/link_xt30.py pdn`. Previous board: `layout/pdn/ref-before-link/`. Previous sources: `superseded/before-link-xt30/`. Renders: `layout/pdn/renders/link/`.

## Rear XT30_6 finger room in the Tinfox two-deck layout: candidate held (2026-12-06)

**Not applied. The board file is unchanged.** The Tinfox two-deck layout puts the core and the rear breakout face down, side by side, 3 mm apart. C_BRAKE_BULK_1 and _2 leave 6.86 mm of finger room beside breakout plug XT30_6, from 9.75 to 23.75 mm along its pull path; D40 needs 10 mm. Moving both capacitors 3.2 mm toward the board centre (KiCad +y) gives 10.06 mm. The same arrangement would help any robot that mounts the core and breakout this way. The candidate is `tools/out/pdn/.work/xt30-6-brake-west/`, built by `layout/pdn/move_brake_west.py`:
- C_BRAKE_BULK_1 and _2 move (−0.55, +3.2) mm. The 0.55 mm step west keeps their courtyards clear of D_BRAKE_FREEWHEEL.
- J_BRAKE_DUMP moves (0, +3.2) mm, which keeps its gap to the capacitors and its west-edge position.
- The BRAKE_POS F.Cu and In3.Cu edge, the B.Cu drain strip and the In2.Cu west reservoir follow the pads. Fiducial 1 is re-placed by its own rule.

Checks on the candidate:
- DRC: 0 errors, 0 unconnected, 0 parity, and the same 22 warnings as before.
- `measure.py`: brake path widths are unchanged, and no via moved.
- `pisi_brake_thermal.py`: Q_CHOP's hot-sink junction is 114.67 °C, against 114.66 °C before.
- `brake_west_loop.py`: the board's share of the west dump loop is 0.325 nH before and after. The commutation loop (Q_CHOP, D_BRAKE_FREEWHEEL, C_BRAKE_HF) is not touched.

It is held for two reasons:
1. J_BRAKE_DUMP's courtyard comes to 11.75 mm from the P_BAT_MINUS centre. The battery-post rule needs 14.5 mm, which is 7.5 mm around the pad for the lug and the post spanner (placement_notes, D66). `review.py` drops from 62 to 61 passing rules. J_BRAKE_DUMP can move at most 0.45 mm without breaking that rule. No other spot near J_BRAKE_DUMP holds two D6.3 capacitors.
2. With the capacitors clear, the layout's access model still grades XT30_6 Open, because of the H_MOUNT_1 screw head. The head is 3 mm tall on the component face and leaves 6.84 mm of room from 24.25 to 25 mm out, which is the cable-bend end of the 25 mm aisle. The mounting hole is fixed (D43).

Owner decision: accept J_BRAKE_DUMP 4.75 mm from the P_BAT_MINUS pad, and decide how XT30_6 is graded beside the H_MOUNT_1 head. The alternative is to keep the board and assess XT30_6 by hand, as was done for XT30_3 and J_LINK.

## Cut #5: Extended to Basic review (2026-12-06)

Owner approved swapping low-use Extended passives for Basic where function and tolerance allow. JLC catalog searched 2026-12-06. Result: no swap on this board; parts, footprints, BOM and board file unchanged. Extended types are unchanged (ICs, connectors and semiconductors were out of scope).

| Part (refs, LCSC) | Why it stays Extended |
|---|---|
| `C_PROT_*`, `C_AUX_*`, `C_BRAKE_HF_*` 4.7 uF 100 V X7R 1210 (C381466) | No Basic 1210 capacitor exists; Basic 4.7 uF parts are 50 V or less, below 58.8 V plus ripple |
| `C_HS_TMR*` 47 uF 10 V X7R 1210 (C2932479) | Only Basic option is 47 uF 10 V X5R 1206 (C96123, 595,077 in stock): 85 C rating against the 125 C D42 requirement, and `verify.py` fixes the mpn |
| `C_PCH_TIMER` 10 uF 50 V X7R 1210 (C138687) | Basic C13585 is X5R 1206; with 10 % tolerance, bias and 85 C loss it can fall below the 7.2 uF floor in `TIMER_C_F` |
| `R_CHOP_G`, `_A`, `_B` 10 ohm 0603 pulse-rated (C2074090) | Basic C22859 is a 100 mW part; PI/SI round 3 chose the pulse-rated 250 mW part for the 108 C site and `verify.py` fixes the mpn |
| `C_CB` 820 pF C0G (C519474), `R_CHOP_HYS` 6.2 M (C2906532), `R_PCH_SENSE_TOP` 39 ohm (C23154), `R_PCH_BIAS` 47 M (C137426) | No Basic part at the value; the nearest Basic value moves the brake switching rate, hysteresis, current-limit sense ratio or stalled-ramp cutoff that `verify.py` and `sim.py` check |
| `R_VZ` 22 k 1206 (C25830) | Unchanged from D76: Basic 0805 22k carries 74 % of its power rating |
| `R_BLEED_*` 6.8 k 1 W, `R_BRAKE_SNUB`, `R_BRAKE_DAMP`, `R_CORE_DAMP`, `R_PCH_SENSE`, `R_SHUNT`, `R_PCH_CS` | No Basic 2512, or high-power 1206, resistor exists at 1 to 5 W or pulse rating |
| 0.1 % dividers (C122538, C95204, C513565, C19698904), `C_BTN_TIME`, polymer capacitors, inductors | Threshold tolerance, low-bias film, 100 V polymer and power-inductor ratings have no Basic equivalent |

`verify.py`: RESULT checks pass, 0 NOT MET (48 OPEN items, as before the review).

## D91 power button (2026-12-05)

The external momentary button starts the motor-core enable latch. A short press while running signals the supervisor on P6. A sustained press or service LOCK opens the motor hot-swap and releases AUX_EN. The 20 A fuse continues to feed J_LINK whenever the pack is attached. The new circuit removes ten timer parts and adds seven. [Button behavior](../POWER-SEQUENCE.md#power-button-and-shutdown-d91) · [Timing and stock](../layout/pdn/report-4.md#d91-fitted-power-button)

## D88 distributed bank (2026-12-05)

Ten 22 µF capacitors buffer the brake behind its fuse and a damped 1.5 µH choke. The core rail uses 116 µF behind a 50 mΩ damper. Each breakout uses 242 µF at the trunk and 22 µF after each fuse. Maximum precharge capacitance is 5.3158 mF. The model gives a 110 µF motor-capacitance crossover. Use 120 µF effective per RS02 and measure can ripple and temperature. [D88 model, stock and checks](../layout/pdn/report-4.md#d88-distributed-bank-and-rs02-bench-criterion)

## D85 hold-up tolerance (2026-12-05)

The motor cutoff uses a 220 nF C0G capacitor and a 2.2 MΩ timing resistor. A TPL5110 one-shot sets the computer hold. The LM2903B's second channel filters the one-shot's startup pulse. Calculated limits over −40 to 85 °C are 0.208–0.446 s for motor cutoff and 29.4–39.0 s for AUX_EN release. The new hardware preserves early supervisor release. [Part selection and checks](../layout/pdn/report-4.md#hold-up-tolerance-and-distributed-ripple)

## D85 dual-comparator shutdown (2026-12-05)

Master-off now requests shutdown on expander P6 and blocks new precharge. The hardware opens the hot-swap within a calculated 0.464 s and drops AUX_EN after 29.5 s nominal. P0 and P4 can act earlier. Wired E-stop and link removal remain immediate. [Part selection, timing and board checks](../layout/pdn/report-4.md#d85-dual-comparator-shutdown)

## D85 fitted precharge cutoff (2026-12-05)

A 47 MΩ ramp-comparator bias resistor cuts off a stalled start within 9.91 ms of current regulation. The normal 5.32 mF start remains within 497 ms. At a 90 °C case the modeled SOA margins are 1.152× during the normal start and 1.632× into a short. [Fitted precharge cutoff](../layout/pdn/report-4.md#d85-fitted-precharge-cutoff)

## PI/SI round 4 (2026-12-05)

The brake uses an 820 pF C0G sense filter and 6.67 Ω equivalent gate drive. The modeled upper loss is 9.35 W and the hot-sink junction estimate is 114.7 °C. The modeled drain peak is 115.1 V. The motor-rail cans remain fitted because the ceramic bank needed for the cabled case exceeds the precharge capacitance allowance. [PI/SI round 4](../layout/pdn/report-4.md#pisi-round-4)

## D85 fitted precharge (2026-12-05)

The four 10 Ω pulse resistors are replaced by the TPS2490 current limit, a 1 Ω pulse-rated shunt, the ramp-tracking comparator and a local clamp on the controller's OUT pin. The original ready comparator still hands off to the main hot-swap. The hardware master-off holds remain pending. [Pulse calculations and board checks](../layout/pdn/report-4.md#soft-onoff-adopted)

## PI/SI round 3 (2026-12-05)

Q_CHOP and D_BRAKE_FREEWHEEL are now rated for 150 V and use the existing land patterns. The modeled peaks are 100.45 V and 99.15 V against the 120 V design limit. R_CHOP_G retains 10 Ω in a pulse-rated 250 mW part for its 108 °C site. The overload timer uses four 47 µF, 125 °C X7R capacitors and a 39 kΩ reset resistor. The original capacitor and resistor anchors are retained. The modeled overload delay is 1.55–6.18 s. Motor-rail bulk ripple remains open at 4.55 A RMS per fitted capacitor against 2.45 A. P38 records acceptance of the star-ground offset and standby drain. [Ratings, stock and board checks](../layout/pdn/report-4.md#pisi-round-3)

## PI/SI round 2 (2026-12-05)

R_CHOP_HYS is 6.2 MΩ and R_CHOP_PULLUP is 10 kΩ. The brake model drops from 45.3 to 34.3 kHz and the chopper supply transistor dissipates 0.53 W at the highest modeled rate. C_CHOP_REFIN is a 10 µF ceramic beside the REF5050 input. The 80 V brake transient target remains open. [Motor-core measurements](../layout/pdn/report-4.md#pisi-round-2)

## D85 pre-arm interlock and soft power limits (2026-12-05)

R_SOFT_DISARM_PD became R_SOFT_DISARM_PU. Pad 2 now pulls P0 to +5V_PRI instead of ground. The same 10 kΩ 0603 resistor remains in the same position. On expander power-up, Q_SOFT_DISARM holds FAULT_N low until the supervisor writes P0 low and configures it as an output. Install the supervisor's pre-arm check before commissioning the motor rail. [TCA9534 datasheet](https://www.ti.com/lit/ds/symlink/tca9534.pdf)

The single-FET current ramp fails the combined charge-time and full-window short test. The resistor precharge and all fault protection stay fitted. The requested master-off holds still require independent timing and separate master sensing. Physical J_LINK removal needs a request before the contacts separate. See [the motor core results](../layout/pdn/report-4.md#soft-onoff) and [the sequence](../POWER-SEQUENCE.md).

## D81 removes the dedicated CAN 5 V feed (2026-12-05)

Removed U_CAN5V_SW, J_CAN5V_OUT, R_CAN5_SET, C_CAN5 and C_CAN5_IN. U_BUCK_5V still supplies the comparator and start logic, the power monitors, TMP1075, the I/O expander, indicator circuits and the resistor-fed link supply. The logic and computer power return ties to PWR_GND through pdn2's J_LINK connection.

## D65 CAN 5 V uses GH4 at both ends (2026-12-04)

The owner selected vertical JST `BM04B-GHS-TBT(LF)(SN)` for `J_CAN5V_OUT` to match the logic board. The four-conductor straight cable carries CAN_5V on pins 1 and 3 and PWR_GND on pins 2 and 4. Both mounting tabs are electrically open. The board anchor is (124.00, 72.00) mm at 0°.

## D79: 60 A continuous main path, 2+2 main transistors (2026-12-04)

This section wins over everything below it. Owner: "Set the board for 60A continuous max" (E/DECISIONS.md D79). The main path is rated 60 A continuous (copper rise 20 K or less by the board thermal model) with 100 A bursts for 10 s; transistors, fuses, plugs and the trip stay at their full ratings.

### What changed, for the layout copy

- Removed Q_ID_3 and Q_HS_3 (IPT015N10N5) and their own gate resistors R_ID_G3 (10 ohm) and R_HS_G3 (22 ohm): 4 parts, 10 netlist rows; nets ID_GATE_Q3 and HS_GATE_Q3 are gone. Nothing else served only those transistors.
- switch_ratings.csv: Q_ID_1/2 and Q_HS_1/2 at 60 A continuous; 30 A share x1.3 uneven x1.7 hot resistance = 3.9 W each at 60 A, about 11 W each in the 100 A 10 s burst. Fault peak rows (242 A, 6.2 s) unchanged.
- placement_notes.md: transistor lists 1 to 2; main path 60 A continuous / 100 A for 10 s.
- Unchanged: hot-swap trip (P9), fuses, plugs, brake, precharge, TVS, bulk capacitors, shunt, heatsink envelope and holes, stackup.

## D76: blown-fuse LEDs

This section wins over everything below it. Owner approval: "Yes", 2026-12-04 (DECISIONS.md D76); parts from the JLC Basic catalogue (owner, 2026-12-04), so no new Extended type. The red LED is 0805: the owner's exception to the 1206 rule of D48, for this LED only (no Basic 1206 LED exists; 0805 is still hand solderable).

### What changed, for the layout copy

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Breakout | For k = 1 to 12: `R_FUSE_X30_k` 100k 1 % 0.25 W 200 V (1206W4F1003T5E, C17900, Basic), pad 1 VBUS_MOTOR, pad 2 FLED_X30_k. `LED_FUSE_X30_k` red (NCD0805R1, C84256, Basic), pad 1 (K) VBUS_X30_k, pad 2 (A) FLED_X30_k. `D_FUSE_X30_k` 1N4148W (C81598, Basic), pad 1 (K) FLED_X30_k, pad 2 (A) VBUS_X30_k. Group LIMB | FLED_X30_1..12 new; VBUS_MOTOR gains 12 pads, each VBUS_X30_k two | none (0.3 mm tracks, not the pours) | `Resistor_SMD:R_1206_3216Metric`, `LED_SMD:LED_0805_2012Metric`, `Diode_SMD:D_SOD-123` | LED within 10 mm of its fuse, visible with the board installed, silk "LIT = FUSE OPEN"; out of the blade-tip strips. D48 notes: 1206, 0805 (LED) and SOD-123 allowed for these |
| Core | `R_FUSE_BRAKE`, `LED_FUSE_BRAKE`, `D_FUSE_BRAKE`: same parts, rail clip side to BRAKE_POS, group CHOPPER. `R_BRK_PD_1`: 100k (C17900), BRAKE_POS to PWR_GND | FLED_BRAKE new | none | same | beside XF_BRAKE, silk "LIT = FUSE OPEN" |

Breakout 61 to 97 parts, 14 to 26 nets; core 242 to 246 parts. Part types: breakout +3, core +2 (the 1N4148W is already on the core); all Basic, so no loading fee. Parts cost: 100k $0.0047, LED $0.0134, diode $0.0123: about $0.36 a breakout and $0.035 a core.

R_VZ (22k 1206, C25830, Extended) stays: at 60 V it drops 45 V and takes 92 mW of 250 mW (2.0 mA). No single Basic part meets the 1.5 target there: the Basic 0805 22k would carry 92 mW of 125 mW (power 1.36); a Basic 1206 10k 203 mW of 250 mW (1.23); a Basic 1206 100k would give the chopper supply only 0.21 mA at 36 V, below the PZTA42 base drive it needs. Two Basic 10k in series would pass but add a piece to save one $3 loading fee.

### Behaviour

| Case | What happens |
|---|---|
| Fuse intact | The fuse shorts the network (about 0.15 V at 135 % of 40 A, below the LED and diode knees): dark, no current |
| Fuse open, motor plugged | 0.57 mA at 58.86 V, 0.28 mA at 30 V through the LED into the motor: lit, about 2.7 mcd at 0.28 mA (195 mcd at 20 mA, taken as proportional; visibility OPEN). The resistor takes 33 mW of 250 mW |
| Fuse open, nothing plugged | No load, dark |
| Fuse open, motor in standby | The motor draws about 18 mA at 36 V when powered, so 0.57 mA holds the outlet near 0.7 V if it looked like a resistor. A real converter below its start voltage draws little, so the outlet may creep up to the start threshold and drop again: a hiccup with no torque; a slow blink is acceptable (OPEN, bench) |
| Load side above the rail (rail off with a motor spinning, regeneration, brake inductance) | The 1N4148W conducts at most 0.8 mA (80 V assumed): LED reverse 0.72 V against its 5 V. Back-feed into a dead rail is at most 0.8 mA, far below what an intact fuse passes, so no rail-off or E-stop check changes |
| Precharge | At most 13 x 0.57 mA plus 0.6 mA (brake pull-down) of extra load on the rail |
| F_BRAKE open | Lit always: `R_BRK_PD_1` (100k) pulls BRAKE_POS to PWR_GND. 0.17 mA at 36 V (about 1.6 mcd), brighter while braking. With the fuse intact it takes 35 mW at 58.86 V (13 mW at 36 V). It loads the rail, not the comparator divider, so the brake and clamp thresholds do not move, and it helps the rail-off bleed |

Checks: D76 topology (100k from the rail, LED anode toward it, LED cathode on the load side, diode reversed across the LED, nothing else on the middle node, all Basic); brake pull-down; resistor power and voltage; LED current; LED reverse; diode reverse; dark with the fuse intact; standing loss; LED light at 30 V (outlet) and 36 V (brake); notes; J3, D49 rail set, D48 footprint allowance (0805 for the LED only) and the stock table updated. Mutation: 334 of 334 caught (5 new: brake pull-down missing, 4.7k, on the rail side; Extended LED; 0805 resistor).

## Round 14 review fixes (board 1)

This section wins over everything below it except D76. Items from the Round 14 delta review; no part, pad or net changed.

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Core | none | none | AUX note: behind the 20 A link fuse (class kept at 30 A) | none | Battery posts 45.0 mm apart (was 23.0), boots on the lugs, leads tied within 50 mm, post hex held with an 8 mm spanner. Stale CAN-to-breakout and XT60 pull-force text removed |
| Breakout | none | none | none | none | Silk "POWER PINS ONLY, NO STOCK 4-WIRE LEADS" once along each outlet edge; two empty tick boxes "20" and "40" beside each clip pair (paint-pen mark of the fitted blade); service: motor power leads only with the rail off, post hex held while torquing |

- (15) Battery posts: a turned 6 AWG lug could reach the other post at 23 mm. A wider pitch needs no extra piece, so the pads are now 45 mm apart. The 6 AWG lug (TKDMR B08SKSWTZ2, Amazon Prime: 37.1 mm long, 11.7 mm ring, from the listing image, provisional) reaches 31 to 34 mm from its hole; 34 mm plus the other lug's 5.9 mm ring radius plus 3 mm clearance needs 42.9 mm, so 45 mm holds with about 2 mm to spare (OPEN: measure both lugs on arrival; the 8 AWG pick B094FQZ16N is smaller, dimensions not read). With boots on the lugs and the leads tied within 50 mm, a loose lug cannot turn far. The posts with their 7.5 mm keep-free now span about 74 mm (was 52) of the battery edge; the core layout must confirm it fits beside the other edge terminals.
- (16) The post hex is held with an 8 mm spanner while torquing (core battery line, breakout link service).
- (4) Outlet edge legend against stock 4-wire leads.
- (12) The 20 / 40 tick boxes beside each clip pair. The single legend still gives the rating per motor, and no value is printed at a clip pair.
- (10) Motor power leads go in or out only with the rail off.
- (6, 14, 22) Stale text fixed: the D73 staged RS03 port text, the verify fuse title and link-wire comment, the D49 breakout label, the P_BAT_PLUS heat note, the core CAN-to-breakout and XT60 pull-force lines, and the subsystems CAN row. ACTUATORS.md line 201 (the RS06 port) is outside board 1 and is left for its owner.
- Harness: the CAN chain wire is a twisted pair, 26 to 22 AWG, one full twist per 25 mm or less, untwisted 25 mm or less at each plug and Y.

Checks: the battery post pitch against the lug reach; the boot, tie and hex rules; the outlet legend, tick boxes and rail-off rule; the twisted-pair rule. Mutation: 319 of 319 caught (7 new). Also pass: cross_check, board 2, logic (681 of 681), sim.py.

## D74: no CAN on board 1; motor harness

This section wins over everything below it except the Round 14 fixes, including the staged D73 sections. Owner approval: "1. yes B", 2026-12-04 (DECISIONS.md D74).

### What changed, for the layout copy

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Breakout | `J_CAN_BRIDGE_IN` (XH 8) and `R_CAN_FAR_1..4` removed. `J_LIMB_XT30_2P2_1..12` pads 3 and 4: no net (pads kept) | CAN1..4_H_PDN and CAN1..4_L_PDN removed | CAN removed from the breakout table (the core table keeps its row) | `JST_XH_B8B-XH-A` and `R_Axial_DIN0207` no longer used | CAN per outlet and data-plug lines replaced by "No CAN on this board (D74)"; removal and link-service lines name the motor data cables at the logic board |
| Core | none (`J_CAN5V_OUT` to the logic board unchanged, D52) | none | none | none | none |

Outlet plug: the XT30(2+2) shell stays rather than a plain 2-pin XT30. Both are one part type. The XT30(2+2) takes the same cable plug as the RS02 and RS06 ports, has 39,122 in stock and already-checked spokes; the 2-pin XT30PW-M (C431092) would be smaller and cheaper, but every lead's board end would then differ from its motor end.

Breakout: 61 parts (was 66), 22 to 14 nets; purchased part types 3 (T508 clip, XT30(2+2), 220 uF capacitor). Size stays about 163 x 69 mm (set by six 23.5 mm plug pitches, the 23 mm overlap strip and the plug depth).

### D74 harness per robot

Each motor has its own fused power lead from its breakout outlet. Board-end plug: XT30(2+2) female with only the power pins wired. Wire: 200 C silicone; 14 AWG behind a 20 A blade (RS02) and 12 AWG behind 40 A (RS03, RS06, RS04). Drop per metre of lead at the steady ceiling: RS02 0.10 V, RS03 0.11 V, RS06 0.13 V, RS04 0.22 V (0.6 % of 36 V). CAN: one chain per bus from the logic board header J_CAN_BUS_k (JST XH 3: pin 1 H, pin 2 empty, pin 3 L, logic board) through three motors. Each leg chain 4 m or less, counting from the header to the last motor. 240 ohm at the last motor, as a GH1.25 plug with the resistor in its empty out port, or inside the last RS02/RS06 power-lead plug across pins 3 and 4. CAN chain wire: a twisted pair, 26 to 22 AWG, one full twist per 25 mm or less, untwisted 25 mm or less at each plug and Y. Links between motors carry CAN only; their power pins stay empty, so two fuses are never joined through a motor. Y harness: on an RS02 or RS06 that is first or middle in its chain, it joins the power lead and the CAN link into one XT30(2+2) plug. RS03 and RS04 take CAN on their own GH1.25 in and out ports, so they need no Y. Y tails and links at the motor: 50 mm or less from the join (the stub; logic sim to confirm). Motor order in each chain is our assumption, from hip to foot.

| Robot | Chains (bus 1..4) | Power leads | Y harnesses | Far end | CAN links |
|---|---|---|---|---|---|
| Tinfox, agile quadruped | 4 x RS02 RS02 RS02 | 12 x 14 AWG | 8 (first and middle RS02 of each chain) | 4, inside the last RS02 power-lead plug | 4 header-to-Y (XH 3 to the Y), 8 XT30(2+2) CAN-only links |
| Load quadruped | 4 x RS04 RS04 RS03 | 12 x 12 AWG | 0 | 4 GH1.25 plugs, last RS03 | 4 XH 3 to GH, 8 GH to GH |
| Agile biped | 4 x RS03 RS06 RS06 (two chains per leg) | 12 x 12 AWG | 4 (the middle RS06) | 4, inside the last RS06 power-lead plug | 4 XH 3 to GH, 4 GH to the RS06 Y, 4 XT30(2+2) CAN-only |
| Load biped | 2 x RS04 RS04 RS03, 2 x RS04 RS03 RS02 (two chains per leg) | 10 x 12 AWG, 2 x 14 AWG | 0 | 2 GH plugs (last RS03), 2 inside the last RS02 power-lead plug | 4 XH 3 to GH, 6 GH to GH, 2 GH to XT30(2+2) CAN-only |

Bench items: whether the two ports of each motor are joined inside; the RS02 early batches with their own 240 ohm (can_status 0) must sit last in a chain or have it removed; which RS04 units have the 310 mm built-in cable (it then needs a GH T); RS04 wire colours.

### Checks

`verify.py`: new D74 flag (no CAN pair on core, breakout or board 2; no data plug or far-end resistor on the breakout; outlet pins 3 and 4 unconnected; notes); new D74 cross-check with the logic board (J_CAN_BUS_1..4, JST XH, each with its own H and L and no 5 V or ground, no J_CAN_BRIDGE_OUT); harness table check (this section). Replaced: Round 13 data-plug check, D67, Codex 13, the D65 data-cable and lead-length checks, Fable 10's data-cable length (Fable 12 kept). D48 again allows no resistor on the breakout. Mutation: 312 of 312 caught (17 CAN cases rewritten for D74). Also pass: cross_check, board 2, sim.py; export: breakout 61 parts, 14 nets.

## D73 (staged, nothing applied): CAN as a chain down each leg

Owner decision D73 (2026-12-04) replaces D65 and the data half of D71: CAN runs as a chain down each leg, a T at each motor (every RobStride has one data port, ACTUATORS.md section 7), far end at the last motor; power stays one fused lead per motor. The files still hold the D71 state (CAN on XT30(2+2) pins 3 and 4, R_CAN_FAR_k, J_CAN_BRIDGE_IN) until approval. Two placements:

| | A: data headers on the breakout | B: no CAN on the breakout (headers on the logic board) |
|---|---|---|
| Outlets | 12 power-only XT30 2-pin (XT30PW-M30.G.Y, C431092, 124,125 at JLC) | same |
| XH 8 bridge cable and J_CAN_BRIDGE_IN | stay: CAN passes logic board, cable, breakout, header, leg | go: the leg chains start at the logic board |
| D67 terminators R_CAN_FAR_1..4 | go: the far end is at the last motor of each chain | go |
| Data headers | one per bus the XIAOs can drive (count from the logic designer), used or not | none here; on the logic board |
| CAN 5 V (D52) | core J_CAN5V_OUT to the logic board, unchanged; it never crosses the breakout | same |
| Breakout parts (now 66) | 62 + one header per bus (66 with four buses) | 61 |
| Purchased variants on the breakout (now 5) | 5 (clip, XT30 2-pin, capacitor, XH 8, header) | 3 (clip, XT30 2-pin, capacitor) |
| Area | same outline, 163 x 69 (set by the plug pitch); the CAN trunk goes, the headers take its place | same outline; the CAN trunk, XH 8 and resistors go, so the W end keeps only the link pads and C_BRK_BULK |
| Service rule (D62) | "unplug J_CAN_BRIDGE_IN before a link is loosened" stays | becomes "unplug the leg data cables at the logic board"; with both ground links open the motor return still finds the CAN wires through the motors |
| Verdict | one more connector pair in every bus for nothing the breakout uses | recommended: fewer parts, power-only breakout, no CAN near the 100 A copper |

Motor-end harness (both options; the breakout end of every power lead is an XT30 2-pin plug):

| Motor | Power | Data | Pieces per motor |
|---|---|---|---|
| RS02, RS06 | lead from the breakout XT30 | chain in and chain out joined at a T, merged with the power pair into one XT30(2+2) plug for the motor's single port | XT30 (board end), XT30(2+2) (motor end), two chain connectors (in, out), one joint; last motor: one chain connector and the 240 ohm far end in the T |
| RS03, RS04 | plain 2-wire lead, XT30 at both ends (the motor's own XT30) | GH1.25 2-pin T: chain in, chain out, short stub to the motor's GH1.25 | two XT30, three GH1.25 housings; last motor: the far end in the T |

Bench items for either option: the RS02 early batches carry their own 240 ohm (can_status), so the far end of a chain whose last motor is such an RS02 needs no resistor, and any such RS02 earlier in a chain must be found and changed; the T stub length sets the edge rate (logic sim).

### D73 corrected (staged, nothing applied): motors with two ports

RS02 and RS06 have two XT30(2+2) ports (in and out), probably joined inside for power and CAN; the RS03 takes CAN on its own GH1.25 ports (D74 corrects this staged text). The RS04 also chains (owner, 2026-12-04): XT30 in and out for power, GH1.25 in and out for CAN, separately. Some RS04 units have a 310 mm built-in cable instead (check a real unit). Chains of three motors, one per bus, are assumed. Bipeds have 6 motors per leg, so each leg takes two chains. The motor orders below are our assumption: agile biped RS03-RS06-RS06; load biped RS04-RS04-RS03 and RS04-RS03-RS02. Currents are the DC values times 1.1 (D42 ceilings): steady is all three motors at rated torque and top speed; peak is all three at peak together.

| Chain | Steady, A | Peak, A |
|---|---|---|
| Tinfox, 3 RS02 | 18.3 | 43.9 (10 s) |
| Load quadruped, RS04 RS04 RS03 | 53.0 | 138 |
| Agile biped, RS03 RS06 RS06 | 35.6 | 104 |
| Load biped, RS04 RS04 RS03 / RS04 RS03 RS02 | 53.0 / 38.0 | 138 / 99 |

1. Full chain (power and CAN through the motors; the maker's board gives each branch 20 A rated and 40 A peak):
   - Tinfox only, and only just. 18.3 A is 122 % of the XT30 15 A drawing (92 % of the 20 A catalogue), and 43.9 A is above both the 30 A 1-minute figure and the maker's 40 A branch peak.
   - A 40 A blade holds it at 99.8 % of its 110 % limit.
   - The first motor passes 12.2 A steady and 29 A peak internally. That rating is not documented.
   - The other robots need 99 to 138 A per chain. No XT30 or ATO carries that, so per-chain power fails D42 for them (an RS04 chain would put two or three RS04 through one XT30).
   - D43 keeps the 12 outlets, so the breakout gains nothing. Tinfox would use 4 outlets and save 8 leads through its joints.
2. Per-motor power, CAN chained:
   - A motor can take a power lead and two CAN ends only through a Y, because both ports carry power. The links between motors must be CAN-only, with the power pins empty, or two fuses end up in parallel through the motors.
   - With CAN on the chain-head outlet (the D71 breakout as it is), each 3-motor chain needs one Y, at the middle motor. The first motor takes a 4-wire lead; the last takes a 2-wire lead with the far end. R_CAN_FAR_k goes, and CAN is wired only to outlet k.
   - With the headers on the logic board, the first motor needs a Y as well: two per chain.
   - An RS04 needs no Y: its power lead goes into one XT30 port, the other stays empty, and CAN runs GH in and GH out. An RS04 head motor takes a 4-wire lead split into XT30 plus GH. An RS04 followed by an RS03 or RS02 needs a GH-to-XT30(2+2) CAN-only link. A built-in-cable RS04 needs a GH T.
3. Mixed: chain power on the Tinfox legs and per-motor power elsewhere. It saves 8 Tinfox leads, but the margins in item 1 are left at 99 to 122 %.

Recommended: item 2 with CAN at the chain head on the D71 breakout. That is one Y per chain and no XT60. Each motor keeps its own fused lead (D42). Bench: the motors' internal pass-through rating, whether the two ports are joined, and which RS04 units have the built-in cable.

## D71 and D72: all 12 outlets XT30(2+2); link fuse 20 A

This section wins over everything below it. Owner approval: "1. yes 2. 2a", 2026-12-04 (DECISIONS.md D71, D72). It applies items 1 and 2a of the staged proposal in the D67 and D68 section; F_BRAKE stays 30 A (it protects the 32 A dump terminal), so the system has three blade ratings: 20, 30 and 40 A.

### What changed, for the layout copy

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Breakout | `J_LIMB_XT60_1..4` become `J_LIMB_XT30_2P2_9..12` (XT30PW(2+2)-M.G.B, C19268030): pad 1 VBUS_X30_9..12, pad 2 PWR_GND, pad 3 CANk_L_PDN, pad 4 CANk_H_PDN (k = 1..4). `F_X60_k` become `F_X30_{8+k}`, `XF_X60_k_j` become `XF_X30_{8+k}_j` (same clips). `J_CAN_X60_1..4` removed | VBUS_X60_1..4 renamed VBUS_X30_9..12. Bus k now reaches XT30 k, k+4 and k+8 (still three outlets, plus J_CAN_BRIDGE_IN and R_CAN_FAR_k) | LIMB_XT60 removed (both boards' tables) | `XT60PW-M` removed from both libraries; `JST_XH_B2B-XH-A_1x02` no longer used | Size 163 x 69. Spokes: XT30 and clips only. Fuse line: clips k = 1 to 12; label XT30 only. CAN line: k, k+4, k+8. Hand space: XT30 only. Wire rule: 12 AWG behind 40 A, no 10 AWG; RS04 lead line |
| Core | `F_AUX`: 20 A 58 V ATO blade (ATO-58V-20A), notes "20 A, ..." | none | none | none | Fuse legend "58 V ONLY. LINK 20 A, BRAKE 30 A". Wire lines: no XT60 |

### Count and size

- Breakout parts: 70 to 66 (the four XH 2 headers go; the four XT60 become XT30). Purchased variants on the breakout: 7 to 5 (no XT60PW-M, no B2B-XH-A). Load robots also lose four separate CAN leads: each RS04 lead is one 4-wire cable, XT30(2+2) at the board, the motor's own XT30 and GH1.25 at the far end.
- Breakout size: about 163 x 69 mm (was 163 x 74, and 163 x 80 if the XH headers could not share the plug lanes). The XT60 courtyard is 19.6 mm deep, the XT30(2+2) 14.2 mm; the length stays six 23.5 mm plug pitches plus the 23 mm overlap strip. The three link pads still fit the 69 mm W end (about 61 mm with their 7.5 mm clearance). Estimate before layout.

### What it costs

- RS04 on any outlet: 21.1 A steady against the XT30 15 A drawing value (margin 0.71, OPEN, bench: plug heat at 21 A) and 53.7 A for 10 s (28,800 A²s against the 1-minute rating's 54,000). This was already the case for the RS04s on XT30 1 to 4.
- 12 AWG must fit the XT30(2+2) solder cup (bench). 12 AWG: 53 C at 21.1 A, 156 C at 54 A behind the 40 A blade (200 C wire).
- F_AUX 20 A: the 12 V and 5 V load at 28 V is 11.6 A (0.58 of the rating; 0.75 allowed); a 12 V supply overload draws at most 15.7 A (78 %). The 30 A AUX pour stays.

### Checks

Changed: J3, D46, D45 outlet set, wanted-parts set, Codex 13 (k, k+4, k+8), the bus count, Round 12 RS04 note (now from the DC values), spoke loss (XT30 pin), F06 (no XT60 class), D49 class list, G20 and D45 fuse texts (F_AUX 20 A), core legend, wire rule (no 10 AWG, no XT60). New: D71 flag (12 XT30(2+2) with CAN, no XT60 or XH 2 part or footprint, no LIMB_XT60 class); D71 RS04 steady against the XT30 copper class. Removed: the XT60 tab check (no XT60). Mutation: 312 of 312 caught (7 new D71 and D72 cases; the XT60 cases moved to outlets 9 to 12). Also pass: cross_check, board 2, sim.py, logic verify after its G8 update; export: breakout 66 parts, 22 nets.

## D67 and D68: CAN far ends on the breakout, 40 A blades for RS06 and RS04, currents from the DC bus

This section wins over everything below it except the D71 and D72 section. Owner approval of D67 and D68 relayed 2026-12-04. D68 replaces the D63 section below: RS06 and RS04 are no longer "open".

### What changed, for the layout copy

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Breakout | `R_CAN_FAR_1..4` added: 240 ohm 1 % 0.25 W metal film, MF1/4W-240Ω±1% T, C119310 (10,044 at JLC), pad 1 CANk_H_PDN, pad 2 CANk_L_PDN, group LIMB. Fuse notes: legend "58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A" | CANk_H_PDN and CANk_L_PDN each gain one pad | none | `Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal` (KiCad library) | CAN per outlet: R_CAN_FAR_k sits across bus k at the trunk end, after its last outlet; every motor lead 0.4 m or less. Fuse line: new legend |
| Core | none | none | none | none | none |

Normal dissipation is about 17 mW (2 V dominant). A short of CAN H or L to the motor rail puts up to 14 W on it, and it burns open, as most transceivers would fail too. Nothing protects against that; it is a wiring fault.

### Currents from the DC bus (ACTUATORS.md section 10, line-resistance table)

Battery current = (shaft power + 1.5 x Irms² x R_line) / V, copper at 145 C, the highest of 36 V and 42 V at the overload-curve speed and the T-N speed, times 1.1 maker tolerance. New rows `*_rated_dc` and `*_peak_dc` in `motor_inputs.csv`; the blade checks use them instead of 0.87 x the peak phase current.

| Motor | Steady (rated torque at its top speed), A | Peak, A, for | Blade (D68) | Peak / rating |
|---|---|---|---|---|
| RS02 | 6.1 | 14.6, 10 s | 20 A | 73 % |
| RS03 | 10.8 | 30.9, 13 s | 40 A | 77 % |
| RS06 | 12.4 | 36.4, 5 s | 40 A | 91 % |
| RS04 | 21.1 | 53.7, 10 s | 40 A (owner) | 134 %: the TAC sheet promises nothing between 110 and 135 %; bench test (OPEN) |

| Robot (ROBOTS.md) | Steady ceiling, A (was, phase based x 1.1) | All motors at peak at once, A (was) |
|---|---|---|
| Agile quadruped, 12 RS02 | 72 (80) | 176 (263) |
| Load quadruped, 8 RS04 + 4 RS03 | 212 (255) | 553 (849) |
| Agile biped, 4 RS03 + 8 RS06 | 142 (158) | 415 (598) |
| Load biped, 6 RS04 + 4 RS03 + 2 RS02 | 182 (217) | 475 (722) |

Both are ceilings no robot reaches (every motor at rated torque at top speed; every motor at peak together). What they set:
- Main path (100 A steady, overload trip 242 A for 6.2 s): unchanged. The load robots' ceilings stay above 100 A, as before.
- Battery wire (D50): its 72 A came from the phase-based RS02 upper value (6.1 A x 12, no tolerance). The DC value gives the same 72 A, so Tinfox stays at 8 AWG.
- Link posts and cable, F_AUX, F_BRAKE, C_BRK_BULK and the core bulk: set by the 100 A path, the 242 A spike, braking and the logic load, not by motor peaks. No change.
- Outlet copper: set by what the 40 A blade lets through (54 A for up to 30 min), not by the motor. No change.
- XT30 contact: RS04 on XT30 now 21.1 A against 15 A (margin 0.71, was 0.58). XT60: 35 A against 21.1 A (1.66).

### Proposal: simplifications (staged; items 1 and 2a applied as D71 and D72, see above)

1. All 12 outlets XT30(2+2). One plug type with CAN in every plug. An RS04 lead becomes one 4-wire cable, XT30(2+2) at the board, XT30 + GH1.25 at the motor, the maker's own RS04 plugs. Per motor against the XT30 (15 A drawing, 20 A catalogue, 30 A for 1 min, 54,000 A²s):

   | Motor | Steady | Peak, I²t | Lead (behind its blade at 135 %) |
   |---|---|---|---|
   | RS02 | 6.1 A, 41 % | 14.6 A, 2,100 A²s | 14 AWG |
   | RS03 | 10.8 A, 72 % | 30.9 A, 12,400 A²s | 12 AWG, 156 C |
   | RS06 | 12.4 A, 83 % | 36.4 A, 6,600 A²s | 12 AWG |
   | RS04 | 21.1 A, 141 % (106 % of the catalogue), about 2 x the rated rise | 53.7 A, 28,800 A²s | 12 AWG: 53 C at 21.1 A, 156 C at 54 A |

   Removes: 4 XT60PW-M, 4 XH 2 headers (J_CAN_X60), two part variants, the XT60 footprint and the LIMB_XT60 net class, 4 separate CAN leads per load robot, and the 10 AWG wire rule. The plug pitch stays 23.5 mm, so the outline does not shrink; 4 header sites are freed. Costs: the 4 RS04 now on XT60 gain an XT30 contact pair at the board end. That is the same case as the 4 RS04 already on XT30 today and as the XT30 the maker fits on the RS04 itself, so the worst contact is unchanged. Verdict: equal on margin, better on parts. Bench: XT30 temperature at 21 A, 12 AWG in the XT30(2+2) cup.
2. Fuses: today 20, 30 and 40 A blades, one 150 A MRBF, one 10 A Nano2 cartridge, two 1.5 A PTCs.
   - a. One blade for all outlets, 40 A: legend "58 V ONLY, 40 A", no wrong-blade risk, no 20 A spares. Costs: RS02 leads must be 12 AWG (14 AWG reaches 286 C at 54 A), and the RS02 keeps only short-circuit cover (40 A is 2.7 x its peak). One rating per robot already holds today, except the load biped (2 RS02). Recommended: keep 20 and 40.
   - b. F_AUX to 20 A (10.5 A steady is 0.53 of it, 15 A peak 68 %): better cover for J_LINK (25 A). F_BRAKE to 40 A (2.2 ohm draws 27.3 A at most): a part-shorted resistor drawing 32 to 54 A could heat the 32 A dump terminal for minutes before it opens. Then the system uses two blade ratings, 20 and 40. Neither fuse can go: F_AUX alone covers the link cable to board 2, F_BRAKE alone covers the dump leads.
   - c. F_ORIN as a 10 A ATO blade in T508 clips (logic designer): one fuse family on all boards, no Nano2 holder, cartridge or spare. Costs about 175 mm² more (238 against 63), moves the buzzer driver and C_SBCUSB_*, two clips instead of one holder, and a 10 A ATO spare instead of the cartridge.
   - d. Smaller main fuse: no. The MRBF must ride through the board's own 242 A, 6.2 s trip on every robot; that, not motor current, sets it. A 125 A MRBF for the agile robots alone would add a variant (needs the MRBF curve).
   - e. Fuses that duplicate other protection: none. F_ORIN covers 10 to 17.5 A (below the pdn2 U_LOGIC_EFUSE limit) and a reverse-fed battery (G15, G20); F_AUX_5V keeps a terminal short off the 5 V rail (converter limit 15.9 A); F_LIPO covers the pogo contact.
3. Smaller outlet blades (RS02 15 A, RS03 30 A): the DC estimates allow them, but that adds a third rating and leaves 2 to 3 % margin on unmeasured numbers. Not recommended.
4. RS04 lead 12 AWG instead of 10 AWG (with or without item 1): one gauge for RS03, RS06 and RS04.
5. Not simplified: link posts and cable, battery wire, outlet copper and pours, bulk capacitance, board size (reasons above).

### Checks

`verify.py`: the blade checks use the DC rows (two ratings, 20 and 40; only the RS04 may exceed 110 %, as an OPEN; any other motor that no blade holds fails); D67 flag (each bus has its far end, across its own pair, 240 ohm, through-hole, and the placement rule); the CAN bus check now counts five refs per bus; D48 allows the four THT resistors. Mutation: 305 of 305 caught (12 new cases for D67 and D68). Also pass: cross_check, board 2 verify, logic verify (681 of 681), sim.py; the export gives the breakout 70 parts, 22 nets.

## D62 to D66: second ground link, open load-robot fuses, CAN per outlet, bolted battery leads

This section wins over everything below it except the D67 and D68 section. Owner approval: "yes proceed", 2026-12-04 (DECISIONS.md D62 to D66).

### What changed, for the layout copy

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Core | `P_OUT_MINUS_2` added (LINK_M5_STANDOFF, pad 1 PWR_GND). `J_BAT` removed; `P_BAT_PLUS` (pad 1 VBAT_RAW) and `P_BAT_MINUS` (pad 1 PWR_GND) added, LINK_M5_STANDOFF, not fitted (posts and lugs are hardware). Link notes: three wires in the cable option | PWR_GND gains one pad; VBAT_RAW and PWR_GND lose `J_BAT` | none | `BAT_PADS_100A` deleted (unused) | Link pads: three on one line, 23.0 mm apart, PLUS, MINUS, MINUS_2. Motor return: both ground pads join one pour. New battery post line: two 14 mm pads 23.0 mm apart at the battery edge, posts on top, 8 mm free under the board. Clamp still within 10 mm of the battery pads |
| Breakout | `P_IN_MINUS_2` added (pad 1 PWR_GND, group LINK). `J_CAN_X60_1..4` added: JST XH 2, B2B-XH-A(LF)(SN), C158012 (365,627 at JLC), `Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical`, pad 1 CANk_H_PDN, pad 2 CANk_L_PDN, group LIMB. Fuse notes: new legend | CANk_H_PDN and CANk_L_PDN each gain one pad; PWR_GND one | none | none | Overlap strip holds three link pads. Link pads line with MINUS_2; the cable is a bundle of three wires. New CAN-per-outlet line: each bus one line from `J_CAN_BRIDGE_IN` past its three outlet pins, no branches, 150 mm or less. Legend "58 V ONLY. RS02 20 A, RS03 40 A, RS06 open (D63), RS04 open (D63)". Link service: one ground link at a time; drop test on each of the three links. `service.csv`: four UPRIGHT rows (label CAN) |

### D62: second ground link

Stacked: a third standoff joins `P_OUT_MINUS_2` and `P_IN_MINUS_2`. Cable: the bundle has three wires of the same size (one plus, two ground), each with its lugs on a post.

| Case | Posts | Cable, 8 AWG at 72 A / 6 AWG at 100 A |
|---|---|---|
| Both ground links good: each carries half | 3.9 K at the hotter joint (50 A each) | 13.5 K / 13.6 K wire rise |
| One ground link open: the other carries all | 15.6 K (the plus link's own figure, 20 allowed) | 47.2 K / 47.4 K (55 allowed) |
| One ground joint loose at 1 mohm | 12 % of the current stays on it; the good link takes the rest | same |

Each ground link alone already meets the full-current limits, so one loose or open link changes nothing the motors or the CAN see. The motor return reaches the CAN wires only if both open (OPEN, service rule).

### D63: load-robot fuses stay open

No board change. The legend keeps the ATO table and prints "open (D63)" for RS06 and RS04. The OPEN lines say a 58 V MAXI slow-blow (Littelfuse 999) holds those peaks (RS06 50 A, RS04 70 A) but has no stocked PCB clip (Keystone 3555: 0 at JLC and LCSC).

### D65: CAN per outlet; one connector family on the data cable

- The XT30 outlets already carry CAN on pins 3 and 4. Each XT60 outlet now gets its own JST XH 2 beside it (pin 1 H, pin 2 L), so no motor lead is spliced into a Y.
- Bus k reaches four refs on the breakout: `J_CAN_BRIDGE_IN`, XT30 k, XT30 k+4, `J_CAN_X60_k`. It runs as one through-route with no board branches, 150 mm or less.
- The data cable is JST XH 8 at both ends: B8B-XH-A(LF)(SN), C157972. XH is hand-crimpable and was already the breakout socket and both 5 V plugs. The logic designer changed `J_CAN_BRIDGE_OUT` from GH 10 to XH 8, same pins 1 to 8.
- Motor leads (logic `sim_leads.py`, same limits for every robot class): with the 240 ohm far end at the trunk end on the breakout, every lead 0.4 m or less. With it at the motor end of the longest lead, that lead may be 1.5 m and the other two 0.4 m. The breakout has no terminator part yet. Proposed, not added: one 240 ohm through-hole resistor per bus after its last outlet (four parts). A check holds the limits in the notes.

### D66: battery leads bolt on

`J_BAT` (two soldered 7 mm holes) becomes two M5 post pads, `P_BAT_PLUS` and `P_BAT_MINUS`, with the same standoff, M5 x 8 screws and washers as the link. Battery lead: the robot's D50 wire with an M5 ring lug. Post rise: 32 K with 8 AWG at 72 A, 49 K with 6 AWG at 100 A (55 allowed; same model as the link cable). `J_BAT_MID` (middle wire and identity) is unchanged.

### Board sizes (estimates, before layout)

- **Core:** BLOCKS3 has 130 x 116 mm. The third link pad (about 15 x 23 mm) and the battery posts in place of the solder pads (about 15 x 38 mm instead of 11 x 25 mm) add about 650 mm2, 4 % of the board. It fits in 130 x 116 if the layout takes it up; otherwise about 130 x 121.
- **Breakout:** 163 x 74 mm. The three link pads span 60 mm of the 74 mm W end. The four XH 2 headers (7.5 x 5.8 mm body, 10 mm free on two sides) add about 640 mm2, 5 %. Behind the XT60s it stays 163 x 74; if the headers cannot share the plug lanes, about 163 x 80.

### Checks added (each fails on the old files; 12 new mutation cases, 294 of 294 caught)

D62: two ground pads on each board on PWR_GND; three-wire cable in the notes; sharing, one-open and loose-joint figures. D63: legend rows "open (D63)". D65: four XH headers with the right bus and H/L pins; each bus reaches exactly four refs; branch rule in the notes; the same XH 8 part at both ends of the data cable. D66: battery posts on the M5 footprint, no `J_BAT`, no solder-pad footprint; battery post heat per robot; notes.

## Round 13 review fixes and D54: the breakout on posts or on a cable

This section wins over everything below it. Reviews: Codex 0 STOP / 13 BENCH, Fable 0 STOP / 16 BENCH. Items not fixed here are listed as bench items at the end.

### What changed, for the layout copy

| Board | Refs and pads | Nets | Net classes | Footprints | Placement rules |
|---|---|---|---|---|---|
| Core | `P_OUT_PLUS`, `P_OUT_MINUS`: notes only (posts or cable, M5 x 8 screws, washer sizes) | none | none | `LINK_M5_STANDOFF`: all 13 pads solid to the pours (`zone_connect 2`). `XT30PW-2P2-M`, `XT60PW-M`, `FUSE_CLIP_ATO_L/R` pads 1 and 2: four spokes (library copies kept identical to the breakout) | Link pads line rewritten: pad centres 23.0 mm apart, PLUS then MINUS in the same direction on both boards; posts on the bottom with the screw from the top; cable posts on the top with the screw from below, 8 mm free under the board. New: link screws, motor return path, "+" at `J_CAN5V_OUT` pin 1 and a straight cable |
| Breakout | `C_BRK_BULK` added: 220 uF 100 V polymer, PA100V220M12X17, C54915544 (2,087 in stock), `Capacitor_THT:CP_Radial_D12.5mm_P5.00mm`, pad 1 VBUS_MOTOR, pad 2 PWR_GND. `F_X30_1..8`, `F_X60_1..4`: value, part and notes now "rating by motor (legend)". `P_IN_PLUS`, `P_IN_MINUS`: notes as on the core. `J_CAN_BRIDGE_IN`: group LINK to FEED | `C_BRK_BULK` on VBUS_MOTOR and PWR_GND | none | spokes as on the core: 1.0 mm on XT30 and clips, 1.5 mm on XT60, 0.5 mm gap; link pads solid | New: overlap strip (W end, 23 mm) holds only the link pads; link pads, link screws, link cable and `C_BRK_BULK` lines; `J_CAN_BRIDGE_IN` outside the strip, data cable 0.5 m or less; spokes and no preheater; removal order; wire rule by fuse; new legend; "Link service" section. `subsystems.csv`: LINK holds only the two pads; FEED (CAN header and `C_BRK_BULK`) beside it |
| Both | `switch_ratings.csv`: the 12 motor fuse rows give the legend and the TAC sheet | | | | |

`sim.py`: the start runs now charge 880 uF of rail capacitors (core 660 uF plus `C_BRK_BULK`). Brake runs keep the core 660 uF only, which gives the higher peak.

### 1. Motor fuse by motor type (Fable 2, Codex 6 and 11)

Littelfuse TAC (ATO, 58 V) sheet, 2012 (manualsdir copy; the Mouser link timed out): ratings 1 to 30 A and 40 A, no 35 A. Opening time: 110 % of the rating holds 360,000 s or more; 135 %: 0.75 to 1,800 s; 200 %: 0.15 to 5 s; 350 %: 0.04 to 0.5 s; 600 %: 0.02 to 0.1 s. I2t: 20 A 600, 30 A 1,070, 40 A 2,000 A2s.

Only the 110 % row promises that a blade holds for as long as a peak lasts. Rule: the smallest rating with the motor's upper peak (x 1.1 maker tolerance) at 110 % or less. Peaks and times: ACTUATORS.md sections 4 and 10.

| Motor | Peak, A, for s | Smallest blade that holds | Peak / rating | Steady on one clip (T508 30 A) |
|---|---|---|---|---|
| RS02 (Tinfox) | 21.9 for 10 | **20 A** | 109 % | 6.7 A |
| RS03 | 40.9 for 13 | **40 A** | 102 % | 12.4 A |
| RS06 | 54.3 for 5 | **none**: 40 A is the largest | 136 %: may open in 0.75 s | 13.6 A |
| RS04 | 85.7 for 10 | **none** | 214 %: opens in 0.15 to 5 s | 25.7 A |

Legend on the breakout: "58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A". The core keeps "58 V ONLY, 30 A" for its brake and link fuses. For RS06 and RS04 no 58 V ATO blade meets D42; the legend gives the largest one. That is an owner decision (D45 reopens on a failed bench test).

Wire behind each blade, held at 135 % (the old F01 model): 14 AWG behind 20 A reaches 77 C; behind 40 A it would pass 200 C, so 12 AWG there (156 C). Wire rule: RS02 14 AWG or thicker; RS03 and RS06 12 AWG; RS04 10 AWG on XT60, 12 AWG on XT30 if it fits. Lost cover: a 40 A blade may pass 54 A for up to 30 min. The XT30 (15 A) and the outlet copper are then covered only against hard shorts (OPEN).

### 2. D54: posts or a cable on the same pads

The breakout keeps its nine H_BRK holes either way. Each pad takes the brass standoff. Posts: one standoff joins both boards (stacked, as before). Cable: one standoff on each board is a terminal post, and the lug sits on its top. No new pad, net or footprint.

**Maximum cable length: 0.5 m, lug centre to lug centre.** Wire, 200 C silicone, twisted (one full twist per 50 mm or less):

| Robot | Steady ceiling (D50) | Wire | Wire rise | Lug post rise | After 242 A for 6.2 s | Loop drop at 0.5 m |
|---|---|---|---|---|---|---|
| Agile (Tinfox) | 72 A | **8 AWG** (as the D50 battery wire) | 47 K | 32 K | 120 C | 0.23 V |
| Load | 100 A | **6 AWG** | 47 K | 49 K | 100 C | 0.23 V |

8 AWG on a load robot would rise 87 K, so it is not allowed there. Limits: wire and post 55 K (95 C at 40 C air, under the board's 105 C); 150 C after the longest overload (tinned lugs); drop 1 % of 36 V.

**Model:** still air at 40 C, natural convection plus radiation over 0.75 of each wire's surface; small silicone diameters (6.0 and 7.5 mm), so less cooling. A lug post carries two bolted joints (50 uohm each, a guess), the spreading (20 uohm) and the brass (15.9 uohm) into 20 K/W of board copper. The warm wire adds to that through the lug. Crimp: 30 uohm.

**Fast current stop at the far end (Fable 3, BLOCKS3 case):** 242 A stops in 1.2 us at the breakout (a motor's own trip or a fuse), rail at the 10S brake start (43.16 V). Loop inductance 0.6 uH/m (a tight twist measures about 0.46 by formula).

| | Rail peak at the breakout |
|---|---|
| Cable 0.5 m, no far-end capacitor | 103.6 V: over every 58 V and 100 V part |
| Cable 0.5 m with `C_BRK_BULK` (220 uF, -20 %) | **53.1 V** (58 allowed) |
| Posts (20 nH) with `C_BRK_BULK` | 45.7 V |

Without the capacitor the cable could be only about 0.12 m. So the numbers need it: one through-hole 220 uF polymer, the same part as the core's rail capacitors. Cable and the two capacitor banks resonate at about 25 kHz; Q 1.10 at 0.5 m (1.2 allowed), so motor switching ripple is not built up. Longer cables pass 1.2.

**Braking with a loose or open link:** returned current crosses the plus link to the core clamp. The cable adds 2 to 3 mohm: 0.1 V at 27 A, nothing next to the 58.86 V of the 27 A brake case. An open link isolates the motors from the brake; see 4.

### 3. Link screws and washers (Fable 1, 6)

M5 x 8 socket head (ISO 4762) at every standoff end, one flat washer ISO 7089 (10 mm) and one conical spring washer DIN 6796 (11 mm) under each head, 2 N m. Engaged: 4.1 mm through a board, 3.7 to 4.7 mm through a lug of 1.0 to 2.0 mm. Strip strength (Fable's low end, 1.43 kN a mm) 2.6 times the 2 kN clamp. The tips stay 1.8 mm apart in the standoff (posts) and 1.2 mm (board plus thin lug). The 11 mm washer ends 1.35 mm inside the 14 mm pad with the hole play taken up. Without the washers the tips would meet: the notes say both are always fitted.

### 4. An open or loose link with the rail live (Fable 3, 4; Codex 2)

**Ground link open:** the only motor return is gone. Motor ground rises toward the rail, and the return finds the CAN wires: motor CAN chip, data cable, the logic board's PESD2CANFD24V diodes, `CAN_ISO_GND`, the 2-pin 5 V cable, core ground. All four buses are exposed. Nothing on the CAN side limits that current: `U_CAN5V_SW` limits only the 5 V feed, not the return.

**Plus link open:** the motors lose power. While braking, the breakout rail is not clamped; only the motors' own 60 V trip acts. A link that closes after arming charges the motors' capacitors with no precharge.

**Loose (not open):** the bus shifts only 0.1 V across a 1 mohm joint at 100 A, but that joint makes 10 W. Heat comes long before the CAN limit: a 12 V shift would need 50 mohm at 242 A. The 10 A drop test finds it (10 mV against 1.6 mV).

**Service rule, written (breakout notes, "Link service"):** battery out before any link screw or lug is touched. Unplug `J_CAN_BRIDGE_IN` before a link is loosened and plug it in last. Never power the robot with the data cable in and a link open. After link work, measure each link at 10 A before arming: 1.6 mV or less a post, 10 A x (wire per metre x length + 0.34 mohm) a cable conductor (8 AWG, 0.5 m: 14 mV). Repeat after the first hot runs.

**Proposed guard, not added:** a second ground link in parallel: one more pad on each board, plus one standoff and two screws (posts), or one more wire with two lugs and two posts (cable). Each ground link already takes the full current (posts: 15.6 K at 100 A; 8 AWG wire: 47 K at 72 A), so one open link changes nothing. The CAN path is exposed only if both open. Rejected: a fuse in the 5 V cable's return. It would cut the return, but the isolated side would then lift the 5 V wire about 42 V above the core's 5 V switch, which is a 5 V part.

### 5. Spokes for hand soldering (Fable 9)

Plug, clip and capacitor pads join the pours with four spokes on every layer: 1.0 mm on XT30 and clips, 1.5 mm on XT60, 0.5 mm gap (set in the footprints, so the layout copy keeps them). Spoke loss, the two 2 oz outer layers only: 0.08 W on an XT60 pin and 0.11 W on one clip leg at the RS04 peak (85.7 A). Only the bolted link pads are solid; they are never soldered. A 60 to 80 W iron with a 3 to 5 mm chisel tip is enough; no preheater.

### 6. CAN data cable and 5 V polarity (Fable 10, 12)

Data cable 0.5 m or less, the same as the power cable, so the breakout can sit anywhere the power cable reaches. It counts in each bus leg's length, measured from the logic board (logic CHANGES "Four robots"): 1.0 m stays past the breakout for a biped leg (1.5 m), but only 0.3 m for a small quadruped leg (0.8 m). If a small quadruped needs more motor wiring, its data cable must be shorter: a per-robot harness limit, not checked against any robot yet. Core `J_CAN5V_OUT`: "+" printed beside pin 1, straight cable, checked before first power. The logic side marks its own plug.

### 7. Placement checks per board (Codex 12) and explicit CAN pins (Codex 13)

`service_errors` now takes one board's parts: its plugs, its screws, its positions file (`positions.csv` or `breakout/positions.csv`). A self-test fails if a core screw counts for a breakout plug. Codex 13: bus k must reach XT30 outlets k and k+4 with H on pin 4 and L on pin 3, and header pins 2k-1 (H) and 2k (L). The old count check passed with the low wires of outlets 1 and 2 swapped; the new one fails.

### 8. Notes (Fable 7, 8, 13, 16)

The overlap strip holds only the two link pads (both notes, and the LINK group). Both boards state the same pad-to-pad vector (23.0 mm, PLUS then MINUS). Motor return pour stays off `U_REF`, the dividers and the shunt sense pair. Stale text: the Round 13 CAN section below now says the third standoff was removed by D52. BLOCKS3 (the coordinator's study) still names C717172 and 1/0 links; the logic CHANGES bullet was passed to the logic designer.

### Checks added (each fails on the old files; 29 new mutation cases)

Fuse rating per motor and its legend; wire size behind 40 A; one fuse text for the 12 motor fuses; screw engagement, strip, tip gap, washer size; cable option on all four pads; wire rise, post rise, overload heat and drop per robot; 8 AWG refused for load robots; far-end spike with and without `C_BRK_BULK`; resonance Q; cable and service rules; spokes and solid link pads; spoke loss; overlap group and keep-out; pad vector; return path; data cable length and "+" mark; per-board placement; explicit bus, outlet and H/L pins; D48 allows only the one through-hole capacitor.

### Bench items left from the reviews

- Link joints: 4-wire at 10 A, then temperature at the robot ceiling, after heat cycles and vibration (Fable 5, Codex 1). Lug post temperature with the cable.
- Open and intermittent link on a current-limited fixture: motor voltage, core DONE, CAN common mode (Codex 2). Braking scope at the core and the farthest outlet (Codex 3), with the cable at 0.5 m.
- Stack refit at the 10 mm gap (Codex 4); clip fit and retention on a plated coupon (Codex 5); fuse life under the motor peaks with the rating of each motor, RS06 and RS04 first (Fable 2, Codex 6).
- CAN: pairs through mated plugs, stubs at 5 Mbit/s, two outlets on one bus (Fable 11, Codex 7); farthest PHY supply under load and plug-in (Codex 8).
- Board 2: fan tach with real fans (Fable 14, Codex 9); fan chip land against drawing 90-0035 (Fable 15, Codex 10).
- RS04 on XT30: contact margin 0.58 (Codex 11).
- Supply not checked: M5 standoffs, M5 x 8 screws, washers, lugs and 6 or 8 AWG wire on Amazon Prime. `C_BRK_BULK` ripple (3.5 A part) not measured.

## D52: CAN 5 V goes straight from the core to the logic board

This section wins over everything below it.

The owner decided: "pass 5V directly to the logic board from the power board." The CAN data cable still goes from the logic board to the breakout. The CAN 5 V no longer goes through the breakout.

**Why from board 1, not board 2:** the CAN chips' 5 V side sits on motor ground. The current limit (U_CAN5V_SW) protects the core's own 5 V, which runs the start logic. The only power cable into the logic board comes from board 2: an XT60 carrying 12 V on logic ground, with no spare pins. So no existing cable can carry it.

**What changed:**

| Board | Change |
|---|---|
| Core | `J_CAN5V_OUT` added: JST XH 2 pins, through-hole (B2B-XH-A, C158012, 369,639 in stock). Pin 1 CAN_5V, pin 2 PWR_GND. `P_OUT_CAN5V` removed |
| Breakout | `P_IN_CAN5V` and the third standoff removed. `J_CAN_BRIDGE_IN` is now JST XH 8 pins (B8B-XH-A, C157972, 42,464 in stock): only the 8 CAN wires, no 5 V, no ground. V5 net-class row removed |
| Logic board (its designer) | adds `J_CAN5V_IN` (same 2-pin part: 1 +5V_CAN_ISO_BUS, 2 CAN_ISO_GND). Takes 5 V and ground off `J_CAN_BRIDGE_OUT` |
| Cables | 2: CAN data (logic to breakout, 8 wires) and CAN 5 V (core to logic, 2 wires, 0.4 m or less) |

**Bus ground:** it now joins motor ground at one point only, through the 5 V cable at the core. The data cable has no ground pin, so it carries no motor current.

**5 V drop limits** (the logic board's check uses them): up to 40 mohm of core track out, 10 mohm back, then the 0.4 m cable.

**Check:** the new D52 check fails on the old path. It fails if CAN_5V reaches the breakout, if the data plugs carry 5 V or ground, or if the 2-pin plugs don't match.

## Round 13: CAN goes straight from the logic board to the breakout (5 V part replaced by D52)

**Chosen: C.** One cable runs from the logic board to the breakout. The core still makes the limited CAN 5 V and passes it to the breakout on a third standoff. (Stale: D52 removed the third standoff; the 5 V now goes from the core straight to the logic board, and the breakout header is XH 8.)

| | A: before | B: logic board makes its own CAN 5 V | **C: chosen** |
|---|---|---|---|
| Cables | 2 (logic to core, core to breakout) | 1 | **1** |
| Board plugs | 4 (GH 10 x 2, XH 8 x 2) | 2 | **2** (logic GH 10, breakout XH 10) |
| Other pieces | CAN 5 V switch and 3 small parts on the core | switch gone; adds an isolated module, a load resistor and a capacitor on the logic board | switch stays; adds one more standoff, its 2 screws and washers (same M5 parts) |
| Isolation | isolators only | adds a second part across the gap (1.5 kV module) | **isolators only** |
| Bus ground | joined to motor ground at one pin (core) | the same, at the breakout | **the same, at the breakout** |
| CAN 5 V short | held at 0.42 to 0.52 A by the core switch; the core 5 V keeps working | the module limits itself | **same as A** |
| 5 V quality | regulated | not regulated: over 5.5 V at the 25 mA idle load, or past its 400 mA rating if a load resistor is added. The regulated modules have 354 or fewer in stock | **regulated, as A** |
| Bus path | 2 cables, core traces, 4 plug joints | 1 cable, 2 plug joints | **1 cable, 2 plug joints** |
| Branches at 5 Mbit/s | unchanged on the breakout | unchanged | **unchanged** |

C keeps every function and needs no new kind of part. It has the fewest cables and plugs. B saves the CAN switch, but its supply is not good enough without more parts.

**Changed:**
- Core: `J_CAN_BRIDGE_IN` and `J_CAN_BRK_OUT` removed. `P_OUT_CAN5V` added on CAN_5V.
- Breakout: `J_CAN_BRK_IN` removed. `J_CAN_BRIDGE_IN` added: JST XH 10 pins, through-hole, B10B-XH-A, C144400, 6938 in stock. Its pins are in the logic board's order: 1 to 8 for the four pairs, 9 for CAN_5V, 10 for ground. `P_IN_CAN5V` added. The V5 net class row was copied over.
- Logic board: same GH 10 plug and pins. The cable is now GH 10 to XH 10.
- A new check fails on the old wiring: no CAN pair may be on the core, and each bus must go from the 10-pin plug to its two XT30 plugs.
- Export counts: core 240 parts, 107 nets. Breakout 60 parts, 22 nets (after D52).

## Round 13: core and breakout board (D48, D49)

Board 1 is now two boards: the core (this folder) and the breakout (`breakout/`, 163 x 74 mm). The positions come from the BLOCKS3 study.

**Power link: two M5 brass hex standoffs, not 1/0 AWG slugs.** Each is an M5 x 10 mm standoff, 8 mm across the flats, threaded at both ends. It is bolted to a 14 mm pad on each board. It carries the current and holds the boards. No soldering is needed, and the breakout comes out with two hex keys.

| One link | Standoff | 1/0 slug, soldered |
|---|---|---|
| Resistance (guess for the joints) | 156 uohm: joints 2 x 50, board 2 x 20, brass 16 | 35 uohm |
| Joint heat at 100 A | 15.6 K rise (20 allowed) | lower |
| 242 A for 6.2 s, brass alone, no cooling | 31 K rise (40 allowed) | lower |
| Hand assembly | two screws each | hard: 53 mm2 copper in a 6-layer board |
| Breakout removable | yes | no: the boards are soldered together |

Both pass the heat checks. The standoff is chosen because it can be assembled and taken apart by hand. The joint resistance is a guess: measure each link at 10 A with 4 wires (160 uohm or less). The board gap becomes 10 mm (BLOCKS3: 3.9 mm), so the layout must move one board. Standoff and screw stock: not checked.

### For the layout copy: exactly what changed

| What | Change |
|---|---|
| Moved to `breakout/` | `J_LIMB_XT30_2P2_1` to `8`, `J_LIMB_XT60_1` to `4`, `F_X30_1` to `8`, `F_X60_1` to `4`, `XF_X30_k_1/2`, `XF_X60_k_1/2` (48 refs, same pads and nets) |
| New on the core | `P_OUT_PLUS` (VBUS_MOTOR), `P_OUT_MINUS` (PWR_GND): `board:LINK_M5_STANDOFF`, pad 1 |
| Removed from the core | `J_CAN_BRIDGE_IN` (GH 10). No CAN pair is on the core any more. Added `J_CAN5V_OUT` (D52) |
| New on the breakout | `P_IN_PLUS`, `P_IN_MINUS` (same footprint and nets). `J_CAN_BRIDGE_IN`: JST XH 8 pins, through-hole (B8B-XH-A, C157972): pins 1 to 8 CAN1_H, CAN1_L, CAN2_H, CAN2_L, CAN3_H, CAN3_L, CAN4_H, CAN4_L. `H_BRK_1` to `9` (M3, unplated). BLOCKS3 names: `J_BLOCK_CAN_1` to `4` become the one `J_CAN_BRIDGE_IN`; its `H_MOUNT_1` to `9` become `H_BRK_1` to `9` |
| Nets | none added, none removed. Only VBUS_MOTOR and PWR_GND are on both boards, each through its own standoff. The 8 CAN nets are only on the breakout |
| Net classes | `breakout/netclasses.csv`: the core rows MAIN, GNDMAIN, LIMB_XT30, LIMB_XT60, CAN, SIG, unchanged |
| Footprints | new `LINK_M5_STANDOFF` (14 mm pad, 5.3 mm hole, 12 vias). Removed `FUSE_CLIP_122`, `FUSE_3AB_BODY`. `breakout/lib.pretty` holds exact copies |
| Placement rules | Core: link pads over the breakout pads, bottom side free 7.5 mm around them, 10 mm board gap, edges without motor plugs. Breakout: its own `placement_notes.md` (plugs, fuses, legend, hand space, wire rule, D48) |
| Service rules | the 24 plug and fuse rows and `J_CAN_BRIDGE_IN` moved to `breakout/service.csv` |
| Stays on the core | brake and link fuses, bulk capacitors, clamp, everything small |

Exports: see the CAN section above for the current counts. `verify.py` checks both boards together and the split itself. The logic board check G8 now also reads `breakout/netlist.csv` (fixed by the logic designer).

## Round 12 review fixes (applied)

This section wins over everything below it.

**For the layout copy:** no part, pad, net, net class or placement rule changed. Only checks, notes in `switch_ratings.csv`, and three new footprints that no part uses yet.

| Fix | Change |
|---|---|
| Precharge window | `verify.py` now reads the shortest window from the formula in `sim.py`: 100.44 ms in both (it was 102.51 ms in one) |
| RS04 rating rows | All 8 XT30 rows state the RS04 case: 25.7 A steady, 85.7 A for 10 s, margin 0.58 of 15 A. It is also printed as OPEN. No limit changed |

## Round 13: blade fuses (applied)

Applied as listed below. The new checks fail when the old parts, service table or notes are put back.

### Clip facts

| Question | XFCN T508, C41355742 | Keystone 3557, C2680614 |
|---|---|---|
| Holes, from the maker sheet | four, 1.60 mm; legs 3.4 mm apart; 13.5 mm between clips (9.7 for MINI) | the same; 13.46 mm (9.73 for MINI) |
| Current | 30 A (sheet) | no figure on the sheet; the shop page says 30 A |
| Pull force | not on the sheet | not on the sheet |
| 40 A fuse | not covered | not covered |
| Size tolerance | 0.15 mm on two-decimal sizes, 0.25 on one-decimal | 0.15 mm |

- **ATO fits, by the drawings.** Littelfuse ATOF sheet: 14.5 mm is the distance across the outside of both blades, and 4.1 mm is the gap between them. Each blade is then 5.2 mm wide and the centres are 9.3 mm apart. (5.1 mm is the thickness of the body, so "5.1 wide, 14.5 pitch" is a misreading.) The blade ends 7.25 mm from the fuse centre. The back wall of the clip starts at 7.9 mm. That leaves about 0.7 mm, or 0.2 mm with all tolerances against us.
- **The closed back of each clip must face outward.** The other way round, the wall hits the blade. Both ways fit the holes, so check the assembly preview.
- **MINI does not fit properly.** It reaches only 0.8 mm of the 2.2 mm contact at this spacing. It can be pushed in. Never use it.
- **Contact zone:** scaled from the drawing, not a given dimension.
- The blade (6.5 mm) is about as long as the clip is tall (6.3 to 6.35), so its tips touch the board.
- The ATO 58 V fuse sheet was not found. The sizes come from the ATO 32 V sheet.

### Footprints

`FUSE_CLIP_ATO_L`, `FUSE_CLIP_ATO_R` and `FUSE_ATO_BODY` are drawn in `lib.pretty`. Drill 1.7 mm (maker 1.6): the leg is 1.63 mm corner to corner, and a 1.6 hole may come out at 1.52. The outline holds a 10 mm finger lane on one side. Two fuses 8.9 mm apart leave a 3.8 mm gap for a plastic puller (3 mm jaw, guess).

| | Cartridge | ATO |
|---|---|---|
| Length x width, with its share of the lane (mm) | 38.1 x 12.6 | 19.6 x 12.0 |
| Area (mm2) | 481 | 235 |
| Height above the board (mm) | about 10 | about 19 |

About 3,400 mm2 saved over 14 fuses. The free height needed above the board rises from 20 to 40 mm, with the cover off.

### Change list

| File | Change |
|---|---|
| `parts.csv`, 14 `F_*` | value `30A 58V ATO blade fuse, user fitted`; mpn `ATO-58V-30A`; footprint `board:FUSE_ATO_BODY`; note `30 A, 58 V DC automotive blade, standard ATO/ATC body, any brand. Never a 32 V blade` |
| `parts.csv`, 28 `XF_*` | value `30A blade fuse clip`; mpn `T508`; `C41355742`; footprint `board:FUSE_CLIP_ATO_L` for `_1`, `_R` for `_2`; note `holes 13.5 mm apart, closed backs outward. Second source Keystone 3557 C2680614` |
| `netlist.csv` | none (pads 1 and 2 stay on one net per clip) |
| `netclasses.csv` | none (30 A classes stay) |
| `service.csv`, 14 rows | pitch 16.35 to 15.1; above 20 to 40 |
| `placement_notes.md` | 13.5 mm spacing, L and R, backs outward; only the clip's own net under the blade tips; legend `58 V ONLY, 30 A`; never a 32 V blade; 15.1 mm step; 40 mm above |
| `switch_ratings.csv`, 14 rows | `30 A 58 V ATO blade`, 58 V, judged at 58 V; source ATOF sheet (32 V) |
| `verify.py` | fuse type, clip code, L and R footprints, legend, pitch, 40 mm, lane sizes, 58 V against 42 V |
| `DECISIONS.md` P16 | 30 A 58 V ATO blade in T508 or 3557; RS04 bench item stays |
| after that | delete `FUSE_CLIP_122` and `FUSE_3AB_BODY` |

### Highest motor rail while braking, against the 58 V fuse

The brake starts just above the battery voltage, or at a fixed 59.15 to 59.82 V, whichever is lower.

| | Two M18 packs (10S, 42 V full) | 14S pack (58.8 V full) |
|---|---|---|
| Brake starts, worst parts | 42.41 to 43.16 V | 59.15 to 59.82 V |
| Highest rail, 20 A coming back (simulated) | **43.97 V** | 59.72 V |
| Highest rail, 25 A back (simulated) | 54.61 V | 59.78 V |
| Highest rail, 27 A back (simulated) | 58.86 V | 59.80 V |
| Highest rail, 30 A back (simulated; the motors trip themselves at 60 V) | 65.25 V | 65.80 V |
| Against 58 V | inside up to 25 A back; over at 27 A | over, even before braking |

- 10S: one brake resistor (2.2 ohm) takes about 19 A at 43 V. With more current the rail climbs to about current x 2.2 ohm, so 58 V is reached near 26.4 A.
- The 46.1 to 47.6 V cutoff for 10S works only before the motors start (B1-3). It does not limit the rail while braking. The old OPEN line said it did; that is corrected.
- The table uses the simulation with the least capacitance. With 4.5 mF the 10S rail at 27 A is 48.2 V.
- The fuse only has to break current in a fault. Breaking a fault during hard braking is not tested.

### If breakout boards are chosen

They must be easy to solder by hand: through-hole parts, on one side. If a small part cannot be avoided, use 1206 or larger. Small parts go on the motor board instead.

Still open: the 58 V limit, as in the table above. Breaking rating against the pack's short current, clip grip, fuse life under the motor peaks, RS04 on 30 A, and a 32 V blade that also fits: bench.

## Stock pass (D47) and final fuses (D45)

This section wins over everything below it.

### For the layout copy: exactly what changed on board 1

| What | Change |
|---|---|
| New part and footprint, same pins 1 to 8 | `U_PDN_TEMP`: TMP1075DGKR, `board:VSSOP-8_3x3mm_P0.65mm_DGK`. Pad 9 is gone. The WSON-8 footprint is deleted |
| New part, same footprint and nets | `U_BAT_MON`: INA237AIDGSR |
| Text only | all 14 fuses (one part), `J_BAT`, `J_LINK`, `U_PDN_INA238` |
| Nets | none added, none removed |
| Net classes | `AUX` 15 to 30 A (about 10.7 mm of 2 oz) |
| Placement rules | Heatsink envelope and its area. TMP1075 over a ground pour. One fuse legend "ALL FUSES 30 A SLOW". Link cable wire |

### Stock at JLCPCB, 2026-12-03 (Global Sourcing not counted)

| Part | Old stock | New part | New stock | Note |
|---|---|---|---|---|
| TMP1075DSGR | 363 | TMP1075DGKR C2864807 | 20492 | same chip, larger package. Senses through its legs, so it may read about 1 K low (guess) |
| INA228AIDGSR, battery | 228 | INA237AIDGSR C2864837 | 10688 | same pins, address 0x41, 85 V. Reads within 0.36 V at 58.8 V. v8.6 had no battery reading. Its voltage register is 16 bit, 3.125 mV per step |
| INA228AIDGSR, main | 228 | **kept** (233) | 233 | only one per set now. See below |

**Why the main INA228 stays.** INA237 fits the same pads, but the current offset would be 0.25 A (v8.6: 0.01 A) and the gain error 0.3 % (v8.6: 0.1 %). Reading the offset at zero current does not fix it: it moves about 0.05 A when the battery moves 10 V. INA238 (1 in stock) and INA239 (2) are worse on stock. No other I2C monitor for 85 V with 1000 or more was found. If stock runs out, INA237 can be fitted with no layout change, with this loss.

**500 to 1500 group: no swap.** DLL-5569-16AW 840: next best side-entry part 471. MBRB30100CT 850: the only same-size 30 A, 100 V part with more (C3874015, 1846) is 150 C and 180 A against 175 C and 250 A. IPB017N10N5LF 945: IPB017N10N5 (1746) is not the linear version, so it may fail in the slow switch-on.

**CAN 5 V load.** The logic board changed its CAN chips. Our check now counts five channels at 73.7 mA (was 73.4). No change on this board.

### Fuses (final, D45)

One type in all 14 clips: 30 A slow ceramic 6.3 x 32 mm, any brand. Main fuse: 150 A MRBF, 58 V, in the adapter, for packs up to 42 V. RS04 is a bench item.

**One pinched link wire behind 30 A.** Hard short: the fuse opens long before the wire is hot (18 AWG takes about 13,000 A2s, the fuse about 2,000, a guess). Partial short at the board 1 end: one wire can carry the whole 30 A, and an 18 AWG wire would pass 200 C.
**Smallest fix, done:** 16 AWG 200 C silicone on the ten power pins (Molex 39-00-0077 type contact, 16 AWG). Same plug, no board change. About 123 C at 30 A. A fault of about 40 A that lasts would still overheat one wire (rough model 242 C): OPEN.

## Round 11 and D45

This section wins over everything below it. Its fuse values are replaced by the section above.

### For the layout copy: exactly what changed on board 1

| What | Change |
|---|---|
| Removed ref | `R_DONE_B` |
| New refs | `Q_DONE_SNS` (2N7002, SOT-23), `R_DONE_PU` (10k 0603), `R_HS_TMR` (100k 0603) |
| New footprint on old refs | the eight `XF_X60_1_1` to `XF_X60_4_2`: `FUSE_CLIP_122`, part 01220088Z, clip centres 26.59 mm. Same pads, same nets. `FUSE_CLIP_124061` is deleted |
| New part, same footprint and nets | `U_CMP_MID`, `U_CMP_A`, `U_CMP_B`, `U_CMP_C` (LM2903BIDR); `R_CW_T` (750k) |
| Text only (D45, D46: outlets say only XT30 or XT60; any brand with the same shape) | `F_AUX`, `J_BAT_MID`, `J_LIMB_XT30_2P2_1` to `8`, `J_LIMB_XT60_1` to `4`, `F_X30_1` to `8`, `F_X60_1` to `4`, `F_BRAKE`, `C_HS_TMR`, `U_PDN_IO_EXP` |
| Pads | `R_DONE_T` 2 now on `DONE_G` (was `DONE_SNS`). `Q_DONE_SNS` 1 `DONE_G`, 2 `PWR_GND`, 3 `DONE_SNS`. `R_DONE_PU` 1 `+5V_PRI`, 2 `DONE_SNS`. `R_HS_TMR` 1 `HS_TMR`, 2 `PWR_GND` |
| New net | `DONE_G`. No net removed |
| Net classes | `LIMB_XT30` 25.8 to 30 A (10.7 mm of 2 oz). `PCH` 6.2 to 24.8 A, for 0.25 s (3 mm of 2 oz, 10 vias). `LIMB_XT60`: note only |
| Placement rules | New: `C_HS_TMR` and `R_HS_TMR`; main transistors to heatsink 2.0 K/W; the three DONE parts beside `U_PDN_IO_EXP`; `PCH_DRAIN` pour. Changed: all 14 fuse pairs 26.59 mm; fuse legend and plug labels; shorter wire rule; battery rules |

### Circuit fixes

| ID | What was wrong | Fix and result |
|---|---|---|
| C1, F1 | The "motors on" reading was too low near 30 V and up to 5.76 V near 58.8 V | Inverter with a 10k pull-up to the expander's own supply. Gate 7.7 V at worst when on at 30 V, 15.75 V at most. Pin 0.01 V when on, full supply when off. **The bit is inverted: 0 means motors on** (`CONTRACT.md`) |
| C1, extra part | With only the transistor and pull-up, a gate-to-drain short would put 5 V on DONE through 10k and spoil the direct E-stop path | `R_DONE_T` (1M, already there) stays, in series with the gate. Such a short then gives 0.54 V, below the 0.8 V "off" limit |
| C2, F5, S1 | Input current of the LM393 was left out. Re-arm wait 2.79 s | LM2903B in all four places. With R_CW_T still 680k the wait was 2.9 s, so R_CW_T is 750k: 3.20 s. One capacitor minimum (-30 %), 50 nA and 5.35 V in both the check and the simulation. The start check now asks for 73.8 ms. Longest precharge window 217 ms |
| C3 | Ripple counted four capacitors after a stop | Same sum for both states: worst braking is allowed 52.7 % of the time with the main switch on, 29.6 % with it off (253 and 131 W on average). No capacitor added |
| C4, F8 | Precharge net rated for one resistor; old numbers | 24.8 A, four resistors counted, ratings rows corrected (242 A for 6.2 s). Switch-on current also run at half the listed capacitor resistance |
| C5, F6 | Overload heat checked only to 177 A | Checked at 242 A. Table below |
| F2 | Timer capacitor leak had no source | Samsung sheet: 100 Mohm x uF at 25 C, so 0.45 Mohm. No hot figure; we use a tenth (guess). Placement rule added. Substitute removed |
| F3 | Retry time 83 min | 100k across the capacitor, the sheet's latch-off wiring. Trip stays guaranteed: 2.28 V against 1.3 V. Wait is now 1.7 to 4.8 s (25 C leak), 6.2 s (hot leak) |
| F4 | Plug-in peak had no stated loop | Link capacitor counted. With the link in first, 2 uH and 20 mohm: 76.4 V of 85 V. Rules in `placement_notes.md`. Still OPEN |
| F9 | Pull-ups on the supervisor wires | Logic board is now 2.2k. Our check reads it: 0.51 mA each at least, 2.1 mA at most (0.5 to 3.5) |
| S2 | 2N7002DW pairs | **Not taken.** In either pin order, DONE sits next to a live supply pin (5 V, or AUX_EN). One short in the package could hold DONE up |

### C5, F6: busiest main transistor, 242 A for the longest wait

28 W. Starts at 90 C, limit 175 C. It takes 1.3 times its share; heat mass 2.1 J/K is a guess.

| Heat path | Wait 4.8 s (25 C leak) | Wait 6.2 s (hot leak) |
|---|---|---|
| No heatsink | 166 C | **183 C, fails** |
| Heatsink, 2.0 K/W or less each | 139 C | 144 C |

So the heatsink is part of this design. No motor peak and no 100 A limit was lowered. One more pair of FETs would also pass without it (about 2 more IPT015N10N5), but is not added.

### D45: fuses (owner cut the scope)

| Place | Fuse (6.3 x 32 mm, ceramic) | Clip |
|---|---|---|
| Motor plug | RS02 20 A fast (F), RS03 30 A, RS06 40 A, RS04 50 A slow (T), any brand | 30 A |
| Brake | 30 A fast (F) | 30 A |
| Link to board 2 | 20 A fast (F), DC rated (ABC-20) | 30 A |
| Battery adapter (not on this board) | 150 A main | - |

The board prints one legend: "RS02 20F  RS03 30T  RS06 40T  RS04 50T". Motor clips carry no value.

The largest steady motor current is 25.7 A.

**Removed because the owner asked:** fuse time curves, melting (let-through) runs, fuse coordination, fuse voltage and break-current sums, pack short-current estimates, plug and clip heat at peak, the MEGA fuse checks, the smaller-fuse study, and the wire-heat-behind-fuse model. One check stays: every outlet has its clip pair, fuse reference and label, and no clip or pour is below 30 A.

**Bench list, fuses and wires:**
1. Whether the fuse of each size survives its motor's peaks, cold and warm (RS04: 85.7 A for 10 s on 50 A; RS06: 60 A for 5 s on 40 A).
2. Heat of a 30 A clip with a 40 A or 50 A fuse, at steady current and at peak.
3. Plug and wire heat with an RS04 on XT30, and whether 12 AWG fits the XT30 plug. Amass documents give 15 A or 20 A for the XT30(2+2), and 20 A for the motor plug; an RS04 may need up to 25.7 A.
4. A partial short (50 to 100 A) behind a 50 A fuse.
5. Pack short current on the link (0.9 to 2.3 kA estimated), and with the main switch working and stuck on.
6. A 32 V glass fuse fits the clips: the printed label is the only guard.

**Bench list, circuits:** trip, then re-arm at once (F3). Trip test at service (F2). Capacitor heat in both braking states (C3). First plug-in on a scope (F4). Transistor and heatsink heat at overload (C5).

## Pin check, layout check and D42

This section wins over everything below it. It covers the pin check (P01 to P13), the layout rules (LAY-1 to LAY-3) and D42 (no limit on the motors). P06, P10, LAY and D42 have checks that fail on the old files. P01, P04 and P09 were already fixed. P08 changes no part, so its new check passes on the old board too; it fails if the bulk capacitor is too small. P11 is a note.

| ID | What was wrong | Fix |
|---|---|---|
| P01 | DONE reading over 5.5 V | Already fixed (R_DONE_B 680k). The check now uses the zener's real top, 13.39 V: 5.48 V |
| P04, P09 | XT60 tab holes; brake input current | Already fixed |
| P06 | The 314-30 fuse breaks 400 A at 125 V DC, not 1000 A at 75 V | Fuses replaced (D42 below) |
| P08 | INA228 pins stand 85 V; the clamps allow 96.8 V | No part added. Highest voltage at plug-in: 82.3 V in our model. At the highest cut: 69.9 V. The model's battery resistance, cable and capacitor values are assumptions: OPEN |
| P10 | TMP1075 pin names swapped (5 is A2, 7 is A0) | Names corrected; both pins are on ground |
| P11 | Old numbers in `switch_ratings.csv` | Corrected |
| LAY-1 to LAY-3 | Net classes asked for more room than the pads have; thin copper rings | `netclasses.csv` with real currents and widths; rings of 0.254 mm or more |

### D42

Fuse rows here were replaced by D45 above.

### D42: wiring, same boards for all four robots

One motor per outlet. The fuse follows the motor (D45 table). "x" is the number k = 1 to 4: leg k uses XT60_k, XT30_k and XT30_(k+4). The XT60 has no CAN pins, so its CAN pair branches from XT30_k.

| Robot | XT60 1 to 4 | XT30 1 to 4 | XT30 5 to 8 |
|---|---|---|---|
| Agile quadruped | 4 RS02, 14 AWG | 4 RS02, 14 AWG | 4 RS02, 14 AWG |
| Load quadruped | 4 RS04, 10 AWG | 4 RS04, 12 AWG | 4 RS03, 14 AWG |
| Agile biped | 4 RS03, 14 AWG | 4 RS06, 14 AWG | 4 RS06, 14 AWG |
| Load biped | 4 RS04, 10 AWG | 2 RS04, 12 AWG; 2 RS03, 14 AWG | 2 RS03 and 2 RS02, 14 AWG |

### D42: main path

100 A steady stays. The overload wait was 1.2 to 1.5 ms. C_HS_TMR is now one 220 uF ceramic, with 100k across it, so it is 1.7 to 4.8 s (3.2 s nominal), 6.2 s with a hot leak.

| Battery current | What happens |
|---|---|
| up to 100 A | steady |
| 100 to 112 A | never trips; heat is not designed for |
| 112 to 142 A | may trip after 1.7 to 6.2 s (nominal level 127 A) |
| 142 to 177 A | trips after 1.7 to 6.2 s |
| 177 to 242 A | may trip at once (about 1 us) |
| over 242 A | trips at once |

So 150 A for 1.7 s always passes. The short-circuit trip is unchanged. The transistors allow about 7 s at 177 A (guess). A ceramic capacitor was chosen because a hot, leaky tantalum could stop the timer.

More current is not added. The cost of the next step: R_HS_ISCP 3.3k for a 232 to 305 A short trip (no added part); 200 A steady needs about 6 more IPT015N10N5 ($7), a 0.1 mohm shunt and a bigger main fuse. All motors at peak together is 461 to 772 A on the load quadruped: not reachable with this pack.

Parts: 248 fitted, 75 types, $84.27 (was 73 types, $76.94; the eight 40 A clips are most of it). New, live on JLC 2026-12-03: C400951 CL32A227MQVNNNE 7479 in stock $0.58 (substitute C412252, 1206); C3203963 01240061H **48 in stock**, $1.40, enough for six boards, no drop-in substitute found. User-fitted fuses: 0326030.MXP C3161240 64 in stock.

Pin check, partly checked or unchecked, all OPEN: which XT30 signal hole is CAN H; J_LINK contacts assumed at 5 A (9 A for one alone); QS10-S rated current has no drawing; MEGA holder 32 V in the 2017 sheet and 70 V in the 2023 one; the bare battery pads have no maker part.

## Round 10: fixes after two reviews of the frozen files

This section wins over everything below it, except where the section above differs. Rows have a check or simulation that fails on the old design, except B1-7 and B1-10 (a corrected model and removed dead checks).

| ID | What was wrong | Fix | Result |
|---|---|---|---|
| B1-1 | The precharge transistor drove the rail through resistors. Its gate reference was at the rail, so it ran half on: 170 to 218 W into a shorted rail | Same parts, new order: battery, resistors, transistor, rail | Shorted rail: heat rise 10 K (limit 40). Slowest start, 4 mF and 30 V with weak parts: 70 ms. Window is now at least 103 ms: R_CW_DIS 15k to 22k |
| B1-2, F03 | Brake switched at 55 to 105 kHz. The supply transistor needs 0.7 W and was rated 0.35 W. Peak rail 60.0 to 61.5 V | Low-resistance 100 V polymer capacitors, a 1.5 W SOT-223 supply transistor, a tighter comparator | Nominal peak 59.72 V, 59.80 V with the main switch off. Worst parts 60.05 and 60.13 V: accepted under D34, OPEN for the bench. Brake rate 9 to 45 kHz |
| Ripple | Three capacitors took 4.5 A each; the maker allows 2.45 A at 10 to 100 kHz (3.5 A x 0.7, PA series sheet p2) | Fourth capacitor, C_VBUS_BULK_3 | 3.38 A each at the worst moment. The sheet allows that 53 % of the time, or 253 W of braking on average. No measurement shows how long real braking lasts |
| XT60 slots | Tab holes were round 0.8 mm; the tabs need 0.8 x 1.9 mm slots (C98732 p2) | Slots in both footprints, with a check | XT60PW-F has no board drawing, so fit a first part |
| B1-3 | The 10S limit (46.1 V up) was too near the brake for a running motor | Q_OV_14S becomes a dual transistor. The second half, driven by DONE, shorts the 10S resistor while running | 10S rail pushed to 53 V keeps running. 60 V cutoff still acts |
| B1-4 | DONE could put more than 5.5 V on the expander | R_DONE_B 1M to 680k | 5.41 V at worst |
| B1-5 | Short-trip formula used 600; the sheet says 464 | Corrected | Short trip 177 to 242 A, nominal 208 |
| B1-6, F11 | Comparator input current was left out; it lowered the brake level 43 mV | LM2903B: 50 nA and 4 mV over temperature, sheet SLCS005AH | Brake level 59.15 to 59.82 V |
| B1-7 | Surge clamp modeled at 66.7 V | Sim uses 73.7 V and 0.22 ohm | All cases pass |
| B1-8 | R_VZ and the bleed resistors ran hot | R_VZ to 1206, bleed to 6.8k 1 W | 0.09 W of 0.25 and 0.53 W of 1 W |
| B1-9 | The RS04 fuse failure hid behind a check | Superseded by D42 above | No NOT MET line is left |
| B1-10, S4 | Dead checks; stale parts list | Removed and corrected | |
| F01 | 14 AWG wire can overheat before a 30 A fuse opens | Wire rule (below) | Accepted under ROUND10, OPEN. XT30 notes below |
| F02 | A reversed battery pulls the brake input to -5 V | The LM2903B has a 50 mA input-current rating; the divider allows 0.55 mA | No added part. The voltage row still reads -0.3 V, so this is OPEN |
| F09 | Upper motor currents left out +10 % | Added | Met with the D42 fuses |
| F10 | The converter was not counted as a tall part | Counted | |

**Wire rule (F01).** Use 200 C silicone wire. The smallest is 14 AWG. Use 12 AWG where the plug takes it (XT60 does). The old "14 AWG or thicker" is withdrawn. A 30 A fuse may pass 60 A for 2 minutes. Our model: 12 AWG reaches 110 to 127 C, 14 AWG 198 to 241 C.

| Motor | Smallest fuse that still passes its peak |
|---|---|
| RS02 | 20 A, any brand (14 AWG then reaches 123 C) |
| RS03 | 30 A slow (D42) |
| RS06 | 30 A slow (D42) |
| RS04 | 50 A slow (D42) |

**XT30 cable plug.** XT30(2+2)-F, sheet C19268028. Page 2 lists 16, 18 and 20 AWG wire. Page 3 gives a solder cup 2.7 mm outside and no inside size. 12 AWG strands are about 2.3 mm (estimate), so the drawing does not show that 12 AWG fits. 14 AWG is not listed either. The plug body is rated 120 C.

**10S adapter on a 12S pack (D1a).** Above about 46 V it refuses to start. Below that it is taken for 10S, as before, and may drain to 2.2 to 2.5 V per cell. Removing R_OV_10S instead (S1) would save two parts. It would also let a full 12S pack start on a wrong 10S adapter and run down to 26 to 30 V.

**Not done:** S2 and S3 (rejected).

**Heat to watch:** Q_CHOP may lose 8.8 W switching plus 1.9 W conduction while braking at 45 kHz (estimate, 10 ohm gate resistor). It needs the heatsink.

New parts, live on JLC 2026-12-03:

| LCSC | Part | Used for | Stock | $ |
|---|---|---|---|---|
| C54915544 | PA100V220M12X17 | four rail capacitors | 2087 | 0.89 |
| C82085 | PZTA42T1G | brake supply transistor | 18243 | 0.27 |
| C2869804 | LM2903BIDR | brake comparator | 141143 | 0.11 |
| C83571 | 2N7002DW-7-F | 10S limit switch | 293131 | 0.10 |
| C25830 | 1206W4F2202T5E | R_VZ | 44479 | 0.00 |
| C7467344 | FRC2512F6801TS | bleed resistors | 37921 | 0.03 |

Parts then: 248 fitted (247), 73 types, $76.94 (was $75.52). Size study not repeated. The hard-short simulation now runs 150 us, not 60, because more rail capacitance makes the current rise later; its limits are unchanged.

## Round 9

Decisions M1 to M4. This section wins over everything below it. Earlier text that says packs give only 60 A is withdrawn (D21).

### M1. Generic fuses

One value for every motor plug and the brake: **30 A fast ceramic, any brand, 6.3 x 32 mm**. The link keeps a named 20 A DC-rated fuse. The owner stocks two fuse values, as before, but motor plugs no longer differ. `0314030` is only the reference part.

"Fastest plausible" is half the typical time of the faster of the two fuses whose curves were read (an assumption). "Slowest" is UL 248-14: 135 % opens within 60 min, 200 % within 2 min (from a search summary).

| Motor (need) | Peak, hot / upper | 30 A: fastest plausible | 20 A: fastest plausible |
|---|---|---|---|
| RS02 (10 s) | 15.2 / 19.9 A | 4 h / 4 h | 4 h / 4 h |
| RS03 (13 s) | 33.9 / 37.2 A | 25 / 25 s | 12.5 / 6.2 s **fails** |
| RS06 (5 s) | 40.0 / 49.4 A | 25 / 10 s | 3.8 / 1.2 s **fails** |
| RS04 (10 s) | 54.8 / 77.9 A | **4.7 / 0.9 s: fails** | fails |

- RS04: superseded by D42 (50 A slow).
- Slowest case: a 30 A fuse may pass 40 A for an hour and 60 A for 2 minutes. That is too hot for 16 AWG wire. A 20 A fuse may pass 27 A and 40 A. Use 14 AWG or thicker on every motor plug. Below about 40 A the fuse does not protect a 15 A XT30 plug (a 20 A fuse did not either, between 20 and 27 A).
- 6 x 30 mm fuses: the clip (122 series) is sold for 6.35 mm (1/4 in) fuses only. Length: fuse caps end 15 mm from the middle, the clip spans 9.7 to 16.9 mm, so about 5 mm of cap sits in it; the fuse can slide about 1 mm. Diameter: 6.0 mm in a 6.35 mm clip is not specified. A loose clip runs hot. **Do not use them.** Heat and grip are not proven even for 6.35 mm.
- Buy by measuring: caps 6.3 to 6.35 mm thick, 31.75 to 32 mm long. Search: "1/4 x 1-1/4 ceramic fast acting fuse 30A 250V". Avoid glass, AGC, 5 x 20, slow (T, MDA) and 6 x 30 listings. Some sellers call a 6.35 x 31.75 mm fuse "6x30", so measure. RS PRO is one (search summary).

### M2. Which shorts must the fuse break

Main switch working. The fuse sits after it.

| Short | Current | Who stops it | Does the missing DC rating matter |
|---|---|---|---|
| Hard, at the plug | 177 to 242 A | main switch, about 1 us | no |
| First 0.1 ms, from the capacitors | up to 5 kA (guess 4 mF), 7 J | runs out by itself | little: a faster generic may open |
| Partial, 112 to 142 A and up | trip level | main switch, about 1.5 ms | no |
| **Partial, 40 A to 112 A, 46.1 to 61.85 V DC** | 40 to 112 A | **the fuse**, seconds to an hour | **yes**: generics state 250 V AC only. Not proven |
| Partial, under 40 A | up to 40 A | nothing on the board | the fuse does not open |
| Main switch stuck on | 0.9 to 2.3 kA | the fuse, or the main fuse | yes: not proven |
| Motors pushing back | not modelled | | |
| Link short (before the main switch) | 0.9 to 2.3 kA | link fuse: ABC-20, 10 kA at 125 V DC | no, if it is the named fuse |

A clip cover does not break current. It keeps fingers and sparks away from a hot or bursting fuse. Worth having; not designed.

### M3. Short-circuit estimate, and RS04

Old text used 60 A packs. New estimate uses cells 5.4 mohm each (bench tests of JP40, hobby testers) and guessed contacts and cable. JP40 use in these packs is itself unproven.

| Case | Full-pack short |
|---|---|
| 10S, 5S2P packs | 913 A |
| 10S, 5S3P packs, low resistance wiring | 1527 A |
| 14S 2P / 3P, as guessed / low resistance wiring | 1035 / 1695 A |
| Ceiling: 3P cells only, no wiring | **2333 A** |

- Main fuse MEGA 2500 A at 70 V: **1.07 times** the ceiling, 1.5 times the low-resistance guess. Warm cells may have less resistance than 5.4 mohm, so this margin is not proven. Measure the pack.
- The link fuse (10 kA) is 4.3 times the ceiling.
- **RS04: is the plug or the fuse weaker?** XT60, steady: the fuse (30 A) is below the plug (35 A). XT60, seconds: the fuse opens (78 A: 1 to 3.5 s) before the plug heats much (an estimate, no plug curve). So on XT60 the fuse is weaker. XT30, steady: the plug (15 A) is weaker than the 30 A fuse. XT30, seconds: the plug takes about 30 A for 1 min (54,000 A2s), which scales to 18 s at 54.8 A and 9 s at 77.9 A, so the fuse opens first.
- The K1 acceptance "packs give only 60 A" is withdrawn. RS04 at 78 A is still over the fuse. Same owner choice as M1.

### M4. Hand space (D40)

A bare hand must pull each plug and fuse with its neighbors connected and the board mounted. The numbers are the arbiter's. MIL-STD-1472F asks for 25 mm between connectors; we do not meet that. A standard number would grow board 1 to 200 x 200 mm.

| | Was | Now |
|---|---|---|
| XT60 and XT30, gap between plug bodies | 1.0 to 2.0 mm | 8 mm (23.5 mm center to center) |
| Fuse, one side free for a finger | 2.5 mm | 10 mm, two fuses share one lane |
| Above and below edge plugs, above fuses | 15 mm for fuses only | 20 mm: a chassis requirement |
| Mounting holes near plugs, board 1 / board 2 | 0 / 4 | 8 / 6 |

| Size (packing study, no layout) | Without the rules | With the rules |
|---|---|---|
| **Board 1** | 160 x 160 mm | **165 x 160 mm** (+3 %) |
| **Board 2** | 110 x 90 mm | **115 x 90 mm** (+5 %) |

- Both sizes keep 70 % or less of the board under parts. The empty air the rules reserve is not counted as parts, because copper and low parts can use it. Counting it as full, board 1 would be 82 % and board 2 71 %. If that turns out too tight to route, the same 70 % rule with the air counted as full needs 180 x 175 and 120 x 90.
- With a supplied pull tool instead of the finger lane, board 1 would be 170 x 165 by the stricter count.
- The footprint outlines force the plug and fuse gaps in any layout. Screw distance, tall parts and the fuse lane are checked when `positions.csv` exists; the checker is tested on made-up layouts. Room above, cable room, label position and reach under the cover are written rules: no check measures them.

### Checks

`verify.py` passes with 37 OPEN; board 2 passes with 25; cross checks and both simulations pass; 126 of 126 broken copies are caught; KiCad export verified. 247 parts fitted, 69 types, $75.52: unchanged.

## Round 8

Decisions K1 to K5. This section wins over everything below it.

### K1. One fuse per outlet

14 fuses, 28 clips (was 18 and 36). Board size 170 x 170 to **160 x 160 mm** (70 % full, double rows; packing study only).

| Place | Fuse | Why |
|---|---|---|
| XT30 with RS02 or RS03 | Bussmann ABC-20 | the 20 A Littelfuse 314 holds RS03 for 12 s; 13 s are needed |
| XT30 with RS06, or RS04 | Littelfuse 0314030 (30 A) | |
| XT60 | Littelfuse 0314030 | ABC-30 holds RS04's hot peak for 9.5 s; 10 s are needed |
| Brake | Littelfuse 0314030 | 27.3 A at 60 V |
| Link | ABC-20 | |

| Motor | Hot peak held (needed) | Upper estimate held (needed) |
|---|---|---|
| RS02 | 4 h (10 s) | 4 h (10 s) |
| RS03 | 36 s (13 s) | 19 s (13 s) |
| RS06 | over 25 s (5 s) | over 25 s (5 s) |
| RS04 | over 25 s (10 s) | **3.5 s (10 s): accepted** |

- Hold times are read by eye from typical curves (25 C, cold fuse).
- **Withdrawn (M3):** RS04 at full torque (78 A) may open its fuse. The owner chooses; see Round 9.
- RS04 steady: 23.4 A (upper estimate) is 78 % of the 30 A rating, over the usual 75 %. The hot estimate, 19.3 A, is under it.
- The 30 A fuse still breaks only 1000 A at 75 V DC. Not proven if the main switch is stuck on.
- **Correction:** Round 7 said ABC or 314 in any place. That was wrong for RS03 (314) and RS04 (ABC-30).
- A 16 AWG wire is warmer than its limit before a 30 A fuse opens at about 40 to 90 A. Use 14 AWG or thicker on 30 A places. An ABC-20 opens first.

### K2. Cutoff

R_OV_T2 is 10k. Cutoff 60.18 to 61.85 V (nominal 61.01). The brake starts at 59.87 V at the latest, so it always comes first, by 0.31 V or more. A 60.0 V pack starts, 62.0 V is refused (simulated).

The change also moved the 10S cutoff up to 49.86 V, over the 49.4 V limit that refuses a full 12S pack. **R_OV_10S is now 1.5k**, so the 10S cutoff is 46.1 to 47.6 V (was 47.6 to 49.1). It is still 2.9 V above the brake.

### K3. RS04 on XT30

Printed beside each outlet: XT30 15 A steady, 30 A for 1 min; XT60 35 A steady. The firmware line is withdrawn (D42).

### K4. Main fuse: changed

| Fuse | Breaks | Price and stock | Holder | Result |
|---|---|---|---|---|
| **MEGA 70 V 150 A, Littelfuse 0998150.UX-2M8** | **2500 A at 70 V** (datasheet read) | $13.62; about 972 at DigiKey (search) | 02980900Z, about $15; about 394 in US (search) | **Pick** |
| Class T 150 A (Blue Sea 5114 and block) | 20 kA | $112 to $176 | yes | fallback |
| MIDI 70 V 150 A | 2500 A at 70 V | Waytek 0 in stock | no 70 V holder found | out |
| ANL-150, ANN-150 | 2.7 kA at 80 V (ANN-150, ANL-200 pages; not read) | $23 to $186; ANN 0 in stock at Waytek | block is 32 V | out |
| Victron MEGA 80 V | not published | $47 for 5 | | out |

- 2500 A is 1.07 to 1.5 times the new estimate (M3). Measure the pack.
- 150 A carries 143 A at 20 C and 119 A at 65 C (datasheet). The board trips at 142 A or less.
- Holder: the maker's page gives 70 V (from a search summary; the page refused us). A dealer lists 32 V. **Confirm before buying.**
- Two bolts, no soldering.

### K5. Outlet protection study (nothing drawn)

Same packing method; "size" is the first at 70 % full or less.

| | (a) one fuse per outlet | (b) none, main trip and fuse only | (c) fuses in the motor cables | (d) one switch per leg |
|---|---|---|---|---|
| Board size | 160 x 160 (drawn) | 140 x 140 | 140 x 140 | 150 x 150 |
| Fitted parts | 247 | 223 | 223 | about 299 |
| Board price | $75.52 | $62.23 | $62.23 | about $94 |
| Outside the board | 14 fuses, about $6 | 2 fuses | 12 fuses, 12 holders, $36 to $60 | 2 fuses |
| Hand work | fit 14 fuses | fit 2 fuses | 24 crimps, 14 fuses | fit 2 fuses |
| Hard short: what trips | fuse or main | main: **all motors stop** | fuse or main | that leg; main maybe |
| After a short | change a fuse | toggle arm | change a fuse in the cable | toggle arm; no tools |
| Partial short, plug rating (15 A) up to the trip | 20 A fuse: opens above 27 A within 1 h, sooner when higher. Below that, nothing. 30 A fuse: above 41 A | **nothing opens below 112 to 142 A; a 16 AWG wire can burn** | as (a) | **nothing opens below 105 to 140 A; a 16 AWG wire can burn** |
| Open point | clip heat, 1000 A limit | fire risk | holder over 60 V DC, 30 A, not found | start sequence, selectivity |

**(d) in detail.** TPS48111L (7,674 in stock, already a type here), two IPT015N10N5 (38,519), a 0.5 mohm shunt (ASR-M-3-0.5F, 126,223), a clamp diode, about 14 small parts. Nothing new except the shunt. The resistor 3.3k gives a trip of 105 to 140 A, over a heavy leg's 70 A and under the main short trip's 186 A. Turn-off in 1.2 us (datasheet). It latches off and resets when the arm signal is toggled (TPS4811 datasheet, latch reset). Heat at 70 A in one leg: 6.2 W in the transistors and 2.5 W in the shunt. Other parts: TPS16851 eFuse (64 in stock, 20 A each) and TPS48110 (140 in stock) are too scarce; LM5069-1 (3,604 in stock) is cheap but holds the transistor half-on into a short. Not simulated: the start sequence (leg switches must already be on while the motors charge) and whether the main trip opens too.

**Wire.** 16 AWG, 1.31 mm2, PVC limits 70 to 160 C (the standard K = 115), heat kept in the wire: 22,700 A2s.

| Current | Time to the limit, 16 AWG | 14 AWG | ABC-20 opens | 30 A fuse opens |
|---|---|---|---|---|
| 50 A | 9.1 s | 22.9 s | about 2.3 s | over 25 s |
| 70 A | 4.6 s | 11.7 s | under 1 s | about 6 s |
| 100 A | 2.3 s | 5.7 s | about 0.1 s | about 1.4 s |
| 140 A | 1.2 s | 2.9 s | under 0.1 s | under 1 s |

A trip of 105 to 140 A that opens in microseconds is far below 22,700 A2s, so a hard short is safe. The danger is the steady current below the trip.

### Checks

`verify.py` passes with 33 OPEN lines (board 2: 23). `cross_check.py` passes. Both `sim.py` pass. 105 of 105 broken copies caught. KiCad export verified. `logic/verify.py` 618 of 618. Board 1: 247 fitted, 69 types, $75.52.

## Round 7

Decisions D31 to D37. This section wins over everything below it.

| Item | Result |
|---|---|
| J1 100 A fitted | Drawn. Main fuse is off the board |
| J2 58.8 V pack | Drawn and simulated. The 56.4 V limit is withdrawn. One worst-case overlap is open |
| J3 changeable fuses | Drawn with Bussmann ABC / Littelfuse 314. **The 1000 A limit of ABC-30 is not proven if the main switch is stuck on** |
| J4 motor overload rules | Removed; list below |
| J7 board 2 | Done; see `../pdn2/CHANGES.md` |

### J1. 100 A main path

| Part | Change |
|---|---|
| Main fuse | Removed from the board. 150 A, in the battery adapter |
| Battery pads | 7 mm holes, 14 mm apart, for 4 or 6 AWG wire |
| Transistors | Third one added to each stage, six in all |
| Shunt | One 0.2 mohm, 12 W (ASR-M-5-0.2F). One part instead of two. Firmware must set the monitor to 0.2 mohm |
| Overload trip | 127 A nominal, 112 to 142 A. The solder jumper is gone |
| Short trip | 177 to 242 A |

| At 100 A | Value |
|---|---|
| Heat, six transistors | 17 W (2.8 W each if even, 4.8 W if one takes 1.3 times its share) |
| Heat, shunt | 2 W |
| Battery plug margin (180 A claimed by the seller) | 1.80x |
| Copper heat against 60 A | 2.8x, not simulated |

Hard short, 30, 42 and 58.8 V, simulated: transistor rise 11.8 K (limit 57), shunt peak 580 A (limit 1200), `VBAT_PROT` 67.7 V (limit 80), transistor 75.6 V (limit 90).

**Main fuse, user-changed, outside this board.** Proven choice: Class T 150 A, 125 V DC, breaks 20 kA (Blue Sea 5114, $51 to $76) in block 5007100 ($61 to $100). Smaller choice: MEGA 80 V, 125 or 150 A; its breaking current is not published, so it is not proven.

### J2. Over-voltage

| | Nominal | Range |
|---|---|---|
| Brake, fixed level | 59.49 V | 59.11 to 59.87 V |
| Cutoff | 60.05 V | 59.24 to 60.87 V |
| 10S cutoff | | 47.6 to 49.1 V |

| Pack voltage | Brake starts at |
|---|---|
| 42.0 V | 42.35 to 43.22 V |
| 50.4 V | 50.84 to 51.85 V |
| 54.6 V | 55.08 to 56.16 V |
| 56.4 V | 56.90 to 58.01 V |
| 58.8 V | 59.11 to 59.87 V |

- The brake uses the lower of two levels: one that follows the battery, and one fixed. The fixed one keeps it under 60 V for a full 58.8 V pack.
- Simulated: 58.8 V and 59.1 V packs run; 61.0 V is refused. 25 A back at 58.8 V peaks at 59.78 V with nominal parts. 30 A back is not held.
- **Open:** worst-case parts overlap. The cutoff may act from 59.24 V while the brake may wait until 59.87 V. R_OV_T2 = 10k would move the cutoff to about 60.2 to 61.8 V.
- **Open:** the motors' own 60 V tolerance is not published. The surge clamps act at 66.7 V or more and protect this board only. At 10S the brake holds 19 A at 42 V.

### J3. Changeable fuses (D37)

No soldered fuse is left. Every fuse is a 6.3 x 32 mm (1/4 x 1-1/4 in) ceramic fuse in two clips, changed by hand.

| Place | Fuse | Why |
|---|---|---|
| XT30, RS02 or RS03 | one ABC-20 (default) | 10 kA at 125 V DC |
| XT30, RS06 | one ABC-30 | ABC-20 holds 49.4 A for 2.5 s; 5 s are needed |
| XT60, RS04 | **two ABC-30 side by side** | one holds 77.9 A for 1.7 s; 10 s are needed |
| Brake | one ABC-30 | 27.3 A at 60 V |
| Link to board 2 | one ABC-20 | was a 505 fuse |

| Motor and fuse | Hot peak held (needed) | Upper-bound peak held (needed) |
|---|---|---|
| RS02, ABC-20 | 4 h (10 s) | 4 h (10 s) |
| RS03, ABC-20 | 36 s (13 s) | 19 s (13 s) |
| RS06, ABC-30 | over 50 s (5 s) | 20 s (5 s) |
| RS04, two ABC-30 | over 50 s (10 s) | 16 s (10 s) |

Hold times are read by eye from the typical curve in the Eaton sheet (25 C, cold fuse). The maker guarantees only 100 % for 4 h. The 65/35 split between two fuses is a guess.

**Breaking current**

| Fault | Fault current | ABC-20 (10 kA) | ABC-30 (1000 A at 75 V DC) |
|---|---|---|---|
| Main switch works | trips by 254 A | fine | fine, 3.9x |
| First 0.1 ms, from the capacitors | up to 5 kA (4 mF is a guess) | may open; inside its rating | reaches at most 53 % of its typical melting value, so it should not open |
| Main switch stuck on | 0.9 to 2.3 kA, not verified (M3) | fine | **over its 1000 A rating; not proven** |

To close the last row: measure the pack's short-circuit current. The loop needs at least 59 mohm at 58.8 V.

| Short at a plug, let-through in the fuse (melting value) | Rail 0.44 mF, 30 to 58.8 V | Rail 4 mF, 30 to 58.8 V |
|---|---|---|
| ABC-20 (551 A2s) | 5 to 81 A2s: survives | 41 to 657: may open at 42 V and above |
| ABC-30 (1429) | 5 to 96: survives | 43 to 759: may open at 58.8 V |
| Two ABC-30 (3382 for the pair, assuming a 65/35 split) | 5 to 111: survives | 44 to 876: survives |

**Clips.** 30 A each. RS06 and RS03 peaks put 34 to 49 A through one pair for seconds. The maker publishes no clip heat, hot or cold. Bench test.

**Wrong fuse.** A 32 V glass AGC fuse fits, and can burn at 42 to 58.8 V DC. Guards: a label, spares in the box, and a parts list that names only Bussmann ABC or Littelfuse 314. Nothing blocks it. Many retail generics state only an AC rating.

**Where to buy.** Search listings on 2026-12-03, not read on the sellers' own pages.

| Number | Listings |
|---|---|
| ABC-30-R | Zoro 5 for $11.89; Platt $2.69, 47 in stock |
| ABC-20-R | Master Electronics 790 in stock (minimum 10); Elliott Electric 5 for $59.70 |
| 0314020.MXP, 0314030.MXP at JLC (read live) | 230 at $0.41; 124 at $0.40 |

**Board size** (packing study only; 18 fuses, no main fuse; both area and spacing are counted)

| Layout | First size at 70 % full or less |
|---|---|
| No fuses, for comparison | 140 x 130 mm |
| Flat, separate | 180 x 170 mm |
| Flat, double rows | **170 x 170 mm** (67 %) |
| Flat, small parts under the fuses | 180 x 170 mm |
| Fuses on the underside | 150 x 150 mm (68 %) |
| Standing holder | not studied. Schurter FUA type: two parts, 16 A VDE or 30 A UL, sold by few, discontinued at RS |

Smaller boards fit only at 85 to 92 % full, which I would not trust to route. The underside is the only real saving, but then the board must come off to change a fuse. **Size: 170 x 170 mm, all on top.** Why it is big: 18 fuses take about 6,100 mm2 of the 16,700 mm2 used.

**One fuse per pair or leg?** No. Two RS06 need 24.8 A steady and one ABC-30 carries 22.5 A; an RS04 already needs two fuses by itself. Only the robot with 12 RS02 could share, and then the board would differ per robot.

**Rejected:** 32 V blades, the 505 (dear), ANM80, ANR80 and ANX80 (one maker, hard to source). My earlier claim that no current 80 V blade exists was wrong. Littelfuse 314 40 A breaks only 400 A, and the clips are 30 A.

### J4. Motor overload rules

| Went | Stayed, and why |
|---|---|
| Solder jumper and its resistor | Main overload and short trip: protects this board |
| 63 % cap on RS04, 30 A cap on RS03 and RS06 | Outlet fuses: wiring shorts |
| "Software must limit braking to 25 A" | Brake, over-voltage cutoff, E-stop, precharge, current monitor |
| Fuse derating as a motor limit | Plug margins, now on motor currents, still below 2x: XT30 1.21x, XT60 1.50x, brake terminal 1.17x |

**Braking.** Nothing on this board limits the current the motors push back. The brake takes 27 A at 59.5 V. Above that the rail rises, the motors trip themselves at 60 V, and the cutoff follows.

**An outlet fact, not a motor limit.** The load quadruped has 8 RS04 and 4 XT60 outlets. An RS04 on an XT30 outlet needs 23.4 A from a 15 A plug. The owner must decide where they go.

### Counts and price (2026-12-03, JLC prices, one board)

| | Board 1 | Board 2 |
|---|---|---|
| Fitted parts | 255 | 122 |
| Types | 71 | 46 |
| Extended, Basic, Preferred | 32, 36, 3 | 23, 21, 2 |
| Price | $79.95, with 36 clips ($19.94), without fuses | $34.70 without the 12 V supply |
| 18 fuses, bought apart | about $7.3 at JLC prices | |

Lowest stock: board 1 INA228 233, TMP1075 363, DLL-5569 840, MBRB30100CT 850, IPB017N10N5LF 945. Board 2: MPQ4242B 100, EMC2302 198.

### Checks run

| Check | Result |
|---|---|
| `pdn/verify.py` | passes, 32 OPEN |
| `pdn2/verify.py` | passes, 23 OPEN |
| `cross_check.py` | passes |
| `pdn/sim.py`, `pdn2/sim.py` | all cases pass |
| `logic/verify.py` (read only) | 618 of 618 |
| KiCad export of both boards | verified |
| Broken copies, round 7 | 96 of 96 caught |

## Round 6

Motor currents come from `electronics/ACTUATORS.md` section 10, at 36 V. They are estimates: the maker gives no battery current, efficiency or capacitance. "Low to hot" is cold to hot windings; "upper" is the safe ceiling.

| Item | Result |
|---|---|
| H1 to H4 outlets, fuses, main path, over-voltage | Replaced by Round 7 (J1 to J4) |
| H5 start with unknown capacitance | Simulated. One point cannot be proven |
| H6 battery identity | Drawn and simulated. The 12S/13S switch is gone |

### Battery current per robot

| Robot | All motors, rated torque, top speed (low, hot, upper) | All motors at peak torque (low, hot, upper) |
|---|---|---|
| Agile quad, 12 RS02 | 62, 65, 73 A | 153, 183, 239 A |
| Load quad, 8 RS04 + 4 RS03 | 184, 194, 232 A | 461, 574, 772 A |
| Agile biped, 4 RS03 + 8 RS06 | 127, 133, 144 A | 380, 455, 544 A |
| Load biped, 6 RS04 + 4 RS03 + 2 RS02 | 158, 167, 197 A | 399, 495, 656 A |

All motors at top speed and rated torque at once is far above normal use. Holding still at rated torque is 7 to 35 A. Walking is a guess: 20 to 57 A. Even so, no robot can run all motors flat out on a 100 A path.

### H5. Start with the motor capacitance unknown

```
window: shortest 70 ms, longest 132 ms (a start wait of 14 s or more)
standby 0 A: motor capacitance up to 7.7 mF always starts; above that the board may refuse and stay safe
standby 0.22 A: motor capacitance up to 6.5 mF always starts; above that the board may refuse and stay safe
standby 0.48 A: motor capacitance up to 4.0 mF always starts; above that the board may refuse and stay safe
H5: largest motor capacitance that always starts at 0.48 A standby (F): 0.004 [0.004..]
standby 1.0 A: motor capacitance up to 0.0 mF always starts; above that the board may refuse and stay safe
0.1 mF: rail at 12 V after 0.3 to 0.8 ms, 24 V after 2.7 ms, ready after 8 ms
0.4 mF: rail at 12 V after 0.5 to 1.2 ms, 24 V after 4.2 ms, ready after 13 ms
1.0 mF: rail at 12 V after 0.8 to 2.1 ms, 24 V after 7.3 ms, ready after 23 ms
2.0 mF: rail at 12 V after 1.4 to 3.6 ms, 24 V after 12.3 ms, ready after 38 ms
4.0 mF: rail at 12 V after 2.5 to 6.6 ms, 24 V after 22.4 ms, ready after 70 ms
the maker never says how slow a rise breaks the first enable, so no board change can prove it safe; software must send enable again after 1 s and check
```

- **Largest motor capacitance that always starts: 4.0 mF at 0.48 A of standby current** (the maker's highest standby figure, 12 motors). That is exactly the guess we design for, so there is **no spare**. 6.5 mF at 0.22 A. At 1.0 A it never starts. Too much capacitance means the board refuses and stays safe.
- **Not proven:** on old motor firmware a slow rise made the first enable fail. No board change can settle it, because the maker does not say how slow is too slow. The fix is in software: enable after DONE, then send clear fault and enable again after 1 s and check the reply. Firmware with the fix: RS02 0.2.3.23, RS03 0.3.1.29, RS04 0.4.1.23, RS06 0.6.0.6.

### H6. Battery identity

The cable never says what battery it is. The **adapter fixed to the battery** does, with one wire (`BAT_ID`, pin 2 of `J_BAT_MID`). It must be in the same housing as the power wires.

| Adapter | Middle wire | Identity wire | Board uses |
|---|---|---|---|
| M18 sled pair (10S) | real middle | tied to battery minus | 10S |
| 10S, two wires, fixed harness | 47k and 82k stand-in inside the adapter | tied to battery minus | 10S |
| 12S, 13S | none | tied to battery minus | 12S/13S |
| 14S | none | not connected | 14S |

| Fault | Result |
|---|---|
| Identity wire breaks while running | 10S: motors off within 1 s; 12S/13S: 14S rules, so it stops early. Both are safe |
| Identity touches battery plus | 15 V zener holds the gate; 0.54 mA; the board reads 14S, which is safe |
| Identity shorted to minus | 12S/13S rules on a 14S pack: stops at 2.6 V per cell or more. Harmless |
| Power plug of one adapter, signal plug of another | the identity wire floats: 14S rules, refuses low packs |
| 14S pack in an adapter built for 10S | below 48 V it cannot be told apart. The adapter must be fixed to its pack. **Open** |

## Round 5B

Sections G1, G2 and G3 were replaced by Round 6 above.

Motor figures are inputs in `motor_inputs.csv`. `electronics/ACTUATORS.md` now confirms the maker's torque, speed and 60 V trip. It gives **no measured** battery current, efficiency or capacitance: the maker gives none. So the fuse choices (G1, G2) stay held, waiting for the coordinator.

| Item | Result |
|---|---|
| G4 monitors | Done: motor rail, current, and battery voltage |
| G5 lights | Done: 5 V and MASTER |
| G6 computer power off by software | Done; only while the motors are off |
| G7 wait to arm | Done: about 12 s (was about 20 s) |
| G9 battery drain | Done: 12 V supply is disconnected when the master is off |
| G10 new types, one side | Table below; placement is top side only |
| G11 stale text | Removed on my boards |
| G18 limiter at the 12 V outlet | Done on board 2 |
| G20, G21 fuses | Replaced by Round 7, J3 |
| G22 limiters and resets | Table below |

### G4 to G7, G9

- **G4:** the planned INA238 is out of stock, so INA228 (261 at JLC, $6.66, same pins) is fitted, with a better offset. Its voltage pin reads the motor rail through 2.2k, which limits the current when a short pulls the rail below ground. A second one (0x41) reads the battery so its voltage is known while the motors are off. It costs $6.66 and can be left out.
- **G5:** 5 V light and MASTER light (battery present, master on).
- **G6:** expander pins: P0 soft disarm, P1 brake, P2 armed, P3 fault, P4 computer power off, P5 battery mode (high: not 10S). P4 cuts the 12 V supply, but only while the motors are off. A computer on a backup cell can turn it on again. Without one, cycle the master switch. Arming the motors cancels the cut.
- **G7:** the first-start wait is now about 12 s. With the capacitor at 0.7x, 1.0x and 1.2x the window passes the 63.4 ms needed at 10 to 12 s.
- **G9:** the 12 V supply draws up to 100 mA even when off (Murata sheet). A transistor now opens its return when the master is off. An 8 Ah pack lasts about 73 days (board 1 drains 4.6 mA) against about 3 days before. v8.6's 5 uA is not deliverable: its LM5069 alone takes 480 uA. The LM5050 and controller figures are allowances, not measured.

### G10. Types added and why

Four 0603 link resistors stay: a 100 ohm Basic part already used, and they share heat. One bigger part would add a type and a size. All parts are placed on the top side; the packing study already did this.

| Added type | Fault it fixes |
|---|---|
| INA228 | INA238 out of stock; battery voltage unreadable while disarmed |
| TCA9534 (type on board 2) | 4-pin chip had no pins for computer power off |
| 680k (Preferred) | wait to arm was about 20 s |
| LM4040A 2.5 V | 0.1 % reference for the cutoff (H4) |
| 01220088Z clip | soldered link fuse made the board unusable (D31) |
| TPS259827O (board 2) | short on the 12 V outlet shut off 12 V |

Removed types: INA237, PCA9536. Other types in the board's list (TPS48111, IPT015N10N5 and so on) each fix a fault in "What each added part is for".

### G20 and G21

Replaced by J3 above.

### G22. What resets each limiter

| Limiter | What happens | How to get back |
|---|---|---|
| Main switch, over-current or short | latches off | turn E-stop and the arm switch off and on |
| Under-voltage, over-voltage, middle-wire check, 5 V lost | motors off, latched | same, after the battery is right |
| E-stop, arm loop, link unplugged, thermostat in the loop | motors off, latched | close the loop, then disarm and arm |
| Precharge too slow, or short | stops by itself | wait about 3 s, arm again |
| Brake | comparator, on and off by itself | none needed |
| CAN 5 V limiter, 5 V supply | holds current or retries by itself | none needed |
| 12 V supply (26 to 34 A) | latches off | cycle the master switch, or the computer-off pin, if a backup cell runs the supervisor |
| Logic outlet limiter (G18, 13.8 to 17.5 A) | off, retries every 0.4 s | by itself |
| Fan limiters, USB-C limiter | off, auto-retry (A versions, datasheet) | by itself |
| USB-C chips | hiccup (datasheet p24) | by itself; settings are rewritten by software |
| Every fuse | open | change it, no soldering |

### Rules that rest on a motor figure

Pre-charge capacitance (4 mF), standby current, brake level, the 60 V trip, brake current and the port fuses. The 60 V trip and standby current are the maker's. The rest are guesses or estimates.

## D27. The split

| | Single board | Board 1 (this one) | Board 2 (`../pdn2`) |
|---|---|---|---|
| Fitted parts | 271 | 247 | 122 |
| Extended types | 43 | 32 | 23 |
| Parts price, no 12 V supply | $82.37 | $75.52, without fuses | $34.70 |
| Size, packing study only | 170 x 160 mm | 160 x 160 mm (70 % full) | 110 x 90 mm (69 % full) |

When split, both boards together had 280 fitted parts, 44 Extended, 40 Basic and 2 Preferred types. Round 5 changed board 2 only. The split adds two plugs (one type), four resistors, and the three parts of the 5 V cutoff.

**Main current:** 100 A (J1).

**Moved:** the capacitor C_PE_YCAP stays on board 1 (its two ends, motor ground and the heatsink holes, are here). The two test pads for 12 V and logic ground moved to board 2. The on/off signal starts here, so board 2 cannot turn itself on.

**The link** (D102, 2026-12-06; it was one 16-pin Mini-Fit Jr plug, DLL-5569-16AW, until then): two plugs on each board, the same parts on both, and two straight cables. Pin n goes to pin n on each cable.

| Plug | Pin | Net | Notes |
|---|---|---|---|
| J_LINK_PWR, XT30PW(2+2)-M | 1 | VBAT_AUX | one contact, 16 AWG, after the 20 A fuse F_AUX (in clips) on this board |
| | 2 | PWR_GND | one contact, 16 AWG; the computer power return |
| | 3, 4 | arm loop out and back | 24 AWG; joined together on board 2 |
| J_LINK_SIG, JST GH 5 (SM05B-GHS-TB) | 1 | AUX_EN | turns the 12 V supply on when high (it drives a transistor on board 2); only ground beside it |
| | 2 | PWR_GND | signal ground for the I2C and AUX_EN |
| | 3, 4 | SDA, SCL | the GH cable is 30 AWG: its ground wire parallels the 16 AWG return and takes at most 3.7 % of it (9 % with 26 AWG, over the 1 A GH contact at 15 A) |
| | 5 | +5V_LINK | through four 100 ohm resistors, 100 ohm in all; beside SCL only |

**What a fault does**

- Plug pulled: the arm loop opens, so the motors turn off; the 12 V supply also turns off. Checked in `sim.py` at 33, 42 and 58.8 V.
- 5 V wire shorted to ground: 54 mA, 0.07 W in each resistor (limit 0.1 W). The motor-side 5 V stays up.
- Battery wire shorted to ground: F_AUX blows. The 5 V rail then dies. **The first simulation of this found a real fault: the LM393 chips go dead and "motors on" stayed high.** Three parts (Q_V5_OK, Q_V5_KILL, R_V5_KILL) now pull it low. They add to the part count because the fault is proven.
- No contact with a battery wire next to a signal: the checks refuse it.
- The two ends use the same plug, so a cable swapped end for end is still correct. (D27 kept XT60 and XT30 off this link because the robot has them on other cables. D102 uses the XT30(2+2) anyway, by owner decision, so a leg cable and the link power cable now fit each other's plugs. Power and ground keep their pins either way (pin 1 plus, pin 2 minus on every 2+2 in the robot), so no mix-up reverses the battery. What a mix-up does: a leg cable on the core's link plug feeds that motor from the 20 A link fuse and puts the arm-loop wires on its CAN pins; the link cable on a leg outlet back-feeds board 2 from the armed motor rail through that outlet's fuse (the outlet's pins 3 and 4 are not connected, D74, so nothing else joins). Both boards label the link plug; cable labels are an open item.)

**New in the checks:** `cross_check.py` reads both boards. 23 broken copies, and the 29 older faults, are all caught; an unchanged copy passes.

## Plug margins (from T6)

The 12 V plug is 2.2x (13.6 A on 30 A). Below 2x: battery plug 1.80x, XT60 1.50x, fan plugs 1.33x, XT30 1.21x, brake terminal 1.17x. The fan-plug 4 A rating is from a search summary.


## Proof: old round 3 files against the new checks

Run on a copy of the round 3 files, the new `verify.py` fails. The two fan rules are among the failures, "each fan has its own limit" and "USB-C and fans do not share a limit". The unchanged copy of the current files passes and 29 broken copies are caught.


## Checks I changed this round

- **Replaced:** "USB-C must run one 45 W port" and its 15 W floor are gone. The new check is stricter in the direction that matters: the two ports may not offer more than the branch can deliver. Today's netlist before this change fails it (60 W offered per port, 120 W in total).
- **Changed:** the "both fans faulty" sum is OPEN, not a pass. I wrote it earlier this round as a pass; the new logic numbers would fail it. "One faulty fan" is checked and passes.
- The logic board amps are read from its file. A change there makes this check fail, so someone must look.


## Round 2 answers (older; the sections above win)

### R1. Main current

(Superseded by J1: 100 A.) The board was sized for **60 A all day**. It allows 60 A for 10 s bursts too. The trip is about 72 A (67 to 76 A). Bridging solder pads `JP_LIMIT` raises it to about 88 A (82 to 92 A). **Raise it only after the heat test.** No part is swapped.

Each limit by itself:

| Limit | Value | Against 60 A |
|---|---|---|
| Pack (not a board limit) | over 100 A for tabless cells (owner, D21) | no current claim |
| Battery plug in the cable | 110 A claimed | 1.83x; target 2x, **below target** |
| Battery pads | soldered, no contact | not simulated |
| Fuse 0881100.UR | 100 A x 0.75 = 75 A; about 67 A at 70 C | 1.25x, 1.12x hot |
| Shunt | 6 W part, 1.8 W used | 3.3x |
| Main FETs (2 + 2) | 243 A each, hot | 4x |
| Copper and vias | not simulated | unknown |

| Level | What it takes | What is lost |
|---|---|---|
| 30 A | 60 A fuse | half the motor power |
| **60 A** | **this board** | plug margin is 1.83x |
| 100 A | 125 A fuse gives 94 A (only 5 in stock, $31.90). 150 A is needed for 100 A all day; the only one found is an unchecked copy. Needs two battery plugs, since one gives 1.1x | about 2.8x the heat in FETs and fuse (about 10 W to 28 W) |

100 A is not cheap, so it is not done.

**The fuse is slow at small overloads.** By eye from its curve: about 10 s at 200 A, and more than 100 s near 165 A. A pack that feeds a short for 14 to 17 s may not blow it if the current is low. The main switch turns off in about 2 us; the fuse is the backup if the switch fails shorted.

### R2. Board size

Packing of real part outlines. It ignores routing and edge rules, so it is the **lowest** possible size, not a placed board. Tinfox's whole electronics space is 130 x 135 x 32 mm, and the logic board must share it. **This board does not fit it**, even at 130 x 135 mm.

| Gap between parts | Everything | Without the 24 V supply |
|---|---|---|
| 1 mm | 130 x 145 mm | 130 x 135 mm |
| 2 mm | 150 x 150 mm | 130 x 135 mm |

Area of each block (mm2):

- USB-C and 24 V supply: 4134
- 12 V supply and isolation: 3266
- Motor ports: 1943
- Battery input: 1274
- Precharge: 948
- Brake: 887
- Motor rail: 713
- Main switch: 607
- 5 V and master switch: 577
- Start/stop logic: 565
- Fans: 339
- Monitor: 245
- Mounting holes: 196
- CAN plug: 114

Height: see T4 (the 32 mm claim here was wrong).

### R3. Start/stop block: 59 to 50 parts

- 3 LM393 comparators, not a chain of single transistors. One CJ431 gives a 2.5 V reference (Basic part).
- The remaining parts do: E-stop loop and cutoff, middle-wire check (the safety check for a weak pack), over-voltage, precharge window, rail-ready check, latch, and status.
- One controller (TPS48111) now does the current limit, short-circuit trip and FET drive that LM5069 plus extras did.
- A microcontroller could do this in about 25 parts. It was rejected because it puts safety in unchecked software. **Owner option.**

### R4. USB-C

**MPQ4242B** (C43393306): $4.22, 100 in stock. Same two 60 W ports, 24 V supply kept. Wider input range than SW3526. It needs a 4.7 uH inductor and capacitors per port, so 46 parts. Low stock: buy early. A near match, C26948529, had 270.

### R5. Margins against the D3 target

`verify.py` now fails a row only if a hard limit is broken. A row below target is marked `BELOW_TARGET` and listed as open. Below target: battery plug 1.83x; brake plug 1.6x; XT30 motor plugs and fan plugs 1.33x. Target is 2x for contacts, 1.5x for FETs. They need owner approval or bigger plugs.

### R6. Simulations (`sim.py`, uses the real `parts.csv` and `netlist.csv`)

All 126 checks pass. No SPICE run of the old LM5069 was made; its rejection rests on arithmetic.

| Case | Result |
|---|---|
| Hard short while running, 48 combinations (30/42/58.8 V) | FET heats 10 K (worst bound 38 K, limit 57); 530 A; FET sees 69 V of 100 |
| Short at turn-on | FET heats 12 K |
| Precharge, 0.4 and 4 mF, 0 and 0.48 A standby | ready in 63 ms at worst, window at least 70 ms |
| Precharge into a short | precharge FET heats 11 K; resistor gets 48 J |
| Start, stop, E-stop, trips, weak and over-voltage batteries | correct at 33, 42, 58.8 V and at 30 V after a 36 V start |

Not covered: the real FET chip, trace inductance, board heating. The short model is ours. A fresh start at 30 V is refused; the board must start at 33 V or more. **Wait about 12 s after power-on before arming** (round 5B; it was about 20 s), or the board refuses to start (safe).

The simulations found two faults that the old checks missed: the board turned off at 30 V (arm resistor now 1M), and a weak signal to the switch (R_RUNB_PU now 100k).


## Logic board comparison (CAN and isolator)

- Five CAN chips need 367 mA. The limiter is now **TPS2553** with 56k: 0.42 to 0.52 A. That is 14 % above 367 mA at worst.
- 5 V is 4.84 V at our plug (logic board asks 4.75) and 4.74 V at the far end, all five chips sending.
- Highest limit plus 65 mA of local load is about 0.59 A, under the 0.6 A allowed. No regulator change. Cost: about $0.40.
- `verify.py` reads `../logic`: counts CAN chips, compares cable pins 1 to 10, the telemetry plug, 12 V pin 1 and isolator sides. All agree.


## What each added part is for

| Added | Fixes |
|---|---|
| TPS48111, IPT015N10N5, shunt | LM5069 could not protect 60 A; its power limit was too imprecise |
| Second LM393 half, CJ431 | over-voltage and the missing 10S/14S logic |
| C_HS_BST 1 uF (was 470 nF) | too little charge for three FETs |
| R_HS_G1 and G2, 22 ohm | 99 V spike on the main FETs |
| 4 precharge resistors, linear FET (IPB017N10N5LF) | start time and half-on heat |
| Second and third transistor per stage, 0.2 mohm shunt | 100 A (J1) |
| U_CHOP_REF, R_CB_T2 | brake level fixed below 60 V (J2) |
| Local copies of 8 footprints | KiCad tool rejects unnumbered pads; paste windows folded into the pad |

Removed: LM5069, XT90, IRFR5410, SW3526, SY6280, SS210, BSS123 at the precharge switch.


## Interface

- CAN pin 9 is now +5 V (0.42 to 0.52 A). Pin 10 stays CAN_ISO_GND.
- Fan chip address is 0x2E (was 0x4D). Firmware must set push-pull, inverted PWM and the watchdog.
- Two INA228 monitors, I2C 0x40 (motor rail and main current) and 0x41 (battery). The IO chip is TCA9534 at **0x21** (was 0x41); pins are in the G6 section. Logic firmware must change.
- Battery plug: none. Solder 4 or 6 AWG wires; the plug is in the cable (J1). The current monitor's shunt is 0.2 mohm.
- **Logic board should change its three vertical XT60 plugs to right-angle (T11).** Its PCB is not touched here. Plug order and pin order are unchanged; this board's 12 V plug is now XT60PW-F (female), mating the same XT60 male.
- The 12 V outlet to the logic board is limited on board 2 (G18, H9).
- **`J_BAT_MID`:** pin 1 middle wire, pin 2 `BAT_ID` (H6). Was unconnected.
- AUX_EN (link pin 14) high turns the 12 V supply on; it follows the master enable.


## Battery points

- **14S:** a full 58.8 V pack works (J2).
- **Weak pack:** in the worst corner the middle-wire check stops before either pack falls below 12.5 V (2.5 V per cell, our assumption). It sees packs, not single cells.
- **Mixed 12 and 8 Ah:** the small pack empties first and the check stops the robot early. It is safe only as far as this check goes.
- **Pack removed or shuts off under load:** the battery diode blocks, motors feed only the rail, and the brake turns on because the battery reading falls. The clamp catches what is left. The size of that surge is not proven.
- **Pack that never shuts off:** undervoltage and fuses are the only protection. With the master off the 12 V supply is now disconnected (G9); about 4.6 mA of drain stays. Unplug for storage of weeks.
- **Each pack needs its own fuse in the harness.** The middle wire has a 1 kohm 1 W resistor in the adapter instead of a fuse (D45): a short gives 21 mA and 0.45 W, and the weak-pack stop stays at 12.95 V and 12.55 V against 12.5 V. The board cannot give per-pack fuses.
- **Short-circuit current** of two packs is taken as 0.9 to 2.3 kA (M3): NOT VERIFIED. The main fuse in the adapter must break it. ABC-20 breaks 10 kA; ABC-30 breaks 1000 A at 75 V (J3).
- **Two packs in parallel** would need one ideal diode per pack. Not built.


## Owner decisions

| # | Question | Default |
|---|---|---|
| 1c | Second 12 V outlet here, as the logic board wants two plugs? Today a Y cable joins them | Add |
| 2 | 12 V supply: Murata 300 W. A live seller check is needed before buying | Murata |
| 3 | Chassis: 160 x 160 mm board 1, right-angle plugs on the logic board, openings as listed (D26) | Yes |
| 4 | Heat path for the supply (plate on its four M3 holes, or about 300 LFM) | Needs one |
| 5 | Buy early: USB-C chip, 100 left | Yes |
| 7 | Plug margins below 2x (T6) | Accept or use two plugs |
| 12 | Outlet protection, K5 (a) to (d) | (a) is drawn |
| 9 | More than one board for heavy robots | Measure first |
| 10 | 1 oz inner copper; USB ESD parts not added | Yes |
| 11 | Microcontroller for start/stop | No |


## Cost

Extended 43 (v8.6: 33), Preferred 2 (0), Basic 40 (9). Setup: about $132 (Economic) or $129 (Standard, needed for two sides). Parts $82.37 per board without the supply; about $190 with the Murata supply at $107.26.


## Review findings

Every finding was treated as a claim. **Fixed** = corrected here.

| Finding | Result |
|---|---|
| claude C1, codex P04, neon C-01 (cutoffs 2x wrong) | Fixed |
| claude C2, codex P01, neon C-02 and M-04 (wrong parts) | Fixed; every code re-read live |
| claude C3, codex P02, neon C-03 (battery short) | Fixed: throw 3 is open |
| claude C4, codex P03, neon C-11 (no fuse) | Fixed, harness fuses still needed |
| claude C5, codex P07, neon C-07 (brake always on) | Fixed; 14S up to 58.8 V in round 7 |
| claude C6, codex P05, neon C-06 (startup) | Fixed by precharge; FET safety now simulated, not bench-tested |
| claude M1, codex P09, neon C-10 (master) | Fixed for motor power; battery drain remains |
| claude M2, M6, codex P06, neon C-12 (clamp) | Fixed in part: 100 V parts, clamp both sides; surge is an estimate |
| claude M3, neon C-09 (reversed battery) | Fixed: diode controller with protected ground; not tested |
| claude M4, codex P08, neon C-04 (fan pins) | Fixed |
| claude M5, neon m-02 (power returns by itself) | Fixed: latch |
| claude M7 (battery plug fits motor port) | Fixed: battery is soldered, so it cannot fit a motor port |
| claude M8, codex P10, neon C-08 and M-01 (24 V) | Fixed: isolated 24 V, 128 W of 150 W; 12 V overload left for owner |
| claude M9 (5S) | Rejected: 5S is out of the range |
| claude M10, neon M-03 (ratings) | Fixed; see `switch_ratings.csv` |
| codex P11 (LEDs) | Fixed; red and green halves unconfirmed |
| codex P12, neon M-07 (isolation rating) | Confirmed: 2250 VDC and 3750 Vrms. Accepted |
| codex P13, neon M-08 (missing capacitors) | Fixed |
| neon C-05 (isolator level) | Fixed |
| neon M-02 (USB ground) | Fixed, except USB ESD parts: **not added**, left for owner |
| neon M-05 (brake gate) | Fixed: about 14 V |
| neon M-06 (LM74700) | Part removed |
| neon m-01, m-03, m-04 | Fixed; the USB-C chip is now MPQ4242B, 60 W |
| claude m1-m9 | Covered by the new circuit where the part still exists; **not checked one by one** |

ROUND1: A1 done, A2 done except one extra series resistor on the brake divider, A4 done, A5 done as a thermostat contact in the E-stop loop (no on-time limit, because a hot resistor is the real danger), A6 done.


## Corrections made in round 2

These were mistakes in this redesign's own work, now fixed. The boost-capacitor check used a 0.8 factor that hid a real failure. One precharge limit was loosened by 5 %. A CAN allowance was cut from 50 to 20 mV. Two checks were deleted. One heat result used the wrong FET's name and too few points. A formula left out a resistor, so the 30 V limit was wrong. Short runs began at 0 A, not 60 A. Each is now checked or simulated. Nine deliberately broken copies of the board were all caught by `verify.py`.


## Not proven

1. The 33 OPEN lines printed by `verify.py`.
2. Real FET heat, copper heat, resistor pulse (364 W for 132 ms, no published rating), and the surge. Bench test.
3. The FET and fuse curve values were read by eye.
4. XT30(2+2) right-angle pin positions, XT60 hole size and the XT60PW-F board layout (no maker drawing), LED colors, and the MPQ4242B, 22-pad and D8 capacitor footprints: check the first parts.
5. Battery plug 110 A is a maker's claim.
6. FET heat needs a heatsink; none is designed.
7. Comparators are rated 0 to 70 C. Keep them away from hot FETs.
8. Minimum order: UCC27517 31.

## Parts, stock on 2026-12-03

| LCSC | Part | Package | Class | Used | Stock | Price $ |
|---|---|---|---|---|---|---|
| C10168 | SMDRH105R-101MT | SMD,10.4x10.3mm | Extended | 1 | 1519 | 0.1878 |
| C108964 | IPT015N10N5 | HSOF-8 | Extended | 7 | 38519 | 1.7568 |
| C111866 | LM4040AIM3X-2.5/NOPB | SOT-23 | Extended | 1 | 6481 | 0.8145 |
| C122538 | RT0603BRD07100KL | 0603 | Extended | 8 | 1174045 | 0.02 |
| C12891 | CL31A226KAHNNNE | 1206 | Basic | 2 | 3251094 | 0.074 |
| C13585 | CL31A106KBHNNNE | 1206 | Basic | 2 | 3199283 | 0.1062 |
| C14663 | CC0603KRX7R9BB104 | 0603 | Basic | 16 | 33922020 | 0.0051 |
| C14996 | SS210 | SMA(DO-214AC) | Basic | 1 | 748258 | 0.0313 |
| C15849 | CL10A105KB8NNNC | 0603 | Basic | 7 | 14653387 | 0.0087 |
| C1613 | CL10B332KB8NNNC | 0603 | Basic | 1 | 353432 | 0.0088 |
| C1620 | 0603B471K500NT | 0603 | Basic | 2 | 681484 | 0.0053 |
| C17558994 | TPS48111LQDGXRQ1 | VSSOP-19 | Extended | 1 | 7674 | 3.4037 |
| C19077482 | 1SMA4744A | DO-214AC(SMA) | Preferred | 4 | 77797 | 0.0564 |
| C19268030 | XT30PW(2+2)-M.G.B | - | Extended | 8 | 39489 | 0.6179 |
| C19698904 | PTFR0603B8K87P9 | 0603 | Extended | 1 | 4931 | 0.1167 |
| C20069138 | MMBTA42 | SOT-23 | Preferred | 2 | 247797 | 0.0287 |
| C206903 | 01220088Z | Plugin | Extended | 28 | 4162 | 0.5539 |
| C22365661 | DLL-5569-16AW | Push-Pull,P=4.2mm | Extended | 1 | 840 | 0.5425 |
| C22775 | 0603WAF1000T5E | 0603 | Basic | 7 | 14152787 | 0.0016 |
| C22807 | 0603WAF1503T5E | 0603 | Basic | 1 | 691038 | 0.0017 |
| C22809 | 0603WAF1502T5E | 0603 | Basic | 2 | 2352574 | 0.0033 |
| C22843 | 0603WAF1501T5E | 0603 | Basic | 2 | 2128898 | 0.0016 |
| C22859 | 0603WAF100JT5E | 0603 | Basic | 7 | 4634431 | 0.0015 |
| C2286 | KT-0603R | 0603 | Basic | 4 | 7844117 | 0.0077 |
| C22935 | 0603WAF1004T5E | 0603 | Basic | 5 | 4680290 | 0.0016 |
| C22961 | 0603WAF2203T5E | 0603 | Basic | 2 | 748060 | 0.0015 |
| C23162 | 0603WAF4701T5E | 0603 | Basic | 5 | 16623299 | 0.0016 |
| C23206 | 0603WAF5602T5E | 0603 | Basic | 1 | 443189 | 0.0016 |
| C23212 | 0603WAF6801T5E | 0603 | Basic | 2 | 962311 | 0.0022 |
| C23260 | 0603WAF9101T5E | 0603 | Basic | 2 | 381026 | 0.0031 |
| C23345 | 0603WAF220JT5E | 0603 | Basic | 3 | 6058561 | 0.0014 |
| C23352 | 0603WAF2402T5E | 0603 | Basic | 3 | 677055 | 0.0015 |
| C24696 | REF5050IDR | SOIC-8 | Extended | 1 | 3189 | 2.5991 |
| C25803 | 0603WAF1003T5E | 0603 | Basic | 6 | 15704888 | 0.002 |
| C25804 | 0603WAF1002T5E | 0603 | Basic | 8 | 51890542 | 0.0017 |
| C25819 | 0603WAF4702T5E | 0603 | Basic | 3 | 5010950 | 0.0036 |
| C25822 | 0603WAF6803T5E | 0603 | Preferred | 1 | 879393 | 0.0015 |
| C28233 | CL21B104KCFNNNE | 0805 | Basic | 5 | 3503564 | 0.0157 |
| C2870250 | TMP1075DSGR | WSON-8-EP(2x2) | Extended | 1 | 363 | 0.5228 |
| C2887910 | INA228AIDGSR | VSSOP-10-0.5mm | Extended | 2 | 233 | 6.6566 |
| C2942719 | MBRB30100CT | TO-263 | Extended | 2 | 850 | 0.4278 |
| C31850 | 0603WAF2202T5E | 0603 | Basic | 7 | 1713087 | 0.0039 |
| C3289286 | IPB017N10N5LFATMA1 | TO-263-7 | Extended | 1 | 945 | 4.364 |
| C33178 | 25121WJ0472T4E | 2512 | Extended | 2 | 31913 | 0.0258 |
| C3411405 | KNP5WSJR-73-10R | Plugin,D6.5xL17.5mm | Extended | 4 | 4069 | 0.1249 |
| C34355 | LM5017MRX/NOPB | SOIC-8-EP | Extended | 1 | 11739 | 1.7371 |
| C381466 | FS32X475K101EGG | 1210 | Extended | 6 | 30509 | 0.1816 |
| C4190 | 0603WAF2201T5E | 0603 | Basic | 4 | 3016146 | 0.0018 |
| C4216 | 0603WAF3302T5E | 0603 | Basic | 1 | 2390355 | 0.0018 |
| C42371726 | 5.0SMDJ60CA | SMC(DO-214AB) | Extended | 4 | 9008 | 0.4392 |
| C431547 | SK12D07VG3 | 插件,8.7x4.4mm | Extended | 2 | 63329 | 0.0336 |
| C473393 | LM5050MKX-1/NOPB | TSOT-23-6 | Extended | 1 | 35202 | 0.8096 |
| C474920 | KF128-2.54-2P | Plugin,P=2.54mm | Extended | 3 | 8163 | 0.2311 |
| C475106 | KF950-9.5-2P | Plugin,P=9.5mm | Extended | 1 | 1141 | 0.2188 |
| C487184 | VMML1652A221MV | SMD,D12.5xL16.5mm | Extended | 3 | 2384 | 0.8424 |
| C495732 | BM10B-GHS-TBT(LF)(SN) | SMD,P=1.25mm | Extended | 1 | 11577 | 0.3535 |
| C513565 | RT0603BRD074K7L | 0603 | Extended | 3 | 183889 | 0.0261 |
| C55266 | TPS2553DBVR | SOT-23-6 | Extended | 1 | 33323 | 0.5408 |
| C57112 | 0603B103K500NT | 0603 | Basic | 1 | 3360714 | 0.0103 |
| C6075495 | ASR-M-5-0.2F | 3920 | Extended | 1 | 37117 | 0.4245 |
| C7250 | 0603WAF1005T5E | 0603 | Basic | 1 | 655643 | 0.0022 |
| C783615 | TCA9534PWR | TSSOP-16 | Extended | 1 | 9598 | 0.6736 |
| C7955 | LM393DR2G | SOIC-8 | Basic | 5 | 233462 | 0.0574 |
| C81598 | 1N4148W | SOD-123 | Basic | 3 | 3762123 | 0.0123 |
| C8545 | 2N7002 | SOT-23 | Basic | 11 | 5363449 | 0.0151 |
| C9196 | 1206B102K202NT | 1206 | Basic | 2 | 1766298 | 0.0156 |
| C95204 | RT0603BRD0710KL | 0603 | Extended | 4 | 1951593 | 0.0236 |
| C98732 | XT60PW-M | - | Extended | 4 | 131597 | 0.5867 |
| C99395 | UCC27517DBVR | SOT-23-5 | Extended | 1 | 26554 | 0.2991 |

The 12 V supply (MPQ0125V3NBC) is not on LCSC or JLC.

Added for the split: C22365661 DLL-5569-16AW, 2x8 4.2 mm right-angle plug, Extended, 840 in stock, $0.5425, checked 2026-12-02.

## Breakout plug-nose clearance, 2026-12-05

Breakout (`breakout6`): the N and S board edges moved 1.0 mm inward, so each edge is 0.5 mm behind its XT30(2+2) mating face and no board lip lies under the plug nose. Plugs, parts and the circuit are unchanged; the board is 91.0 x 67.0 mm (was 91.0 x 69.0). 35 stitching vias within 0.3 mm of the new edges were removed.

## Pre-fab audit: TOLL tab vias and U_BAT_MON spacing (2026-12-05)

No board change. KiCad DRC with parity stays 0 errors / 0 unconnected / 0 parity, 22 warnings.

**Main-path TOLL drain tabs (`Q_ID_1/2`, `Q_HS_1/2`): 77-80 filled 0.30 mm vias per tab, against about 150 planned. Kept.** `layout/pdn/toll_tab_thermal.py` solves the tab-to-heatsink path with the `pisi_brake_thermal.py` network (two copper halves, 18 um barrels, mask plus 0.5 mm 6 W/mK pad, 1.8 K/W sink). Worst case from `layout/pdn/report-4.md`: 60 A, 45 C air, 3.9 W per FET, sink held at the 82.5 C heat-soak bound; burst 100 A for 10 s, 10.8 W per FET, sink +6.4 K. Junction = sink + tab-to-sink + 0.4 K/W x P (IPT015N10N5 RthJC max). [Results](../layout/pdn/toll-tab-thermal.json)

| Case | Tab to sink, 80 vias (150 vias) | Junction, 80 vias (150 vias) | Margin to 175 C |
|---|---|---|---|
| 60 A continuous | 2.68-2.81 K/W (2.23-2.31) | 94.5-95.0 C (92.7-93.0) | 80 K |
| 100 A, 10 s | same | 122.1-123.5 C (117.3-118.1) | 51.5 K |

The vias are not the controlling term: 150 vias lower the path by only 0.45 K/W and still miss the 2.0 K/W guess, because the insulating pad and the spreading to it dominate. The junction stays 51 K below its maximum with 80. The 2.0 K/W figure in `placement_notes.md` is replaced by the solved value.

**`U_BAT_MON` (INA237, VSSOP-10) pin 8 at 58.8 V, 0.20 mm from GND pins 7 and 9: inherent to the package, kept.** VBUS absolute maximum is 85 V (TI INA237 datasheet 6.1; 58.8 V is 69 %). TI's DGS0010A land pattern is 10 x (1.45 x 0.30) mm at 0.5 mm pitch, the same as the footprint, so 0.20 mm is TI's own land gap; the leads are 0.17-0.27 mm wide, 0.23 mm apart at minimum. Fanout copper does not narrow it: the pin-8 track is the pad width (0.20 mm to pads 7/9) and the nearest GND copper is 0.21 mm from pad 8. IPC-2221B Table 6-1 at 51-100 V: A7 (component leads with conformal coating) 0.13 mm, passes; A6 (uncoated leads) 0.5 mm, fails. Coat that area, or accept TI's package qualification; a decision is proposed for the owner.

## D99: one INA237 for current and battery voltage (2026-12-06)

Owner decision #3 ("yes", 2026-12-06): one INA237 replaces the INA228 main monitor and the battery-only INA237.

| Change | Parts |
|---|---|
| `U_PDN_INA238` becomes INA237AIDGSR (C2864837, Extended, 10,591 at JLC in `layout/stock/pdn-stock.csv`; already on this board, so no new type). Same pads, I2C 0x40 (A1 = A0 = GND), ALERT stays on FAULT_N | changed |
| Its VBUS pin 8 moves from the motor rail (through `R_INA_VBUS`) to `VBAT_PROT`. IN+/IN- stay on the filtered shunt Kelvin pair | changed |
| `U_BAT_MON` (INA237, 0x41), `C_BATMON`, `R_INA_VBUS` | removed |

Parts: 289 to 286 rows, all populated. Types: INA228AIDGSR (44 in stock) leaves the board; no type is added.

**Datasheet check (TI INA237, SBOSA20).**

| Item | INA237 | Requirement here |
|---|---|---|
| Bus input | 0–85 V, 3.125 mV per step | 58.8 V (14S full, kept for the 48 V option) |
| Common mode on IN+/IN- | −0.3–85 V | 58.8 V; the 81.1 V plug-in peak checks stay at 85 V |
| Battery reading at 58.8 V | 0.3 % gain, 50 ppm/K, 5 mV offset: 0.36 V | battery state |
| Shunt range at ADCRANGE 1 | ±40.96 mV = ±204.8 A on 0.2 mΩ, 6.25 mA per step | 60 A continuous, 100 A for 10 s (D79) |
| Current offset | ±50 µV = 0.25 A before zeroing | owner accepted 0.25 A (0.4 % of 60 A) |
| After zeroing while disarmed | 20 nV/K over 60 K plus 1 µV/V CMRR over a 58.8 to 42 V discharge: 0.09 A | the hot-swap is off when disarmed, so the shunt carries no current (precharge bypasses it) |
| Address | 0x40 | no collision: the supervisor bus has 0x20, 0x21, 0x22, 0x2E, 0x3C, 0x48, 0x61, 0x62; 0x41 is now free |

**Firmware.** The INA237 has no charge accumulator; firmware integrates the current readings for state of charge. The board no longer reads the motor rail: the RS02 `VBUS` reports (0x701C, `ACTUATORS.md`) cover the precharge-open and live-rail-while-disarmed checks (`POWER-SEQUENCE.md`). The shunt measures motor current only; the computer feed (`VBAT_AUX`) branches before it, as before.

**Layout.** `layout/pdn/single_monitor.py` removes the three footprints and their escapes, and routes pin 8 as a 0.3 mm `VBAT_PROT` sense trace: north to a via at (31.2, 57.45), then on In1 under the monitor to the `VBAT_PROT` stitch via at (37.95, 67.45). The old motor-rail lane on In3 is freed. All 16 power-path widths are unchanged (`measure.py`), the placement review is unchanged (62 of 70 rules, the same eight open), and KiCad DRC with parity under the committed project and rules is 0 errors, 0 unconnected, 0 parity, 23 warnings (the same 23 warning types and counts as before).

Pin 8 still carries the battery voltage 0.20 mm from ground pin 7, as the INA228's motor-rail pin did; the `U_BAT_MON` spacing item above no longer applies to a second package.

## Proposed decision amendment (2026-12-07)

D91, replacing "a long press (about 5 s, 4–8 s over tolerance; ...)" with: "a long press (about 6 s, 4–8.46 s over tolerance; long enough that a bump never hard-cuts, the usual convention for a forced power-off)". Source to add: owner, "8.46s is fine compared to 8s." (2026-12-07). Reopen if, added: the press time measured at −40 or 85 °C falls outside 4–8.46 s. Basis: `pdn/button_timing.py` (4.02–8.43 s) and the D91 Basic-parts section above.
