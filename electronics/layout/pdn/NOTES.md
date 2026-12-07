# Board 1 MOTOR CORE (pdn) layout notes

**Status.** One INA237 (D99) reads the shunt current and the battery voltage. The motor core uses the D91 momentary button, hardware long-press cutoff and service lockout. KiCad reports zero errors, opens and parity differences. All 16 copper widths pass. The return measures 28.0 mm, the protected feed to the AUX fuse 10.8 mm and the fuse-to-link feed 13.8 mm. The D88 bank loads precharge to 5.3158 mF against 5.32 mF allowed. Its RS02 bench criterion remains 120 µF effective per motor. [Button checks and stock](report-4.md#d91-fitted-power-button) · [Ripple criterion](report-4.md#d88-distributed-bank-and-rs02-bench-criterion)

## D102 link rebuild (2026-12-06)

`../pdn2/link_xt30.py pdn` replaces J_LINK (Mini-Fit) with J_LINK_PWR (XT30(2+2)) and J_LINK_SIG (GH 5) in the same east-edge space. It reshapes the VBAT_AUX pour and the 'No tracks: VBAT_AUX approach' rule area to end at J_LINK_PWR pin 1, and reroutes the link signals and the ESTOP loop. The board generators in this folder (`place_pdn.py`, `copper.py`, `finish_pdn.py`, `fixups.py`, `review.py`) still describe the Mini-Fit and are references; the adopted board is the source. Results are in [the change record](../../pdn/CHANGES.md). Renders: `renders/link/`.

## D99 single monitor

Run from `electronics/` on the D91 board. The script removes `U_BAT_MON`, `C_BATMON` and `R_INA_VBUS` with their escapes, regenerates the schematic, moves `U_PDN_INA238` pin 8 to `VBAT_PROT` (0.3 mm: via at (31.2, 57.45), In1 to the stitch via at (37.95, 67.45)) and refills. Power-path widths and the placement review are unchanged. DRC with parity: 0 errors, 0 unconnected, 0 parity, 23 warnings. [Circuit and datasheet check](../../pdn/CHANGES.md#d99-one-ina237-for-current-and-battery-voltage-2026-12-06)

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:layout/pdn OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p tools/out/pdn/.work/d99/source
git show dad58b1:electronics/tools/out/pdn/pdn.kicad_pcb > tools/out/pdn/.work/d99/source/pdn.kicad_pcb
taskset -c 0-1 tools/.venv/bin/python layout/pdn/single_monitor.py --base tools/out/pdn/.work/d99/source/pdn.kicad_pcb   # the D91 board; stages tools/out/pdn/.work/d99
taskset -c 0-1 kicad-cli pcb drc --format json --severity-all --schematic-parity -o tools/out/pdn/.work/d99/drc.json tools/out/pdn/.work/d99/pdn.kicad_pcb
taskset -c 0-1 tools/.venv/bin/python layout/pdn/single_monitor.py --install
taskset -c 0-1 tools/.venv/bin/python layout/pdn/measure.py tools/out/pdn/pdn.kicad_pcb --json layout/pdn/final-widths.json
```

## D91 fitted rebuild

Run from `electronics/`. The input PCB is the saved D88 board. The fitted circuit tables select the D91 parts. The placement pass checks the new footprints against the original vias and rule areas before adding signal tracks. The precheck directory needs copies of the fitted project, rules and footprint table. The final script refills the six layers. The placement and routing commands regenerate the schematic from the same circuit tables.

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:layout/pdn OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
board=tools/out/pdn
source_board="$board/.work/d91/source/pdn.kicad_pcb"
trial="$board/.work/d91-compact/precheck"
mkdir -p "$trial"
cp "$board/pdn.kicad_pro" "$board/pdn.kicad_dru" "$board/fp-lib-table" "$trial/"
cp -R pdn/lib.pretty "$trial/"
taskset -c 0 tools/.venv/bin/python layout/pdn/fit_button.py "$source_board" "$trial/pdn.kicad_pcb" --placement
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$trial/drc.json" "$trial/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/fit_button.py "$source_board" "$board/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --all-track-errors --schematic-parity -o "$board/checks-drc.json" "$board/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python pdn/verify.py
taskset -c 0 tools/.venv/bin/python pdn/cross_check.py
taskset -c 0 tools/.venv/bin/python pdn/sim.py
taskset -c 0 tools/.venv/bin/python layout/pdn/measure.py "$board/pdn.kicad_pcb" --json layout/pdn/final-widths.json
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$board/pdn.kicad_pcb" --json layout/pdn/final-placement.json --out layout/pdn/placement-review.svg
```

## D88 bank rebuild

Run from `electronics/`. Use the saved pre-bank layouts and the fitted circuit tables. Copy each original project and rule file before regenerating the schematic and refilling copper.

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:layout/pdn OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
pdn_d88="$PWD/tools/out/pdn/.work/d88-fit/rebuild"
breakout_d88="$PWD/tools/out/breakout6/.work/d88-fit/rebuild"
mkdir -p "$pdn_d88" "$breakout_d88"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_d88/"
cp tools/out/breakout6/{breakout6.kicad_pro,breakout6.kicad_dru,fp-lib-table} "$breakout_d88/"
cp -a tools/out/pdn/lib.pretty "$pdn_d88/"
cp -a tools/out/breakout6/lib.pretty "$breakout_d88/"
taskset -c 0 tools/.venv/bin/python layout/pdn/fit_distributed_bank.py tools/out/pdn/.work/hold-ripple/pcb/pdn.kicad_pcb "$pdn_d88/pdn.kicad_pcb" --contract pdn
taskset -c 0 tools/.venv/bin/python layout/pdn/fit_distributed_bank.py tools/out/breakout6/.work/d88-fit/source/breakout6.kicad_pcb "$breakout_d88/breakout6.kicad_pcb" --contract pdn/breakout6
taskset -c 0 kicad-cli pcb drc --severity-all --schematic-parity --format json -o "$pdn_d88/drc.json" "$pdn_d88/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --severity-all --schematic-parity --format json -o "$breakout_d88/drc.json" "$breakout_d88/breakout6.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_d88/pdn.kicad_pcb" --out "$pdn_d88/placement.svg" --json "$pdn_d88/placement.json"
taskset -c 0 tools/.venv/bin/python layout/breakout6/measure.py --pcb "$breakout_d88/breakout6.kicad_pcb" --out "$breakout_d88/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_d88/pdn.kicad_pcb" --json "$pdn_d88/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_d88/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_d88/main60.json" --no-map
taskset -c 0 timeout 550 tools/.venv/bin/python tools/post.py pdn/breakout6 --pcb "$breakout_d88/breakout6.kicad_pcb" --spec layout/breakout6/post-spec-far30.json --out "$breakout_d88/far30.json" --no-map
taskset -c 0 tools/.venv/bin/python pdn/verify.py
taskset -c 0 tools/.venv/bin/python pdn/cross_check.py
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/sim.py
taskset -c 0 tools/.venv/bin/python pdn/distributed_ripple.py --mismatch --bench
```

## Hold-up tolerance rebuild

Run from `electronics/`. The input is the saved dual-comparator board. Use the current motor-core circuit tables and the fitted project and rules.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/hold-ripple/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/fit_hold_timing.py tools/out/pdn/.work/d85-rc/board/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/main60.json" --no-map
taskset -c 0 tools/.venv/bin/python pdn/verify.py
taskset -c 0 tools/.venv/bin/python pdn/cross_check.py
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/sim.py
taskset -c 0 tools/.venv/bin/python pdn/distributed_ripple.py --mismatch
```

## Computer feed ramp trial

D102 (2026-12-06) note: the trial below was written for the Mini-Fit link. The link-presence loop now runs through J_LINK_PWR (XT30(2+2)) pins 3 and 4, beside the ground contact; VBAT_AUX is pin 1. Amass gives no mating order for the 2+2, so the conclusion stands: a slow insertion can close the loop before the feed contact seats. The trial's slot beside the fuse clips was measured on the Mini-Fit layout and must be re-measured. The original analysis follows. The existing link-presence circuit reads continuity through J_LINK pins 8 and 16. Those contacts occupy the same end of the header, while the five VBAT_AUX contacts occupy the other end. The connector drawings specify one mating contact length. A partly inserted plug can close the loop before a feed contact seats. A longer debounce covers a longer interruption during insertion, with no upper bound on how long a user can pause. On withdrawal the same contacts can open in either order. Preventing a live connection requires a latch signal, sequenced pilot contacts, or a feed that stays limited until it verifies downstream precharge. The existing fitted-board procedure connects J_LINK before applying battery power. [Fitted connector drawing](https://datasheet.lcsc.com/datasheet/pdf/0cdeea283c76abe596cbc0c4acf3f98e.pdf?productCode=C22367875#page=17) · [Molex 5569 contact specifications](https://www.molex.com/en-us/products/series-chart/5569)

The trial uses an asymmetric qualifier on the existing loop. It charges the enable timer when the loop closes and discharges it through a diode when the loop opens. The local 5 V regulator takes power before the new switch, so the circuit can start when the computer feed is off. The model gives 5.3–84.6 ms to qualify closure. Enable discharges in 0.12 ms after the detector changes state, excluding the detection and gate turn-off delays. The controller's power-good output holds AUX_EN low until the feed rises. Its minimum deglitch time leaves 1.52 ms beyond the calculated ramp endpoint before cable settling. This timing uses a 6 nF allowance for MOSFET capacitance and an 80 nA reset-diode leakage assumption. [TPS2490 timing and slew control](https://www.ti.com/lit/ds/symlink/tps2490.pdf) · [Calculation](../../pdn/aux_feed.py)

The two 47 nF C0G capacitors in series set the gate capacitance to 23.5 nF. The 22 µA nominal charging current gives 0.936 V/ms, with a calculated 0.488–1.571 V/ms range. At 58.8 V the rise takes 37.4–120.4 ms. The current pdn2 input has 220 µF of polymer capacitance, fifteen 2.2 µF ceramics and a 100 nF bypass. Its maximum capacitance is 305.9 µF. The controlled ramp gives 0.481 A total input current and 0.415 A in the damped reservoir. One 220 mΩ damper dissipates 0.038 W at that peak. If a feed contact closes after the local ramp ends, the same modeled network can draw 198 A through the reservoir and dissipate 8.74 kW in one damper. [Fitted input and link inductance](../pdn2/NOTES.md#motor-core-feed-requirements) · [Ramp and late-contact results](../../tools/out/pdn/.work/aux-feed/ramp.log)

The top-side slot between the fuse clips and J_LINK measures 5.56 mm between courtyards. The 5.66 mm BSC040N10NS5 courtyard overlaps the adjacent footprints. A trial with two smaller CSD19537Q3 switches fits the slot. The trial's gate-to-source pad clearance is 0.14 mm against 0.20 mm required, and the single-device hot-short safe operating area remains unqualified. Its partial copper gives 178 DRC errors, including 27 courtyard overlaps, and 34 opens with zero parity differences. The trial remains outside the fitted board. [MOSFET safe operating area](https://www.ti.com/lit/ds/symlink/csd19537q3.pdf#page=6) · [Trial files and DRC](../../tools/out/pdn/.work/aux-feed/) · [Trial part stock](../../tools/out/pdn/.work/aux-feed/trial-stock.csv)

The fitted board and its rule files match the qualified shutdown revision byte for byte. The recheck gives zero DRC errors, opens and parity differences, with 22 warnings. All 15 width checks, 382 circuit checks, 13 cross-board checks and 305 simulations pass. Placement passes 62 of 70. The 48 existing open circuit-validation items still require evidence. [Fitted recheck](../../tools/out/pdn/.work/aux-feed/baseline/)

## Dual-comparator shutdown rebuild

Run from `electronics/` with the saved round-five PCB and the current motor-core circuit tables. The script routes the master-sense and hold signals, rebuilds the schematic and refills the board under the existing rules.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/d85-rc/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/soft_off_rc.py tools/out/pdn/.work/pisi-round5/generic/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/main60.json" --no-map
taskset -c 0 tools/.venv/bin/python pdn/verify.py
taskset -c 0 tools/.venv/bin/python pdn/cross_check.py
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/sim.py
```

## Stalled-ramp cutoff rebuild

Use the saved round-four PCB as input. The script fits the 0805 bias resistor, regenerates the schematic and refills the board under the same project and rule files.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/d85-off/precharge-rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a pdn/lib.pretty "$pdn_stage/"
taskset -c 0 env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools tools/.venv/bin/python layout/pdn/soft_off_precharge.py tools/out/pdn/.work/pisi-round4/pcb/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
```

## Brake rebuild

Apply the local gate-drive and sense-filter changes to the saved fitted precharge board. The script regenerates the schematic from the motor-core circuit tables and refills the board.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/pisi-round4/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a tools/out/pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/pisi_round4.py tools/out/pdn/.work/soft-adopt/qualified/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/main60.json" --no-map
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/pisi_brake_thermal.py "$pdn_stage/pdn.kicad_pcb" "$pdn_stage/brake-thermal.json" 9.3459 --drive-thermal "$pdn_stage/main60.json"
taskset -c 0 tools/.venv/bin/python pdn/verify.py
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/sim.py
```

## Fitted precharge rebuild

The saved board is the PI/SI round-three result. The rebuild applies the accepted precharge trial's copper changes, then routes the pulse-rated shunt, the divided sense input and the OUT clamp from the fitted circuit tables.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/soft-adopt/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a tools/out/pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/soft_adopt.py tools/out/pdn/.work/soft-adopt/base/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/thermal.json" --no-map
taskset -c 0 tools/.venv/bin/python pdn/verify.py
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/sim.py
```

## PI/SI round 3 rebuild

Start from the saved fitted round-two PCB. The script updates the brake and overload-timer parts, routes the three added capacitors and the adjacent 5 V escape, fills the zones and generates the matching schematic.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/pisi-round3/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a tools/out/pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/pisi_round3.py tools/out/pdn/.work/pisi-round3/base/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/main60.json" --no-map
```

## PI/SI round 2 rebuild

Start from the saved D85 pre-arm interlock board and use the current motor-core circuit tables. The script updates the chopper, reference, Kelvin and buck regions, fills the zones and generates the matching schematic.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/pisi-round2/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a tools/out/pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/pisi_round2.py tools/out/pdn/.work/pisi-round2/base/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/main60.json" --no-map
```

## D85 interlock rebuild

Start from the routed PI/SI board. The circuit tables rename R_SOFT_DISARM_PD to R_SOFT_DISARM_PU and pull P0 high from +5V_PRI. The script preserves the resistor position, replaces the local supply drop, refills copper and generates the matching schematic.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/soft-on-off/rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a tools/out/pdn/lib.pretty "$pdn_stage/"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/soft_on_off.py tools/out/pdn/.work/pisi/south/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/verify.py
taskset -c 0 timeout 550 tools/.venv/bin/python pdn/sim.py
```

## PI/SI rebuild

These commands describe the PI/SI revision with its circuit tables before D85. Start with the saved routed D81 PCB. The PI/SI script changes the local copper and generates the matching schematic without writing the project or rule files.

```bash
pdn_stage="$PWD/tools/out/pdn/.work/pisi-rebuild"
mkdir -p "$pdn_stage"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru,fp-lib-table} "$pdn_stage/"
cp -a tools/out/pdn/lib.pretty "$pdn_stage/"
taskset -c 0 tools/.venv/bin/python layout/pdn/pisi_copper.py tools/out/pdn/.work/d81/pdn.kicad_pcb "$pdn_stage/pdn.kicad_pcb" --contract pdn
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$pdn_stage/drc.json" "$pdn_stage/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --pcb "$pdn_stage/pdn.kicad_pcb" --out "$pdn_stage/placement.svg" --json "$pdn_stage/placement.json"
taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/measure.py "$pdn_stage/pdn.kicad_pcb" --json "$pdn_stage/widths.json"
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 taskset -c 0 timeout 550 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --pcb "$pdn_stage/pdn.kicad_pcb" --spec layout/pdn/post-spec-review4.json --out "$pdn_stage/post60.json" --no-map
taskset -c 0 tools/.venv/bin/python pdn/verify.py
```

## D81 removes the CAN 5 V branch

`remove_can5_d81.py` removes the dedicated CAN supply branch from the routed review-4 board. It regenerates the schematic, trims the unused copper and fills the board under the committed project rules. It retains the shared ground stitches and the positions of all 237 remaining footprints. Build the review-4 input with the commands below through `review4.py --out` if the input file is absent.

```bash
mkdir -p layout/pdn/work/d81
taskset -c 0 tools/.venv/bin/python layout/pdn/remove_can5_d81.py --base layout/pdn/work/review4/pdn.kicad_pcb
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o layout/pdn/work/d81/final-drc.json tools/out/pdn/.work/d81/pdn.kicad_pcb
taskset -c 0 tools/.venv/bin/python layout/pdn/remove_can5_d81.py --install
```

The D81 thermal and width results are recorded in Report 4. The canonical check files now describe the PI/SI board.

## Review-4 rebuild

`review4.py` starts with the committed GH4 board and applies the footprint, copper and placement changes. Run from the electronics directory. The input board and its unchanged project and rules must share a directory so KiCad fills under the correct constraints.

```bash
pdn_work=layout/pdn/work/review4
mkdir -p "$pdn_work/base"
git show f1f9e850d6ed16dc3d92d4f695702331675ca0cc:electronics/tools/out/pdn/pdn.kicad_pcb > "$pdn_work/base/pdn.kicad_pcb"
cp tools/out/pdn/{pdn.kicad_pro,pdn.kicad_dru} "$pdn_work/base/"
export TMPDIR="$PWD/tools/.work" XDG_CONFIG_HOME="$PWD/tools/.work/config" XDG_CACHE_HOME="$PWD/tools/.cache"
export XDG_DATA_HOME="$PWD/tools/.work/data" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 0 tools/.venv/bin/python layout/pdn/review4.py --base "$pdn_work/base/pdn.kicad_pcb" --out "$pdn_work/pdn.kicad_pcb"
taskset -c 0 tools/.venv/bin/python layout/pdn/review4.py --install "$pdn_work/pdn.kicad_pcb"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o tools/out/pdn/routing-drc.json tools/out/pdn/pdn.kicad_pcb
taskset -c 0 tools/.venv/bin/python layout/pdn/review.py --out "$pdn_work/placement.svg" --json layout/pdn/final-placement.json
taskset -c 0 timeout 560 tools/.venv/bin/python layout/pdn/measure.py --json layout/pdn/final-widths.json
taskset -c 0 timeout 560 tools/.venv/bin/python layout/pdn/finish_pdn.py thermal pdn --spec layout/pdn/post-spec-review4.json --out layout/pdn/final-main60.json --no-map
taskset -c 0 tools/.venv/bin/python pdn/verify.py
```

The placement, rule and thermal tables below record the adopted closing trial and GH4 conversion. Earlier layout reports are in `ref/`.

## S-band placement plan

| Cluster | Parts | Position (mm from NW) | Nets leaving it |
|---|---|---|---|
| Battery ID and E-stop | J_BAT_MID, J_ESTOP_SCREW, SW_ONBOARD_ARM, R_ID_*, D_IDZ, C_ID, R_LOOP_*, D_LOOP, R_ARM_PD | W and SW, x 13–34, y 92–113 | BAT_MID_IN, ID_OPEN, LOOP_SENSE, ARM_LOOP_B, ESTOP_LOOP_A/L, VBAT_PROT |
| Midpoint window | U_CMP_MID, C_CMP_MID, Q_MID_OFF, R_MID_*, R_MIDOK_PU, R_VW_*, C_VW | x 35–56, y 104–110, with a VBAT_PROT divider feed from the north | MID_OK, BAT_MID_IN, ID_OPEN, VBAT_PROT |
| Chopper, reference and overvoltage | U_REF, R_REF, U_CHOP_REF, U_CHOP_COMP, R_CHOP_HYS, R_CHOP_PULLUP, C_CHOP_REF, C_CHOP_REFIN, R_CR_*, C_CR, R_CB_*, C_CB, U_CMP_C, R_OV_*, C_OV, Q_OV_14S, R_M14_PU, TP_MODE14 | x 30–52, y 92–106, south of the FETs and outside the brake loop | REF25, MODE14, MID_OK, FAULT_N, DONE, VCHOP, CHOP_N, CHOP_DRV_OUT, VBAT_RAW, VBAT_PROT, VBUS_MOTOR |
| UV, arm timing and fault | U_CMP_A, C_CMP_A, Q_UV_14S*, R_UV_*, Q_ARM, R_CW_*, C_WIN, R_FAULT_PU, R_WIN_PU, R_RUNB_PU | x 48–65, y 91–104. UV links face the overvoltage cluster, and WIN/RUN_B face the latch | MODE14, REF25, LOOP_SENSE, ARM_LOOP_B, HS_UVLO_NODE, FAULT_N, RUN_B |
| Precharge latch and 5 V interlock | U_CMP_B, R_VP_*, C_VP, R_VB_*, C_VB, Q_V5_OK, Q_V5_KILL, R_V5_KILL, R_DONE, R_LATCH, D_SET, D_CLR, TP_DONE | x 62–78, y 91–105, with divider taps toward the north and DONE leaving toward the expander | REF25, RUN_B, FAULT_N, LOOP_SENSE, DONE, MASTER_SRC, VBAT_PROT, VBUS_MOTOR |
| I/O, battery monitor and link | U_PDN_IO_EXP, C_IOX, Q_DONE_SNS, R_DONE_T, R_DONE_PU, U_BAT_MON, C_BATMON, Q_PCOFF, I²C pull-ups | x 77–89, y 85–97, with Q_PCOFF and the pull-ups south of the AUX approach | DONE, MODE14, FAULT_N, CHOP_LED_SINK, PC_OFF, PC_OFF_G, AUX_EN, I²C, VBAT_PROT |
| Buck VCC | U_BUCK_5V and its local bypass C_B5_VCC | Beside the regulator pin 6, with the bypass return alongside the regulator ground | +5V_PRI, VBAT_AUX |

Keep divider outputs and comparator inputs within their clusters. Carry REF25, MODE14, FAULT_N and DONE east along the comparator row, with branches at each consumer. Keep the external chopper lines in the west column and give ESTOP_LOOP_A a separate eastbound run to J_LINK. Use local top-layer connections and drops to ground and +5V_PRI before routing other signals. Keep F, In3 and B available to the AUX power corridor, with the link signals crossing on In2 or In4.

## Board and rebuild

The board measures 130 × 116 mm and has 2 oz outer and 1 oz inner copper on six layers. All 242 parts mount on the top side. The schematic has 616 contract pins and 106 nets.

The rebuild starts from the archived trial PCB and the accepted project and design rules. Run these commands from the electronics directory. `repair_trial.py` closes the original routing gaps. `replace_can5_gh4.py` regenerates the schematic from the circuit tables, replaces the connector, patches its local copper and fills the board.

```bash
cp -p layout/pdn/ref/closing-pass/{pdn.kicad_pcb,positions.csv} tools/out/pdn/
cp -p layout/pdn/ref-before-close/{pdn.kicad_pro,pdn.kicad_dru} tools/out/pdn/
cd tools
export TMPDIR="$PWD/.work" XDG_CONFIG_HOME="$PWD/.work/config" XDG_CACHE_HOME="$PWD/.cache"
export XDG_DATA_HOME="$PWD/.work/data" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
pdn_layout=../layout/pdn
mkdir -p "$pdn_layout/work"
taskset -c 0 .venv/bin/python "$pdn_layout/repair_trial.py"
taskset -c 0 .venv/bin/python "$pdn_layout/replace_can5_gh4.py"
taskset -c 0 kicad-cli pcb drc --format json --severity-all --schematic-parity -o out/pdn/routing-drc.json out/pdn/pdn.kicad_pcb
taskset -c 0 .venv/bin/python "$pdn_layout/review.py" --out "$pdn_layout/work/placement.svg" --json "$pdn_layout/final-placement.json"
taskset -c 0 timeout 560 .venv/bin/python "$pdn_layout/measure.py" --json "$pdn_layout/final-widths.json"
```

The single router run took 57.6 seconds and is captured in `ref/closing-pass/`. The rebuild uses only the archived copper and scripted edits. The original board, project, placement and scripts remain in `ref-before-close/`.

## D79 circuit change recorded before the layout trial

- **Removed parts:**
  - Q_ID_3 and Q_HS_3 (IPT015N10N5).
  - R_ID_G3 (10 Ω) and R_HS_G3 (22 Ω), each used only by its own transistor (nets ID_GATE_Q3 and HS_GATE_Q3).
  - No shared part was removed.
- **Rows changed:**
  - parts.csv: 4 rows removed.
  - netlist.csv: 10 rows removed.
  - switch_ratings.csv: 2 rows removed. Q_ID_1/2 and Q_HS_1/2 are now 60 A continuous, 3.9 W each at 60 A and about 11 W each in the 100 A, 10 s burst.
- **Text changed:**
  - The placement notes list transistors 1 and 2 per stage, a 60 A continuous rating, a 100 A rating for 10 s and about 16 W of transistor heat at 60 A.
  - pdn/CHANGES.md: new D79 entry.
  - pdn/DECISIONS.md: new row P27.
- Backups of the original files are in the scratch folder `layout/pdn/circuit-bak/`.
- **Check results:**
  - `verify.py`: 291 ok, 40 OPEN, 2 FAIL, then it stops with an error (details below).
  - `cross_check.py`: 13 ok, 0 FAIL.
  - `sim.py`: 272 ok, 0 FAIL, 2 OPEN (the existing bench items).
- At the time, the circuit check expected three transistors per stage.
  - J1 "three ID/HS transistors share the path" fails twice.
  - Check C4 then stops the script with `KeyError: 'Q_ID_3'` because it reads rows for k = 1, 2, 3. The checks after C4 did not run.

## Layer plan and neck targets (computed before copper)

**Target width.** IPC-2221 area scales as I^(1/0.725). So 56.6 mm × (60/100)^1.38 = 28.0 mm of 2 oz-equivalent width for every main neck. Equivalent width counts outer layers as 1 and inner layers as 0.5.

**Block geometry.** The block is 2+2:
- Q_HS and Q_ID columns at x 49.75 and 61.25, symmetric about the shunt at x 55.5, which is also about the heatsink centre.
- Block E edge at x 68.

**Layer use by section** (min-cut widths measured after routing are in the last section):

| Section | F | In1 | In2 | In3 | In4 | B | Planned neck (2 oz eq) |
|---|---|---|---|---|---|---|---|
| VBAT_RAW entry + R band (x 21..68, y 69..90) | pour | pour | pour | pour | pour | pour | 66 mm from six layers of 16.5 mm each, weighted by thickness. No-track area x 21..37.5 |
| VBAT_PROT P band → shunt pad 1 | pour | pour | pour minus channel | pour minus channel | pour | pour | ≥ 28 mm |
| HS_DRAIN D band → Q_HS tabs | pour | pour | pour minus channel | pour minus channel | pour | pour | ≥ 28 mm |
| VBUS V band → NE → P_OUT_PLUS | pour | pour | pour | pour | pour | pour | V band on all layers and V_e on F, In3 and B. No-track area x 56..78, y 24..36 |
| PWR_GND return | pour | pour | pour | pour | pour except the S band | pour | continuous plane |
| Block channel y 59.6..62.4, x 51.5..68 | – | – | signals | signals | – | – | Each of the two inner layers leaves 1.4 mm of lateral D/P copper beside the shunt |
| E column x 68..74.5, y 39..90 | VBAT_PROT and VBUS | signals | signals | VBAT_PROT and VBUS | signals | VBAT_PROT and VBUS | new from the narrower block |
| +5V_PRI | – | – | – | – | pour, S band x 22..89.5, y 90.6..115.5 | – | – |
| Brake drain / VBAT_AUX / PCH_DRAIN | F/In3 | – | – | F/In3 | – | B (AUX) | 9.4 / 10.7 / 8.3 mm |

**Scripted critical nets** (pad positions read from the board):
- **Kelvin pair:** S- on In1 and S+ on In4, from vias at the shunt Kelvin pad ends to vias W of U_HOTSWAP (rotated 180°).
- **HS_GATE_COMMON:** from the pin 14/15 tie, by via to In2, up the W column at x 34.9 and E along y 37.4 to vias beside the R_HS_G pads. It no longer runs on F.
- **VBUS sense (pin 13):** by via to In2, up the W column at x 35.7 into the V band.
- **ID_GATE** runs on F from U_IDEAL_DIODE at the east side of the block west along y 84.35 to the R_ID_G pads. It stays east of the VBAT_RAW entry.

**Rule areas and pad joins:**
- No-track rule areas: VBAT_RAW entry (all layers), V band → NE junction (F/In3/B) and brake corridor (F/In3).
- Board-level overrides give the XF_*, J_BRAKE_DUMP and J_LINK power pads solid zone joins.

**Via fields:**
- 1.0 mm pitch in the block (thermal and current).
- 1.5 mm pitch at the VBAT_RAW entry.
- 2 rows on the post rings.

## Closing trial

The trial changed the position or rotation of 29 footprints. The relocated bypasses, divider parts and switches reduced several local spans. Several comparator and latch escapes still need space. The baseline open pairs are recorded in `ref-before-close/routing-drc.json`.

| Cluster | Changed | Footprints |
|---|---:|---|
| Battery ID and E-stop | 1 | `R_LOOP_2` |
| Midpoint window | 6 | `R_MID_B` · `C_CMP_MID` · `R_VW_B` · `R_VW_T3` · `R_VW_M` · `Q_MID_OFF` |
| Reference and 14S UV | 3 | `R_REF` · `Q_UV_14S` · `R_UV_14S` |
| Comparator, fault and latch | 8 | `C_CMP_A` · `R_V5_KILL` · `R_LATCH` · `R_VB_T` · `R_VB_B` · `C_VB` · `C_VP` · `R_FAULT_PU` |
| Monitor, I/O and AUX control | 9 | `U_BAT_MON` · `C_BATMON` · `R_DONE_PU` · `R_CHOP_LEDPU` · `Q_PCOFF` · `R_PCOFF_S` · `R_PCOFF_PD` · `R_PDN_PRI_SCL_PU` · `R_PDN_PRI_SDA_PU` |
| Buck bypass and bootstrap | 2 | `C_B5_VCC` · `C_B5_BST` |

U_BAT_MON moved from (71.25, 74.50) to (78.98, 87.18) mm. Its fan-out joins pins 2 and 6 to +5V_PRI and takes ground to the planes before routing. Pin 8 is VBAT_PROT in the frozen netlist and uses a top-layer stub to its sense tap. The five original monitor opens are absent after the trial. The three short repairs are the VBAT_RAW top stub at U_IDEAL_DIODE, the drop at U_PDN_INA238 pin 7 and CHOP_N along the west corridor.

The fuse-to-link approach reserves F.Cu, In3.Cu and B.Cu. The clip approach is 8.4 mm tall before clearances. The three layers give 21.0 mm of 2 oz-equivalent copper before pad clearances and turn losses. The filled board has 13.8 mm at the limiting section. Q_PCOFF moved west of the protected area and the two I²C pull-ups moved out of the pour.

The trial left 14 open connections and six DRC errors. The scripted repair closed every listed connection and retained the adopted placement. Before the connector change, its parity check reported 40 warnings, including five dangling tracks.

### Six DRC errors cleared

Five edge errors came from the trial's project file using a 0.500 mm edge clearance. The original generated project uses 0.300 mm and retains its netclass assignments. The master-switch shield error was a physical thermal relief with only one spoke on In2.Cu against two required.

| Type | Place (mm) | Cause and repair |
|---|---|---|
| Copper edge clearance | PWR_GND via at (108.70, 0.75) | 0.350 mm to the edge. Passes the original 0.300 mm rule |
| Copper edge clearance | VBUS_MOTOR via at (105.20, 0.75) | 0.350 mm to the edge. Passes the original 0.300 mm rule |
| Copper edge clearance | R_AUX_EN.1 at (104.88, 115.29) | 0.315 mm to the edge. Passes the original 0.300 mm rule |
| Copper edge clearance | LED_5V.1 at (96.21, 115.20) | 0.325 mm to the edge. Passes the original 0.300 mm rule |
| Copper edge clearance | LED_5V.2 at (97.79, 115.20) | 0.325 mm to the edge. Passes the original 0.300 mm rule |
| Starved thermal relief | SW_ONBOARD_MASTER_PWR.SH at (58.15, 113.20), In2.Cu | A signal lane left one spoke. Both shield pads now join the ground planes solid |

### Fourteen connections closed by scripted copper

| Net | Connections | Repair |
|---|---:|---|
| +5V_PRI | 1 | A drop from TP_5V_PRI and a short In4 join bridge the split supply |
| BUCK5_VCC | 1 | The B.Cu DONE trace jogs below the bypass. The bypass connects to U_BUCK_5V.6 on In1 |
| CHOP_LED_SINK | 1 | The signal crosses above the FET gates on In4, then runs south in the east In1 signal column |
| FAULT_N | 1 | D_CLR.1 drops to In1 after the two midpoint-window tracks clear the landing |
| MID_SNS | 1 | Local 5 V drops replace the top-side supply stubs. R_MID_B reaches the midpoint network on In4 |
| MODE14 | 3 | The ground trace jogs around the Q_OV_14S.2 escape. The comparator, UV switch and existing distribution branch connect on In1 |
| PWR_GND | 2 | C_B5_VCC.2 drops after the DONE jog. Q_PCOFF.2 drops after a jog in the In4 buck takeoff |
| REF25 | 1 | A drop at U_CMP_B.6 joins the reference distribution on In1 |
| VBUS_MOTOR | 1 | The battery-ID trace jogs on In3 so R_CB_T1.1 can reach the existing divider feed on In4 |
| VPROT_DIV | 1 | The two window traces clear the C_VP.1 landing. In4 joins the existing divider via |
| VW_LO | 1 | R_VW_B connects to the window network on In1 after the local 5 V drops replace the top stubs |

The F.Cu FAULT_N track at x = 20.30 mm ran from y = 68.70 to 89.50 mm before angling to (20.95, 90.15). It split the top RAW pour across the battery entry. The replacement occupies the existing B.Cu signal lane beside CHOP_DRV_OUT. After refill the top layer contributes 19.0 mm to the RAW min-cut, and the combined width recovers from 30.4 to 48.2 mm.

### Placement rules

The final board has zero courtyard overlaps. The two failures predate the trial. The battery pad edges are 31.00 mm apart, and the maximum separation within one TVS footprint's copper is 9.74 mm. Even the best orientation leaves a sum of at least 21.26 mm for the two TVS-to-post gaps, against 20.00 mm allowed.

| Rule | Measured result | Result |
|---|---|---|
| battery posts 45.0 mm apart | 45.0 | Pass |
| P_BAT_PLUS: no part within 14.5 mm of centre (7.5 mm around pad) | None | Pass |
| P_BAT_PLUS: pad and standoff (7.5 mm) outside heatsink area | 8.4 | Pass |
| P_BAT_MINUS: no part within 14.5 mm of centre (7.5 mm around pad) | None | Pass |
| P_BAT_MINUS: pad and standoff (7.5 mm) outside heatsink area | 7.0 | Pass |
| P_OUT_PLUS: no part within 7.5 mm of centre | None | Pass |
| P_OUT_PLUS: parts within 14.5 mm of centre (info) | LED_VBUS, H_MOUNT_2, H_MOUNT_7, TP_VBUS_MOTOR | Pass |
| P_OUT_MINUS: no part within 7.5 mm of centre | None | Pass |
| P_OUT_MINUS: parts within 14.5 mm of centre (info) | R_PCH_1, H_MOUNT_7, H_MOUNT_8, Q_PCH | Pass |
| P_OUT_MINUS_2: no part within 7.5 mm of centre | None | Pass |
| P_OUT_MINUS_2: parts within 14.5 mm of centre (info) | R_PCH_3, R_PCH_1, J_CAN5V_OUT, R_PCH_2, R_PCH_4, H_MOUNT_8 | Pass |
| link pads vector PLUS->MINUS (0,+23) | 0.0, 23.0 | Pass |
| link pads vector MINUS->MINUS_2 (0,+23) | 0.0, 23.0 | Pass |
| D_TVS_IN_1 to P_BAT_PLUS pad (<=10 mm) | 9.96 | Pass |
| D_TVS_IN_1 to P_BAT_MINUS pad (<=10 mm) | 11.95 | **Fail** |
| D_TVS_IN_2 to P_BAT_PLUS pad (<=10 mm) | 9.96 | Pass |
| D_TVS_IN_2 to P_BAT_MINUS pad (<=10 mm) | 11.95 | **Fail** |
| Q_ID_1 inside heatsink area | Geometric check | Pass |
| Q_ID_2 inside heatsink area | Geometric check | Pass |
| R_SHUNT inside heatsink area | Geometric check | Pass |
| Q_HS_1 inside heatsink area | Geometric check | Pass |
| Q_HS_2 inside heatsink area | Geometric check | Pass |
| Q_CHOP inside heatsink area | Geometric check | Pass |
| no through-hole pins in heatsink area | None | Pass |
| heatsink holes 50.8 x 48.3 | [29.6, 80.4], [28.35, 76.65] | Pass |
| C_HS_TMR within 15 mm of U_HOTSWAP pin 9 | 6.78 | Pass |
| C_HS_TMR >= 10 mm from plugs, clips, holes, posts | [18.07, 'H_HEATSINK_M3_3'], [29.38, 'H_HEATSINK_M3_4'], [34.73, 'P_BAT_MINUS'] | Pass |
| C_HS_TMR >= 10 mm from board edge | 46.51 | Pass |
| R_HS_TMR beside C_HS_TMR (<=4 mm) | 3.32 | Pass |
| XF_AUX_1/XF_AUX_2 13.5 mm apart | 13.5 | Pass |
| F_AUX centred | Geometric check | Pass |
| XF_BRAKE_1/XF_BRAKE_2 13.5 mm apart | 13.5 | Pass |
| F_BRAKE centred | Geometric check | Pass |
| LED_FUSE_BRAKE within 10 mm of F_BRAKE | 9.91 | Pass |
| precision cluster span (info) | 12.5 | Pass |
| Q_V5_KILL near LM2903B (<=15 mm) | 5.37 | Pass |
| Q_V5_OK near LM2903B (<=15 mm) | 4.67 | Pass |
| TMP1075 away from LM2903B (>=10 mm) | 44.33 | Pass |
| Q_DONE_SNS beside U_PDN_IO_EXP (<=8 mm) | 5.12 | Pass |
| R_DONE_T beside U_PDN_IO_EXP (<=8 mm) | 7.84 | Pass |
| R_DONE_PU beside U_PDN_IO_EXP (<=8 mm) | 3.95 | Pass |
| J_BRAKE_DUMP at W edge (<=3 mm) | 0.51 | Pass |
| J_LINK at E edge (<=3 mm) | 0.31 | Pass |
| J_BAT_MID at S edge (<=3 mm) | 0.11 | Pass |
| J_ESTOP_SCREW at S edge (<=3 mm) | 0.11 | Pass |
| J_MASTER_PWR_SCREW at S edge (<=3 mm) | 0.11 | Pass |
| SW_ONBOARD_ARM at S edge (<=3 mm) | 0.11 | Pass |
| SW_ONBOARD_MASTER_PWR at S edge (<=3 mm) | 0.11 | Pass |
| LED_MASTER at S edge (<=3 mm) | 0.28 | Pass |
| LED_5V at S edge (<=3 mm) | 0.08 | Pass |
| J_CAN5V_OUT at E edge (<=3 mm) | 1.28 | Pass |
| J_CAN5V_OUT: 10 mm hand space at W body face | Clear | Pass |
| J_CAN5V_OUT: 10 mm hand space at E body face | Clear | Pass |
| J_BRAKE_DUMP: screw within 40 mm | 15.5 | Pass |
| J_LINK: screw within 40 mm | 35.3 | Pass |
| J_BAT_MID: screw within 40 mm | 9.5 | Pass |
| J_ESTOP_SCREW: screw within 40 mm | 18.5 | Pass |
| J_MASTER_PWR_SCREW: screw within 40 mm | 21.0 | Pass |
| J_CAN5V_OUT: screw within 40 mm | 22.6 | Pass |

### Copper width and thermal comparison

The cross-sections count 2 oz outer copper at full width and 1 oz inner copper at half width. The GH4 conversion retained the XH board's limiting widths. The pre-review-4 thermal results apply to the XH board at 45 °C ambient. Its section rises exclude transistor heat.

| Path | Width required (mm) | Pre-trial (mm) | Adopted trial (mm) | GH4 board (mm) | Pre-GH4 60 A rise max / mean (K) |
|---|---:|---:|---:|---:|---:|
| VBAT_RAW posts to Q_ID sources | 28.0 | 48.4 | 30.4 | 48.2 | 5.25 / 4.57 |
| VBAT_PROT Q_ID tabs to shunt | 28.0 | 37.0 | 37.0 | 37.0 | 6.96 / 4.44 |
| HS_DRAIN_NODE shunt to Q_HS tabs | 28.0 | 38.9 | 38.9 | 38.9 | 5.99 / 4.53 |
| VBUS_MOTOR Q_HS sources to P_OUT_PLUS | 28.0 | 34.1 | 34.1 | 34.1 | 10.36 / 8.76 |
| PWR_GND motor return to P_BAT_MINUS | 28.0 | 41.4 | 40.8 | 40.8 | 10.36 / 5.93 |
| Brake feed | 9.4 | 10.5 | 10.5 | 10.5 | — |
| Brake fuse to terminal | 9.4 | 16.1 | 16.1 | 16.1 | — |
| Brake drain to Q_CHOP | 9.4 | 11.9 | 11.9 | 11.9 | — |
| VBAT_PROT shunt to XF_AUX_1 | 10.7 | 7.5 | 10.8 | 10.8 | — |
| VBAT_AUX XF_AUX_2 to J_LINK | 10.7 | 4.0 | 13.8 | 13.8 | — |
| VBAT_PROT shunt to R_PCH | 8.3 | 7.5 | 10.8 | 10.8 | — |
| PCH_DRAIN Q_PCH to R_PCH | 8.3 | 10.8 | 10.8 | 10.8 | — |

All 15 measured paths meet their width requirements. VBAT_RAW loss fell from 0.794 W on the adopted trial to 0.700 W. Return loss is 2.231 W. The modeled copper-only board peak is 10.92 K, and the peak including transistor heat is 38.51 K. The 60 A series drop is 76.36 mV. The 100 A burst figures below apply to the pre-trial board.

## D65 CAN 5 V connector

J_CAN5V_OUT is the vertical 1.25 mm-pitch JST GH4 `BM04B-GHS-TBT(LF)(SN)` (C161692). It occupies the original (124.00, 72.00) mm anchor at 0°. Its body is 8.25 × 4.25 mm and its courtyard is 9.45 × 6.59 mm. The nearest courtyard gap is 0.251 mm and the output-post setback is 7.744 mm against 7.50 mm required. The 10 mm grip strips at the west and east body faces are clear. The nearest screw is 22.6 mm away. The other footprints retain their positions.

The 0.50 mm top copper from U_CAN5V_SW.6 reaches CAN_5V pins 1 and 3 in 5.04 and 3.02 mm, respectively. At 70 µm copper and 100 °C, the nominal track resistances are about 3.3 and 2.0 mΩ, below 40 mΩ. Pins 2 and 4 join the top ground pour directly. Both mounting tabs are electrically isolated. Four existing 0.6 mm ground stitches beside P_OUT_MINUS_2 conflicted with the west tab. The script continues the neighboring 1 mm pitch columns at x = 118.70 and 121.70 mm, placing a via at y = 71.20 and 72.20 mm in each. The refill changes the local ground fill, and all 15 width checks pass. The `+` moved beside pin 1. The existing `CAN 5V` legend retains its silkscreen overlap and solder-mask clipping warnings.

The five previously flagged tracks were removed after checking their connections.

| Net | Layer | Endpoints (mm) | Reason |
|---|---|---|---|
| +5V_PRI | In2.Cu | (74.60, 69.30) to (74.65, 69.30) | 0.05 mm free tail |
| PC_OFF | F.Cu | (86.50, 93.05) to (86.45, 93.05) | 0.05 mm free tail |
| PDN_PRI_I2C_SCL | In3.Cu | (73.95, 79.05) to (73.95, 82.35) | Fully duplicated by a longer segment |
| PWR_GND | F.Cu | (89.125, 86.48) to (89.995, 86.48) | R_PCOFF_PD.2 already joins its via and the ground fill |
| VBAT_RAW | F.Cu | (37.70, 90.10) to (37.60, 90.20) | Free tail at the existing sense tap |

The final parity check reports 0 errors, 0 opens and 0 parity issues. Its 34 warnings include 21 silkscreen overlaps, 11 solder-mask clipping warnings and two surviving segments that now have free ends after the +5V_PRI and PC_OFF tails were removed. The placement review passes 57 of 59 rules, with zero courtyard overlaps and the two known 11.95 mm TVS gaps.

`cross_check.py` passed 13 checks. `sim.py` passed 272 cases and left two bench items open. `verify.py` reported 197 passes, 33 open items and zero failures before the unrelated D74 CAN data check stopped on an `MP` pad. The updated D52/D65 connector check passed when evaluated separately against the PDN and logic circuit tables. The generated schematic passed its 616-pin, 106-net contract check.

## Pre-trial heat qualification (`post.py` board model, 45 °C ambient, h = 10 W/m²K, heatsink 1.8 K/W)

**Model inputs and method:**
- The transistor heat uses the budget values:
  - 3.9 W per FET at 60 A, from 30 A × 1.3 share and 2.55 mΩ hot.
  - 10.8 W per FET at 100 A.
- The rise for each section is the maximum and mean of the model temperature over that net's zone copper.
- Copper and transistor heat are separated by a second solve without the FET sources. The model is linear, so the difference is the transistor and heatsink part.

**60 A acceptance (copper rise of 20 K or less in each main section): PASS.** The table is from the bulk-route copper. On the pre-trial board the copper-only maximum / mean are: VBAT_RAW 5.1/4.5, VBAT_PROT 6.8/4.4, HS_DRAIN 5.7/4.5, VBUS 10.2/8.6, PWR_GND 10.2/5.9 K. The peak with FET heat is 38.6 K. Losses: 0.69, 0.10, 0.09, 1.42 and 2.18 W.

| Section | Copper loss | Copper-only rise, max / mean | With FET heat, max | 100 A copper loss | 100 A steady copper rise (bound) |
|---|---|---|---|---|---|
| VBAT_RAW | 0.63 W | 4.6 / 4.1 K | 34.7 K | 1.75 W | 12.8 K |
| VBAT_PROT | 0.10 W | 6.6 / 4.3 K | 38.1 K | 0.29 W | 18.4 K |
| HS_DRAIN_NODE | 0.09 W | 5.5 / 4.2 K | 36.5 K | 0.24 W | 15.2 K |
| VBUS_MOTOR | 1.40 W | 9.9 / 8.3 K | 31.3 K | 3.88 W | 27.5 K |
| PWR_GND | 2.02 W | 9.9 / 5.6 K | 33.6 K | 5.61 W | 27.5 K |

- **Whole-board numbers at 60 A:**
  - Copper peak 10.5 K, at (99, 9) on the VBUS N strip.
  - Peak with the FETs 38.1 K, at (53, 71.5) on the Q_ID row. Of that, 28 K is the heatsink: 15.6 W × 1.8 K/W.
  - Series drop 71 mV at 60 A and 119 mV at 100 A.
- **For judging 1 oz outer copper later.** The 60 A loss is split as outer / inner / vias below. On 1 oz outer, the outer share roughly doubles; the copper weight was not changed.

  | Section | Outer | Inner | Vias |
  |---|---|---|---|
  | VBAT_RAW | 0.30 W | 0.30 W | 0.03 W |
  | VBAT_PROT | 0.06 W | 0.02 W | 0.02 W |
  | HS_DRAIN | 0.05 W | 0.02 W | 0.02 W |
  | VBUS | 1.02 W | 0.30 W | 0.08 W |
  | PWR_GND | 0.37 W | 1.62 W | 0.03 W |

- **Via currents.** At 60 A the maximum is 2.0 A (VBAT_RAW), 4.0 A (VBUS) and 3.7 A (GND); 9 vias exceed the 2 A planning value. At 100 A the maximum is 6.6 A on VBUS and 6.1 A on GND; 42 vias are over 2 A. The heavy vias are field-edge vias at the V band and the return.

**FET current share** (`post.py` equal-split run; only the terminal voltages differ):
- **Q_ID sources:** 10.51 vs 11.94 mV at 30 A each. That is 0.048 mΩ of copper difference against 2.55 mΩ per hot FET, which gives 50.5 / 49.5 %. Q_ID_1 (W, nearer the battery) carries more.
- **Q_HS tabs:** 1.73 vs 1.46 mV, which gives 50.1 / 49.9 %.
- **Dissipation per FET at the measured share:** about 2.3 W at 60 A and 6.4 W at 100 A (30² and 50² × 2.55 mΩ). The budget of 3.9 W and 10.8 W (1.3 share) is what the model used.

**100 A for 10 s, then recovery.** Arithmetic only, no transient solver.
- Heat capacity of each section: zone copper volume × 3.45 J/cm³K, plus half the FR4 (1.32 mm × 2.0 J/cm³K) under its footprint. No heatsink credit is taken for the copper sections.
  - VBAT_RAW 3.2 J/K, VBAT_PROT 3.4, HS_DRAIN 0.9, VBUS 5.0, PWR_GND 21.2.
- Adiabatic rise = P(100 A) × 10 s / C, added to the 60 A steady maximum. The result is checked against the steady 100 A bound.

  | Section | Adiabatic rise | Burst peak |
  |---|---|---|
  | VBAT_RAW | 5.5 K | 10.1 K |
  | VBAT_PROT | 0.8 K | 7.4 K |
  | HS_DRAIN | 2.7 K | 8.2 K |
  | VBUS | 7.8 K | 17.7 K |
  | PWR_GND | 2.6 K | 12.5 K |

  All are under 20 K. The section averages understate the local rise at a neck; the local maximum cannot exceed the steady 100 A bound in the table above (27.5 K on VBUS and GND). That bound would apply only if 100 A lasted many time constants.
- **Transistors and heatsink.** Assumptions:
  - The heatsink is about 60 g of aluminium (54 J/K); the board under it adds 13 J/K. Total about 67 J/K.
  - 2.0 K/W per FET from tab to heatsink (placement_notes guess) and 0.4 K/W junction to case.
- **Transistor temperatures:**
  - Heatsink adiabatic rise: 43.2 W × 10 s / 67 J/K = 6.4 K.
  - Junction steady at 60 A: 45 + 38.1 + 3.9 × 2.4 = 92 °C.
  - Burst junction peak: 45 + 38.1 + 6.4 + 10.8 × 2.4 = 115 °C (175 °C maximum).
- **Recovery.**
  - Board: about 50 J/K against about 0.86 W/K (both faces at h = 10 W/m²K, plus the heatsink path), so the time constant is about 1 min.
  - VBAT_RAW local: C × R_th ≈ 3.2 J/K × 6.5 K/W ≈ 21 s.
  - Back to within 5 % of the 60 A level in about 3 min. The heatsink has the same order of time constant: 67 J/K × 1.8 K/W ≈ 2 min.

**Result.** Neither the 60 A model nor the 100 A, 10 s check fails, so no bars or bare-copper strips were added (cancelled under D79).

## Owner items

1. The logic CAN mounting tabs connect to local LOGIC_GND under L68. The mated CAN harness provides no ground return. The circuit verifier checks both conditions under D81. [CAN tabs and verification](report-4.md#can-tabs-and-checks)
2. The 10 mm TVS placement rule is geometrically incompatible with the fixed pad gap and the frozen SMC footprint. Both measured gaps to the negative post are 11.95 mm.
3. Filled, plated-over vias are required on the FET tabs and shunt current pads. The repair also places vias within the solder lands at C_B5_VCC.1, U_BUCK_5V.6, D_CLR.1, Q_PCOFF.2, U_CMP_B.6, R_CB_T1.1 and C_VP.1.
4. The heatsink's 1.8 K/W target at 45 °C ambient and the working via-current limits need bench confirmation.

**Shared bay air at 55 °C (2026-12-05).** Junctions pass with the 1.8 K/W heatsink (105 °C). Keeping the whole board ≤ 85 °C, which covers X5R parts anywhere, needs ≤ 1.24 K/W (hA ≥ 0.81 W/K); the chassis estimate of 1.78 K/W does not meet it. [Airflow](../logic/airflow.md)

**Cooling path chosen (2026-12-05).** Fan air of at least 1.5 m/s (1.3 L/s) through the half-brick heatsink fins gives about 0.93 K/W, against the 1.24 K/W needed at 55 °C air. Contact to the 5052 spine hat gives only about 1.2 K/W before joint resistances, so it is rejected. The body must provide the 25 mm space below the core heatsink area; chassis D has only 4.1 mm there. [Airflow](../logic/airflow.md#pdn-fan-air-over-the-18-kw-heatsink-chosen)

**Bay air re-based on a 35 °C inlet (2026-12-05).** The bay air is the inlet plus 56 W/(ρcQ): 40.0 °C at the specified 9.9 L/s. The whole-board 85 °C limit then needs the sink at ≤ 2.21 K/W, which is 0.46 m/s through the half-brick fins. At the specified 1.5 m/s the board reaches 85 °C at a 51.4 °C inlet. [Airflow](../logic/airflow.md#re-base-at-a-35-c-inlet-2026-12-05)
