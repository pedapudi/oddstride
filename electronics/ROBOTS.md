# Robots: working motor plan

**Nothing here is confirmed by the owner except:** there are enough actuators for all four robots; the agile robots use a lot of RS06; packs are two matching M18 FORGE in series for now; boards are mostly battery agnostic. Everything else is a working proposal from a Gemini chat answer, checked only for arithmetic.

| Robot | Proposed motors | Motors |
|---|---|---|
| Agile quadruped (Tinfox as it is now; owner decision) | 12 RS02 | 12 |
| Load-carrying quadruped | 8 RS04, 4 RS03 | 12 |
| Agile biped | 4 RS03, 8 RS06 | 12 |
| Load-carrying biped | 6 RS04, 4 RS03, 2 RS02 | 12 |
| **Total** | 14 RS02, 8 RS06, 12 RS03, 14 RS04 | 48 |

In the lab: 14 RS02, 16-17 RS06, 15 RS03, 20 RS04. Spares in this split: 0 RS02, 8-9 RS06, 3 RS03, 6 RS04. The agile biped's list is our adjustment; nobody has approved it. The owner said on 2026-12-02 that the agile robots use a lot of RS06; Tinfox keeping RS02 leaves the biped as the RS06 robot. Motor groups per CAN bus: 3 per bus proposed, or 6 per leg on two buses.

**Do not use the chat's peak currents.** Its own formula and inputs give about 2 to 2.5 times its stated figures for the agile quadruped, and more for the heavy robots (see the arithmetic run). Duty and efficiency values in it are assumptions. Measure real currents before relying on a battery-current limit.
