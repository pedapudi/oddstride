# Motor core rev B sense stages (decision P59)

`revb.py` proves the four stages that rev B of the motor core (`pdn`) uses in place of the 0.1 % resistor dividers
and the ADR02A reference. `REPORT.md` gives the method, results, verdicts and the remaining bench items.

Each stage has two independent answers:

- a **closed-form bound**, written in `revb.py` from datasheet limits (resistor tolerance, reference and comparator
  limits, the transistors' gain and VBE ranges), evaluated at every corner;
- an **ngspice run** of the same circuit with the makers' models, run unchanged: TI's LM2903B (`lm2903b.lib`,
  SLCJ011; it has no TABLE sources), onsemi's MMBT5401, MMBT5551 and 1N4148WT models.

The script reads every circuit value from `electronics/pdn/parts.csv`, so a value change is checked on the next run.
`revb-inputs.csv` lists every input with its source, revision, page and URL, and how sure we are of it.

## Run

Set up the venv as in `../README.md` (numpy, scipy, matplotlib and KiCad's ngspice). `revb.py` downloads the onsemi
model files and TI's LM358B model (SLOM472C, from its zip) itself into `../vendor/` and checks their SHA-256; it does not touch `../fetch_vendor.py`.

```
cd electronics/sim/circuits/revb
/tmp/sim-circuits-venv/bin/python revb.py all       # several minutes; runs 4 processes
/tmp/sim-circuits-venv/bin/python revb.py brake     # or: faults, edges, ready, weak, chain, dividers, plot, inputs
```

Outputs: `results/*.json` (every run and its corner), `plots/revb.png`, `revb-inputs.csv`.

`precharge.py` checks rev B's precharge timing (longer arm window and fault timer) at the TPS2490's power-limit
corners. It builds the stage with `../sim7_precharge.py` (TI's TPS2490 model as `tps2490_pwl.lib`, Infineon's
IPB017N10N5LF model; inputs in `../inputs/sim7-inputs.csv`) and writes `results/precharge.json`:

```
/tmp/sim-circuits-venv/bin/python precharge.py
```

`electronics/pdn/verify.py` repeats the divider and wiring arithmetic and carries the trigger bands from
`REPORT.md` as fixed numbers; `electronics/pdn/sim.py` uses the same bands for the brake and hand-off models.
