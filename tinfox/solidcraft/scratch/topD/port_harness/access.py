"""Plug withdrawal and puller approach with all four legs in their standing pose."""
from verify import *
from port_routes import harness,crossing_factory,park_front_can,service_guard_sections,SERVICE_GUARD_WALL
from bundles import pack_bows,pack_tails

def boxes(label,p):
    # The solder cups extend 3 mm aft of the housing. A fork grips the
    # insulated sidewalls just ahead of the rear shoulder.
    grip=MATE_DEPTH-3.-2.
    yield "withdrawal",0.,MATE_DEPTH+STROKE,0.,0.,MATE_WIDTH,MATE_THICKNESS
    # Open-ended yoke grips both narrow sides of the insulation. The bar
    # is beyond one axial face so attached conductors can leave the back.
    # The shank and the complete hand envelope are at this side of the
    # motor. Test both directions separately as alternative approaches.
    for sign in (-1.,1.):
        tag="in -axis" if sign<0 else "in +axis"
        for side in (-1.,1.):
            yield tag,grip,MATE_DEPTH-3.+STROKE,side*(MATE_WIDTH+JAW)/2,sign*2.4,JAW,8.8
        yield tag,grip,MATE_DEPTH-3.+STROKE,0.,sign*6.,TOOL_W,2.
        yield tag,grip-1.,MATE_DEPTH-2.+STROKE,0.,sign*37.,5.,62.
        yield tag,grip-9.,MATE_DEPTH+6.+STROKE,0.,sign*78.,24.,24.
        # A radial puller has a pair of flat blades, with the crossbar
        # offset to one side of the solder cups and the exiting wires.
        tag="radial -tangent" if sign<0 else "radial +tangent"
        for side in (-1.,1.):
            yield tag,grip,MATE_DEPTH+10.+STROKE,side*(MATE_WIDTH+JAW)/2,0.,JAW,3.
        yield tag,MATE_DEPTH+8.,MATE_DEPTH+11.+STROKE,0.,0.,TOOL_W,3.
        yield tag,MATE_DEPTH+8.,MATE_DEPTH+71.+STROKE,sign*MATE_WIDTH/2,0.,3.,4.
        yield tag,MATE_DEPTH+70.,MATE_DEPTH+92.+STROKE,sign*MATE_WIDTH/2,0.,24.,24.
        if label.endswith("Hip") and label.startswith("F") and p.outward[2]<0:
            # The hip puller approaches from below. Its handle turns
            # 18 mm toward the centre after clearing the cup, keeping
            # the hand inside the parked CAN loop.
            tag="inboard-offset radial " + ("-tangent" if sign<0 else "+tangent")
            for side in (-1.,1.):
                yield tag,grip,MATE_DEPTH+10.+STROKE,side*(MATE_WIDTH+JAW)/2,0.,JAW,3.
            yield tag,MATE_DEPTH+8.,MATE_DEPTH+11.+STROKE,0.,0.,TOOL_W,3.
            dt=sign*MATE_WIDTH/2
            yield tag,MATE_DEPTH+8.,MATE_DEPTH+48.+STROKE,dt,0.,3.,4.
            yield tag,MATE_DEPTH+46.,MATE_DEPTH+50.+STROKE,dt,9.,3.,22.
            yield tag,MATE_DEPTH+48.,MATE_DEPTH+71.+STROKE,dt,18.,3.,4.
            yield tag,MATE_DEPTH+70.,MATE_DEPTH+92.+STROKE,dt,18.,24.,24.
        # A side-entry fork grips the broad insulating faces. Its bridge
        # and shank stay clear of the outgoing solder cups.
        tag="side -tangent" if sign<0 else "side +tangent"
        for side in (-1.,1.):
            yield tag,grip,MATE_DEPTH-3.+STROKE,sign*4.,side*(MATE_THICKNESS+JAW)/2,12.,JAW
        yield tag,grip,MATE_DEPTH-3.+STROKE,sign*9.,0.,2.,MATE_THICKNESS+2*JAW
        yield tag,grip-1.,MATE_DEPTH-2.+STROKE,sign*40.,0.,62.,4.
        yield tag,grip-9.,MATE_DEPTH+6.+STROKE,sign*81.,0.,24.,24.
def measure_access(kin,q,installed,tails,motors=None,pan_off=False,park=None):
    t=kin.deltas(q);drop={}
    lower_pan={"ExtendedPan","ExtendedPan (2) (2)","ExtendedPan (4)","ExtendedPan (6)","ExtendedPan (8)"}
    world={}
    for name,(occ,v,f) in installed.items():
        if pan_off and name in lower_pan:continue
        m=t[occ] if occ else EYE
        world[name]=(0,v@m[:3,:3].T+m[:3,3],f)
    bows=list(crossing_factory(kin,q,t))
    if park:
        flex=next(c for c in bows if c.name==park+"PitchCAN")
        parked=park_front_can(park,flex)
        tails=[s for s in tails if s.name!="HipCANtoPitch"+park]+[parked]
        for i,guard in enumerate(service_guard_sections(parked)):
            world[f"ServiceGuard{park}{i}"]=(0,*tube(guard,parked.diameter+2*SERVICE_GUARD_WALL))
        bows.remove(flex)
    for cable in pack_bows(bows):
        world[cable.name]=(0,*tube(cable.arcs,cable.diameter))
    for cable in pack_tails(tails):
        occ=frame_id(kin,cable.leg,cable.frame);m=t[occ] if occ else EYE
        v,f=tube(cable.sections,cable.diameter)
        world[cable.name]=(0,v@m[:3,:3].T+m[:3,3],f);drop[cable.name]=cable.joined_mate
    walls={n:(v.min(0),v.max(0),shape(v,f)) for n,(o,v,f) in world.items()}
    result={}
    from dataclasses import replace
    for label,(group,_,_,pp) in layout().items():
        if motors and label not in motors:continue
        occ=frame_id(kin,label[:2],group);m=t[occ] if occ else EYE
        r=m[:3,:3]
        for i,port in enumerate(pp):
            p=replace(port,mouth=r@port.mouth+m[:3,3],outward=r@port.outward,tangent=r@port.tangent,axial=r@port.axial)
            key=label+str(i+1);rows=[]
            for name,l,h,dt,da,w,z in boxes(label,p):
                delta=dt*p.tangent+da*p.axial
                v=bounds(p,l,h,w,z)+delta;a,b=v.min(0),v.max(0)
                probe=fcl.CollisionObject(fcl.Box(h-l,w,z), fcl.Transform(np.column_stack(
                    (p.outward,p.tangent,p.axial)), v.mean(0)))
                for ob,(lo,hi,obj) in walls.items():
                    if ob=="Mate"+key or (name=="withdrawal" and ob=="VendorMotor"+label):continue
                    if drop.get(ob)=="Mate"+key:continue # attached leads follow the plug during removal
                    if np.linalg.norm(np.maximum(0,np.maximum(lo-b,a-hi)))>8:continue
                    g=fcl.distance(probe,obj,fcl.DistanceRequest(),fcl.DistanceResult())
                    rows.append((round(max(0.,g-.09),3),name,ob))
            result[key]=sorted(rows)
    return result

def check_access():
    kin,poses,world=installation();tails,_,_=harness(kin)
    q={l:(0,30,-60) for l in LEGS}
    result={"standing":measure_access(kin,q,world,tails)}
    targets={"FLRoll","FLHip","FRHip"}
    result["pan_off_standing"]=measure_access(kin,q,world,tails,targets,pan_off=True)
    for leg in ("FL","FR"):
        result[f"pan_off_{leg}_CAN_parked"]=measure_access(kin,q,world,tails,{leg+"Hip"},pan_off=True,park=leg)
    for pitch in (-40.,80.):
        q={l:(0,pitch,-60) if l.startswith("F") else (0,30,-60) for l in LEGS}
        result[f"pan_off_pitch_{pitch:g}"]=measure_access(kin,q,world,tails,targets,pan_off=True)
    (DIR/"bundle_access.json").write_text(json.dumps(result,indent=1))
    for label,rows in result.items():
        print(label)
        for n,v in rows.items():
            available={row[1] for row in v}
            distance={a:min((g,ob) for g,k,ob in v if k==a) for a in available}
            print(n,distance.pop("withdrawal"),max((d,a) for a,d in distance.items()))
if __name__=='__main__':check_access()
