#!/usr/bin/env python3
"""Pick the representative hip/knee combinations per leg class from the 698-pose set.
Writes scratch/roll_range/poses.json: list of jobs {id, cls, group, hip, knee, roll_used:[...], src_pose (kit joints, mirrored so the
studied leg is the left one)}."""
import json, pathlib, math
ROOT = pathlib.Path(__file__).resolve().parents[2]
KIT = ROOT.parent / "proposals/sculpted/model/fusion_native/kit/data/joint_range.json"
P = json.loads(KIT.read_text())["poses"]
MIR = {"FL": "FR", "FR": "FL", "RL": "RR", "RR": "RL"}

def mirror(j):
    return {MIR[k]: v for k, v in j.items()}

jobs = []
for cls, (L, R) in (("front", ("FL", "FR")), ("rear", ("RL", "RR"))):
    combos = {}   # (hip, knee) -> {"rolls": set, "motions": set, "pose": joints (studied leg = L)}
    for p in P:
        for leg in (L, R):
            r, h, k = p["joints_deg"][leg]
            key = (round(h, 2), round(k, 2))
            c = combos.setdefault(key, {"rolls": set(), "motions": set(), "pose": None, "best_roll": -1e9})
            c["rolls"].add(round(r, 2)); c["motions"].add(p["motion"])
            if r > c["best_roll"]:      # keep the pose row with the largest roll for this combo as context
                c["best_roll"] = r
                c["pose"] = p["joints_deg"] if leg == L else mirror(p["joints_deg"])
                c["src"] = f'{p["motion"]} {p["phase"]} ({leg})'
    keys = list(combos)
    # self-right anchors: combos that occur in self-right with roll >= 20, plus the inversion combos
    sr = [k for k in keys if "self-right" in combos[k]["motions"] and max(combos[k]["rolls"]) >= 20]
    hs = [k[0] for k in keys]; ks = [k[1] for k in keys]
    ext = {min(keys, key=lambda k: k[0]), max(keys, key=lambda k: k[0]), min(keys, key=lambda k: k[1]), max(keys, key=lambda k: k[1]),
           min(keys, key=lambda k: k[0] + k[1]), max(keys, key=lambda k: k[0] + k[1]),
           min(keys, key=lambda k: k[0] - k[1]), max(keys, key=lambda k: k[0] - k[1]),
           max(keys, key=lambda k: max(combos[k]["rolls"])), min(keys, key=lambda k: min(combos[k]["rolls"]))}
    chosen = list(dict.fromkeys(list(ext) + sr))
    # farthest-point fill to about 25 + anchors
    def d(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])
    while len(chosen) < len(set(ext)) + len(sr) + 25 - len(set(ext)):
        far = max(keys, key=lambda k: min(d(k, c) for c in chosen))
        chosen.append(far)
    # each non-chosen combo is represented by the nearest chosen one
    rep = {c: 0 for c in chosen}
    for k in keys:
        rep[min(chosen, key=lambda c: d(k, c))] += 1
    for i, k in enumerate(chosen):
        c = combos[k]
        jobs.append({"id": f"{cls[0]}a{i:02d}", "cls": cls, "group": "a" + ("/b" if k in sr and 44.0 in c["rolls"] else "") + ("/sr" if k in sr else ""),
                     "hip": k[0], "knee": k[1], "roll_used": [min(c["rolls"]), max(c["rolls"])],
                     "motions": sorted(c["motions"]), "represents": rep[k], "src": c["src"], "pose": c["pose"]})
    print(cls, len(keys), "combos;", len(chosen), "chosen;", len(sr), "self-right with roll >= 20")
# synthetic poses
def legs(fh, rh, k, roll=0):
    return {"FL": [roll, fh, k], "FR": [roll, fh, k], "RL": [roll, rh, k], "RR": [roll, rh, k]}
for cls in ("front", "rear"):
    c0 = cls[0]
    jobs.append({"id": f"{c0}c", "cls": cls, "group": "c", "hip": 80, "knee": -150, "roll_used": None, "src": "tucked forward",
                 "pose": legs(80, 80, -150) if cls == "front" else legs(30, 80, -150)})
    if cls == "front":
        jobs[-1]["pose"]["RL"] = [0, 30, -60]; jobs[-1]["pose"]["RR"] = [0, 30, -60]
    else:
        jobs[-1]["pose"]["FL"] = [0, 30, -60]; jobs[-1]["pose"]["FR"] = [0, 30, -60]
    h = -35 if cls == "front" else 35
    jobs.append({"id": f"{c0}d", "cls": cls, "group": "d", "hip": h, "knee": -70, "roll_used": None, "src": "earlier coordinated-roll pose", "pose": legs(-35, 35, -70)})
    jobs.append({"id": f"{c0}e", "cls": cls, "group": "e", "hip": 30, "knee": -60, "roll_used": [0, 0], "src": "stand", "pose": legs(30, 30, -60)})
json.dump(jobs, open(pathlib.Path(__file__).parent / "poses.json", "w"), indent=1)
for j in jobs:
    print(j["id"], j["group"], j["hip"], j["knee"], j["roll_used"], j.get("represents"), j["src"])
