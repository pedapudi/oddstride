# Logic board layout

## Copper weight: 1 oz outer, 0.5 oz inner · 2026-12-07

D6 moves this board from 2/1 oz to 1/0.5 oz to cut the order cost (owner: "continue driving PCB prices down"); the layer thicknesses in the power-plane plan below are updated. `layout/copper_weight.py run logic TAG` rebuilds the load spec from `logic/power_check.py`'s loads with D3 margins, solves the copper with `tools/post.py` and runs the L69 land and fin-sink model (3.67 K/W, 40 °C bay air). `logic/power_check.py` now reads copper thickness and layer depth from the board file. Results are in [copper/](copper/): `2-1-*`, `1-05-*` (same copper) and `1-05-vias-*` (adopted).

Four 0.3/0.6 mm through vias were added: +12V_LOGIC at (25.00, 25.30) and (21.02, 56.96), +5V_USBC_BANK2 at (17.20, 50.35) and LOGIC_GND at (18.00, 87.90), each beside a via over the 1 A screen. The two vias still over it carry 1.05–1.06 A and rise 0.07 K above the board.

| Logic board, 40 °C bay air | 2/1 oz | 1/0.5 oz | 1/0.5 oz + 4 vias |
|---|---|---|---|
| Copper loss | 0.53 W | 1.03 W | 1.03 W |
| Inlet to bank 1 (post.py) | 28.1 mV | 55.0 mV | 55.0 mV |
| 12 V in, all loads (power_check) | 22.1 mV | 43.4 mV | 43.4 mV |
| Hottest 85 °C site (C_BUCK5_B2_IN2) | 78.5 °C | 83.5 °C | 83.5 °C |
| RT6243B junction, bank 1 | 110.6 °C | 120.3 °C | 120.3 °C |
| Board peak | 83.7 °C | 93.5 °C | 93.5 °C |
| Busiest via over 1 A | 1.67 A | 1.67 A | 1.06 A |

The hottest 85 °C site has 1.5 K left, inside the model's ±15 % on a 43 K rise; the copper adds about 3 K of it, the bucks the rest. Measure the bank 2 input capacitors at full load. The RT6243B junction stays under the 125 °C design limit, 30 K under its 150 °C maximum.

Limits relaxed (L78): the +12V_LOGIC drop limit is 114 mV (1 % of the 11.4 V low line used for the bank input currents), the 5 V rails keep 50 mV; the IPC-2221 width screen for copper away from pins is reported, not failed, because it treats a strip 0.18 mm over a plane as an isolated trace (21–54 °C where the solver gives 1–7 K). `power_check.py`: 35 of 35 cases pass.

## Passes A and B: XT30 plugs, one via size, detours · 2026-12-06

Run `layout/logic/pass_a.sh` from `electronics/` (it works in `tools/out/logic/passA-work/`), check, then
`layout/logic/adopt_pass_a.py`. Sources first: `layout/logic/xt30_sources.py` (renames and part rows), then
`layout/pdn2/xt30_rename.py` for pdn2. Each script's docstring carries its reasons.

- D103: J_UMBILICAL_LOGIC is an XT30PW-M (mating face 0.5 mm past the north edge, contacts at (8.6, 12.55)) and
  J_ORIN_12V an XT30PW-F (face 0.45 mm inside, contacts at (33.4, 14.5)). The logic copies of both footprints have
  body-outline courtyards; the 8 mm body-to-body hand space is checked by verify.py. Displaced parts went to the
  nearest free place (`free_spot.py`): TP_TAP_GND_1, R_ORIN_REARM_PD, Q_ORIN_REARM, R_ORIN_EN_B, and fiducial 1.
  The outlet's pad 1 joins the eFuse output pour through a bridge pour; the 1.2 mm In2 run of +12V_LOGIC to the
  bank-input landing passes south of both outlet pads. pdn2's outlet is J_UMBILICAL_PDN; its silk reads "12 V LOGIC".
- Vias: every via is 0.3/0.6 mm (`via_standard.py`). The 172 larger vias (38 sizes, 0.4 to 2.0 mm drill) came from
  the old rule, 0.5 A per 0.3 mm hole with a 1.25 margin, applied as a fixed count per high-current point.
  power_check.py now rates a 0.3 mm via 1.0 A steady (two thirds of IPC-2152's ~1.5 A for a 10 C rise, 18 um
  plating; moderate confidence) and 2.9 A in a fault case (45 C if it lasted). With every via standard, one via in
  the bank-2 field carried 1.05 A; two more vias there (26.6, 71.0) bring it under.
- Labels: LIMB n, A and B sit in the 4 mm strip between each limb's A and B plugs, outside every courtyard; limb 1's
  CAN-FD terminator moved out of that strip to the bus end beside limb 1's CAN contacts (`cell_strip.py`). Plug
  labels clear of copper, courtyards and other text by `label_spots.py`.
- Labels and vias: USB 2 had no clear place among the bank-2 via rows north of its plug, so four stitching vias
  stepped aside inside their own pours (`via_nudge.py`); CAN1-4 and SUPV moved off vias. LIMB 1, 3 and 4 still sit
  over one to five tented vias (render: a dot under the I); moving them would break the common cell offset.
- TP_TAP_GND_1, displaced by the input plug, now sits at (4.0, 21.4), inside L50's 4 mm of the west edge.
- Result: DRC 0 errors, 0 unconnected, 0 parity (warnings: slivers 86, dangling 44, silk over copper 3, isolated
  copper 5, and the input plug's outline past the edge by design). power_check 0 failed (bank 2 at 6.01 A passes);
  pair_check 0 failed; post.py pairs unchanged. verify.py: 546 of 549; the three failures are D40 heuristics
  (screw within 40 mm of J_CAN_BUS_2 and J_EXP_A_2 at 40.3 and 40.5 mm; the outlet XT30's 5.2 mm rear body 5.4 mm
  north of the Jetson fuse against 8 mm, and 0.45 mm into the corner of the RGB header's 10 mm finger space).
- D3 (2026-12-06) in verify.py: contacts and switches need 1.1 to 1.2x over the analysed current (rows above 1.2
  were cut to 1.2); the 12 V plug check is 15 A / 1.2 against the 10.62 A total.
- Detours (Pass B): only LOGIC_5V_PGOOD was still over 30 mm and 1.6x after the motif. Its buck-side tree is rerouted
  on F.Cu/In2 (no longer on the In3 3.3 V plane); the run out of the supervisor's MTCK pogo contact is kept
  (`pgood_route.py`).

## Module-cell motif · 2026-12-06

Owner: "make the XIAO socket and paired JST connector motif consistent; socket and JST should be near one another."
A cell is one module socket with its plugs beside it: each limb n has J_EXP_A_n and J_EXP_B_n (GH8) on the module's west side,
the CAN GH3 J_CAN_BUS_n on its east side with the transceiver between, the same offsets and rotations in all four rows
(`place_motif.py`, module centre x 88.6, rows y 12.2, 36.0, 59.8, 88.2). The supervisor (49.8, 55.6, 270) keeps the same
arrangement for its single J_EXP_SUP. Silk "LIMB n" / "SUPV", "A", "B", "CANn" sit by both socket and plugs.

Pipeline from `electronics/` on the board in `ref-before-motif/` (copy each step's board into a folder with the project
files, since a board without its .kicad_pro loses its net classes): `motif_prep.py` (place, rip only copper the move
broke), `motif_power.py` (supply lands), `motif_silk.py`, `motif_fanout.py` (plane drops), `motif_route.py export`,
Freerouting (signal nets only; small pours and the new lands are keep-outs), `motif_route.py merge`, then
`motif_finish.py` stitch / signal / necks / unstub / dropvia / reland / vias, `motif_fiducial.py`, `motif_silk.py --notes`.

Result: DRC 0 errors, 0 unconnected, 0 parity (before: 0/0/0). Warnings: slivers 66 (69), dangling 45 (107), silk over
copper 6 (11), silk overlap 0 (5). pair_check 0 failed (0). power_check: 4 fault cases fail on the 0.4 A-per-via rule
(before: 1); left to the via re-derivation that follows. Renders: `renders/motif/`.

## Neon review fixes

L68 adds the ten socket assembly rows, four CAN RX series resistors, the supervisor VBAT capacitor and the fourth bank-1 input capacitor. Bank 1 is set to 5.090 V nominal. Bank 2 gains a VIN via. The proposed PGND sites failed switch-copper or via-current checks. The four hub-side USB pairs keep their routes. Camera port 2 now has 0.404 mm and 0.033 mm connector-side skew in its two orientations. The 3 A supervisor battery fuse trial, CAN termination fault and Orin carrier reverse-current case remain open. [Findings, part stock and checks](report-astra.md#neon-review-fixes)

Apply the local edits from `electronics/` using the board in `ref/pre-neon-review/project`.

```bash
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/tools:$PWD/logic:$PWD/layout/logic"
for stage in prepare route branches usb bucks trim; do
    taskset -c 0-2 "$logic_python" layout/logic/neon_review.py "$stage" || break
done
```

## Bank balance

Bank 1 supplies camera port 1 and the logic loads, for 5.1232 A. Bank 2 supplies camera port 2 and the Orange Pi, for 6.012 A. The port's In3 input landing and ten existing vias now use bank 1. A 6 mm pour on B.Cu joins them to the main 5 V plane across the In3 3.3 V feed and signal channels. [Circuit decision](../../logic/DECISIONS.md) · [Electrical and thermal results](report-astra.md#bank-balance)

At the camera port 1 eFuse limit of 4.56 A, the bank-1 model gives a 14.14 mV drop. The most heavily loaded via carries 1.231 A against a 1.917 A barrel limit before the 25% sharing allowance. The 0.70 and 0.75 mm ground drills beside the buck carry the higher bank-1 return. The board passes all electrical checks. At 91% efficiency the junctions reach 130.5 °C and 135.9 °C, above the 125 °C target under the existing cooling assumptions. [Power and thermal data](bank-balance/confirmed/)

Rebuild the local change against `ref/pre-bank-balance/pcb` from `electronics/`.

```bash
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/tools:$PWD/logic:$PWD/layout/logic"
taskset -c 0-2 "$logic_python" layout/logic/bank_balance.py
```

## Orin latch-off and D85 · 2026-12-05

L65 changes the Orin limiter to TPS259814LRPWR without moving the package or changing ILM, DVDT or ITIMER. The new AO3400A is beside the EN branch. The former P6 and P7 pull-downs become its gate pull-down and the FLT pull-up. The 0x22 expander drives P6 high for a 10 ms EN-low pulse after a cleared fault and reads active-low FLT on P7. P5 keeps its bare pad and a direct ground via for its bias resistor. [L65 and L66](../../logic/DECISIONS.md) · [Firmware and inrush](../../logic/placement_notes.md#orin-fault-recovery-and-d85-power-sequence)

The local edit takes EN control and FLT down through dedicated vias at both ends. The DVDT loop stays on top and bends around the FLT via. At the expander, the SCL branch moves inboard and the BOOT pull-up crosses below the VCC route. The expander's VCC and its bypass now join the supervisor 3.3 V rail. The 12 V input markings move clear of the new parts. The four 480 Mbit/s pairs keep their existing copper and ground reference.

D85 uses the existing telemetry link. The motor core's 0x21 P4 can release AUX_EN after its motor interlock clears. The proposed off-request input P6 is tied low on the current motor core. The core needs a dedicated request and hardware timeouts. The Orange Pi USB CDC and Orin Wi-Fi shutdown services need bench validation. [System power sequence](../../POWER-SEQUENCE.md)

The working board and its matching schematic are in `tools/out/logic/`. The archive contains the pre-change board and circuit. Rebuild the local edit from that board with these commands from `electronics/`.

```bash
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/tools:$PWD/logic:$PWD/layout/logic"
taskset -c 0-2 "$logic_python" layout/logic/orin_rearm.py prepare
taskset -c 0-2 "$logic_python" layout/logic/orin_rearm.py route
taskset -c 0-2 "$logic_python" layout/logic/orin_rearm.py publish
```

The matching schematic exports 304 parts, 982 pins and 197 nets. The board has 96 opens, 102 warnings, zero rule errors and zero parity discrepancies under the committed rules. The re-arm, fault and local branches changed for this edit are connected. The verifier passes 557 of 557 with seven recorded owner or bench items. All four USB pairs pass the trace and reference checks. [DRC](orin-rearm-checks/final-drc.json) · [Circuit check](orin-rearm-checks/final-verify.log) · [Reference analysis](orin-rearm-checks/final-post.json)

The existing power copper still passes five of 39 cases. Sixteen cases have disconnected paths and 18 exceed copper or via limits. The Orin fuse clip still needs a connection to eFuse VIN. Its eFuse-to-output copper passes at 7.02 A with a 13.95 mV drop and a 14.6 °C modeled rise away from pads. [Power cases](orin-rearm-checks/final-power.json)

## Power-plane plan · 2026-12-05

| Layer | Copper allocation |
|---|---|
| F.Cu, 35 µm (1 oz, D6 2026-12-07; was 70 µm) | Components, the four 480 Mbit/s pairs, short feedback and switch-node landings, and local high-current collectors at the taps, fuse, bucks and ports. |
| In1.Cu, 17.5 µm | Solid logic ground immediately below the USB pairs. Reserve the reference envelope from signal traces and via antipads. |
| In2.Cu, 17.5 µm | Signal crossings and local LiPo and RGB supply bridges. The ground plane on In1 is its reference. |
| In3.Cu, 17.5 µm | Split supply plane. The 12 V spine runs down the west-centre regulator column, bank 2 follows the USB connectors to the west, and bank 1 serves the centre and CAN clusters. Clean 3.3 V serves the central headers and the VIO row on the east. Separate Orin input and output islands sit at the north. |
| In4.Cu, 17.5 µm | Solid logic ground, including under the bottom collectors. |
| B.Cu, 35 µm | Parallel 12 V and 5 V copper, separate protected VBUS pours for the three USB-C ports, and the Orin return and power collectors. |

| Parts | Power entry and return |
|---|---|
| XT60, blade clips and wire taps | Connect plated terminals directly to their regions. Use pad-edge arrays on the taps to spread heat and current into the planes. |
| Bucks and inductors | Escape VIN from the two opposite pad ends and connect local input capacitors at the entries. Keep SW on top and widen between the package and coil. Spread each output into a 5 V collector beside its coil. |
| USB eFuses and CC controllers | Flare both long power lands toward independent via arrays. Drop VBUS out to its own bottom-layer collector. Take ground and control pins out through the outside rows. |
| USB-C and USB hubs | Preserve the data lanes and their In1 ground corridor. Drop the two duplicate VBUS contact groups separately and tie return contacts to the adjacent ground plane. Give each hub supply and ground a local escape. |
| LDO, CAN PHYs, expander and JST GH | Use the pad ends and bypass lands to reach clean 3.3 V, bank 1 or ground. Keep signal access on the remaining layers. |

The through-via capacity in `power_check.py` is 0.40 A per 0.30 mm drill after its sharing allowance. A 17.5 A layer transition requires at least 44 vias, the 10.572 A bank-2 trunk requires 27, a 7.02 A Orin transition requires 18, and a 4.56 A USB branch requires 12. The two equally loaded VBUS contact groups each require six. Use the actual filled-copper current distribution to check unequal sharing. At a 20 °C rise, IPC-2221 gives minimum outer-layer widths of 5.11 mm at 17.5 A, 4.47 mm at 15.87 A, 2.55 mm at 10.572 A, 1.45 mm at 7.02 A, and 0.80 mm at 4.56 A. A branch carried entirely on 35 µm internal copper needs a wider region. Start signal routing after all 39 power cases pass.

### Rebuild the power-plane trial

The trial reads the archived board and saves the filled copper in `plane-checks/logic.kicad_pcb`. The trial moves the two tap pairs and places the RGB fuse next to its header. The fixed mounting holes, module interfaces and edge connectors keep their locations. [Placement coordinates](plane-checks/placement.json) · [Via arrays](plane-checks/collectors.json)

```bash
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/tools:$PWD/logic:$PWD/layout/logic"
"$logic_python" layout/logic/power_planes.py
flock "$logic_lock" "$logic_python" logic/power_check.py layout/logic/plane-checks/logic.kicad_pcb --json layout/logic/plane-checks/power-recheck.json
```

KiCad saves some filled planes as polygons with coincident bridge edges. The geometry converter now repairs invalid outlines before measuring the reference envelope. On the archived board the repaired geometry reports 0.000 mm unreferenced on all eight USB traces. The measured width is 0.25 mm, the median gap is 0.25 mm, and the calculated differential impedance is 87.2 Ω. [Reference diagnosis](plane-checks/reference-diagnosis.log) · [Reference check](plane-checks/current-post.json)

### Power and routing status

The power-plane trial passes 11 of 39 load cases. Ten cases have disconnected copper and 18 exceed a via or copper-heating limit. Both buck VIN feeds, both hub supplies and the camera 1 VBUS path still need connections. The busiest bank-2 via carries 2.06 A against 0.40 A allowed. Both switch-node limit cases exceed the 20 °C rise cap. Signal routing remains gated. [Power results](plane-checks/plane-power.json)

KiCad reports 238 opens, 245 warnings, zero rule errors and zero parity discrepancies on the trial. All four USB pairs pass the pair and reference-plane checks. The working PCB retains 100 opens, 102 warnings, zero rule errors and zero parity discrepancies. Both sets of rule files match Git HEAD. [Trial DRC](plane-checks/plane-drc.json) · [Working PCB DRC](plane-checks/current-drc.json) · [USB reference model](plane-checks/plane-post.json)

## D81–D83 placement and escape plan · 2026-12-05

The four motor transceivers and their shunts occupy the east strip. Their logic pins face the limb modules. In1 and In4 are continuous ground references. The power zones use the west corridor for bank 2 and retain a parallel 12 V feed to both bucks. The Pi and the two camera ports use independent VBUS collectors.

| Parts | Escape and copper plan |
|---|---|
| USB hubs, ESD and receptacles | Put the four 0.25/0.25 mm fast pairs on top over In1. Enter the cascade receiver from inside its lead row to reverse the approach direction without a layer change. Reserve the plane beneath the pair, including at the mounting-hole detour. Escape USB-C CC and power pads separately from D+/D−. |
| TPS56C215 | Join each switch node and its inductor on top. Keep bootstrap, feedback and the VIN capacitors on their package sides. Collect VIN and ground into the supply and reference planes. |
| TPS25947 / TPS25810 | Spread the control rows away from the VIN and OUT lands. Each 4.56 A power transition needs 12 through vias. Each side of a duplicated VBUS contact group carries half the maximum load and needs six. |
| TCAN1042HGV / TJA1051T/3 | Put VCC/VIO capacitors at pins 3/5. Connect standby and ground to nearby plane vias. Escape the logic rows toward the modules. Keep CAN H/L side by side from the PHY to the connector and shunts. |
| TCA9534 and other leaded logic | Flare leads to 0.85 mm via pitch. Route toward the connector tail, module row or nearby control capacitor. Keep straps in the same escape plan as signal pins. |
| JST GH and module sockets | Use the tail side of JST GH for a 1.25 mm escape row. Use socket PTH contacts as layer entries. Keep the socket and its spring contacts as a rigid group. |

The 0.30 mm drilled via allowance is 0.40 A after 25% sharing margin. Bank 2 needs 23 vias at 9.012 A and 27 at 10.572 A at any full-current layer change. The 17.5 A wire taps require 44 where current changes layers. The board’s 12 V logic budget is 5.61 A at 11.4 V. Adding the 7.02 A Orin limit gives 12.63 A.

### Layout result

The placed board has 303 footprints and no placement errors. All module sockets, spring contacts, east and west edge connectors, fuse clips and mounting holes retain their positions. The 29 moves comprise the four CAN PHY clusters, three Hub 2 parts, the supervisor VBUS diode and the 5 V test point. The USB cascade enters the inside of Hub 2’s lead row on top. Both traces are about 29.2 mm long. Final checks find at most 0.002 mm² of missing reference over each of the four fast pairs. [Placement changes](d81-checks/placement-moves.csv) · [Pair check](d81-checks/final-pair.log)

The custom pass kept the fan-outs and critical copper and reduced 499 opens to 221. The first closure left 215. Freerouting performed one pass and wrote its session in 2 minutes 27 seconds. KiCad found 77 opens at import and 57 imported traces that violated committed width or clearance rules. After removing that copper and closing local connections, KiCad reports 100 opens in 48 nets, zero errors, zero parity discrepancies and 102 warnings. Bank 2 has 32 opens. Ground has 10. The four motor CAN H/L paths and both supervisor TWAI logic signals are connected. The separate internal CANL launch that remained after import was subsequently closed. [All open endpoints](d81-checks/open-connections.csv) · [Final DRC](d81-checks/final-drc.json)

The local rules and project file match Git HEAD byte for byte. The final verifier passes 548 of 548 checks, including the active computer-power interface and motor-core return. The fuse derating, Pi bench test and two camera current margins remain recorded as open owner items. [Verification](d81-checks/final-verify.log)

Power passes 5 of 39 cases. Sixteen have disconnected paths and 18 solve outside their limits. The Orin output passes both 7.02 A cases. Its fuse-to-eFuse input remains open. The 12 V inlet reaches bank 1, with bank 2 VIN still open. Both switch nodes pass at normal load and reach 39.8 °C and 44.3 °C modeled rise at 15.87 A, against a 20 °C allowance. The Pi VBUS path drops 22.69 mV at 3.00 A and 34.49 mV at 4.56 A. Its busiest via carries 1.37 A and 2.09 A respectively against a 0.40 A sharing allowance. The modeled In3 copper rise at the fault current is 193.6 °C. Both camera outputs need continuous output collectors with at least 12 vias wherever full current changes layers. [Power cases](d81-checks/power-cases.csv)

The remaining bank-2 opens require dedicated VIN pad exits and connected collector copper around the CC controllers and eFuses. The return cases need wider transitions and shared via fields at the regulator and wire taps. The USB-C upstream duplicate D+ and camera 2 CC1 both need reserved launch sites at the contact row. The independent `post.py` model finds 0.25 mm trace widths, 0.25 mm median gaps and 87.2 Ω modeled differential impedance. Its reference envelope extends farther than the `pair_check.py` envelope and flags portions of all four pairs. [Final pair analysis](d81-checks/final-post.json)

### Rebuild D81–D83

Use the archived pre-D81 circuit positions for mechanical anchors and the archived board for the stationary critical trace coordinates. Use a fresh results directory or archive the two routing markers before a separately authorized run.

```bash
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/layout/logic:$PWD/tools"
"$logic_python" layout/logic/place_d81.py
(cd tools && .venv/bin/python gen.py ../logic)
cp tools/.work/logic-d81/head.kicad_pro tools/out/logic/logic.kicad_pro
cp tools/.work/logic-d81/head.kicad_dru tools/out/logic/logic.kicad_dru
cp logic/positions.csv tools/out/logic/positions.csv
(cd tools && .venv/bin/python place.py --no-auto ../logic)
"$logic_python" layout/logic/route_d81.py seed
"$logic_python" layout/logic/route_d81.py route --seconds 430
"$logic_python" layout/logic/route_d81.py close --report custom-drc.json
bash layout/logic/freeroute_d81.sh
"$logic_python" layout/logic/route_d81.py finish --report fallback-drc.json
"$logic_python" layout/logic/route_d81.py junctions
"$logic_python" layout/logic/route_d81.py contacts --report junctions-drc.json
```

## Previous board · L57–L60 · 2026-12-05

The netlist has 327 footprints, 215 nets and 1,098 pin records. The supervisor GH8 retains both grounds and carries D2/D3/D6 on pins 5/6/7. Two bare 2 × 3 mm pads at (60.85, 85.80) and (60.85, 89.60) mm give access to D7 and the recovery expander’s P5. The layout excludes both pads from the BOM and placement export. The Orin blade remains 10 A. The owner accepts its 6.00 A rating with life margin at 60 °C against the 7.02 A eFuse maximum.

All four motor bus PHYs now reach their GH3 headers directly. Each 120 Ω ∥ 220 Ω logic-end termination remains connected, and the 240 Ω far end gives 58.67 Ω combined. The 24 V TVS could conduct during a 30–42 V battery-to-CAN short. The selected transceiver is rated for ±70 V bus faults. Full-load PWM-correlated CAN errors trigger a bench trial of a 51 µH CAN-FD choke. The direct-bus simulations pass all 10 required sender and six required chain cases. The CAN 5 V connector remains GH4. The live core files omit its mating connector and limiter. [CAN review](../reviews/review-cmc-neon.md) · [Simulation and verification logs](dec05-checks/)

The Orange Pi USB-C circuit presents 3 A Rp and gates the existing TPS259470A reverse-blocking eFuse using the TPS25810 Rd detector. The port’s switched local VBUS drives the hub reset detector. The GPIO header supplies sync and ground, with its three 5 V or 3.3 V contacts open. Bench-test Pi boot and hub enumeration at the same time as 3 A operation. Keep Rd active, force host in the device tree and keep the Pi’s VBUS source disabled. Laptop development uses Wi-Fi/SSH. A direct fixed-host laptop leaves the eFuse disabled. A dual-role laptop presenting Rd can receive 5 V from this fixed source, so the port cannot guarantee zero power to every directly attached laptop. [TPS25810, §7.3.3](https://www.ti.com/lit/ds/symlink/tps25810.pdf#page=18) · [TPS25947, reverse current blocking](https://www.ti.com/lit/ds/symlink/tps25947.pdf)

| Local work | Geometry |
|---|---|
| Motor CAN | Reused copper on both sides of the removed chokes and joined the direct H/L tracks. Preserved the split planes and connector pin order. |
| Supervisor | Used the GH8 tail-side escape toward the two pads and the northbound inner-layer channel. The module sockets and expansion connector stay fixed. |
| USB-C | Moved the existing eFuse to (14.20, 31.10) mm, with its capacitors, limit and enable resistors, and moved the bleed and hub-reset bias resistors. Placed the CC controller in the west USB corridor. The 81 fast USB track and via objects remain identical. |
| Power | The eFuse input collector has 12 vias, but the local field has no direct In3 inlet drops. The output has 1 of 12 required vias. The two duplicated VBUS contact groups each have 3 of 6. Those counts use 0.50 A per 0.30 mm drilled via and a 25% sharing allowance. |

KiCad 9.0.8 reports 218 unconnected items in 95 nets, 0 parity discrepancies, 0 DRC errors and 221 warnings under the committed project and rules. The upper and south gaps measure 8.000 and 2.600 mm, with zero copper in either gap on all six layers. The cascade alone fails the pair check, with 1.093 mm² of missing reference. Power passes 1/49 cases. Twenty-six lack a complete path and 22 solve outside their limits. The Pi VBUS output drops 15.40 mV at 3.00 A and 23.41 mV at 4.56 A, with the entire current crossing one via against a 0.40 A sharing allowance. The KiCad opens on the VBUS net include the hub detector, ESD rail, discharge resistor and a separated fill island.

The local closure stopped with 13 opens in edited nets or components. The supply needs a continuous collector and a via field with space on both sides of the eFuse. The CC and eFuse return leads need dedicated escapes clear of the connector pads and preserved data lanes. The supervisor needs a reserved inner-layer channel to D7 and clear via exits at the recovery P5 lead. The 13 endpoints and the inherited board-wide opens are in the check directory. Verification against the live power files passes 587/600. The 13 failures cover the missing CAN supply and mating end, 12 V interface and budget, telemetry and supervisor I²C. The same logic board passes 600/600 against committed power-board inputs. [Edited endpoints](dec05-checks/edited-opens.csv) · [Final DRC](dec05-checks/final-drc.json) · [Live verification](dec05-checks/verify.log) · [Committed-input verification](dec05-checks/verify-committed-power.log)

To rebuild the local edits from the archived board, run from electronics with the committed project and rule files in `tools/out/logic`. The fan-out and closure scripts operate on the edited area.

```bash
source tools/.work/logic-group1/check_env.sh
export PYTHONPATH="$PWD/layout/logic:$PWD/tools"
"$logic_python" layout/logic/patch_dec05.py prepare
"$logic_python" layout/logic/patch_dec05.py local
"$logic_python" layout/logic/patch_dec05.py closure
"$logic_python" layout/logic/patch_dec05.py finish
kicad-cli pcb drc --format json --schematic-parity --severity-all -o layout/logic/dec05-checks/final-drc.json tools/out/logic/logic.kicad_pcb
"$logic_python" logic/verify.py tools/out/logic/logic.kicad_pcb
"$logic_python" logic/pair_check.py tools/out/logic/logic.kicad_pcb
flock "$logic_lock" "$logic_python" logic/power_check.py tools/out/logic/logic.kicad_pcb
```

## Previous board · Owner cuts L49–L56

The revised circuit uses 328 footprints and 218 nets. Position changes use the area left by the screw terminals, upstream mode circuit, bus join headers and buttons. The four limb modules, supervisor socket, spring contacts, XT60 and USB-C mouths, and all mounting holes stay fixed. The CAN supply cable uses GH4 at both ends. Contacts 1 and 3 carry 5 V and contacts 2 and 4 carry return. The power board already carries this footprint and pinout.

The west expansion port A4 moves out of the camera 2 lane. The upstream host section separates USB VBUS detection from the Orange Pi's protected GPIO power. The 3.3 V and bank-1 5 V taps run to the south edge, with 12 V at the west edge and a nearby return at each edge. Rail limits and LiPo discharge requirements are in the placement notes. The fitted Orin eFuse and blade remain. The 7.02 A eFuse maximum exceeds the blade's life-margined 6.00 A rating at 60 °C.

### Escape and routing plan

| Parts | Escape geometry and routing channel |
|---|---|
| TPS56C215 bucks | Keep switch nodes on top between the two switch pins and the coil. Land the high-frequency input caps beside VIN and PGND. Route the divider and bootstrap locally before the remaining leads fan out. Feed the west In3 12 V band, bank-1 bottom plane and bank-2 bottom/In3 overlap directly through copper collectors. |
| TPS25947 eFuses and TPS25810 controllers | Local pad-to-pad capacitor and ILM links terminate at the short pin row. Spread the remaining half-millimetre row to 0.84 mm centre spacing before the via line. Each three-amp branch exits to its port on top with a supply collector below the IC input. |
| CH334R and USB-C | Use the established top-layer camera, upstream and cascade lanes at 0.25/0.25 mm. Keep In1 ground below them. Use paired return vias beside layer changes, place the crystal leads locally, and spread the remaining hub row into In2 and In3. Rear connector breakouts share the corresponding duplicate Type-C contacts. |
| ISO7721, CAN PHY and supervisor CAN | Lead-row exits run away from the gap. Place bus-side power and ground on their respective local planes. CAN raw pairs follow the isolator, PHY and choke; port pairs run straight to H and L and branch to the fixed shunts by the headers. The internal CAN links run in the centre corridor toward the limb sockets. |
| TCA9534 and small logic packages | Flare 0.65 mm leads to 0.84 mm centre spacing, with one via line per side. Keep supply bypass and steering parts local. Send SDA/SCL north and reset/BOOT toward the module socket rows. |
| JST GH, other plugs and fixed sockets | GH pin pitch supports one via line on the tail side and local return vias. USB pairs keep their assigned top exits. Keep through-hole socket pins as layer entries and route outward from the spring contacts. |

For a 0.30 mm drilled via with a 0.5 A rating and 25% sharing allowance, minimum counts are ceil(2.5 × load in amperes). A 17.5 A 12 V/5 V tap path needs 44 vias wherever the full current changes layers. The bank-2 trunk needs 23 for 9 A and 27 for a 10.56 A overloaded branch. Each 4.56 A eFuse supply needs 12, the 7.02 A Orin branch 18 if it changes layers, the 1.7 A LDO fault model 5, and the 0.9 A CAN supply 3. With 70/35 µm outer/inner copper, IPC-2221 at a 20 °C rise estimates 17.5 A needs 5.1 mm outer or 26.6 mm inner. Via imbalance and local constrictions are checked against the filled board.

The south transition gives way from the 8 mm isolation strip to a 2.6 mm minimum at the Y-cap pads. Both plane outlines stay outside that pad gap. The four isolators and one capacitor are the only crossing footprints.

The protected GPIO supply model gives 4.82 V at the logic header at 3 A. Allow no more than 23 mΩ for the full positive and return harness to maintain 4.75 V at the Orange Pi. The 100 kΩ upstream VBUS bleed draws at most 56 µA at 5.5 V. The schematic and PCB were refreshed for that value during the routing run. It occupies the original resistor footprint and leaves the exported netlist, pin map, placement and copper geometry unchanged.

### Result on the owner-cut board

The first checked copper had 499 opens. The one custom routing run reduced this to 226. Straight connections and plane stitches brought it to 208 before the fallback. The Freerouting session timed out after 29 minutes with exit 124 and exported no SES. Its best internal result was 51 opens. Final scripted closure on the saved custom-router PCB left 207 opens in 95 nets. The stop rule applies. [Routing and check logs](owner-cuts-checks/) · [Every open endpoint, closest constraint and placement change](owner-cuts-checks/open-connections.csv)

| Check | Result |
|---|---|
| KiCad 9.0.8 parity and DRC under the committed project and rules | 207 unconnected, 0 parity discrepancies, 0 DRC errors, 197 warnings. The 135 dangling vias and 46 dangling tracks account for most warnings. |
| Placement and verification | Placement tool 0 errors. The moved parts were A4, the battery GH2, the Orin enable divider resistor, both upstream Rd resistors, the upstream VBUS bleed and seven termination resistors. Fixed sockets, contacts, holes and edge plugs stayed fixed. Verification passes 599/600. The retained Orin blade is rated 6.00 A with life margin at 60 °C versus a possible 7.02 A steady, a 0.85× margin against the 0.95× check floor. |
| Circuit export and simulations | 328 footprints, 218 nets, 1,093 pin records, 0 schematic-export mismatches. Ten CAN sender cases, six CAN chain cases and 12 required short cases pass. The surge simulation completed. |
| High-speed USB | The four pairs have 0.25 mm top widths, 0.25 mm median gaps and modeled 87.2 Ω impedance. All four pass modeled skew and impedance. Three of four pass the strict plane check. The cascade has two signal vias and 1.093 mm² of missing ground. The adjacent-layer model also reports reference interruptions in [post.json](owner-cuts-checks/post.json). |
| Isolation | No copper occupies either strip on any layer. Scoped minimums are 8.000 mm in the upper strip and 2.600 mm in the south section. The shared post-check compares minimum distance globally and applies its 8 mm target to the 2.600 mm south result. Both strip measurements are in [gap-sections.json](owner-cuts-checks/gap-sections.json). |
| Power | 1/50 pass. Twenty-nine cases cannot solve because copper is disconnected. Twenty solved cases exceed limits. Twelve window results had a nonfinite value from subtracting nearly equal prefix sums. Those cases were recomputed on the same copper after clamping the physically nonnegative current-magnitude sum at zero. Their raw results are archived. [All case currents, via counts, drops and limit failures](owner-cuts-checks/power-cases.csv) |

The 17.5 A inlet tap has 44 collector vias, but its busiest via carries 0.595 A against the 0.400 A sharing limit. The return taps have 28 and 19 of 44 planned vias. Their busiest vias carry 2.725 A and 2.205 A. The bank-2 bottom/In3 bridge has 19 vias against 23 required for 9 A and 27 for the 10.56 A fault model. Its switch-node geometry reaches a calculated 27.4 °C rise at 9 A and 99.6 °C at 15.87 A by IPC-2221. Three isolated 0.9 A supply faults each put the full current through a single via. The LiPo return has one via carrying 0.60 A in the burst case and 1.50 A in the PTC trip case. The collected data shows which wider lands and separated escape rows must fit before another routing revision.

### Rebuild commands

Run from electronics. Archive the previous attempt's output directory and its routing markers before starting a new revision.

```bash
py="$PWD/tools/.venv/bin/python"
work="$PWD/tools/.work/logic-cuts"
checks="$PWD/layout/logic/owner-cuts-checks"
lock=/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/layout/heavy.lock
export TMPDIR="$work" XDG_CONFIG_HOME="$PWD/tools/.work/config"
export XDG_CACHE_HOME="$PWD/tools/.cache" XDG_DATA_HOME="$PWD/tools/.work/data"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$work/freerouting-settings" "$checks"
git show HEAD:./tools/out/logic/logic.kicad_pro > "$work/rules-head.kicad_pro"
git show HEAD:./tools/out/logic/logic.kicad_dru > "$work/rules-head.kicad_dru"
(cd tools && .venv/bin/python gen.py ../logic)
cp "$work/rules-head.kicad_pro" tools/out/logic/logic.kicad_pro
cp "$work/rules-head.kicad_dru" tools/out/logic/logic.kicad_dru
cp logic/positions.csv tools/out/logic/positions.csv
(cd tools && .venv/bin/python place.py --no-auto ../logic)
"$py" layout/logic/route_cuts.py seed
"$py" layout/logic/route_cuts.py route --seconds 320
"$py" layout/logic/route_cuts.py close --from-drc "$checks/custom-drc.json" \
    --to-drc "$checks/closure-before-fallback.json"
```

When the scripted closure leaves more than 20 opens, use the single protected fallback with the same work directory and lock.

```bash
"$py" layout/logic/freeroute_cuts.py export
(
    cd "$work"
    XDG_STATE_HOME="$work/freerouting-settings" FREEROUTING__USER_DATA_PATH="$work/freerouting-settings" \
    flock "$lock" timeout --signal=TERM --kill-after=8s 29m \
    java -XX:ActiveProcessorCount=2 -Xmx5g -Djava.awt.headless=true -Djava.io.tmpdir="$work" \
      -jar ../../.cache/freerouting/freerouting-2.6.0.jar -de protected.dsn -do protected.ses -mp 15 -mt 1 \
      --usage_and_diagnostic_data.disable_analytics=true --logging.file.enabled=false \
      --router.optimizer.enabled=false --router.autorouter.max_threads=2 > fallback.log 2>&1
)
if test -s "$work/protected.ses"; then
    "$py" layout/logic/freeroute_cuts.py import
    closure="$checks/fallback-drc.json"
else
    cp "$checks/before-fallback.kicad_pcb" tools/out/logic/logic.kicad_pcb
    closure="$checks/closure-before-fallback.json"
fi
"$py" layout/logic/finish_cuts.py "$closure"
bash layout/logic/check_cuts.sh
```



## 2026-12-04 · Circuit revision and routing hold

The 110 × 112 mm board has 382 references, 258 nets and 1,307 schematic pin records. [L47 and L48](../../logic/DECISIONS.md) define the four-millimetre JST GH latch envelope, 40 mm GH8 reach and five intentionally open pin-7 terminals.

**Motor core mating connector.** The core source now lists `J_CAN5V_OUT` with JST `BM04B-GHS-TBT(LF)(SN)`, C161692, footprint `Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical`. Connect pins 1/3 to `CAN_5V`, 2/4 to `PWR_GND`, and leave both MP tabs electrically open. Use a straight, four-conductor, 26 AWG cable to `J_CAN5V_IN`. Label both ends **CAN 5V**. The telemetry GH4 uses a different pinout.

### A1 · ROM USB recovery

ST AN2606 Rev 71, *Introduction to system memory boot mode on STM32 MCUs*, §12.1 Table 27, identifies PA11/PA12 for DFU on STM32C5A3xx. §12.2 lists interface enables. Table 2, Pattern 19, defines boot entry. For programmed modules, preserve readout level 0, hardware BOOT selection and USB bootloader availability when provisioning. Assert BOOT0, pulse NRST, release reset with BOOT0 still high, then release BOOT0 and enumerate the DFU device. With the carrier powered, use one host at its upstream USB connector. The carrier hub connects to Seeed TP14 (D−) and TP4 (D+). The Seeed double-reset UF2 procedure uses a different loader. Hardware operation has not been bench-tested. [ST AN2606](https://www.st.com/resource/en/application_note/an2606-.pdf#page=91) · [ST AN6274, *Getting started with STM32C5 MCU hardware development*, §§5.1–5.2, Tables 3–4](https://www.st.com/resource/en/application_note/an6274-getting-started-with-stm32c5-mcu-hardware-development-stmicroelectronics.pdf#page=13) · [Seeed, *Getting Started*, Hardware Overview, Pin Map and hardware design files](https://wiki.seeedstudio.com/xiao_stm32c5_getting_started/).

The ROM transmits FDCAN2 on PB6 and receives on PB5. The module transceiver uses PB13 for TX and PB5 for RX. PB6 goes to D5/SCL. Neither the native USB recovery decision nor deployment firmware can make the ROM transmit on PB13. [ST AN2606, Table 27](https://www.st.com/resource/en/application_note/an2606-.pdf#page=91) · [Seeed module board](ref/manufacturer/module.kicad_pcb).

The module design places both buttons on top, 9.29 mm toward the USB end from the carrier socket center. RESET is 6.65 mm to one side and BOOT is 6.75 mm to the other. The 5 mm strap can shift 0.3 mm within its slots, leaving at least 6.49 mm from a button center to its edge. On limb 4 the BOOT center is at (36.31, 25.95) mm. The nearest tall obstruction, the fuse blade, ends at x = 35.60 mm. A 1 mm diameter vertical probe clears the blade by 0.21 mm nominal at the button center. The 8 mm high clip sits below the module. The other three button pairs have clear vertical access. Independent USB powering of one installed limb with the carrier off is outside this recovery calculation. This is a cover-off CAD check. Tolerance, attached harness positions and fingertip access on a physical assembly remain unmeasured. [Registered module geometry](ref/manufacturer/module.kicad_pcb) · [Frozen carrier](ref-before-group1/kicad/logic.kicad_pcb).

`U_RECOVERY` is a TCA9534PWR at **0x22** (A2/A1/A0 = 0/1/0). P0–P3 each sink one NRST through 1 kΩ. The module R26 supplies the 100 kΩ pull-up. All expander pins start as inputs. Preload the P0–P4 output bits with zero before switching directions. Set a pin to output to assert it and input to release it. P4 drives the gate of a main-3.3 V P-channel MOSFET. A 10 kΩ gate pull-up releases BOOT when the supervisor resets. The switched source drives all four BOOT pads through individual 1 kΩ resistors. Each retains the carrier 10 kΩ and module R27 100 kΩ pull-downs. A single module BOOT button drives through its R30 1 kΩ. With all four modules installed, the selected BOOT pad reaches about 0.75 times local VDD nominal. P5 reaches the supervisor port, and P5–P7 each have a 10 kΩ pull-down. C_RECOVERY is 100 nF at pin 16. [TI TCA9534, pin functions and register descriptions](https://www.ti.com/lit/ds/symlink/tca9534.pdf) · [AO3401A electrical characteristics](https://www.aosmd.com/res/datasheets/AO3401A.pdf).

| 7-bit address | Supervisor I²C device |
|---|---|
| 0x20 / 0x21 / 0x22 | USB GPIO expander / motor-core GPIO expander / limb recovery expander |
| 0x2E / 0x3C | Fan controller / hand-fitted display |
| 0x40 / 0x4A | Motor-core current and battery monitor (D99), whose die sensor is also the motor-core temperature (pdn P52; the TMP1075 at 0x48 left on 2026-12-08) / pdn2 buck temperature sensor |

### A2 and A3 · Expansion pinout and available power

| GH8 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| A1–A4 | GND | Clean 3V3 | D4 SDA | D5 SCL | D7 RX, peer TX | D6 TX, peer RX | NC | GND |
| B1–B4 | GND | Module 3V3 | D8 SCK | D9 MISO | D10 MOSI | D2 | D0 | D3 |
| SUP | GND | Supervisor 3V3 | SUP SDA | SUP SCL | D2 | Expander P5 | NC | GND |

The pin numbers above follow the specified D7/D6 order. Seeed's default directions are relative to the module. Each limb keeps D1 on the sync resistor. The diode-protected module VBUS terminals remain available at the sockets or diode pads and lose their duplicate breakout terminals. Every free limb GPIO appears on an expansion header. All 14 nets on the removed supervisor headers retain a terminal, and D2 is the only GPIO without a dedicated function. It also reaches `J_SUP_RGB_GPIO.4`. The nine port identifiers and pin-1 numerals are on front silk. Each connector carries a full numbered pin map on back silk. Final assembly legibility awaits placement. [Terminal-by-terminal comparison](group1-checks/pin-access.csv) · [Seeed pin map](https://wiki.seeedstudio.com/xiao_stm32c5_getting_started/).

The bank-1 load is 2.352 A at 5 V. This includes 50 mA upstream for each B port’s local 3.3 V accessory and 2 mA for recovery. Under L48 all five designated pin-7 rows are empty and the connector ratings include only the existing 3.3 V rails. The 12 V calculation is 0.7614 A for the screw output plus both regulated banks at 5.2229 V. At 11.4 V input and 91% efficiency, the allocated logic load is 6.48 A. The supervisor 3V3 rail also supplies the display and telemetry. Its model draws 0.369 A of the module’s 0.37 A allowance. [Capability table](../../logic/switch_ratings.csv).

### A4 and A5 · Retained protection, clocks and CAN contacts

- **Camera power (L71 replaces L43).** Each TPS25810's own OUT switch feeds its port. The eFuses, attach FETs and their control parts are removed (18 parts). CHG and CHG_HI are high, giving a 3.16–3.64 A limit. Its junction temperature is 72 °C at 40 °C bay air and 92 °C at the 55.5 °C inlet ceiling. Port 2's input pins take a bank-2 F.Cu pour from the bank-2 via cluster. The board script is `camera_port_switch.py`; its evidence is in `camera-port-checks/`. TI specifies up to 3 µA reverse leakage only with VIN and EN at zero, so there is no powered reverse-blocking guarantee. [TI TPS25810, §§6.3, 6.5 and 7.3](https://www.ti.com/lit/ds/symlink/tps25810.pdf).
- **Lighting.** Remove the eight covered WS2812B-2020-V6 lamps and their eight bypass capacitors. `U_RGB_BUF.4` now drives `J_SUP_RGB_GPIO.3` directly. Keep `LED_BI_PWR_12V_5V`, `LED_BI_3V3_SYNC` and `LED_BI_CANFD_ACT`. The owner identified the eight hidden RGB lamps. The available files do not establish a cover window for the three bicolor indicators.
- **Hub clocks.** Keep `Y_USB_HUB1` and `Y_USB_HUB2` and both load networks at 12 MHz. For crystal-free operation CH334R requires XI pin 16 grounded and XO pin 15 open. WCH lists factory-dependent availability and possible USB timing deviations. Stock code C4154405 has no established guarantee for this use at 480 Mbit/s. [WCH CH334/335 v2.5, feature table and §6.2](https://cdn-learn.adafruit.com/assets/assets/000/131/435/original/CH334DS1.PDF#page=29).
- **CAN data.** Fit four upright GH3 headers. Pins 1 and 3 carry H and L, pin 2 is open, and the MP tabs float. The 2.54 mm join headers remain. No expansion port carries CANH or CANL.
- **CAN supply.** The five channels draw 0.369 A rounded. The core regulator and limiter calculate to 0.418–0.527 A. The retained copper fault case is 0.90 A. One 1 A contact falls below the design margin at 0.90 × 1.25 = 1.125 A. GH4 gives 0.5625 A per contact allowing 25% unequal sharing. The conservative voltage calculation gives 4.68 V steady and 4.57 V transient against 4.5 V minimum. The GH4 stays in the southeast isolated region at (98.7, 106.9) mm. Its supply capacitor sits beside pin 1 at (94.29, 103.77) mm in the existing isolated end pocket. The original board corner, join header and mounting hole retain their coordinates. [JST GH specifications](https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf#page=1).

### Parts, availability and placement

The revision removes 42 references and adds 24. Five retained connector references change part number. The removed items comprise four `J_LIMB_SWD_POGO` headers and eight SWD spring contacts, ten `J_XIAO*BRK` sockets, four `J_QWIIC_I2C` headers, eight `LED_STRIP_LOGIC` lamps and eight `C_LED_STRIP` capacitors. Existing KiCad footprint libraries contain all new footprints. [All old and new references, part numbers and reasons](group1-checks/part-changes.csv).

| New or substituted references | Manufacturer part | LCSC | Assembly class | Public stock, 2026-12-04 |
|---|---|---|---|---:|
| J_EXP_A_1–4, J_EXP_B_1–4, J_EXP_SUP | JST BM08B-GHS-TBT(LF)(SN) | C133062 | Extended | 29,694 |
| J_CAN_BUS_1–4 | JST BM03B-GHS-TBT(LF)(SN) | C161691 | Extended | 13,933 |
| J_CAN5V_IN | JST BM04B-GHS-TBT(LF)(SN) | C161692 | Extended | 46,732 |
| U_RECOVERY | TI TCA9534PWR | C783615 | Extended | 9,483 |
| Q_REC_BOOT | AO3401A | C15127 | Basic | 1,331,844 |
| C_RECOVERY | CC0603KRX7R9BB104 | C14663 | Basic | 34,058,250 |
| R_REC_NRST_1–4, R_REC_BOOT_1–4 | 0603WAF1001T5E | C21190 | Basic | 31,194,589 |
| R_REC_BOOT_PU, R_REC_P5_PD, R_REC_P6_PD, R_REC_P7_PD | 0603WAF1002T5E | C25804 | Basic | 50,378,982 |

There are 38 populated Extended codes. The type-cap check counts 24 after substituting the GH8 for the removed breakout-socket allowance and GH3 for the former keyed XH3 allowance. The GH8 substitution applies only to the nine named ports. Applying the old code list literally would count 26. The public catalog returned these counts for the exact order codes. Amazon Prime availability for the user-replaceable GH cable ends remains unverified. [Stock response](group1-checks/stock-code-lookup.json).

Each GH8 centre lies within 40 mm of its socket under L47. Clearance is measured outward from the latch face across the actuator. The JST mounting drawing shows the latch opposite the signal solder tails. The connector courtyard and unrelated plug-access checks still apply. The lower branch of the isolation boundary retains the archived capacitor exception. [JST top-entry drawing](https://www.jst.com/wp-content/uploads/2025/06/eGH.pdf#page=2).

The two upright GH8s between the module columns serve limb 2. Both limb-3 ports sit at the southeast end of the logic domain. The display GH4 moves from (64.5, 91) mm to (63, 107.7) mm and its latch faces the south edge. Two small interface buttons and affected passives move clear of the connectors. The internal CAN transceiver moves to (56, 78.35) mm with its decoupling to make room for the lower limb-2 connector. The limb-4 A port occupies the west-side slot at (19.9, 51.4) mm. Its signal pads intersect the former camera-2 pair and require that pair to use another channel. CAN3 shifts west 0.545 mm to meet the 40 mm screw-support rule. CAN4 shifts west 0.105 mm to clear the board outline. The fixed module sockets, retained spring contacts, mounting holes, join headers and XT60/USB-C edge plugs keep their archived placement.

### L47 and L48 circuit and placement checks

| Check | Result |
|---|---|
| KiCad schematic export | 382 references, 258 nets, 1,307 pin records and zero errors. |
| Logic circuit verification | 693/693 checks pass. Five open items remain, including the 6.53 A reservation on board 2 versus the revised 6.48 A estimate here. |
| Mutation testing | 2,365/2,365 single changes caught. The main run caught 155/157 named changes. The two CAN connector-family cases initially raised a footprint-number parsing error. Both are caught by their intended checks after the verifier takes the pad count from the footprint. |
| Simulations | Five exit codes zero. CAN timing passes 58 sender cases and 16 required chain cases. Short-circuit testing passes 12 required cases. The two exploratory overloads remain 30.4 A and 28.0 A. |
| Pre-route pair and power checks | Zero of four pairs and zero of 54 copper cases pass on the generated PCB. All 54 cases have valid terminals in the revised circuit. |
| KiCad placement | Zero errors. All eight limb ports and the supervisor port meet the L47 checks. |

[Verification, simulation and placement logs](l47-l48-checks/).

### Initial A6 checks before L47 and L48

| Check | Result on the revised circuit |
|---|---|
| Schematic generation and independent KiCad export | 382 parts, 258 nets and 1,307 pin records. No reference, net, pin or pin-name discrepancies. |
| Circuit verification | 678/694 passed. Sixteen failed. One mating-end check, eight expansion-power/preflight/rating checks and seven placement/service checks failed. Four previously open owner choices remain. [Detailed failures](group1-checks/verify.log) |
| Mutation tests | Untouched-board prerequisite failed. Zero mutations executed. [Diagnostic](group1-checks/test_verify.log) |
| Pair checker on the generated PCB | 0/4 passed. HUB1_UP, HUB_CASCADE2, USB_EXP1 and USB_EXP2 each have 0.0 mm track, zero vias and no reference measurement. [Pair log](group1-checks/pair_check.log) |
| Power checker on the generated PCB | No copper solve. Fifteen terminal mismatches span seven of the 59 cases. Each of the five open .7 pins fails the 2.452 A bank-1 case and 4.952 A bank-1 terminal-overload case. Each also fails its own 15.87 A raw-output short case. The remaining 52 cases did not execute. [Power log](group1-checks/power_check.log) |
| Simulations | All five scripts exited zero. CAN passed 58 sender checks and the chain model passed 16 required cases. The short model passed 12 required cases. Two of 12 exploratory shorts exceeded 26 A at 30.4 A and 28.0 A. The limiter and surge scripts report modeled responses without an aggregate pass count. [Simulation logs](group1-checks/) |
| Layout, DRC and post-check | No router invocation or revised final copper. The **previous** board had 79 open connections in 56 nets, 6 frozen footprint errors, 36 warnings and 0 parity discrepancies. Its notes record 1/4 reference-plane pair passes and 19/40 reported power cases. No final-layout result exists for this revision. |

### Fan-out plan before copper

Use the component courtyard axes to fix escape directions before routing. Stagger adjacent via sites in the SOIC, TSSOP and QFN rows. Use one outward row for the 1.25 mm GH pitch. Signal corridors run on In2 and the east part of In3, with In1 and In4 reserved for the returns. Keep the F.Cu USB pair and local analog paths out of the via rows. The via figures are minimum parallel transitions from `ceil(1.25 × amperes / 0.5)` for 0.30 mm drills. Confirm the busiest via after solving the actual copper. A direct same-layer high-current path avoids a transition.

| Package or interface | Escape and reserved channel |
|---|---|
| TPS25947 / TPS25981 eFuses | Run IN and OUT directly onto separate F.Cu lands. Put supply-via arrays beyond the wide lands and reserve lateral escapes for ILM, EN, dV/dt and FLT where connected. Tie both ground pads to the local ground land. A 4.56 A port transition needs 12 vias and a 7.02 A Jetson transition needs 18. |
| TPS56C215 banks | Keep VIN–bypass–PGND and SW–inductor on top. Both input pad groups enter their local bypass first. Route FB and its ground outside the switch loop. Bring MODE, SS, VREG5, PGOOD and BOOT out through reserved gaps between the power lands. Bank 2 needs a 23-via B.Cu/In3 bridge at 9 A. The reference has room for 12. Bank 1 at 2.352 A needs six if the entire output crosses layers. |
| TPS25810 and USB receptacles | Give CC1/CC2, control, attach and reference pins outward stubs, between fixed power/ground land exits. Keep data paired from connector through ESD to hub. Fan the duplicated VBUS contacts into a top land before the supply vias. Leave intentional NCs bare. |
| CH334R hubs, protectors and crystals | Route each D+/D− lane from the adjacent pad pair. Keep XI/XO and the load capacitors tight on top. Pull reset and other low-speed controls to the opposite channel. Reserve the In1 ground under the 0.25/0.25 mm high-speed pair envelope, including 0.2 mm outside its copper edges. Keep antipads outside it. Put companion ground vias beside intentional signal-layer transitions. |
| ISO7721 and TCAN1042 | Escape each isolator outward on its own side toward its local capacitor and ground plane. Send logic controls to In2 and keep bus H/L together through the choke and GH3. Give a 0.9 A feed or return transition three vias outside the isolation opening. |
| U_ORIN_MON, shunt, LDO and controllers | Take shunt pads 3/4 directly to the two sense inputs, clear of load current and switch nodes. Give the LDO tab continuous heat-spreading copper. Keep clock and SPI local at the supervisor CAN controllers. |
| TCA9534, XIAO sockets, GH8 and GH4 | Escape P0–P4 as five low-speed lines along the module column. Put the 100 nF between VCC and its local return. Put BOOT and NRST series parts at each module. Split GH8 signal stubs by connector pin order with supply/return at the same time. Keep vias outside spring contacts. The two GH4 5 V pads and two returns get independent connections and four cable conductors. |

### L47 and L48 layout result

The single full-board pass ran with the fan-outs and scripted paths retained. It took 143.1 seconds and added 1,681 copper objects. The preparation placed 169 planned pin escapes and found 272 blocked via locations. The router reported 170 unsuccessful joins. KiCad measured **345 open connections across 126 nets**, compared with the original 79 across 56 nets. The difference includes disconnected via and zone islands. The native count governs the stop rule. The count exceeded ten, so no follow-on routing or repair pass ran.

| Final check | Result |
|---|---|
| Placement and reach | Zero placement errors. GH8 reaches span 15.75–39.30 mm. The CAN inlet courtyard clears the hole by 0.6625 mm, the bulk capacitor by 0.140 mm and the join header by 1.575 mm. |
| KiCad DRC and schematic parity | 345 unconnected, 0 parity, 7 errors and 138 warnings. Six errors are inside the frozen U_ORIN_MON footprint. XF_ORIN_1 pad 1 has one F.Cu thermal spoke where two are required. |
| Logic verifier on final PCB | 694/694 passed, with five open decisions or measurements. No failed verifier check. |
| Four 480 Mbit/s pairs | 1/4 passed. HUB1_UP has intact reference. HUB_CASCADE2 has a two-via In2 crossover and 1.093 mm² of missing reference. USB_EXP1 has two vias and 1.170 mm² missing. USB_EXP2 is on F.Cu with 0.274 mm² missing and 6.723 mm skew. |
| Isolation and pair post-check | Zero copper objects intersect either specified strip on any copper layer. Global isolation distance is 2.4 mm at the south transition, below the 8 mm global requirement. The post-check compares all domain copper for distance even when its strip occupancy test is scoped to a rectangle. Camera 2 exceeds the pair skew limit. |
| Power | 4/54 passed. Forty-five cases have disconnected copper, and five solved cases exceed current or copper limits. The bank-2 bridge contains 23 drilled 0.30 mm vias for 9 A, compared with 12 in the archived layout. The bridge count does not qualify its regulator input, individual port drops or actual via sharing. |

[Each open endpoint, route evidence and required clearance change](l47-l48-checks/open-connections.csv) · [Final DRC](l47-l48-checks/final-drc.json) · [All case currents, widths, via requirements and electrical failures](l47-l48-checks/power-cases.csv) · [Pair measurements](l47-l48-checks/pair-final.log).

| Power cases that solve and fail | Test result |
|---|---|
| Bank 1 switch-node limit | 15.87 A, 21.72 mV drop. The limiting F.Cu section reaches 136.2 °C rise by the IPC-2221 width screen against 20 °C. |
| Bank 2 switch node | 9 A, 10.52 mV. The limiting F.Cu section reaches 27.1 °C by the width screen. |
| Bank 2 switch-node limit | 15.87 A, 18.55 mV. The same section reaches 98.5 °C by the width screen. |
| CAN 5 V into an isolator | 0.90 A, 16.94 mV. Three vias exceed the allowed share. The worst is 0.90 A at (102.8, 63.3) mm against 0.40 A after the sharing factor. |
| CAN ground into a transceiver | 0.90 A, 1.99 mV. One via at (108.8, 98.5) mm carries 0.90 A against 0.40 A allowed. |

The worst unresolved net groups are LOGIC_GND (72 opens), bank 2 (33), supervisor-local 3.3 V (32), CAN_ISO_GND (12), and +12V_LOGIC (11). Fifty routed items presented two separate zone objects, which this router does not join. The layout needs explicit continuous power lands and additional plane transitions at those terminals. The bank-2 four-port inputs also need collector space outside the eFuse pin rows. The camera-2 pair needs a coupled corridor around the limb-4 GH8 solder-tail row.

### Exact rebuild commands

Run from the electronics directory with a fresh `tools/out/logic/`. Preserve any existing project in a new archive location before rebuilding. The full-board route runs once per fresh layout.

```bash
export TMPDIR="$PWD/tools/.work/logic-group1" XDG_CONFIG_HOME="$PWD/tools/.work/config"
export XDG_CACHE_HOME="$PWD/tools/.cache" XDG_DATA_HOME="$PWD/tools/.work/data"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
p="$PWD/tools/.venv/bin/python"
b="$PWD/tools/out/logic/logic.kicad_pcb"
r="$PWD/layout/logic/l47-l48-checks"
lock=/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/layout/heavy.lock
mkdir -p "$TMPDIR" tools/out/logic "$r"
cp layout/logic/layout.json logic/positions.csv tools/out/logic/
(cd tools && taskset -c 0 "$p" gen.py ../logic)
taskset -c 0 "$p" logic/verify.py
flock "$lock" taskset -c 0-2 "$p" logic/test_verify.py
taskset -c 0 "$p" logic/pair_check.py "$b"
flock "$lock" taskset -c 0-1 "$p" logic/power_check.py "$b" --json "$r/power-before.json"
for sim in logic/sim_*.py; do taskset -c 0 "$p" "$sim"; done
(cd tools && taskset -c 0 "$p" place.py --no-auto ../logic)
taskset -c 0 "$p" layout/logic/expansion_silk.py
flock "$lock" taskset -c 0 "$p" layout/logic/route_once.py --seed
flock "$lock" taskset -c 0 "$p" layout/logic/route_once.py --keep-tracks --seconds 1200
taskset -c 0 "$p" layout/logic/finish_l48.py
taskset -c 2 kicad-cli pcb drc --format json --schematic-parity --severity-all -o "$r/final-drc.json" "$b"
taskset -c 2 "$p" logic/verify.py "$b"
taskset -c 2 "$p" logic/pair_check.py "$b"
flock "$lock" taskset -c 0-1 "$p" logic/power_check.py "$b" --json "$r/power-final.json"
flock "$lock" taskset -c 2 "$p" tools/post.py logic --spec layout/logic/post-spec.json --out "$r/post" --no-map
taskset -c 2 "$p" layout/logic/report_l48.py
```

## Archived 400-part layout

The following measurements, open-connection list and scripts describe the previous circuit. Its project is in [the routed archive](ref/last-routed-project/) and its original circuit files are in [the before-change snapshot](ref-before-group1/).


Board 110 x 112 mm (unchanged), six layers, JLC06161H-7628 stackup as set by gen.py
(F/B 0.07 mm finished copper, In1-In4 1 oz). 400 parts, 265 nets, all parts on the top side;
through-hole parts are fitted by JLC (D64). KiCad project: `electronics/tools/out/logic/`.

| File in this folder | Purpose |
|---|---|
| `place_logic.py` | Writes `tools/out/logic/positions.csv` from the frozen positions: fixed-part overrides, then a raster re-placement of the passives next to their pins, keeping copper corridors and hole rings free |
| `layout.json` | Copy of `tools/out/logic/layout.json`: the four 480 Mbit/s pairs, 0.25 mm gap, 1.25 mm skew tolerance |
| `route_logic.py` | All copper: planes, hand-drawn switch nodes and regulator grounds, USB pairs, local power copper, short local nets, supply vias, signals, fill, DRC |
| `diag.py` | Classifies open signal connections by cause on a power-only board (see "Open connections by cause") |
| `finish.py` | Scripted fixes after routing: zone priorities, bank 2 bridge vias, same-net zone merge |
| `repair.py` | The finisher: one larger search per connection that DRC still reports open, existing copper kept |
| `post-spec.json` | post.py spec: isolation gap and the four 480 Mbit/s pairs |
| `rules.py` | Measures the prose rules of `logic/placement_notes.md` on the routed board; output in `rules.txt` |
| `verify_out.sh` | Runs the frozen `logic/verify.py` against the output positions and board |
| `diffz.py` | 2-D field solver for the USB pair geometry |
| `render.py` | PNG views of the board |

Order of work: `gen.py`; `place_logic.py`; `place.py --no-auto ../logic`; `route_logic.py`; `finish.py`; `repair.py`; checks.


## Status

Not finished: **79 connections are open** in KiCad DRC (1014 pad-to-pad connections, 92.2 % routed).
Board: `route_logic.py` run 7 (new layer plan, scripted pairs) + `finish.py` + one `repair.py` finisher pass
(closed 1). DRC errors besides the open connections: 6 clearance errors inside the U_ORIN_MON footprint.
Parity: 0. All four 480 Mbit/s pairs are coupled.

## Placement

All 400 parts on the top side. Source positions: `logic/positions.csv`; placed copy: `tools/out/logic/positions.csv`
(stale reference `J_UMBILICAL_ORIN_XT60` reconciled there). `place_logic.py` keeps the notes-fixed parts at their
source places except the moves under owner items, and re-places 191 passives next to their pins, outside the
copper corridors of the 480 Mbit/s pairs and outside a 4.8 mm circle around each screw (3.0 mm at H5).

| Rule (logic/placement_notes.md) | Measured (`rules.txt`) | Result |
|---|---|---|
| Only U_CAN_ISO_1..4, U_CAN_ISO_SUP_5, C_Y_ISO1 cross the gap | J_CAN5V_IN courtyard 0.32 mm2 inside | FAIL (owner item) |
| No copper on any layer in the gap | 0.0000 mm2 | PASS |
| USB-C mouths on the W edge | courtyards at x = 0.46 mm | PASS |
| XT60s on the N edge | courtyards at y = 0.10 mm | PASS |
| Oscillator 25 mm from regulators | bucks 42.1 mm, inductors 33.4 / 33.7 mm, U_LDO_3V3_CLEAN 22.8 mm | FAIL (LDO, owner item) |
| Regulators 10 mm from USB pairs and hub crystals | bank 1 buck 1.8 mm, L_BUCK5_B1 5.9 mm, LDO 2.6 mm from pair copper; bank 2 > 17 mm | FAIL (owner item) |
| Hub crystals touch their hubs | 0.06 mm | PASS |
| 5 V regulators 15 mm apart | 21.0 mm | PASS |
| Hot loop: 100 nF within 1.5 mm of input and ground pads | 0.70 / 0.70 mm, both banks | PASS |
| Switch nodes on F.Cu only, smallest area | 0 vias; 75.9 and 63.1 mm2 including pads | PASS |
| Regulator thermal vias into both ground planes | 24 and 26 within 4 mm | PASS |
| Kelvin sense R_ORIN_SNS 3/4 to U_ORIN_MON | separate tracks 3.3 / 5.3 mm, 1.68 mm apart | PASS |
| Seven M3 holes, copper 3 mm from the hole edge | H1 2.48, H2 2.71, H3 2.87, H4 3.00, H5 2.13, H6 3.00, H7 2.86 mm | FAIL at H1, H2, H3, H5, H7 (see owner items) |
| No via in spring-contact pads | 0 | PASS |
| U_LDO_3V3_CLEAN 400 mm2 tab copper | 26 mm2 on F.Cu + In2 as rules.py counts; the 400 mm2 B.Cu +3V3_CLEAN area under the tab is not counted | FAIL as measured |
| Antenna ends 10 mm clear | breakout sockets, parts and plane copper at all five modules | FAIL (owner item) |
| verify.py (frozen) | 683 of 683 pass, 4 open owner choices | PASS |
| D40 Jetson fuse hand space | north 11.2, south 30, west 30, east 0.9 mm | PASS |

## Layer plan (arbiter decisions 1a and 1c)

| Layer | Copper |
|---|---|
| F.Cu | signals; switch nodes (top only, no vias); local supply pours; fuse-blade tips; regulator ground hubs |
| In1.Cu | LOGIC_GND over the logic side, CAN_ISO_GND over the isolated side, split at the gap |
| In2.Cu | signals |
| In3.Cu | +12V_LOGIC: 27 mm wide at the inlet (y < 28, 14 A), 11 mm (x 16-27) to the regulators (8.5 A); +5V_USBC_BANK2 strip x 0-16, y 28-104 (16 mm); signals east of x = 27.6 |
| In4.Cu | LOGIC_GND / CAN_ISO_GND, split as In1 |
| B.Cu | west strip x < 18.5 (y 28-84) and x < 13 (y 84-101) is a signal layer over the In4 ground; +5V_SYS over the rest of the logic side; +5V_USBC_BANK2 outlet area x 13-43, y 84-101; +12V_LOGIC at the inlet; +12V_ORIN_IN under its clip; +3V3_CLEAN 20 x 20 mm under the LDO; +5V_CAN_ISO_BUS over the isolated side |

Widths from IPC-2221 (k = 0.024 internal, 1 oz = 35 um, 20 K rise): 14 A needs 19.5 mm, 8.5 A needs 9.8 mm,
9 A needs 10.6 mm. The In3 12 V band (11 mm for 8.5 A south of the inlet: bank 2 4.9 A + bank 1 2.3 A at 12 V from
their 10.56 / 4.94 A output limits at 90 %, plus the 12 V terminal 0.76 A) and the bank 2 strip (16 mm for 9 A)
meet this. Bank 2 bridge from its B.Cu outlet to the In3 strip: 9 A x 1.25 / 0.5 A per 0.3 mm via = 23 vias
needed; **12 fit** in the 2.4 mm overlap (x 13-16), enough for 4.8 A (owner item). Supply and ground pins of all
ICs (127 pins) get their plane vias before any signal is routed; 3 remain without a via.

## Routing

- **480 Mbit/s pairs, 90 ohm** on F.Cu over In1 ground (0.18 mm prepreg, er 4.4, 0.07 mm copper, 15 um mask):
  W 0.25 mm, gap 0.25 mm -> 90.6 ohm by `diffz.py` (single 50.6 ohm; post.py's own solver: 87.2 ohm).
  Nearby: W 0.25 / gap 0.22 -> 89.1; W 0.20 / gap 0.20 -> 94.9; on the JLC nominal 0.21 mm 7628 prepreg,
  W 0.25 / gap 0.22 -> 93.7 ohm.

| Pair | Method | Skew | Not side by side | Notes |
|---|---|---|---|---|
| HUB1_UP | router (coupled) | 0.00 mm | 2.2 mm (breakout) | |
| HUB_CASCADE2 | scripted | 0.02 mm | 5.5 mm, of which 2.6 mm crossover | D-/D+ swap: DM dips to In2 through two vias at (35.2, 40.8) and (36.1, 42.2), ground vias beside each; path runs east of LED_STRIP_LOGIC_8 and west under the module diode, past the hub 2 crystal |
| USB_EXP1 | scripted | 0.02 mm | 2.0 mm | room made by moving C_LED_STRIP_8/2 and other passives out of the corridor |
| USB_EXP2 | router (coupled) | 0.02 mm | 2.2 mm | |

  pair_check: HUB1_UP ok; HUB_CASCADE2, USB_EXP1, USB_EXP2 FAIL on small missing-ground areas under the pairs
  (1.18, 0.26, 0.028 mm2: via antipads in In1 beside the lanes). post.py: unreferenced length 1.5-2.3 mm per line.
- **12 Mbit/s and CAN pairs** are not side by side (the router routes their nets alone). Split lengths
  (copper farther than 0.6 mm from its partner): XIAO2_USB 104.8 of 104.8 mm, XIAO4_USB 71.1/71.1, HUB2_SUP 36.2/38.4,
  XIAO_SUP_USB 5.2/5.2, USBC_15W_1_DP/DN_CONN 14.7/16.6, USBC_15W_2 5.5/5.5, USB_UP_DP/DN_CONN 15.1/15.6,
  CAN_STAR_12 102/102, CAN_STAR_34 60.3/60.3, XIAO_INTERNAL_CANFD2 193.3/196; XIAO1_USB and XIAO3_USB are open.
- Supply copper narrower than its class width (necks at fine-pitch pins) is drawn as copper areas.
- **Vias:** 780 through vias, 0.6 / 0.3 mm. **Tracks:** F.Cu 2529 mm, In2 1607 mm, In3 1583 mm, B.Cu 121 mm.

### Open connections (79 in 56 nets, `tools/out/logic/routing-drc.json`)

| Net | Open | Between |
|---|---|---|
| `+12V_LOGIC` | 3 | XF_ORIN_1.1 to R_LED_LOGIC_12V.1; zone '+12V_LOGIC F.Cu' to C_BUCK5_B1_IN3.1; zone '+12V_LOGIC F.Cu' to C_BUCK5_B2_IN2.1 |
| `+3V3_CLEAN` | 3 | U_SYNC_STAR_BUF.5 to Track; C_SYNC_BUF.1 to U_SYNC_STAR_BUF.5; J_SBC_GPIO_5V.6 to zone '+3V3_CLEAN F.Cu' |
| `+5V_AUX` | 1 | F_AUX_5V.2 to J_SUP_RGB_GPIO.1 |
| `+5V_CAN_ISO_BUS` | 1 | C_CAN_PHY_VIO_3.1 to Track |
| `+5V_SYS` | 2 | C_BUCK5_B1_FF.1 to zone '+5V_SYS F.Cu'; C_LDO3V3_IN.1 to zone '+5V_SYS F.Cu' |
| `+5V_USBC_BANK2` | 6 | U_EFUSE_PORT_2.5 to C_PORT2_IN.1; U_EFUSE_PORT_2.5 to zone '+5V_USBC_BANK2 F.Cu'; C_USBC1_IN.1 to C_PORT2_IN.1; zone '+5V_USBC_BANK2 F.Cu' to U_USBC_PORT_1.7; U_USBC_PORT_2.7 to zone '+5V_USBC_BANK2 F.Cu'; zone '+5V_USBC_BANK2 F.Cu' to U_USBC_UP_CC.5 |
| `BUCK5_B1_FB` | 2 | R_BUCK5_B1_FB_TOP.2 to Track; U_BUCK_5V_BANK1.13 to R_BUCK5_B1_FB_BOT.1 |
| `BUCK5_B1_MODE` | 1 | U_BUCK_5V_BANK1.18 to Track |
| `BUCK5_B1_VREG5` | 1 | Track to U_BUCK_5V_BANK1.17 |
| `BUCK5_B2_FB` | 1 | Track to U_BUCK_5V_BANK2.13 |
| `BUCK5_B2_SS` | 1 | C_BUCK5_B2_SS.1 to U_BUCK_5V_BANK2.14 |
| `BUCK5_B2_VREG5` | 1 | Track to U_BUCK_5V_BANK2.17 |
| `CAN1_MCU_TXD` | 1 | U_CAN_ISO_1.5 to R_CAN_TXD_PU_1.2 |
| `CAN2_MCU_TXD` | 1 | U_CAN_ISO_2.5 to Track |
| `CAN3_MCU_TXD` | 1 | U_CAN_ISO_3.5 to R_CAN_TXD_PU_3.2 |
| `CAN4_ISO_TXD` | 1 | U_CAN_ISO_4.12 to U_CAN_PHY_4.1 |
| `CAN4_MCU_RXD` | 1 | POGO_XIAO4_D11_RX.1 to U_CAN_ISO_4.4 |
| `CAN_STAR_12_L` | 2 | R_CAN_JOINTERM_12.2 to Track; JP_CAN_JOIN_ALL.2 to R_CAN_JOINTERM_12.2 |
| `LED_LOGIC_12V_A` | 1 | R_LED_LOGIC_12V.2 to LED_BI_PWR_12V_5V.1 |
| `LOGIC_5V_PGOOD` | 3 | TP_5V_PGOOD.1 to U_BUCK_5V_BANK2.16; U_BUCK_5V_BANK1.16 to U_BUCK_5V_BANK2.16; POGO_SUP_MTCK.1 to U_BUCK_5V_BANK1.16 |
| `LOGIC_GND` | 6 | zone 'LOGIC_GND F.Cu' to C_PORT2_IN.2; C_SCREW_DVDT.2 to zone 'LOGIC_GND F.Cu'; U_EFUSE_PORT_1.2 to R_PORT1_ILM.2; U_EFUSE_PORT_1.8 to U_EFUSE_PORT_1.2; U_EFUSE_ORIN.8 to U_EFUSE_ORIN.2; Track to LED_BI_PWR_12V_5V.4 |
| `LOGIC_WS2812_CHAIN_2_3` | 1 | LED_STRIP_LOGIC_3.3 to LED_STRIP_LOGIC_2.1 |
| `LOGIC_WS2812_CHAIN_7_8` | 1 | LED_STRIP_LOGIC_8.3 to LED_STRIP_LOGIC_7.1 |
| `ORIN_DVDT` | 1 | Track to C_ORIN_DVDT.1 |
| `ORIN_EN` | 1 | U_EFUSE_ORIN.1 to Track |
| `ORIN_ILM` | 1 | Track to U_EFUSE_ORIN.9 |
| `PORT1_EN` | 1 | U_EFUSE_PORT_1.1 to Q_PORT1_EN.3 |
| `PORT2_DVDT` | 1 | C_PORT2_DVDT.1 to U_EFUSE_PORT_2.7 |
| `PORT2_EN` | 2 | U_EFUSE_PORT_2.1 to Track; R_PORT2_EN_B.1 to R_PORT2_EN_T.2 |
| `SBCHDR_ILM` | 1 | R_SBCHDR_ILM.1 to U_EFUSE_SBC_HDR.9 |
| `SBCUSB_ILM` | 1 | R_SBCUSB_ILM.1 to U_EFUSE_SBC_USB.9 |
| `SCREW_EN` | 1 | R_SCREW_EN_B.1 to U_EFUSE_SCREW.1 |
| `SCREW_ILM` | 1 | U_EFUSE_SCREW.9 to R_SCREW_ILM.1 |
| `SUP_CANFD2_RXD` | 1 | U_SUP_CANFD_CTRL_2.2 to U_CAN_ISO_SUP_5.4 |
| `SUP_D0_WS2812_RGB` | 1 | U_RGB_BUF.2 to Track |
| `SUP_D10_SPI_MOSI` | 1 | U_SUP_CANFD_CTRL_2.11 to U_XIAO_SUP_5.11 |
| `SUP_MCP2_INT0_GPIO0` | 1 | Track to U_SUP_CANFD_CTRL_2.9 |
| `USBC1_REF_RTN` | 1 | Track to U_USBC_PORT_1.9 |
| `USBC2_REF` | 1 | Track to U_USBC_PORT_2.10 |
| `USBC_15W_1_DP_CONN` | 1 | J_USBC_DATA_15W_1.A6 to Track |
| `USBC_15W_2_DP_CONN` | 2 | J_USBC_DATA_15W_2.A6 to J_USBC_DATA_15W_2.B6; J_USBC_DATA_15W_2.B6 to U_USBC_15W_ESD_2.3 |
| `USBC_PORT1_ATTACH_N` | 2 | U_USBC_PORT_1.19 to R_PORT1_ATTACH_PU.2; R_PORT1_ATTACH_PU.2 to Q_PORT1_EN.1 |
| `USB_UP_CC1` | 1 | U_USBC_UP_CC.11 to Track |
| `USB_UP_CC2` | 2 | J_USBC_UPSTREAM_DATA.B5 to U_USBC_UP_CC.13; U_USBC_UP_CC.13 to Track |
| `USB_UP_DP_CONN` | 1 | J_USBC_UPSTREAM_DATA.B6 to J_USBC_UPSTREAM_DATA.A6 |
| `XIAO1_I2C1_SCL` | 1 | J_QWIIC_I2C_1.4 to Track |
| `XIAO1_I2C1_SDA` | 1 | Track to J_QWIIC_I2C_1.3 |
| `XIAO1_USB_DM` | 1 | U_USB_HUB_1.7 to POGO_XIAO1_USB_DM.1 |
| `XIAO1_USB_DP` | 1 | U_USB_HUB_1.8 to POGO_XIAO1_USB_DP.1 |
| `XIAO2_I2C1_SCL` | 1 | J_QWIIC_I2C_2.4 to R_QWIIC_SCL_2.2 |
| `XIAO2_I2C1_SDA` | 1 | J_QWIIC_I2C_2.3 to Track |
| `XIAO3_I2C1_SDA` | 1 | Track to J_QWIIC_I2C_3.3 |
| `XIAO3_USB_DM` | 1 | U_USB_HUB_1.3 to POGO_XIAO3_USB_DM.1 |
| `XIAO3_USB_DP` | 1 | U_USB_HUB_1.4 to POGO_XIAO3_USB_DP.1 |
| `XIAO4_I2C1_SCL` | 1 | J_QWIIC_I2C_4.4 to Track |
| `XIAO4_I2C1_SDA` | 1 | Track to J_QWIIC_I2C_4.3 |

### Causes

- Escape order at the eFuses, regulators and CC controllers: the IC supply vias (placed first so that no supply pin
  is fenced, decision 1b) now take the escape room of the neighbouring signal pins: 17 of 69 short local nets
  (FB, SS, VREG5, MODE, ILM, dVdt, EN, CC references) failed right after them. Closing these needs a per-IC fan-out
  pattern that gives each pin, supply or signal, its own escape direction and via site.
- The six "placement" opens of the previous pass are not placement blocks: on the final board every one of those
  pads escapes 3 mm on the signal layers, with pads and keep-outs only and with the final copper (U_CAN_ISO_4.4 only
  with pads alone). They are congestion between hub 1 / the QWIIC row / the XIAO pogo rows and the far ends.
- Cross-board nets (QWIIC I2C to the modules, hub 1 to the XIAO pogo pads, LED chain) failed after the west strip
  filled; the custom router has no rip-up, so later nets cannot displace earlier ones.

## Checks (final copper, run once)

| Check | Result |
|---|---|
| KiCad DRC with parity | 6 errors (clearance inside U_ORIN_MON), 36 warnings (12 dangling escape stubs, 7 slivers, 17 silk), 79 unconnected, 0 parity |
| verify.py | 683 of 683 pass, 4 open owner choices |
| pair_check.py | 1 ok, 3 FAIL (missing ground under the pairs, see above) |
| post.py isolation | no copper in the gap; minimum 2.4 mm In1-In1 at (90.8, 102.1), where the notes' gap narrows to the 2.4 mm C_Y_ISO1 strip (y > 102); 8 mm elsewhere by the zone outlines |
| post.py pairs | skew 0.00-0.02 mm, Zdiff 87.2 ohm, unreferenced 0-2.3 mm per line |
| power_check.py | 19 of 40 load cases pass; the 12 V inlet and bank 2 width cases pass |

Failing power cases and what each needs:

| Case | Cause | Needs |
|---|---|---|
| (inside the cases below and below their pass/fail line) | U_EFUSE_PORT_2 pin 5, LDO pin 3, F_AUX_5V pins 1/2, QWIIC and SBC header 3.3 V pins, U_EFUSE_SCREW pin 5 not joined | those open connections closed |
| ground, 18-25 A (8 cases) | 4-7 ground vias at 0.60-0.87 A against 0.5 A / 1.25 | a second via beside each listed via |
| CAN 5 V / CAN ground at 0.9 A limit (5 cases) | single vias at 0.9 A | 3 vias per transition (0.9 x 1.25 / 0.5 = 2.25) |
| camera port 2 VBUS, 3 and 4.56 A | In2 track at 259-671 C; 2 vias at 4.56 A | F pour >= 0.8 mm (2 oz outer) or In2 >= 4.1 mm; 12 vias per transition |
| camera port 1 VBUS, 4.56 A | F copper 43 C | F copper >= 0.8 mm along the path |
| +5V_AUX, 3 A | In2 copper 164 C, 1 via | In2 >= 2.3 mm or F >= 0.45 mm; 8 vias |
| switch nodes at 15.87 A limit | neck copper 78-80 C | about 4.5 mm neck width at the current limit (transient case; trades against the small-area rule) |
| 3.3 V into the terminal, 1.1 A | In3 copper 38 C | In3 >= 0.6 mm |

## Tool edits (logged in `electronics/layout/TOOLS-LOG.md`)

- `tools/place.py`: `evaluate()` checks the body outline of a part with no pads and no courtyard (F_ORIN blade).
- `tools/router.cpp`: obstacle kind 4 = keepout for tracks only (vias pass).
- Used, not edited: gen.py `bom_from_footprint` (layout.json), which cleared the 16 parity issues.

## Owner items

Moves of notes-fixed items (source -> output positions):

| Item | From (x, y, rot) | To | Why |
|---|---|---|---|
| H_LOGIC_HS_M3_3 | 27.5, 44.0 | 27.5, 44.6 | its ring blocked hub 1 pins 1/2 (cascade pair) |
| H_LOGIC_HS_M3_5 | 102.0, 7.5 | 102.8, 6.8 | room for C_CAN_PHY_VIO_1 and D_CAN_TVS_1; U_XIAO_2 within 40 mm of a screw (40.2 -> 39.6 mm) |
| H_LOGIC_HS_M3_7 | 19.5, 61.5 | 22.2, 62.8 | its ring closed the port-1 pair path; 0.3 mm further south than before to clear TP_5V_SYS |
| U_CAN_PHY_SUP_5 | 98.5, 52.0, 90 | 98.8, 52.45, 90 | courtyard was 0.19 mm inside the gap |
| U_CAN_ISO_3 | 92.0, 61.25 | 92.0, 61.6 | room for U_CAN_PHY_SUP_5 |
| C_CAN_PHY_VCC_SUP | 102.1, 51.6, 90 | 102.25, 51.6, 90 | between the moved PHY and the TVS |
| L_CAN_CMC_1 | 102.0, 2.3 | 102.1, 1.7 | clear of H5 |
| C_CAN_PHY_VIO_1 | 106.6, 10.3 | 100.0, 10.8 | beside its PHY after the H5 move |
| R_ORIN_SNS | 30.5, 17.0, 0 | 30.5, 17.0, 180 | the two 7 A paths do not cross |

Hole copper rings below 3 mm that remain (nearest copper is a pad): H1 2.48 mm (J_QWIIC_I2C_1 mounting pad,
notes-fixed), H2 2.71 (C_CAN5V_BULK, source position), H3 2.87 (Y_USB_HUB1 pad 2; the crystal touches the hub by
the notes), H5 2.13 (R_CAN_TERM_1, R_CAN_TERMB_1, C_CAN_PHY_VIO_1: the iso corner has no other room), H7 2.86
(U_USB_HUB_2 pin 8 / TP_5V_SYS). Track and pour keep-outs are the full 4.6 mm radius except where a netted pad is
nearer.

Decisions and faults:
1. Bank 2 bridge: 12 vias carry 4.8 A at the margin; 9 A needs 23. Needs a wider overlap of the B.Cu outlet area
   and the In3 strip (the B outlet area cannot grow west without hole-clearance errors against the existing west
   signals) or a second F.Cu feed from the inductor to the In3 strip.
2. U_ORIN_MON footprint (`logic/lib.pretty`): pad gaps 0.15 mm < 0.16 mm rule: the 6 DRC clearance errors.
3. J_CAN5V_IN courtyard 0.32 mm2 in the gap (frozen label blocks the move; about 0.2 mm south would clear it).
4. Antenna keep-out infeasible at all five modules (frozen positions).
5. Y_SUP_CANFD_40M 22.8 mm from U_LDO_3V3_CLEAN (rule 25 mm).
6. USB pair copper 1.8 mm from U_BUCK_5V_BANK1, 5.9 mm from L_BUCK5_B1, 2.6 mm from U_LDO_3V3_CLEAN (rule 10 mm).
7. F_AUX_5V 75 mm from J_SCREW_LOGIC_5V; U_EFUSE_PORT_2 25 mm from its connector (source positions).
8. check.py's current screening (0.236 A per via) is unattainable for supply drops; power_check.py is the test used.

## Weak spots

- 79 open connections, including U_EFUSE_PORT_2 pin 5 (bank 2 input), three eFuse ground pins and several
  regulator control pins: not buildable as is.
- 12 Mbit/s and CAN pairs not side by side (lengths above).
- Bank 2 bridge via count below the calculated 23.
- Supply necks at fine-pitch pins as narrow as 0.2 mm, checked only by power_check.py.

STATUS: logic routed 92.2 % (79 open); DRC 6 footprint errors, parity 0; four USB pairs coupled; not finished.
