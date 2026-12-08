# Scenario simulations for the motor power boards

These scripts check the motor core (`electronics/pdn`) and the computer supply (`electronics/pdn2`) against what the robots do: start-up, standing, posing, trotting, jumping, landing, walking down a slope, E-stop and shutdown. Tinfox is simulated in MuJoCo. The heavier robots have no model yet, so they get physical envelopes instead. `REPORT.md` gives the method, the validation of each model against an outside reference, the results and their limits.

The bench measurements that test these models are in `electronics/reviews/readiness/BRINGUP-pdn.md` section 8 and `BRINGUP-pdn2.md` section 10.

## Setup

The scripts need Python with numpy, scipy, matplotlib and mujoco. The Tinfox CAD environment has all four:

    PY=/home/sunil/git/oddstride/tinfox/solidcraft/.venv/bin/python
    cd electronics/sim/scenarios

`thermal.py compute` also needs KiCad's Python module and shapely, which are in the electronics environment (`electronics/tools/.venv/bin/python`). It reads the routed board from `electronics/tools/out/pdn/pdn.kicad_pcb`.

Traces (`results/**/*.npz`) are not committed. Regenerate them in the order below; each step reads the previous step's output.

## Scripts, in run order

| Script | What it does | Command | Writes |
|---|---|---|---|
| `motor.py` | RobStride RS06, RS03 and RS04 electrical model: joint torque and speed to battery-side power, at a low-loss and a high-loss end. Run directly, it predicts the 48 V torque-speed tables from the motor constants and reports the error. | `$PY motor.py` | `results/motor_validation.json`, `figures/motor_tn_validation.png` |
| `bus.py` | Averaged bus model: battery, ideal diode, hot-swap with its overload timer, capacitor banks, brake chopper, PDN2 load and the power-sequence state machine. A library; other scripts call `simulate()`. | (imported) | |
| `crosscheck_simpy.py` | Runs `bus.py` on the precharge and switch-on cases of `electronics/pdn/sim.py` and compares the two, with a closed-form value beside each. | `$PY crosscheck_simpy.py` | `results/crosscheck_simpy.json` |
| `tinfox_scenarios.py` | Runs eleven Tinfox scenarios in MuJoCo at 0.5, 1 and 2 times the nominal joint gains, with torque limited by the RS06 torque-speed envelope at 36 V. Checks each run's energy balance and the standing torques. | `$PY tinfox_scenarios.py` (all) or `$PY tinfox_scenarios.py crouch_jump` | `results/tinfox/*.npz`, `results/tinfox/checks.json` |
| `run_bus.py` | Converts each scenario's joint torques and speeds to battery power with `motor.py`, runs `bus.py` at four ends of the unknowns (overvoltage at 42 V and 58.8 V, current at 36 V hot and cool), and keeps the hardest loss and voltage traces. | `$PY run_bus.py` | `results/bus_scenarios.json`, `results/losses_*.npz`, `results/vbat_prot_*.npz` |
| `sensitivity.py` | Pack resistance (15, 30, 60 mΩ) and winding temperature against battery sag, shunt current and the trip levels, for the scenarios that draw most. | `$PY sensitivity.py` | `results/sensitivity.json` |
| `uv_filter.py` | The undervoltage cutoff with its sense filter (`C_UV_FILT`): every scenario at HOT-36 and COOL-36 for time constants 0-39 ms, and the low-pack response. | `$PY uv_filter.py` | `results/uv_filter.json` |
| `jump_sweep.py` | Pack current against jump height, from a 2 cm hop to the 22 cm scripted jump, with an independent per-joint sum at the peak. | `$PY jump_sweep.py` | `results/jump_sweep.json`, `figures/jump_current.png` |
| `heavy.py` | Envelopes for the load quadruped and the two bipeds: descent power, landing energy, every joint braking or motoring at its rated corner. | `$PY heavy.py` | `results/heavy.json` |
| `pdn2_line.py` | PDN2's LM5146 buck loop with the input voltage as a second input. It is validated against TI's measured load steps, then driven with the worst battery waveforms. | `$PY pdn2_line.py` | `results/pdn2_line.json`, `figures/pdn2_*.png` |
| `thermal.py` | Validates the board thermal solver against Infineon's TOLL junction-to-ambient figure. Then it feeds the scenario losses and the hottest jump's current trace into the main-switch and brake thermal models. | `$PY thermal.py jumptrace`, then `../../tools/.venv/bin/python thermal.py compute`, then `$PY thermal.py plot` | `results/thermal.json`, `figures/thermal_*.png` |

A full run takes about two minutes. `thermal.py compute` adds about 20 minutes.

## Inputs

Every value a script uses that is not computed comes from a table in `inputs/`:
- `motors.csv` holds the actuator constants.
- `bus.csv` holds the battery, board and sequence values.
- `sources.csv` lists the documents they cite, with revision and URL.

Each row gives the value, unit, source, kind and confidence. The kinds are vendor model, datasheet, measured, physics, our estimate and our limit. Values marked as ours come from this repository's design files. They are cited by file and line, and they are claims to check, not outside truth.
