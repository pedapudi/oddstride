# Side openings in the N2 chassis study

The two recesses sit on the printed crown, service door and pan shoulder. Their nominal body-frame X extents are −112 to −15 mm and +15 to +100 mm. The 30 mm band retains the original skin contour. The long recess follows the same shoulder and pan profile over the whole 212 mm run. Both are straight-access cuts from outboard and blend into the adjacent skin. The pan and door retain their service splits.

| Opening or relief | Source | Function and dimensions | Treatment |
| --- | --- | --- | --- |
| Cover reveal and door perimeter | `chassis_d_crown.json`, `chassis_d_access_door.json` | Removable side access. Locating jamb and rail support the panel. | Retained. The recess crosses the join without bridging the removable door. |
| Door M3 clearance, jamb pilots and bridge-finger relief | `chassis_d_access_door.json`, `chassis_d_crown.json` | Fastener insertion, door location and withdrawal past the bridge fingers. | Retained at their original locations. |
| Four original upper data exits and aft link riser | `chassis_d_crown.json` | CAN and link harness routes through the crown. | Retained. The upper raceways continue to the same exits. |
| Four upper roll cable exits and front-right open web | `fixed_race_crown.json`, `fixed_race_door.json` in the upper-route candidate | Cable exits from the comb risers to the roll barrels. The front exit breaks the crown's end edge. The rear exits enter from the outboard side above the door rail. | Retained at the upper route coordinates. No lower exit is used. |
| Crown swept openings, right 0–3 and left 4–6 | `chassis_d_crown.json` | Connector, plug and tool paths. The front and aft tool envelopes cross the skin at different positions. | Existing through profiles retained inside or alongside the dishes. |
| Side-door latch opening and CAN 2 slot | `chassis_d_access_door.json`, `logic_service_door.sc`, `fixed_race_door.json` in the upper-route candidate | Logic CAN 1 straight latch access and CAN 2 oblique latch access. CAN 2 passage is 15.13 × 10.66 mm. | Retained. |
| CAN 3 and CAN 4 slots | `fixed_race_crown.json` in the upper-route candidate | Logic latch access. The slots are 13.65 × 10.66 mm and 9.81 × 11.66 mm. | Retained at their existing tool axes. |
| Four lower `CombGlandOpening` cuts | `chassis_d_pan.json` | Legacy harness exits around the lower roll route. | Omitted when replaying the pan. The upper exits carry the cable route. |
| Front barrel lead pass | `chassis_d_pan.json` | Inner wire passage around the front barrel. | Retained. |
| Pan plug and tool windows | `chassis_d_pan.json` | `OuterAccessRight0–9`, `OuterAccessLeft10–20`, both `OuterAccessSegment` cuts, and `OuterAccessMotion` right 0 and left 1–3. Lower tool and connector withdrawal paths. | Retained. |
| Two rear roll tool slots | `straight_service_pan.json` in the upper-route candidate | Straight 8 mm shoulder-tool passages. The slots are 9.78 mm wide and 16.09 and 16.46 mm long. | Retained with their original insertion axes. |
| Four pan release-liner cuts, two rear inner liner cuts and four drop clearances | `chassis_d_pan.json` and linked `chassis_d_tools` recipes | Thigh and linkage clearance, including the envelope at full roll tuck, and clearance for module release. | Replay keeps these tools. The dish removes exterior material around them. |
| Pan printed lands, retained ribs and fastening bosses | `chassis_d_pan.json` | Pan-to-frame fasteners, supports and harness retention. Printing reliefs and attachment features account for smaller localized cuts. | Retained. |
| Cover reveal, seams and fastening holes along the metal spine | `chassis_d_spine_hat.json`, `chassis_d_spine_closure.json` | Two-piece torsion-box closure. Bridge M4, rack M3, breakout M3, frame M4, locating dowel and pan nut seats. | The outer dishes stop outside the metal. |
| Air exchange and mass | Printed crown, door and pan | The power board has fan headers. The chassis recipes identify no dedicated duct inlet or outlet or flow-area requirement. No documented aperture serves solely as a lightening hole. | The side design retains the identified service passages. Cooling capacity and any incidental ventilation change from closing the old glands are unverified. |

The render study retains the original angled and edge-open through passages. The dish groups their visible edges, but several keep their original outlines. Replacing those openings with a single aligned slot at each cluster would require another service-envelope layout and a new minimum-section check.

The original crown handling calculation applies 40 N at the unchanged strip within \(|Y|=7–67\) mm. Its section modulus is 27.51 mm³ and bending stress is 21.81 MPa against the documented 27 MPa through-layer allowable. The local nominal wall allowance at the exterior dish is 1.72 mm, from a 2.40 mm side wall, a 0.63 mm relief and a 0.05 mm surface allowance. The local wall allowance excludes the edges of through openings.

[Report 13 baseline access table](../../delegate/harness-astra/report-13.md) · [Harness sector notes](../../delegate/harness-opus2/notes.md) · [Handling load calculation](../../../build/chassis_d_upper_release/crown-section-check.json)

## Motion and access results

| Side treatment | Standing, mm | −62° tuck, mm | +62° tuck, mm | 698-pose sweep, mm |
| --- | ---: | ---: | ---: | ---: |
| Two scallops | 39.64 | 4.72 | 0.00 | 4.38 |
| Long recess | 39.64 | 4.72 | 0.00 | 4.38 |

Both versions retain contact between the front-left inner thigh and the side door at +62°. The source upper-route skin also contacts the front thighs at that pose. The larger relief needed to open the reserve severed part of the crown, so the render study keeps the smaller relief. The hands and tools were screened in standing and in the open folded service fixture. Seventeen plugs retained class A in the rerun. The matching screen on the upper-route reference returned 20 class A and did not reproduce the published four knee-access passes. The same screen found three additional class A losses with N2 and the revised skins.

| Plug | Report 13 | Reference rerun | Two scallops | Long recess |
| --- | --- | --- | --- | --- |
| FL roll 1 | A | A | A | A |
| FL roll 2 | A | A | A | A |
| FL hip 1 | A | A | A | A |
| FL hip 2 | A | A | Open | Open |
| FL knee 1 | A | Open | Open | Open |
| FR roll 1 | A | A | Open | Open |
| FR roll 2 | A | A | A | A |
| FR hip 1 | A | A | A | A |
| FR hip 2 | A | A | Open | Open |
| FR knee 1 | A | Open | Open | Open |
| RL roll 1 | A | A | A | A |
| RL roll 2 | A | A | A | A |
| RL hip 1 | A | A | A | A |
| RL hip 2 | A | A | A | A |
| RL knee 1 | A | Open | Open | Open |
| RR roll 1 | A | A | A | A |
| RR roll 2 | A | A | A | A |
| RR hip 1 | A | A | A | A |
| RR hip 2 | A | A | A | A |
| RR knee 1 | A | Open | Open | Open |
| FL breakout roll | Open | Open | Open | Open |
| FL breakout hip | Open | Open | Open | Open |
| FL breakout knee | Open | Open | Open | Open |
| FR breakout roll | Open | Open | Open | Open |
| FR breakout hip | Open | Open | Open | Open |
| FR breakout knee | Open | Open | Open | Open |
| RL breakout roll | Open | Open | Open | Open |
| RL breakout hip | Open | Open | Open | Open |
| RL breakout knee | Open | Open | Open | Open |
| RR breakout roll | Open | Open | Open | Open |
| RR breakout hip | Open | Open | Open | Open |
| RR breakout knee | Open | Open | Open | Open |
| Logic CAN 1 | A | A | A | A |
| Logic CAN 2 | A | A | A | A |
| Logic CAN 3 | A | A | A | A |
| Logic CAN 4 | A | A | A | A |

The FL hip 2 probe meets the nose lid and bracket. The FR hip 2 tool approaches through the camera and neck envelope. The FR roll 1 check finds the upper cable in the alternate puller path. The twelve breakout entries retain the published open status at the 0.35 mm PCB clearance.

[Two-scallop pose witnesses](../scallop_two/clearance.json) · [Long-recess pose witnesses](../scallop_long/clearance.json) · [Reference service rerun](access.json) · [Two-scallop tool approaches](../scallop_two/access.json) · [Long-recess tool approaches](../scallop_long/access.json)
