# PDN2 copper weight

| Routed-board result | 2 oz outer / 1 oz inner | 1 oz outer / 0.5 oz inner |
|---|---:|---:|
| Verdict at the operating limits | Disconnect via screen fails | **Fails as routed. The disconnect and shunt via screens fail, and the high-side MOSFET exceeds 125 °C.** |
| Largest combined drop on one net, `+12V_SUP` from disconnect to logic eFuse | 24.7 mV | 45.9 mV |
| Raw rail to logic outlet, including return copper | 37.6 mV | 70.2 mV |
| Raw rail to 12V EXT outlet, including return copper | 35.1 mV | 65.5 mV |
| Peak planar current density, `BUCK_LS_SOURCE` F.Cu at (26.1, 49.9) mm | 205 A/mm² | 361 A/mm² |
| Busiest via, `+12V_SUP` at (67.95, 57.70) mm | 2.824 A | 2.893 A |
| Copper-only peak rise with the plate fitted | 3.8 K | 9.1 K |
| Peak board surface at 12.5 A and 40 °C bay air | 103.5 °C | 118.3 °C |
| High-side MOSFET junction at 12.5 A and 40 °C bay air | 110.6 °C | 125.3 °C |
| High-side MOSFET junction at 12.5 A and 50.3 °C bay air | 120.9 °C | 135.6 °C |

The 0.40 mm disconnect source via at (67.95, 57.70) mm carries 0.893 A above the 2 A layout screen on the thinner stack. The logic eFuse input via at (88.45, 20.80) mm carries 2.329 A. The low-side MOSFET-to-shunt via at (24.90, 53.65) mm carries 2.128 A. All coordinates are in the KiCad board coordinate system. The high-side junction exceeds P38 by 10.6 K at the D92 bay ceiling. At 40 °C and the current margin, its junction reaches 141.0 °C and the board reaches 133.0 °C, 3.0 K over P38's surface limit. The model clears the board temperature limit at the 12.5 A rating.

| Path | Model current | Drop, 2 oz → 1 oz | Busiest via, 2 oz → 1 oz |
|---|---:|---:|---:|
| `VBAT_AUX`, link to high-side drain | 6.32 A RMS | 7.55 → 13.59 mV | 1.137 → 1.339 A |
| `VBAT_AUX`, input ceramics to high-side drain | 8.11 A RMS | 4.88 → 7.77 mV | 1.313 → 1.512 A |
| `BUCK_SW`, low side to inductor | 13.11 A RMS | 0.60 → 1.14 mV | 0.187 → 0.318 A |
| `BUCK_SW`, high side to inductor | 9.24 A RMS | 0.96 → 1.92 mV | 0.026 → 0.044 A |
| `BUCK_LS_SOURCE`, low side to shunt | 13.11 A RMS | 8.33 → 14.78 mV | 1.781 → 2.128 A |
| `BUCK_RAW`, inductor to disconnect | 14.48 A | 5.71 → 10.64 mV | 0.967 → 1.146 A |
| `+12V_SUP`, disconnect to 12V EXT eFuse | 5.25 A | 23.76 → 43.83 mV | Shares the disconnect vias |
| `+12V_LOGIC`, eFuse to logic outlet | 9.23 A | 2.04 → 3.80 mV | 0.489 → 0.724 A |
| `+12V_EXT`, eFuse to 12V EXT outlet | 5.25 A | 1.35 → 2.69 mV | 0.007 → 0.015 A |
| `GND`, logic outlet to buck shunt | 9.23 A | 5.15 → 9.95 mV | Shared return |
| `GND`, 12V EXT outlet to buck shunt | 5.25 A | 4.33 → 8.30 mV | Shared return |

Board copper loss is 0.758 W at the current thickness and 1.389 W at the thinner thickness. The copper-only rise meets the 20 K check at both weights. The combined drop is less than 0.6% of 12 V at either outlet. The outlet calculation covers board copper and excludes component and harness resistance. `post.py` reports layer-specific current density and via positions. The grid-dependent density peak locates the narrow copper but has no separate pass threshold.

## Loads and limits

[PDN2's verifier](../../../../pdn2/verify.py) sets the supply at 12.5 A and computes 7.69 A on the logic outlet and 4.77 A on 12V EXT. The verifier flags an older load table in PDN2's change record. The copper comparison uses the verifier's values. D3 adds 20% to the modelled logic peak and 10% to the fixed 55 W accessory load. This gives 9.23 A and 5.25 A concurrently, or 14.48 A on the raw rail. That envelope includes the 13.75 A obtained by adding 10% to the 12.5 A nameplate rating. The mounted model also evaluates the rated load directly. For the buck, the link current uses the 30 V power and RMS ripple budget. Switch legs use their maximum RMS values from duty cycle and triangular inductor ripple over 30–58.8 V. The input ceramic branch uses equal current per ceramic.

The design uses 18 µm barrel plating, a 2 A screen for a 0.40 mm via scaled by drill size, and a 20 K limit for copper self-heating. P38 limits the surface to 130 °C and the MOSFET junctions to 125 °C. P41 limits the winding to 115 °C. The latest layout notes estimate winding temperature through the terminals pending a measurement, so the model uses the 18 K/W terminal path without strap cooling. At 12.5 A and the 50.3 °C bay ceiling it gives 108.5 °C and 112.8 °C for the two stacks. At 40 °C and the current margin it gives 110.7 °C and 115.8 °C. The D92 design bay air is 40 °C. [P38 and P41](../../../../pdn2/DECISIONS.md), [P38 layout and 2 A via budget](../../../../pdn2/CHANGES.md), [20 K copper check](../../check_power.py), [D3 and D92](../../../../DECISIONS.md).

## Models and evidence

The electrical solver refills the routed zones in memory and uses 130 °C copper resistivity. It keeps the dielectric layers and barrel plating identical on the two stacks. The thin stack replaces 70 and 35 µm with 35 and 17.5 µm. The resulting via segment lengths follow the layer centres in the model. Both cases use the same pad groups, grid, component losses and temperature limits.

The mounted calculation uses the six-layer plate solver from `d84_thermal.py` with the four contact windows of `replace_150w.py`. It uses the current buck, input damper and outlet eFuse losses at 58.8 V. The compressed gap pad and spreader model covers 312 mm² of exposed backside copper. The plate-to-air resistance is 1.9 K/W referenced to bay air, a conservative use of the old floor-to-inlet budget. The rated-load thermal runs scale the copper loss map with the square of current. The unmounted `thermal` section of each post output shows the heat load with two exposed faces and no floor contact. The mounted results govern P38 and P41.

The P38 conclusion compares these modelled temperatures. Absolute temperatures depend on contact pressure, airflow and the converter loss estimate. The existing 80 °C TMP1075 power-up threshold still requires firmware or hardware validation at the bay ceiling. Switching ringing and fault pulses require separate checks. [Current thermal assumptions](../../NOTES.md), [Buck losses](../../../../pdn2/buck_analysis.py), [Input losses](../../../../pdn2/ramped_input.py).

[2 oz routed solve](post-2oz.json) · [1 oz routed solve](post-1oz.json) · [2 oz mounted temperatures](mounted-2oz.json) · [1 oz mounted temperatures](mounted-1oz.json)
