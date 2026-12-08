# Robots: working motor plan

**Nothing here is confirmed by the owner except:** there are enough actuators for all four robots; the agile robots use a lot of RS06; packs are two matching M18 FORGE in series for now; boards are mostly battery agnostic. Everything else is a working proposal from a Gemini chat answer, checked only for arithmetic.

| Robot | Proposed motors | Motors |
|---|---|---|
| Agile quadruped (Tinfox) | 12 RS06 | 12 |
| Load-carrying quadruped | 8 RS04, 4 RS03 | 12 |
| Agile biped | 4 RS03, 8 RS06 | 12 |
| Load-carrying biped | 6 RS04, 4 RS03, 2 RS02 | 12 |
| **Total** | 2 RS02, 20 RS06, 12 RS03, 14 RS04 | 48 |

In the lab: 14 RS02, 16-17 RS06, 15 RS03, 20 RS04. Spares in this split: 12 RS02, 3 RS03, 6 RS04; RS06 is short by 3-4, so the agile biped's motors need a new plan. The agile biped's list is our adjustment; nobody has approved it. The owner said on 2026-12-02 that the agile robots use a lot of RS06; Tinfox is all RS06 (2026-12-08). The owner wanted RS02 on the hip roll if it could survive kicks; `tinfox/solidcraft/scratch/roll_actuator/REPORT.md` shows an RS02 roll already runs at its rated torque (RMS) in a steady trot and exceeds its peak in a fast trot, push recovery and a two-foot 15 cm drop, so it fails before kicks matter. The CAD has carried RS06 on all joints since 2026-12-06. Motor groups per CAN bus: 3 per bus proposed, or 6 per leg on two buses.

**Do not use the chat's peak currents.** Its own formula and inputs give about 2 to 2.5 times its stated figures for the agile quadruped, and more for the heavy robots (see the arithmetic run). Duty and efficiency values in it are assumptions. Measure real currents before relying on a battery-current limit.
