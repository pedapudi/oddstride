# Breakout options, working notes (2026-12-04)
Sources: scratch/harness/harness-report.md (PR), runs.json, loopsize.json, parts/board_stack.json meta, INTERFACES.md,
electronics pdn/breakout/placement_notes.md, pdn/placement_notes.md, DECISIONS.md rows D40 D41 D49 D54 D58 D67 D71 D74, pdn/CHANGES.md:259.
Quotes: D41 "working assumption 5 x the wire's outer diameter" (14 AWG OD 3.6 -> R18; 11.5 trunk -> R22 per PR).
D54 "Both boards take either two M5 brass posts (stacked) or a short power cable pair ... 0.5 m or less lug centre to lug centre" (breakout notes); D62 makes it three pads.
D58 "smooth belly pan (no box)". D67 "motor leads 0.4 m or less". CHANGES.md:259 "with it [240 ohm] at the motor end of the longest lead, that lead may be 1.5 m and the other two 0.4 m".
D40 (breakout notes) "Edge plugs are gripped from above and below: the chassis must leave 20 mm clear on each side, past the board edge." "Keep 40 mm above the board free with the cover off." "Cable room past the plug: 15 mm."
## Lead decomposition from runs.json (mm). Lead = T (body trunk, option dependent) + leg-side part (option independent)
roll leg-side (RollFeed): FL 97, FR 66, RL 49, RR 114 (reported totals 298/244/250/292 minus trunk 201/178/201/178)
hip leg-side: FL 225, FR 151, RL 134, RR 242
knee leg-side: FL 405, FR 590, RL 520, RR 476  -> every knee lead is >400 even with T = 0.
T limit for 400: roll FL 303 FR 334 RL 351 RR 286; hip FL 175 FR 249 RL 266 RR 158.
## Estimate model for T (estimated): Manhattan plug-row centroid to end-frame bottom gate (|X| 139, |Y| 40, Z -38) + 45 (15 plug room + 30 ties/slack), +-40.
## Heights
Core PCB top 84.025, parts to 105.525, fuse tops ~103. Breakout PCB 1.6, fuse top +19 above PCB top.
(b-i) posts as drawn: breakout 10 mm BELOW core strip: PCB 70.8..72.4, fuse top 91.4, under-plug 70.8-52.4=18.4 (<20 by 1.6). Length 116+140=256 vs 242 (PR) -> 14 short.
(b-ii) breakout over core: bottom >= 105.5+20 (under-plug) = 125.5 (also core 40 mm: 84.0+40=124.0) -> post 41.5; PCB top 127.1; fuse top 146.1; cover roof >= 149.1 => +39.3 crown, +42 at |Y|65, +48 at |Y|81. PR said ~+41.
