from verify import *
kin,pp,w=installation();tt,_,_=harness(kin)
for roll,leg,cable,solid in ((-62,"FR","PortFRRollPositive","ThighInner (2)"),(-62,"FR","PortFRRollReturn","ThighInner (2)")):
 q={l:kin.sc_values(l,(roll,pp["Tuck"][l+"_hip"],pp["Tuck"][l+"_knee"])) for l in LEGS};tf=kin.deltas(q)
 c=next(c for c in tt if c.name==cable);o,v,f=w[solid];t=tf[o];sv=v@t[:3,:3].T+t[:3,3];ob=shape(sv,f)
 for i,s in enumerate(c.sections):
  pv,pf=tube([s],c.diameter);sobj=shape(pv,pf);rr=fcl.DistanceResult();g=fcl.distance(sobj,ob,fcl.DistanceRequest(enable_nearest_points=True),rr)
  if g>10:continue
  p=rr.nearest_points[0]
  if g<=0:
   h=fcl.CollisionResult();fcl.collide(sobj,ob,fcl.CollisionRequest(num_max_contacts=1,enable_contact=True),h)
   if h.contacts:p=h.contacts[0].pos
  print(cable,i,p.round(2),pv.min(0).round(1),pv.max(0).round(1),g)
