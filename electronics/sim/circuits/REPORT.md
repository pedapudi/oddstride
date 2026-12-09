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
- a cross-check of the brake chopper's turn-off overshoot, for which the design records 77.9 V [R11];
- the two commutation loops' inductance, extracted from the routed copper (section 10), and the main switch's gate
  resistors chosen from it (section 11, now 120 Ω).
- the slew at the TPS48111-Q1's drain-side pins during that turn-off, and the filter added for it (section 12);
- Sim 7: the precharge, `U_PCH_LIMIT` TPS2490 and `Q_PCH` IPB017N10N5LF, with TI's and Infineon's models (section 13).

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
on it. `fetch_vendor.py` checks the files' SHA-256 hashes [R5, R7, R9]. The models run unchanged in content; the
only change is the syntax of the TABLE sources (below).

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

**TABLE sources.** PSpice interpolates a TABLE linearly between its points and holds the end values; ngspice's
own TABLE rounds the corners (section 13). TI's LM5050-1 model has three TABLE sources (the bias currents of the
IN, OUT and VS pins) and its UCC27517 model four (the output-stage resistances and the two currents that set the
propagation delay, all functions of VDD). `fetch_vendor.py` writes `LM5050-1_pwl.LIB` and `UCC27517_TRANS_pwl.LIB`
with each TABLE as a B source `pwl()` over TI's points, input clamped to the first and last point, which is the
PSpice reading; the circuit sims run these copies. In TI's file, `G_U3_G1` lacks one `(` before `6,58m`; ngspice
and the translation both read the point as (6 V, 58 mA). Swept point by point, ngspice's TABLE differs from the
exact form only near the corners:

- LM5050-1: at most 7.7 µA, at the 11 V step of the IN current; identical to four digits at 12–58.8 V.
- UCC27517: the delay sources give 1.2 mA and 1.1 mA at zero input, where TI's points give zero; at the 12 V test
  supply the output resistances and delay currents differ by at most 0.4 %, and at the board's 14.3 V not at all.

Re-run with the exact form (2026-12-08), the UCC27517 delay moves from 12.11 to 12.06 ns and the fall time from
5.62 to 5.64 ns; every other value in the table above is unchanged. The LM2903B model has no TABLE source. Its
other PSpice constructs evaluate as PSpice's in ngspice: the IF expressions with `&` and `|` in its OR gates gave
the right output in all 20 input combinations, its voltage-controlled switches with `Von` below `Voff` turn on
below `Von` with the resistance moving smoothly between `Ron` and `Roff`, and its 1 µs delay is a lossless line.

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

**TABLE form.** The results above, and `results/sim2-reversal.json`, come from the run in which ngspice read the
LM5050-1's three TABLE sources with its own TABLE. `sim2_reversal.py` now loads the exact `pwl()` form (section 2).
Re-run with it on 2026-12-08, all twelve HYG015 cases give the same event length within 0.01 ms and the same
energies to the third decimal. The IPT015N10N5 cases move from 5.72 to 5.74 ms (32 µA, 60 A), 6.06 to 6.07 ms
(32 µA, 100 A) and 9.81 to 9.86 ms with 0.212 to 0.213 J (20 µA, 100 A). The IPT015N10N5 case at 20 µA and 60 A
did not finish within 25 minutes under the exact form, so the full script was not completed and the results file
was not rewritten. No verdict changes.

**Limitations.** The brake is idealised as a stiff clamp at 1.0187 × battery. The battery and motor current are our
estimates. TI's model has no temperature dependence in the charge pump.

## 5. Sim 4: the main switch turning off at the trip and at E-stop

**Purpose.** At the fast trip the TPS48111-Q1 pulls HS_GATE_COMMON to VBUS_MOTOR through PD, and each of
`Q_HS_1`–`3` follows through its own gate resistor (22 Ω as first built; 120 Ω since section 11). E-stop drives the controller's INP low and causes the same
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
rated 100 V to SRC [R10, section 6.1], and CS− sits at the drain side of the shunt. This verdict, written at
22 Ω before the loop was extracted, is superseded: section 10 extracts the loop (9.4–22.7 nH, 36 nH upper bound)
and section 11 sets the gate resistors to 120 Ω.

**Limitations.** A hard short is not covered here. There the current keeps rising during the trip delay; `sim.py`
now runs it with the HYG015 model (section 7: 993 A at turn-off with 120 Ω). The voltage spike at the controller pins themselves,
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

| Loop | A (P55 model) | B (HYG015 datasheet model) | E (TI driver, diode, comparator)* | Hand estimate, Kp 50 / 206 | Ring, model (hand) |
|---|---|---|---|---|---|
| 27.1 nH | 77.9 V | 87.5 V | 87.3 V | 72.3 / 82.1 V | 15.1 MHz (14.9) |
| 19.0 nH | 74.1 V | 81.5 V | 81.3 V | 69.3 / 76.2 V | 19.1 MHz (17.8) |
| 13.6 nH | 71.4 V | 77.2 V | 77.0 V | 67.3 / 72.2 V | 23.0 MHz (21.0) |
| 8.1 nH | 68.5 V | 72.5 V | no solution | 65.4 / 68.3 V | too damped to count (27.2) |

\* Row E is from the run in which ngspice read the UCC27517's TABLE sources with its own TABLE
(`results/superseded/brake-crosscheck-ngspice-table.json`). With the exact `pwl()` form (section 2) every run that
starts under both forms gives the same peak within 0.02 V: row C at 8.1 nH (72.51 V) and all 16 entries of
`results/brake-bench.json` at 40 V, row E included. The two forms differ in which runs start. With the exact form,
row E with the `fig5` transistor and rows C and D at 27.1 nH find no solution, while these now start: row C at
19.0 nH, 81.49 V (row B 81.47 V); row D with 4.8 nF at 27.1 nH, 86.88 V; and row E with the `fig10` transistor at
27.1 nH, 91.79 V, against 91.75 V for row B with `fig10` run alone.

![Brake cross-check](plots/brake-crosscheck.png)

*Figure 5. Brake chopper turn-off at 29.3 A (the panel title rounds to 29.4). Left: `Q_CHOP`'s drain-source voltage at
its pins, at the 27.1 nH loop; rows C to E did not start at this loop with the exact `pwl()` form, and the
earlier figure with them is kept in `plots/superseded/brake-crosscheck-ngspice-table.png`. Right:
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

`pdn/sim.py` modelled the three main transistors as one lumped level-1 device (Vto 3 V, Kp 150 A/V²) behind one
gate resistor, with a snubber across drain and source, `RSN d sn 2` and `CSN sn s 1n` (2 Ω and 1 nF). The board has
no such part: HS_DRAIN_NODE connects only to `Q_HS_1`–`3` and R_SHUNT [R12]. Removing the two lines alone changed
the hard-short results by under 0.2 V and 0.2 K.

**Change (2026-12-08).** `sim.py` now uses three `hyg015.py` subcircuits (section 1), each behind its own `R_HS_G`
resistor read from `parts.csv`, and no snubber. Its hard-short check, worst over the 48 battery and short cases
(`pdn/CHANGES.md`):

| `sim.py` hard-short check | Before: lumped, snubber, 22 Ω | Three HYG015, 22 Ω | Three HYG015, 120 Ω (fitted, section 11) |
|---|---|---|---|
| Transistor heat rise, one taking all (our limit 57 K) | 13.92 K | 15.77 K | 25.75 K |
| Shunt current at cut-off (pulse rating 1200 A) | 668.6 A | 733 A | 992.9 A |
| Transistor voltage (our limit 90 V) | 69.59 V | 76.11 V | 68.33 V |
| VBAT_PROT overshoot (our limit 80 V) | 63.55 V | 63.63 V | 66.28 V |

The datasheet model conducts more at a given gate voltage than the lumped one, so the current at cut-off and the
heat rise go up. `sim.py` keeps its loop as a 10 nH shunt inductance with 5 Ω in parallel, which damps the spike, so
its transistor voltage stays below Sim 4's. Sim 4 at the extracted loop (sections 10 and 11) is the voltage check;
`sim.py` is the current and heat check. `verify.py` and `sim.py` pass.

## 8. Bench predictions

The bring-up plan, `electronics/reviews/readiness/BRINGUP-pdn.md`, records each prediction with its measurement
method:

- **Step 4, ideal-diode recovery.** Push VBAT_PROT above the battery with the second supply, load the rail with
  about 2 A, then remove the supply. The `Q_ID` gate rises from 1 V to 3 V above VBAT_RAW at 0.37–0.82 V/ms.
  The channel takes the current 3.9–10.4 ms later. A ramp outside 0.33–0.9 V/ms shows the model wrong.
- **Step 4, brake turn-off at 40 V** (about 19 A through 2.2 Ω). The peak is 52.6–63.8 V for loops of 13.6–27.1 nH,
  ringing at 14–20 MHz. The loop follows from L = 1 / ((2π f)² × 4.2 nF). A peak above 66 V or a ring outside
  12–30 MHz shows the model wrong.
- **Step 7, main switch at a 20 A E-stop, before `C_VBUS_BULK_1`–`3` are fitted** (`sim4_turnoff.py bench`,
  120 Ω, `results/sim4-bench.json`). The overshoot of VDS above VBAT_PROT is 2.5–4.1 V for the 9.4 nH loop,
  3.8–7.1 V for 22.7 nH and 4.9–9.6 V for 36 nH, ringing at 15–17, 9.6–11 and 8.3–9.1 MHz (sometimes damped
  within a cycle); the current falls in 4.6–5.9 µs. The ring gives the loop: L = 1 / ((2π f)² × 10 nF), the 10–12 nF
  the model rings against. An overshoot above 12 V, or a ring below 7 MHz or above 30 MHz, shows the loop or the
  model wrong; above 22.7 nH, re-run `design` at the measured loop.

## 9. What remains unvalidated

- No result here has been measured on the board.
- Both loop inductances are calculated, not measured (section 10). The return width is the least certain input;
  at half the assumed width the main loop reaches 42 nH. The bench step measures it.
- The HYG015's transfer slope near the plateau: its datasheet supports values from 50 to 206 A/V², and the two
  transistor models disagree by up to 20 V at the same loop (section 11).
- The slew at the TPS48111-Q1's drain-side pins (60 V/µs absolute maximum) is bounded only by the drain node's
  573–612 V/µs; the pins' share is not modelled (section 11).
- The TPS48111-Q1's delays and PU stage come from datasheet numbers only.
- `sim.py`'s hard short uses a lumped 10 nH, damped loop: its current and heat are the check, not its voltage.
- The precharge's tolerance corners (section 13) come from a closed form that the TI model checks at typical
  values only. The TPS2490's power-limit tolerance at VPROG 4 V is not in the datasheet; the slowest 58.8 V ramp
  (1.32 s with 47 Ω) and the SOA margin with the recommended 39 Ω (1.18×) both depend on it. A bench measurement of
  the current into a shorted rail from 48 V settles it.
- `Q_PCH`'s case is held at 90 °C; its insulating pad and heatsink are not modelled.
- TI's models fail to start in some brake runs under every solver setting tried, with ngspice's TABLE and with the
  exact `pwl()` form alike, though not in the same runs (section 6). No run that starts under both forms differs.

## 10. Commutation-loop inductance from the copper

**Purpose.** Sections 5, 6 and 8 left both commutation loops unextracted, and the main switch's peak depends on its
loop more than on anything else. `loop_inductance.py` reads the routed board (`tools/out/pdn/pdn.kicad_pcb`) and
gives each loop two figures.

**Method.**

- **Upper bound.** `post.py`'s loop check, unchanged: the loop runs through the pad centres, the return is the
  shortest path through ground copper, and the enclosed area is treated as a circle of round wire, with no image
  currents in the planes. At a 3 mm width it gives the brake loop 27.3–27.6 nH, matching the 25.8–27.1 nH of the
  earlier layout report [R11].
- **Realistic.** At megahertz the return current flows in the plane directly under the forward copper wherever a
  plane is there. The forward path joins the circuit's fixed points (capacitor terminals, shunt pads, transistor
  tab and source pins, diode tab and leads). Where a ground plane lies under it, a stretch adds the inductance of a
  strip over a plane, L′ = Z0(air)/c, from the microstrip closed form [R17]. Where none does, the stretch and the
  shortest ground-copper path back form a hole. The hole's inductance is the sum of partial inductances of flat
  strips, each split into 12 filaments [R18, R19]. The freewheel diode's D2PAK internal path adds 2.5–7.5 nH: the
  low end is ours (leads and bond wires over a plane), the high end is the 7.5 nH Vishay prints for a D2PAK's
  internal source inductance [R20]. The TOLL package inductance and the capacitors' ESL are already in the SPICE
  models, so they are not added here.
- **Three transistors in parallel.** With positive coupling between the three loops, their parallel inductance lies
  between the uncoupled value, 1 / Σ(1/Lₙ), and the smallest single loop, which no current split can exceed. The
  diode is common to all three, so it adds to either end.

**Validation.** The strip code gives a 20 mm square of 1 mm strip 59.03 nH against Grover's closed form for a square
of round wire, 58.97 nH (0.1 %) [R21]; with 8 mm strips it gives 28.2 nH against Grover's 26.2 nH, where Grover's
thin-wire assumption no longer holds. The over-plane formula gives 0.0222 nH/mm for a 10 mm strip 0.19 mm above a
plane, 0.93 of the parallel-plate limit, as expected from fringing.

**Results** (`results/loop-inductance.json`, `plots/loop-inductance.png`; inputs `inputs/loop-inputs.csv`).

| Loop | Upper bound (`post.py`, 3 mm) | Realistic | Realistic, return width ×2 / ×0.5 |
|---|---|---|---|
| Main, via `Q_HS_1` / `_2` / `_3` alone | 45.9 / 36.0 / 54.0 nH | copper 29.9 / 22.0 / 15.2 nH | |
| Main, three in parallel | 36.0 nH or less | **9.4–22.7 nH** | 6.2 / 42.2 nH |
| Brake, `C_BRAKE_HF_1` / `_2` | 27.6 / 27.3 nH | **13.9–18.9 nH** | 8.3 / 24.5 nH |

- In the main loop, 11–26 nH of each transistor's copper figure is one hole: from the shunt through the transistor
  to D_VBUS_NEG no ground plane lies under the forward path, and the ground return detours 43–58 mm. A ground pour
  under that stretch would be the layout change that lowers this loop; it is not made here.
- The brake loop's realistic 13.9–18.9 nH is below the 27.1 nH that decision P55 used for its 77.9 V, so that
  result stays conservative.
- The return width is the least certain input (confidence low). At half width the main loop's high end reaches
  42.2 nH, above the upper bound; at double width it falls to 6.2 nH.

**Verdict.** Design at 22.7 nH, the realistic high end, and check at 36 nH, the upper bound. The bench measures the
loop before the motor bank is fitted (section 8).

## 11. Gate-resistor choice for `Q_HS_1`–`3`

**Purpose.** Choose `R_HS_G1`–`3` from the extracted loop (section 10). The limit is the TPS48111-Q1's 100 V
absolute maximum from CS− and VS to SRC [R10, section 6.1]. VS sits at the shunt's S+ end and CS− at its S− end,
upstream of the loop's drain copper and of the transistor packages, so these pins see less than the peak VDS
reported here; VDS is used as their upper bound. Our margin is 20 % over the analysed worst case, the top of the
project's 10–20 % rule, because both the loop and the transfer slope are uncertain. The analysed worst case is the
242 A top of the trip at the realistic high loop, 22.7 nH, with the worse of the two transistor models; the 36 nH
upper bound is a check. The goal is the smallest resistor that meets this, because a slower turn-off lets a hard
short reach a higher current.

**Method.** `sim4_turnoff.py design` runs the circuit of section 5 at 22, 47, 68, 82, 100, 120 and 150 Ω; at loops
of 9.4, 22.7 and 36.0 nH; at 20, 60, 177, 242, 340 and 370 A; with the HYG015 model at matched and spread
thresholds, and with Infineon's IPT015N10N5 model at 60, 177, 242 and 370 A (`results/sim4-design.json`). The
energy of the busiest transistor gives its rise through the datasheet thermal impedance at the turn-off time. The
safe-operating-area ratio divides each transistor's current by the 10 µs line (1200 A, falling as 1/V above 33 V),
derated linearly from a 25 °C to a 90 °C case; this derating is ours.

**Results: peak VDS at 242 A** (HYG015 matched / HYG015 spread / Infineon's model):

| R_HS_G | 9.4 nH | 22.7 nH | 36.0 nH | Turn-off at 22.7 nH |
|---|---|---|---|---|
| 22 Ω | 94.8 / 76.7 / 55.7 V | 133.2 / 99.0 / 108.4 V | 164.7 / 119.3 / 109.0 V | 1.0 µs |
| 82 Ω | 71.2 / 66.7 / 82.9 V | 87.0 / 73.4 / 103.8 V | 100.7 / 81.8 / 109.1 V | 3.0–3.5 µs |
| 100 Ω | 69.0 / 66.5 / 79.0 V | 82.5 / 70.9 / 96.9 V | 94.3 / 78.0 / 109.0 V | 3.6–4.2 µs |
| **120 Ω** | 67.4 / 66.2 / 65.7 V | **79.0 / 69.0 / 80.9 V** | 89.2 / 75.0 / 104.0 V | 4.2–5.0 µs |
| 150 Ω | 66.6 / 65.7 / 72.6 V | 75.2 / 67.0 / 85.3 V | 83.7 / 71.9 / 95.9 V | 5.3–6.2 µs |

- **Choice: 120 Ω** (Basic C22787, the same 0603 land). It is the smallest value whose worst peak at 22.7 nH,
  80.9 V, leaves 20 % to 100 V (97.1 V). 100 Ω leaves 3 % with Infineon's model.
- **Infineon's model is not monotonic** in the gate resistor: at 22.7 nH it gives 80.9 V at 120 Ω and 85.3 V at
  150 Ω, and at or near 109 V it is clamping in its own avalanche model. Its transfer slope is shallower than the
  HYG015 datasheet's (section 5), so its peaks are kept as the second model, not discarded.
- **At the 36 nH upper bound** 120 Ω gives 89.2 V with the HYG015 model and 104.0 V with Infineon's, at its
  avalanche clamp. The bound ignores the planes (section 10); the bench measures the loop before the robot runs.
- **60 A E-stop:** 58.3 / 31.9 / 57.7 V at 22.7 nH (60.8 / 34.0 / 60.6 V at 36 nH); the busiest transistor takes
  0.7 mJ, 0.4 K. At 22 Ω the same case gave 93.7 V.
- **242 A trip, spread thresholds:** the 2 V transistor takes 7.4 mJ over 5.0 µs and rises 3.8 K (7.8 mJ, 4.1 K
  at 36 nH); its current stays at 0.54 of the derated 10 µs line. The worst moment for heat is a trip at the end of
  the 6.18 s overload wait, when the busiest transistor has reached 149.9 °C (`pdn/OVERLOAD-OPTIONS.md`); the
  turn-off adds 3.8 K, to about 154 °C, against 175 °C.
- **Hard short** (`pdn/sim.py`, section 7): the current keeps rising through the 1.6 µs trip delay and the slower
  turn-off and reaches 993 A at cut-off (733 A at 22 Ω), against the 1200 A pulse rating. The transistors are off
  3.7 µs after the trip. The energy is 15.2 mJ; one transistor taking all of it rises 25.8 K from 90 °C, to about
  116 °C. With even sharing the current stays at 0.49 of the derated 10 µs line; with all of it in one transistor
  the highest-power moment, 523 A at 34 V (17.9 kW), is at 0.80. The shunt absorbs 0.58 mJ (I²t 2.9 A²s); a 3 mm,
  1 oz strip carrying it would rise 1.3 K adiabatically.
- **Pin slew.** The TPS48111-Q1 also lists 60 V/µs as the absolute maximum slew on its drain-side pins (VS, CS+,
  CS−, ISCP) [R10, section 6.1]. As built they exceed it at this turn-off; section 12 simulates the pins and adds
  the filter (decision P58). With that filter the hard short reaches 1041 A and 27.8 K (section 12).

**Raised short trip (owner's decision; `R_HS_ISCP` is not changed).** The trip is set by eq. 11 [R10] with
I(ISCP) 13.7–17.6 µA and 1 % parts, so any one resistor spans a factor of about 1.37:

| `R_HS_ISCP` | Trip range | Nominal |
|---|---|---|
| 2.2 kΩ (fitted) | 177–242 A | 205 A |
| 3.9 kΩ | 290–396 A | 340 A |
| 4.3 kΩ | 316–432 A | 372 A |
| 4.7 kΩ | 343–469 A | 403 A |

With 120 Ω (`sim4_turnoff.py raised`, `results/sim4-raised.json`), peak VDS (HYG015 matched / spread / Infineon's):

| Trip current | 22.7 nH | 36.0 nH | Busiest transistor, spread, 22.7 nH |
|---|---|---|---|
| 340 A | 83.3 / 71.3 / 97.3 V | 96.2 / 79.3 / 98.0 V | 11.6 mJ, 6.1 K, SOA 0.84 |
| 370 A | 84.5 / 71.9 / 98.9 V | 98.1 / 80.4 / 99.4 V | 12.9 mJ, 6.9 K, SOA 0.93 |
| 432 A | 86.8 / 73.3 / 102.0 V | 102.0 / 82.9 / 102.5 V | 15.7 mJ, 8.4 K, SOA 1.12 |
| 469 A | 88.1 / 74.4 / 103.7 V | 104.1 / 84.7 / 108.7 V | 17.3 mJ, 9.3 K, SOA 1.24 |

A trip raised to a 340–370 A nominal (3.9 or 4.3 kΩ) reaches 396–432 A at its top. With 120 Ω that leaves 2 %
or less under 100 V with Infineon's model at 22.7 nH, so the gate resistor would need re-choosing with the same
rule (a `raised` run with 150 Ω, before 120 Ω was chosen, gave 81.7 / 72.8 / 79.3 V at 432 A and 22.7 nH; its
file was overwritten by the 120 Ω run), and the hard short re-checked. The heat stays small (under 10 K); the safe-operating-area ratio passes 1 at 432 A
only against our derated 10 µs line.

**Verdict.** Fit 120 Ω. Measure the loop on the bench (section 8) before the robot runs; if it reads above 22.7 nH,
re-run `design` at the measured value.

## 12. Slew at the controller's drain-side pins

**Purpose.** The TPS48111-Q1's absolute maximum ratings include "voltage slew rate on drain side input pins (VS,
CS+, CS–, ISCP)": 60 V/µs [R10, section 6.1; added in revision E]. The drain node in section 11 slews at about
600 V/µs, but the pins do not connect there: all four hang on the shunt's Kelvin pads, at the supply end of the
loop. This section simulates the pins themselves and sizes the filter that keeps them under the limit. The limit
is taken against ground, the reference of the ratings table; against SRC every pin moves at the source node's own
slew (up to 1230 V/µs here), and SRC is the switching pin that the part is built to have move. Our margin is
15 % (52 V/µs), inside the project's 10–20 % rule, because the analysed worst case already stacks the worst loop
split with Infineon's model at the top of the trip.

**TI's guidance** [R10]:

- Section 9.5 (power supply and EMI): an R_VS–C_VS filter on VS, "TI recommends R_VS value around 100Ω"; table
  9-3 gives R_VS 100 Ω and C_VS 0.1–10 µF. Section 9.6.1 repeats the 0.1 µF or larger capacitor from VS to ground.
- Figure 9-18 and table 9-3: a C_ISCP of 1 nF–1 µF from ISCP to CS− against nuisance trips from di/dt, ferrite
  beads (MMZ1608B102CTA00) on CS+ and CS−, and capacitors of 10 pF–100 nF on CS+, CS− and across them. The beads
  must have a very low DC resistance on CS− "to avoid significantly impacting IMON accuracy".
- No application note on the slew limit was found; the TPS1213-Q1 datasheet has the same 100 Ω text.

**Method.** `sim4_turnoff.py pins` replaces the lumped loop of section 5 with the loop split at the shunt: L_s from
the input capacitors to the shunt, the shunt, and the rest of the loop to the drains. L_s comes from the same
extraction as the loop (`results/loop-inductance.json`), as consistent pairs: 4.0 nH with the 9.4 and 22.7 nH loops
(return width ×1), 2.5 nH with 14.5 nH (×2), 8.3 nH with 42.2 nH (×0.5) and with the 36 nH bound. Each Kelvin
trace is 10 nH (ours: 14–17 mm on In1.Cu over the plane; 5 and 15 nH swept). The positive line carries VS with
C_HS_VIN (100 nF), the INA238 filter (10 Ω, 10 Ω, 100 nF) bridges the pair, then R_HS_SET (100 Ω) to CS+ and
R_HS_ISCP (2.2 kΩ) to ISCP, and the negative line goes to CS−. Pin currents are the datasheet's (ISCP 15.6 µA,
CS− 183 µA, supply 0.65 mA); each pin has 10 pF (ours; 30 pF swept). Slew is the largest change over any 5 ns.
Runs: 60 A and 242 A, the five loop pairs, HYG015 matched and spread and Infineon's IPT015N10N5, R_HS_G 120 Ω;
180 cases, no solver failures (`results/sim4-pins-all.json`).

**Results** (largest slew against ground, V/µs; "pins" is the worst of VS, CS+, CS−, ISCP; HYG015 cases / all
cases including Infineon's model):

| Filter | Shunt node | Pins | VS | ISCP − CS− excursion |
|---|---|---|---|---|
| As built | 129 / 362 | 129 / 364 | 94 / 326 | 2.5 / 10.0 V |
| 100 Ω on VS only (TI) | 302 / 573 | 303 / 573 | 1 / 1 | 2.5 / 7.4 V |
| 2.2 Ω + 50 nF per Kelvin line, and VS | 120 / 284 | 37 / 58 | 1 / 2 | 0.80 / 0.99 V |
| **4.7 Ω + 50 nF** | 176 / 309 | **24 / 32** | 1 / 2 | 0.52 / 0.69 V |
| **4.7 Ω + 100 nF** | 176 / 307 | **15 / 22** | 1 / 2 | 0.33 / 0.47 V |

- **As built the pins fail** at the 242 A trip with every model: 76–121 V/µs with the HYG015 model at the
  realistic loops (VS 66 V/µs and CS− 80 V/µs at 22.7 nH), up to 364 V/µs with Infineon's model. A 60 A E-stop
  gives 14–61 V/µs with the HYG015 model. VS also rides a resonance of
  its Kelvin trace with C_HS_VIN.
- **TI's VS filter alone makes the other pins worse** (573 V/µs): C_HS_VIN was damping the Kelvin node, and the
  100 Ω isolates it. VS itself falls to 1–2 V/µs.
- **4.7 Ω and 100 nF on each Kelvin line, plus TI's 100 Ω on VS,** holds every pin at 22 V/µs or less, and at
  32 V/µs if the capacitors keep only half their value at 58 V (C28233, 100 V X7R; the 50–100 nF range is our
  estimate, low confidence). Both are under 52 V/µs. 2.2 Ω reaches 58 V/µs at 50 nF and fails.
- **Sensitivity** (4.7 Ω, 50 nF, at its worst case, Infineon's model, return ×0.5, 242 A): Kelvin trace 5 or
  15 nH, 32 V/µs; pin capacitance 30 pF, 32 V/µs; L_s raised from 8.3 to 12 nH, 39 V/µs.
- **Check against a bound that does not use SPICE.** A first-order filter cannot slew faster than the step it sees
  divided by its time constant. The shunt node swings 26.9 V in the worst case, so 4.7 Ω with 100 nF (0.47 µs)
  allows at most 57 V/µs and gives 22; on VS, 100 Ω with 100 nF (10 µs) allows 2.7 V/µs and gives 2. The
  Infineon model's results move by a few V/µs between solver runs (its switching edge is stiff); the filter bounds
  them regardless.

**Fitted (decision P58; `layout/pdn/pin_slew.py`, render `layout/pdn/renders/pin-slew-filter.png`).**

- `R_HS_VS`, 100 Ω (Basic C22775), from the positive Kelvin line to the VS pin; `C_HS_VIN` becomes TI's C_VS.
- `R_HS_KP`, 4.7 Ω (Basic C23164), and `C_HS_KP`, 100 nF 100 V (C28233, already on the board), on the positive line
  ahead of R_HS_SET and R_HS_ISCP.
- `R_HS_KN` and `C_HS_KN`, the same pair, on the negative line ahead of CS−.
- The two capacitors are the same part at the same bias, so the two lines stay matched and a common-mode step
  does not become a differential one. The INA238 taps stay on the raw lines, ahead of the filters.
- Not taken: TI's C_ISCP from ISCP to CS− (it converts each line's common-mode step into a differential one at the
  comparator, and it delays the short detection); ferrite beads (too little impedance near the 1–10 MHz ring; TI
  warns about their resistance on CS−); separate small capacitors per pin (100 V values below 100 nF are Extended
  parts here, and they would not be matched).

**What the filter costs.**

- **Short-circuit detection** is delayed by up to the filter's time constant: 0.52 µs at 4.7 Ω +1 % and 110 nF,
  on top of tSC (1.6 µs max). The line resistors also move the trip: by R_K × (I(R_SET) + I(ISCP) − I(CS−)) [R10,
  section 6.5: I(ISCP) 13.7–17.6 µA, I(CS−) 160–200 µA; I(R_SET) = V_SNS / R_SET], which raises the 177–242 A range
  to 181–250 A. `pdn/sim.py` now runs the hard short through the filter at the latest trip: 1041 A at cut-off
  (993 A before; pulse rating 1200 A) and 27.8 K in one transistor (25.8 K before; our limit 57 K). A short at
  turn-on: 51.8 K (52.2 K before). The 250 A top of the trip adds about 1.4 V to the 80.9 V peak of section 11
  (interpolated from the 340 A run), still 20 % under 100 V.
- **Overcurrent (circuit-breaker) threshold.** R_HS_SET carries V_SNS / R_SET, and R_HS_KP in series lowers that
  current by R_SET / (R_SET + R_K), 4.5 %. CS− draws 160–200 µA through R_HS_KN [R10, section 6.5], a
  0.75–0.94 mV drop that reads as extra sense voltage. Together they move the 25.3 mV (127 A) overcurrent setting up by
  0.4 mV, to about 129 A (+1.6 %); the datasheet's own offset is ±200 µV at R_SET 100 Ω [R10, section 6.5].
- **INA238 telemetry** is unchanged: it taps the Kelvin lines ahead of the filters.
- **VS** now drops 0.07 V (0.65 mA × 100 Ω) below the shunt; TI's own recommendation has the same drop.

**Limits of this check.** The Kelvin traces are lumped inductors; the magnetic coupling of the main current into
the Kelvin loop is not modelled. The pins' own input capacitance is not in the datasheet. The bench step scopes VS,
CS− and ISCP against ground at a 20 A E-stop (`BRINGUP-pdn.md`); `sim4_turnoff.py bench-pins` predicts 1.0–4.1 V/µs
there with the capacitors at 100 nF (7.9 V/µs at 50 nF) while the shunt's S+ pad moves at 22–100 V/µs
(`results/sim4-bench-pins.json`).

## 13. Sim 7: precharge with TI's TPS2490 model

**Purpose.** The precharge charges the motor rail (VBUS_MOTOR) from VBAT_PROT before the main switch closes. The
TPS2490 `U_PCH_LIMIT` regulates the linear transistor `Q_PCH` (IPB017N10N5LF) through the 1 Ω pulse shunt
`R_PCH_CS`. The shunt's drop reaches the controller through a 47 Ω / 1 kΩ divider (`R_PCH_SENSE_TOP`,
`R_PCH_SENSE`), so the 50 mV sense threshold corresponds to 1.11 A. PROG is tied to VREF through 47 kΩ, which is
TI's connection for a part used without a programmed power limit [R22 p.12]. A ramp that does not finish is ended by
the arm window (0.86–1.90 s) or by the TPS2490's latching fault timer, `C_PCH_TIMER` 22 µF (decisions P39 and P47
[R12]). Before this section, only our own constant-current model checked the stage (`pdn/sim.py`, `pdn/soft_power.py`
[R27]). It predicts 0.92–1.30 A at every pack voltage, 0.70 s to ready at 58.8 V with 5.32 mF and 0.48 A standby, a
fault timer of 1.10–6.99 s, at least 1.57× the slowest ramp, and a shorted rail at 58.8 V carrying 1.30 A
(76 W, up to 145 J per try) with a hot DC SOA margin of 1.25×.

**Models.** TI's TPS2490 transient model [R23] and Infineon's IPB017N10N5LF level-3 model with its thermal network
[R25] run unchanged in content. Two syntax changes are needed for ngspice, both made by `fetch_vendor.py`:

- Line 135 of TI's file reads `PARAMS: PARAMS:`; the second token is dropped.
- TI's four TABLE sources are written as B sources with `pwl()` and the same points, with the input clamped to the
  first and last point. PSpice interpolates a TABLE linearly and holds its end values. ngspice's own TABLE rounds
  each corner over a wide span: at the gate amplifier's last point, (1 mV, +22 µA), it returns −4.2 mA, so the
  gate sinks current at every sense voltage and the part never turns on.

TI's model has typical values only, with no temperature or supply dependence. `D_PCH_OUT` uses the BAT46W model that
TI ships in the same file. Infineon's `Zthtype=1` selects the thermal network with the datasheet's maximum RθJC.

**Validation** (`sim7_precharge.py validate`; `results/sim7-validation.json`, `plots/sim7-validation.png`). Each
test reproduces the datasheet's own test condition.

| Quantity | Datasheet min / typ / max | Model |
|---|---|---|
| Current-limit threshold V(VCC−SENSE), VPROG 4 V, VSENSE = VOUT [R22 p.6] | 45 / 50 / 55 mV | 49.5 mV |
| Power-limit threshold, VPROG 2.4 V, VOUT 0 V, VCC 48 V [R22 p.6] | 17 / 25 / 33 mV | 24.5 mV |
| Power-limit threshold, VPROG 0.9 V, VOUT 30 V, VCC 48 V [R22 p.6] | 17 / 25 / 33 mV | 24.5 mV |
| TIMER charge current at 0 V, while limiting [R22 p.6] | 15 / 25 / 34 µA | 25.0 µA |
| TIMER discharge current at 5 V [R22 p.6] | 1.5 / 2.5 / 3.7 µA | 2.51 µA |
| TIMER upper threshold [R22 p.6] | 3.9 / 4.0 / 4.1 V | 4.00 V |
| Fault time with 100 nF (C × 4 V / 25 µA = 16.0 ms) | — | 16.0 ms |
| GATE source current, V(GATE−OUT) 7 V [R22 p.6] | 15 / 22 / 35 µA | 21.9 µA |
| GATE clamp V(GATE−OUT) [R22 p.6] | 12–16 V | 13.4 V |
| VREF [R22 p.6] | 3.9 / 4.0 / 4.1 V | 4.00 V |
| EN rising threshold [R22 p.7] | 1.32 / 1.35 / 1.38 V | 1.35 V |
| EN to GATE delay tD_ON, 1 MΩ and 10 pF probe [R22 p.7] | 25 typ, 40 max µs | 4.0 µs |
| Design example, 30 V into 330 µF, 50.6 W power limit, 12.5 A current limit [R22 p.22, eq. 18] | 2.99 ms (TI: "slightly longer" in practice) | 3.09 ms |
| IPB017N10N5LF RDS(on), VGS 10 V, 100 A [R24 Table 4] | 1.5 typ, 1.7 max mΩ | 1.67 mΩ |
| IPB017N10N5LF VGS(th), VDS = VGS, 270 µA [R24 Table 4] | 2.5 / 3.3 / 4.1 V | 3.28 V |
| IPB017N10N5LF gfs at 100 A [R24 Table 4] | 32 min, 63 typ S | 61 S |
| IPB017N10N5LF ZthJC, single pulse, 0.1 ms / 1 ms / 10 ms / 0.1 s / 1 s [R24 Diagram 4, read] | 0.030 / 0.103 / 0.198 / 0.379 / 0.400 K/W | 0.042 / 0.153 / 0.234 / 0.417 / 0.409 K/W |

![Sim 7 validation](plots/sim7-validation.png)

*Figure 6. Left: TI's TPS2490 and Infineon's IPB017N10N5LF models at their datasheet test conditions, each value
divided by the datasheet typical (grey bars: datasheet minimum to maximum). Centre: the TPS2490 datasheet's design
example; the input current steps to the 50 W power limit, rises as the transistor's voltage falls, reaches the
12.5 A current limit and ends at the time equation 18 predicts (dashed). Right: Infineon's thermal network against
Diagram 4.*

Every TI value sits within 2 % of the datasheet typical except tD_ON, which the model makes six times faster; a
delay of tens of microseconds does not affect a ramp of hundreds of milliseconds. The design example checks the
power-limit and current-limit behaviour together and agrees with TI's closed form within 3.5 %. Infineon's thermal
network is above Diagram 4 at every pulse length, by 38–58 % below 3 ms and by 2–10 % from 0.1 s to 1 s, so the
junction temperatures below are upper bounds.

**Power limit above 40 V.** The datasheet sets the power limit from VPROG and the current limit:
PLIM = 10 × VPROG × ILIM [R22 p.12 eq. 2, p.21 eq. 14], where the engine measures the transistor's voltage as
V(SENSE−OUT). With PROG at VREF (4 V), PLIM = 40 V × ILIM: the sense threshold is the smaller of 50 mV and
VPROG / (2 × VDS), so the part regulates power, not current, whenever more than 40 V lies across `Q_PCH`. TI's
"connect PROG to VREF" instruction therefore moves the power limit to its highest setting; it does not remove it.
Below 40 V the stage is the constant-current source our model assumes. Above 40 V, which only a pack above about
41 V reaches, the current falls as 44.5 W / VDS (typical): 0.75 A at the start of a 58.8 V ramp instead of 1.11 A.

**Method** (`sim7_precharge.py scenarios`; inputs `inputs/sim7-inputs.csv`). The stage is built from `pdn/netlist.csv`
and `parts.csv`: every part of subsystem PRECHARGE, connected by its board nets. VBAT_PROT is an ideal pack source
(the stage draws about 1 A), WIN steps to 5 V through `R_WIN_PU`, PWR_GND is node 0, and `Q_PCH`'s case is held at
90 °C. VBUS_MOTOR carries one of three capacitances [R28]: the core alone (0.336 mF), the core with both breakouts
(1.084 mF), or the 5.32 mF maximum with the 4 mF motor allowance. The standby load is 0 or 0.48 A, rising with the
rail to 12 V as in `pdn/sim.py`. "Ready" is the ready comparator's latest threshold, 0.948 of the pack at 58.8 V
[R13]. `C_PCH_TIMER` is at its smallest effective value, 9.59 µF (the bias and temperature derating of
`soft_power.py`, ours). Each run is paired with a closed form of the control law above, dV/dt = (I − I_load) / C,
integrated with the same load and threshold. TI's model is typical-only, so the tolerance corners come from that
closed form, which the typical runs check:

- **slow:** current-limit threshold 45 mV, SENSE bias 20 µA, VPROG = 3.9 V − 47 kΩ × 5 µA = 3.67 V [R22 p.6],
  resistor and copper tolerances as `soft_power.py`, the power-limit threshold at 17/25 of typical, and our
  16.4 ms gate delay;
- **fast:** 55 mV, no bias, VPROG 4.34 V, the power-limit threshold at 33/25 of typical.

The datasheet gives the power-limit tolerance (17–33 mV about 25 mV) only at VPROG 2.4 V and 0.9 V. Applying the
same ratio at VPROG 4 V is our extrapolation; confidence in it is low, and the slowest ramp below depends on it.

**Results with the vendor models, typical** (`results/sim7-precharge.json`, `plots/sim7-precharge.png`). Time from
WIN rising to ready; "ours" is our constant-current model at the typical 1.11 A with its own gate-delay estimate.

| Pack | Rail | Standby | Start current | Ready (models) | Closed form | Ours | Q_PCH peak | Q_PCH energy | Tj, 90 °C case | TIMER at ready |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 V | 5.32 mF | 0.48 A | 1.10 A | 0.218 s | 0.216 s | 0.227 s | 31.9 W | 3.2 J | 97.8 °C | 0.57 V |
| 42 V | 5.32 mF | 0.48 A | 1.07 A | 0.314 s | 0.313 s | 0.323 s | 43.0 W | 6.8 J | 102.3 °C | 0.82 V |
| 58.8 V | 0.336 mF | 0.48 A | 0.86 A | 0.031 s | 0.031 s | 0.039 s | 43.4 W | 0.9 J | 98.5 °C | 0.08 V |
| 58.8 V | 1.084 mF | 0.48 A | 0.78 A | 0.100 s | 0.100 s | 0.102 s | 43.4 W | 3.0 J | 102.6 °C | 0.26 V |
| 58.8 V | 5.32 mF | 0 | 0.76 A | 0.289 s | 0.289 s | 0.279 s | 43.4 W | 8.8 J | 106.4 °C | 0.75 V |
| 58.8 V | 5.32 mF | 0.48 A | 0.75 A | 0.492 s | 0.489 s | 0.458 s | 43.4 W | 14.7 J | 107.0 °C | 1.28 V |

All 18 combinations are in the results file; the other twelve are faster. The closed form agrees with the models
within 1 % in every case. With the timer at its smallest value it reaches at most 1.28 V of its 4 V trip before
ready, so the typical part never latches on a normal ramp. Diagram 4 superposed on each power trace gives the same
junction temperature as Infineon's network within 0.3 K. The models turn `Q_PCH` on 0.1 ms after WIN rises
(22 µA into the 650 pF input capacitance [R24 Table 5]); our 16.4 ms gate-delay allowance is conservative.

**Shorted rail, models, typical.** VBUS_MOTOR is shorted through 5 mΩ. `C_PCH_TIMER` at its largest value lets the
window's latest end, 1.90 s, stop the try; at its smallest value the TPS2490 latches first.

| Pack | Current | Q_PCH power | Ended by | Duration | Q_PCH energy | R_PCH_CS energy | Tj, 90 °C case | Hot DC SOA margin |
|---|---|---|---|---|---|---|---|---|
| 30 V | 1.10 A | 31.9 W | window | 1.90 s | 61 J | 2.3 J | 102.8 °C | 4.4× |
| 42 V | 1.05 A | 43.0 W | window | 1.90 s | 82 J | 2.1 J | 107.2 °C | 2.7× |
| 58.8 V | 0.75 A | 43.4 W | window | 1.90 s | 82 J | 1.1 J | 107.4 °C | 2.2× |
| 58.8 V | 0.75 A | 43.4 W | fault timer, 9.59 µF | 1.535 s | 67 J | 0.9 J | 107.4 °C | 2.2× |

The latch time matches 9.59 µF × 4 V / 25 µA = 1.534 s. The hot DC SOA margin divides Diagram 3's DC line [R24],
derated linearly from a 25 °C case to the 150 °C maximum junction at a 90 °C case [R22 p.23 eq. 25], by the
current.

**Tolerance corners, closed form** (5.32 mF, 0.48 A standby; "fast short" is a shorted rail at the fast corner).

| Pack | Slowest ramp | Ours (P47) | Fault timer 1.10 s over ramp | Fast short | Ours | Energy, 1.90 s | Tj, 90 °C case | Hot DC SOA margin (whole trajectory) |
|---|---|---|---|---|---|---|---|---|
| 30 V | 0.315 s | 0.364 s | 3.5× | 1.30 A, 37 W | 1.30 A | 71 J | 105 °C | 3.6× |
| 42 V | 0.495 s | 0.503 s | 2.2× | 1.30 A, 53 W | 1.30 A | 100 J | 111 °C | 2.1× |
| 58.8 V | **1.319 s** | 0.698 s | **0.83×** | 1.17 A, 67 W | 1.30 A, 76 W | 128 J | 117 °C | 1.41× |

- **Up to 42 V the stage behaves as P47 states.** The slowest ramp is within 0.04 s of our model and the fault timer
  outlasts it by 2.2× or more (ours requires 1.2×; TI recommends 1.75× for the same tolerances [R22 p.22]).
- **At 58.8 V the slowest ramp is 1.32 s, not 0.70 s.** At its low edge the power limit allows only 0.53 A when the
  rail reaches 12 V and the standby load reaches 0.48 A, so the rail rises slowly through 10–15 V. The ramp then outlasts the arm window's
  earliest end (0.86 s) and the fault timer's shortest time (1.10 s): a part at that corner would fail to precharge
  from a full 14S pack with the motors connected. Most of the loss comes from the extrapolated power-limit
  tolerance: with the power limit at its typical gain and every other value at the slow corner, the ramp takes
  0.70 s. With VPROG at 4.0 V (no PROG bias drop across the 47 kΩ) it takes 1.03 s.
- **A shorted rail at 58.8 V is milder than P47 states.** The power limit caps it at 1.17 A and 67 W at the fast
  corner, where our model has 1.30 A and 76 W. The energy per 1.90 s try is 128 J (ours 145 J), and the hot DC SOA
  margin over every point of the trajectory is 1.41× (ours 1.25×).
- **The shunt is inside its rating in every case.** `R_PCH_CS` dissipates at most 1.30² A² × 1.017 Ω = 1.72 W. Its
  continuous rating at a 90 °C ambient is 5 W × (275 − 90) / 250 = 3.7 W [R26 p.1, p.6], so no regulated pulse of
  any length exceeds it. The largest regulated try puts 3.2 A²s (3.3 J) through it, below the 11.84 A²s pulse
  allowance at 90 °C [R29].

**Recommended change (not made here).** `R_PCH_SENSE_TOP` 47 Ω → 39 Ω, P39's value. This keeps every timing check
inside its limit at the extrapolated corner, because the power limit scales with the current limit
(PLIM = 40 V × ILIM):

| `R_PCH_SENSE_TOP` | Slowest 58.8 V ramp | Window, earliest 0.86 s | Fault timer over ramp (ours ≥ 1.2×) | Fast short at 58.8 V | Hot DC SOA margin (ours ≥ 1.15×) | Tj, 1.90 s short |
|---|---|---|---|---|---|---|
| 47 Ω (fitted) | 1.32 s | misses | 0.83× | 1.17 A, 67 W, 128 J | 1.41× | 117 °C |
| 43 Ω | 0.98 s | misses | 1.12× | 1.28 A, 73 W, 140 J | 1.30× | 119 °C |
| 39 Ω | 0.77 s | meets | 1.43× | 1.40 A, 81 W, 153 J | 1.18× | 122 °C |

With 39 Ω the current limit is 1.10–1.56 A below 40 V. The supervisor's arm allowance (ours, 0.75 s) would rise to
0.80 s to cover the 0.77 s ramp; it stays below the window's 0.86 s. The cost is SOA margin: 1.18× at the fast
corner meets our 1.15× rule but not TI's general 1.3× recommendation [R22 p.23]. Diagram 3's 10 ms line reads 11 %
above the datasheet's own Table 1 value at 56 V, and if the DC line reads high by the same amount the margin is
1.07×. Both the timing failure at 47 Ω and the SOA margin at 39 Ω rest on the same extrapolated power-limit
tolerance, so a bench measurement settles the choice. The 47 Ω design meets the window if the fitted part's power
limit is at least 0.82 of typical, which shows as at least 0.64 A into a shorted rail from a 48 V supply (0.94 A
typical); it meets the 0.75 s allowance at 0.92 of typical, 0.72 A.

![Sim 7 precharge](plots/sim7-precharge.png)

*Figure 7. Left: VBUS_MOTOR from a 58.8 V pack into 5.32 mF. Solid lines are the TI and Infineon models, dashed
lines the closed form at typical values (the two overlap), dotted lines the closed form at the slow corner; the red
line marks the arm window's earliest end. Centre: `Q_PCH` current against its voltage. The TPS2490 limit is
constant below 40 V and falls as power / VDS above it (typical, slow and fast corners); the model runs follow the
typical curve; the green band is our constant-current model; the red curve is the hot DC SOA line. Right: `Q_PCH`
junction temperature from Infineon's thermal network for a shorted rail, case held at 90 °C.*

**Limitations.**

- TI's model is typical-only; the corners rest on the closed form and on datasheet limits, one of them extrapolated
  (the power-limit tolerance at VPROG 4 V).
- The case is held at 90 °C. `Q_PCH` sits on a heatsink through an insulating pad; the pad and heatsink are not
  modelled, and over a 1.90 s short they add a temperature rise of P × R(pad) to the case.
- The SOA line and Diagram 4 were read from the datasheet's figures at 220 dpi (±5 %).
- The ready comparator, the arm window and the supervisor are taken from `pdn/sim.py` and P47, not simulated here.
- A drain–source short inside `Q_PCH` bypasses the controller and is outside this simulation; the 9.51 A²s figure
  of P39 stands on our RC calculation.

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
- [R17] D. M. Pozar, Microwave Engineering, 4th ed., Wiley 2012, section 3.8, eq. 3.197 (microstrip Z0).
- [R18] A. E. Ruehli, "Inductance calculations in a complex integrated circuit environment", IBM J. Res. Dev. 16(5), 470–481, 1972.
- [R19] C. R. Paul, Inductance: Loop and Partial, Wiley-IEEE Press, 2010.
- [R20] Vishay, IRF540S/SiHF540S (D2PAK) datasheet, S20-0683-Rev. E, 2020-09-07, document 91022, p.2: internal source inductance 7.5 nH. https://www.vishay.com/docs/91022/sihf540s.pdf (SHA-256 d03fa59ad954e6b1…).
- [R21] F. W. Grover, Inductance Calculations, Dover 2004 (1946): square of round wire.

- [R22] Texas Instruments, TPS2490/TPS2491 datasheet SLVS503F, February 2020. https://www.ti.com/lit/ds/symlink/tps2490.pdf (SHA-256 ab762534fb26006d…).
- [R23] Texas Instruments, TPS2490 PSpice transient model SLIM246, `tps2490.lib` (SHA-256 61d73f014a8b0342…). https://www.ti.com/lit/zip/SLIM246
- [R24] Infineon, IPB017N10N5LF datasheet Rev. 2.3, 2022-09-09. https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipb017n10n5lf-datasheet-en.pdf (SHA-256 08dc0bc383e45b96…).
- [R25] Infineon, OptiMOS 100 V N-channel SPICE models, `OptiMOS5_LinearFET_1st_gen_100V.lib`, version 22072020, model `IPB017N10N5LF`. Same archive as [R3] (file SHA-256 cc342afe0645b49d…).
- [R26] Vishay Draloric, PAC.. Series datasheet, document 28731, revision 14-Mar-17: PAC05 5 W at 25 °C (p.1), linear derating to zero at 275 °C (p.6). https://xonstorage.z8.web.core.windows.net/pdf/vishay_pac500005601fac000_xondec20_20_link.pdf (SHA-256 7b1eb7fabefdd5c3…).
- [R27] Ours: `electronics/pdn/soft_power.py` and `soft_power_round2.py` (precharge current, fault timer, ramp and SOA bounds).
- [R28] Ours: `electronics/pdn/distributed_ripple.py` (rail capacitance: core, breakouts, 4 mF motor allowance).
- [R29] Ours: `electronics/layout/pdn/report-4.md` (PAC05 pulse allowance from the AC05 pulse curve, 11.84 A²s at 90 °C).

Full hashes are in `refs.py` and `inputs/vendor-manifest.json`.
