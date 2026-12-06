# Tinfox body v8 (2026-12-06)

v8 joins three studies into one checked body:
- the head (concept B, chosen from `../v7/head_concepts`);
- the two-deck interior with a hinged bay (`../../layout_2deck`);
- the v7 shell language: a light top over a dark band, drum scoops, belly pan.

Generators: `gen_v8.py`, `asm_v8.py`, `build_v8.sh`, `render_v8.sh`. Checks: `gate_v8.py`, `guard_v8.py`, `cooling_head.py`, `audit_v8.py`. Their JSON results stay local.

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
- **Bottom deck** (pan off): the pdn core and the rear breakout.
- **Board box:** two folded 5052 plates.
- **Cooling** (`cooling2.py`, VARIANT `fix_noopi`, 35 °C basis, two NF-A6x25):
  - The logic, core and pdn2 boards all reach their ratings at the same outside air, 47.8 °C: a 12.8 K margin.
  - The pdn2 component side is checked per part (`pdn2_face.py`). The hottest part, the damper resistor, reaches 119.9 °C against 122.4 at 45.3 °C.
  - Gross vent area: inlet 13,173 mm², exhaust 9,009 mm².
  - The hat fin inlet is 1,124 mm².
  - The deck window under pdn2 must stay open.
- **Access (D40):** 82 of 85 items reach grade B.
  - Rear breakout XT30_3 and core J_LINK: a side-face grip works.
  - Rear breakout XT30_6 is blocked by C_BRAKE_BULK_1/2 on the core. The proposed fix moves both 3.2 mm +X, and J_BRAKE_DUMP with them. **Owner decision (board change, D43).**
- **Deck changes:**
  - an M3 tap at (−29, 7);
  - the bay outlet strip moves to X −12..63;
  - a 12 × 24 hinge cable pass at X −26..−14 carries 11 of the 16 hinge leads.
- **Chassis interface:** unchanged.
  - The head root block uses the existing root taps (X 160, Y ±28).
  - The fence front feet use the existing deck taps (X 138.95, Y ±56).
  - The pan uses the floor taps (X ±118, Y ±14).

## Gate results
- **Swept clearance** (RS02 + RS06 union, roll −45/+60, guard 5.25): minimum 5.32 mm.
- **`motor_complex.py`:** passes for both variants.
- **Power-off rest:** the robot settles on the belly pan (pan Z −62.97, legs −62.47).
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
