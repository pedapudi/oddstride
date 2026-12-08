# PDN2 on a machined heatsink with its own 60 mm fan

Owner, 2026-12-07: "can you configure the PCB so that it can be mounted to a CNC heatsink and a 60mm fan can be
mounted to that assembly?" PDN2, the heatsink and the fan become one unit that goes in and out of the robot
together. This replaces the specified 60 × 50 × 2.2 mm spreader, the 1.9 K/W plate-to-air budget, the reserved
19 mm fin block and the separate printed booster-fan bracket.

All temperatures are for the board on main after merge 0b106e5 (`electronics/tools/out/pdn2/pdn2.kicad_pcb`,
sha256 `8fdf59ff…`): output cans removed, second disconnect MOSFET Q_OVP_FWD_2 fitted.

## 1. What the heatsink and fan achieve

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

## 2. The assembly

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

## 3. The parts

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

## 4. Fit in chassis E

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

## 5. Board changes

None to holes or copper; rule areas, an assembly note and retired notes: `board-changes.md`.

Files: `sink.py` → `sink.json` (fin sizing and scans); `thermal.py` → `thermal.json` (board cases) and
`post.json` (copper solve); `board_features.py` → `board_features.json` (holes, windows, tails).

## JLCCNC price (read 2026-12-07)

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
