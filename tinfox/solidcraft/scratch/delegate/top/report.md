**The side-on packs top out at Z 136.6 mm.** The center deck drops 5.2 mm to Z 47.2. The proposal clears stand and sit at all three roll settings. The front thighs hit the belly in tuck.

[Three-quarter comparison](/home/sunil/git/oddstride/tinfox/solidcraft/renders/top_studio.png) · [Side comparison](/home/sunil/git/oddstride/tinfox/solidcraft/renders/top_side.png) · [Open electronics](/home/sunil/git/oddstride/tinfox/solidcraft/renders/top_open.png) · [Plan and sections](/home/sunil/git/oddstride/tinfox/solidcraft/renders/top_sections.png)

| Decision | Governing clearance |
|---|---|
| Packs | Side-on saves 2.5 mm over upright. Rails run along Y, with opposed withdrawal and 14.1 mm between cases. Pinch the buttons from above and through 22 mm deck slots. Each straight-tool machined 6061 receiver takes four M4 screws. Pack top is 47.225 + 3 sliding clearance + 86.4 mm. |
| Electronics | The five boards total 50,750 mm² before connectors against about 43,500 mm² between motor backs. The core and front breakout sit low, the rear breakout and inverted logic sit above, and pdn2 stands against the flank. The rear plug gap sets the deck height. |
| Service and wiring | Lift the deck after six screws for rear fuses. Two more tray screws expose front fuses. Pull fuses upward through 40 mm and plugs along ±X. Routed estimates are 191–380 mm for motor power and 73–153 mm for links, with one CAN trunk per leg and local jumpers. |
| Cooling | Clamp the 21 W plate through a 0.5 mm pad to finned 6061. The board-header fan draws aft-to-forward. \(Q=P/(\rho c_p\Delta T)\) gives 2.07 L/s at 30 W and 12 K rise. \(T_\mathrm{plate}=T_\mathrm{out}+21R_\mathrm{total}\) gives 77 °C at 40 °C ambient against an 85 °C target. |
| Belly | R49.25 roll-centered flanks, 3 mm walls, R9/R4.5/R0.8 details. The split 6061 shell machines from opposite Z faces. Ideal closed-section twist \(TL\sum(s/t)/(4GA_m^2)\) is 0.0025° at 33.8 Nm. |
| Lidar | Seat Z 117.1 on the forward deck extension. In normal 360° × 90° mode, the horizontal rearward ray at Z 138.6 clears both packs by 2 mm. Negative-angle mode would require about Z 167. [L2 manual](https://oss-global-cdn.unitree.com/static/Unitree%204D%20LiDAR%20L2%20User%20Manual.pdf#page=8) |

| Estimate | Today | V2 | Packs on top |
|---|---:|---:|---:|
| Mass, kg | 17.18 | 17.50 | 17.18 |
| Standing CoM above ground, mm | 285.0 | 285.2 | 294.7 |
| Fabricated body pieces / body screws | 12 / 48 | 13 / 50 | 18 / 70 |

| Pose | Ground clearance, mm | Leg gap at −62° / 0° / +62°, mm |
|---|---:|---|
| Stand | 244 | 9.05 / 9.06 / 15.06 |
| Tuck | 49 geometric | Interference at all three |
| Sit | 151 | 9.05 / 9.06 / 15.06 |

The cached kit sit and self-right poses showed no leg above the deck footprint. Packs remain exposed in a rollover. Remaining work is tuck relief and physical verification of the latch, connector reaches, harness glands, fan duty point and optical datum. The [mass ledger](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/top/mass.json) uses 1.08 kg per pack. [Board sources, assumptions and manufacturing details](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/top/form.txt) · [Private assembly](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/top/standing_top_packs.sc)