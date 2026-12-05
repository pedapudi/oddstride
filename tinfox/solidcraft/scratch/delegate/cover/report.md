| Variant | H | Fuse F/R | PCB F/R | Cover g | Apex Z | Scan Z | Link F/R | `en_end_lean` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| today | 0 | — | — | 310.8 | 113.00 | 121.50 | — | — |
| H 63 | 63 | 1.53/2.99 | 0.69/0.90 | 560.4 | 176.00 | 184.50 | — | — |
| V1 | 74.75 | 22.87/25.02 | 1.00/3.50 | 604.7 | 187.75 | 196.25 | 220/368 | — |
| V2 | 59.81 | 1.33/2.38 | 1.00/3.35 | 548.9 | 172.81 | 181.31 | — | 0° |

Dimensions are in mm. V1’s fuse-block corners span X/Y **[23.8,90.1] × [−22.5,15.5]** front and **[−123.1,−56.8] × [−15.5,22.5]** rear, at Z 127.125 and 146.125. H 43.31 suffices for the fuses. The front PCB governs: \(H=127.125-52.425+\sqrt{1-(4-3\sec 1.5^\circ)^2}=74.745\).

V1’s longest routes pass over the boards at Z 164 and descend outside −Y. Both fit 500 mm with upward-clocked lugs. Plugs remain side-accessible, swap sides, and shift inward 20.16 mm, increasing the largest offset to each fixed slot by 20.16 mm. Fuse pulls stay vertical, nearer the center.

V2’s upright R20 blend clears the fuses at H 58.48. The front PCB sets \(H=127.125-67.316=59.809\) at the wall tangency. The end view loses the tapered wall highlight.

Choose V2 for the lowest compliant height and the existing cable layout. Reaching H 40–45 requires another geometry change.

Rendering exceeded two minutes. V2 uses the first verified build’s mesh after the rebuilt STEP reimport timed out. V1 reuses fixed frame margins. [Four side views](/home/sunil/git/oddstride/tinfox/solidcraft/renders/cover_height_options.png) · [Private files](/home/sunil/git/oddstride/tinfox/solidcraft/scratch/cover_opts)