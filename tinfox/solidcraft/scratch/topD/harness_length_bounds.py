"""Lower bounds for the proposed power runs, counting the exact moving arcs."""
import json
import sys

import numpy as np

from harness_crossings import crossings
from overhang_bounds import read_parts
from study import HERE, ROOT
from working_harness import LEGS


def calculate():
    kin, _, _ = read_parts()
    poses = json.loads((ROOT/"scratch/sweepD/joint_range.json").read_text())["poses"]
    fixed = json.loads((HERE/"HarnessFixedStubs.json").read_text())
    result = {}
    for idx, q in enumerate(poses):
        q = {l:kin.clamp(l,kin.sc_values(l,v))[0] for l,v in q["joints_deg"].items()}
        c = {v.name:v for v in crossings(kin,q,kin.deltas(q))}
        for leg in LEGS:
            for motor in ("Hip","Knee"):
                s = fixed["Fixed"+leg+motor]
                for conductor in ("Positive","Return"):
                    r = c[leg+"Roll"+motor+conductor]
                    # Measure from the twin lead centre, minus the
                    # maximum offset of the selected individual core.
                    end = np.array(s["centers"][-1])
                    lead = max(0.,np.linalg.norm(end-r.arcs[0].start)-1.17)
                    total = s["length_mm"] + lead + r.length
                    if motor == "Knee":
                        p = c[leg+"PitchKnee"+conductor]
                        total += np.linalg.norm(r.arcs[-1].end-p.arcs[0].start) + p.length
                    key = leg+motor+conductor
                    bounds = result.setdefault(key,{"min_mm":float("inf"),"max_mm":0.})
                    bounds["min_mm"] = min(bounds["min_mm"],total)
                    if total > bounds["max_mm"]:
                        bounds["max_mm"], bounds["max_pose"] = total, idx
                    if idx == 0:
                        bounds["stand_mm"] = total
    (HERE/"HarnessLengthBounds.json").write_text(json.dumps(result,indent=1)+"\n")
    print(json.dumps(result,indent=1))


if __name__=="__main__":
    calculate()
