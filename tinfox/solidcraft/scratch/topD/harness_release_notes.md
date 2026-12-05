# DFMA harness fit

The twelve motor feeds remain separately fused. Each breakout serves two legs. The logic sends one CAN pair to each body-fixed roll motor through a Y. A second pair runs through the roll crossing to the hip motor, where the second Y feeds the knee motor. The knee stator mounts to the thigh and its feed crosses the hip pitch joint. The far termination remains 240 Ω. The two 8 AWG battery leads still require routing from the rear receivers to the core, with the existing battery series connection. No motor feed can use the 1.5 m allowance from D78 on this robot.

## Conductors and guided motion

| Circuit | Conductors | Envelope | Design bend radius |
| --- | --- | ---: | ---: |
| Each motor power feed | Two 16 AWG, fine-strand | 2.34 mm OD each, 4.68 mm side by side | 35.1 mm per separate moving conductor, 11.7 mm per fixed conductor |
| Each CAN hop | One 24 AWG twisted pair | Two 1.17 mm wires, with 2.60 mm allowed for twist and thin covering | 39.0 mm moving |
| Pack positive and negative | 8 AWG | Use 6.3 mm nominal OD | Fixed route pending |
| Core to computer power link | 16 pin, with five 16 AWG returns | 9 mm study envelope | 17.29 mm actual cable centreline, at least 12.79 mm on the inner edge |

The supply and CAN cores use catalog diameters. The 15× flex allowance comes from published continuous-flex design guidance and is a geometric screening rule for the split cores. There is no product-specific minimum or endurance curve in either hookup-wire catalogue. The twisted CAN pair needs impedance and cycle qualification. An off-the-shelf 120 Ω continuous-flex Ø6.4 mm pair requires R96 and cannot wrap directly around the R43.5 barrel. Keep its impedance requirement and the terminal room when choosing the production cable. [Fine-strand wire dimensions](https://jaguarind.com/flexible-wire/) · [Continuous-flex design range](https://www.lcsc.com/blog/understanding-robotic-cables/) · [120 Ω cable bend specification](https://products.lappgroup.com/online-catalogue/data-communication-systems/bus-system-can-devicenet/can-fixed-installation-and-high-flexibility-application/unitronic-bus-can-fd-p.html) · [8 AWG insulation dimensions](https://en.fahuacable.com/products/26278.html)

A single partial wrap with two fixed ends needs to release or recover cable. At R43.5, a 124° change in wrap sweeps 94.1 mm of cable. A double-track wrap with a translating return does maintain a constant length. Its two arc lengths are \(R(c+q/2)\) and \(R(c-q/2)\), and its turn adds \(\pi R_\mathrm{return}\). The measured geometry puts that return into the knee motor. It also consumes 178 mm per split power conductor at roll and 184–197 mm at pitch before any fixed tails. The trial was dropped.

The selected outward bow uses radial anchors R53.5–72.7 from the roll axis, with 4.8 mm between lanes and a moving land at |X| 176.25. Axial separation is 82–101.2 mm. At pitch, R51 clears the carrier rim and the cable leaves the thigh at a different radius from the knee pushrod. The front spans 90 mm axially and the rear 75 mm. At maximum deflection \(q\), chord \(c=\sqrt{s^2+[2r\sin(q/2)]^2}\). Use the outward lift \(h=r[1-\cos(q/2)]+3\), bend radius \(R=(c^2/4+h^2)/(2h)\), and fixed cable length \(2R\arcsin[c/(2R)]\). Solve the same circular arc at each pose using that length and its new chord. Both ends need a radiused, articulated exit guide because the tangent moves with the joint. The cable sweep omits the guide bodies and the final strain-relief transitions.

| Check | Roll | Hip pitch |
| --- | ---: | ---: |
| Arc lengths | 101.8–129.7 mm | 118.1 mm front, 97.2 mm rear |
| Smallest bend radius | 45.66 mm | 47.55 mm front, 40.02 mm rear |
| Single-arc longitudinal payout | 0, excess length held in bow | 0, excess length held in bow |
| Tangential travel for a simple wrap at the modeled anchor radius | 115.8–157.3 mm at ±62° | 146.9 mm front, 118.3 mm rear across recorded pitch range |

## Fixed conductors and service

The pan remains the removable fuse cover. Four 66.4 mm comb openings follow the split above the real XT30 mating faces. A soft split insert at each row would seal the opening while letting the pan drop from the installed wires. The new fixed route stubs start at the measured socket faces plus the 14 mm boot allowance. They follow the lower flanks to X ±110 mm, Y ±62, ±69 or ±76 mm and Z−50.0. The three sleeves are assigned from outside to inside, roll, hip and knee. At standing, SolidCraft reports zero fixed-stub intersections and at least 6.37 mm from cable to the structural obstacles in this check. The apertures and stubs are modeled. The moulded seals, guide fixtures and final continuations from the stubs are still open.

The power link uses fabrication-layer connector faces instead of footprint origins. Shift the motor core 5.5 mm aft, open the transverse rack rib and use the new crown and pdn2 side portals. The link passes forward of the bay wall and descends before the roll-motor back face. Its centreline is 292.8 mm with at least 2.14 mm to stationary obstacles in the standing native check. The side ports need split covers, heat-spreader retainers and strain relief. The 74 °C plate remains a heat-path requirement.

The 12 breakout ATO pull volumes clear the installed fixed sections with the four pan screws removed. Use the 40 mm puller stroke beneath the fuses. The cutouts allow the panel to drop without threading the wires. The mate assembly needs its final boots, and the core blade fuses and logic connectors still lack a one-cover service demonstration. A release cannot rely on taking out the logic PCB or crown.

The lower-bound lead ledger includes native stub length, both exact moving arcs and straight-line links between those anchors. It excludes curved tails to the motor ports. The knee paths already exceed 400 mm at both ends, even with zero motor tails. Moving either board alone does not eliminate all of the excess on the front. The rear pitch bow passes the swept-solid clearance gate, but its upper leg anchor still needs a connector approach before it can become a harness drawing. The front needs a shorter link between roll and pitch and a new protected home for power in full-roll tuck. Treat the visible wire endpoints as study boundaries.
