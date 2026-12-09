# Circuit simulations for the motor core board (`pdn`)

`REPORT.md` gives the method, validation, results, verdicts and references for every model and simulation.

These scripts check the motor core's power switches in ngspice against outside references: the makers' own
simulation models, run unchanged, and datasheet figures. Each script's docstring states its purpose, circuit,
method and independent bound; each simulation's inputs table cites the source of every input; `refs.py` lists the
source documents with revision, URL and hash. Bench predictions are in
`electronics/reviews/readiness/BRINGUP-pdn.md` (steps 4 and 7).

## Setup

The scripts need Python 3 with numpy, scipy and matplotlib, and KiCad's `libngspice.so.0` (ngspice 45.2) on the
library path. Nothing is installed system-wide.

```
python3 -m venv /tmp/sim-circuits-venv
/tmp/sim-circuits-venv/bin/pip install numpy scipy matplotlib
cd electronics/sim/circuits
/tmp/sim-circuits-venv/bin/python fetch_vendor.py
```

`fetch_vendor.py` downloads TI's and Infineon's model archives, checks each model file's SHA-256 against the
values in the script, and writes `inputs/vendor-manifest.json`. It also writes `vendor/tps2490_pwl.lib`,
`vendor/LM5050-1_pwl.LIB` and `vendor/UCC27517_TRANS_pwl.LIB`, TI's models with their TABLE sources as exact
`pwl()` sources, because ngspice rounds TABLE corners where PSpice interpolates linearly (REPORT.md sections 2
and 13). The circuit sims load these copies; TI's LM2903B model has no TABLE source and runs as shipped. It also downloads Ubuntu's ngspice package with
`apt-get download` and unpacks it into `vendor/ngspice-root` with `dpkg-deb -x`, because the XSPICE code models
that TI's models need are not part of KiCad. `vendor/` and `models/` are generated and not committed.

Run every script from this directory with the venv's Python, for example
`/tmp/sim-circuits-venv/bin/python sim2_reversal.py`.

## Scripts

| Script | What it does | Writes | Time |
|---|---|---|---|
| `spice.py` | Loads libngspice and the code models, runs a netlist and returns numpy arrays. `robust()` retries with looser solver settings (never a changed circuit) and records the setting used. | — | — |
| `refs.py` | The source documents: maker, number, revision, URL and hash. `cite()` writes the `source` column of the inputs tables. | — | — |
| `hyg015.py` | The HYG015N10NS1TA model built from its datasheet (output curves, Rds(on), body diode, capacitances, gate charge) and the datasheet thermal impedance. `python hyg015.py` prints the fitted parameters. | — | 1 s |
| `validate_hyg015.py` | Compares the HYG015 model, Infineon's IPT015N10N5 model and the hand-set model in `layout/pdn/brake_edge.py` with the HYG015 datasheet. | `results/hyg015-validation.json`, `plots/hyg015-validation.png` | 2 min |
| `validate_vendor.py` | Runs TI's LM5050-1, LM2903B and UCC27517 models at their datasheet test conditions. | `results/vendor-validation.json`, `plots/vendor-validation.png` | 1 min |
| `tps48111.py` | The behavioural TPS48111-Q1 gate stage and trip model; `python tps48111.py` checks it against the datasheet. | `results/tps48111-validation.json` | 5 s |
| `sim2_reversal.py` | Sim 2: the ideal-diode transistors when braking turns into motoring. `python sim2_reversal.py bench` writes the bench prediction. | `inputs/sim2-inputs.csv`, `results/sim2-reversal.json`, `results/sim2-bench.json`, `plots/sim2-reversal.png` | 6 min (Infineon cases are slow) |
| `sim4_turnoff.py` | Sim 4: the three main switches turning off at the trip and at E-stop. `main()` is the first sweep at 22 Ω; `design [R ...]` runs 22–150 Ω at the extracted loops (with resistances given, only those, merged into the results); `raised` runs the fitted 120 Ω at a 340–469 A trip; `bench` writes the bench E-stop prediction; `pins` runs the controller's drain-side pins with the candidate filters (REPORT.md section 12) and `bench-pins` the fitted filter at the bench E-stop; `inputs` rewrites the inputs table only. | `inputs/sim4-inputs.csv`, `results/sim4-turnoff.json`, `plots/sim4-turnoff.png`; `results/sim4-design.json`, `sim4-raised.json`, `sim4-bench.json`, `sim4-pins-all.json`, `sim4-bench-pins.json` | 5 min; design 40 min, raised 8 min, bench 3 min, pins 25 min, bench-pins 6 min (three processes) |
| `loop_inductance.py` | The main-switch and brake commutation loops from the routed copper: `post.py`'s upper bound and a partial-inductance estimate with the return under the forward copper. Needs KiCad's pcbnew and shapely: run it with `electronics/tools/.venv/bin/python`. | `inputs/loop-inputs.csv`, `results/loop-inductance.json`, `plots/loop-inductance.png` | 3 min |
| `sim7_precharge.py` | Sim 7: the precharge (TPS2490 `U_PCH_LIMIT`, IPB017N10N5LF `Q_PCH`) built from the board netlist, with TI's and Infineon's models. `validate` runs both models at their datasheet test conditions; `scenarios` runs 30/42/58.8 V packs, three rail capacitances, 0 and 0.48 A standby and a shorted rail, then the closed-form tolerance corners; `corners` runs the corners only. | `inputs/sim7-inputs.csv`, `results/sim7-validation.json`, `results/sim7-precharge.json`, `plots/sim7-validation.png`, `plots/sim7-precharge.png` | 2 min |
| `sim_brake.py` | Brake chopper turn-off: re-runs `brake_edge.py`'s netlist, then swaps in the datasheet transistor model and TI's driver and comparator models. | `inputs/brake-inputs.csv`, `results/brake-crosscheck.json`, `plots/brake-crosscheck.png` | 10 min |

Each simulation writes its inputs table before it runs. The table's columns are name, value, unit, source, kind
(vendor-model, datasheet, measured, physics, our-estimate or our-limit) and confidence.

## Files

- `inputs/hyg015-datasheet.csv`: points read from the HYG015N10NS1TA datasheet figures, with page and figure.
- `inputs/vendor-manifest.json`: URL and SHA-256 of every vendor model file.
- `results/superseded/`: earlier result files kept for reference.
