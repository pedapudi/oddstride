"""Check the retained front hip puller approaches against the motion model."""
import json
import numpy as np

from access import boxes
from motion_check import PAN, signed_gap
from segment_check import installed_segments, poses
from segment_model import flex_segments, plug_depth, pull_eye, static_segments
from port_layout import DIR, MATE_DEPTH, MATE_THICKNESS, MATE_WIDTH, STROKE, bounds, layout
from port_routes import frontrear
from verify import EYE, Item, frame_id, tube
from installed import BOX_F, aft


def check(revision=True, release=False, world_transform=None, output=None):
    kin,refs,world=installed_segments()
    load=aft.sources()[0]["read_stl"]
    world["ExtendedPan"]=(0,*load(DIR/"MotionPortPanClear.stl"))
    if revision=="anchors":
        world["ExtendedPan (2) (2)"]=(0,*load(DIR/"AnchorFLBottomGlandClear.stl"))
    if release:
        from mechanical_release import release_world
        world=release_world(kin,world)
    if world_transform is not None:
        world=world_transform(kin,world)
    pose,q=next(poses(kin,refs,False))
    assert pose=="Stand0"
    delta=kin.deltas(q)
    bodies=[Item(name,*shape) for name,shape in world.items() if not name.startswith(("Fixed","Mate"))]
    attached={}
    for seg in static_segments(kin,revision):
        bodies.append(Item(seg.name,frame_id(kin,seg.leg,seg.frame),
                           *tube(seg.sections,seg.envelope_diameter,guard=False)))
        attached[seg.name]=seg.attached
    for seg in flex_segments(kin,q,delta,revision):
        bodies.append(Item(seg.name,0,*tube(seg.sections,seg.envelope_diameter)))
    for body in bodies:
        body.loc(delta.get(body.o,EYE))
    results={}
    for leg in ("FL","FR"):
        label=leg+"Hip"
        port,lower=frontrear(label)
        depth=plug_depth(leg,"Hip",True,True)
        occ=frame_id(kin,leg,"carrier")
        approaches={}
        probes=list(boxes(label,port))
        if leg=="FR":
            start,stop,width,thickness=pull_eye()
            probes += [
                ("2 mm hook through pull eye",start,stop+STROKE+1.,0.,0.,width,thickness),
                ("2 mm hook through pull eye",stop-2.,depth+STROKE+71.,0.,0.,2.2,2.2),
                ("2 mm hook through pull eye",depth+69.,depth+STROKE+92.,0.,0.,24.,24.),
            ]
        for approach,t0,t1,dt,da,width,height in probes:
            if approach=="withdrawal":
                t1=depth+STROKE
            elif approach!="2 mm hook through pull eye":
                t0+=depth-MATE_DEPTH
                t1+=depth-MATE_DEPTH
            vertices=bounds(port,t0,t1,width,height)+dt*port.tangent+da*port.axial
            item=Item(lower,occ,vertices,BOX_F)
            item.loc(delta[occ])
            for body in bodies:
                if lower in attached.get(body.n,()) or (approach=="withdrawal" and body.n=="VendorMotor"+label):
                    continue
                distance=np.maximum(0.,np.maximum(item.a-body.b,body.a-item.b))
                if distance@distance>=36.:
                    continue
                gap=signed_gap(item,body)
                keys=[("pan installed",approach)]
                if body.n not in PAN:
                    keys.append(("pan off",approach))
                for key in keys:
                    best=approaches.get(key,[float("inf"),None])
                    if gap<best[0]:
                        approaches[key]=[gap,body.n]
        results[lower]={}
        for state in ("pan installed","pan off"):
            options={a:r for (label,a),r in approaches.items() if label==state}
            stroke=options.pop("withdrawal")
            tool,gap=max(options.items(),key=lambda row:row[1][0])
            results[lower][state]=dict(stroke=stroke,tool=tool,tool_gap=gap)
    name="release_service.json" if release else "anchor_service.json" if revision=="anchors" else "motion_service.json"
    (output if output is not None else DIR/name).write_text(json.dumps(results,indent=1)+"\n")
    print(json.dumps(results,indent=1))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--anchors",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    check("anchors" if args.anchors or args.release else True,args.release)
