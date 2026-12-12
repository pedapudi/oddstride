"""Check the STEP-datum cable candidates with their owning rigid groups."""
import json
import math
import sys

import numpy as np

import aft_clearance as aft
from harness_clearance import sweep, tube_sections
from motor_terminals import mate_points
from overhang_bounds import read_parts
from study import HERE, build
from terminal_paths import Arc, Helix, routed_ports, study_paths


def frame_id(kin, leg, frame):
    if frame == "rollfixed":
        return 0
    return kin.J[leg+"_hip"]["a" if frame == "carrier" else "b"]


def mesh_parts(path):
    parts = []
    for section in path.sections:
        if isinstance(section, Arc):
            n = math.ceil(section.angle/(2*math.acos(1.-.043/section.radius)))
            parts.append(section.sample(max(3,n)))
        elif isinstance(section, Helix):
            parts.append(section.sample(math.ceil(section.length/1.5)))
        else:
            extent = np.linalg.norm(section[1]-section[0])
            parts.append(np.linspace(*section, max(3,math.ceil(extent/2.))))
    return tube_sections(parts, path.diameter)


def mesh_obstacles(kin, ports):
    v, f = aft.sources()[0]["read_stl"](HERE/"TerminalVendor.stl")
    result = {}
    fbox = np.array(((0,1,3),(0,3,2),(4,7,5),(4,6,7),(0,4,5),(0,5,1),
                     (2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)),dtype=np.int32)
    for label, (frame, rot, origin, faces) in ports.items():
        o = frame_id(kin,label[:2],frame)
        # Check supplied housing in addition to the established envelope.
        result["VendorMotor"+label] = o, v@rot.T+origin, f
        for i, face in enumerate(faces):
            result["MatingEnvelope"+label+str(i+1)] = o, mate_points(face), fbox
    return result


def check(extremes=False):
    kin, _, _ = read_parts()
    tails, lengths, unresolved, factory = study_paths(kin)
    ports = routed_ports()
    mesh = [(t.name,frame_id(kin,t.leg,t.frame),*mesh_parts(t),t.radius,t.joined_mate) for t in tails]
    (HERE/"TerminalCandidateLengths.json").write_text(json.dumps({"lengths_mm":lengths,
            "unresolved":unresolved},indent=2)+"\n")
    src = HERE/"TerminalInstalled.sc"
    sweep(crossing_factory=factory,source=src,tag="TerminalAsRouted",
          pose_filter=(lambda i:isinstance(i,str)) if extremes else None,
          destination=HERE/("TerminalAsRoutedExtremes.json" if extremes else "TerminalAsRoutedSweep.json"),
          capture=6.,terminal_meshes=mesh,extra_obstacles=mesh_obstacles(kin,ports))


def cad():
    kin, _, _ = read_parts()
    tails, _, _, factory = study_paths(kin)
    # Build the terminal and carrier routes separately from the flex bows
    # so the checked geometry is selectable in the cutaway model.
    build("TerminalCandidateTails", [c for v in tails for c in v.commands()])
    q = {leg:(0.,30.,-60.) for leg in kin.legs}
    build("TerminalCandidateBows", [c for v in factory(kin,q,kin.deltas(q)) for c in v.commands()])


if __name__ == "__main__":
    if "cad" in sys.argv:
        cad()
    else:
        check("extremes" in sys.argv)
