# Motor core power switches: circuit simulations checked against outside references

The motor core board (`pdn`) has seven power transistors, all HYG015N10NS1TA (100 V, 1.2 mΩ, TOLL package) [R1]:

- `Q_ID_1`–`3`, the ideal diode between the battery (VBAT_RAW) and the protected rail (VBAT_PROT), driven by an
  LM5050-1 controller;
- `Q_HS_1`–`3`, the main switch between VBAT_PROT and the motor rail (VBUS_MOTOR), driven by a TPS48111-Q1, which
  also trips at 177–242 A through the 0.2 mΩ shunt `R_SHUNT`;
- `Q_CHOP`, the brake chopper, driven by an LM2903B comparator and a UCC27517 gate driver.

This report covers three transient events, simulated in ngspice 45.2:

- Sim 2: the ideal diode recovering when braking turns into motoring;
- Sim 4: the main switch turning off at the overcurrent trip or at E-stop;
- a cross-check of the brake chopper's turn-off overshoot, for which the design records 77.9 V [R11].

Each model is first compared with an outside reference: the maker's own simulation model run unchanged, a
datasheet figure, or a closed-form bound. Our own files (the netlist, earlier scripts and decisions) are cited
as ours and treated as claims to check. Each simulation has an inputs table in `inputs/`. Its columns are name,
value, unit, source, kind and confidence. The kind is one of vendor-model, datasheet, measured, physics,
our-estimate or our-limit. Each result sits beside a hand estimate that does not use the SPICE model. The bench
predictions are in `electronics/reviews/readiness/BRINGUP-pdn.md`. `README.md` gives the commands.

The transistor ratings used here are the maker's: VDSS 100 V, Tj 175 °C, single-pulse avalanche energy EAS
718 mJ, RθJC 0.35 K/W [R1]. Limits described as "ours" are this project's design choices.

## 1. HYG015N10NS1TA transistor model

**Purpose.** The maker publishes no simulation model for this transistor. The project had two hand-set models:
one in `layout/pdn/brake_edge.py` (decision P55) and a three-transistor lump in `pdn/sim.py` [R11, R13].

**Method.** `hyg015.py` builds a subcircuit from the datasheet [R1]:

- The channel is ngspice's VDMOS model: a square law, Id = Kp/2 × (VGS − Vth)² in saturation, with a scaled linear
  region. Four parameters are solved together. They meet the Fig. 5 output curves at VGS 5 V and 6 V, and RDS(on)
  1.2 mΩ at 10 V and 100 A.
- The body diode is fitted to Fig. 8 at 25 °C. Its temperature coefficient comes from the 175 °C curve.
- The gate-drain and drain-source capacitances follow Fig. 9 point by point. Each is written as a charge function,
  as in Infineon's own models: a voltage source equal to the charge divided by a fixed 1 nF capacitor. Above 30 V,
  where Fig. 9 ends, they follow a square-root law; this part is an estimate. Below zero gate-drain voltage, Cgd
  ramps to 7 nF so that the Fig. 10 gate charge (Qgd 50 nC) is met.
- Package inductances are those of Infineon's TOLL models: 0.1 nH drain, 2.7 nH gate, 0.5 nH source [R3].

The datasheet disagrees with itself near the threshold. Fig. 5's output curves need a threshold of 3.21 V and a
steep transfer slope, Kp 206 A/V². With that slope, Fig. 10's 5.0 V plateau at 100 A needs a threshold of 3.99 V.
Two variants are carried: `fig5` (3.21 V) and `fig10` (3.99 V). A third reading takes the Fig. 10 plateau with the
3 V typical threshold from the table; it gives Kp 50 A/V², four times shallower. The transfer slope sets how
fast current falls at turn-off, and it decides the overshoots in sections 5 and 6.

**Validation.** `validate_hyg015.py` compares four models with the HYG015 datasheet [R1]: the two variants,
Infineon's IPT015N10N5 model [R3] (a 100 V, 1.5 mΩ TOLL part whose datasheet [R2] it reproduces), and the
`brake_edge.py` model.

| Check against the HYG015 datasheet [R1] | `fig5` | `fig10` | IPT015N10N5 | `brake_edge.py` |
|---|---|---|---|---|
| RDS(on) at 10 V, 100 A (sheet 1.2 mΩ, p.2) | 1.20 mΩ | 1.20 mΩ | 1.30 mΩ | 4.23 mΩ |
| Fig. 5 output curves, worst error | 13 % | 68 % | 23 % | 81 % |
| Fig. 8 body diode at 25 °C, worst error up to 300 A | 28 mV | 28 mV | 35 mV | 244 mV |
| Fig. 9 Crss, 2.5–25 V | within 1 % | within 1 % | −19 to +29 % | −28 to −77 % |
| Fig. 9 Coss, 0–30 V | within 10 % | within 10 % | −3 to −22 % | up to +154 % |
| Fig. 10 plateau (sheet 5.0 V) | 4.23 V | 5.02 V | 4.37 V | 5.01 V |
| Fig. 10 gate charge at 10 V (sheet 205 nC) | 208 nC | 208 nC | 172 nC | 154 nC |

![HYG015 validation](plots/hyg015-validation.png)

*Figure 1. HYG015N10NS1TA models against points read from its datasheet [R1] (black): output curves (Fig. 5),
body diode (Fig. 8), capacitances (Fig. 9) and gate charge (Fig. 10), with a table of the summary checks. Lines are
ngspice runs of the `fig5` and `fig10` variants, Infineon's IPT015N10N5_L1 [R3] and the `brake_edge.py` model.*

The datasheet's switching times (tr 110 ns, tf 135 ns at RG 4 Ω) are not reproduced and not used. They conflict
with the same datasheet's Qgd: 50 nC moved by the 1.3 A that a 4 Ω gate allows at the plateau takes about
40–55 ns. Every model gives 21–45 ns.

**Limitations.** Above 30 V the capacitances are extrapolated. The model has no avalanche breakdown: a result
above 100 V means the real part avalanches. The transfer slope near the plateau is uncertain by a factor of four.

## 2. TI vendor models

**Purpose.** Each TI model must load in ngspice and behave as TI's datasheet states before a simulation depends
on it. The models run unchanged; `fetch_vendor.py` checks their SHA-256 hashes [R5, R7, R9].

**Validation.** `validate_vendor.py` sets up each datasheet's test condition.

| Model and test | Datasheet | Model |
|---|---|---|
| LM5050-1 gate charge current, 47 nF, VIN 12 V [R4 p.5, Fig. 11] | 32 µA typ (20–41); Fig. 11 slope about 27 µA | 31.8 µA |
| LM5050-1 gate level above VIN [R4 p.5] | 12 V typ (9–14) | 11.8 V |
| LM5050-1 reverse turn-off, 47 nF [R4 p.6, Fig. 12] | 180 ns typ, 350 max | 179 ns |
| LM5050-1 reverse threshold VSD(REV) [R4 p.5] | −28 mV typ (−41 to −16) | −37 mV |
| LM5050-1 with SUM40N15-38, drop at 2–5 A [R4 Fig. 20, read] | 55–155 mV | 57–142 mV |
| UCC27517 rise / fall / delay, 1.8 nF, 12 V [R6 section 8.6] | 8 / 7 / 13 ns typ | 7.1 / 5.6 / 12.1 ns |
| LM2903B delay, 5 mV overdrive [R8 section 5.7] | 1000 ns typ | 1002 ns |
| LM2903B delay, TTL step [R8 section 5.7] | 300 ns typ | 1001 ns |

![Vendor validation](plots/vendor-validation.png)

*Figure 2. TI models at their datasheet test conditions. From left: LM5050-1 gate charge into 47 nF, with points
read from Fig. 11 of [R4]; LM5050-1 reverse turn-off (dashed line at the 180 ns typical); LM5050-1 regulating with
TI's SUM40N15-38 example transistor (squares read from Fig. 20 of [R4]); UCC27517 output into 1.8 nF.*

**Limitations.**

- TI's LM5050-1 model holds the charge-pump current at the 32 µA typical, with no temperature or supply
  dependence. For the 20 µA minimum, Sim 2 uses a generated copy in which only that value changes.
- TI's LM2903B model has a fixed 1 µs internal delay, so it is slow for large overdrives. This shifts the brake
  chopper's edges in time but does not change its overshoot (section 6).
- Both TI models refer some internal sources to the global ground node, so their ground pin must be the
  circuit's node 0.

## 3. TPS48111-Q1 behavioural model

**Purpose.** TI's model of the main-switch controller is encrypted. Sim 4 needs its gate stage and trip levels.

**Method.** `tps48111.py` models the gate stage from the datasheet [R10, section 6.5]. PU sources up to 3.75 A from
BST. PD sinks to SRC through R(PD), 0.69 Ω typical and 1.34 Ω maximum, with a 4 A peak. Trip levels follow the
datasheet's equations 11 and 6: V(SNS_SCP) = I(ISCP) × (R_ISCP + 464 Ω) and V(SNS_WRN) = 11.9 × R_SET / R_IWRN.
The overcurrent timer charges CTMR at 73–91 µA to 1.112–1.3 V after a 25–30 µs detection time.

**Validation** against datasheet numbers that were not used to build it [R10, sections 6.5 and 6.6]:

| Quantity | Datasheet | Model |
|---|---|---|
| Short-circuit threshold, R_ISCP 2.1 kΩ | 35 / 40 / 45 mV | 40.0 mV |
| Short-circuit threshold, R_ISCP 750 Ω | 19 mV typ | 18.9 mV |
| Overcurrent threshold, R_IWRN 39.7 kΩ | 29.2 / 30.6 / 31.5 mV | 30.0 mV |
| Overcurrent threshold, R_IWRN 120 kΩ | 8 / 10 / 12 mV | 9.9 mV |
| Overcurrent delay, CTMR 22 nF | 370 µs typ | 347 µs (294–422 over the tolerances) |
| PD pulling 47 nF from 12 V to 1 V | within tSC 1.16 typ / 1.6 max µs | 142 ns at 0.69 Ω, 185 ns at 1.34 Ω |

The board uses R_HS_ISCP 2.2 kΩ and R_SHUNT 0.2 mΩ with 1 % resistors, so the fast trip falls at 177–242 A.
This agrees with decision P51 [R12].

**Limitations.** The delays come from datasheet numbers alone; no waveform validates them. PU is modelled as a
3.2 Ω source (12 V over the 3.75 A peak), which is an estimate. In Sim 4 each gate has its own 22 Ω resistor, so
R(PD) moves the result by less than 4 V.

## 4. Sim 2: ideal diode recovering when braking turns into motoring

**Purpose.** While the motors return energy, VBAT_PROT rises above the battery and the LM5050-1 turns
`Q_ID_1`–`3` off within 180 ns. When the motors draw again, VBAT_PROT falls below the battery. The motor current
then flows through the three body diodes until the LM5050-1's charge pump has charged three gates past threshold.
The charge pump gives 32 µA typical and 20 µA minimum [R4]. Sim 2 measures how long this takes, the heat it leaves
in each transistor, and whether that heat is safe once and when repeated with the gait.

**Method.** `sim2_reversal.py` runs TI's LM5050-1 model with three HYG015 transistors, the 10 Ω gate resistors, the
board's VS filter, battery, rail capacitors and an ideal brake clamp. The motor current steps from −15 A to +60 A
or +100 A within 100 µs. The event lasts until VBAT_RAW − VBAT_PROT falls below 0.1 V, when the channels carry the
current. The cases are:

- the `fig5` and `fig10` models;
- a threshold spread of 2.0 / 4.0 / 4.0 V, the datasheet minimum and maximum, so that one part conducts first;
- Infineon's IPT015N10N5 model as a cross-check.

Inputs and their sources: `inputs/sim2-inputs.csv`.

**Independent bound.** This uses datasheet numbers alone. Near zero VDS each gate holds 19 nF, the Fig. 10 slope
above the plateau [R1]. One transistor carries a third of 100 A at VDS 0.25 V once VGS reaches 5.8 V: Fig. 5's
5 V curve, moved by 0.8 V to reach the 4 V maximum threshold. The gate therefore needs at most
3 × 19 nF × 5.8 V / 20 µA = 16.5 ms, or 10.3 ms at 32 µA. The energy is at most VSD × I × t, with VSD from Fig. 8.

**Results.**

| Case | Event (bound) | Busiest transistor's energy (bound) | Single-event rise |
|---|---|---|---|
| `fig5`, 32 µA, 60 A | 6.1 ms (10.3) | 0.081 J (0.154) | 2.7 K |
| `fig5`, 20 µA, 100 A | 11.4 ms (16.5) | 0.240 J (0.423) | 5.4 K |
| `fig10`, 20 µA, 100 A | 13.6 ms (16.5) | 0.297 J (0.423) | 5.7 K |
| threshold spread, 20 µA, 100 A | 12.3 ms (16.5) | 0.360 J (1.269 if one part takes all) | 7.5 K |
| IPT015N10N5, 20 µA, 100 A | 9.8 ms (16.5) | 0.212 J (0.423) | 5.4 K |

Every case falls inside its bound. During the event the rail sags by the body-diode drop: 0.76 V at 60 A and
0.78 V at 100 A. The single-event rise is the event's mean
power times the Fig. 4 thermal impedance at the event length [R1]. It is at most 7.5 K above the case temperature;
the junction is rated to 175 °C.

![Sim 2](plots/sim2-reversal.png)

*Figure 3. Sim 2 at 100 A. From left: gate voltage of `Q_ID_1`, the drop VBAT_RAW − VBAT_PROT, and the current in
`Q_ID_1`, after the motors start drawing at time zero. Solid lines at 32 µA charge current, dashed at 20 µA. In
the threshold-spread case at 20 µA the 2 V part takes 0.36 J of the three transistors' 0.64 J.*

**Repetition.** If every foot strike reverses the rail current, Tinfox makes 2–10 reversals per second. This rate
is our estimate; the repository has no gait data. The die cools between events 100–500 ms apart, so the peak rise
above the case stays at 7.6 K even at 10 per second. The pulse-train superposition follows [R16]. The mean power
accumulates in the heatsink instead. In the worst case, 0.36 J ten times a second adds 3.6 W to one transistor
(100 A, 20 µA, threshold spread). At 60 A, 32 µA and 2 per second the addition is 0.16 W. For comparison, each
transistor's conduction loss at 60 A continuous is about 0.7 W.

**Verdict.** A single reversal is safe by a wide margin. Repetition adds 0.2–3.6 W to one transistor's heat.
`layout/pdn/overload_transient.py` does not include it. No board change is indicated. The deciding inputs are the
reversal rate and current. If gait data shows frequent full-current reversals, the cheapest remedy is an
ideal-diode controller with a larger gate-charge current.

**Limitations.** The brake is idealised as a stiff clamp at 1.0187 × battery. The battery and motor current are our
estimates. TI's model has no temperature dependence in the charge pump.

## 5. Sim 4: the main switch turning off at the trip and at E-stop

**Purpose.** At the fast trip the TPS48111-Q1 pulls HS_GATE_COMMON to VBUS_MOTOR through PD, and each of
`Q_HS_1`–`3` follows through its own 22 Ω resistor. E-stop drives the controller's INP low and causes the same
turn-off, after a different delay. Sim 4 measures how current and energy divide between the three transistors,
the drain-source peak and any gate ringing.

**Method.** `sim4_turnoff.py` places the battery (15 mΩ, 1.5 µH) and VBAT_RAW, with the TVS clamp as `sim.py`
models it [R13]. Next come `Q_ID_1`–`3` (on), the VBAT_PROT capacitors, R_SHUNT and the commutation-loop
inductance, followed by the three transistors and D_VBUS_NEG. The core links (0.35 µH) feed the motor rail, which
carries the load current. The commutation loop runs from C_PROT_1–4 through R_SHUNT, the transistors and
D_VBUS_NEG, back through ground. Its inductance has not been extracted from the copper, so it is swept over
5, 15 and 30 nH. That range comes from the brake loop's estimates on the same board: 10 nH copper, 27.1 nH routed
[R11]. The cases are:

- currents of 177 A and 242 A (trip) and 60 A (E-stop);
- matched thresholds, and thresholds of 2.0 / 4.0 / 4.0 V with 0 / 0.5 / 2 nH of extra source inductance;
- R(PD) 0.69 Ω and 1.34 Ω;
- D_VBUS_NEG capacitance halved and doubled about the second maker's 800 pF at 4 V [R15]; the fitted maker
  publishes no figure [R14].

Infineon's model is run once at 242 A and 15 nH. Inputs: `inputs/sim4-inputs.csv`.

**Independent bound.** The hand estimate uses only datasheet charges [R1]:

- Each gate discharges at Ig = Vpl / (22 + 1.3 + 3 R(PD)), where Vpl = Vth + √(2 Id / Kp) is the plateau voltage
  and Id = I/3.
- The voltage rises in t_v = Qgd / Ig, with Qgd 50 nC.
- The current falls in t_i = Cgs (Vpl − Vth) / Ig, with Cgs 12 nF.
- The peak is VBAT_PROT + 1 V + L × I / t_i, where L is the loop inductance.
- The estimate is evaluated at both datasheet slopes, Kp 50 A/V² and 206 A/V².

**Results.**

| Current, loop | Matched thresholds: peak VDS | Spread thresholds: peak VDS | Hand estimate, Kp 50 / 206 | Busiest transistor's energy, spread |
|---|---|---|---|---|
| 60 A, 15 nH | 84.8 V | 74.3 V | 69.5 / 80.3 V | 0.34 mJ |
| 60 A, 30 nH | 101.2 V | 84.1 V | 80.0 / 101.7 V | 0.37 mJ |
| 177 A, 15 nH | 104.2 V | 82.9 V | 76.9 / 95.5 V | 1.5 mJ |
| 177 A, 30 nH | 137.1 V | 102.6 V | 96.8 / 134.0 V | 1.8 mJ |
| 242 A, 5 nH | 79.5 V | 68.9 V | 64.1 / 71.3 V | 1.9 mJ |
| 242 A, 15 nH | 111.9 V | 86.4 V | 80.1 / 101.9 V | 2.3 mJ |
| 242 A, 30 nH | 151.1 V | 110.3 V | 104.1 / 147.7 V | 2.8 mJ |

- **Sharing.** With matched thresholds each transistor takes 0.3–0.8 mJ. With the spread, the 2 V part carries the
  whole 242 A for about 0.3 µs before the voltage rises and takes 2.8 mJ. That gives a 5 K rise. The 10 µs line of
  the safe operating area allows 610 A at 60 V (Fig. 3 [R1]). No gate comes back above threshold: the largest excursion is 0.06 V below it, except 0.42 V
  above an assumed 3 V threshold in Infineon's run.
- **R(PD) and diode capacitance** change the peak by less than 4 V.
- **Infineon's model** at 242 A and 15 nH gives 80.8 V, close to the Kp 50 hand estimate. The HYG015 model gives
  111.9 V, close to the Kp 206 estimate. The hand estimate follows each model's slope, which identifies the
  transfer slope as the cause of the difference. Infineon's run began 8 % above the set current because the
  battery loop was still ringing at the start; its VBAT_PROT peak is not used.
- **Gate resistor.** The cheapest change is to raise `R_HS_G1`–`3`, which uses the same footprint. At 15 nH,
  33 Ω gives 99.2 V and 47 Ω gives 89.7 V at 242 A (85.0 V at 177 A). At 30 nH, 47 Ω still gives 114.5 V.
  Energy per transistor rises to about 1 mJ. `results/sim4-gate-resistor.json` holds these runs.

![Sim 4](plots/sim4-turnoff.png)

*Figure 4. Sim 4 at the 242 A trip with thresholds of 2.0 / 4.0 / 4.0 V. From left: drain currents (the 2 V part
carries the whole current before turning off last), `Q_HS_1`'s drain-source voltage at the die for loops of 5, 15
and 30 nH (line at the 100 V rating), and the gate voltage of the 2.0 V transistor.*

**Verdict.** Energy and current are far inside the ratings. The voltage depends on two inputs that are not yet
known: the loop inductance and the transfer slope. With the datasheet's Fig. 5 slope, matched thresholds and a
loop above about 12 nH, the peak exceeds 100 V at the trip. The transistor then avalanches. The energy it absorbs,
½ L I² × BV / (BV − V), is a few millijoules against the 718 mJ rating. The TPS48111-Q1's CS− and VS pins are
rated 100 V to SRC [R10, section 6.1], and CS− sits at the drain side of the shunt. No board change is made
before the loop is measured. The bench step below measures it. If it exceeds about 12 nH, fit 47 Ω gate
resistors, after re-running `pdn/sim.py`'s hard-short heating check with them.

**Limitations.** A hard short is not covered. There the current keeps rising during the trip delay, and `sim.py`
reports up to 669 A at turn-off. At that current the overshoot would be larger than any case here, so the hard
short is the first case to repeat once the loop is known. The voltage spike at the controller pins themselves,
through the Kelvin traces, is not modelled.

## 6. Brake chopper turn-off: cross-check of the 77.9 V result

**Purpose.** Decision P55 accepted `Q_CHOP` as the HYG015 with a 20 Ω gate resistor and a 10 Ω + 1 nF snubber. That
decision rested on `brake_edge.py`: 77.9 V at the 27.1 nH routed-loop estimate. The design's margin rule (ours)
requires the peak × 1.2 to stay below 100 V [R11].

**Method.** `sim_brake.py` first re-runs `brake_edge.py`'s netlist unchanged (row A). It then replaces one part at a
time, so that each change in the peak has one cause:

- B: the datasheet HYG015 model in place of the hand-set one;
- C: TI's UCC27517 model in place of the ideal 14.3 V step;
- D: the freewheel diode's capacitance from the only published figure for this part number, 800 pF at 4 V [R15],
  in place of 400 pF;
- E: CHOP_N from a run of TI's LM2903B with the 10 kΩ pull-up. The two TI models do not start together in one
  circuit, so the comparator runs first.

Each row runs at the 27.1 nH loop and at 0.7, 0.5 and 0.3 times that value. TI's models need their ground on node 0, so the source pin is
the reference node and the loop inductance sits in the ground return. Renaming the nodes leaves row A at 77.9 V.
Inputs: `inputs/brake-inputs.csv`.

**Independent bound.** The hand estimate uses the current-fall time from the gate charge, as in Sim 4. The overshoot
above the rail plus the diode drop is L × I / t_i. The ring frequency is 1 / (2π √(L × C)), where C is `Q_CHOP`'s
output capacitance at 61.4 V (3.2 nF) plus the 1 nF snubber capacitor.

**Results** at 29.3 A:

| Loop | A (P55 model) | B (HYG015 datasheet model) | E (TI driver, diode, comparator) | Hand estimate, Kp 50 / 206 | Ring, model (hand) |
|---|---|---|---|---|---|
| 27.1 nH | 77.9 V | 87.5 V | 87.3 V | 72.3 / 82.1 V | 15.1 MHz (14.9) |
| 19.0 nH | 74.1 V | 81.5 V | 81.3 V | 69.3 / 76.2 V | 19.1 MHz (17.8) |
| 13.6 nH | 71.4 V | 77.2 V | 77.0 V | 67.3 / 72.2 V | 23.0 MHz (21.0) |
| 8.1 nH | 68.5 V | 72.5 V | no solution | 65.4 / 68.3 V | too damped to count (27.2) |

![Brake cross-check](plots/brake-crosscheck.png)

*Figure 5. Brake chopper turn-off at 29.3 A (the panel title rounds to 29.4). Left: `Q_CHOP`'s drain-source voltage at
its pins, at the 27.1 nH loop, for rows A to E. Right:
peak against loop inductance, with the hand estimates at both transfer slopes, a red line at the 100 V rating and a
dotted line at P55's 77.9 V.*

The two models disagree because of the transistor alone. Rows B to E agree within 0.3 V, so TI's driver and
comparator models and the diode capacitance change nothing. Replacing the transistor adds 9.6 V. The
`brake_edge.py` transistor carries 66–81 % less current than Fig. 5 near threshold. Its current therefore falls
more slowly, and L di/dt is smaller. The hand estimates show the same ordering.

At the freewheel diode, the reverse peak at turn-on rises from 101.7 V to 112.0 V at 27.1 nH. The part is rated
150 V.

**Verdict.** With the datasheet model, 87.5 V × 1.2 = 105 V at the 27.1 nH routed estimate. That exceeds P55's
margin rule, though not the 100 V rating. At 19 nH or less the rule holds (81.5 × 1.2 = 97.8 V). The deciding
inputs are again the loop inductance and the transfer slope, and the bench measures the loop (below). If the loop
proves long, the cheapest response is a larger `R_CHOP_G`, re-checked for heat. No board change is made now.

**Limitations.** TI's models fail to start in some runs under every solver setting tried. These runs are recorded
as "no solution" in `results/brake-crosscheck.json`. The diode-capacitance figure comes from a second maker.

## 7. The main-switch check in `pdn/sim.py`

`pdn/sim.py` models the three main transistors as one lumped device. In its netlist (lines 104–106) the lump
carries a snubber across drain and source, `RSN d sn 2` and `CSN sn s 1n` (2 Ω and 1 nF). The board has no such
part: HS_DRAIN_NODE connects only to `Q_HS_1`–`3` and R_SHUNT [R12]. A copy of the hard-short section with the two
lines removed gives these results:

| `sim.py` hard-short check | With snubber | Without |
|---|---|---|
| Worst transistor voltage (our limit 90 V) | 69.59 V | 69.46 V |
| Worst transistor heat rise (our limit 57 K) | 13.92 K | 13.8 K |
| Worst shunt current | 668.6 A | 668.6 A |
| Worst VBAT_PROT overshoot | 63.55 V | 63.55 V |

The snubber should be removed from `sim.py` so that the netlist matches the board, but it does not explain the
gap from Sim 4's 104–151 V. That gap comes from the lumped transistor's shallow slope (Kp 150 A/V² for three,
50 per transistor, the Fig. 10 reading), as in sections 5 and 6, and from the loop modelling. `sim.py` has a 10 nH
shunt inductance with a 5 Ω resistor in parallel and no other loop inductance. `sim.py` itself was not edited.

## 8. Bench predictions

The bring-up plan, `electronics/reviews/readiness/BRINGUP-pdn.md`, records each prediction with its measurement
method:

- **Step 4, ideal-diode recovery.** Push VBAT_PROT above the battery with the second supply, load the rail with
  about 2 A, then remove the supply. The `Q_ID` gate rises from 1 V to 3 V above VBAT_RAW at 0.37–0.82 V/ms.
  The channel takes the current 3.9–10.4 ms later. A ramp outside 0.33–0.9 V/ms shows the model wrong.
- **Step 4, brake turn-off at 40 V** (about 19 A through 2.2 Ω). The peak is 52.6–63.8 V for loops of 13.6–27.1 nH,
  ringing at 14–20 MHz. The loop follows from L = 1 / ((2π f)² × 4.2 nF). A peak above 66 V or a ring outside
  12–30 MHz shows the model wrong.
- **Step 7, main switch at a 20 A E-stop.** The overshoot above VBAT_PROT is about 4, 7 and 11 V for loops of 5,
  15 and 30 nH, ringing at 66, 40 and 29 MHz. That ring assumes about 1 nF on VBUS_MOTOR, our estimate. Above about
  12 nH, act on section 5's verdict. An overshoot above 15 V or a ring outside 20–80 MHz shows the model wrong.

## 9. What remains unvalidated

- No result here has been measured on the board.
- Neither commutation-loop inductance has been extracted from the copper. Both decide an overshoot.
- The HYG015's transfer slope near the plateau: its datasheet supports values from 50 to 206 A/V².
- The TPS48111-Q1's delays and PU stage come from datasheet numbers only.
- The hard short at up to 669 A has no simulation with these models.
- Sim 7, the TPS2490 precharge with TI's model, was not run. Only `pdn/sim.py`'s analytical model checks the
  precharge.

## References

- [R1] Huayi, HYG015N10NS1TA datasheet V1.0. https://datasheet.lcsc.com/datasheet/pdf/70adae2f0aecbb595bf9bb7d68a56173.pdf (SHA-256 e77f27e63adbb300…).
- [R2] Infineon, IPT015N10N5 datasheet Rev. 2.4, 2023-05-04. https://www.infineon.com/part/IPT015N10N5 (SHA-256 2f4a45447ae543c9…).
- [R3] Infineon, OptiMOS 100 V N-channel SPICE models, `OptiMOS5_100V_Spice.lib`, model `IPT015N10N5_L1`. https://www.infineon.com/assets/row/public/documents/24/50/infineon-optimos-power-mosfet-spice-100-v-n-channel-simulationmodels-en.zip (file SHA-256 1fd66eb6ea7385f2…).
- [R4] Texas Instruments, LM5050-1 datasheet SNVS629F, December 2019. https://www.ti.com/lit/ds/symlink/lm5050-1.pdf (SHA-256 00307f8047d1baa2…).
- [R5] Texas Instruments, LM5050-1 PSpice model SNVM010: `LM5050-1.LIB` (SHA-256 3b1282f19a01c53a…) and `lm5050_Example.lib` (c4c56be2340d018a…). https://www.ti.com/lit/zip/SNVM010
- [R6] Texas Instruments, UCC27517 datasheet SLUSAY4D, December 2014. https://www.ti.com/lit/ds/symlink/ucc27517.pdf (SHA-256 6b7b8c088746010d…).
- [R7] Texas Instruments, UCC27517 PSpice model SLUM491, `UCC27517_TRANS.LIB` (SHA-256 de6eb16646d140c6…). https://www.ti.com/lit/zip/SLUM491
- [R8] Texas Instruments, LM2903B datasheet SLCS005AH, April 2025. https://www.ti.com/lit/ds/symlink/lm2903b.pdf (SHA-256 74258554e577e516…).
- [R9] Texas Instruments, LM2903B PSpice model SLCJ011, `lm2903b.lib` (SHA-256 2b679067d9b67ab5…). https://www.ti.com/lit/zip/SLCJ011
- [R10] Texas Instruments, TPS4811-Q1 datasheet SLUSEE5E, April 2026. https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf (SHA-256 3cfe41fef1407b85…).
- [R11] Ours: `electronics/layout/pdn/brake_edge.py`, `electronics/tools/out/pdn/brake-edge.json`, and decision P55 in `electronics/pdn/DECISIONS.md`.
- [R12] Ours: `electronics/pdn/DECISIONS.md` (P51: three transistors per stage, 60 A rail budget), `electronics/pdn/netlist.csv` and `parts.csv` (fitted values).
- [R13] Ours: `electronics/pdn/sim.py` (battery 15–60 mΩ and 0.5–1.5 µH, line 125; TVS clamp, line 99; main-switch model, lines 74 and 104–106).
- [R14] Shandong Baocheng, MBRB30100CT–MBRB30200CT datasheet (the fitted maker of D_VBUS_NEG and D_BRAKE_FREEWHEEL). https://datasheet.lcsc.com/datasheet/pdf/f536c8bfadfff1fca0f870cf94ab0dd0.pdf (SHA-256 fe223fc2989c1868…).
- [R15] MBR30150CT / MBRF30150CT / MBRB30150CT technical data, Revision 0, 2015-03-05 (second maker; the only capacitance figure found for this part number). https://www.qdatasheet.com/pdf-view/MBR30150CT-FS.pdf (SHA-256 6d93518c36f1d9bb…).
- [R16] onsemi, application note AN569/D, "Transient Thermal Resistance — General Data and Its Use" (pulse-train superposition in `hyg015.repeated_rise`).

Full hashes are in `refs.py` and `inputs/vendor-manifest.json`.
