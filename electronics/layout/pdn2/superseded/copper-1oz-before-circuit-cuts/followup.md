# PDN2 mounted temperatures at 12.5 A

| Outer / inner copper | High-side MOSFET junction | Peak board surface | Inductor winding |
|---|---:|---:|---:|
| 2 / 1 oz | 110.6 °C | 103.5 °C | 98.2 °C |
| 1 / 1 oz | 122.7 °C | 115.7 °C | 100.7 °C |
| 1 / 0.5 oz | 125.3 °C | 118.3 °C | 102.5 °C |

All three cases use 58.8 V input, 12.5 A output, 40 °C bay air and the same component losses, including 4.45 W in the high-side MOSFET. The mounted model uses the same dielectric geometry, 18 µm via plating, gap pad, spreader and 1.9 K/W plate-to-bay-air resistance. The 0.8 mm thermal model uses the routed DC loss map for each stack, scaled from the 14.475 A copper check to 12.5 A as in the original comparison. The 1/1 oz run changes the two outer layers to 35 µm. The 1/0.5 oz replay reproduces the saved rated-load temperatures. [Plate model](../../d84_thermal.py) · [Contact windows](../../replace_150w.py) · [Original comparison](summary.md)

At 1/1 oz, the routed DC model gives 0.928 W of copper loss at the margin current and 25.9 mV from the disconnect to the logic eFuse. The busiest disconnect-source via on `+12V_SUP` at (67.95, 57.70) mm carries 2.63 A. The busiest low-side-to-shunt via on `BUCK_LS_SOURCE` at (24.90, 53.65) mm carries 2.27 A. Both exceed the 2 A via screen.

## A single added drain via brings 1/0.5 oz to 124.4 °C

Heat enters the board through drain pad 5 of `Q_BUCK_HS` on `VBAT_AUX`. With 1 W applied to that pad alone, the 13 vias in the pad carry 0.417 W directly from front to back. The plate receives 0.861 W. Only 0.247 W enters the plate directly under the pad footprint, so the board spreads most of the plate-bound heat beyond that footprint. The two contact windows around the buck receive 0.735 W together. With all rated loads active, the hottest drain cell is 118.3 °C on the front and 79.7 °C at the same location on the back. The plate is 60.6 °C. The vias shorten the path across the board, and the surrounding copper spreads the heat into the larger contact windows.

Add one plated through-via at **(27.00, 40.55) mm** in KiCad board coordinates, centered between the existing `VBAT_AUX` drain vias at x = 26.30 and 27.70 mm. Use the existing 0.40 mm drill, 0.80 mm land, and filled-and-capped via-in-pad process. The land fits on the existing front drain pad and backside drain copper. The new drill leaves 0.30 mm edge-to-edge clearance to its neighbors, against the board's 0.25 mm minimum. A geometric check also clears existing unlike-net copper by at least 0.40 mm on every layer.

Adding the drill and barrel to the thermal model gives **124.4 °C junction, 117.4 °C peak surface and 102.3 °C winding**. The estimate holds the contact windows and copper loss map fixed. The junction falls by about 0.95 K and sits 0.6 K below P38 at 40 °C bay air. That clearance is smaller than the uncertainty in the thermal model. The proposed via connects the high-side drain and leaves the separate disconnect and shunt via limits unresolved.

## P38 is 25 K below the device maximum

Infineon specifies **150 °C** maximum junction temperature for the BSC070N10NS5 in Rev. 2.3, Table 2. P38's 125 °C coordinator acceptance target is 25 K below that absolute maximum. The 175 °C figure in the floor-plate notes overstates the rating by 25 K. [Infineon BSC070N10NS5 datasheet](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bsc070n10ns5-datasheet-en.pdf#page=3) · [P38](../../../../pdn2/DECISIONS.md) · [Floor-plate notes](../../NOTES.md#floor-plate-interface)
