"""Sections through the front roll barrel and trim limits for cable lands."""
import json
import math

import fcl
import numpy as np

from overhang_bounds import read_parts
from study import HERE
from working_leg_verify import export
from working_sweep import shape


def sections():
    kin, pose_values, _ = read_parts()
    limbs = {n: (o, v, f, shape(v, f)) for n, (o, v, f) in export(kin).items()
             if kin.occ[o].startswith(("FL_", "FR_"))}
    sections = {}
    # These are the stock span stations, not proposed anchor placements.
    for pose in ("Stand", "Tuck"):
        for roll in (-62, 0, 62):
            pp = pose_values[pose]
            q = {l: kin.sc_values(l, (roll, pp[l+"_hip"], pp[l+"_knee"])) for l in kin.legs}
            live = []
            for n, (o, v, _, obj) in limbs.items():
                t = kin.deltas(q)[o]
                w = v @ t[:3,:3].T + t[:3,3]
                obj.setTransform(fcl.Transform(t[:3,:3], t[:3,3]))
                live.append((n, w.min(0), w.max(0), obj))
            rows = {}
            for x in (98., 131.65, 145.45, 155.95, 166.45, 176.25):
                fields = []
                for a in range(-180, 180, 5):
                    theta = math.radians(a)
                    p = np.array([x, 68. + 53.5*math.cos(theta), 53.5*math.sin(theta)])
                    s = fcl.CollisionObject(fcl.Sphere(1.34), fcl.Transform(p))
                    data = (float("inf"), "")
                    for n, lo, hi, obj in live:
                        if np.linalg.norm(np.maximum(0, np.maximum(lo-p, p-hi))) > 8.:
                            continue
                        d = fcl.distance(s, obj, fcl.DistanceRequest(), fcl.DistanceResult())
                        data = min(data, (d, n))
                    fields.append([a, None if math.isinf(data[0]) else data[0], data[1]])
                rows[str(x)] = fields
            sections[f"{pose} {roll}"] = rows
    (HERE/"CloseBarrelSections.json").write_text(json.dumps(sections, indent=1)+"\n")


if __name__ == "__main__":
    sections()
