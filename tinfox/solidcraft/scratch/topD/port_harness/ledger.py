"""Pack withdrawal, plug-to-plug lengths and tangent changes at flexible guides."""
import hashlib
from verify import *
from port_routes import *
from overhang import CASE_REAR, CASE_FRONT
from study import PACK_BASE,PACK_TOP,PACK_Y

def endpoints(secs):
    def end(s,i):
        if not hasattr(s,"sample"):
            return s[i],unit(s[1]-s[0])
        if hasattr(s,"tangent"):
            return s.sample(1)[i],s.tangent(bool(i))
        if isinstance(s,Arc):
            p=s.end if i else s.start
            n=np.cross(s.start-s.center,s.halfway-s.center)
            return p,unit(np.cross(n,p-s.center))
        pp=s.sample(max(100,math.ceil(getattr(s,"length",200)*3)))
        return pp[i],unit(pp[1]-pp[0] if not i else pp[-1]-pp[-2])
    return end(secs[0],0),end(secs[-1],-1)

def evaluate():
    k,_,w=installation(); tt,lengths,issues=harness(k);tails={s.name:s for s in tt}
    q={l:(0.,30.,-60.) for l in LEGS};bows={s.name:s for s in crossing_factory(k,q,k.deltas(q))}
    can={}
    for leg in LEGS:
        can[leg]=[tails["LogicToRoll"+leg].length,
                  sum(s.length for s in [tails["Port"+leg+"RollCAN"],bows[leg+"RollCAN"],tails["Port"+leg+"HipCAN"]]),
                  sum(s.length for s in [tails["HipCANtoPitch"+leg],bows[leg+"PitchCAN"],tails["Port"+leg+"KneeCAN"]])]
    data={t.name:endpoints(t.sections) for t in tt}
    data.update({n:endpoints(b.arcs) for n,b in bows.items()})
    joins=[]
    for n,bow in bows.items():
        for end_idx,(p,d) in enumerate(data[n]):
            for tail in tt:
                if tail.leg!=bow.leg:continue
                for z,(a,h) in enumerate(data[tail.name]):
                    if np.linalg.norm(a-p)>.01:continue
                    angle=math.degrees(math.acos(np.clip((1 if z!=end_idx else -1)*(d@h),-1,1)))
                    joins.append([round(angle,3),n,tail.name,end_idx,z])
    walls={n:(v,shape(v,f)) for n,(o,v,f) in w.items() if not n.startswith(("Pack","RubberBase","Release1","Release-1","RailCatch"))}
    from bundles import pack_bows,pack_tails
    for s in list(pack_tails(tt))+list(pack_bows(list(bows.values()))):
        path=s.sections if hasattr(s,"sections") else s.arcs
        v,f=tube(path,s.diameter);walls[s.name]=(v,shape(v,f))
    pull={}
    for side in (-1,1):
        y=side*PACK_Y
        for lab,lo,hi in (("case",[CASE_REAR-135,y-43.2,PACK_BASE],[CASE_FRONT,y+43.2,PACK_TOP]),
            ("inner",[CASE_REAR-127,y-65.2,PACK_BASE+4],[CASE_REAR+28,y-43.2,PACK_BASE+14]),
            ("outer",[CASE_REAR-127,y+43.2,PACK_BASE+4],[CASE_REAR+28,y+65.2,PACK_BASE+14])):
            lo,hi=np.array(lo),np.array(hi);obj=fcl.CollisionObject(fcl.Box(*(hi-lo)),fcl.Transform((lo+hi)/2))
            values=[]
            for n,(v,ob) in walls.items():
                if lab=="case" and n.startswith("TwinPackReceiver") and v[:,2].max()<=PACK_BASE+.01:continue
                if np.linalg.norm(np.maximum(0,np.maximum(lo-v.max(0),v.min(0)-hi)))>20.:continue
                values.append((round(max(0.,fcl.distance(obj,ob,fcl.DistanceRequest(),fcl.DistanceResult())-.09),3),n))
            pull[str(side)+lab]=sorted(values)[:4]
    result=dict(can_exposed_mm=can,can_topology="Logic GH3 to hip roll to hip pitch to knee. D74 termination: 240 ohms across CAN pins inside the knee power plug.",
        power_termination_to_termination_mm=lengths,
        minimum_static_radius_mm={s.name:s.radius for s in tt if math.isfinite(s.radius)},
        guide_tangent_mismatch_deg=sorted(joins,reverse=True),
        pack_135_mm=pull,issues=issues)
    (DIR/"ledger.json").write_text(json.dumps(result,indent=1))
    print(pull,sorted(joins,reverse=True)[:3],can)
if __name__=="__main__":evaluate()
