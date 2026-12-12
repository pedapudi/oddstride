"""Plug withdrawal and puller approach with all four legs in their standing pose."""
from verify import *
from port_routes import harness,crossing_factory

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
        # A side-entry fork grips the broad insulating faces. Its bridge
        # and shank stay clear of the outgoing solder cups.
        tag="side -tangent" if sign<0 else "side +tangent"
        for side in (-1.,1.):
            yield tag,grip,MATE_DEPTH-3.+STROKE,sign*4.,side*(MATE_THICKNESS+JAW)/2,12.,JAW
        yield tag,grip,MATE_DEPTH-3.+STROKE,sign*9.,0.,2.,MATE_THICKNESS+2*JAW
        yield tag,grip-1.,MATE_DEPTH-2.+STROKE,sign*40.,0.,62.,4.
        yield tag,grip-9.,MATE_DEPTH+6.+STROKE,sign*81.,0.,24.,24.
def check_access():
    kin,_,installed=installation();world=dict(installed);tails,_,_=harness(kin)
    q={l:(0,30,-60) for l in LEGS};drop={}
    for cable in crossing_factory(kin,q,kin.deltas(q)):
        world[cable.name]=(0,*tube(cable.arcs,cable.diameter))
    for t in tails:
        world[t.name]=(0,*tube(t.sections,t.diameter));drop[t.name]=t.joined_mate
    walls={n:(v.min(0),v.max(0),shape(v,f)) for n,(o,v,f) in world.items()}
    result={}
    for label,(_,_,_,pp) in layout().items():
        for i,p in enumerate(pp):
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
    (DIR/"access_current.json").write_text(json.dumps(result,indent=1))
    for n,v in result.items():print(n,v[:2])
if __name__=='__main__':check_access()
