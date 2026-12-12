# Tinfox bay cooling, derived from the flow it needs (2026-12-06)

**Method.** The bay is one sealed duct. The flow follows from the heat, shallow channels set the air speed, and the vents are sized last from that flow and the fan pressure. The basis is 35 °C outside air (D92) and each part's own rating, with no other margin. Model: `cooling.py` → `cooling.json`; logic-board need: `logic_need.py` → `logic_need.json`; drawing: `duct_schematic.png`.

**Result.** A two-stage sealed duct, two Noctua NF-A6x25 PWM fans, one inlet and one exhaust. Every board stays within its rating up to 45.8 °C outside air. Noise is 22.3 dB(A).

## 1. Stream order and flow

**Order.**
- **Stage 1:** the logic board and the pdn sink share 35 °C inlet air, side by side. They tolerate local air of only 47.8 °C and 45.8 °C.
- **Stage 2:** pdn2 runs last, because it tolerates 60.0 °C air.
- Putting pdn2 first would heat the logic's air by 3.3 K and cut its margin from 10.8 K to 7.5 K.

**Path.**
1. Two fans blow in through an inlet on the +Y side of the band into a plenum below a new deck.
2. Stage 1 runs from +Y to −Y: over the logic top (under the deck), through the core–logic layer, and through the pdn sink fins under the core.
3. The air rises on the −Y side (Y −58..−98, X −61..35).
4. Stage 2 runs from −Y to +Y across the pdn2 plate fins and its component side. It is bounded by the crown's rear face (X −26) and a crown rib at X 35.
5. The air leaves through an exhaust plenum and out of the crown's +Y side.

Every stage runs along Y because the rack webs and logic guides close the layers front and back.

**Flow.** 5.06 L/s.
- The logic layer air is 3.9 K above inlet, pdn2's inlet air 6.5 K above, and the outlet is at 44.8 °C.
- For scale, a 10 K rise for all 56.4 W would need 4.97 L/s.

## 2. Channels

| Channel | Free area | Flow | Speed |
|---|---|---|---|
| Logic top, under the deck (Z 25.1..31.0) | 483 mm² | 0.66 L/s | 1.37 m/s |
| Core–logic layer | 1,921 mm² | 3.66 L/s | 1.91 m/s |
| Logic sink fins (inside that layer) | — | 0.29 L/s | 0.77 m/s |
| pdn sink fins | 945 mm² | 0.37 L/s | 0.39 m/s |
| pdn2 plate fins | 768 mm² | 0.81 L/s | 1.05 m/s |
| pdn2 component side | 1,802 mm² | 2.34 L/s | 1.30 m/s |

- **pdn sink opening.** The pdn sink is fed through a 217 mm² opening in the plenum wall. Its size makes the logic board and the pdn reach their ratings at the same outside temperature, which maximises the lower of the two. Without it, the low-resistance sink would starve the logic.
- **Deck.** The 1.2 mm deck sits at Z 31.0..32.2, between the connector tops and the bottom edge of pdn2.

## 3. System curve and fan

The pressure model includes:
- laminar plate friction, 12μLv/g²;
- sudden contractions and expansions;
- part drag, plus a 1 mm allowance for small components per board face;
- fin-sink pressure drop and heat transfer;
- the −Y rise as two bends;
- the mesh, as a woven-screen loss;
- the window ribs, as a perforated-plate loss.

The operating point is 5.06 L/s at 10.76 Pa:

| Element | Pressure | Share |
|---|---|---|
| Inlet | 0.81 Pa | 7.5 % |
| Stage 1 | 5.14 Pa | 48 % |
| −Y rise | 1.47 Pa | 14 % |
| Stage 2 | 2.54 Pa | 24 % |
| Exhaust | 0.81 Pa | 7.5 % |

**Fan: two NF-A6x25 PWM side by side, blowing in at the filtered inlet.**
- **Fit.** The inlet box is 60 mm tall (Z −28..32), so 60 mm is the largest frame that fits.
- **Curve.** The spec sheet's curve points are (m³/h, mmH2O): (20.1, 0), (15.9, 0.12), (11.2, 0.81), (6.3, 1.48), (0, 1.96).
  - Source: [Noctua NF-A6x25 PWM Specification](https://cdn.noctua.at/media/8086954b/38529840-f16f-4ea5-94ad-e6a09fc0375b/Noctua%20NF-A6x25%20PWM%20Specification.pdf), section 3.2.
  - The sheet's headline 29.2 m³/h disagrees with its own curve, which reaches only 20.1 m³/h at zero pressure. The model uses the curve.
- **Operating point per fan.** 9.1 m³/h at 1.10 mmH2O. That is 45 % of free air and 56 % of shut-off pressure, in the middle of the curve.
- **Noise.** 19.3 dB(A) per fan at 3000 rpm, so 22.3 dB(A) for the pair.
- **Why two fans.** One fan gives 3.57 L/s, and the logic board then reaches its rating at 34.5 °C outside air, below the envelope.
- **Other Noctua sizes, one fan each.** All are from the same Noctua specification sheets.
  - [NF-A8](https://cdn.noctua.at/media/800cb82a/Noctua%20NF-A8%20PWM%20Specification.pdf): 5.50 L/s.
  - [NF-A9](https://cdn.noctua.at/media/f80fad0c/Noctua%20NF-A9%20PWM%20Specification.pdf): 5.98 L/s.
  - [NF-A9x14](https://cdn.noctua.at/media/73d8efff/Noctua%20NF-A9x14%20PWM%20Specification.pdf): 5.17 L/s.
  - [NF-A12x15](https://cdn.noctua.at/media/c2708ed7/Noctua%20NF-A12x15%20PWM%20Specification.pdf): 5.48 L/s.
  - A single NF-A8 (17.7 dB(A)) would match the pair, with a 45.3 °C limit. It needs an 80 mm box, which would cross the deck and the crown/band joint, so none of these fit.
- **No high-speed fan.** Standard quiet fans meet the need.
- **Why blow in at the inlet:**
  - The bay runs above outside pressure, so seams leak clean air out instead of drawing dust in.
  - The fans run in 35 °C air.
  - The filter can be serviced from outside.

## 4. What each board gets against its need

| Board | Gets | Needs | Margin | Highest outside air |
|---|---|---|---|---|
| logic (limited by J_EXP_B_1) | 1.37 / 1.91 m/s on its faces (1.63 m/s equivalent); sink 3.46 K/W | 1.02 m/s equivalent | 10.8 K | 45.8 °C |
| pdn | sink 1.84 K/W; hottest part 74.2 °C | ≤ 2.53 K/W | 10.8 K | 45.8 °C |
| pdn2 | 41.5 °C inlet air; plate 1.31 K/W; MOSFET 106.5 °C | ≤ 2.35 K/W | 18.5 K | 53.5 °C |

- **L69's 3 m/s is inflated.** It was derived at 55 °C bay air. At the 35 °C envelope, the board team's own model needs 1.02 m/s (`logic_need.py`).
- **3 m/s would need the v4 fan class.** It would take 8.4 L/s and 23.9 Pa inside the duct alone, more than the pair's 19.2 Pa shut-off pressure.
- **On a hot day the bay limits the robot.** The 45.8 °C outside-air limit is below the RS02 actuators' 50 °C rating.

## 5. Vents

Each vent is held to 7.5 % of the fan pressure, 15 % together. The required gross area is A = Q·√(K·ρ/2 ÷ (0.075·p)).

| Vent | Window | Construction | Required / window gross | Free area |
|---|---|---|---|---|
| Inlet | band +Y side, X −64..58, Z −26..30, directly over the fans | open window, ribs 90 % open, dust mesh with 45 % open area | 6,463 / 6,832 mm² | ≈2,770 mm² |
| Exhaust | crown +Y side, X −24..58, Z 50..106; its plenum runs forward to a crown rib at X 62 | open window, ribs 90 % open, insect mesh with 60 % open area | 4,420 / 4,592 mm² | ≈2,480 mm² |

- **Check the mesh.** The 45 % open area is assumed; measure it on the filter actually bought.
- **Open windows, not slots.** With a slot model (Cd 0.6, 60 % open), the same 15 % would need 13,300 and 11,700 mm².
- **Smaller windows cost flow.** Flow is the lever:

  | Window size | Flow | Vent share of fan pressure | Highest outside air (logic / pdn / pdn2) |
  |---|---|---|---|
  | 70 % | 4.82 L/s | 26 % | 44.3 / 44.8 / 52.4 °C |
  | 50 % | 4.45 L/s | 41 % | 42.0 / 43.2 / 50.5 °C |

- **Both vents are on +Y.** This follows from the two-pass path.
  - The 44.8 °C exhaust leaves at about 1.1 m/s, 20 mm above the inlet, and rises.
  - A slight lip at the crown/band joint deflects the warm air away from the inlet.
- **Rain hood.** A downward-open hood over each window keeps the 15 % rule if its mouth is at least the window's gross area.
- **Front cap.** It is not used. As an intake it is good for rain and dust: high, forward-facing and sheltered. But its air would have to pass the front end frame between the roll stacks and run back 60–110 mm to the stage-1 entry. That adds a duct and a bend, about 1–2 Pa. It is acceptable but not better than the side inlet.

## 6. Seams to close

**Leak budget.**
- In the plenum and stage 1 the pressure is about 10 Pa, so an open gap passes about 2.5 m/s.
- Each 100 mm² of gap there bypasses about 0.25 L/s, which is 5 % of the flow. Keep the total at or below 100 mm², for example a 0.5 mm gap over 200 mm.
- Stage 2 is at only 1–3 Pa, so leaks there matter little.

**Seams and closures:**
- **v4 side grilles:** delete all 16 slots. The +Y band area becomes the inlet window; the −Y side becomes plain skin.
- **Crown/band joint (Z 47.2):** a printed overlapping lip, or foam in the joint.
- **4.1 mm slot over the brake hat:** foam strip. Left open, it would bypass 0.40 L/s.
- **Deck cutouts at the XT60 connectors and F_ORIN:** tight cutouts with a lip, or foam.
- **Harness grommets and pack dock:** foam or grommet lips.
- **Nose reveal and end-frame joints:** foam, or keep them outside the sealed volume behind the X 62 rib and the X −70.4 web.

## 7. Comparison with v4

| | v4 | This proposal |
|---|---|---|
| Fan | one 60×25 high-speed fan: 18 L/s free air, 135 Pa shut-off | two NF-A6x25 PWM |
| Noise | about 46.5 dB(A), from distributor listings for a Delta AFB0612EH-class fan of that airflow | 22.3 dB(A) |
| Flow | 15 L/s, three times the need at 35 °C | 5.06 L/s |
| Logic air speed | 3.21 m/s, chasing L69 | 1.63 m/s equivalent against a 1.02 m/s need |
| Openings | 16 slots on both sides: 12,240 mm² free, about 21,800 mm² gross; no sealed path | one 6,832 mm² inlet and one 4,592 mm² exhaust; everything else sealed |
| Vent loss | 18.9 of 22.8 Pa (83 %) under the slot vent model | 1.6 of 10.8 Pa (15 %) |

v4 pushed three times the needed flow through vents that were too small for that flow yet looked large, so the grilles and leaks took most of the fan pressure.

## 8. Parts and failure case

**Parts.**
- **Added:**
  - one printed duct tray (deck, plenum floor, end walls at the rack webs, fan seat);
  - one more fan;
  - the inlet dust mesh;
  - the exhaust mesh.
- **Moulded into the crown, not separate parts:** ribs at X 35 and X 62.
- **Removed:** the v4 grilles.
- **Proposed:** the band clamps the fans into the tray, with the inlet foam gasket as the spring, so the fans need no screws.

**Failure.** A stopped fan or blocked intake is handled by the latched over-temperature trip (D10), and no redundancy is designed. With one fan stopped, the logic board's limit falls below the envelope; the fans' tach signal should report the stopped fan.

## Open items

- **pdn sink precondition.** The pdn sink under the core conflicts with the brake hat and the rack cross member, as already noted in v4. Its fins must run along Y; a half-brick sink available that way is not yet confirmed.
- **Unchecked placements.** The fan pair (X −64..56, Y 70..95, Z −28..32) and the exhaust plenum's forward extension to X 62 are checked only against part bounding boxes, not the solids.
- **Pack bridge clearance.** The −Y rise between X −61 and −26 needs its height clearance under the pack bridge confirmed when the tray is modelled.
