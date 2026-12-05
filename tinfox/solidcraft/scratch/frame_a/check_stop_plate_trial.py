#!/usr/bin/env python3
"""Measure one uninstalled stop proposal with the existing fastcheck kernels."""

import argparse
import hashlib
import json
import sys
from pathlib import Path


WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
sys.path.insert(0, str(ROOT / "checks"))
import fastcheck


def main():
    assembly = WORK / "asm_lite_A_stop_plate_trial/tinfox.sc"
    cache = assembly.parent / "fastcheck"
    cache.mkdir(exist_ok=True)
    # Keep the checker's short-lived export command results in the owned directory.
    fastcheck.ROOT = WORK
    if not (cache / "scene.json").exists() or json.loads((cache / "scene.json").read_text()).get(
        "assembly_sha256"
    ) != fastcheck.sha(assembly):
        fastcheck.export(assembly, 0.05, cache)
    scene = fastcheck.Scene(cache)
    identity = scene.kin.deltas({})

    pairs = []
    for plate in scene.select(r"^StopPlate"):
        for neighbor in scene.select(r"^(EndWall|Floor|Deck|RollHousing|Carrier|StopSpacer)"):
            if scene.lo[plate, 0] * scene.hi[neighbor, 0] < 0 and "Floor" not in scene.names[neighbor] and "Deck" not in scene.names[neighbor]:
                continue
            gap, points = scene.pair(plate, neighbor, identity[int(scene.occ[plate])], identity[int(scene.occ[neighbor])])
            row = {"a": scene.names[plate], "b": scene.names[neighbor], "gap_mm": round(gap, 6), "points": points}
            if gap == 0:
                row.update(scene.overlap(plate, neighbor, identity[int(scene.occ[plate])], identity[int(scene.occ[neighbor])]))
            pairs.append(row)

    sweeps = {}
    plates = sorted(scene.select(r"^StopPlate"), key=lambda i: scene.lo[i, 0])
    for leg, plate in zip(("RR", "FL"), plates):
        carrier, = [i for i, name in enumerate(scene.names) if name.startswith("Carrier") and scene.leg[i] == leg]
        sweeps[leg] = []
        for half_degree in range(-124, 125):
            q = half_degree / 2
            delta = scene.kin.deltas({leg: scene.kin.sc_values(leg, (q, 30, -60))})
            tp, tc = delta[int(scene.occ[plate])], delta[int(scene.occ[carrier])]
            gap, points = scene.pair(plate, carrier, tp, tc)
            row = {"roll_deg": q, "gap_mm": round(gap, 6), "points": points}
            if gap == 0:
                row.update(scene.overlap(plate, carrier, tp, tc))
            sweeps[leg].append(row)

    removal = fastcheck.removal(scene, argparse.Namespace(leg="FL", q="0,0,0", dx=1.5, slope=-0.35,
                                 dist=225, step=0.5, margin=5.0, skip=None, procs=4))
    data = {"assembly_sha256": fastcheck.sha(assembly), "fastcheck_sha256": hashlib.sha256(
        (ROOT / "checks/fastcheck.py").read_bytes()).hexdigest(), "chord_mm": 0.05,
        "static_pairs": pairs, "roll_sweeps": sweeps, "removal": removal}
    (WORK / "stop_plate_trial_checks.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
