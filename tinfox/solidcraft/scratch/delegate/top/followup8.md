# Follow-up 8: solve the harness (coordinator, 2026-12-05)

Same hard rules. Run this on the DFMA body from follow-up 9 (boards and routes may have moved). Your harness trial (report-7, `scratch/sweepD/sweep.txt`) found: the roll crossing loop bends to R29.6 against a 56.8 mm flex requirement; roll loops overlap the pan (2.6 mm, pose 517) and come within 0.45 mm (pose 449); 33 fixed routes pass through solids (deepest 3.2 mm, Power_link / RectangularBay); the knee pitch crossing has no solved loop; fuse access needs the crown and trays lifted. Solve these from geometry; don't trade them away.

## Step 0: printed-material review (owner, 2026-12-05: "The Bambu H2D can print stronger material like ABS or exotic engineering material. It's better to not rely on that for all the strength but it can help")
Before the harness work, revisit the DFMA body you just made:
- The metal skeleton stays the primary load path: it alone must carry the hip loads, pack loads at 3 g and the twist limit, with the skin removed.
- The printed skin may add secondary stiffness and carry local loads (lid, panel, head, cable clips, pack receivers if they were printed), with the material chosen per part from what the H2D prints (e.g. PETG-CF, ABS/ASA, PA-CF, PC). Pick each from its requirement: heat (pdn2 plate up to 74 °C, motor housings), UV/outdoor (ASA over ABS), impact (belly pan, head), creep under screw preload (heat-set insert bosses), cost and print difficulty (enclosure, drying). Use published datasheet strength and HDT with a 2× load factor and a stated layer direction; keep PETG-CF at 15 MPa where it stays.
- Where a stronger material lets a metal part become printed, or a printed part become thinner and lighter, say so with the numbers; don't move primary load to print.
- Give a table: part, material, why, allowable, worst stress, mass.

0. Keep the belly raceway and access panel from follow-up 9; route the fixed runs along it.
1. **Roll crossing.** The bend requirement scales with the bundle diameter. Split each leg's crossing into the smallest practical cables (state each OD and its flex minimum bend from a cited spec) and lay them as a partial wrap around the body-fixed roll housing barrel (radius about 43 mm) in an open channel (no undercut; a straight-tool groove or clips on the barrel), so the cables bend at constant radius and wind/unwind over ±62° instead of looping. Show length change, bend radius at both extremes, and clearance to the carrier, thigh and pan over all 698 poses. If a wrap can't meet the bend radius, size a loop that does and give it a home clear of the pan.
2. **Knee pitch crossing.** Identify which motor's lead crosses the hip pitch joint (read the leg assembly), and solve it the same way (wrap on the hip pitch axis or a loop with a stated home).
3. **Fixed routes.** Re-route every fixed segment with at least 2 mm to solids (or a stated clip/channel that holds it), through the stated grommet exits.
4. **Service.** Every blade fuse and every board connector reachable with the bay lid or one access cover off, without lifting the crown or trays. Re-arrange the boards if needed (the breakouts' fuse rows facing an access opening), keeping their heat paths and lead lengths.
5. Re-run the 698-pose sweep with cables as bodies. Done means 0 overlaps and a minimum gap of at least 2 mm for cables and moving parts.
Render `chassisD_harness.png` and `chassisD_harness_roll.png` again. Final message under 300 words.
