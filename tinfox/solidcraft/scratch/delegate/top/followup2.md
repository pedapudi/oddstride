# Follow-up 2: packs aft, lidar platform reshaped (owner, 2026-12-05)

Same hard rules as before (scratch/top or scratch/topD only; renders only as renders/chassisD_*.png, overwrite allowed; no git; delete nothing; no design-brand names).

Owner: "i don't like the shape of the lidar bay. can the battery packs be closer to the rear hip roll actuators? that should not cause any collisions."

1. **Packs aft.** Move the pack pair rearward until the rear pack sits as close to the rear hip roll actuators as their envelopes allow. Derive the stop from geometry: the rear roll motor housing, the rear thigh sweep over roll ±62° at stand, sit and level tuck (use `scratch/massing/massing.py` poses), the receiver and its leads, and the pack withdrawal path with the 22 mm finger lanes. State the binding constraint and the remaining gap (at least 2 mm to any moving part). Report the shift in mm and the CoM X change from the mass ledger.
2. **Lidar platform reshaped.** It must not read as a separate faceted block. Make it a continuation of the tube: the same section language (roll-centred crown, R9/R4.5/R0.8 family), rising smoothly out of the tube's crown ahead of the packs to carry the lidar seat, with tangent (G1 or better) transitions in side and plan views. Use the space freed by moving the packs aft to make that rise long and gentle rather than steep. Keep the lidar seat Z set by the scan plane clearing the pack tops; if the packs moving aft changes the occlusion of the lidar's downward-rear field of view, report the new occlusion angle. Keep the lidded bay under it, with its usable size reported.
3. Render `chassisD_studio.png` (today left, proposal right, same camera), `chassisD_side.png`, `chassisD_open.png`, and add `chassisD_top.png` (plan view).

Final message under 200 words: shift, binding constraint and gap, CoM change, bay size, what changed in the platform form.
