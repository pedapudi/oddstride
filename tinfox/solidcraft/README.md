# Tinfox in SolidCraft

A from-scratch parametric build of the Tinfox quadruped in SolidCraft, made to evaluate
SolidCraft against the Fusion 360 workflow. **The Fusion model remains the source of
truth for Tinfox.** This model follows the same layout and key dimensions but is its own
design; `REPORT.md` lists where it agrees and where it differs.

## The CLI: one switch

Everything calls SolidCraft through `bin/sc`. That wrapper runs the program named by the
environment variable `SOLIDCRAFT_CLI`, and otherwise the official 0.55.0 Linux release
unpacked at `~/git/solidcraft/.release/solidcraft-cli-0.55.0-linux-x86_64/solidcraft-cli`.
To use another build (for example a source build at `~/git/solidcraft/target/release/solidcraft-cli`),
either export `SOLIDCRAFT_CLI=/path/to/solidcraft-cli` or change the default on the one
line in `bin/sc`. No other file names the binary. The source checkout is at
`~/git/solidcraft` (tag v0.55.0, commit 021f715); the release folder `.release/` inside it
can be deleted once a source build is in use.

## Layout

| Path | Contents |
|---|---|
| `params.json` | Shared dimensions (hip position, bearing sizes, y-stack of the leg, frame sizes). Added to every part as design parameters. |
| `parts/*.json` | One command script per custom part or purchased-part stand-in. Plain JSON: this is the source, and what git should track. |
| `purchased/` | Vendor STEP for the RS02 and RS06 actuators and their imported designs. The default build uses RS06 on every joint (`params.json`); `params_rs02roll.json` and `params_rs02.json` are the RS02 overlays (see INTERFACES.md). |
| `build.py` | Builds part scripts into `build/<part>.sc` and `build/step/<part>.step`; `_R` files are mirrored right-hand parts. |
| `assemble.py` | Builds the rigid groups (one per moving link), the single-leg assembly, the whole robot, the tree version for URDF, and the exports. Writes the scripts it runs to `assemblies/`. |
| `assemblies/*.json` | Generated assembly scripts (inserts, joints, poses), readable and replayable with `bin/sc run`. |
| `checks/` | Motion, interference, removal-path and simulation checks with their results. |
| `export/` | `urdf/tinfox.urdf` and `mjcf/tinfox.xml` with meshes. |
| `build/` | Generated designs, STEP, DXF. Can be deleted and rebuilt. |
| `scratch/` | Agents' working files and check scripts per part. |
| `GUIDE.md`, `INTERFACES.md` | Rules and interface coordinates given to the modeling agents. |
| `tool-guides/` | The agent guides shipped inside the SolidCraft CLI, saved for reference. |
| `STATUS.md`, `REPORT.md` | Progress log and the evaluation report. |

## Rebuild everything

```sh
./build.py --all          # every part (about 1 s each)
./assemble.py all         # groups, leg, robot, tree version
./assemble.py --lite all  # the same without bearings and sleeves, for motion checks
./assemble.py export      # URDF and MJCF
checks/leg_motion.py      # knee, hip and roll sweeps of one leg
```

To change a dimension, edit `params.json` and rebuild. A saved part can also be edited
directly: `bin/sc run --in build/carrier.sc --param brg_gap=9 --save /tmp/c.sc`.

## Frames and structure

Body frame: X forward, Y left, Z up, origin at the body centre on the hip-roll axis
height. Leg parts are modeled in the front-left leg frame (origin at the hip point,
leg straight down) and placed four times: roll-group parts are symmetric about z = 0
and are turned into place; thigh, crank and shin parts have mirrored right-hand builds.

Each leg is six rigid groups joined by revolute joints: roll housing group (fixed to
the body), carrier, thigh, crank, pushrod and shin. The knee is driven through a closed
parallelogram (crank, pushrod, rocker on the shin); `FL_rodpin` and its siblings close
the loops. Joint names are `<leg>_roll`, `<leg>_hip`, `<leg>_knee`; angles are
right-handed about +X (roll) and +Y (pitch), zero with the leg straight down, and the
saved pose is the stand (0, 30, -60 degrees).

## Python environment for checks

`requirements.txt` lists the tools used by the simulation checks (MuJoCo, unpinned).
Install into the local `.venv` with `uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt`.
MuJoCo is the fast check after a design change; Isaac Sim (installed separately under
`~/.local/share/isaac-sim/current`) is the main simulator and reads `export/urdf/tinfox.urdf`.
