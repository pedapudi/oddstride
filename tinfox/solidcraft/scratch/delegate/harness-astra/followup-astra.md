# Follow-up 11: upper-half routing, correct criterion (coordinator, 2026-12-05)

Same rules. My "above the housing crest" criterion over-stated the owner's requirement; the owner's words are "slack loops … above (not below) the actuators … hanging down … might drag against the ground and get caught". The requirement is:
- **(a) No cable point below the body floor (Z −69.06 mm) or outside the guarded silhouette, in any pose.** This is the drag/snag requirement.
- **(b) Moving loops on the upper half of the roll barrel:** a leg-side anchor at angle θ from horizontal moves to θ ± 62° in the tucks; an anchor at top-dead-centre (θ = 90°) stays between 28° and 152°, i.e. always above the roll axis (Z = r·sin θ > 0). Wrap the roll crossing over the top half within that window, inside the existing silhouette and skins (not above the housing crest).
- Fixed tails from the last anchor to each motor port may descend to the port, staying above (a).

Re-route to meet (a) and (b) with the relative-motion rules, bend radii, D86 lengths and the 0.80 mm withdrawal stack-up. Report per corner: lowest cable point vs −69.06 mm across standing, both tucks and 698 poses; the roll-crossing anchor angles. Update REPORT/STATUS and the render. Final message under 150 words.

## Why you (Astra) now
A Sol pass with this brief kept the installed route: its trial bows stayed above the axis, but the return leg reached 4.78° and hit the carrier and thigh. Solve the whole crossing: body-side anchor, the bow over the top half, and the leg-side return. The leg-side return must be fixed to the part that moves with it (the rolling housing/carrier side), so it never sweeps against the thigh; route it as a fixed tail along that part down to the ports. You may change carriers, clips and skin details inside the existing silhouette.

Owner: "Make sure all of the actuator plugs are physically possible to plug and unplug. It's okay to need partial disassembly for tight spaces but the preference is that no disassembly is needed to plug and unplug things."

Then, on that route, for every actuator plug (all power and CAN plugs at every motor port, and their mates at the breakouts):
1. Model the hand action, not only the axial path: the plug's mating stroke along its axis (connector drawing), plus a grip envelope around the plug body for the fingers (state it: e.g. a two-finger pinch about 20 mm across the grip faces and 25 mm deep along the cable, or a latch-release thumb if the connector latches), plus the approach path from outside the robot to the plug with a hand (about 60 mm wide) or, where that is impossible, a straight tool (hook/pick) path.
2. Classify each plug: **A** mate and unmate with nothing removed; **B** needs one cover or the pan removed (name it and its screw count); **C** needs more. Target all A; B is acceptable only where geometry forces it (state why); C is not acceptable: move the plug orientation, the cable exit or the anchor until it is A or B.
3. Check both standing and a service pose (state the leg pose a person would use, e.g. legs folded or the robot on its back).
4. Re-run the harness checks if anything moved. Table: plug, class, access direction, what blocks a better class. Update REPORT and render `renders/chassisD_plug_access.png`. Final message under 150 words.
