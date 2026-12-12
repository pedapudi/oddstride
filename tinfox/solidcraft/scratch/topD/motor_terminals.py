"""Locate the motor ports in the supplied STEP and check the mating envelopes."""
import itertools
import json
import math
import re
from dataclasses import dataclass

import fcl
import numpy as np

from close_tails import ROLE, matrix
from harness_clearance import TESSELLATION
from overhang_bounds import read_parts
from study import HERE, ROOT, build, cmd, paint, read
from working_harness import LEGS, PALETTE
from working_leg_verify import export
from working_sweep import shape


CASE = ROOT / "purchased/RS02.stp"
# Overall female dimensions from the XT30(2+2)-F mechanical drawing.
MATE_DEPTH = 11.80
MATE_WIDTH = 13.30
MATE_THICKNESS = 4.20
POWER_OD = 2.34
CAN_OD = 2.60
REQUIRED = 2.0


def unit(v):
    return v / np.linalg.norm(v)


def rz(angle):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return np.array(((c, -s, 0.), (s, c, 0.), (0., 0., 1.)))


@dataclass(frozen=True)
class Port:
    mouth: np.ndarray
    outward: np.ndarray
    tangent: np.ndarray
    axial: np.ndarray
    powers: tuple
    signal: float


def vendor_datums():
    # Entity IDs identify analytic faces in this particular supplied STEP.
    # The R39.25 axis and R15 output face locate translation. The nine-hole
    # stator circle and the port axes then locate the allowable clock angles.
    data = {int(i): (k, a) for i, k, a in re.findall(
        r"#(\d+)\s*=\s*(\w+)\((.*?)\);", CASE.read_text(), re.S)}

    def refs(i):
        return tuple(map(int, re.findall(r"#(\d+)", data[i][1])))

    def xyz(i):
        return np.array(tuple(map(float, data[i][1].rsplit("(", 1)[1].split(")")[0].split(","))))

    def surface(i):
        p, n, _ = refs(refs(i)[0])
        return xyz(p), xyz(n)

    axial_faces = {}
    for i, (kind, values) in data.items():
        if kind != "CYLINDRICAL_SURFACE":
            continue
        r = float(values.rsplit(",", 1)[1])
        if math.isclose(r, 39.25, abs_tol=1e-5):
            axial_faces[r] = surface(i)[0]
        if math.isclose(r, 15., abs_tol=1e-5):
            p, n = surface(i)
            if abs(n[2]) > .99 and p[2] < -27.49:
                axial_faces[r] = p
    center = np.r_[axial_faces[39.25][:2], axial_faces[15.][2]]
    source_ports = []
    for stop, pin_ids, signal_id in ((11993, (12509, 23537), 12380),
                                     (14371, (15365, 16141), 15236)):
        origin, u = surface(stop)
        y = np.cross([0., 0., 1.], u)
        contacts = [surface(i)[0] for i in pin_ids]
        ref = surface(signal_id)[0]
        midpoint = ref - (ref - origin) @ u * u
        source_ports.append(Port(midpoint, u, y, np.array([0., 0., 1.]),
                                 tuple(sorted(float((p-midpoint) @ y) for p in contacts)), 0.))
    # Find the phase of the nine-tap stator circle using its 2.5 mm drills.
    first = source_ports[0].outward
    ao = math.degrees(math.atan2(first[1], first[0]))
    for i, (k, val) in data.items():
        if k == "CYLINDRICAL_SURFACE" and abs(float(val.rsplit(",", 1)[1])-1.25) < 1e-6:
            p, n = surface(i)
            v = p - center
            if abs(n[2]) > .99 and abs(np.linalg.norm(v[:2])-36.5) < .01:
                phase = (math.degrees(math.atan2(v[1], v[0]))-ao) % 40
                break
    return center, ao, phase, source_ports


def installed_ports(race_exits=None):
    center, ao, phase, ports = vendor_datums()
    base = {c["params"].get("name"): c for c in read(HERE/"PanStanding.json")}
    group_files = {n: read(ROOT/"assemblies"/(n+".json")) for n in
                   ("roll_fixed", "carrier_group", "thigh_group", "thigh_group_R")}
    out = {}
    for leg, (_, sy) in LEGS.items():
        for role, (group, occurrence, source) in ROLE.items():
            if group == "thigh" and sy < 0:
                source += "_R"
            motor = next(c for c in group_files[source] if c["params"].get("name") == occurrence)
            frame = matrix(base[f"{leg}_{group}"]) @ matrix(motor)
            # Register the opposed pair to the nearest stock cable clock.
            # Re-indexing on the nine bolt positions permits 20 degree
            # increments for an opposed pair. The knee pair must align
            # with the two native thigh ports (clock 40 in motor axes).
            desired = 40. if role == "Knee" else 45.
            if role == "Roll" and race_exits is not None:
                anchor = frame[:3,:3].T @ (np.asarray(race_exits[leg])-frame[:3,3])
                desired = math.degrees(math.atan2(anchor[1],anchor[0]))
            index = round((desired-phase)/20.)
            # Twenty degrees describes the opposed pair as a set. The
            # directed part can be clocked only in actual 40 degree bolts.
            aim = phase + 20.*index + (180. if index%2 else 0.)
            rot = frame[:3, :3] @ rz(aim+ao) @ np.diag((1., -1., -1.))
            shift = frame[:3, 3] - rot @ center
            out[leg+role] = (group, rot, shift, tuple(
                Port(rot @ p.mouth + shift, rot @ p.outward, rot @ p.tangent,
                     rot @ p.axial, p.powers, p.signal) for p in ports))
    return out


def mate_solid(name, port, leg, towards=0.):
    o = port.mouth + towards*port.outward
    u, v = port.tangent, port.axial
    w = MATE_WIDTH/2
    h = MATE_THICKNESS/2
    return [cmd("sketch.create", name="Face"+name, plane={"origin":o.tolist(),
                "x_dir":u.tolist(), "y_dir":v.tolist()}),
            cmd("sketch.line", points=[[-w,-h],[w,-h],[w,h],[-w,h]], closed=True),
            cmd("sketch.finish"),
            cmd("solid.extrude", distance=MATE_DEPTH, operation="new", body_name=name),
            *paint(name, PALETTE[leg], "PLA")]


def mate_points(port):
    # Rectangular outer envelope. Its inner section intentionally mates
    # with the connector contacts. The carrier and thigh remain obstacles.
    return np.array([port.mouth + a*port.outward + b*port.tangent + c*port.axial
                     for a, b, c in itertools.product((0., MATE_DEPTH),
                     (-MATE_WIDTH/2, MATE_WIDTH/2), (-MATE_THICKNESS/2, MATE_THICKNESS/2))])


def check_mates(kin, limbs, ports):
    blocks = []
    for tag, (group, _, _, pp) in ports.items():
        o = kin.J[tag[:2]+"_hip"]["a" if group == "carrier" else "b"] if group != "rollfixed" else None
        for i, p in enumerate(pp):
            vv = mate_points(p)
            lo, hi = vv.min(0), vv.max(0)
            # Local box is aligned to the mating axis, not a world AABB.
            probe = fcl.CollisionObject(fcl.Box(MATE_DEPTH, MATE_WIDTH, MATE_THICKNESS),
                                         fcl.Transform(np.column_stack((p.outward,p.tangent,p.axial)), vv.mean(0)))
            for name, (occ, v, f) in limbs.items():
                if not kin.occ.get(occ, "").startswith(tag[:2]+"_") or name.startswith("RS02"):
                    continue
                if np.any(lo - REQUIRED > v.max(0)) or np.any(hi + REQUIRED < v.min(0)):
                    continue
                a = shape(v, f)
                req = fcl.CollisionRequest(num_max_contacts=1)
                overlap = fcl.collide(probe, a, req, fcl.CollisionResult()) > 0
                dist = fcl.distance(probe, a, fcl.DistanceRequest(), fcl.DistanceResult())
                if overlap or dist - TESSELLATION < REQUIRED:
                    blocks.append({"port": f"{tag}-{i+1}", "body": name,
                                   "gap": 0. if overlap else max(0., dist-TESSELLATION),
                                   "overlap": overlap, "same_group": occ == o})
    return blocks


if __name__ == "__main__":
    k, _, _ = read_parts()
    from close_fixed import runs
    routes = runs()[0]
    ports = installed_ports({leg:next(r.points[-1] for r in routes if r.name=="Fixed"+leg+"Roll")
                             for leg in LEGS})
    obstacles = export(k)
    blocks = check_mates(k, obstacles, ports)
    out = {"source": str(CASE.relative_to(ROOT)),
           "mate_envelope": [MATE_DEPTH, MATE_WIDTH, MATE_THICKNESS],
           "ports": {s: [{"mouth": p.mouth.tolist(), "withdrawal": p.outward.tolist(),
                           "power_pitch": p.powers[1]-p.powers[0]} for p in values[3]]
                     for s, values in ports.items()}, "standing": blocks}
    (HERE/"TerminalDatums.json").write_text(json.dumps(out, indent=2)+"\n")
    build("TerminalMateProbes", [c for name, value in ports.items() for i, p in enumerate(value[3])
                                  for c in mate_solid(name+str(i+1), p, name[:2])])
    print(json.dumps(blocks, indent=1))
