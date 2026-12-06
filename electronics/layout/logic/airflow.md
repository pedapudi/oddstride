# Logic board cooling: required convection, airflow and fan (2026-12-05)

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

## F_LIPO and J_LIPO (L55 revisit, implemented)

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
