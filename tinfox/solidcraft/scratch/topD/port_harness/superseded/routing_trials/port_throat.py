"""Clearance forced by an installed connector and the first straight tangent."""
from verify import *
from port_routes import *
def measure():
 k,pp,w=installation();roll=-62;leg="FR"
 q={l:k.sc_values(l,(roll,pp["Tuck"][l+"_hip"],pp["Tuck"][l+"_knee"])) for l in LEGS};tf=k.deltas(q)
 o,v,f=w["ThighInner (2)"];t=tf[o];frame=placed_frame("FR","Knee")
 v=v@t[:3,:3].T+t[:3,3];ob=shape(v,f);p,m=frontrear(leg+"Roll")
 stock=shape(v,f);rows={}
 for lane,off in zip(("positive","return","CAN"),[*p.powers,-4.85]):
  a=p.mouth+11.8*p.outward+off*p.tangent-2.1*np.array([1.,0.,0.])
  r=5*(CAN_OD if lane=="CAN" else POWER_OD)
  for dist in (0.,1.,2.,4.,6.):
   world=a-dist*np.array([1.,0.,0.]);probe=fcl.CollisionObject(fcl.Sphere(.001),fcl.Transform(world))
   rr=fcl.DistanceResult();g=fcl.distance(probe,stock,fcl.DistanceRequest(enable_nearest_points=True),rr)
   inside=K.contains(v,f,world);g=-g if inside else g
   delta=r-math.sqrt(r*r-dist*dist)
   local=((rr.nearest_points[1]-t[:3,3])@t[:3,:3]-frame[:3,3])@frame[:3,:3]
   shell=(g+delta-r/10-.045)
   rows.setdefault(lane,[]).append([dist,float(g),delta,shell,local.tolist()])
 print(rows);(DIR/"terminal_throat.json").write_text(json.dumps(rows,indent=1))
if __name__=="__main__":measure()
