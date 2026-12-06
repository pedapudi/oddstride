# Tinfox body v8 (2026-12-06)

v8 joins three studies into one checked body:
- the head (concept B, chosen from `../v7/head_concepts`);
- the two-deck interior with a hinged bay (`../../layout_2deck`);
- the v7 shell language: a light top over a dark band, drum scoops, belly pan.

Generators: `gen_v8.py`, `asm_v8.py`, `build_v8.sh`, `render_v8.sh`. Checks: `gate_v8.py`, `guard_v8.py`, `cooling_head.py`, `audit_v8.py`, plus `efrun.py`/`efchk.py` (end-frame rebuild and edit), `foot_r3.py` (foot and pan loads), `joggle.py` and `panchk.py` (pan against the layout boards). Their JSON results stay local.

## Decisions taken while proceeding autonomously (owner may reverse)

| Decision | Reason |
|---|---|
| Head B: the L2 sits high in a tapered head at the end of the neck's rising line, pitched 30° down | It sees down to the line of the front feet. Legs block 0.6 % of its view, the body none |
| A 304 annealed 3/8" bail guards the L2 | Any forward lidar's window lies ahead of its own view boundary, so no out-of-view bumper can land first. The bail lands first at 58.2°, versus 61.6° for the L2. It blocks 8.9 % of the view on the ground side, which software masks. 304 is the lightest common stock that bends cold at R24 and passes the strike check (112 MPa against 137 allowed) |
| Orange Pi Zero 3W in the head | Camera ribbons are about 0.1 m; from the body they were 0.48–0.51 m. One USB-C cable through the neck (D14); head cooling is sized for 10.7 W |
| Hinged bay ("hat"): pdn2 and the front breakout hang under the lid, which opens 90° against the packs | pdn2 cannot lie in the middle band: the strip is 17.3 mm too narrow and its plug run is 203 mm against 194.8 mm free. Opening the hat exposes the whole top deck |
| C1 on the hat top at Y −39.2 | The radio sits beside it. With either head, the packs block 66° of the C1's view behind it |

## Interior (`layout_2deck/`)
- **Top deck** (hat open): the logic board.
- **Hat:** pdn2 and the front breakout.
- **Bottom deck** (pan off): the pdn core and the rear breakout. The breakout is turned 180° so that its XT30 row faces the rear end (`layout.json` `placements.breakout6`). The end-frame floor foot now starts at |X| 118.78 to leave hand space for the outer XT30 pair.
- **Board box:** two folded 5052 plates. The board standoffs are press-in (clinch) M3 standoffs in the laser-cut 5052 lower plate. The core-to-rear-breakout gap stack assumes them; screwed standoffs would need a larger gap. The gap is 1.18 mm, against a worst case of 0.98 mm and an RSS of 0.41 mm. The breakout sits 0.68 mm further rearward (−X) for this.
- **Cooling** (`cooling2.py`, VARIANT `fix_noopi`, 35 °C basis, two NF-A6x25):
  - The logic, core and pdn2 boards all reach their ratings at the same outside air, 47.8 °C: a 12.8 K margin.
  - **pdn2 component side:** re-run of the full board model on the current board (`4aa0…`) with the hat conditions: face film 6.85 W/m²K, plate 1.48 K/W (`electronics/tools/out/pdn2/ext-work/thermal-hat/`). Every rated part is within its limit up to 48.0 °C outside air. The limit is set by the input capacitor C_BUCK_IN: 104.8 °C against 105 at 47.8 °C. Next come R_BUCK_DAMP_1 (48.3 °C) and the C_RAW bank, inductor and Q_BUCK_HS (55.9–57.0 °C). This closes the old-board caveat.
  - Gross vent area: inlet 13,173 mm², exhaust 9,009 mm².
  - The hat fin inlet is 1,124 mm².
  - The deck window under pdn2 must stay open.
- **Access (D40):** all 85 items reach grade B: 35 on the top face, 21 on the hat, and 29 on the bottom face.
  - The core's J_LINK now passes the access model under the single grip rule that applies to all edge plugs: the latch is on the open face, and 10.75 of the 13 mm of side faces are clear.
  - With the breakout turned, XT30_6 and XT30_3 reach grade B without a board change.
- **Deck changes:**
  - an M3 tap at (−29, 7);
  - the bay outlet strip moves to X −12..63;
  - a 12 × 24 hinge cable pass at X −26..−14 carries 11 of the 16 hinge leads.
- **Chassis interface:** the end-frame floor foot and its taps change; the other taps are unchanged.
  - The floor foot is shorter. It now starts at X 118.78 (`ef_foot_x0`; was 112, then 118.1 before the gap stack) and still ends at the inner face, X 132.45. The part is the same front and rear.
  - The foot's floor taps move to X 125.3, Y ±14 (`ef_floor_x0`, was 118), at the centre of the shortened foot. Each is an M4 tap through the 8 mm foot, 6.52 mm (≥ 1.5d) from the foot's inner face and 7.15 mm from the plate face. The X 139 floor taps are unchanged.
  - The pan does not use the foot taps. Its tab lands bear on the end plates' flat bottom and screw into the existing X 139 floor taps (X ±139, Y ±14). In v8 the foot carries no pan load and its X 125.3 taps are unused. Frame B's floor sheet (`parts/floor.json`) uses both rows of floor taps, so its X 118 holes move to 125.3 with the taps.
  - The head root block uses the existing root taps (X 160, Y ±28).
  - The fence front feet use the existing deck taps (X 138.95, Y ±56).

## Gate results
- **Swept clearance** (RS02 + RS06 union, roll −45/+60, guard 5.25): minimum 5.32 mm.
- **`motor_complex.py`:** passes for both variants.
- **Power-off rest:** the robot settles on the belly pan (pan Z −62.97, legs −62.47).
  - The pan tab lands bear upward on the end plates' flat bottom in compression: 0.3 MPa at 3 g (`foot_r3.json`).
  - The pan screws carry only the pan's own inertia: 1.3 N each at 3 g.
  - Pan bending, bounded with all the weight entering at the tab lands and none through the band flanges: 52 MPa at rest and 157 MPa at 3 g, against a 193 MPa yield. The tab at its lower bend sees 93 MPa at 3 g.
- **Pan tabs:** two standard 45° air bends with a 1t inside radius (`joggle.py`, `pan3b.json`).
  - Every flat between or beyond the bends is at least 4t (12.7 mm), the air-bend minimum for 1/8" 5052 in a 6–8t V-die. The ramp straight is 15.6 mm and the land is 18.25 mm. Checked against a published US shop limit: SendCutSend's bending table gives a minimum formed flange of 0.476" (12.1 mm) at 90° for 0.125" 5052 (sendcutsend.com/bending-calculator, read 2026-12-06), and both flats exceed it at the gentler 45°.
  - The land runs from X 127.2 to the plate's outer face at 145.45. It starts where the M4 hole's edge is 2t + R (9.5 mm) from the upper bend, so the hole does not distort. The hole is 4.2 mm from the tab end.
  - The turned breakout's fuse holders F_X30_6 and F_X30_3 hang to Z −55.95. The ramp starts at X 109.5 and clears them by 3.11 mm.
  - The ramp passes under the floor foot. The frame bottom is one flat face at Z −46 from X 118.78 to 145.45 (|Y| ≤ 24, ray-checked), so the land sits fully on it.
  - Rejected: dropping the foot 13.8 mm to a flat pan. The pan would need no bends, but the end-frame blank would grow from 95.25 to 109.05 mm in Z (+14 %) across the whole 194 × 58.8 stock, adding about 51 g. Frame B's floor sheet would also collide with the foot. Bends are the cheaper operation.
  - Rejected: a single bend. It cannot join two parallel flats without a wedge piece.
- **Camera:** nothing blocked; it sees the ground from 350 mm ahead of the feet.
- **Head module:**
  - 3 g load: plate 1.7 MPa.
  - Strike: bail 112 MPa against 137 allowed. Root block plate bearing is 1.59× under its allowable (plate 3/16" 5052).
  - Root screws: 223 MPa against 647.
- **Head cooling:** inlet 854 mm² against 793 needed; outlet annulus 735 against 509.
- **Model and fabrication:**
  - A parameter-edit rebuild restores exactly.
  - All bodies are watertight.
  - All printed parts fit a 256 bed.
- **CNC audit:** bands, hatch, fence, hat and sheet parts are reachable with a straight tool. The neck and head shell need the shoulder split recorded in `cnc_split.json` if they are ever machined.

## Counts and mass
- **Fabricated body pieces: 14.**
  - Printed: 7.
  - 5052 sheet: 4.
  - 6061 root block, 304 bail and visor pane: 1 each.
- **Mesh pieces:** 3.
- **ISO 4762 screws: 33** (21 M3, 12 M4), plus M2.5 where a maker's thread requires it (Orange Pi 4, C1 4).
- **Head module:** 775 g. It moves the robot's centre of gravity 6.6 mm forward of v7 and adds 4.0 N on the front feet.

## Settled after the gate (2026-12-06)

- **Guard bail: 304 annealed, 3/8", 134 g.**
  - It bends cold at R24: 19.8 % outer strain against 40 % elongation.
  - It is common stock and needs no heat treatment, so it has the fewest process steps.
  - Rejected:
    - Ti grade 2 (76 g): needs R ≥ 36 bends, which changes the bail form and puts it in more of the L2's view.
    - 6061 bent soft and then heat-treated to T6 (46 g): adds a supplier step.
  - The 88 g at the nose costs 4 N on the front feet, about 2.5 % of a front-pair load.
- **C1 stays low on the hat top.** The packs block 66° behind it, leaving 294° of scan. A 60 mm post would cut the loss to 17° but adds a piece, a tall exposed stalk and a fall-strike point.
- **Vent areas.** The current cooling run (`cooling2_fix_noopi.json`) needs an inlet of 13,173 mm² and an exhaust of 9,009 mm² gross. v8 gives 13,197 (band 12,061 plus hat fin inlet 1,136) and 9,021. The 13,600 figure came from an earlier run.
- **Rear breakout XT30_6 access.** Routed to a pdn board edit: C_BRAKE_BULK_1/2 and J_BRAKE_DUMP move inboard, and DRC and verify are re-run (see electronics/pdn/CHANGES.md).

## Open

- **Bench, needs the parts (BENCH-PLAN.md tests 32–36):**
  - Orange Pi dimensions and fan curve;
  - the L2's air limit;
  - purchased masses;
  - IMX219 streaming on the A733.
- **Small:**
  - The neck free map should move to a finer grid; its underside is 2 mm above the derived line.
  - SolidCraft cannot measure the hat body, though it exports watertight.
