from verify import *
def at(leg,pose):
    kin,pp,world=installation()
    tails,_,_=harness(kin)
    q={l:kin.sc_values(l,(pose,pp["Tuck"][l+"_hip"],pp["Tuck"][l+"_knee"])) for l in kin.legs}
    tf=kin.deltas(q); xs=list(crossing_factory(kin,q,tf)); fixed=list(zip(tails,[s.sections for s in tails])); flex=list(zip(xs,[s.arcs for s in xs]))
    for tail,sect in fixed+flex:
        if leg!=tail.leg or not any(s in tail.name for s in ("LogicToRoll","PitchKneePositive","Port"+leg+"KneeCAN","UnderCup"+leg+"Return")):continue
        o=frame_id(kin,leg,tail.frame) if hasattr(tail,"frame") else 0
        v,f=tube(sect,tail.diameter); t=tf[o] if o else EYE; v=v@t[:3,:3].T+t[:3,3]; co=shape(v,f)
        for n,(o,sv,sf) in world.items():
            if not n.startswith(("ThighInner","Fork","Carrier","Shin","Mate"+leg+"Hip")):continue
            t=tf[o] if o else EYE; w=sv@t[:3,:3].T+t[:3,3]; ob=shape(w,sf)
            if np.linalg.norm(np.maximum(0,np.maximum(w.min(0)-v.max(0),v.min(0)-w.max(0))))>3:continue
            rr=fcl.DistanceResult();g=fcl.distance(co,ob,fcl.DistanceRequest(enable_nearest_points=True),rr)
            if g>3:continue
            p=rr.nearest_points[0]
            if g<=0:
                h=fcl.CollisionResult();fcl.collide(co,ob,fcl.CollisionRequest(num_max_contacts=1,enable_contact=True),h)
                if h.contacts:p=h.contacts[0].pos
            local=(p-t[:3,3])@t[:3,:3]
            print(leg,pose,tail.name,n,round(g,2),'world',p.round(1),'stock stand',local.round(1),flush=True)
if __name__=='__main__':at("FL",62);at("FL",-62)
