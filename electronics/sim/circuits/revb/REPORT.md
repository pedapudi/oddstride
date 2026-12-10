# Motor core rev B sense stages: method, results and verdicts

Decision P59 (`electronics/pdn/DECISIONS.md`) removes the motor core's dependence on 0.1 % resistors and the ADR02A
reference. Rev A set three thresholds as a ratio of two large voltages. For example, the brake compared
`VBUS_MOTOR` with `VBAT_RAW` through two dividers, so a 0.1 % resistor error became 60 mV of a 1.1 V window. Rev B
senses the small difference directly with transistors, so each threshold depends on a resistor times a current and
1 % parts are enough. This report proves each stage over −40 to 85 °C. Inputs and their sources are in
`revb-inputs.csv`; the code is `revb.py`.

**Stability basis (2026-12-09).** The tables in sections 1 to 4 use the owner's stability basis for every resistor:
tolerance, temperature coefficient over 65 K, and the maker's soldering-heat and load-life shifts (1 % thick film
UNI-ROYAL 0603WAF V.3 p.7: 3.65 %; 0.1 % thin film Yageo RT V.16 pp.8–9: 1.26 %). On that basis the over-voltage
divider, the backup level's divider and the weak-pack legs are 0.1 % thin film again (`pdn/DECISIONS.md` P59, P60).
Section 5 keeps its 2026-12-08 basis; `pdn/verify.py` reports where the precharge timing no longer passes on the new one.

## Method

Each stage has two independent answers.

1. **Closed form.** `revb.py` writes the stage's threshold equation from the datasheets and evaluates it at every
   corner of every factor. The factors are:
   - resistors at ±1.65 % (1 % plus 100 ppm/K over 65 K);
   - LM4040A at ±0.9 % (SNOS633N 5.8: ±19 mV at 100 µA over temperature, plus regulation, hysteresis and drift);
   - LM2903B at ±4 mV offset and 50 nA bias (SLCS005AH 5.5);
   - matched-pair VBE at ±20 mV (DMMT5401 note 9), blocking-diode match at ±10 mV and single-transistor VBE at
     ±30 mV (both ours, low confidence, so each is a wide bound);
   - current gain: lowest is the datasheet's 50 at 1 mA, scaled by the onsemi model's shape for other currents and
     temperatures (17 at 25 µA and −40 °C); highest is 300 (the fitted CJ part is binned 200–300).
   The closed form uses the transistor models only for the shape of gain and VBE against current and temperature.
2. **ngspice.** The same circuit, read from `pdn/parts.csv` and wired as `pdn/netlist.csv`, runs with makers'
   models unchanged: TI's `lm2903b.lib` (no TABLE sources, so ngspice runs it as shipped) and onsemi's MMBT5401,
   MMBT5551 and 1N4148WT. Gain corners use model BF of 60, 200.269 (vendor) and 600, the Early voltage 10 (vendor)
   and 100 V. The LM4040A outputs and the gate driver are ideal sources at their datasheet corners; TI's UCC27517
   and LM5050-1 models are not needed here.

A stage passes when both answers sit inside its window. Where they differ by more than the stated tolerance of the
models, the report says why.

## 1. Over-voltage cutoff (dividers only)

`R_OV_TOP` 100k + `R_OV_T2` 15k over `R_OV_BOT` 4.7k against REF25; `R_OV_10S` 1.8k adds the 10S start limit.

| | Range (V) | Window (V) | Verdict |
|---|---|---|---|
| 12S to 14S | 61.30–66.12 | ≥ 59.1 (58.8 V pack plus ripple); ≤ 66.7 (SMDJ60CA minimum breakdown) | pass |
| 10S start | 44.73–48.82 | ≥ 43.0 (full 10S pack plus 1 V); < 49.4 (refuse a full 12S pack, 50.4 V) | pass |

The 0.28 V of room under 66.7 V is at 25 °C breakdown. The clamps' breakdown falls when cold; only a pack above
58.8 V, which D34 and D96 exclude, could reach it.

## 2. Brake relative trigger and backup level

The pack side (`VBAT_RAW`) and the rail side (`VBUS_MOTOR`) each feed one half of a matched PNP pair (`Q_BK`)
through a 22 Ω / 100 nF filter and a 1N4148W. The rail half has `R_BK_E` (680 Ω) in its emitter. A sink
(`Q_BK_SINK`, 1.8k from REF_CHOP) sets about 1 mA through the pack half. The rail half's current, level-shifted and
cascoded by `Q_BKC`, develops `BK_OUT` across 2.4k. The comparator trips when that current reaches about 1.1 mA,
which needs the rail to sit `IE2 × R_BK_E` plus log and mismatch terms above the pack. The driver output feeds back
through 33k for hysteresis. The pair runs near 1 mA because the gain error enters as α² and hFE is specified there.

**Why the trigger sits at 0.70–0.93 V, not P59's 0.45–0.62 V.** The first values (470 Ω, 47k) met P59's window with
0.15–0.21 V of hysteresis. `pdn/sim.py` then showed the chopper switching at up to 33 kHz (rev A: 11 kHz), which puts
31 W into Q_CHOP against its 12.5 W budget (P55; switching loss with the 20 Ω gate resistor). A hysteretic brake's
rate falls with its hysteresis, and `pdn/sim.py` gives 9.7 kHz at 0.30 V, 13 kHz at 0.27 V and 26 kHz at 0.20 V
(fast filter corner). The release must stay 0.24 V or more above the pack, so 0.30 V of hysteresis needs a trigger
of at least about 0.65 V at its lowest corner. 680 Ω and 33k give that. The top of the band is set by the rail peak
at a full 14S pack: 59.97 V nominal (rev A: 59.96 V) and 60.11 V at the worst parts, slow filter and 25 A returned
(rev A's worst trigger alone was 59.92 V). P59's 0.62 V was our own number, chosen to keep the trigger under 59.42 V;
with the overshoot neither revision keeps the peak there.

| | Closed form (V above pack) | ngspice (V) | Window | Verdict |
|---|---|---|---|---|
| Trigger | 0.661–0.943 | 0.664–0.964 | trigger + overshoot ≤ 60 V at 58.8 V, nominal | pass (59.97 V) |
| Release | ≥ 0.271 | ≥ 0.268 | ≥ 0.24 | pass |
| Hysteresis | 0.285–0.426 | 0.323–0.406 | ≥ 0.29 (rate ≤ 11.5 kHz) | pass |

ngspice ran 144 cases: packs of 26, 30, 42 and 58.8 V; −40, 25 and 85 °C; VAF 10 and 100; and the nominal and
extreme corners. No case produced extra comparator edges. The highest trigger, 0.925 V, is 0.02 V above the closed
form, because the closed form omits the cascode's base-current change with collector voltage. At a full 58.8 V pack
the highest trigger is 0.914 V (59.71 V).

The comparator model has a fixed 1 µs delay (the datasheet gives 300 ns for TTL overdrive). The trigger levels are
DC values and do not depend on it. `pdn/sim.py`'s rate and peak use 1.8 µs of total delay; a shorter delay lowers the
peak and raises the rate slightly. The rate figures above are at the closed form's lowest hysteresis.

**Faults** (25 and 85 °C, `results/brake-faults.json`):
- Pack absent, with the rail at 20 V or 60 V and 40 µA of hot Q_ID leakage into VBAT_RAW (`R_RAW_BLEED` 330k):
  the brake is on.
- Precharge start (VCHOP absent), precharge at 20 V, motoring 0.5 V below the pack, and a reversed pack at −58.8 V:
  the brake is off.
- The highest reverse emitter-base voltage on the pair is 0.25 V, at 85 °C with 2 µA of leakage through the 100k
  holding resistors.
- The highest reverse voltage on a blocking diode in a single fault is 61.1 V, on `D_BK_RAW` with the pack
  reversed; `D_BK_BUS` sees 57.4 V at precharge start. The 1N4148W is rated 75 V. `D_BK_RAW` reaches 91 V only at
  a 97 V clamp peak with the pack absent, which is a double fault.
- At that 97 V peak `BK_OUT` is 16.8 V. That is inside the LM2903B's 38 V input rating, but above its common-mode
  range. TI's model then releases the output, while the datasheet (SLCS005AH 5.6, note 1) says the output stays
  correct when the other input is in range. Either way, the backup half (VBUS_SNS 3.9 V) holds CHOP_N low.
- `R_BK_C` (1206) dissipates 0.19 W at 60 V with the pack absent.

**Edges** (`results/brake-edges.json`):
- Differential ringing of up to 5 V on the rail, and 1 V of ringing with 2–20 V common to both rails, gave clean
  edges. Without the input filters the stage chattered from 2 V of common-mode ringing.
- A rise of 5 or 20 V lasting 2 µs on VBAT_RAW causes no trigger.
- A dip of 5 or 20 V lasting 2 µs on VBAT_RAW, with the rail held 0.38 V above the pack, turns the brake on for
  14–18 µs, then it releases. A real dip of that kind is a load step on the pack lead; the brake's pulse draws
  about 27 A from the rail capacitors for that time (0.4 mJ). This is a bench item.

**Backup level.** The R_CB divider over the LM4040A on REF_CHOP trips at 59.50–64.75 V, nominal 62.1 V, with
0.23–0.29 V of hysteresis. Its band overlaps the cutoff's band. If the relative trigger fails, either may act first.
The cutoff opens Q_HS, but returned energy still reaches the backup through the transistors' body diodes.

## 3. Precharge-ready

`Q_PR` (MMBT5401) has its emitter fed from VBAT_PROT through 120k and its base from VBUS_MOTOR through 100k. Its
collector current develops PR_SNS across 100k, which U_CMP_B compares with REF25. RUN_B releases when VBAT_PROT −
VBUS_MOTOR falls below VEB + IE × R_PR_E.

| | Closed form (V below pack) | ngspice (V) | Window | Verdict |
|---|---|---|---|---|
| Ready | 2.19–3.48 | 2.13–3.06 | 1.5–3.6 | pass |

- ngspice ramped the rail at 50 V/s and found the trip at the last low-to-high edge. Up to 0.05 V of its low end is
  the 1 ms filter's lag at that ramp rate.
- `R_PR_E` is 82k (2026-12-09; 120k before). The switch-on current is the ready step over the loop resistance, and
  the 120k band's 4.63 V top on the stability basis peaked at 175.8 A, over the 160 A lowest short trip. At 3.48 V
  the peak is 132 A (`pdn/sim.py`). The rail settles 0.5–0.7 V below the pack at the 0.48 A standby load through
  `R_PCH_CS` 1 Ω, so the 2.13 V low end is reached; the extra approach costs about 12 ms of ramp.
- `pdn/sim.py` takes 2.13 V for the latest hand-off and 3.48 V for the largest switch-on step.
- With the rail empty and VBAT_PROT at 80 V (a plug-in peak), PR_SNS is 9.8 V and R_PR_E dissipates 20 mW (120k; rerun for 82k in `results/ready.json`).

## 4. Weak-pack check, each 5S pack (P62, 2026-12-09)

The lower pack is read by `R_MID_T` (203.3k: 100k + 100k + three 10k in parallel) over `R_MID_B` (50k: two 100k in
parallel) from the middle wire into `U_CMP_MID` half 1 (MID_OK). The upper pack is read by an op-amp level shifter:
`U_TOP` (LM358B) holds `Q_TOP`'s source (P-MOSFET LBSS84) at the middle wire, so `R_TOP_E` (70k: 10k + 10k + two
100k in parallel) carries (VBAT − MID)/R_TOP_E into `R_TOP_L` (13.7k), which `U_CMP_MID` half 2 compares with REF25
and which pulls FAULT_N itself. No transistor gain or VBE enters the trip. The op amp's supply is an MMBT5551 follower
on a 33 V zener fed by 47k through `Q_TOPS`, which the master switch turns on, so the stage draws nothing in storage.
REF25 is now a REF3425 (±0.15 %), and every resistor that sets a level is TNPW0603 0.1 % on the stability basis with
the 8000 h endurance figure (±0.38 %; `RTOL_TNPW` in `revb.py` gives the reason).

| | Closed form (V) | ngspice (V) | Window (V) | Verdict |
|---|---|---|---|---|
| Lower pack trips below | 12.598–12.826 (through the adapter's 1k) | 12.596–12.834 | 12.5–12.916 | pass |
| Upper pack trips below | 12.543–12.869 | 12.649–12.763 | 12.5–12.916 | pass |

- **12.5 V** is 2.5 V per cell, Milwaukee's M18 cutoff as the owner reports it (2026-12-09, source pending). A
  teardown of an older XC pack shows a cell monitor with no discharge switch, so the board is the cells' only guard.
- **12.916 V** is half the INA237's lowest 10S cutoff at its lowest setting (P62: 2.6 V per cell, 26.0 V, error
  0.6 % + 11 mV, SBOSA20A p.5), so two balanced packs reach the main cutoff first wherever firmware sets it from 2.6 to
  2.8 V per cell.
- The SPICE trips use TI's LM358B and LM2903B models with the offset and bias limits added as sources, at −40, 25 and
  85 °C and the two extreme corners plus nominal; the largest gap to the closed form at the same corner is
  8.7 mV (the models' own typical bias, which the closed form does not add). The lower stage's SPICE top sits
  8 mV above its closed form for that reason and is still inside the window.
- **Middle-wire presence.** `R_PRS_T`/`R_PRS_B` halve `U_TOP`'s output (the middle wire less Q_TOP's VSG) onto
  `Q_LWEAK` half 1; half 2 is MODE14 (MID_OK low). In series they pull FAULT_N when the lower pack is weak and a
  middle wire is present. Present for certain above 10.3 V, absent for certain below 2.0 V (thresholds
  of BSS84 0.8–2.0 V and 2N7002DW 1.0–2.0 V, widened for temperature, ours). An open wire or a 12S–14S pack reads
  0 V and selects only MODE14. A lower pack between the two levels may read either way; the 12S/13S cutoff then
  stops the battery, because a full upper pack (21 V) plus 10.3 V is below that cutoff's lowest level (32.59 V).
- **G3 stand-in.** 49.9k/61.9k, TNPW 0.1 %, equal halves under the board's 253.3k. Such a battery stops at
  25.20–25.89 V, the first of the two stages to trip. The top is above the INA237's lowest 10S cutoff (25.83 V), so
  firmware sets BUVL at 2.61 V per cell or more for a two-wire battery. Adapters built with 49.9k/73.2k must be rebuilt.
- **Filters.** `C_MID` 1 µF (with 40.1 kΩ, 40 ms) and `C_TOP` 4.7 µF (with 13.7 kΩ, 64 ms), at least 24.6 ms after
  tolerance, temperature and bias, against P57's 20.5 ms. The SPICE runs use 100 nF so each settles in 0.1 s; where
  ngspice finds no operating point with the LM358B model (a few bisection steps), the same circuit is started from
  zero with ramped sources (`weak_tran`, recorded per run as `method`).
- **Faults** (`results/weak.json`; −40, 25 and 85 °C; nominal, high and low MOSFET thresholds):

| Case | MID_OK | FAULT_N (this stage) | MODE14 |
|---|---|---|---|
| two 5S packs at 15.0 V each | high | high | low |
| two 5S packs at 21.0 V each | high | high | low |
| open middle wire, 10S pair at 42 V | low | high | high |
| open middle wire, 12S at 36 V | low | high | high |
| open middle wire, 12S at 50.4 V | low | high | high |
| open middle wire, 13S at 54.6 V | low | high | high |
| open middle wire, 14S at 58.8 V | low | high | high |
| G3 stand-in, 10S at 26 V | high | high | low |
| G3 stand-in, 10S at 42 V | high | high | low |
| full upper 21 V, lower dead at 0 V | low | high | high |
| full upper 21 V, lower at 2 V | low | high | high |
| full upper 21 V, lower at 6 V | low | either (threshold corner) | high |
| full upper 21 V, lower at 10.5 V | low | low | high |
| full upper 21 V, lower at 12.3 V | low | low | high |
| full lower 21 V, upper at 4.5 V | high | low | low |
| full lower 21 V, upper at 8 V | high | low | low |
| full lower 21 V, upper at 12.3 V | high | low | low |
- Not run: the middle wire live with the main lead absent; `revb.py` gives the reason (the LM358B inputs are rated to
  40 V unpowered, FAULT_N is low, nothing runs). The bench checks it.

## 4a. Whole-pack undervoltage chain (P60, P62)

`U_CMP_A` half 1 through the E-stop loop: `R_LOOP_1` + `R_LOOP_2` (TNPW 10k each), `R_LOOP_WET` (TNPW 10k), `R_UV_SER`
(16.85k: 10k + two 13.7k in parallel), `R_UV_BOT` (10k), the 12S/13S leg `R_UV_14S` (23.33k: 10k + 10k + three 10k in
parallel) and the 14S leg `R_UV_14SB` (22k 1 %). D_LOOP's leakage at the trip is a 0–5 µA allowance (ours). Running
load R_DONE + R_LATCH, ending at LATCH_X (4.10–5.25 V: D_CLR's drop above FAULT_N, which R_WIN_PU loads while WIN is
low); start load R_DONE to about 0 V. Until 2026-12-09 both models ended R_LATCH at 0 V, which read 0.10 V high at the
pack (Neon pin review R7). The closed form also takes the comparator's 0–50 nA input current as its own corner and
R_ARM_PD, R_DONE and R_LATCH at the 1 % thick-film basis. `results/chain.json`, the LM2903B model, −40, 25 and 85 °C:

| Setting | Closed form (V) | ngspice (V) | Limit |
|---|---|---|---|
| 10S running | 24.97–25.75 | 24.98–25.74 | ≥ 24.97 (2.497 V per cell, owner-accepted 2026-12-09) and < 25.83 |
| 10S start | 26.23–27.11 | 26.28–27.05 | ≤ 33 |
| 13S running | 32.49–33.49 | 32.50–33.47 | ≥ 32.46 and < 33.59 |
| 13S start | 34.06–35.19 | 34.12–35.12 |  |
| 14S running | 40.21–41.98 | 40.22–41.96 | ≥ 35.0 |
| 14S start | 42.10–44.06 | 42.18–43.97 | ≥ 42.0 (H6) |

The ngspice runs (nominal R_ARM_PD and R_DONE, so their start bands are narrower) agree with the closed form within
6.5 mV. The 10S and 13S tops are below the INA237's lowest
cutoffs (25.83 V and 33.59 V at 2.6 V per cell), so the chain never stops a balanced battery first. 12S shares the
13S leg (up to 2.80 V per cell) and 14S stays above the INA237 (2.88–3.00 V per cell); verify.py records both as soft.

## Comparator input range

TI's LM2903B model sends its output to mid-supply when an input is within 2 V of VCC; the part's common-mode range
ends there too. At every threshold, both inputs of every new stage are near 2.5 V (VCC 5 V for the ready and
weak-pack stages; VCHOP 13–15 V for the brake). Away from the threshold one input can leave the range: PR_SNS reaches
7.2 V with the rail empty, TOP_SNS 9.6 V with an open middle wire at 58.8 V, MID_SNS 4.2 V at a full lower pack, BK_OUT 10.8 V with the pack absent at 60 V and
16.8 V at a 97 V clamp peak. In each case the other input is REF25 or REF_CHOP, inside the range. The datasheet
covers this case (SLCS005AH 5.6, note 1): "only one input needs to be in the valid common mode range, the other input
can go up the maximum VCC level and the comparator provides a proper output state". The input rating is 38 V
regardless of VCC (5.1). The model does not follow the note, so the ready runs take the trip at the last low-to-high
edge, and the fault results are read against the datasheet.

## 5. Precharge timing with the TPS2490 power limit (`precharge.py`)

Sim 7 (`../REPORT.md` section 13) showed that with PROG on VREF the TPS2490 limits power above about 40 V across
`Q_PCH`, and that at the datasheet's power-limit corner (VCL 17 of 25 mV, −32 %, SLVS503F 6.5, the only published
accuracy; none is given at VPROG 4 V) the slowest 58.8 V ramp takes about 1.32 s, past rev A's shortest window (stated 0.86 s; 0.72 s by the corrected form below)
and 1.10 s shortest fault time. Rev B keeps `R_PCH_SENSE_TOP` at 47 Ω, so the shorted-rail current does not rise, and
lengthens the window and the timer:

- `R_CW_DIS` 150k → 300k (Basic): arm window 1.58–3.68 s (`C_WIN` 10 µF X5R −30/+20 %, rail 4.75–5.35 V). The re-arm
  wait, set by `R_CW_T`, is unchanged at 3.2 s or more. The window's time constant is (`R_CW_DIS` ∥ `R_CW_T`) ×
  `C_WIN`, because `R_CW_T` keeps feeding `C_WIN` during the window. `pdn/sim.py` and `verify.py` had used
  `R_CW_DIS` × `C_WIN`; `sim.py`'s ngspice run of the start logic (G7: the window after a 14 s wait from power-on,
  capacitor −30 %) gave 1.23 s with 240k against the 1.32 s needed, which found the error. By the corrected form rev A's
  shortest window was 0.72 s, not 0.86 s.
- `Q_WIN_END` (2N7002, gate on DONE_G) with `R_WIN_END` 1k ends the window when the motors start. Without it, a fault
  inside the longer window (a 1 ms over-current pulse, or the E-stop opened for 1 ms) let the start path set the latch
  again while the window was still open, and `sim.py`'s latch cases restarted the motors.
- `C_PCH_TIMER` 22 µF → two 22 µF in parallel: fault time 2.19–14.0 s, so the window always ends a shorted rail.
- Firmware arm allowance (`soft_power_round2.ARM_LIMIT_S`) 0.75 → 1.55 s.
- **555-form window (2026-12-09).** On the stability basis (1 % thick film 3.65 %) and with the slower ready stage
  (`R_PR_E` 82k; slowest ramp 1.58 s, 1.594 s with the gate delay) the window above became 1.52–3.87 s and missed
  both rows. `U_CMP_A` IN2− now takes 0.385 of `+5V_PRI` from `R_WTH_T`/`R_WTH_B` (240k/150k 0.1 %), the rail that
  charges `C_WIN`, and `R_CW_T` (now 680k) feeds `C_WIN` through `CW_SW` and `R_CW_DIS`, so `Q_ARM` discharges
  `C_WIN` through `R_CW_DIS` (300k 0.1 %) alone. The window is `R_CW_DIS`·`C_WIN`·ln(1/k), free of the rail and of
  `R_CW_T`: 1.945–3.597 s over every corner (capacitor −30/+20 %, rail, 4 mV, 0–50 nA, each resistor on its
  stability basis); WIN rises 32 ms after arming (FAULT_N release, ngspice), so the TPS2490 sees 1.913 s or
  more, 1.20× the slowest ramp, and at most 3.60 s against `Q_PCH`'s 3.66 s row; re-arm 3.13 s or more. The capacitor's
  1.71× is most of the 1.93× the two rows allow (`pdn/CHANGES.md`). The tables below are rerun on this window.

TI's model is typical-only. Each corner is put into it by scaling `R_PCH_CS` so the model's 50 mV current limit gives
the corner's current limit, feeding `R_PCH_PROG` from k × VREF so the corner's power limit follows, and scaling the
timer capacitors to the corner's fault time. Driving PROG from an ideal source instead removes the model's limit
altogether, so the 47k stays in place. The closed form is `pdn/soft_power.ramp_limited`.

| 58.8 V, 5.32 mF, 0.48 A | TI model | Closed form | Shortest window / ready | Shortest timer / ready | Timer at ready (of 4.0 V) |
|---|---|---|---|---|---|
| slow corner | 1.451 s | 1.581 s | 1.34× (1.23× closed form) | 1.51× (1.39×) | 2.49 V |
| typical | 0.491 s | 0.505 s | | | 0.15 V |
| fast corner | 0.329 s | 0.343 s | | | 0.10 V |

| Shorted rail | Current, model (closed form) | Power | Time | Energy | Tj, 90 °C case | Hot DC SOA margin |
|---|---|---|---|---|---|---|
| fast corner, 58.8 V, window's longest | 1.180 A (1.217) | 68.2 W | 3.60 s | 245 J | 117 °C | 1.41× |
| slow corner, 48 V (bench screen) | 0.513 A (0.508) | 24.3 W | | | | |
| typical, 48 V (bench screen) | 0.918 A (0.939) | 43.2 W | | | | |

- **Junction.** The longer try does not lower the junction margin: by 0.5 s the junction is at its steady rise
  over the case (Infineon Diagram 4: 0.38 K/W at 0.1 s, 0.40 K/W at 1 s). `pdn/verify.py` keeps its conservative
  1.30 A, 76 W figure: 1.25× hot DC SOA margin and 278 J per try.
- **Heatsink.** One failed try puts at most 278 J into the heatsink and board (67 J/K; `layout/pdn/NOTES.md`), 4.2 K.
  From the 51.4 °C bay ceiling, 9 back-to-back tries with no cooling reach the 90 °C case that every SOA figure
  assumes. Rev A's 145 J allowed 17. A person can retry at most every 6.6 s (3.60 s window and 3 s re-arm wait).
  Continuous retries would settle near 127 °C (1.8 K/W), so the firmware should refuse to arm for 2 minutes after
  three failed precharges; that is the heatsink's time constant. The supervisor already never re-arms by itself (P47).
- **Timings.** The window's longest end (3.60 s) is under the D91/P46 hard-off press (4.1 s or more), and the re-arm
  wait is unchanged.
- **Bench screen** (`BRINGUP-pdn.md` step 3). From 48 V into a shorted rail the 47 Ω part draws 0.92 A typical. At the
  −32 % corner it draws 0.53 A, and the slowest ramp then still fits. A board drawing less is outside the datasheet's
  spread.
- **The structural option** (PROG divided below VREF, a deliberate lower power limit sized from Equation 3) was not
  taken. The power limit's spread comes from VCL (±32 %), not from VPROG, so a lower setting keeps the same relative
  spread and lengthens the slow ramp further. It would trade a cooler shorted-rail try for a longer window.

## Unproven, for the bench and test board

- The trigger and release levels on real DMMT5401 pairs. The DMMT5401 has no maker's model; onsemi's MMBT5401 model
  stands in for both halves. The pair's VBE match is specified only at 10 mA.
- The temperature behaviour. Every temperature claim here rests on the model's shape below 1 mA.
- The VBAT_RAW-dip trigger and the self-limiting behaviour on the real rail.
- The edge amplitudes on VBUS_MOTOR. They were swept, not extracted from the layout.
- The FORGE cutoff voltage.

Bench predictions are in `electronics/reviews/readiness/BRINGUP-pdn.md`, steps 3 to 5.

- The TPS2490 power limit's spread at VPROG 4 V. The datasheet states it only at 0.9 V and 2.4 V; the ±32 % here is
  that figure carried over. The bench screen checks one board, not the spread.

## References

`revb-inputs.csv` cites each input with its document, revision, page and URL. The main sources are:
- TI LM2903B, SLCS005AH (April 2025), and its model SLCJ011.
- TI LM4040-N, SNOS633N (August 2025).
- TI TPS2490, SLVS503F (February 2020), section 6.5 and equation 2; TI's model SLIM246 (`../refs.py` TPS2490LIB).
- Infineon IPB017N10N5LF datasheet Rev. 2.3, Diagrams 3 and 4, and its OptiMOS 5 LinearFET model (`../refs.py`).
- Diodes Inc. DMMT5401, DS30437 Rev. 9-2 (March 2024).
- onsemi MMBT5401LT1/D Rev. 16, and the MMBT5401LT1, MMBT5551LT1 and 1N4148WT model files (SHA-256 checked by
  `revb.py fetch`).
- Changjiang MMBT5401 (C8326).
- UNI-ROYAL 0603WAF, V.3, 12 Feb 2019, p.7 (`datasheets/uniroyal-0603WAF.pdf`, C25803).
- Yageo RT series, V.16, 6 May 2025, pp.8–9 (`datasheets/yageo-RT0603.pdf`, C122538).
- TI INA237, SBOSA20A, May 2022, p.5 (`datasheets/ti-INA237.pdf`).
