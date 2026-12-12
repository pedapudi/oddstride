"""Clearance of fixed and moving pairs in the standing, tuck and sweep poses."""
import argparse
from collections import defaultdict
import json
import math

import fcl
import numpy as np

from segment_check import COLLAR_MM, clearance, installed_segments, outside_collar, poses
from segment_model import flex_segments, plug_depth, power_lengths, pull_eye, static_segments
from verify import CHORD, EYE, Item, frame_id, tube
from port_layout import DIR, MATE_THICKNESS, MATE_WIDTH, STROKE, WITHDRAWAL_CLEARANCE, bounds, layout
from installed import BOX_F, aft
from port_routes import frontrear

LIMITS = {
    "fixed hardware": 0.,
    "moving hardware": 2.,
    "shared anchor exterior, co-moving": 0.,
    "other co-moving runs": 0.,
    "relative-motion runs": 2.,
    "sleeved hip / knee crossing": 0.,
    "sleeved rear CAN crossing": 0.,
    "standing mate": 0.,
    "standing withdrawal": WITHDRAWAL_CLEARANCE,
}


def motion(kin, seg, item):
    if seg is None or seg.frame not in ("roll", "pitch"):
        return (0 if item.o in kin.fixed else item.o,)
    joint = kin.J[seg.leg+"_"+("roll" if seg.frame=="roll" else "hip")]
    return tuple(0 if joint[end] in kin.fixed else joint[end] for end in ("a", "b"))


def shared_anchor(first, second):
    if second is None or first.leg!=second.leg:
        return None
    shared = {first.start,first.end}&{second.start,second.end}&COLLAR_MM.keys()
    return next(iter(shared), None)


def sleeved_crossing(first,second):
    if second is None or first.leg!=second.leg:
        if (second is not None and {first.leg,second.leg}=={"RL","RR"}
                and first.start==second.start=="UpperHip"
                and (first.sleeve_wall or second.sleeve_wall)):
            return "sleeved rear CAN crossing"
        return None
    for hip,knee in ((first,second),(second,first)):
        if not knee.sleeve_wall:
            continue
        hip_exit=hip.end=="HipFanout" or hip.start=="HipFanout"
        if hip_exit and knee.frame in ("pitch","thigh"):
            return "sleeved hip / knee crossing"
    return None


def nearby(a, lower, upper, radius=6.):
    delta=np.maximum(0.,np.maximum(a.a-upper,lower-a.b))
    return np.flatnonzero(np.sum(delta**2,axis=1)<radius**2)


def signed_gap(a,b):
    distance=clearance(a,b,contained=True)
    if distance!=0.:
        return distance
    # Triangle meshes return zero for crossing surfaces as well as
    # for exact tangency. Contact depth distinguishes the two.
    contact=fcl.CollisionResult()
    fcl.collide(a.obj,b.obj,fcl.CollisionRequest(num_max_contacts=48,enable_contact=True),contact)
    depth=max((hit.penetration_depth for hit in contact.contacts),default=0.)
    return -depth if depth>1.e-7 else 0.


class Results:
    def __init__(self):
        self.data=defaultdict(lambda:defaultdict(lambda:dict(worst=None,failures={},near_pairs=[])))
        self.pairs=defaultdict(set)

    def add(self, rule, label, a, b, distance, allowance=0.):
        case="sweep" if isinstance(label,int) else label
        name=f"{a} / {b}"
        gap=max(0.,distance-allowance)
        hit=distance<0.
        row=[gap,name,label,hit]
        record=self.data[rule][case]
        self.pairs[rule,case].add(name)
        order=lambda item:(item[0],not item[3],item[1])
        if record["worst"] is None or order(row)<order(record["worst"]):
            record["worst"]=row
        if hit or gap+1.e-9<LIMITS[rule]:
            previous=record["failures"].get(name)
            if previous is None or order(row)<order(previous):
                record["failures"][name]=row

    def output(self):
        for (rule,case), pairs in self.pairs.items():
            self.data[rule][case]["near_pairs"]=sorted(pairs)
        return self.data


def check(label, part=None, nominal=True, final=False, service_pan_off=False, pose_filter=None,
          world_transform=None):
    kin,refs,world=installed_segments()
    # The revised printed pan remains a private occurrence with the same datum.
    if final and (DIR/"MotionPortPanClear.stl").exists():
        load=aft.sources()[0]["read_stl"]
        world["ExtendedPan"]=(0,*load(DIR/"MotionPortPanClear.stl"))
    if final=="anchors" and (DIR/"AnchorFLBottomGlandClear.stl").exists():
        load=aft.sources()[0]["read_stl"]
        world["ExtendedPan (2) (2)"]=(0,*load(DIR/"AnchorFLBottomGlandClear.stl"))
    if world_transform is not None:
        world=world_transform(kin, world)
    parts=[Item(n,*row) for n,row in world.items() if not n.startswith(("Fixed","PdnLinkFixed","Mate"))]
    if final:
        port,_=frontrear("FRHip")
        o=frame_id(kin,"FR","carrier")
        parts.append(Item("FRHipPullEye",o,bounds(port,*pull_eye()),BOX_F))
    mate_items=[]
    for motor,(group,_,_,ports) in layout().items():
        _,lower=frontrear(motor)
        for i,port in enumerate(ports,1):
            name=f"Mate{motor}{i}"
            if motor.endswith("Knee") and name!=lower:
                continue
            depth=plug_depth(motor[:2],motor[2:],name==lower,final)
            o=frame_id(kin,motor[:2],group)
            mate_items.append(Item(name,o,bounds(port,0.,depth,MATE_WIDTH,MATE_THICKNESS),BOX_F))
    def wire(seg):
        o=frame_id(kin,seg.leg,seg.frame)
        return seg,Item(seg.name,o,*tube(seg.sections,seg.envelope_diameter,guard=False))
    static=[wire(seg) for seg in static_segments(kin,final)]
    fixed=Item("PdnLinkFixed",*world["PdnLinkFixed"])
    cache={}
    results=Results()
    reviewed=[]
    radii={}
    for pose,q in poses(kin,refs,part is not None,part,nominal):
        if pose_filter is not None and pose not in pose_filter:
            continue
        transform=kin.deltas(q)
        reviewed.append(pose)
        for item in (*parts,*mate_items,*(i for _,i in static)):
            if item.o:
                item.loc(transform[item.o])
        bows=[(s,Item(s.name,-1,*tube(s.sections,s.envelope_diameter))) for s in flex_segments(kin,q,transform,final)]
        wires=static+bows+[(None,fixed)]
        for seg,_ in static if len(reviewed)==1 else ():
            if math.isfinite(seg.radius):
                radii[seg.name]=[seg.radius,seg.required_radius]
        for seg,_ in bows:
            former=radii.get(seg.name,[math.inf,seg.required_radius])
            radii[seg.name]=[min(seg.radius,former[0]),seg.required_radius]
        lower=np.array([o.a for o in parts]);upper=np.array([o.b for o in parts])
        fingerprints=[motion(kin,s,w) for s,w in wires]
        for (seg,obj),fp in zip(wires,fingerprints):
            attached=seg.attached if seg else ("LinkMateCore","LinkMatePower")
            for j in nearby(obj,lower,upper):
                other=parts[j]
                if other.n in attached or (other.n=="FRHipPullEye" and "MateFRHip1" in attached):
                    continue
                same=fp==motion(kin,None,other)
                key=(obj.n,other.n)
                if key not in cache:
                    d=signed_gap(obj,other)
                    if same:
                        cache[key]=d
                else:
                    d=cache[key]
                rule="fixed hardware" if same else "moving hardware"
                results.add(rule,pose,*key,d,0. if same else CHORD*2)
        lower=np.array([o.a for _,o in wires]);upper=np.array([o.b for _,o in wires])
        clipped={}
        for i,(seg,obj) in enumerate(wires[:-1]):
            for j in nearby(obj,lower[i+1:],upper[i+1:])+i+1:
                second,other=wires[j]
                same=fingerprints[i]==fingerprints[j]
                anchor=shared_anchor(seg,second)
                key=(obj.n,other.n)
                rule=("shared anchor exterior, co-moving" if anchor else "other co-moving runs") if same else "relative-motion runs"
                if not same:
                    rule=sleeved_crossing(seg,second) or rule
                if key not in cache:
                    d=signed_gap(obj,other)
                    if anchor and d<2.1:
                        # The two paths coincide at the anchor. Compare
                        # their exterior jackets outside the reserved collar.
                        a=outside_collar(seg,obj,anchor,clipped,guard=not same)
                        b=outside_collar(second,other,anchor,clipped,guard=not same)
                        d=math.inf if a is None or b is None else signed_gap(a,b)
                    if same:
                        cache[key]=d
                else:
                    d=cache[key]
                if math.isfinite(d):
                    results.add(rule,pose,*key,d,0. if same else 2*CHORD)
        if pose=="Stand0":
            check_mates(kin,transform,wires,parts,mate_items,results,service_pan_off,final)
    result=dict(rules=results.output(),poses=reviewed,power_lengths_mm=power_lengths(kin,final),
                min_radius_mm=radii,pan_off_for_withdrawal=service_pan_off)
    (DIR/f"{label}.json").write_text(json.dumps(result,indent=1)+"\n")
    print(label,len(reviewed),{r:{c:len(v["failures"]) for c,v in cases.items()}
                              for r,cases in result["rules"].items()},flush=True)
    return result


PAN={"ExtendedPan","ExtendedPan (2) (2)","ExtendedPan (4)","ExtendedPan (6)","ExtendedPan (8)"}


def check_mates(kin,transform,wires,parts,mates,results,pan_off,motion_rev):
    for motor,(group,_,_,ports) in layout().items():
        _,lower=frontrear(motor)
        for i,port in enumerate(ports,1):
            name=f"Mate{motor}{i}"
            if motor.endswith("Knee") and name!=lower:
                continue
            occ=frame_id(kin,motor[:2],group)
            m=transform.get(occ,EYE)
            depth=plug_depth(motor[:2],motor[2:],name==lower,motion_rev)
            for rule,reach in (("standing mate",depth),("standing withdrawal",depth+STROKE)):
                probe=Item(name,occ,bounds(port,0.,reach,MATE_WIDTH,MATE_THICKNESS),BOX_F)
                probe.loc(m)
                obstacles=[(None,b) for b in parts+mates]+wires
                for seg,item in obstacles:
                    if item.n in (name,"VendorMotor"+motor) or (seg and name in seg.attached):
                        continue
                    if name=="MateFRHip1" and item.n=="FRHipPullEye":
                        continue
                    if rule=="standing withdrawal" and pan_off and item.n in PAN:
                        continue
                    if not nearby(probe,item.a[None,:],item.b[None,:]).size:
                        continue
                    results.add(rule,"Stand0",name,item.n,signed_gap(probe,item))
                if motion_rev and name=="MateFRHip1":
                    t0,t1,width,height=pull_eye()
                    if rule=="standing withdrawal":
                        t1+=STROKE
                    eye=Item(name,occ,bounds(port,t0,t1,width,height),BOX_F)
                    eye.loc(m)
                    for seg,item in obstacles:
                        if item.n in (name,"FRHipPullEye","VendorMotor"+motor) or (seg and name in seg.attached):
                            continue
                        if rule=="standing withdrawal" and pan_off and item.n in PAN:
                            continue
                        if nearby(eye,item.a[None,:],item.b[None,:]).size:
                            results.add(rule,"Stand0",name,item.n,signed_gap(eye,item))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("--slice",nargs=2,type=int)
    parser.add_argument("--no-nominal",action="store_true")
    parser.add_argument("--final",action="store_true")
    parser.add_argument("--anchors",action="store_true")
    parser.add_argument("--service-pan-off",action="store_true")
    args=parser.parse_args()
    check(args.label,args.slice,not args.no_nominal,"anchors" if args.anchors else args.final,args.service_pan_off)
