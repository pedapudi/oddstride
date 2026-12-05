**V3 reaches H 39.21**, the lowest of the evaluated layouts and the only one below 40.

| Variant | H | Fuse F/R | PCB F/R | Cover g | Apex Z | Scan Z | Link F/R | Governing stack |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| today | 0 | — | — | 310.8 | 113.00 | 121.50 | — | Original core under crown |
| H 63 | 63 | 1.53/2.99 | 0.69/0.90 | 560.4 | 176.00 | 184.50 | — | Front fuse against end shoulder. PCB fails 1 mm |
| V1 | 74.75 | 22.87/25.02 | 1.00/3.50 | 604.7 | 187.75 | 196.25 | 220/368 | Front PCB Z127.125 against drafted lip |
| V2 | 59.81 | 1.33/2.38 | 1.00/3.35 | 548.9 | 172.81 | 181.31 | — | Front PCB Z127.125 against tangent at 67.316 + H, `en_end_lean` 0° |
| V3 | 39.21 | 2.21/1.001 | 6.10/18.53 | 470.8 | 152.21 | 160.71 | — | Rear fuse Z146.125 + 1 against crown at 107.921 + H |

Dimensions are mm. The breakout stack is \(84.025+21.5+20+1.6+19=146.125\). The revised capacitor at Z152.125 requires H43.33 on centreline and about H46.43 at its actual offset in H63, V1 and V2.

**What reaches 40.** V3 turns both breakouts inward and packs them at X13.35…104.35 and −78.65…12.35. The power board moves rearward 39.5 and drops to Z108 over logic at Z94.025. Its capacitor tops at Z134.6 and needs H29.89. The rear link-screw clearance beside the power brick limits the inboard shift.

Dropping power in place to Z108.5 leaves only 5.475 above the core auxiliary fuse at X10. Rotating power 90° needs 324 longitudinally versus 268.5 available. Local lowering alone still requires H72.25 at the front PCB because the brake fuse at X86.25 needs the 20 mm gap. Inboard packing with the original fuse orientations still misses H40 at the front shoulder.

V3 passed the static query. The stepped tray remains unbuilt. The V1 render retry timed out, so its prior panel was reused. [Five side views](/home/sunil/git/oddstride/tinfox/solidcraft/renders/cover_height_options.png) · [Private derivation](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/cover_opts/v3_basis.py)