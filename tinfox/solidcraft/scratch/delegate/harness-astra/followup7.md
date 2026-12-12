# Follow-up 7: promote chassis D into the shared model (coordinator, 2026-12-05)

The owner's goal is a stable, viable Tinfox design; chassis D is the accepted body (owner-directed form: "the prior design was a lot closer", rectangular bay, packs over the rear roll housings). Promote it.

Hard rules: no git commands, no sudo, never stop processes by name; never touch `fusion_native/`, `/home/sunil/git/oddstride/electronics/`, `AGENTS.md`. You may now write `parts/`, `frames/`, `assemblies/`, `params.json`, `build/` and `renders/` under `/home/sunil/git/oddstride/tinfox/solidcraft`. The previous body stays recoverable from git; do not delete its definitions if anything still references them; mark them superseded in `STATUS.md`.

1. Move the chassis D parts (end frames as fitted, spine, pack bridge, receiver, rack, optics carrier, skins, pan, crown, door, lid, gates/pins, harness guides as part features) from `scratch/topD/port_harness/ReleaseInstalled.sc` into named shared parts and the main assembly (`./assemble.py all` and `--lite`), following GUIDE.md and INTERFACES.md conventions. Legs and actuators unchanged.
2. Rebuild: `./build.py` for the changed parts, `./assemble.py --lite all`, and the standard checks: `checks/fastcheck.py` static and sweep (if it refuses repeated components, fix the assembly so it does not, rather than editing checks), and `FRAMES=B checks/fastcheck-integration.sh` if it applies to the new body. Results must match the scratch release (0 overlaps, ≥ 1.345 mm sweep minimum; harness rules) or explain any difference.
3. Export STEP for the CNC end frames and DXF for the folded-sheet parts into `releases/quote-chassisD/` with a README (material, thickness, bends, quantities), and print-ready STL/3MF with orientation notes for the printed parts. No uploads or orders.
4. Update STATUS.md (milestone), REPORT.md phase-2 section (short: what chassis D is, numbers, checks, bench items), and re-render `renders/chassisD_studio.png`.
Final message under 250 words: files promoted, check results, exports, anything not done.
