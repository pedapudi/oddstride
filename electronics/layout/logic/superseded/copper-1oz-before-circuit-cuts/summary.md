# Logic board copper weight

| Routed-board result | 2 oz outer / 1 oz inner | 1 oz outer / 0.5 oz inner |
|---|---:|---:|
| Verdict at 40 °C bay air | Bank 2 input-capacitor return via screen fails | **Fails as routed. The 12 V inlet exceeds its drop and wide-copper limits, and five vias exceed 1 A.** |
| Largest one-net drop, `+12V_LOGIC` from XT30 to bank 1 | 28.1 mV | 54.9 mV |
| Peak planar current density, `USB_HOST_VBUS_RAW` F.Cu at (7.3, 38.3) mm | 342 A/mm² | 683 A/mm² |
| Busiest via, bank 2 input-capacitor return at (18.60, 87.90) mm | 1.668 A RMS | 1.668 A RMS |
| Busiest via, steady `+12V_LOGIC` inlet at (25.00, 25.90) mm | 1.008 A | 1.226 A |
| Mounted copper-only peak rise | ≈1.7 K | 4.3 K |
| Mounted peak board rise with components dissipating heat | ≈43.7 K | 52.9 K |
| Hottest checked site with an 85 °C limit | ≈78.5 °C | 82.9 °C |
| Hottest estimated RT6243B junction at 40 °C bay air | ≈110.6 °C | 119.8 °C |

The 1 oz inlet path exceeds the 50 mV limit by 4.9 mV. A separate 0.10 mm-grid run of `power_check.py` with the same loads and stack thicknesses gives 28.77 and 56.16 mV. It also finds the In2.Cu wide-copper screening rise increases from 17.3 to 54.5 K near (17.2, 70.8) mm, against 20 K. The script's direct inlet copper heating estimate rises from 0.5 to 1.3 K above its reference plane. The wide-copper screen treats the section as an isolated trace and gives a different estimate from the cooled board model. [Inlet cross-check](inlet-power-check.json).

The thin-stack inlet vias at (25.00, 25.90), (21.02, 57.56) and (18.35, 73.14) mm carry 1.226, 1.148 and 1.084 A. The bank 1 ceramic return via at (21.17, 94.48) mm carries 1.061 A RMS. The bank 2 ceramic return via at (18.60, 87.90) mm carries 0.668 A RMS above the screen. Its load depends on the assumed equal sharing among the four input ceramics. The 0.10 mm run confirms the three inlet via failures and resolves the baseline inlet via just below 1 A at 0.998 A. All locations use KiCad board coordinates.

| Path | Model current | Drop, 2 oz → 1 oz |
|---|---:|---:|
| `+12V_LOGIC`, XT30 to bank 2 with all loads | 3.63 A | 21.47 → 41.78 mV |
| `+5V_SYS`, bank 1 to camera switch input | 3.30 A | 10.91 → 20.14 mV |
| `+5V_USBC_BANK2`, bank 2 to camera switch input | 3.30 A | 10.65 → 20.06 mV |
| `+5V_USBC_BANK2`, bank 2 to SBC eFuse input | 3.31 A | 7.26 → 13.36 mV |
| `USBC_DATA_15W_1_VBUS`, switch to camera connector | 3.30 A | 9.05 → 18.09 mV |
| `USBC_DATA_15W_2_VBUS`, switch to camera connector | 3.30 A | 13.07 → 26.14 mV |
| `USB_HOST_VBUS_RAW`, SBC eFuse to USB-C | 3.30 A | 7.68 → 15.36 mV |
| `BUCK5_B1_SW`, regulator to inductor | 6.95 A RMS | 3.35 → 6.70 mV |
| `BUCK5_B2_SW`, regulator to inductor | 6.64 A RMS | 3.16 → 6.31 mV |
| `LOGIC_GND`, bank 1 regulator to its input ceramics | 3.49 A RMS | 1.67 → 2.76 mV |
| `LOGIC_GND`, bank 2 regulator to its input ceramics | 3.34 A RMS | 2.10 → 3.38 mV |
| `LOGIC_GND`, bank 1 regulator to inlet during steady operation | 3.64 A | 0.71 → 1.68 mV |
| `LOGIC_GND`, bank 2 regulator to inlet during steady operation | 3.63 A | 0.97 → 2.10 mV |

Copper loss rises from 0.507 to 0.976 W. The model clears the copper-only 20 K rise limit at each thickness. The 0.20 mm grid makes local current density peaks sensitive to the cell size at copper corners. The post outputs provide current density and via current for every solved net and excitation.

## Loads and limits

The verifier gives 6.02 A and 6.01 A for the two banks and 7.69 A at the inlet with four fans. The power check uses a common upper rail voltage of 5.223 V for both banks and gives 7.72 A at the inlet. The routed-copper comparison uses the power check's loads. D3 adds 20% to the estimated regulator input and board loads and 10% to the fixed 3 A USB loads and 5 W fans. The resulting loads are 9.10 A at the inlet, 6.92 A on bank 1 and 6.61 A on bank 2. The buck paths use RMS current from triangular inductor ripple and the low inductance tolerance. The input ripple case shares current across the four bulk ceramics per buck. [Logic verification](../../../../logic/verify.py), [Copper limits and electrical loads](../../../../logic/power_check.py), [D3](../../../../DECISIONS.md).

The board's checks limit a steady copper path to 50 mV of drop, copper self-heating to 20 K above its plane, and the IPC-2221 estimate away from pins to 20 K. They screen each 0.30 mm via at 1 A. The comparison holds barrel plating at 18 µm and computes electrical resistance at 85 °C. The auxiliary power net, the USB-C ports, both 5 V converters, both fan feeds and the ground returns use the routed pads identified by the schematic. [Netlist](../../../../logic/netlist.csv), [Parts](../../../../logic/parts.csv), [Post-layout input](../../post-spec.json).

## Cooling and scope

The mounted calculation uses the L69 cooling condition of a 41.5 × 38.5 mm bottom land, 1 mm gap pad at 3 W/(m·K), 3.67 K/W fin sink and 3 m/s airflow. It applies the current component loss estimates and the routed copper's dissipation over the board. The logic model spreads module power over the socketed XIAO bodies' projected areas. The unmounted post model deposits that power in individual signal pads, creating an artificial hotspot. The mounted 2 oz result uses the 1 oz copper loss distribution scaled to the 2 oz loss. [L69 and L72](../../../../logic/DECISIONS.md), [Land model](../../land_thermal.py), [Airflow estimate](../../airflow.md).

The mounted model uses the 85 °C ratings at connector and X5R capacitor sites and a 125 °C recommended junction limit for the RT6243B. Its junction-to-board temperature estimate uses 8.6 K/W from the previous converter model as a package proxy. At 40 °C bay air the checked sites are below their ratings. At the 55.5 °C D92 logic ceiling the same margined load increases all temperatures by 15.5 K in the linear model. The tightest 85 °C site then reaches approximately 94.0 °C on the current stack and 98.4 °C on the thinner stack. [D92](../../../../DECISIONS.md), [RT6243B datasheet](https://www.richtek.com/content/dam/richtek/data/en/resources/product-specifications/rt62/rt6243a-rt6243b/product-data-sheets/pdf/DS6243AB-01.pdf).

The four differential pair checks in the existing spec stay within their modelled 81–99 Ω band, changing from 87.2 to 96.0 Ω with fixed dielectric and the thinner copper. Actual fabrication impedance and transient fault heating remain unverified. L72 removes the LiPo connector and fuse, so the old `lipo_board_temp.py` model has no site on the current board.

[2 oz routed solve](post-2oz.json) · [1 oz routed solve](post-1oz.json) · [2 oz mounted temperatures](mounted-2oz.json) · [1 oz mounted temperatures](mounted-1oz.json)
