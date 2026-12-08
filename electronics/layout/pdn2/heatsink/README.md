# PDN2 heatsink: which robots need one, and the stock SK 630 kit

**Status (2026-12-07, later the same day).**

- **Bare board without the Jetson:** robots without the Jetson (Tinfox, the agile biped) mount PDN2 bare. Section 0
  shows why, and section 7 gives Tinfox's mount.
- **SK 630 kit for the Jetson:** robots that carry the Jetson fit a stock Fischer Elektronik SK 630 100 AL, which
  the owner drills and taps from a 1:1 template, and the same 60 mm fan on a printed shroud (section 6).
- **Machined heatsink superseded:** sections 1–5 describe the machined one-piece 6061 heatsink. It is superseded on
  cost: JLCCNC quoted $64–72 for one (price section at the end), against about $4 for the extrusion. Its part files
  are in `tinfox/solidcraft/parts/superseded/`. Sections 1–5 stay as the record of the method and of the first
  answer.

Owner, 2026-12-07: "can you configure the PCB so that it can be mounted to a CNC heatsink and a 60mm fan can be
mounted to that assembly?" PDN2, the heatsink and the fan become one unit that goes in and out of the robot
together. This replaces the specified 60 × 50 × 2.2 mm spreader, the 1.9 K/W plate-to-air budget, the reserved
19 mm fin block and the separate printed booster-fan bracket.

All temperatures are for the board on main after merge 0b106e5 (`electronics/tools/out/pdn2/pdn2.kicad_pcb`,
sha256 `8fdf59ff…`): output cans removed, second disconnect MOSFET Q_OVP_FWD_2 fitted.

## 0. Which robots need a heatsink (bare board, 2026-12-07)

Owner, 2026-12-07: "i'm also assuming the heatsink is not needed for tinfox or agile biped but will be needed for the
heavy load robots".

**Answer.** The physics agrees. Without the Jetson, the bare board stays inside every limit at Tinfox's worst load,
with 21 K of junction margin even in still air at the 50.3 °C ceiling. The agile biped keeps 11 K at the logic
outlet's full bound in still air at the ceiling. The heavy robots exceed the limits bare in every case, so they need
the heatsink. The full 150 W case is 50 K over.

The numbers are on the loss model as corrected on 2026-12-07 (P46 in `electronics/pdn2/DECISIONS.md`: both buck
switches at their 10 V on-resistance, diode recovery at the valley current). Before that correction Tinfox read
114.0 °C and the agile biped 125.3 °C in still air at the ceiling.

**Each robot's worst 12 V load.** Every robot runs from two M18 FORGE packs in series, 30–42 V (`../../../ROBOTS.md`,
`BATTERIES.md`). The board heat is highest at 42 V, because switching loss grows with input voltage faster than
conduction loss falls, so 42 V is shown (the 30 V results are in `bare.json`, 11–12 K cooler).

- **Logic board:** 6.02 A at 11.4 V (logic `CHANGES.md` 12 V budget). This covers the Orange Pi's 5 V 3 A port, both
  15 W camera ports, ARGB, the modules and the radios on USB, all at their peaks.
- **Fans:** Tinfox's three at maker power (belly NF-F12 iPPC-3000 3.6 W, booster NF-A6x25 0.96 W, logic sink
  NF-A4x20 0.6 W). The agile biped has no body yet, so it takes the outlet bound of four 5 W fans.
- **Lidar:** one at a time (owner, 2026-12-06). The L2 at 10 W on 12V EXT is the worse of the two; the C1 runs
  from the logic board's 5 V.
- **Jetson:** heavy robots only, 45 W cap on 12V EXT (D93).

**Model.** `bare.py` → `bare.json` uses `layout/copper_weight.py`'s `mounted_pdn2` board model on the current board
(sha256 `502156e7…`; the 12-07 relax changes values only, no copper). It keeps the same copper-loss map, FET
junction terms and losses (`buck_analysis.losses` at the slow-switching corner and 115 °C winding,
`ramped_input.input_heat`, and each eFuse at its own outlet current), but it has no plate. Heat leaves through both
board faces to bay air. The face coefficients are derived, not set:

- **Natural convection:** vertical plate (chassis E holds PDN2 upright, 64.3 mm tall), Churchill–Chu form with
  air properties at the film temperature: 6–7 W/m²K.
- **Radiation:** to surroundings at bay air temperature, emissivity 0.9 for the mask and 0.1 for the bare copper
  windows. It is computed per cell: 7–9 W/m²K, about half the heat.
- **Forced flow:** laminar flat plate, combined with natural convection as (h_f³ + h_n³)^1/3. The belly fan's flow
  at PDN2 is taken as **0.5 m/s** past both faces over the 64 mm height. That is half the 1.0 m/s the air study
  (`fans_e.json`) finds in the bay above the core, because PDN2 sits at the bay's edge in a side passage the study
  did not resolve. Low confidence; 11.4 W/m²K.

| 42 V, bare board | Tinfox | Agile biped (outlet bound) | Heavy robots | 150 W rating (58.8 V) |
|---|---:|---:|---:|---:|
| 12 V load | 7.34 A, 88 W | 8.64 A, 104 W | 12.54 A, 151 W | 12.5 A, 150 W |
| Heat on the board | 4.1 W | 5.1 W | 8.7 W | 10.4 W |
| High-side junction, still air, 40 / 50.3 °C | 95.0 / **104.2** | 105.1 / **114.1** | 139.5 / 148.0 | 167.2 / 175.4 |
| High-side junction, belly flow 0.5 m/s, 40 / 50.3 °C | 87.0 / **96.6** | 96.0 / **105.5** | 127.5 / 136.6 | 154.1 / 162.9 |
| High-side junction, 25 mm fan on the buck, else still air, 40 / 50.3 °C | 90.8 / 100.2 | 100.2 / 109.5 | 132.8 / 141.6 | 159.6 / 168.1 |
| Board surface, still air / belly flow, 50.3 °C | 102.0 / 94.4 | 111.6 / 103.0 | 144.3 / 132.9 | 170.0 / 157.5 |
| Inductor winding, still air / belly flow, 50.3 °C | 97.7 / 90.3 | 106.6 / 98.1 | 138.9 / 127.5 | 155.0 / 142.7 |
| TMP1075 land, still air / belly flow, 50.3 °C | 78.2 / 71.0 | 83.5 / 75.4 | 101.9 / 91.1 | 112.0 / 100.1 |
| Verdict | passes all limits | passes all limits | fails | fails |

`bare.json` also carries each robot at 58.8 V, the D1a input envelope. Tinfox's two M18 packs never reach it (42 V
at most); there its high-side junction would read 125.4 °C in still air and 116.5 °C with the belly flow at the
ceiling.

Limits: high-side junction 125 °C target (P38) and 150 °C device maximum; board surface 130 °C; winding 115 °C.

**A 25 mm fan on the buck instead** (owner, 2026-12-07: "would a small 25mm fan for the PDN board to encourage
airflow be easier?"). The answer is no: it gains 4–7 K, which is less than the belly fan's general bay flow already
gives, and it cannot replace the heatsink on the heavy robots.

- **Fan modelled:** Orion OD2510-12MB02A, 25 × 25 × 10 mm, 12 V. Its distributor listing gives 2.2 CFM (1.04 L/s)
  free air, 0.17 inH2O (42 Pa) shut-off, 10,000 rpm, 24 dBA and 0.08 A. The maker's curve was not readable here.
- **Placement:** held at the board's x = 0 edge, blowing along +x across the controller, both buck MOSFETs and the
  shunt into the inductor's side. Across an open board it runs near free air, about 0.9 L/s, or about 2.8 m/s
  through its 320 mm² annulus.
- **Airflow assumed:** 2.0 m/s mean over a 25 mm strip and a 32 mm run, after spreading and the hub's wake.
  Laminar flat plate gives 31 W/m²K, with no credit for the jet's turbulence.
- **What the air reaches:** only the board between the parts, 661 mm². The jet does not count where a package
  covers the board. The BSC070N10NS5 sends its heat down through the drain pad into the copper. Its plastic top
  (about 0.6 mm of mould at roughly 0.7 W/mK over 30 mm², then 31 W/m²K to the air) is about 1,100 K/W in series. It
  passes about 0.05 W at a 60 K rise, against the MOSFET's 1.7–4.0 W.
- **Why the gain is small:** the board spreads the switch heat over its whole 128 cm² of faces before the air takes
  it. Cooling 6.6 cm² of one face moves the junction by only a few kelvin. The belly fan's 0.5 m/s over both whole
  faces does more (96.6 against 100.2 °C for Tinfox at the ceiling).
- **High-side junction at 50.3 °C:** Tinfox 100.2 °C (104.2 without the fan); agile biped 109.5 °C (114.1);
  heavy robot at 150 W 168.1 °C (175.4), still far over.
- **Mounting:** it needs a printed bracket clamped to the board. PDN2 has no spare holes, so the bracket would share
  H_MOUNT_4 or H_THERM_1, or grip the board edge.
- **Connector:** PDN2 has had no fan header since 12-06. The fan would run from the spare place on the logic board's
  FAN 1 (kept for a Jetson-bay fan), with its lead crossing to PDN2, or PDN2 would need a new header and circuit.
- **Noise and life:** 25 mm fans run at 10,000–14,000 rpm with a high-pitched tone (20–26 dBA rated). Makers rate
  sleeve and ball bearings at about 30,000–50,000 h L10, usually at 25–40 °C, so less at the 50 °C ceiling. Their
  small blades also clog with dust sooner than a 60 or 120 mm fan.

**TMP1075 shed.** The 92 °C trip does not act for Tinfox or the agile biped, whose land peaks at 78 and 84 °C. It
would act for the heavy robots, but it only opens 12V EXT (the Jetson and lidar outlet) and leaves the logic outlet on.
By then the junction is already over 150 °C in still air, so it is not a substitute for the heatsink.

**Confidence.** The board model is the one the PDN2 notes rate at about ±15 % on rises. The face coefficients are
about ±30 %: natural convection in a confined bay, radiation that assumes the board sees surfaces at bay air
temperature, and the 0.5 m/s guess. Tinfox's worst case keeps 21 K of a 54 K rise (39 %) in still air, and 28 K
(61 %) with the belly fan running. Still air is the case where the belly fan has failed. The agile biped keeps 11 K
of a 64 K rise (17 %) in still air, which assumes four 5 W fans with every one off; any body that runs a fan gives
it 19 K. Measure the high-side case temperature and the TMP1075 reading on the first Tinfox build at a
known load.

**What follows.** Tinfox and the agile biped mount PDN2 bare; the heatsink kit is for the robots that carry the
Jetson (section 6; Tinfox's bare mount is section 7). A heavy robot without its Jetson fitted still uses the kit, because the board is common
and its body is designed for the full load.

## 1. What the heatsink and fan achieve (machined part, superseded)

The numbers in this section are as first recorded, on the loss model before its 2026-12-07 correction.
`thermal.json` now holds the rerun on the corrected losses: at 150 W and 58.8 V the high-side junction is
100.2 / 110.5 °C at 40 / 50.3 °C on this sink, and 106.5 / 116.8 °C on the old 1.9 K/W budget.

**Answer.** A one-piece 6061 straight-fin heatsink over the whole board back (100.5 × 64.3 × 19 mm, 163 g), with
the NF-A6x25 PWM blowing along its fins through a short printed adapter, measures **1.50 K/W** from the contact
faces to the fan's inlet air. The old budget was 1.9 K/W. At the full 150 W and 58.8 V, the high-side junction
falls from 116.5 to **109.6 °C** at 40 °C bay air and from 126.8 to **119.9 °C** at the 50.3 °C ceiling. Both are
under our 125 °C target (P38), so the ceiling case now passes.

| Full load: 12.5 A at 58.8 V, slow-switching corner | Old budget, 1.9 K/W | Heatsink, 1.50 K/W |
|---|---|---|
| Heat on the board (buck, input damping, eFuses, copper) | 11.0 W | 11.0 W |
| High-side junction, 40 °C / 50.3 °C bay | 116.5 / 126.8 °C | **109.6 / 119.9 °C** |
| Low-side junction | 94.3 / 104.6 °C | 87.8 / 98.1 °C |
| Disconnect junctions, Q_OVP_FWD / Q_OVP_FWD_2 | 72.2 / 82.5 °C (one node) | 62.4 / 72.7 and 69.2 / 79.5 °C |
| Board surface, hottest point | 110.2 / 120.5 °C | 103.3 / 113.6 °C |
| Inductor winding | 98.4 / 108.7 °C | 92.0 / 102.3 °C |
| Contact face (plate) | 58.0 / 68.3 °C | 53.9 / 64.2 °C |
| TMP1075 land | 75.2 / 85.5 °C | 69.6 / 79.9 °C |

Limits: junction 125 °C target (P38), 150 °C device maximum; board surface 130 °C (Tg 155 less 25); winding
115 °C (125 °C less our 10 K margin).

| Tinfox's normal load, 42 V | 50 W (4.2 A) | 100 W (8.3 A) |
|---|---|---|
| Heat on the board | 2.6 W | 5.2 W |
| High-side junction, 37 °C local air / 40 °C bay | 55.8 / 58.8 °C | 69.9 / 72.9 °C |
| Board surface, 37 / 40 °C | 54.0 / 57.0 °C | 66.9 / 69.9 °C |
| Inductor winding, 37 / 40 °C | 53.0 / 56.0 °C | 64.0 / 67.0 °C |

37 °C is the local air the air-path study found at PDN2 (`tinfox/solidcraft/design-notes/chassis-ideas/small-body/fans_e.json`);
40 °C is the D92 design bay air. (Before the merge, on the board with the cans and one disconnect MOSFET, the same
sink gave 111.4 / 121.7 °C against the recorded 118.1 / 128.4 °C at 1.9 K/W.)

**Where the heat goes.** Even a perfect sink (contact face held at the air temperature) leaves the high-side
junction at 96.4 °C at 40 °C air: 56 K of the 70 K rise at full load is inside the board, from the MOSFET through
its solder, the via field, the FR-4 and the gap pad. The heatsink takes the remaining 14 K. A stronger fan would
cut into that 14 K only, so the quiet NF-A6x25 stays (a 60 × 25 mm fan with twice the flow would roughly halve the
air's share and save about 6 K, at much higher speed and noise). If more margin is ever wanted at full load, it is
in the board's heat path (more vias under the high-side MOSFET, a larger window), not in the sink.

**Why a laptop adapter needs no fan.** A 150 W adapter at about 93 % efficiency also dissipates about 11 W. It
gets away without a fan because its case is about 400 cm² of surface in open room air at about 25 °C, and it lets
the case reach 60–75 °C. Natural convection and radiation from a case give about 10 W/m²K, so 11 W at a 30 K rise
needs about 370 cm²: the brick is that size for that reason. PDN2 is a 64 cm² board in a closed bay at 40–50 °C.
At the 50.3 °C ceiling the board's own 56 K internal rise leaves about 19 K for the sink at full load
(125 − 56 − 50.3), which needs about 2 K/W from a 19 mm envelope beside a flank. The fins here run horizontally,
where still air cannot rise through them, so without forced air they shed only a fraction of that. At Tinfox's
normal 3–5 W the junctions sit at 56–73 °C, so the fan can run slowly; it should not stop while the buck carries
load (fan-off was not modelled).

### Method

`sink.py` sizes the heatsink and gives its resistance; `thermal.py` puts that resistance into the board model.

- **Envelope.** Board back to fin tips: 19.0 mm (chassis E: fin tips at y −66, 1.6 mm inside the belly flank,
  which closes the channels). The gap pad is 0.914 mm compressed (TGP 10000ULM at 10 %). The contact faces stand
  0.586 mm proud of the general face, which sits 1.5 mm behind the board back. Base and fins share the remaining
  17.5 mm.
- **Fan.** NF-A6x25 PWM at 3000 rpm, the maker's five-point curve (Noctua specification sheet, 2015, section 3.2:
  20.1 m³/h free air, 1.96 mmH2O shut-off), as in the earlier cooling study. The sheet's headline free-air figures
  are higher than its own curve; the curve is the conservative reading.
- **Duct.** The fan blows into a 7.5 mm plenum between its face and the fin inlet (the heatsink's rear end is at
  x −54.5; the rear breakout stands behind the fan). The fan face is 60 mm wide; the fins occupy only its
  outboard 13.5 mm, so most of the air turns sideways in the plenum. Loss: K = 1.5 on the velocity in the
  7.5 × 60 mm lateral passage, charged on the whole flow (Idelchik order of magnitude, ±50 %). Fin tips to the
  flank leave a 1.6 mm bypass, modelled as a parallel-plate gap.
- **Channels.** Laminar developing flow: Muzychka–Yovanovich apparent friction with the Shah–London
  rectangular-duct limit, sudden contraction and expansion at the array ends, and the developing Nusselt number
  (Hausen form, both walls heated) used in the earlier cooling study. Straight-fin efficiency (0.98 here).
- **Base.** A 2-D finite-difference model of the base, 1 mm cells: in-plane conduction through the base,
  heat entering at the four contact windows, leaving through fins and channel floors to air that warms channel by
  channel along the flow; the solid rails carry heat but are given no convection. Plus 1-D conduction through the
  raised face and base under the contacts. R_sink is the heat-weighted mean contact-face temperature over the
  fan's inlet air, per watt, which is what the plate model's single plate node needs. It is evaluated with the
  window heat split from a first board solve (49 / 25 / 17 / 9 % for the switch, input, inductor and disconnect
  windows): 1.51 K/W with uniform flux, 1.50 K/W with that split.
- **Fin sizing, derived then checked.**
  - Gap: Bejan's optimum spacing for a fan-driven array, s = 2.7 L Be^−1/4 with Be = Δp L²/(μα), at the pressure
    the fan delivers to the array (about 9 Pa): 2.3 mm. One straight end mill must cut each slot to the fin depth
    within JLCCNC's depth ≤ 5 × tool diameter, so a 13.5 mm deep slot needs at least a 2.7 mm cutter. A Ø3 mm
    cutter (L/D 4.5) sets the gap.
  - Fin thickness 1.5 mm: height to thickness 9, inside the 10 : 1 that keeps thin 6061 walls from chattering;
    JLCCNC's minimum wall is 0.8 mm (0.5 mm absolute). Efficiency follows (0.98); it did not set the thickness.
  - Base 4.0 mm. The scan of base thickness from 2 to 9 mm (`sink.json`, `base_scan`) is flat within about 4 %
    from 3 to 6 mm, because the air's own heat capacity is the largest term (0.74 K/W of outlet rise per watt).
    Its minimum (5 mm base, Ø2.5 cutter at L/D 5.0) sits on JLCCNC's limit, so the Ø3 cutter design is taken.
  - Rails. The full-width array (14 fins over 64 mm) gives 1.31 K/W. The built part keeps a 6 mm top rail (the
    two deck screws and an adapter screw) and a 5 mm bottom rail (an adapter screw), with 10 interior fins and
    11 slots of 3.48 mm between them: 1.50 K/W. The rails cost about 1.8 K at the junction; they are where the
    unit's screws go.
  - Operating point, as built: the fan delivers 1.28 L/s; 1.20 L/s passes the fins at 2.3 m/s, 0.08 L/s bypasses
    over the tips; array pressure drop 9.0 Pa; h = 41 W/m²K.
- **Board model.** `layout/copper_weight.py`'s `mounted_pdn2` method on the current board: post.py's copper loss
  at the D3 margin current, scaled to each case by current squared; buck losses from `pdn2/buck_analysis.losses`
  (slow-switching corner, 115 °C winding) and `ramped_input.input_heat`; the same FET junction terms. Two changes:
  the gap pad sits on the heatsink's own raised face (the P38 spreader and its 0.1 mm bondline to a floor plate
  go), and the plate resistance is R_sink. The two disconnect MOSFETs each carry half the current, so each
  dissipates a quarter of one device's loss, on its own footprint. Q_OVP_FWD_2 has no backside window; the same
  run with a window under it gives 0.3 K less at the high-side junction (`board-changes.md`). Normal-load cases
  split the outlet current between logic and 12V EXT in the rating's proportion. On the earlier board the run
  reproduced the recorded 1.9 K/W result (118.1 / 128.4 °C, `copper/1-05-vias-mounted.json`).

### Assumptions and confidence

- The board model is the one the PDN2 notes give as about ±15 % on rises. It carries the junction answer.
- R_sink: moderate confidence, about ±25 %. The largest uncertainty is the plenum loss (K = 1.5 ± 50 % moves
  R_sink by about ±0.1 K/W, ±1 K at the junction) and the fan curve at the operating point. A fan 20 % weaker in
  flow raises R_sink from 1.50 to 1.52 K/W (+0.1 K at the junction), because the array's pressure drop falls with it.
- The local air entering the fan is taken as the bay air of each case. The air study found 36.7 °C at PDN2 at a
  35 °C outside inlet; 40 °C and 50.3 °C are the D92 design and ceiling cases.
- Not modelled: radiation, conduction through the 1.5 mm air gap between the board and the general face (both
  would help), the fan's 1 W, the parts-side airflow (the component face keeps the model's 10 W/m²K).
- **Measure on the first build:** the fan's speed and the plenum pressure (or the fin-channel flow); the
  contact-face temperature beside the high-side MOSFET window with a thermocouple; the high-side case temperature
  and the TMP1075 reading at 58.8 V and 12.5 A; the winding temperature. The plate-to-air resistance is then
  known directly and the junction estimate can be corrected.

## 2. The assembly (machined part, superseded)

- **Fan along the fins.** The fan stays where the air study put it (centre x −74.5, y −36.5, z 19, axis +x), drawing
  from the rear rise under the deck and blowing forward into a printed plenum. The plenum feeds the fin slots at
  the heatsink's rear end and closes the space in front of the board's parts side below the fin root, so the air
  goes through the fins. The fin air leaves at the heatsink's front end (x 46) and exits through the right flank's
  louvres, which now start just ahead of it (x 49). Over the fins the flank is plain: it closes the channels 1.6 mm
  beyond the fin tips, so no machined cover or closed channel is needed.
- **PCB to heatsink.** Four M3 × 6 and four M2 × 6 ISO 4762 screws through the board's existing holes into taps in
  the heatsink (H_MOUNT_1..4 and H_THERM_1..4); nylon M2 washers under the M2 heads. Lands at the board-back plane
  set the pad compression. Four TGP 10000ULM pieces on the four raised contact faces. Details and reasons:
  `board-changes.md`.
- **Insulation.** The heatsink floats electrically. The gap pad covers the live windows (BUCK_SW, VBAT_AUX,
  BUCK_RAW, +12V_SUP); lands touch only laminate inside copper keep-outs; screw heads sit on keep-out laminate
  (M3) or nylon washers (M2).
- **Fan to heatsink.** The printed fan adapter (PETG or ASA, 9.7 g) screws to the heatsink's rear end with two
  M3 × 10 ISO 4762 into the rails; the fan screws to the adapter's four bosses with standard self-tapping fan
  screws. Printed, not machined: the fan's inboard holes sit 30 mm inboard of the heatsink, over the board's parts
  side, so a machined seat would need arms off the heatsink, and the plenum walls are a shape no straight cutter
  makes in one piece with the fins.
- **In the chassis.** The unit hangs from an ear of the laser-cut deck sheet over the heatsink's top rail: two
  M3 × 8 ISO 4762 down through the ear into the rail (chassis x −52 and −30, y −58), reached from above with the
  lid off. The heatsink's top face bears on the ear. The screws are 22 mm apart; the unit's centre of mass sits
  about 45 mm ahead of the front screw, and the bottom edge is free (1 mm above the core). The front end is
  therefore a cantilever from the ear; check it for rattle on the first build, and if it moves, add a printed
  stop under the heatsink's front corner from the floor.
- **Service (D40).** Lid off; unplug PDN2's five plugs and the fan lead at the logic board's FAN 2; remove the two
  ear screws; belly off (four screws, it drops); slide the unit straight out sideways (−y). The fastcheck path
  for that slide is clear (0.05 mm to the deck underside, which it slides along). Refit in reverse.

## 3. The parts (machined part, superseded; files now in `parts/superseded/`)

- `tinfox/solidcraft/parts/pdn2_heatsink.json` → `build/pdn2_heatsink.sc`, STEP for the JLCCNC quote
  `tinfox/solidcraft/build/step/pdn2_heatsink.step`. 6061-T6 from 105 × 68 × 22 plate, 163 g. Generated by
  `tinfox/solidcraft/scratch/pdn2_heatsink/gen.py` from named parameters (`hs_d`, `hs_base`, `hs_fin_t`,
  `hs_fins`, `hs_rail_t`, `hs_rail_b`, `hs_pad`, `hs_rec`, `hs_tht`, …) and from `board_features.json`;
  changing `hs_fins`, `hs_d` and `hs_base` rebuilds cleanly and restores.
  - Setup A, board side (−Z): raised contact faces and lands left at their planes, general face at 1.5 mm,
    through-hole tail pockets 3.5 deep (Ø4 end mill), 4 M3 and 4 M2 taps 5 deep.
  - Setup B, fin side (+Z): 11 through slots 3.48 × 13.5 deep along X with a Ø3 mm flat end mill, 15 mm reach
    (L/D 4.5), roughing then a side pass per wall.
  - Setup C, top face: 2 M3 taps (deck ear). Setup D, rear end: 2 M3 taps (fan adapter).
  - No undercuts or closed channels: every face is reached along one of the four setup axes.
- `tinfox/solidcraft/parts/pdn2_fan_adapter.json`, printed on its front face; STEP
  `tinfox/solidcraft/build/step/pdn2_fan_adapter.step`.

## 4. Fit in chassis E (machined part, superseded by section 7)

Changes: `frames/E.json` places both parts (the board frame mapped by x = 46 − X, y = −47 − Z, z = 48.875 − Y);
the deck gains the ear and two holes in place of the booster taps; the PDN2 envelope keeps only the board and
parts; the right flank louvres start at x 49; the booster bracket goes to `parts/superseded/`. Checks on
`build/asm_lite_E_e` (fastcheck, chord 0.05):

- Static: no new overlaps (31 before and after, all pre-existing); heatsink to deck 0.05 (bearing), to the
  power-button GH2 cable 0.68, to the core and logic board 1.0; adapter to the belly flank 0.6.
- Belly drop: unchanged (same pairs and clearances as before).
- Unit slide-out −y 80 mm with the belly off: clear.
- Ear screws: a straight Ø3 tool from each hole upward is free with the lid off (free radius 4.3 and 10 mm).
- Lid lift and the link plug: unchanged. The link plug's conflict with the lid (about 1 mm) is on the parts side
  and is not affected; the new assembly neither helps nor worsens it.
- Renders: `tinfox/solidcraft/scratch/pdn2_heatsink/renders/`.

## 5. Board changes (machined part)

None to holes or copper; rule areas, an assembly note and retired notes: `board-changes.md`.

Files: `sink.py` → `sink.json` (fin sizing and scans); `thermal.py` → `thermal.json` (board cases) and
`post.json` (copper solve); `board_features.py` → `board_features.json` (holes, windows, tails).

## 6. The stock SK 630 heatsink kit (robots that carry the Jetson)

Owner's choice on cost: a stock Fischer Elektronik **SK 630 100 AL** (DigiKey 5496-SK630100AL-ND, DigiKey
Marketplace, shipped by Fischer in about 10 days, $4.00 each in fives) drilled and tapped by the owner from a 1:1
template, in place of the machined part ($64–72 at JLCCNC). The same NF-A6x25 PWM blows along its fins through a
printed shroud.

**Geometry: source and assumptions.** The 59.69 × 15 mm profile, 3.9 mm base and 100 mm length are from the
distributor's listing as given in the brief. Fischer's own card, TME, DigiKey and TraceParts could not be read
(403 errors, empty pages or time-outs). **Fin count and fin thickness are not published anywhere we could reach.**
They are inferred from the maker's 5.6 K/W still-air rating: `sk630.py natural_check()` gives 5.7–5.8 K/W for 7–9
fins and 8.5 K/W for 13 fins of 1.2 mm, so the model carries **8 fins of 1.8 mm** (gap 6.47, pitch 8.27). That is
also the lower-area, conservative case under forced air. Treat it as about ±1 fin. Measure the first part and
rerun `sk630.py`.

**Thermal result** (`sk630.py` → `sk630.json`; same method as `sink.py` and the same board model as `bare.py`;
board sha256 `502156e7…`; 150 W; pad 0.8 mm compressed on the flat base). Losses are the corrected model of
2026-12-07 ([pdn2 CHANGES](../../../pdn2/CHANGES.md#buck-loss-model-and-the-output-short-2026-12-07-p46)): both buck
switches at their 10 V on-resistance, diode recovery at the valley current. The values before that correction are
in brackets.

| 150 W at 58.8 V | Sink R (K/W) | HS junction, 40 / 50.3 °C | Board peak at 50.3 °C | Winding at 50.3 °C | TMP1075 at 50.3 °C |
|---|---:|---|---:|---:|---:|
| SK 630, 8 fins × 1.8 (carried) | 2.05 | 104.7 / **115.0** (114.4 / 124.7) | 109.5 | 102.2 | 81.9 |
| SK 630, 13 fins × 1.2 (optimistic bound) | 1.37 | 99.5 / 109.8 (108.6 / 118.9) | 104.4 | 97.1 | 77.7 |
| Machined part, same code and losses | 1.49 | 101.1 / 111.4 (110.5 / 120.8) | 106.0 | 98.6 | 78.9 |

At 42 V and 150 W the carried SK 630 gives 87.5 / 97.8 °C (96.2 / 106.5 before), the board 94.1 °C, the winding
92.7 °C and the TMP1075 76.0 °C at the ceiling. The board heat at 58.8 V is 10.4 W (11.6 W before).

- At 8 fins the fan moves 1.69 L/s at 3.4 m/s between the fins (h 32 W/m²K, fin efficiency 0.99, 9 Pa). With a
  fan 20 % weak, R is 2.09 K/W.
- `buck_analysis` splits the disconnect heat between Q_OVP_FWD and Q_OVP_FWD_2 by measured share; the old
  `thermal.py` divided it by 4. Section 1 keeps the machined part's numbers as first recorded.
- **Verdict.** On the carried geometry the SK 630 meets the 125 °C target at 150 W in the 50.3 °C ceiling with
  10 K to spare (0.3 K before the loss correction). Every other limit has margin: the 150 °C maximum, the 130 °C
  surface, the 115 °C winding and the 92 °C shed. A 9-fin or finer profile gives more margin. If the measured
  profile turns out to have fewer or thicker fins than assumed, rerun `sk630.py` with them. The junction moves
  about 7.6 K per K/W of sink resistance (the 8- and 13-fin rows), so a sink up to about 3.3 K/W would still hold
  125 °C.

**Alignment.** The extrusion's 59.69 mm width runs across the board's 64 mm height. Its 100 mm length runs along
the board. It overhangs the board's lower edge by 0.5 mm, so it spans board y 4.81–64.5. That covers all four
pad windows: window 4 reaches y 63.6, leaving 0.9 mm of base below it. The fan sits at the board's x = 0 end, so
the coolest air meets the buck windows first (x 10–39).

**Holes in the base (board side), from the template** (`sk630-holes.json`; board coordinates, mm):

| Hole | x | y | Drill | Thread | Fastener (ISO 4762) |
|---|---:|---:|---|---|---|
| H_MOUNT_1..4 | 4.0 / 76.3 / 48.9 / 4.0 | 60.0 / 21.4 / 9.6 / 37.8 | Ø2.5, 3.9 deep | M3 × 0.5 | M3 × 6 (3.6 mm engagement), or the chassis standoffs below |
| H_THERM_1..4 | 11.0 / 21.0 / 70.3 / 58.0 | 31.0 / 60.55 / 60.6 / 32.2 | Ø1.6, 3.9 deep | M2 × 0.4 | M2 × 6, nylon washer under the head and a nylon stop (2.8 mm engagement) |
| Shroud, base end face at x = 0 | — | sink-local 15 and 44.69, base mid-thickness | Ø1.6, 6 deep | M2 × 0.4 | M2 × 6 |
| Lead clearance | 7 at Ø12 (C_RAW_1/2/3, C_BUCK_IN, both XT30 contact pairs, J_LINK_PWR), 4 at Ø6 (XT30 pegs), 1 at Ø8 (J_LINK_PWR loop) | | step drill, through | — | — |

- Each lead clearance hole's edge is at least 1.5 mm from every pad. The thinnest webs are 0.97 mm (J_LINK_PWR)
  and 1.1 mm (C_RAW_1/2). Drill the small holes first and the Ø12 holes last.
- **Fin roots.** The tapped holes go 3.9 deep, the full base. Under a fin gap they break through into the gap; under
  a fin root they stay blind. On the assumed fins, H_MOUNT_1, _3, H_THERM_2 and _3 break through. H_MOUNT_2, _4
  and H_THERM_1 meet a fin root, and H_THERM_4 is marginal. The blind ones need a bottoming tap after the plug tap.
- **Edge distances.** H_MOUNT_1 and _4 sit 2.75 mm from the base's end face, which leaves a 1.5 mm wall beside an
  M3 tap drill. That is enough for a clamp screw. The two M2 shroud taps leave a 0.95 mm wall to each face of the
  3.9 mm base. They carry only the printed shroud.

**Stack and pad.**
- Pad: TGP 10000ULM, 1.016 mm, cut in three pieces from the template. A covers windows 1 and 3 (28.5 × 17.0), B
  covers window 2 (13.5 × 8.0) and C covers window 4 (8.3 × 8.0).
- Compression: the pad is held at 0.8 mm (21 %) by 0.8 mm stop washers, which replace the machined part's lands.
  ISO 7093 M3 steel washers (3.2 × 9 × 0.8) sit at H_MOUNT, inside the 9.2 mm keep-outs. Essentra 16M02050080
  nylon M2 washers (2.15 × 5 × 0.8) sit at H_THERM.
- Insulation: the sink floats electrically, as the machined one did.

**Shroud and fan.** One printed part (PETG or ASA, 28 g):
- a lid over the fin tips with 0.3 mm print clearance, and two side walls;
- an 8 mm plenum from the fan's 60 × 60 face into the fin inlet;
- four fan bosses for the fan's own screws;
- two M2 × 6 into the base's end face.

The fan lead goes to the logic board's FAN 2, as before; PDN2 has no fan header.

**Chassis attachment.** PDN2 always mounts by its four H_MOUNT holes on M3 hex standoffs: this is the interface
common to all robots. On the heavy unit, M3 male-female standoffs replace the four M3 × 6. Their 6 mm male threads
pass the board and stop washer into the base taps, and the chassis bracket screws into their female ends from the
component side. They must be at least 25 mm long to clear the 20.5 mm parts; the robot's chassis sets the exact
length.

**Deliverables.**
- Template: `sk630-template.pdf` and `.svg`, produced by `template.py`. It prints 1:1 on A4 and Letter and carries
  a 50 mm scale bar. It shows the board and sink outlines, every hole with its drill and tap, the edge names, the
  pad windows and the cutting view for the three pad pieces. Check the scale bar before drilling.
- CAD: `tinfox/solidcraft/scratch/pdn2_sk630/gen.py` writes three parts:
  - `parts/pdn2_heatsink_sk630.json` (96 g, parameters `sk_*`);
  - `parts/pdn2_sk630_shroud.json` (parameters `sh_*`);
  - `parts/pdn2_unit_board.json` (the board, its part envelope and the fan, placed in the board frame).
- Renders: `tinfox/solidcraft/scratch/pdn2_sk630/renders/`.

**Tools the owner needs (owns no taps).**
- Taps: M3 × 0.5 and M2 × 0.4, a plug and a bottoming tap of each, and a tap wrench.
- Drills: Ø2.5 and Ø1.6 HSS.
- A 4–20 mm step drill for the Ø6, Ø8 and Ø12 holes.
- A drill press with a depth stop for the 3.9 mm holes, and a centre punch.

The bill of materials is in `electronics/pdn2/HAND-FIT.md`, "Heatsink kit".

## 7. Tinfox (chassis E): bare PDN2 on standoffs and a printed carrier

Section 0 shows that Tinfox needs neither a heatsink nor a PDN2 fan. The mount only has to hold the board where the
heatsink unit was, keep the deck-ear hanging point and the slide-out service path, and leave the board's back face
in air.

**Design** (`tinfox/solidcraft/scratch/pdn2_bare_e/gen.py` → `parts/pdn2_carrier_e.json`):
- **Standoffs.** Four M3 female-female hex standoffs, 6 mm long, at H_MOUNT_1..4 on the board's back. They clear
  the through-hole tails, which stop 2.5 mm behind the board. M3 × 6 ISO 4762 go through the board into them.
- **Carrier.** One printed carrier (PETG or ASA, 28 g) stands where the heatsink stood, inside its old 19 mm
  envelope (6 to 18 mm behind the board).
  - It has a top rail under the deck ear, bearing on it as the heatsink did, with two M3 heat-set inserts for the
    two existing M3 × 8 deck-ear screws.
  - A tab carries H_MOUNT_2, and a front stile carries H_MOUNT_1 and _4.
  - M3 × 8 ISO 4762 go from outboard through counterbores into the standoffs.
  - It prints on its board-side face with no overhangs or roofed pockets.
- **Air path.** The rest of the back face stays open: about 19 mm of air to the flank, with 6 mm under the top rail
  as the chimney's exit. The bare-board model treats the back face as a free plate. The carrier shades the back
  face's x 0–8.5 band and its top 14 mm, away from the buck windows. The effect is small, but it is not modelled.

**Options compared** (pieces and fastening operations; the two deck-ear screws are common to all three and not
counted):

| Option | Made pieces | Bought pieces | Operations | Cost |
|---|---|---|---|---|
| **Bare board, standoffs and printed carrier (recommended)** | 1 print | 4 standoffs, 4 M3 × 6, 4 M3 × 8, 2 inserts = 14 | 8 screws, 2 inserts | about $2 |
| SK 630 fitted anyway as the mount | 1 drilled sink (8 taps, 12 clearance holes) and 1 printed hanger | 3 pad pieces, 4 M3 stops, 8 nylon washers, 8 screws, plus the hanger's inserts and screws: about 27 | about 14, plus drilling and tapping | about $4, plus the pad and the tools |
| Machined heatsink unit (superseded) | 1 machined part and 1 adapter | fan, 4 pad pieces, 16 screws and washers | about 14 | $64–72 |

The SK 630 has no rail to hang from: its edges are a 1.8 mm fin and the base. Fitted to Tinfox, it would still
need a printed hanger. It would add the pad, the taps and the drilling for no thermal need. **Recommendation: the
bare board on standoffs and the carrier.** The SK 630 stays for the robots that carry the Jetson.

**Booster fan (FAN 2's PDN2 fan): not needed.** At Tinfox's worst load the high-side junction is:
- 104.2 °C in still air at the 50.3 °C ceiling (114.0 before the 2026-12-07 loss correction);
- 96.6 °C with the belly fan's bay flow;
- 93.9 °C with a 60 mm fan along both faces.

The target is 125 °C, so the fan buys about 3 K that Tinfox does not need. Removing it saves:
- the NF-A6x25 and its lead;
- the tub pocket;
- 0.96 W on FAN 2, which keeps the logic sink fan.

The fan is still in chassis E's fan list (`design-notes/chassis-ideas/small-body/fans_e.py`), with its tub pocket
and the "right PDN2 window" outlet that its fin channel fed. Removing it changes the bay airflow model, so that is
left as a follow-up for the chassis E air study.

**Fit and checks** (private build `build/asm_lite_E_pdnb`, fastcheck at chord 0.05, assembly sha256 `cffba62e…`):
- `frames/E.json` now places `pdn2_carrier_e` with the old heatsink's matrix, and the fan adapter entry is gone.
- **Static.** Still 31 overlaps, the same pre-existing set. The carrier is 0.05 mm from the deck, where it bears.
  It is 0.68 mm from the power-button GH2 cable and 1.0 mm from the core and the logic board. The PDN2 parts face is
  unchanged.
- **Service path.** The unit (board, standoffs and carrier) slides straight out along −y, 80 mm, with the belly off.
  The path is clear (0.05 mm along the deck underside).
- **Ear screws.** A straight Ø3 tool from each hole upward is free with the lid off.
- **Other screws.** The carrier screws and the board screws are fitted on the bench. Service is the old unit's
  sequence without the fan lead: lid off, five plugs, two ear screws, belly off, slide out.
- **Renders.** `tinfox/solidcraft/scratch/pdn2_bare_e/renders/` (open and closed side, close-ups from outboard and
  inboard).

## JLCCNC price (read 2026-12-07; history: the machined part is superseded)

`tinfox/solidcraft/build/step/pdn2_heatsink.step` (the build folder is git-ignored; regenerate it from
`tinfox/solidcraft/scratch/pdn2_heatsink/gen.py`) uploaded to jlccnc.com's instant quote, owner's account. No
order was placed and nothing was saved to the cart. JLCCNC read the part as 100.5 × 64.33 × 19 mm, 60 208 mm³.
Defaults kept: 6061, bead blast and natural matte anodize, ISO 2768 medium. The anodize also insulates the
surface, which helps the floating-heatsink insulation scheme but is not relied on.

| Quantity | Economic, 11 days | Standard, 6 days | Expedited, 3 days |
|---|---:|---:|---:|
| 1 | 64.57 | 72.27 | 97.91 |
| 2 | 108.72 | 123.02 | 170.70 |

One piece at Standard is material 6.32, engineering 12.08, machining 51.28 and finish 2.59 US dollars; shipping
about 25. "The final price is subject to review" (2–4 hours, by hand). Machining is 70 % of the price, mostly
the fin slots.
