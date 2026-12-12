"""DFMA cable-envelope verification against native fixed and moving solids."""
import itertools
import json
import math
import sys

import fcl
import numpy as np

import aft_clearance as aft
from dfma_check import SCENE
from harness_crossings import crossings
from overhang_bounds import read_parts
from study import HERE, ROOT, build, cmd
from working_leg_verify import export
from working_sweep import K, shape

POSES = ROOT / "scratch/sweepD/joint_range.json"
TESSELLATION = .045
TEST_GAP = 2.
SOLID_NAMES = (
    "EndFrame", "Brake", "TwinPackReceiver", "ServiceRack", "CrownWithTail",
    "PrintBay", "HeadCradle", "ExtendedPan", "Pack", "DFCore", "DFLogic",
    "DFFrontBreakout", "DFRearBreakout", "DFComputerPower",
    "FixedFL", "FixedFR", "FixedRL", "FixedRR", "Boot", "LinkMate", "PdnLinkFixed",
)


def fixed_meshes(source=None, tag="Harness"):
    root = HERE / (tag + "ObstacleMeshes")
    root.mkdir(exist_ok=True)
    src = source or HERE / "HarnessCheckBody.sc"
    if not src.exists():
        src = HERE / "HarnessRacewayFit.sc"
    if not src.exists():
        src = SCENE
    build(tag+"CheckNames", [cmd("inspect.measure", names_only=True)],
          src, keep=False, results=True)
    names = json.loads((HERE / (tag+"CheckNames_out.json")).read_text())[-1]["bodies"]
    table = {}
    for n in (b["name"] for b in names):
        for prefix in SOLID_NAMES:
            if n.startswith(prefix):
                group = n if not n.startswith("DF") else prefix
                if n.startswith("EndFrame"):
                    group = n
                table.setdefault(group, []).append(n)
                break
    paths = {n: root / f"{i}.stl" for i, n in enumerate(table)}
    build(tag+"CheckObstacles", [cmd("file.export", path=str(paths[n]),
                                       bodies=ns, chord=TESSELLATION)
                                    for n, ns in table.items()], src, keep=False)
    load = aft.sources()[0]["read_stl"]
    return {n: (0, *load(path)) for n, path in paths.items()}


def tube(arcs, diameter):
    # Chord error stays below 0.065 mm. Enlarge the polygon tube so its
    # faces enclose the nominal round cable plus the chord allowance.
    parts = []
    for a in arcs:
        n = math.ceil(a.angle / (2 * math.acos(1 - .065 / a.radius)))
        parts.append(a.sample(max(2, n)))
    return tube_sections(parts, diameter)


def tube_sections(parts, diameter):
    radial_steps = 12
    radius = (diameter / 2 + .067) / math.cos(math.pi / radial_steps)
    p = np.concatenate([parts[0], *(q[1:] for q in parts[1:])])
    tangents = np.gradient(p, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    basis = np.eye(3)[np.abs(tangents).argmin(axis=1)]
    u = np.cross(tangents, basis)
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(tangents, u)
    phi = np.arange(radial_steps) * math.tau / radial_steps
    rings = p[:, None, :] + radius * (np.cos(phi)[None, :, None] * u[:, None, :] +
                                     np.sin(phi)[None, :, None] * v[:, None, :])
    # A circumscribed polygon at each section and an extra axial point
    # on each end keep the bound conservative at guide transitions.
    pts = np.vstack((rings.reshape(-1, 3), p[0], p[-1]))
    faces = []
    for i, j in itertools.product(range(len(p) - 1), range(radial_steps)):
        k = (j + 1) % radial_steps
        a, b = i * radial_steps + j, i * radial_steps + k
        c, d = a + radial_steps, b + radial_steps
        faces.extend(((a, b, c), (b, d, c)))
    for j in range(radial_steps):
        k = (j + 1) % radial_steps
        b = (len(p) - 1) * radial_steps
        faces.extend(((len(pts) - 2, k, j), (len(pts) - 1, b + j, b + k)))
    return pts, np.array(faces, dtype=np.int32)


def pair(lo, hi, obj, verts, faces, t, name, obstacle, pose, capture=3.5):
    mov, mesh, bound, instance = obstacle
    if np.linalg.norm(np.maximum(0, np.maximum(lo - bound[1], bound[0] - hi))) >= capture:
        return None
    d = fcl.distance(obj, instance, fcl.DistanceRequest(), fcl.DistanceResult())
    if d > 0:
        # Full containment contributes no crossing of surface triangles.
        # Evaluate it when the two bounding boxes fully nest.
        if np.all(lo >= bound[0]) and np.all(hi <= bound[1]):
            p = (verts[0] - t[:3, 3]) @ t[:3, :3]
            if K.contains(mesh[0], mesh[1], p):
                d = 0.
    gap = max(0., float(d) - TESSELLATION)
    if gap < capture:
        return {"pose": pose, "cable": name, "body": mov, "gap": gap,
                "overlap": d <= 0.}
    return None


def sweep(limit=None, *, crossing_factory=crossings, source=None, tag="Harness",
          pose_filter=None, destination=None, capture=3.5, terminal_meshes=(),
          extra_obstacles=None):
    kin, pp, _ = read_parts()
    real_motors = any(n.startswith("VendorMotor") for n in extra_obstacles or {})
    limbs = {n: v for n, v in export(kin).items()
             if not n.startswith(("EndFrame", "HeadCradle", "SensorFascia"))
             and not (real_motors and n.startswith("RS02"))}
    by_name = fixed_meshes(source, tag) | limbs | (extra_obstacles or {})
    objects = {n: (o, (v, f), shape(v, f)) for n, (o, v, f) in by_name.items()}
    fixed_wire_names = tuple(n for n in by_name if n.startswith(("Fixed","Boot","LinkMate","PdnLinkFixed")))
    pose_data = json.loads(POSES.read_text())["poses"]
    assert len(pose_data) == 698
    poses = [(i, {l: kin.clamp(l, kin.sc_values(l, x))[0]
                  for l, x in p["joints_deg"].items()})
             for i, p in enumerate(pose_data)]
    for label in ("Stand", "Sit", "Tuck"):
        for a in (-62, 0, 62):
            poses.append((f"{label} {a}", {l: kin.sc_values(l, (a, pp[label][l + "_hip"],
                                                                pp[label][l + "_knee"])) for l in kin.legs}))
    if limit is not None:
        poses = poses[:limit]
    if pose_filter is not None:
        poses = [(i, q) for i, q in poses if pose_filter(i)]
    rows, groups = [], {}
    nearest_kit = None
    nearest_cases = {}
    terminals = []
    for name, o, v, f, rad, mate in terminal_meshes:
        terminals.append((name, o, v, f, rad, mate, shape(v, f)))
    for index, q in poses:
        t = kin.deltas(q)
        current = []
        for name, (o, (v, f), obj) in objects.items():
            d = t.get(o, np.eye(4))
            obj.setTransform(fcl.Transform(d[:3, :3], d[:3, 3]))
            if o in kin.fixed or o not in kin.occ:
                a, b = v.min(0), v.max(0)
            else:
                lim = np.array(list(itertools.product(*zip(v.min(0), v.max(0)))))
                x = lim @ d[:3, :3].T + d[:3, 3]
                a, b = x.min(0), x.max(0)
            current.append((d, (name, (v, f), (a, b), obj)))
        def cable_objects():
            for cable in crossing_factory(kin, q, t):
                v, f = tube(cable.arcs, cable.diameter)
                yield cable.name, v, f, min(p.radius for p in cable.arcs), shape(v, f), cable.length, None
            for name, o, v, f, radius, mate, obj in terminals:
                d = t.get(o, np.eye(4))
                obj.setTransform(fcl.Transform(d[:3,:3],d[:3,3]))
                yield name, v@d[:3,:3].T+d[:3,3], f, radius, obj, None, mate

        for cable_name, v, f, radius, obj, length, mate in cable_objects():
            a, b = v.min(0), v.max(0)
            same = groups.setdefault(cable_name, {"length": length, "minimum_radius":
                                     radius if math.isfinite(radius) else None, "smallest_positive": None})
            if math.isfinite(radius):
                same["minimum_radius"] = min(radius, same["minimum_radius"])
            for d, obs in current:
                # The tail starts at its own plug face. Power/CAN wires
                # emerging there are within the electrical interface.
                if obs[0] == mate:
                    continue
                if length is None and obs[0].startswith("Fixed"):
                    # Fixed and terminal wire sections may share the
                    # same bundle at the split. This is a solid clearance
                    # test, which still checks the actual outlet bodies.
                    continue
                found = pair(a, b, obj, v, f, d, cable_name, obs, index, capture)
                if found is None:
                    continue
                if not found["overlap"] and (same["smallest_positive"] is None
                                    or found["gap"] < same["smallest_positive"]["gap"]):
                    same["smallest_positive"] = found
                if isinstance(index, int) and (nearest_kit is None or found["gap"] < nearest_kit["gap"]):
                    nearest_kit = found
                if isinstance(index, str) and (index not in nearest_cases or found["gap"] < nearest_cases[index]["gap"]):
                    nearest_cases[index] = found
                if found["gap"] < TEST_GAP:
                    rows.append(found)
        for name in fixed_wire_names:
            _, (v, f), obj = objects[name]
            a, b = v.min(0), v.max(0)
            for d, obs in current:
                if obs[0] not in limbs or limbs[obs[0]][0] in kin.fixed:
                    continue
                found = pair(a, b, obj, v, f, d, name, obs, index, capture)
                if found:
                    if isinstance(index, int) and (nearest_kit is None or found["gap"] < nearest_kit["gap"]):
                        nearest_kit = found
                    if isinstance(index, str) and (index not in nearest_cases or found["gap"] < nearest_cases[index]["gap"]):
                        nearest_cases[index] = found
                    if found["gap"] < TEST_GAP:
                        rows.append(found)
        if isinstance(index, int) and index % 100 == 99:
            print(index + 1, len(rows), flush=True)
    out = {"kit_poses": sum(isinstance(i, int) for i, _ in poses),
           "extremes": [i for i, _ in poses if isinstance(i, str)],
           "groups": groups, "nearest_kit": nearest_kit, "nearest_cases": nearest_cases,
           "violations": rows}
    dest = destination or HERE / ("HarnessClockPilot.json" if limit is not None else "HarnessClockSweep.json")
    dest.write_text(json.dumps(out, indent=1) + "\n")
    print(dest, len(rows), flush=True)


if __name__ == "__main__":
    sweep(int(sys.argv[1]) if len(sys.argv) > 1 else None)
