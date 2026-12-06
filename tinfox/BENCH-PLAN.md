# Tinfox bench validation plan

The design is closed in CAD and DRC-clean in KiCad. These tests need hardware. Do them in stage order. Pass values are design values cited as `file:line` or decision number; "model" marks a calculated value, not a limit.

Sources: DEC = `electronics/DECISIONS.md`; PS = `electronics/POWER-SEQUENCE.md`; ACT = `electronics/ACTUATORS.md`; R4 = `electronics/layout/pdn/report-4.md`; R2 = `electronics/layout/pdn2/report-noiso.md`; P2N = `electronics/layout/pdn2/NOTES.md`; LN = `electronics/layout/logic/NOTES.md`; REP = `tinfox/solidcraft/REPORT.md`; DF = `tinfox/solidcraft/scratch/topD/dfma_assembly.md`; ST = `tinfox/solidcraft/STATUS.md`; Q = `tinfox/solidcraft/releases/quote-chassisD/README.md`.

## 1. Bare boards

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 1 | Rack fit: outlines and holes match chassis datums (REP:160, D43) | Printed rack | Seat every board | All seat flat | Design change needed |
| 2 | Net isolation after fab | Meter | Each power net to ground | No short | Return board |

## 2. Assembled boards, unpowered

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 3 | XT30(2+2) withdrawal on breakout, after 0.5 mm edge overhang (REP:167, REP:391) | Mating plug, feeler, force gauge | Withdraw the 12.70 mm stroke | Clearance at least 0.80 mm; 12-34 N (REP:244) | Change board edge or interface (REP:391) |
| 4 | Fuses and plugs reachable by hand with neighbors mated (D40) | Fuse puller | Swap each 20/30/40 A blade (D72) | All reachable | Design change needed |
| 5 | Star ground at J_LINK pins 4, 7, 11, 12, 15 (`pdn/DECISIONS.md:29`); motor bank 1,084 uF (R4:481) | Meter, LCR | Continuity; LCR rail | All five continuous; 1,084 uF +/-20% | Rework solder |
| 6 | pdn2 raw bank: 792 uF at -20%, D81 minimum 771 uF, 2.65% aging margin (R2:251) | LCR, oven | Measure; hot-soak; remeasure | At least 771 uF both times | Larger bank (design change) |

## 3. Boards on a current-limited bench supply

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 7 | pdn2 soft start 8.0 ms (4.95-12.25), 2.80 A raw charge (PS:29); phase margin at least 45 degrees, both switch states, -20 and 85 C (R2:303) | Scope, analyzer, freezer | Start at 30 and 42 V; step load | In range | Retune compensation (design change) |
| 8 | High-side short: protected rail peaks 16.18 V at 58.8 V, model (R2:251, P2N:19) | Scope, sacrificial board | Short a high-side FET | At most 16.18 V; switch survives | Design change needed |
| 9 | Inductor: hot integral 24.10-45.9 A at least 112.05 uV*s at 115 C (R2:263); strap path at most 35 K/W, winding at most 125 C at 42 V, 20 A, 40 C inlet (R2:286, P2N:60) | Thermocouple, scope | 20 A on the real plate; fault pulse | Both met | Other inductor (D87 rejects the stocked one); design change |
| 10 | USB-C: 45 W alone, 24 W each (D90); shed 95 C (R2:154); whole trip 88.83-97.68 C (R2:299) | PD analyzer, e-load | Load each profile | Offers as listed; trips in window | Hardware shed acts; else design change |
| 11 | Precharge 1.32 A (1.10-1.56); ready within 497 ms at 58.8 V, 5.32 mF; short cut within 9.91 ms; open path 1.15 s (PS:32, R4:237) | Scope, dummy bank | Arm; then short rail | Times as listed; FETs intact | P1 reopens (`pdn/DECISIONS.md:5`) |
| 12 | Brake: drain at most 120 V (model 100-115 V); cutoff 60.18-61.85 V (D39); loss within 12.5 W (R4:191, R4:313) | Scope, dump load | Brake at peak regen | Within limits | Slower edge, R4:307 (design change) |
| 13 | Button hard off 5.73 s, 4.122-7.945 s over -40 to 85 C (PS:49, D91) | Freezer, heat gun | Hold at cold, room, hot | 4-8 s | Retune timer (R4:571) |
| 14 | Button bounce, start press ignored, standby 4.592 mA at 42 V (R4:571, PS:49) | Scope, ammeter | 20 presses; read P6 | One clean edge; at most 4.592 mA | Firmware fix; else design change |
| 15 | Soft off: zero current, disarm, OS shutdown, release; E-stop and link pull immediate (D85, D91) | Pi, e-stop | Short press; E-stop | As PS:49; hot-swap opens under 1 s | L66 board support (`logic/DECISIONS.md:72`) |
| 16 | Orange Pi forced host: one cable, 5 V 3 A, hub data (D14, L60, LN:148) | Pi, USB analyzer | Boot at 3 A load | Boots; hub enumerates | None (last list) |
| 17 | Orin eFuse re-arms hot and after persistent overcurrent (L65) | Load, heat gun | Trip, re-arm | Re-arms | Design change needed |
| 18 | Internal CAN 1 Mbit/s (D83); 58.67 ohm with 240 ohm end (LN:146) | CAN adapter, scope | Run five nodes under PWM | No errors | Trial 51 uH choke (LN:146, D11) |

## 4. Single actuator

One RS02 in a vise, shaft free, 2 A limit first, no battery (ACT:395-404).

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 19 | CAN version and terminator (ACT:215, ACT:397, D83) | Meter, USB-CAN | Read H-L; read version; try 5 Mbit | Version known; about 240 ohm means terminator | Set bus speed in firmware (D83) |
| 20 | Input capacitance at least 120 uF effective, 30 mohm ESR model (D88, R4:494) | LCR with DC bias | Measure at power connector, disabled | At least 120 uF | One ripple can per outlet; rederive precharge (D88) |
| 21 | Twelve motors within 4 mF, 0.48 A standby (R4:72, R4:494) | Ammeter | Standby at 24-42 V | Under 333 uF each | Rederive precharge (D85) |

## 5. One leg

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 22 | Lead at 1.0 m, 40 A peak: 1.30 V drop, about 1.8 V overshoot, 22 kHz (D86, D78) | Scope, current probe | Step on the longest fitted lead | At most 1.30 V and 1.8 V; rail under 60 V (D34) | Shorten lead; 0.4 m gives 1.24 V (D86) |
| 23 | 40 A harness: wire 80 C, 52 W per metre pair (D86); XT30 at most 85 K at 21 A (D71) | Thermocouples | 21 A hold; 40 A bursts | Within; fuse holds | Design change needed |
| 24 | Per-can ripple at most 1.00; 86% braking duty (R4:494, DEC:100) | Current probe | Walk and brake | At most 1.00 | Per-outlet can (D88) |
| 25 | Plug service: 0.80 mm, 12-34 N, pullers, keeper (REP:167, REP:244, REP:387, REP:393) | Force gauge | Pull every leg plug in service pose | All pass | Design change needed |
| 26 | Clip 20 N factored; gland 0.20 mm compression (DF:55, DF:40) | Force, feeler gauges | Pull clips; fit glands | 20 N; 0.20 mm | Reprint; design change |
| 27 | Knee 6001-2RS safe at 1x, factor 1.75 (ST:77); thigh 250 N, 150 N, 1.03 kN, doubled, 15 MPa (DF:58) | Load frame, dial | Load; read play | No set or play | 6201 bearings (ST:77); thigh redesign |

## 6. Whole robot

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 28 | Pack gates, detent, door retain; 135-140 mm path; 0.25 mm relief, 0.167 mm at 6 g (Q:13, REP:47, REP:110, DF:49) | Real packs, feeler | Gauge rails; slide packs | Capture holds; relief at least 0.167 mm | Reprint receiver |
| 29 | Crown prints seam-down, no roof supports (`tinfox/solidcraft/scratch/delegate/sensor-bay/report-4.md:7`); spine twist 0.261 degrees at 33.8 N*m (DF:46) | Printer, dial | Print; twist | Sound roof; at most 0.261 degrees | Inside supports (same line); else design change |
| 30 | Wire temperature at 72 A steady (D50); body air at most 55 C (D75); pack heat (D21) | Thermocouples | Full-load walk | Air under 55 C; main-wire jacket below 74 C where it touches PETG-CF parts and 100 C at ASA parts (heat-deflection limits, solidcraft/scratch/topD/harness_materials.md), and within the wire's insulation rating | F_ORIN reopens (D75) |
| 31 | Twelve-actuator arm within 497 ms (R4:147) | Scope | Arm from pack | Within | Outlet cans (D88) |

## Equipment

Bench supply 60 V, current limit; electronic load; scope with current probe; LCR meter with DC bias; thermocouples; freezer, heat gun; USB-CAN adapter; PD analyzer; force and feeler gauges; vise; real M18 packs.


## Body v8 parts (scratch/body_form/v8/NOTES.md, electronics/COMPUTE.md)

| # | Test (assumption) | Equipment | Procedure | Pass | On fail |
|---|---|---|---|---|---|
| 32 | Orange Pi Zero 3W hole pattern, USB-C port positions, CSI connector type, cooler height (COMPUTE.md, reported values) | Calipers | Measure the board in hand | Matches the head mount and cable routes | Adjust head mount (one printed part) |
| 33 | Orange Pi cooler fan curve: 1.4 L/s at 20 Pa assumed (cooling_head.json) | Anemometer, head shell | Run at full load in the closed head at 35 C air | Board below throttle; head inlet and outlet as sized | Enlarge the hatch inlet |
| 34 | L2 air limit 50 C assumed; L2 base gap is the head outlet | Thermocouple | L2 and Orange Pi at full load, head closed | L2 within its 50 C operating limit | Enlarge the outlet annulus |
| 35 | Purchased masses: L2 230 g, camera 30 g, Orange Pi with cooler 35 g (head module 775 g) | Scale | Weigh | Within 10 % | Re-run head CoG and strike check |
| 36 | IMX219 stereo pair on the A733 with the community driver at 2 x 1280 x 720 (COMPUTE.md) | Orange Pi, camera, 0.1 m ribbons | Stream both cameras | Both streams 30 fps or more | Custom stereo board or Jetson |

## No designed fallback

- Test 16: D14 has no second route; L6 rejected a second cable and a PD chip.
- Tests 1, 4, 8, 17, 23, 25: design change only.
