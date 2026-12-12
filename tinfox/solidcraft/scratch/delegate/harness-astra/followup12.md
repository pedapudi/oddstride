# Follow-up 12: every actuator plug can be mated and unmated by hand (owner, 2026-12-05)

Owner: "Make sure all of the actuator plugs are physically possible to plug and unplug. It's okay to need partial disassembly for tight spaces but the preference is that no disassembly is needed to plug and unplug things."

Same rules. On the route from follow-up 11, for every actuator plug (all power and CAN plugs at every motor port, and their mates at the breakouts):
1. Model the hand action, not only the axial path: the plug's mating stroke along its axis (connector drawing), plus a grip envelope around the plug body for the fingers (state it: e.g. a two-finger pinch about 20 mm across the grip faces and 25 mm deep along the cable, or a latch-release thumb if the connector latches), plus the approach path from outside the robot to the plug with a hand (about 60 mm wide) or, where that is impossible, a straight tool (hook/pick) path.
2. Classify each plug: **A** mate and unmate with nothing removed; **B** needs one cover or the pan removed (name it and its screw count); **C** needs more. Target all A; B is acceptable only where geometry forces it (state why); C is not acceptable: move the plug orientation, the cable exit or the anchor until it is A or B.
3. Check both standing and a service pose (state the leg pose a person would use, e.g. legs folded or the robot on its back).
4. Re-run the harness checks if anything moved. Table: plug, class, access direction, what blocks a better class. Update REPORT and render `renders/chassisD_plug_access.png`. Final message under 150 words.
