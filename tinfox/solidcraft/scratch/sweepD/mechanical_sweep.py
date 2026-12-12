"""Run the clamped 698-pose leg-to-body check on the closed harness geometry."""
import argparse
import json
from pathlib import Path
from time import time_ns

import numpy as np

from installed import aft
from motion_check import Item, signed_gap
from port_layout import DIR, HERE, placed_frame
from segment_check import installed_segments, poses

TARGET = 1.199
SEARCH_MM = 8.
EXTERIOR = (
    "EndFrame", "Pack", "Brake", "TwinPackReceiver", "ServiceRack",
    "CrownWithTail", "PrintBay", "HeadCradle", "ExtendedPan", "Sensor",
    "Cam", "LidarPuck", "RubberBase", "Release", "RailCatch", "PivotPin",
    "RollHousing", "RollRetainer", "DF", "VendorMotor", "Boot",
)
LIMB = ("Carrier", "Thigh", "KneeStatorRing", "InputCrank", "Pushrod", "Shin",
        "Foot", "VendorMotor")
ROLL_BODY = ("RollHousing", "RollRetainer", "VendorMotorFLRoll",
             "VendorMotorFRRoll", "VendorMotorRLRoll", "VendorMotorRRRoll")


def rigid_parts(release=False):
    kin, refs, world = installed_segments()
    load = aft.sources()[0]["read_stl"]
    for name, stem in (("ExtendedPan", "MotionPortPanClear"),
                       ("ExtendedPan (2) (2)", "AnchorFLBottomGlandClear")):
        world[name] = (0, *load(DIR / f"{stem}.stl"))
    if release:
        from mechanical_release import release_world
        world = release_world(kin, world)
    legs = [Item(n, *data) for n, data in world.items() if data[0] and n.startswith(LIMB)]
    body = [Item(n, *data) for n, data in world.items() if not data[0] and n.startswith(EXTERIOR)]
    return kin, refs, legs, body


def bearing_interface(kin, limb, body):
    """Exclude the intended bearing fit between each roll carrier and its own housing."""
    if not limb.n.startswith("Carrier") or not body.n.startswith(ROLL_BODY):
        return False
    corner = kin.occ[limb.o][:2]
    index = ("FL", "FR", "RL", "RR").index(corner) + 1
    suffix = "" if index == 1 else f" ({index})"
    return body.n in ("RollHousing" + suffix, "RollRetainer" + suffix,
                      "VendorMotor" + corner + "Roll")


def run(start, stop, release=False):
    kin, refs, legs, body = rigid_parts(release)
    valid = np.array([[not bearing_interface(kin, a, b) for b in body] for a in legs])
    low, high = np.array([b.a for b in body]), np.array([b.b for b in body])
    checked, worst, fails = [], None, []
    pairs_evaluated = 0
    for label, pose in poses(kin, refs, True, (start, stop), False):
        deltas = kin.deltas(pose)
        for a in legs:
            a.loc(deltas[a.o])
        row = None
        for a, include in zip(legs, valid):
            sep = np.maximum(0., np.maximum(a.a - high, low - a.b))
            limit = SEARCH_MM if row is None else max(TARGET, row[0])
            for j in np.flatnonzero(include & (np.linalg.norm(sep, axis=1) < limit)):
                b = body[j]
                d = signed_gap(a, b)
                entry = (float(d), label, a.n, b.n)
                row = entry if row is None else min(row, entry)
                pairs_evaluated += 1
                if d < TARGET:
                    fails.append(entry)
        if row is not None:
            worst = row if worst is None else min(worst, row)
        checked.append(row if row is not None else (None, label, None, None))
    payload = dict(poses=checked, minimum=worst, failures=fails,
                   threshold_mm=TARGET, search_mm=SEARCH_MM,
                   evaluated=pairs_evaluated,
                   leg_solids=[a.n for a in legs], body_solids=[b.n for b in body])
    prefix = "release" if release else "mechanical"
    dst = Path(__file__).with_name(f"{prefix}_sweep_{start}_{stop}.json")
    if dst.exists():
        archive = dst.parent/"superseded"/str(time_ns())
        archive.mkdir(parents=True)
        dst.rename(archive/dst.name)
    dst.write_text(json.dumps(payload, indent=1) + "\n")
    print(start, stop, worst, len(fails), pairs_evaluated, flush=True)


def compare_crown():
    """Repeat the crown comparisons with the pre-relief crown and stock inner thighs."""
    kin, refs, legs, body = rigid_parts()
    load = aft.sources()[0]["read_stl"]
    previous = Item("Crown before reliefs", 0, *load(HERE / "MechanicalBaseCrown.stl"))
    current = next(b for b in body if b.n == "CrownWithTail")
    cut_limbs = [a for a in legs if a.n.startswith(("ThighInner", "ThighForkPlate"))]
    pairs = []
    for active in cut_limbs:
        corner = kin.occ[active.o][:2]
        stock = active
        if active.n.startswith("ThighInner"):
            suffix = "_R" if corner.endswith("R") else ""
            v, faces = load(HERE / f"MechanicalStock_thigh_inner{suffix}.stl")
            frame = placed_frame(corner, "Knee")
            stock = Item(active.n, active.o, v@frame[:3, :3].T + frame[:3, 3], faces)
        pairs.append((stock, active))
    changed = []
    for label, q in poses(kin, refs, True, nominal=False):
        deltas = kin.deltas(q)
        for old, new in pairs:
            before_after = []
            for limb, shell in ((old, previous), (new, current)):
                limb.loc(deltas[limb.o])
                sep = np.maximum(0., np.maximum(limb.a-shell.b, shell.a-limb.b))
                before_after.append(signed_gap(limb, shell) if np.linalg.norm(sep) < SEARCH_MM else None)
            if any(v is not None and v < TARGET for v in before_after):
                changed.append((label, new.n, *before_after))
    dst = Path(__file__).with_name("mechanical_crown_comparison.json")
    result = dict(poses=698, below_target=changed)
    dst.write_text(json.dumps(result, indent=1) + "\n")
    print(*changed, sep="\n", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("start", type=int, nargs="?", default=0)
    parser.add_argument("stop", type=int, nargs="?", default=698)
    parser.add_argument("--compare-crown", action="store_true")
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    if args.compare_crown:
        compare_crown()
    else:
        run(args.start, args.stop, args.release)
