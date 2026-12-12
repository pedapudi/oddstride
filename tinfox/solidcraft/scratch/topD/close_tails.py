"""Nominal routings to the two actuator mating faces and a length ledger."""
import json
import math

import numpy as np

from close_fixed import runs
from close_routes import routed_crossings
from overhang_bounds import read_parts
from study import HERE, ROOT, build, cmd, paint, read
from working_harness import LEGS, PALETTE, Run, linework

PORT_RADIUS = 38.
PORT_AXIAL_FROM_FACE = -39.2
BOOT = 12.
ROLE = {"Roll": ("rollfixed","RollMotor","roll_fixed"),
        "Hip": ("carrier","HipMotor","carrier_group"),
        "Knee": ("thigh","KneeMotor","thigh_group")}


def matrix(cmd):
    return np.vstack((np.array(cmd["params"]["matrix"]).reshape(3,4),[0,0,0,1]))


def faces():
    installed = {c["params"].get("name"):c for c in read(HERE/"PanStanding.json")}
    p={}
    for leg, (_,sy) in LEGS.items():
        for key,(group,motor,design) in ROLE.items():
            if group=="thigh" and sy<0:
                design+="_R"
            cad=read(ROOT/"assemblies"/(design+".json"))
            mate=next(c for c in cad if c["params"].get("name")==motor)
            t=matrix(installed[f"{leg}_{group}"]) @ matrix(mate)
            out=[]
            for angle in (45.,225.):
                f=math.radians(angle)
                u=np.array([math.cos(f),math.sin(f),0.])
                m=t[:3,:3] @ (PORT_RADIUS*u+[0,0,PORT_AXIAL_FROM_FACE]) + t[:3,3]
                out.append((m,t[:3,:3] @ u))
            p[leg+key]=out
    return p


def terminal(name,leg,entry,ports):
    # Select the nearest of the two equivalent power/CAN mating faces.
    # The stored vendor mesh is an envelope, so the radial plug axis
    # and 12 mm boot are keep-ins for the physical actuator check.
    m,u=min(ports,key=lambda q:np.linalg.norm(entry-(q[0]+BOOT*q[1])))
    if leg.startswith("F") and "Knee" in name:
        b=m+BOOT*u
        tang=-u
        dp=entry-b-np.dot(entry-b,tang)*tang
        ux=-dp/np.linalg.norm(dp)
        radius=11.7
        center=b-radius*ux
        delta=entry-center
        cd=np.linalg.norm(delta)
        if cd>=radius:
            tilt=math.atan2(delta@tang,delta@ux)+math.acos(radius/cd)
            if tilt>0:
                tilt-=math.tau

            def point(a):
                return center+radius*(ux*math.cos(a)+tang*math.sin(a))

            a,h=point(tilt),point(tilt/2)
            path="Path"+name
            commands=[cmd("sketch.create3d",name=path),
                      cmd("sketch.line3d",points=[entry.tolist(),a.tolist()]),
                      cmd("sketch.arc3d",start=a.tolist(),through=h.tolist(),end=b.tolist()),
                      cmd("sketch.finish"),
                      cmd("solid.pipe",path_sketch=path,path=["w1","w2"],
                          diameter=2.34,body_name=name)]
            commands+=paint(name,PALETTE[leg],"PLA")
            length=float(np.linalg.norm(a-entry))-radius*tilt
            return Run(name,leg,2.34,length,radius,commands,
                       [v.tolist() for v in (entry,a,h,b)]),m
    return linework(name,leg,[entry,m+(BOOT+15.)*u,m+BOOT*u],2.34,11.7), m


def pos_runs():
    k,_,_=read_parts()
    q={l:(0,30,-60) for l in k.legs}
    arcs={c.name:c for c in routed_crossings(k,q,k.deltas(q))}
    legs,_,_,_=runs()
    stubs={r.name:r for r in legs}
    connectors=faces()
    routes=[];ledger={}
    for leg in LEGS:
        for key in ("Roll", "Hip", "Knee"):
            fixed=stubs["Fixed"+leg+key]
            prefix=leg+key
            data={}
            for wire in ("Positive","Return"):
                if key=="Roll" and wire=="Return":
                    continue
                start=np.array(fixed.points[-1])
                pieces=[]; curved=[]; floor=fixed.length
                if key!="Roll":
                    ring=arcs[leg+"Roll"+key+wire]
                    margin=ring.arcs[0].start-start
                    pieces.append(linework("Tail"+prefix+wire+"Race",leg,
                                           [start,ring.arcs[0].start],2.34,11.7))
                    curved.append(ring)
                    floor += float(np.linalg.norm(margin))+ring.length
                    start=ring.arcs[-1].end
                if key=="Knee":
                    pitch=arcs[leg+"PitchKnee"+wire]
                    pieces.append(linework("Tail"+prefix+wire+"Carrier",leg,
                                           [start,pitch.arcs[0].start],2.34,11.7))
                    curved.append(pitch)
                    floor += float(np.linalg.norm(pitch.arcs[0].start-start))+pitch.length
                    start=pitch.arcs[-1].end
                tail,mouth=terminal("Tail"+prefix+wire+"Motor",leg,start,connectors[prefix])
                pieces.append(tail)
                routes.extend(pieces)
                data[wire]={"nominal_mm":14.+fixed.length+sum(v.length for v in pieces)+
                            sum(v.length for v in curved)+BOOT,
                            "lower_bound_mm":14.+floor+float(np.linalg.norm(mouth-start)),
                            "terminal_keepin":mouth.tolist(),
                            "separation_sections": [
                                [v.length,4.7 if v.joint=="roll" else 3.2] for v in curved
                            ],
                            "smallest_fixed_bend":min(v.radius for v in pieces if math.isfinite(v.radius))}
            ledger[prefix]=data
    return routes,ledger


if __name__=="__main__":
    tails,data=pos_runs()
    build("CloseNominalTails",[p for r in tails for p in r.commands])
    (HERE/"CloseLeadLengths.json").write_text(json.dumps(data,indent=1)+"\n")
    print({k:{w:round(y["nominal_mm"],1) for w,y in x.items()} for k,x in data.items()})
