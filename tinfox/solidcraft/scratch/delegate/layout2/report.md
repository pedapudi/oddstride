[Same-camera comparison with fuse-access insets](/home/sunil/git/oddstride/tinfox/solidcraft/renders/layout2_options.png)

| Candidate | Breakout PCB position, mm | Outside access | Static leg clearance | Core links, front/rear max |
|---|---|---|---|---|
| 1 · End walls | X ±156.95, Y ±34.5, Z −139 to −48 | Pull fuses toward the end, plugs sideways | Base overlaps thigh at inward roll | 366 / 491 mm |
| 2 · Under floor | \|X\| 22.6–113.6, Y ±34.5, Z −60.675 | Pull fuses down, plugs sideways | Cap clears 5.37 mm. Tucked plug clears 0.17 mm | 329 / 430 mm |

Static samples include standing and tucked thighs at ±62° roll. All links meet 500 mm.

| Motor leads, roll / hip / knee, mm | End walls | Under floor |
|---|---:|---:|
| FL | 171 / 283 / 324 | 168 / 328 / 361 |
| FR | 156 / 187 / 324 | 153 / 232 / 361 |
| RL | 156 / 187 / 349 | 153 / 232 / 386 |
| RR | 171 / 283 / 349 | 168 / 328 / 386 |

All estimates meet 400 mm via lower gates and 96 mm roll loops. Plug height assumes 14 mm. Bend and grip space remain open. [Routed waypoints](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout2/routing.json)

**Cover.** Both retain H 0, 311 g, apex Z 113 and scan Z 121.5. Logic and PDN2 share PCB Z 58.425. The 25 mm capacitor tops at Z 85.025 against ≥106.12 inner roof. Today’s core stays at Z 82.425 and governs with 1.34 mm clearance.

**Cooling.** Four M3 screws clamp the supply’s top plate to a deck-mounted 6061 spreader through a 58.4 × 36.8 mm pad. A PDN2-header fan draws through rear roof slots, past PDN2 and out the front gate. At 30 W, \(Q=P/(\rho c_p\Delta T)=1.66\) L/s for 15 K. Estimated plate temperature is 99 °C at 40 °C ambient using \(R_\mathrm{spread}=\ln(r_2/r_1)/(2\pi kt)=0.15\) and \(R_\mathrm{conv}=1/hA=1.79\) K/W. Fan duty and shared core cooling need verification.

**DFMA.** Each printed splash cap locates on a machined base with six M3 board screws, two M3 cap screws and two M4 chassis screws. Versus today, both add five fabricated pieces and 30 screws. The belly adds four nuts. Both remove the rejected tray, four long bolts, four sleeves and 18 spacers. [Mounting and hardware details](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout2/form.txt)

Advance the under-floor layout for packaging. Increase the tucked plug clearance before committing hardware.