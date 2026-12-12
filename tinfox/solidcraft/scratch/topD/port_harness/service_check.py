"""Check the parked CAN lead and selected three plug strokes with the legs installed."""
import json
from access import measure_access
from bundles import pack_bows, pack_tails
from port_routes import crossing_factory, harness, hip_wrap, park_front_can, service_guard_sections, SERVICE_GUARD_WALL
from verify import installation, tube, shape, CHORD, DIR, EYE, fcl, np, frame_id

def distances(probe,world,omit):
    lo,hi,v,f=probe
    obj=shape(v,f)
    result=[]
    for name,(_,sv,sf) in world.items():
        if name in omit:
            continue
        gap=np.linalg.norm(np.maximum(0.,np.maximum(lo-sv.max(0),sv.min(0)-hi)))
        if gap>8.:
            continue
        d=fcl.distance(obj,shape(sv,sf),fcl.DistanceRequest(),fcl.DistanceResult())
        result.append([round(max(0.,d-CHORD*2),3),name])
    return sorted(result)

def best(rows):
    stroke=min((gap,name) for gap,tool,name in rows if tool=="withdrawal")
    tools={tool for _,tool,_ in rows}-{ "withdrawal" }
    values={tool:min((gap,name) for gap,t,name in rows if t==tool) for tool in tools}
    tool=max(values,key=lambda name:(values[name][0],name.startswith("inboard-offset"),name))
    return dict(stroke_mm=stroke[0],stroke_body=stroke[1],tool=tool,tool_mm=values[tool][0],
                tool_body=values[tool][1])

def inspect(hip_angle):
    kin,_,world=installation()
    q={leg:(0.,30.,-60.) for leg in kin.legs}
    tails,_,_=harness(kin)
    fields=measure_access(kin,q,world,tails,{"FLRoll"})
    report={"front_left_roll":best(fields["FLRoll1"])}
    pan={"ExtendedPan","ExtendedPan (2) (2)","ExtendedPan (4)","ExtendedPan (6)","ExtendedPan (8)"}
    for leg in ("FL","FR"):
        service_pose=dict(q);service_pose[leg]=(0.,hip_angle,-60.)
        deltas=kin.deltas(service_pose)
        bows=list(crossing_factory(kin,service_pose,deltas))
        flex=next(s for s in bows if s.name==leg+"PitchCAN")
        parked=park_front_can(leg,flex)
        v,f=tube(parked.sections,parked.diameter)
        probe=(v.min(0),v.max(0),v,f)
        def placed(occ,v,f):
            mat=deltas[occ] if occ else EYE
            return (0,v@mat[:3,:3].T+mat[:3,3],f)
        fixed={n:placed(*item) for n,item in world.items() if n not in pan and not n.startswith(("Fixed","PdnLinkFixed"))}
        rigid=distances(probe,fixed,{parked.joined_mate})
        other_cables={n:item for n,item in world.items() if n.startswith(("Fixed","PdnLinkFixed"))}
        for s in pack_tails(tails):
            if s.name in ("HipCANtoPitch"+leg,"Port"+leg+"KneeCAN"):continue
            other_cables[s.name]=placed(frame_id(kin,s.leg,s.frame),*tube(s.sections,s.diameter))
        for s in pack_bows(bows):
            if s.name==flex.name:continue
            other_cables[s.name]=(0,*tube(s.arcs,s.diameter))
        cables=distances(probe,other_cables,set())
        guards=[]
        for section in service_guard_sections(parked):
            gv,gf=tube(section,parked.diameter+2*SERVICE_GUARD_WALL)
            shape_spec=(gv.min(0),gv.max(0),gv,gf)
            guards.append(dict(
                min_to_rigid_mm=distances(shape_spec,fixed,{parked.joined_mate})[:1],
                min_to_other_lead_mm=distances(shape_spec,other_cables,set())[:1]))
        data=measure_access(kin,service_pose,world,tails,{leg+"Hip"},pan_off=True,park=leg)
        report[leg]=best(data[leg+"Hip1"]) | dict(
            parked_solid_min=rigid[:3],parked_cable_min=cables[:3],
            free_length_before_mm=flex.length+hip_wrap(leg)[0].length,free_length_parked_mm=parked.length,
            parked_bend_mm=parked.radius,hip_angle_deg=hip_angle,
            guard_wall_mm=SERVICE_GUARD_WALL,guard_clearance=guards)
    return report

def main():
    import sys
    hip_angle=float(sys.argv[1]) if len(sys.argv)>1 else 30.
    report=inspect(hip_angle)
    filename="selected_service.json" if hip_angle==30. else f"service_pitch_{hip_angle:g}.json"
    (DIR/filename).write_text(json.dumps(report,indent=1)+"\n")
    print(json.dumps(report,indent=1))

if __name__=="__main__":
    main()
