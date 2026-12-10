# Logic board cooling

## Mounted logic board at a 35 °C inlet

The Tinfox sustained workload dissipates 6.46 W in the components. Running all three USB-C power ports at their full 3 A raises the component total to 9.35 W. Both thermal cases include the same 1.02 W copper-loss map from the electrical design-current solve. That map preserves a conservative allowance for the supply planes, traces and vias.

The 12 V to 5 V converters dissipate 1.32 W in the Tinfox case and 2.98 W at full USB service. The limb modules dissipate 0.285 W each at 144 MHz with CAN, USB and their on-module loads. The supervisor module dissipates 0.92 W at the assumed control and telemetry workload. The earlier mounted solve deposited 1.06 W under each limb module and 3.45 W under the supervisor. That contributed to the previous 74.5 °C spring-land estimate at 3 m/s. [Sustained loads, source calculations and fault cases](../../logic/CONTACTS-2026-12-10.md#sustained-heat-at-the-fitted-parts).

The model uses the 41.5 × 38.5 mm bottom land, gap pad and fin sink. It deposits module heat over the exposed board region under each module. The reported contact temperature is the hottest parent-board solder land. The spring touches a module pad at its other end, so spring temperature also depends on module cooling. The model includes no separate module or spring thermal mass and no radiation. It retains the existing 39.4 W allowance from the other boards when calculating the mixed bay air rise. A compute board cooled in the same airstream adds its heat to that mixed air. The Tinfox Orange Pi allowance adds up to another 0.7 K at 3 m/s if it is in that stream.

The fitted Xinyangze YZ02615125R-01 is rated to 70 °C. The YZ113915125R-01 alternate is rated to 85 °C. The HRO TYPE-C-31-M-12 USB-C receptacle limit is 80 °C. [70 °C contact drawing](https://datasheet.lcsc.com/datasheet/pdf/2f11e4266595723d4ddb06b35b6f73af.pdf?productCode=C54799669), [85 °C contact drawing p. 3](https://datasheet.lcsc.com/datasheet/pdf/0deb3e0c4c74593dc8556971bfbd40da.pdf?productCode=C7429476), [HRO TYPE-C-31-M-12 specifications](https://en.krhro.com/Product-Details/726.html).

| Workload | Air speed | Bay air | Fin plate | Hottest spring land | Second USB-C outlet | Inlet ceiling with 85 / 70 °C spring |
|---|---:|---:|---:|---:|---:|---:|
| Tinfox workload | 1.5 m/s | 43.4 °C | 51.9 °C | 61.7 °C | 63.8 °C | 51.2 / 43.3 °C |
| Tinfox workload | 2 m/s | 41.3 °C | 48.4 °C | 56.5 °C | 59.1 °C | 55.9 / 48.5 °C |
| Tinfox workload | 3 m/s | 39.2 °C | 44.8 °C | 50.8 °C | 53.8 °C | 61.2 / 54.2 °C |
| Full USB service | 1.5 m/s | 43.9 °C | 57.2 °C | 64.0 °C | 76.4 °C | 38.6 / 38.6 °C |
| Full USB service | 2 m/s | 41.6 °C | 52.9 °C | 58.1 °C | 70.7 °C | 44.4 / 44.4 °C |
| Full USB service | 3 m/s | 39.4 °C | 48.5 °C | 51.7 °C | 64.2 °C | 50.8 / 50.8 °C |

At full USB service the 80 °C outlet sets the component-rating inlet ceiling. At 3 m/s that ceiling is 50.8 °C nominal or 46.4 °C if the modeled rise is 15% higher. At that same airflow the contact land reaches 51.7 °C nominal or 54.2 °C with the higher rise. At the 35 °C design inlet, the warm case reaches 82.6 °C at the outlet at 1.5 m/s and 76.0 °C at 2 m/s. Keep the fin sink fitted and use the 2 m/s firmware floor and 3 m/s design target. [Airflow requirement](../../logic/placement_notes.md#cooling-and-airflow)

With the original 70 °C contact and Tinfox loads, the spring land sets the nominal 54.2 °C inlet ceiling at 3 m/s. The ARGB fuse's hold current can further limit operation at hotter inlets. At full USB service and 3 m/s the fuse land is estimated at 50–59 °C, against about 71.4 °C for holding 0.8 A. [Warm-rise sensitivity, fuse bound and contacts](../../logic/CONTACTS-2026-12-10.md#mounted-temperatures-at-a-35-c-inlet).

## Reproducing the mounted case

Run from `electronics/tools`. Select the current heat-source file explicitly. The judge's default source function reconstructs both regulator losses from the electrical design currents. The default `--cached` mode applies part ratings to the older 2026-12-09 heat map.

```bash
.venv/bin/python - <<'PYCODE'
import json
from pathlib import Path
import sys
from tempfile import mkdtemp

sys.path.insert(0, str(Path('../layout/logic').resolve()))
import neon_thermal as judge

spec = json.loads(Path('../layout/logic/post-spec.json').read_text())
judge.spec_with_curve = lambda: spec
judge.SPEEDS = (1.5, 2.0, 3.0)
judge.OUT = Path(mkdtemp(prefix='logic-thermal-'))
judge.main()
print(judge.OUT)
PYCODE
```

For full USB service, set the bank 2 regulator to 1.61020 W and its winding to 0.83050 W. Set the camera switches to 0.497 W each and the upstream switch to 0.507 W. For the cooling sensitivity runs, use the full USB values and apply the source changes in the contact report. Keep heat that leaves the logic PCB within the mixed bay-air balance if it is released into that air. [Cooling scenarios and assumptions](../../logic/CONTACTS-2026-12-10.md#heat-paths-and-the-original-spring).

## Earlier estimates

The historical sections below preserve the basis for the land, fins and airflow. Their logic-board temperature tables use earlier power and heat-source assumptions.

## Re-base at a 35 °C inlet (2026-12-05)

Owner: "why are you assuming 45C inlet temperature? that seems quite hot for outside air temp" and "95F is 35C which is hotter than most days the robot will experience. outside air will likely be cooler than that still."

**Basis.**
- **Bay air** = inlet + P_bay/(ρcQ). P_bay is 56 W (logic 16.6, pdn 20.8, pdn2 about 19), ρc = 1,135 J/m³K, and Q is the logic stream: air speed × 110 mm × 30 mm.
- **Which air each board sees.** Every board is judged at this bay air, which is the mixed outlet temperature, so it also covers the board furthest downstream.
- **Inlet.** 35 °C, against the RS02's 50 °C rated ambient (`ACTUATORS.md`).
- **D75's 55 °C** remains only as the trigger to revisit the design if measured air exceeds it.

**Models.**
- The models are unchanged: `airflow.py`, `land_thermal.py` (whose linear plate solves are exact) and `buck_thermal.py`.
- The copper loss comes from the current `power_check.py` run (`rebase-checks/power.json`), after F_LIPO removal and the 45 W Orin cap.
- The script is `inlet_rebase.py`. Results are in `inlet-rebase.json` and `rebase-checks/`.

**Air speed and bay temperature.** At 3 m/s the bay flow is 9.9 L/s, so the bay air is 40.0 °C (5.0 K rise). At 1.5 m/s the flow is 4.9 L/s and the bay air is 45.0 °C.

| Requirement | Earlier, 55 °C bay air | Now, 35 °C inlet |
|---|---|---|
| Logic, no sink: air over both faces | h 54.4 W/m²K, 10 m/s | h 25 W/m²K at 3.8 m/s (12.5 L/s, bay air 38.9 °C). The check solve puts J_EXP_B_4 at 86.5 °C, so about **4 m/s** is needed |
| Logic, no sink, at 3 m/s | fails | **fails**: J_EXP_B_4 is 7.2 K over |
| Logic, land + fin sink: air | **3 m/s** (4.1 K margin) | **1.5 m/s** passes with a 2.5 K margin (2.72 K/W sink, plate 65.8 °C) |
| Logic, land + fin sink at 3 m/s | 4.1 K margin | 20.5 K margin (J_EXP_B_1). The plate is 53.9 °C at 6.55 W |
| pdn fin air (half-brick sink, R × 1.25) | ≤ 1.24 K/W, **1.5 m/s** (1.3 L/s) | ≤ 2.21 K/W, **0.46 m/s** (0.41 L/s) at 40 °C bay air; ≤ 1.89 K/W, 0.59 m/s at 45 °C |
| pdn2 plate (MOSFET 125 °C, 42 V, 20 A before shed) | ≤ 1.59 K/W, **2.1 L/s** | ≤ 2.44 K/W, **1.24 L/s** at 40 °C bay air; ≤ 2.16 K/W, 1.44 L/s at 45 °C |
| Whole-bay flow | ≥ 4.9 L/s (45 → 55 °C) | ≥ 4.9 L/s (the logic stream at 1.5 m/s, a 10 K rise). The specified 9.9 L/s gives a 5.0 K rise |

**Is the sink still needed?** Yes. Without it the logic board needs about 4 m/s (12.5 L/s, about 1.8× the channel pressure drop of 3 m/s). Even then its ceiling is about 35 °C. At the specified 3 m/s it passes only up to a 27.8 °C inlet. With the sink, the ceiling at 3 m/s is 55.5 °C.

**Ambient ceiling.** This is the inlet at which each board's binding part reaches its rating, with the cooling as specified: logic at 3 m/s with the sink, the pdn fins at 1.5 m/s, the pdn2 plate at 2.1 L/s and 9.9 L/s through the bay.

| Board | Binding part, rating | Ceiling | Above the 35 °C inlet | Ceiling at the 1.5 m/s minimum (4.9 L/s) |
|---|---|---:|---:|---:|
| Logic | J_EXP_B_1 (GH, 85 °C); the B2 input X5R capacitors are within 0.1 K | **55.5 °C** | 20.5 K | 37.5 °C |
| pdn | Whole board 85 °C (X5R anywhere), 60 A | **51.4 °C** | 16.4 K | 46.3 °C |
| pdn2 | Hottest MOSFET, 125 °C, 42 V 20 A before shed | **50.3 °C** | 15.3 K | 45.3 °C |
| F_ORIN 10 A blade, 25 % life margin | 0.80 rerating, valid to 65 °C | Air basis (D75): bay air 40.0 °C. Clip copper: 62.8 °C, about 37 °C inlet | — | — |

The robot's electronics ceiling is **50.3 °C, set by pdn2**. That matches the RS02's 50 °C only with the specified cooling (3 m/s, 9.9 L/s). The minimum flow puts every board below 50 °C, so keep 3 m/s.

pdn2's ceiling uses the 20 A pre-shed case, as before. The shed now caps sustained current at 16.17 A (see `pdn2/CHANGES.md`), so this ceiling is conservative.

The pdn2 and pdn figures scale their own reports' temperatures, as in the 55 °C section: pdn2 from 115.46 °C at 40 °C with 17.7 W on the plate; pdn from a 38.6 K peak at 1.8 K/W with 15.6 W.

**J_LIPO at 35 °C inlet.** At 3 m/s the hot-site board under J_LIPO is 59.5 °C. The cell discharges only during backup, when the board is near bay air, so this hot-site figure does not set the cell requirement (see below).

The question is how much cooling keeps every part within its rating at 55 °C bay air (D75). The answer for the logic board is **h = 54 W/m²K on each face**. Forced air over the board cannot deliver this at any practical fan size. A conduction path for the buck heat is needed.

## Method

`airflow.py` runs `buck_thermal.evaluate` on the fitted board with the confirmed power cases, at the 91 % budget efficiency. The run takes 16.6 W, uses uniform convection on both faces and turns radiation off, so radiation is left as margin. Convection alone makes every rise independent of air temperature.

The sheet equation gives each site a rise of about a/h + b. The a/h term is the board-mean rise Q/(2Ah). The b term is the local spreading excess, which barely changes with h. Two solves, at h = 10 and h = 40, fix a and b for every footprint. Each part's rating then gives its required h. A third solve at the result checks it.

A site's temperature is the hottest 0.5 mm cell under its pads. Junction parts add ψJB × P. For the TPS56C215 that is 8.6 K/W against a 125 °C design limit (150 °C absolute). Ratings are listed in `airflow.py`. Results are in `airflow.json`.

## Logic board result

| Part | Rating | Required h (W/m²K) | Temperature at h = 54.4 |
|---|---|---:|---:|
| J_EXP_B_4, GH8 beside bank 2 (b = 16 K) | 85 °C | **54.4** | 83.5 °C |
| C_BUCK5_B2_IN1–4, X5R 1206 | 85 °C | 48.9–51.6 | 82.3–83.1 °C |
| C_BUCK5_B1_IN*, VREG5, OUT1, X5R | 85 °C | 40.8–46.3 | 79–81 °C |
| J_USBC_DATA_15W_1 | 85 °C | 39.3 | — |
| J_LIPO_UPS_BACKUP, GH2 | 85 °C | 36.2 | 76.8 °C |
| F_LIPO site | 85 °C | 33.0 | 75.0 °C |
| U_BUCK bank 2 / bank 1 junction | 125 °C | 28.1 / 23.2 | — |
| eFuses, LDO | 125 °C | ≤ 18.2 | — |

Radiation to walls at air temperature adds about 7 W/m²K, which lowers the convective need to about 47. Changing the X5R input capacitors to X7R (same footprint) and moving J_EXP_B_4 away from bank 2 would still leave 39 W/m²K, set by the USB-C receptacle.

## Air velocity, flow and fan

The calculations use L = 0.110 m along the flow and air at a 70 °C film temperature: k = 0.0293 W/mK, ν = 1.995e-5 m²/s, Pr = 0.70.

| h (W/m²K) | Laminar flat plate, Nu = 0.664 Re^0.5 Pr^1/3 | Tripped turbulent, Nu = 0.037 Re^0.8 Pr^1/3 |
|---:|---:|---:|
| 54.4 (required) | 21.8 m/s | 10.0 m/s |
| 47 (radiation credited) | 16.2 m/s | 8.3 m/s |
| 39.3 (X7R, GH moved) | 11.4 m/s | 6.7 m/s |

The board's components trip the boundary layer, so the turbulent column is the realistic one. At 10 m/s a 110 mm-wide channel carries **11 L/s for every 10 mm of free height**. With 10 mm over each face, that is 22 L/s (47 CFM) at about 100 Pa of entry, friction and blockage loss.

The strongest common 60 × 25 mm 12 V fan moves about 18 L/s with no restriction at all (Delta AFB0612EH: 38.4 CFM, 135 Pa). No 40, 50 or 60 mm fan meets the requirement through the bay. Two 60 × 38 mm fans in series would come close, but with unacceptable noise. The 2 A headers are not the limit.

A practical 60 × 25 mm fan gives 3–5 m/s across the board, so h = 21–31 W/m²K, or about 28–38 with radiation. That leaves J_EXP_B_4 at about 96–100 °C.

**Conclusion.** The logic board needs a conduction path for the two buck stages: a bottom spreader to the bay plate, as pdn2 already has. Airflow should be used only to cool that plate. With the same 16.6 W, airflow alone cannot hold the 85 °C parts.

## pdn2 and pdn at 55 °C air

| Board | Worst case in its report | Documented cooling | Needed at 55 °C air |
|---|---|---|---|
| pdn2 | 42 V, 20 A before shed: board 118.65 °C, MOSFET 115.46 °C at 40 °C inlet, plate 17.7 W | plate to inlet ≤ 1.9 K/W at 1.68 L/s (hA = 0.61 W/K on the plate) | MOSFET ≤ 125 °C needs plate to inlet ≤ 1.59 K/W, so hA ≥ 0.73 W/K at **2.1 L/s** (hA ∝ Q^0.8, mean air heating 1/(2ρcQ)) |
| pdn | 60 A: peak 38.6 K above air, of which 28 K is the heatsink (15.6 W × 1.8 K/W) | heatsink ≤ 1.8 K/W at 45 °C (hA ≥ 0.56 W/K) | Junctions pass at 1.8 K/W: 105 °C against 175 °C. Keeping the whole board ≤ 85 °C, which covers X5R parts anywhere, needs ≤ 1.24 K/W (hA ≥ 0.81 W/K). The chassis estimate of 1.78 K/W does not meet this |

One 60 × 25 mm fan supplies the 2.1 L/s that the pdn2 plate needs, against its 18 L/s free-air rating. It can serve the whole bay once the logic bucks and the pdn heatsink are tied to finned or plate surfaces sized to the hA figures above.

## Conducted cooling design (2026-12-05)

This section replaces the forced-air-only result. The two buck stages conduct heat through the bottom of the board into a small finned aluminium sink. Fan air at 3 m/s cools both the board faces and the fins.

The method is in `land_thermal.py`, with results in `land-thermal.json`. It uses the airflow.py sheet model, heat sources and ratings. Inside the land, the bottom face conducts to a plate instead of convecting to air. The model is linear, so two solves, one with the plate at air temperature and one 10 K above, give every part's temperature as a function of plate temperature. The tightest rating then sets the hottest plate allowed, and the plate's heat at that temperature gives the plate-to-air resistance the body must provide. A third solve with the estimated fin sink checks the result. Radiation is off, so it counts as margin.

### Board side: no copper change

| Item | Value |
|---|---|
| Land | 41.5 × 38.5 mm = 1,598 mm². Board (11.5, 66.0)–(53.0, 104.5), covering both buck stages, their capacitors and J_EXP_B_4. All through-hole tails are at least 1 mm outside it |
| Vertical path | FR4, 1.30 mm of dielectric at 0.35 W/mK, gives 269 W/m²K. The 198 existing vias in the land (18 µm barrels) add 1.53 W/K. Together g_vert = 1,213 W/m²K |
| Gap pad | Soft, 1.0 mm, ≥ 3 W/mK, plus 0.2 K·cm²/W for the two interfaces, so g_land = 782 W/m²K. Land to plate is 0.80 K/W |
| Solder mask | Stays on. Its 1e-4 m²K/W is 8 % of the 1.28e-3 m²K/W path. Exposing copper would bare several power pours under the pad for no useful gain |
| Added vias | None. At 3 m/s the limiting parts (J_EXP_B_1, the hubs, USB-C) are limited by board-to-air transfer away from the land, so more vias do not help them |
| Marking | `thermal_land_mark.py` adds a B.Cu footprint keep-out and a B.Fab outline of the pad |

### Requirement and sink, 55 °C air

| Air across the board | Board h (tripped flat plate) | Allowed plate to air | Fin sink estimate | Plate | Result |
|---|---:|---:|---:|---:|---|
| 2 m/s | 15.0 W/m²K | ≤ 0.71 K/W at 9.1 W | 2.44 K/W | — | **Fails**: J_EXP_B_1 3.3 K over |
| **3 m/s** | 20.7 W/m²K | **≤ 3.67 K/W** at 5.5 W (plate ≤ 75.2 °C) | **2.13 K/W** | 69.1 °C, 6.6 W | **Passes**. Tightest margins are 4.1 K (J_EXP_B_1) and 4.5 K (U_USB_HUB_1). J_EXP_B_4 is at 74.5 °C, F_LIPO at 73.9 °C and J_LIPO at 74.9 °C |

**Sink.** A 6061 plate-fin sink sits under the land:

- **Base:** 41.5 × 38.5 mm, 3 mm thick.
- **Fins:** ten fins, 1.0 × 12.5 mm on a 4 mm pitch, running along the airflow (chassis x).

The sink estimate assumes simultaneously developing laminar flow between parallel plates, Nu = 7.54 + 0.03x*/(1 + 0.016x*^(2/3)) with x* = (Dh/L)·Re·Pr, giving h = 54 W/m²K. It also uses straight-fin efficiency (0.97) and the mean heating of 1.0 L/s of air through the fins. The 1.7× margin between 2.13 and 3.67 K/W covers air bypassing the fins and contact spread.

### What the body must provide (logic)

- **Contact patch:**
  - **Location:** chassis x −41.5 to 0.0 mm, y −48.5 to −10.0 mm, on the board underside at z = 23.5 mm.
  - **Fit:** the sink face sits at z = 22.75 mm, which compresses the 1.0 mm pad by 25 %. The face is flat to 0.1 mm.
- **Clamp:**
  - **Screws:** set by a fixed stop, not a spring. Sink ears share the board screws at H_LOGIC_HS_M3_7 (board 22.2, 62.8), _4 (69.0, 76.0) and _1 (4.2, 107.8), with the ear tops 0.75 mm above the sink face. No extra fasteners are needed.
  - **Load:** the pad load is at most 70 kPa × 1,598 mm² = 112 N in total, about 37 N per screw. Board bending between the ears is about 0.04 mm.
- **Fin space:** the fins end at z = 7.25 mm. The core board parts below are 2.5 mm SMD parts at most (TOLL, SOIC, SMA), with tops at z ≈ 5.1 mm, which leaves about 2 mm of clearance.
- **Air:**
  - **Velocity:** at least 3 m/s at 55 °C, along chassis x, over both faces of the logic board and through the sink fins (about 1.0 L/s through the fins).
  - **Flow:** for 3 m/s over a 110 mm-wide stack with about 30 mm of total free height, this is about 10 L/s. One high-speed 60 × 25 mm 12 V fan (about 18 L/s free air, 135 Pa) delivers it against the roughly 10 Pa channel drop, well within a 2 A header.

### pdn: fan air over the 1.8 K/W heatsink (chosen)

The pdn needs a heatsink-to-air resistance of 1.24 K/W at 55 °C air. A half-brick sink (61 × 58 mm base, 21 mm fins at 1.0 mm thick on a 4 mm pitch, 15 fins) gives the following, using the same correlation:

| Air through the fins | Sink resistance |
|---:|---:|
| 1.0 m/s | 1.12 K/W |
| **1.5 m/s** | **0.93 K/W** |
| 2.0 m/s | 0.83 K/W |

The requirement is **at least 1.5 m/s through the fins, 1.3 L/s**, which leaves 25 % for bypass and contact.

Contact to the 5052 spine hat is rejected. The hat section is 2.5 mm × about 100 mm developed. As a fin in 3 m/s air it gives about 2.9 K/W, and conduction to both end frames gives 1.9 K/W. Together that is about 1.2 K/W before the joint resistances, so there is no margin.

The body must provide the 25 mm-deep space below the core heatsink area that `pdn/placement_notes.md` already specifies. Chassis D has 4.1 mm between the core board and the rack cross member, so the rack and hat must open locally.

### pdn2

pdn2 needs 2.1 L/s along its plate (plate to inlet ≤ 1.59 K/W), as in the table above.

### Bay total

The bay dissipates 16.6 + 20.8 + about 19 = **56 W**. Holding the local air at or below 55 °C with a 45 °C inlet needs at least **4.9 L/s** through the bay. The 10 L/s logic stream covers this.

## F_LIPO and J_LIPO (L55 revisit; F_LIPO since removed, see below)

| Part | Choice | LCSC | Class | Stock (JLC, 2026-12-05) |
|---|---|---|---|---:|
| F_LIPO | Littelfuse **1812L110/16DR** | C142746 | Extended | 4,565 |
| J_LIPO_UPS_BACKUP | JST **BM04B-GHS-TBT(LF)(SN)**, pins 1–2 VBAT, 3–4 GND | C161692 | Extended | 46,468 |

JLC lists no Basic resettable fuse.

**Why 1812L110/16 and not BSMD1812-110-33V (C883150, 32,722 in stock).** Both hold 1.1 A. Littelfuse rates trip at 1.77 × hold (1.95 A at 20 °C) and holds 0.71 A at 70 °C and 0.58 A at 85 °C ([1812L datasheet](https://sy-dep-epc-lpc.web.cern.ch/components/datasheets/epc-lpc%20(converters)/1812LSeries_Polyswitch_(Littelfuse).pdf)). BHFUSE rates trip at 2 × hold, so 2.2 A. At the 74 °C site the Littelfuse part holds 0.675 A against the BHFUSE 0.624 A, for the 0.594 A burst. At 1.95 A the VBAT-bus copper passes `power_check.py` (In3 rise and via current). At 2.2 A it fails: In3 rises 25 K against a 20 K limit, and the busiest via carries 1.29 A × 1.25 against 1.467 A. The BHFUSE part fits the same footprint as a fallback if stock requires it.

**Two GH contacts per pole.** Contact temperature is T_board + 30 K × (I/2)², where 30 K is JST's qualification rise at 1 A. The current is the PTC's no-trip limit, 1.77 × Ihold(T):

| Board temperature | No-trip limit | Per contact | Contact temperature |
|---:|---:|---:|---:|
| −20 °C | 2.54 A | 1.27 A | 28 °C |
| 20 °C | 1.95 A | 0.98 A | 49 °C |
| 40 °C | 1.68 A | 0.84 A | 61 °C |
| 55 °C | 1.42 A | 0.71 A | 70 °C |
| 74.9 °C | 1.18 A | 0.59 A | 85.4 °C |

The 74.9 °C row is the hot site at full load. The LiPo carries current only while the main pack is out (D17); then the bucks and fans are off and the board cools toward air. That row is therefore a brief start-of-swap state, and it is 0.4 K over only for a fault inside the hold-to-trip band. A single GH2 contact would reach 85 °C at any board temperature above 55 °C under 1.0–1.2 A.

**Layout** (`lipo_gh4.py`, rerunnable from `ref/pre-lipo-gh4/`):

- **J_LIPO:** GH4 at (24.45, 108.59), rotated 180°.
- **F_LIPO:** turned to 270° at (31.40, 108.74).
- **Copper:**
  - A LIPO_IN F.Cu band joins pins 1–2 to F_LIPO pad 1.
  - The ground patch joins pins 3–4 and both MP tabs, with three 0.88 mm vias to In1/In4.
  - Two VBAT-bus vias move from under the new pad 1 into the pad 2 patch.
  - The 'BAT' legend moves to B.Silkscreen under the plug.
- **Schematic:** regenerated from the updated `parts.csv`/`netlist.csv`.
- **DRC:** 0 errors, 0 unconnected, 0 parity. Warnings are 205 against 202 before; the three extra are F.Cu fill slivers.
- **Copper checks:** `power_check.py` passes the LiPo cases at 0.60 A and at the 1.95 A trip.

**Proposed L55 amendment.** "L55 (amended 2026-12-05, revisit clause: temperature). The backup cell connects through an upright JST GH4 (BM04B-GHS-TBT, C161692) with pins 1–2 VBAT and 3–4 GND, two 1 A contacts per pole. F_LIPO is Littelfuse 1812L110/16DR (C142746): 1.1 A hold, 1.95 A trip at 20 °C, 0.675 A hold at the 74 °C cooled-board site against the 0.594 A burst. The cell lead uses a GH4 plug with both contacts of each pole wired. The board cooling in layout/logic/airflow.md (3 m/s fan air and the bottom fin sink) is a condition of this rating."

## F_LIPO removed (owner, 2026-12-05)

Owner: "i think you should remove the fuse or use a basic catalog efuse." The coordinator chose removal. `remove_f_lipo.py` joins LIPO_IN to LIPO_UPS_VBAT_BUS and deletes the 1812 part, and `lipo_commodity_cell.py` sets the cell requirement. J_LIPO stays the GH4 with two contacts per pole.

The protection comes from the circuit, not from a special cell. Everything on LIPO_UPS_VBAT_BUS is listed below. The XIAO internals are taken from the Seeed XIAO ESP32S3 Sense V1.51 schematic.

| Part on the bus | What it draws from the cell | Inherent limit (maximum corner) |
|---|---|---|
| POGO_SUP_VBAT → XIAO BAT → SGM40567 charger BAT pin | Charges the cell (about 0.11 A in); no discharge load | — |
| XIAO BAT → Q1 power-path PMOS → SGM6029C 3.3 V buck VIN | All supervisor load, only while VBUS is absent (Q1 is off while 5 V is present) | High-side switch current limit, cycle by cycle: **1.58 / 1.78 / 1.98 A** (SG Micro SGM6029, I_LIMF, 25 °C). In dropout (100 % duty) the average input current equals this peak |
| C_SUP_VBAT, 22 µF 0805 X5R | None | None: a short is a hard short |
| Bus copper, the pogo pin, and Q1 and the input capacitors inside the XIAO | None | None: a short is a hard short |

**Bounds on the line.**
- **Overloads.** Any overload on 3.3 V or beyond draws at most 1.98 A. That is below the GH4 pair rating (2 × 1 A, ≤ 85 °C including self-heating) and the bus copper limit (1.99 A).
- **Copper at 1.98 A.** `power_check.py` checks the bus at 1.98 A: In3 IPC rise 19.7 K against 20 K, busiest via 1.16 A × 1.25 against 1.467 A. The ground return scales to a 0.70 A via.
- **Contacts.** The cell discharges only during backup, when the bucks are off and the board is near bay air. At 40 °C the pair carries 2.45 A.
- **Hard shorts.** The only unbounded case is a hard short on the bus, the capacitor or the XIAO input side. A commodity protection circuit cuts that out in under 1 ms: a DW01A-class detector with 8205A-class FETs, which trips at about 2.5–4 A.

**Required BOM note (J_LIPO_UPS_BACKUP):** "Any protected 1S LiPo, with no board fuse. The protection circuit must have an over-current cut-out ≤ 4 A and a short-circuit cut-out ≤ 1 ms, and the cell must deliver ≥ 0.6 A continuously. Downstream overload is bounded at 1.98 A by the XIAO SGM6029 switch limit."

**Residual risks.**
- A resistive (not hard) failure of C_SUP_VBAT or of the XIAO input could draw between 2 A and the cell's cut-out current. The PTC used to cover this case.
- The SGM6029 limit is specified only at 25 °C. Bench-check it hot.

**Checks.**
- KiCad DRC with parity: 0 errors, 0 unconnected and 0 parity, with 205 warnings.
- `power_check.py` passes.
- `logic/verify.py` passes 570 of 570 checks, with 5 open owner choices.
- `logic.kicad_pro` is byte-identical.

The earlier 1.8 A cell window is withdrawn.
