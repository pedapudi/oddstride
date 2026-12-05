# Chassis D harness and access verification

The load path stays in the folded aluminium spine and end frames. The exposed crown keeps its original roll-centred line, the rectangular bay stays at Z112 and the lidar seat at Z121.29. The upper side door follows the crown's existing tangent section. Its cut defines the fastener datum and a 0.45 mm perimeter reveal. The hidden supports sit beyond the board slide width. The lower seal halves follow the removable pan and remain below its existing split.

## Route geometry

The front tuck leg crosses the outboard side of the roll barrel. Clock the front guide to −94° fixed and −105° on the moving side to route below the barrel. The stationary land starts at X116 after the last thigh witness around X114. The axial span is 85 mm. Five conductor tracks are spaced 4.7 mm axially with 53.5 mm radius. Both independently fused power pairs and the roll-to-hip CAN pair share the same protected corridor. The rear retains its lower-outboard crossing.

The knee stator turns with the thigh. Its power and CAN pass from the roll guide to the pitch guide on the carrier. The front pitch clip is clocked to 57.5° so at the saved 30° pitch it meets the lower radial port plane. The R51, 78 mm axial bow was sized from its limiting flex radius and the 165° recorded pitch range. The rear keeps the outboard pitch bow. The files distinguish the moving bows from the terminal tails and the static adapter keep-ins. The physical motor plug travel and retention remain to be measured.

The straight front breakout boots could not turn around the tucked thigh with the required bend radius. The slide-in connectors at the front now have nominal side-exit blocks. This turns the current path inside a rigid, insulated contact block and keeps the flexible wires inside the tuck sweep. The prototype assumes a 16 × 14 × 9 mm mating envelope and a lateral exit at Y41, compared with the 14 mm straight-boot cable outlet at Y48. The matching side-exit contact assembly still needs a part and current qualification. The aft-facing pdn2 link traverses X−17 and descends outside the electronics stack at Y−77, behind the front shin. The skin and split gaskets have routed reliefs generated from the exact centreline paths.

## Material and service

| Part | Applied material | 2× load check | Coupon or design limit |
| --- | --- | ---: | ---: |
| Crown and door, bay and lid | ASA | 10.42 MPa at 40 N handling strip | 27 MPa Z |
| Pan | ASA | 20.83 MPa at 80 N handling strip | 27 MPa Z |
| Lidar collar and head | ASA | 0.48 MPa at 6 g | 34 MPa XY |
| Board rack | PAHT-CF | 8.33 MPa at 20 N guide-root load | 28 MPa conditioned Z screening value |
| Receiver guide | PETG-CF | 9.07 MPa at 6 g with unsupported guide as conservative check | 15 MPa XY |
| Pack support fingers | 5052-H32 | 15.4 MPa at 63.6 N per pack, 23.4 MPa at the bridge root | 159 MPa minimum yield |
| Secondary rail gate | 301 half-hard | 203.5 MPa in-plane bending at 63.6 N per pack, 28.7 MPa single-shear pivot load | 758 MPa minimum gate yield |

The screw lands and reveals keep the original thickness. The middle 118 mm of the service door uses a 2.4 mm cylindrical wall. The 2.4 mm pan, bay, lid and service edge limits remain from the material review. Printed coupons still need conditioning, insert pull-out and fatigue measurements. The steel gate uses two arms of 16.5 mm under equal loads. The 1.68 mm pin figure is a strength screen pending a specified retained pin. Use a positive detent at each swing limit. The two physical pack buttons and rail tooth dimensions are absent from the drawings, so the modeled secondary catch is gauged to the provisional rail-end datum. It is below the 22 mm finger lanes. [Printed material review](harness_materials.md) · [Half-hard strip properties](https://www.atimaterials.com/Products/Documents/datasheets/stainless-specialty-steel/austenitic/ati_301_tds_en_v1.pdf#page=4) · [Sheet yield data](https://www.epocrafter.com/wp-content/uploads/2026/06/EPOC-CRAFTER-Aluminum-5052-Material-Data-Sheet.pdf#page=1)

Remove four M3 screws and the left side door. The core and logic slide independently toward +Y after disconnecting their plugs and releasing the individual board stops. The rack remains bolted down. Blade fuses on the core are reached after that board is slid beyond the logic keep-in. The lower cover still uses four captive M3 screws and exposes twelve ATO positions. Each two-piece TPU gland splits at the connector centreline. Its 0.2 mm lip interference is a model allowance. Dust sealing depends on material recovery and edge compression.

## Verification

The two front knee feeds use the nearest forward outlet on the existing breakout and share the front roll crossing with the hip feeds. The rear feeds use the nearest aft outlet. This is the shortest geometry retained from the bow studies. The front standing designs measure 370–372 mm and have geometric bounds of 356–357 mm. The aft standing designs measure 523–545 mm with geometric bounds of 502–523 mm. The rear carrier-to-pitch link remains the binding gap in the package. Moving the outlet alone cannot remove the 102 mm excess in the shortest rear lower bound.

The 78 mm pitch clip spacing passes the modeled cable-section clearance checks. An 88 mm span creates room for an R11.7 motor-entry bend on the front, but the longer moving end drives the outer pitch tracks into the inner thigh. The shorter span was retained. The front terminal CAD consequently has undersized bends of R6.39 to R7.15. Rear terminal pieces also have native standing overlaps. The terminal pieces are excluded from the dynamic pass and displayed in the harness cutaway for inspection.

| Check | Modeled clearance | Binding pair |
| --- | ---: | --- |
| 698 kit poses | 5.23 mm | Rear-left pitch CAN to inner thigh at index 476 |
| Negative full-roll tuck | 2.53 mm | Front-left hip positive roll wire to inner thigh |
| Positive full-roll tuck | 5.47 mm | pdn2 link to front-left inner shin |
| Upper board geometric withdrawal | 0.31 mm minimum across both slides | Logic board to the crown jamb. Both slides use one open door and 150 mm of +Y travel |
| Standing pack withdrawal | 2.64 mm along the 135 mm stroke, 6.65 mm minimum finger-envelope margin | Rear end frame, excluding the intended rail interface |

The first three rows have zero cable-section overlaps. The seals and the new wire chases are in the native stationary fit. The physical side-exit mates, tension relief and pack lock are procurement and measurement dependencies. The body mass is approximately 1.96 kg in native CAD with the revised materials, seals and latch parts, before wiring and electronics.

## Forty-amp comparison

The length ledger counts a 14 mm front mate allowance, native fixed paths and deforming arcs, the carrier links and the terminal approach to a radial 12 mm boot. The straight chord sum is a geometric lower bound for these anchors. The native standing terminal trials expose unresolved collisions and bend violations, so the trial lengths describe candidate wiring and cannot be treated as released lengths.

The 16 AWG resistance is 13.17 mΩ/m per conductor at 20 °C. Use both wire lengths for the loop and a coefficient of 0.00393/K for the 80 °C case. Contact, fuse and board drops are additional. The loop model uses 2.34 mm wire centre spacing in the paired tails, the actual 4.7 mm roll spacing and 3.2 mm pitch spacing. The conductor diameter is 1.291 mm. Per metre,

\[
L' = (\mu_0/\pi)\operatorname{acosh}(s/d)+0.10\ \mu{\rm H/m}.
\]

The breakout overshoot screen assumes the full 40 A perturbation couples back to the 220 µF bulk capacitor through the effective series inductance at turn-off. The ESR is 30 mΩ. The model solves the damped RLC step and reports peak voltage above the recovered rail. The connector current and actual motor freewheel path, inductance upstream of the breakout and capacitor ESL are unmeasured. The second calculation includes 0.25 µH upstream and the −20% capacitance tolerance. The 400 mm comparator retains the same split sections. The calculation is a sensitivity check for the coordinator and leaves D80 in force. [Copper resistance table](https://nvlpubs.nist.gov/nistpubs/Legacy/hb/nbshandbook100.pdf#page=30) · [Two-wire transmission-line derivation](https://ntrs.nasa.gov/api/citations/20230007845/downloads/McCloskey%20Yin%20Yang%20051623.pdf#page=45) · [Breakout capacitor specifications](https://jlcpcb.com/partdetail/jieerrui-220uF_20_100V/C54915544)

| Pair | Loop inductance | Drop at 40 A, 80 °C | Coupled release, 220 µF | Coupled release, 176 µF and 0.25 µH upstream |
| --- | ---: | ---: | ---: | ---: |
| Front nominal | 0.265 µH | 0.483 V | 1.20 V | 1.61 V |
| Rear nominal | 0.358–0.361 µH | 0.693–0.699 V | 1.23 V | 1.69 V |
| 400 mm reference | 0.281–0.282 µH | 0.521 V | 1.20 V | 1.62 V |
