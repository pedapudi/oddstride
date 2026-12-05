# Follow-up 6: the full motor harness, and the pan as its raceway (owner, 2026-12-05)

Same hard rules. Owner: "think about the full motor wiring harness. is there enough room to route wires through (and out of) the chassis? it's possible the belly pan should be extended under the roll actuators to leave space for the limbs or for wiring."

Read first: `/home/sunil/git/oddstride/electronics/DECISIONS.md` D74, D78, D80 (each motor has its own fused power lead from a breakout, XT30(2+2) carrying power plus CAN; CAN chains through each motor's two ports with a Y at the first and middle motor; all three actuators of a leg sit at the hip; Tinfox leads 0.4 m or less), `/home/sunil/git/oddstride/electronics/ACTUATORS.md` (ports per motor, row near line 196), `parts/harness.json` (first, invalid model: reference only), the roll housing (`parts/roll_housing.json`: Ø60 passage) and the carrier.



## Step -1, first: fix the front bay's tuck contact (coordinator)
Your last run reported that the front thigh contacts the new front bay in full-roll level tuck. Fix it before anything else, keeping the owner's constraints (rectangular in plan, straight-sided, no taper, wedge or triangle; same radius family): derive the bay's lower outboard edges and width from the front leg's swept envelope over roll ±62° at stand, sit, level tuck, sit and self-right poses, plus at least 2 mm. Options in order of preference: a larger lower shoulder radius or a raised lower edge along the whole length (keeps the plan rectangular), then a uniformly narrower bay. Report the new width, lower-edge geometry, usable volume and the clearance.

## Step 0, before the harness: real boards in the body (coordinator)
Place the real boards before routing wires to them. Read each outline, mounting holes and connector positions from the KiCad files (Edge.Cuts, footprints) in `/home/sunil/git/oddstride/electronics/tools/out/`: `pdn/` (motor core), `breakout6/` (fitted twice), `logic/` (outline fixed; layout in progress), `pdn2/` (computer power, 76 x 142 mm). Use the tallest component heights per board (heatsinks, fuse clips, XT30, electrolytics) as their keep-in volumes.
- Fit them in the tube, the belly pan and the front bay with plug access (hand room per connector), and say which board goes where and why (heat, plug direction, lead lengths to motors, the battery leads from the rear receivers to the motor core).
- **pdn2 heat path:** pdn2 sits on a 6061 floor or plate that conducts to the body (front bay floor or tube wall). Its supply loses up to about 8 W at the Jetson load and about 19 W worst case; its team will give the maximum plate temperature. Size the plate and its conduction/convection path to the outside air and estimate plate temperature at 8 W and 19 W at 40 °C ambient.
- The motor core's heatsink (2 x power FETs, about 1.8 K/W required at 60 A) also needs a path: state it.
- Render `renders/chassisD_boards.png` (boards in place, body cut).

## Method (derive, don't fit)
1. **Inventory per leg and per end:** the wires that run from the breakouts (and the logic board's leg CAN header) to each of the three motors; which cross the roll joint (motors on the carrier) and which don't (the body-fixed roll motor). Wire gauge from D50/D78 and the breakout outlets; outer diameters from a stated common silicone wire spec; bundle diameter with a stated fill factor. Add the battery leads from the rear receivers to the motor core.
2. **Roll-joint crossing:** the carrier rotates ±62° about the roll axis and the RS02 is not hollow. Find where the carrier-side leads cross (radius from the axis) and size the service loop from geometry: length change ≈ r × Δθ, minimum bend radius (state the multiple of OD), no rub on moving edges. Show the loop's swept envelope at both roll extremes and at stand, sit, tuck.
3. **Routes:** each bundle from its board connector to its motor port as a swept tube along a real path, with exit points through the body (grommet or gland sized to the bundle), bend radii, and routed length against the 0.4 m limit.
4. **Raceway:** if the space under the roll housings is the natural path or loop space, shape the belly pan extension (from follow-up 4) as that raceway, with the legs' swept envelope + 2 mm as its outer limit. If the pan should not extend there because the loop or the legs need the space, say so.
5. Check that the packs, the front bay (follow-up 5) and the boards' connectors leave the routes clear, and that every plug can be reached for service.

## Output
- Render `renders/chassisD_harness.png` (three-quarter, body semi-transparent or cut, bundles coloured per leg) and `renders/chassisD_harness_roll.png` (one hip at −62°, 0°, +62°, showing the loop).
- Final message under 300 words: per-leg bundle diameters, the crossing radius and loop length, the tightest clearance and where, routed lengths against 0.4 m, exit points, and any change to the pan or bay.

## Last step: full working-pose sweep (coordinator)
After the harness, check the final assembly against **all 698 working poses** in `scratch/sweepD/joint_range.json` (a readable copy of the kit file `checks/fastcheck.py` uses; poses under `poses`, see `checks/fastcheck.py` lines 260–290 and 390–420 for how a pose maps to joint values). `checks/fastcheck.py` refuses this private assembly because some components are placed twice; use your own clearance tool or a copy of fastcheck's logic in `scratch/topD/`, not an edit to `checks/`. Report contacts (body pair, pose index, depth) and the minimum non-adjacent gap with its pair and pose, including the harness loops if modelled as bodies. Write `scratch/sweepD/sweep.txt`.
