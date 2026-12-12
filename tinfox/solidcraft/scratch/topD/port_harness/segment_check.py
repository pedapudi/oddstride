"""Measure hardware and inter-segment clearance at the clamped travel poses."""
import argparse
from collections import defaultdict
import json
import math
import numpy as np
import fcl

from verify import CHORD, EYE, Item, K, POSES, frame_id, installation, tube
from port_layout import DIR, LEGS, MATE_THICKNESS, MATE_WIDTH, bounds, layout
from segment_model import endpoints, flex_segments, packing, plug_depth

WINDOWS={
    "ExtendedPan":"PortPan","CrownWithTail":"PortCrown","PrintBay":"PortBay",
    "ExtendedPan (2) (2)":"FLBottomGland","ExtendedPan (4)":"FRBottomGland",
    "ExtendedPan (5)":"RLTopGland","ExtendedPan (7)":"RRTopGland",
}

def installed_segments():
    from installed import BOX_F, aft
    from port_routes import frontrear
    kin,references,original=installation()
    world=dict(original)
    load=aft.sources()[0]["read_stl"]
    for name,stem in WINDOWS.items():
        file=DIR/("Segment"+stem+"Clear.stl")
        if file.is_file():
            world[name]=(0,*load(file))
    for name,(_,_,_,ports) in layout().items():
        _,lower_name=frontrear(name)
        for i,p in enumerate(ports,1):
            key=f"Mate{name}{i}"
            depth=max(12.7,plug_depth(name[:2],name[2:],key==lower_name))
            world[key]=(world[key][0],bounds(p,0.,depth,MATE_WIDTH,MATE_THICKNESS),BOX_F)
    return kin,references,world

def build_access_windows(only=None):
    from reliefs import cut_windows
    from segment_model import static_segments
    kin,_,_=installation()
    runs=[(s.name,s.leg,s.diameter,station_samples(s.sections))
          for s in static_segments(kin) if s.frame=="rollfixed"]
    cut_windows(only=only,custom_spec=runs,stem_prefix="Segment")

def poses(kin,references,full,sweep_slice=None, nominal=True):
    if full:
        samples=json.loads(POSES.read_text())["poses"]
        assert len(samples)==698
        for i,row in enumerate(samples):
            if sweep_slice is not None and not sweep_slice[0]<=i<sweep_slice[1]:
                continue
            yield i,{leg:kin.clamp(leg,kin.sc_values(leg,value))[0]
                     for leg,value in row["joints_deg"].items()}
    if not nominal:
        return
    for title,roll in (("Stand",0),("Tuck",-62),("Tuck",62)):
        yield title+str(roll),{
            leg:kin.sc_values(leg,(roll,references[title][leg+"_hip"],references[title][leg+"_knee"]))
            for leg in LEGS}

def clearance(cable,body,contained=False):
    gap=fcl.distance(cable.obj,body.obj,fcl.DistanceRequest(),fcl.DistanceResult())
    if gap>0 and contained and np.all(cable.a>=body.a) and np.all(cable.b<=body.b):
        point=(cable.t[:3,:3]@cable.v[0]+cable.t[:3,3]-body.t[:3,3])@body.t[:3,:3]
        if K.contains(body.v,body.f,point):
            gap=-1.
    return gap

def station_samples(path):
    result=[]
    for section in path:
        if isinstance(section,(list,tuple,np.ndarray)):
            length=float(np.linalg.norm(np.asarray(section[1])-section[0]))
            pts=np.linspace(*section,max(2,math.ceil(length/1.2)+1))
        else:
            length=section.length if hasattr(section,"length") else section.radius*section.angle
            pts=section.sample(max(2,math.ceil(length/1.2)))
        result.extend(pts if not result else pts[1:])
    return np.asarray(result)

COLLAR_MM={
    "Comb1":12., "Comb2":14., "RollFixed":8.,
    "RollMoving":14., "PitchFixed":13., "PitchMoving":10.,
    "RollFanout":16., "HipFanout":16.,
}

def outside_collar(seg,obj,anchor,variants,guard=True):
    key=(seg.name,anchor,guard)
    if key in variants:return variants[key]
    path=station_samples(seg.sections)
    if seg.end==anchor:path=path[::-1]
    center=path[0]
    # End rings remain inside an open fanout collar. Start the external
    # test where the jacket can extend beyond that collar.
    reach=COLLAR_MM[anchor]-seg.envelope_diameter/2
    distance=np.linalg.norm(path-center,axis=1)
    hits=np.flatnonzero(distance>=reach)
    if not len(hits):
        variants[key]=None
        return None
    i=hits[0]
    a,b=path[i-1:i+1]
    scale=(reach-distance[i-1])/(distance[i]-distance[i-1])
    clipped=np.vstack((a+scale*(b-a),path[i:]))
    other=Item(seg.name,obj.o,*tube(list(zip(clipped,clipped[1:])),seg.envelope_diameter,guard=guard))
    other.loc(obj.t)
    variants[key]=other
    return other

def shared_anchor_gap(first,first_obj,second,second_obj,gap,variants):
    shared={first.start,first.end}&{second.start,second.end}&COLLAR_MM.keys()
    if not shared:return gap
    anchor=next(iter(shared))
    a=outside_collar(first,first_obj,anchor,variants)
    b=outside_collar(second,second_obj,anchor,variants)
    if a is None or b is None:return gap
    return clearance(a,b)

class Measurements:
    def __init__(self):
        self.worst={}
        self.failures=defaultdict(dict)
        self.counts=defaultdict(lambda:[0,0])
    def add(self,pose,cable,part,distance,margin):
        title="sweep" if isinstance(pose,int) else pose
        gap=max(0.,distance-margin)
        if gap<self.worst.get(title,[math.inf])[0]:
            self.worst[title]=[gap,cable,part,pose]
        if gap<2.:
            self.counts[title][0]+=int(distance<=0)
            self.counts[title][1]+=1
            pair=f"{cable} / {part}"
            if gap<self.failures[title].get(pair,[math.inf])[0]:
                self.failures[title][pair]=[gap,pose,distance<=0]

def check(label, full=False, flex_only=False, sweep_slice=None, nominal=True):
    kin,references,world=installed_segments()
    parts=[Item(n,*mesh) for n,mesh in world.items()
           if not n.startswith(("Fixed","PdnLinkFixed"))]
    static=[]; length={}; closure=[0.,None,None]
    if not flex_only:
        from segment_model import static_segments, power_lengths
        for seg in static_segments(kin):
            occ=frame_id(kin,seg.leg,seg.frame)
            static.append((seg,Item(seg.name,occ,*tube(seg.sections,seg.diameter))))
        length=power_lengths(kin)
    # The internal computer supply remains a physical cable obstacle.
    fixed_link=Item("PdnLinkFixed",*world["PdnLinkFixed"])
    hardware=Measurements(); bundles=Measurements(); cache={}; ledger={}
    num=0
    for pose,q in poses(kin,references,full,sweep_slice,nominal):
        num+=1
        transforms=kin.deltas(q)
        for body in parts:
            if body.o:body.loc(transforms[body.o])
        lower=np.array([o.a for o in parts]); upper=np.array([o.b for o in parts])
        wires=[]; variants={}
        for seg,obj in static:
            if obj.o:obj.loc(transforms[obj.o])
            wires.append((seg,obj))
        for seg in flex_segments(kin,q,transforms):
            wires.append((seg,Item(seg.name,-1,*tube(seg.sections,seg.diameter))))
        anchor_locations={}
        for seg,obj in wires:
            lo,hi=endpoints(seg.sections)
            for anchor,point in ((seg.start,lo),(seg.end,hi)):
                world_point=point@obj.t[:3,:3].T+obj.t[:3,3]
                key=(seg.leg,anchor)
                prior=anchor_locations.setdefault(key,world_point)
                gap=float(np.linalg.norm(world_point-prior))
                if gap>closure[0]:closure=[gap,seg.leg+" "+anchor,pose]
            data=ledger.setdefault(seg.name,dict(start_anchor=seg.start,end_anchor=seg.end,
                conductors=seg.conductors,diameter_mm=seg.diameter,packing=packing(seg.conductors),
                required_radius_mm=seg.required_radius,length_mm=seg.length,
                min_radius_mm=None))
            if pose=="Stand0":
                data.update(start_standing=anchor_locations[seg.leg,seg.start].tolist(),
                            end_standing=anchor_locations[seg.leg,seg.end].tolist())
            if math.isfinite(seg.radius):
                data["min_radius_mm"]=min(data["min_radius_mm"] or math.inf,seg.radius)
        for seg,obj in wires+[(None,fixed_link)]:
            attached=seg.attached if seg else ("LinkMateCore","LinkMatePower")
            delta=np.maximum(0.,np.maximum(obj.a-upper,lower-obj.b))
            for j in np.flatnonzero(np.sum(delta**2,axis=1)<36.):
                body=parts[j]
                if body.n in attached:continue
                key=(obj.n,body.n)
                if key not in cache:
                    dist=clearance(obj,body,contained=True)
                    if obj.o==body.o and obj.o>=0:cache[key]=dist
                else:dist=cache[key]
                hardware.add(pose,obj.n,body.n,dist,CHORD if seg else 2*CHORD)
        others=wires+[(None,fixed_link)]
        if not flex_only:
            lower=np.array([o.a for _,o in others]); upper=np.array([o.b for _,o in others])
            for i,(seg,obj) in enumerate(wires):
                delta=np.maximum(0.,np.maximum(obj.a-upper[i+1:],lower[i+1:]-obj.b))
                for j in np.flatnonzero(np.sum(delta**2,axis=1)<36.)+i+1:
                    second,body=others[j]
                    if (second and seg.start==second.start and seg.leg==second.leg
                            and seg.attached==second.attached and seg.attached
                            and seg.attached[0].startswith("Mate")):
                        # Individual pin exits share the one molded plug
                        # fanout. Their jackets are checked as a group
                        # against every other route and the hardware.
                        continue
                    key=(obj.n,body.n)
                    if key not in cache:
                        d=clearance(obj,body)
                        if d<2.1 and second and seg.leg==second.leg:
                            d=shared_anchor_gap(seg,obj,second,body,d,variants)
                        if obj.o==body.o and obj.o>=0:cache[key]=d
                    else:d=cache[key]
                    bundles.add(pose,obj.n,body.n,d,2*CHORD)
        if isinstance(pose,int) and pose%150==149:print(pose+1,flush=True)
    result=dict(poses=num,hardware=vars(hardware),between_runs=vars(bundles),
                segments=ledger,power_lengths_mm=length,solid_count=len(parts),
                collar_radii_mm=COLLAR_MM,maximum_anchor_mismatch=closure,
                sweep_range=sweep_slice,nominal=nominal)
    (DIR/f"{label}.json").write_text(json.dumps(result,indent=1)+"\n")
    for name,measurement in (("hardware",hardware),("distinct runs",bundles)):
        print(name,measurement.worst,dict(measurement.counts),flush=True)
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("--full",action="store_true")
    parser.add_argument("--flex-only",action="store_true")
    parser.add_argument("--sweep-slice",nargs=2,type=int,metavar=("FIRST","STOP"))
    parser.add_argument("--no-nominal",action="store_true")
    args=parser.parse_args()
    check(args.label,args.full,args.flex_only,args.sweep_slice,not args.no_nominal)
