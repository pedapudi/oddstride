"""Open the pan toward the installed fixed leads along its removal axis."""
import json

import numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union

from fixed_design import export_one
from mechanical_release import release_world
from motion_check import Item, signed_gap
from port_layout import DIR, HERE, cmd, make, study
from segment_check import installed_segments, poses, station_samples
from segment_model import flex_segments, static_segments
from verify import EYE, frame_id, tube


def build():
    kin, _, _ = installed_segments()
    tracks = {}
    # A downward-moving pan sees the fixed leads extruded upward in its
    # own frame. Start each tool below its local jacket, above the floor.
    for segment in static_segments(kin,"anchors"):
        if segment.frame!="rollfixed":
            continue
        points=np.asarray(station_samples(segment.sections))
        radius=segment.envelope_diameter/2.+.34
        use=(points[:,0]>=-176.2-radius)&(points[:,0]<=132.+radius)&(points[:,2]<3.+radius)
        if len(points[use])<2:
            continue
        profile=LineString(points[use,:2]).buffer(radius,quad_segs=12)
        floor=float(points[use,2].min()-radius)
        # One open plan profile per corner gives a continuous pull
        # path while retaining the floor beneath the lowest jacket.
        tracks.setdefault(segment.leg,[]).append((floor,profile))
    operations=[]
    tools=[]
    for entries in tracks.values():
        start=min(floor for floor,_ in entries)-.02
        outline=unary_union([p for _,p in entries]).buffer(.08)
        pieces=outline.geoms if outline.geom_type=="MultiPolygon" else [outline]
        for piece in pieces:
            name=f"DropClearance{len(tools)+1}"
            contour=np.asarray(piece.simplify(.075).exterior.coords[:-1]).tolist()
            tools.append(name)
            operations.extend((
                cmd("sketch.create",plane="XY",offset=start,name=name+"Profile"),
                cmd("sketch.line",points=contour,closed=True),cmd("sketch.finish"),
                cmd("solid.extrude",body_name=name,distance=3.-start,operation="new"),
            ))
    operations.append(cmd("solid.combine",target="MotionMachinedPan",tools=tools,operation="cut"))
    make("ReleasePanServiceCut",operations,DIR/"ReleasePanIntegrated.sc")
    make("ReleasePanOffcuts",[cmd("inspect.measure")],DIR/"ReleasePanServiceCut.sc",keep=False,results=True)
    result=json.loads((DIR/"ReleasePanOffcuts_out.json").read_text())[-1]["bodies"]
    primary=max(result,key=lambda body:body["volume_mm3"])
    offcuts=[body["name"] for body in result if body["name"]!=primary["name"]]
    if primary["bbox"]["min"][0]>-175. or primary["bbox"]["max"][0]<130.:
        raise ValueError("The cable opening must retain the complete pan and screw lands")
    cleanup=[cmd("solid.remove",bodies=offcuts)] if offcuts else []
    make("ReleasePanService",cleanup,DIR/"ReleasePanServiceCut.sc")
    make("ReleasePanServiceMeasure",[cmd("inspect.measure")],DIR/"ReleasePanService.sc",keep=False,results=True)
    export_one("ReleasePanService")


def validate():
    kin,refs,original=installed_segments()
    world=release_world(kin,original)
    _,q=next(poses(kin,refs,False))
    delta=kin.deltas(q)
    pan=Item("pan",*world["ExtendedPan"])
    wires=[]
    for s in static_segments(kin,"anchors"):
        occ=frame_id(kin,s.leg,s.frame)
        wire=Item(s.name,occ,*tube(s.sections,s.envelope_diameter,guard=False))
        wire.loc(delta.get(occ,EYE))
        wires.append(wire)
    for s in flex_segments(kin,q,delta,"anchors"):
        wires.append(Item(s.name,0,*tube(s.sections,s.envelope_diameter)))
    hits=[]
    checked=np.r_[np.arange(.5,5.,.5),np.arange(5.,56.,2.)]
    for travel in checked:
        offset=EYE.copy()
        offset[2,3]=-travel
        pan.loc(offset)
        for wire in wires:
            if np.any(wire.a>pan.b) or np.any(pan.a>wire.b):
                continue
            gap=signed_gap(pan,wire)
            if gap<0.:
                hits.append((float(travel),wire.n,gap))
    out=HERE/"MechanicalRelease_PanService.json"
    out.write_text(json.dumps(dict(hits=hits,checked_mm=checked.tolist()),indent=1)+"\n")
    print("Pan-drop overlaps",len(hits),flush=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--validate",action="store_true")
    study.ENV["TINFOX_ASM_TAG"]="mechanical_release"
    (validate if parser.parse_args().validate else build)()
