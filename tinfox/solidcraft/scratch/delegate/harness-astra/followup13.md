# Follow-up 13: close the upper route and plug access (coordinator, 2026-12-05)

Same rules as follow-up 7. Continue on your upper-route candidate; it already meets the owner's main point (roll bows 28°–152°, every jacket above the −69.06 mm floor).

Owner requirements, verbatim:
- "the main slack loops for the actuators needs to be above (not below) the actuators. Harness hanging down means it might drag against the ground and get caught on things"
- "Make sure all of the actuator plugs are physically possible to plug and unplug. It's okay to need partial disassembly for tight spaces but the preference is that no disassembly is needed to plug and unplug things"

One limit changed, with its basis: **D86 now allows every motor power lead up to 0.55 m** (read the D86 row in `electronics/DECISIONS.md`; the electrical comparison applies to each lead from its own outlet; the front 0.4 m had no separate basis). Roll and hip leads are covered too. Use the extra length for service slack, not to lengthen routes.

Close the open items by their stated causes:
1. **Knee tails 3.6–3.7 mm short (4 plugs):** add the slack at the clip within 0.55 m.
2. **Blocked approaches (FR roll 2 by its own CAN takeoff; FR hip 2 by the carrier; RL/RR roll 2 inside the brake hat and closure; the rest of the open list):** turn each plug's cable exit or takeoff so the approach faces an open side, or open a straight tool window in a printed part. A window in a formed sheet part (hat or closure) is allowed only with the section check redone (state twist against today's 0.261°). Otherwise the pan or one cover off (class B) is acceptable where geometry forces it; state why.
3. **Pitch bows protruding up to 9.79 mm (snag):** keep them inside the guarded silhouette, by route or by a guard lip on the part that carries the bow (one printed feature, not a new part).
4. **Overlaps:** clear the fixed-run, moving-pair and shared-anchor overlaps under the relative-motion rules, including the front roll bows against the end frame and the face loops against the purchased motors.
5. When the candidate passes everything (floor, silhouette, the five clearance rules, 698 sweep, withdrawal 0.80 mm, every plug A or B), **promote it into the shared assembly** and re-run the standard checks there.

Report the plug table (class, approach, what limits it) and the clearance table. Update REPORT/STATUS and both renders. Final message under 200 words.
