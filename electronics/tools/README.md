# Six-layer KiCad generator and direct router

`gen.py`, `place.py`, `route.py`, `check.py`, and `fab.py` read the board contract in `../CONTRACT.md`. Output goes to `out/<board-name>/`. Source board folders are read only. The tools require KiCad 9's system `pcbnew` module, `kicad-cli`, CMake, and a C++17 compiler.

```bash
mkdir -p .work .cache
export TMPDIR="$PWD/.work"
export XDG_CONFIG_HOME="$PWD/.work/config"
export XDG_CACHE_HOME="$PWD/.cache"
export XDG_DATA_HOME="$PWD/.work/data"
export PYTHONDONTWRITEBYTECODE=1
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install --cache-dir .cache/pip -r requirements.txt
cmake -S . -B build
cmake --build build -j 24
.venv/bin/python test_fixtures.py
```

For an individual board:

```bash
.venv/bin/python gen.py fixtures/sixlayer
.venv/bin/python place.py fixtures/sixlayer
# Edit out/sixlayer/positions.csv, then run place.py again.
.venv/bin/python route.py fixtures/sixlayer
.venv/bin/python check.py fixtures/sixlayer
.venv/bin/python fab.py fixtures/sixlayer
.venv/bin/python trial_boards.py
```

The last command attempts the current PDN and logic contracts and records failures in `out/trial-results.json`. Missing files and invalid inputs fail explicitly.

The generator produces a project, design rules, subsystem sheets with every pin number and name, a PCB, local footprint tables, and an input-hash manifest. It checks an actual `kicad-cli sch export netlist` export. KiCad encodes intentional no-connects as named singleton nets. `nc-map.json` records that encoding: the checker maps only the exact generated names back to empty CSV entries, requires one physical pad per singleton, and rejects tracks or pours on them. Repeated no-connect pad numbers receive separate singleton names. Non-electrical mounting holes retain empty PCB nets.

Placement uses subsystem neighborhoods, edge preferences, supply-pin proximity, explicit close constraints, and rigid component groups. `out/<name>/positions.csv` always overrides automatic positions; its columns are `ref,x,y,rotation,side`, with millimeters, KiCad degrees, and `top` or `bottom`. It is initialized from a source `positions.csv` when supplied. Invalid overrides remain visible and fail checks. Placement reports contain courtyard conflicts, constraint failures, and a minimum-spanning-tree wire-length score. KiCad exports top, bottom, and assembly SVGs and PNGs.

Precise geometry belongs in a source `board.json`, a fenced JSON block in `placement_notes.md`, or `out/<name>/layout.json`, in increasing precedence. The fixtures demonstrate the schema:

```json
{
  "size_mm": [100, 78],
  "isolation": [{"rect_mm": [48, 0, 51, 78],
    "domains": [["PRIMARY_*"], ["SECONDARY_*"]], "min_mm": 3}],
  "bridges": ["U_ISO"],
  "zones": [{"net": "PRIMARY_GND", "layer": "In1.Cu",
    "rect_mm": [0.5, 0.5, 47.8, 77.5]}],
  "pairs": [{"nets": ["USB_P", "USB_N"], "gap_mm": 0.2,
    "tolerance_mm": 0.1, "layer": "F.Cu"}],
  "close": [{"ref": "C1", "target": "U1", "pad": "4", "max_mm": 3}],
  "hot_loops": [{"refs": ["U1", "C1", "L1"], "max_span_mm": 8}],
  "rigid": {"U_MODULE": {"CONTACT1": [2, 3]}},
  "separate": [{"refs": ["L1", "Y1"], "min_mm": 10}]
}
```

Isolation rectangles block copper on every layer. `bridges` permits component bodies across them; copper remains prohibited. Rigid offsets rotate with their parent. Explicit child positions still win and are checked against the rigid constraint. Prose instructions require review; the program does not interpret every natural-language placement instruction.

The C++ engine performs collision checks, obstacle inflation, pad escape, and multi-layer A*. Routing prioritizes differential pairs, sensitive nets, power connections to filled pours/planes, then other nets. Failed nets move earlier on subsequent rip-up passes within their priority. Signal routing reserves the two ground-reference layers. Every search failure and every native DRC unconnected item is recorded. The implementation adapts obstacle, escape, path simplification, and retry ideas from the supplied `gridroute.py` and `route.py`.

`check.py` runs unfiltered KiCad DRC with schematic parity and checks pad assignments, physical pad counts, isolation on all layers, courtyards, pair skew/gap, and current widths. It rejects DRC exclusions. `test_faults.py` deliberately introduces electrical, geometry, and no-connect faults. `fab.py` reruns checks before exporting six copper Gerbers, mask/paste/legend/outline, drills, grouped JLCPCB BOM, CPL, and a one-page PDF. `rotation_offsets.csv` accepts `key,offset_deg,verified,evidence`; reference overrides MPN, which overrides footprint. Missing verified offsets are listed for assembly-preview review. CPL coordinates use the board's bottom-left origin; bottom rotation is `(180 - KiCad rotation + offset) mod 360`.

Limits: coupled pairs currently need two endpoints per net on one layer. Multi-drop and layer-changing pairs fail explicitly. Placement is a heuristic and can require manual correction. Power-current checks use conservative IPC-2221 width screening and a stated via-barrel assumption; they do not qualify temperature rise or current sharing. The 0.4 mm fixture uses `--grid .025` and explicit `thermal_vias: true` for ordinary 0.60/0.30 mm vias in large exposed pads; production paste and via treatment require review.

The stackup requests JLC06161H-7628 at 1.60 mm. Copper weight is set per board by `copper_oz` [outer, inner] in `out/<board>/layout.json` and defaults to 2/1 oz (70/35 µm): the core keeps 2/1 oz (D79), PDN2 and the logic board use 1/0.5 oz (35/17.5 µm, D6). `common.stack` scales the 2/1 oz dielectric to keep 1.60 mm including mask; those dielectric thicknesses are estimates that require fabricator confirmation; impedance is not solved. JLCPCB's [capabilities page](https://jlcpcb.com/capabilities/pcb-capabilities) lists 0.15 mm track/gap for multilayer 2 oz and a 0.20 mm mask bridge. Its [copper guide](https://jlcpcb.com/help/article/jlcpcb-copper-weight) lists 0.16 mm for 2 oz. These tools enforce 0.16 mm track/gap, 0.60/0.30 mm vias, and 0.30 mm copper-to-hole clearance. See the [published stackups](https://jlcpcb.com/impedance) before ordering. Sources checked December 2, 2026.

Fixture measurements and all failure counts are in `out/fixture-results.json`, `out/fault-tests.json`, and each board's `routing.json` and `checks.json`. Fixture tests replace disposable fixture output positions when testing automatic placement; production board overrides are preserved.

Measured with KiCad 9.0.8 on December 2, 2026. Every fixture had zero DRC errors, zero warnings, zero unconnected items, and zero schematic parity issues.

| Fixture | Parts | Nets | Routed | Router seconds |
|---|---:|---:|---:|---:|
| sixlayer | 150 | 248 | 100% | 10.494 |
| small | 21 | 34 | 100% | 2.557 |
| pitch04 | 21 | 34 | 100% | 3.376 |
| pairturn | 2 | 2 | 100% | 0.498 |
| automatic | 4 | 4 | 100% | 0.476 |
| nc | 2 | 1 | 100% | 0.425 |

The six generation-to-fabrication pipelines plus the manual-position and bottom-rotation checks took 61.311 seconds. All nine deliberately broken copies were rejected.
