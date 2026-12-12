"""Independent upper board withdrawal and pack pull checks."""
import json
import math

import fcl
import numpy as np

from close_fixed import body
from harness_clearance import fixed_meshes
from overhang import CASE_REAR, CASE_FRONT
from overhang_bounds import read_parts
from study import HERE, PACK_BASE, PACK_TOP, PACK_Y, build, cmd
from working_leg_verify import export
from working_sweep import shape


def separation(a, b):
    return float(fcl.distance(a,b,fcl.DistanceRequest(),fcl.DistanceResult()))


def main():
    op=HERE/"CloseServiceOpen.sc"
    build("CloseServiceOpen",body(door=False))
    meshes = fixed_meshes(op, "CloseService")
    objects={n:(v,f,shape(v,f)) for n,(_,v,f) in meshes.items()}
    result = {}
    travel=150.
    for name in ("DFCore","DFLogic"):
        v,_,m=objects[name]
        swept=(v.min(0),v.max(0)+[0,travel,0])
        # The board's locating tray stays in the assembly. Its intended
        # sliding faces and disconnected mated plugs are omitted here.
        free={n:o for n,(w,_,o) in objects.items()
              if n!=name and not n.startswith(("ServiceRack","LinkMate","PdnLinkFixed"))
              and np.all(w.min(0)<=swept[1]+3.) and np.all(w.max(0)>=swept[0]-3.)}
        c=[]
        for n,o in free.items():
            def at(y):
                m.setTranslation(np.array([0.,y,0.]))
                return max(0.,separation(m,o))-.09
            a,b=at(0.),at(travel)
            floor=math.inf
            stack=[(0.,travel,a,b)]
            while stack:
                l,h,dl,dh=stack.pop()
                g=min(dl,dh,(dl+dh-(h-l))/2)
                if min(dl,dh)<0 or g>=.30 or h-l<.15:
                    floor=min(g,floor)
                    if min(dl,dh)<0:
                        break
                    continue
                y=(l+h)/2
                d=at(y)
                stack += [(l,y,dl,d),(y,h,d,dh)]
            c.append((n,floor))
        m.setTranslation(np.zeros(3))
        result[name]={"travel_mm":travel,"axis":"+Y","bounds":sorted(c,key=lambda a:a[1])}

    kin,_,_=read_parts()
    deltas=kin.deltas({l:(0,30,-60) for l in kin.legs})
    limbs=export(kin)
    pull_obstacles = {n:(v,o) for n,(v,_,o) in objects.items()
                      if not n.startswith(("Pack","RailCatch"))}
    for n,(o,v,f) in limbs.items():
        t=deltas[o]
        w=v@t[:3,:3].T+t[:3,3]
        pull_obstacles[n]=(w,shape(w,f))
    fixed_rear = []
    for side in (-1,1):
        c=side*PACK_Y
        for name,lo,hi in (
            ("case",[CASE_REAR-135,c-43.2,PACK_BASE],[CASE_FRONT,c+43.2,PACK_TOP]),
            ("inner buttons",[CASE_REAR-127,c-65.2,PACK_BASE+4],
                             [CASE_REAR+28,c-43.2,PACK_BASE+14]),
            ("outer buttons",[CASE_REAR-127,c+43.2,PACK_BASE+4],
                             [CASE_REAR+28,c+65.2,PACK_BASE+14])):
            lo,hi=np.array(lo),np.array(hi)
            m=fcl.CollisionObject(fcl.Box(*(hi-lo)), fcl.Transform((lo+hi)/2))
            candidates = [(separation(m,o),n) for n,(v,o) in pull_obstacles.items()
                          if np.all(v.min(0)<=hi+20) and np.all(v.max(0)>=lo-20)
                          and not (name=="case" and n.startswith("TwinPackReceiver")
                                   and v[:,2].max()<=PACK_BASE+.01)]
            if candidates:
                fixed_rear.append({"pack_sign":side,"envelope":name,
                                   "minimum_mm": min(candidates)[0],"body":min(candidates)[1]})
    result["pack_standing_135_mm"]=fixed_rear
    (HERE/"CloseServiceResult.json").write_text(json.dumps(result,indent=1)+"\n")
    print(result)


if __name__=="__main__":
    main()
