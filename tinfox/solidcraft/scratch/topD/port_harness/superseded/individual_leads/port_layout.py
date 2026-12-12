"""Motor mounting registers, connector access volumes and private machined windows."""
import itertools
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR.parent))
import study
from close_tails import ROLE, matrix
from motor_terminals import Port, vendor_datums, rz, MATE_DEPTH, MATE_WIDTH, MATE_THICKNESS
from study import HERE, ROOT, cmd, read, ins
from working_harness import LEGS

study.ENV.update(TINFOX_ASM_TAG="harness_ports", TMPDIR=str(DIR), XDG_CACHE_HOME=str(DIR),
                 XDG_RUNTIME_DIR=str(DIR), MESA_SHADER_CACHE_DISABLE="true")
VENDOR = ROOT/"purchased/rs02_step.sc"
# Straight-exit XT30U(2+2)-F, including the 3 mm solder terminals.
MATE_DEPTH, MATE_WIDTH, MATE_THICKNESS = 12.70, 13.30, 4.50
PAD = 2.5
JAW = 1.5
STROKE = MATE_DEPTH  # the full plug length is sufficient to separate the contacts
# A parallel-tip insulated puller grips the last 2.8 mm of the plug. Each
# jaw is 1.5 mm thick, with a 2 mm allowance across the cable-side face.
TOOL_W = MATE_WIDTH+2*JAW
TOOL_H = MATE_THICKNESS+2*2.
GRIP = 2.8
REACH = 62.

def make(name, commands, source=None, keep=True, results=False):
    import time
    former=[v for v in DIR.glob(name+".*") if v.is_file()]
    if results and (DIR/(name+"_out.json")).exists():former.append(DIR/(name+"_out.json"))
    if former:
        archive=DIR/"superseded"/str(time.time_ns())
        archive.mkdir(parents=True)
        for v in former:v.rename(archive/v.name)
    study.build("port_harness/"+name, commands, source, keep, results)

def turn_x(angle):
    c,s=math.cos(angle),math.sin(angle)
    return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def face_clock(pp):
    lower,upper=sorted(pp,key=lambda p:p.outward[2])
    lo=lower.mouth+11.8*lower.outward+lower.powers[1]*lower.tangent
    hi=upper.mouth+11.8*upper.outward-4.85*upper.tangent
    # Balance the two outer wire exits against the mirrored tuck limits.
    balanced=math.atan((lo[1]-hi[1])/(lo[2]-hi[2]))
    # The thigh presents different surface normals in the two tucks.
    # At the equal-Y clock, these are the closest jacket and thigh points
    # on their incoming straight/curved exits. Turn the complete bolt
    # circle until its normal distances to the two support planes agree.
    cable=np.array([[102.4225424,-73.28404482,-44.27331689],
                    [103.84068857,-73.63846577,43.65861862]])
    thigh=np.array([[102.38305895,-74.19212791,-45.99600472],
                    [104.15214736,-75.83494438,45.72634016]])
    normals=cable-thigh;normals/=np.linalg.norm(normals,axis=1)[:,None]
    center=np.array([0.,-68.,0.])
    def difference(theta):
        d=np.sum(((cable-center)@turn_x(theta).T+center-thigh)*normals,axis=1)
        return d[0]-d[1]
    from scipy.optimize import brentq
    return balanced+brentq(difference,-math.pi/18,math.pi/18)

@lru_cache(None)
def layout(reclock=True):
    center, ao, phase, ports = vendor_datums()
    base = {c["params"].get("name"):c for c in read(HERE/"PanStanding.json")}
    items = {}
    for leg,(sx,sy) in LEGS.items():
        for role,(group,motor,src) in ROLE.items():
            occurrence = matrix(base[f"{leg}_{group}"])
            recipe = read(ROOT/"assemblies"/(src+("_R" if role=="Knee" and sy<0 else "")+".json"))
            local = matrix(next(c for c in recipe if c["params"].get("name")==motor))
            frame = occurrence @ local
            # First machined stator hole, in group coordinates. The roll
            # pattern starts on +Y. Hip and knee rings start at 20 degrees
            # from +X in their XZ plane. Right knee ring is turned about X.
            angle = math.radians(20.)
            hole = np.array([0.,1.,0.]) if role=="Roll" else np.array(
                [math.cos(angle),0.,math.sin(angle)*(sy if role=="Knee" else 1.)])
            v = local[:3,:3].T @ hole
            hole_clock = math.degrees(math.atan2(v[1],v[0]))
            # Aim the knee at its lower open thigh port. The hip power port
            # leans toward the roll anchors, with the neck outside its tool
            # lane. At the rear aim roll power down and out below the bridge.
            target = (np.array([0.,(.175 if leg=="FR" else -.10)*sy,-1.]) if role=="Roll" and sx>0 else
                      np.array([0.,sy,-.36]) if role=="Roll" else
                      np.array([.12*sx,0.,-1.]) if role=="Hip" else
                      np.array([math.sin(math.radians(20.)),0.,-math.cos(math.radians(20.))])
                      if sx>0 else np.array([0.,0.,-1.]))
            want = frame[:3,:3].T @ target
            wanted = math.degrees(math.atan2(want[1],want[0]))
            base_phase = hole_clock+phase
            index = round((wanted-base_phase)/20.)
            aim = base_phase+20*index+(180. if index%2 else 0.)
            rot = frame[:3,:3]@rz(aim+ao)@np.diag([1.,-1.,-1.])
            if reclock and leg=="FR" and role=="Roll":
                rot=turn_x(face_clock(layout(False)["FRRoll"][3]))@rot
            shift = frame[:3,3]-rot@center
            pp = tuple(Port(rot@p.mouth+shift,rot@p.outward,rot@p.tangent,rot@p.axial,p.powers,p.signal)
                       for p in ports)
            items[leg+role]=(group,rot,shift,pp)
    return items

def front_housing():
    angle=face_clock(layout(False)["FRRoll"][3])
    params=json.loads((ROOT/"params.json").read_text())
    src=read(ROOT/"parts/roll_housing.json")
    seed=next(c["params"] for c in src if c["params"].get("name")=="StatorHole")
    seed["base"][1:]=["stator_bc_r * "+str(math.cos(angle)),"stator_bc_r * "+str(math.sin(angle))]
    make("FRRollHousing",[cmd("parameters.add",name=k,expression=v) for k,v in params.items() if not k.startswith("_")]+src)
    from fixed_design import export_one
    export_one("FRRollHousing")

def placed_frame(leg,role):
    group=ROLE[role][0]
    src=next(c for c in read(HERE/"PanStanding.json") if c["params"].get("name")==leg+"_"+group)
    return matrix(src)

def slot(name,p,local_frame,role,front=False):
    r=4. if role=="Hip" else 3.2
    # A rounded rectangle circumscribes the rectangular jaw with the full
    # radial clearance at its corners (straight flanks provide extra stock).
    w=TOOL_W/2+PAD+r*(1-1/math.sqrt(2))
    h=TOOL_H/2+PAD+r*(1-1/math.sqrt(2))
    inv=local_frame[:3,:3].T
    o=inv@(p.mouth+22*p.outward-local_frame[:3,3])
    tx=inv@p.tangent
    ax=-inv@p.axial
    # Sketch normal is inward. Hip cuts also reach the original back rim.
    y0=-18. if role=="Hip" else -23. if front and p.outward[2]<0 else -h
    top=16. if role=="Hip" and not front and p.outward[2]>0 else h
    return [cmd("sketch.create",name=name+"Section",plane=dict(origin=o.tolist(),x_dir=tx.tolist(),y_dir=ax.tolist())),
            cmd("sketch.rectangle.rounded",p0=[-w,y0],p1=[w,top],radius=r),
            cmd("sketch.finish"),cmd("solid.extrude",distance=19.,operation="cut",name=name)]

def supports(only=None):
    for leg in LEGS:
        for role,src in (("Hip","carrier"),("Knee","thigh_inner"+("_R" if leg[1]=="R" else ""))):
            if only and leg+role not in only:continue
            frame=placed_frame(leg,role)
            parts=[c for i,p in enumerate(layout()[leg+role][3]) for c in slot("PortAccess"+str(i+1),p,frame,role,leg[0]=="F")]
            name=leg+role+"Support"
            make(name,parts,ROOT/"build"/(src+".sc"))
            make(name+"Mesh",[cmd("file.export",path=str(DIR/(name+".stl")),chord=.045)],
                 DIR/(name+".sc"),keep=False)

def bounds(p,t0,t1,w,h):
    return np.array([p.mouth+t*p.outward+x*p.tangent+y*p.axial
        for t,x,y in itertools.product((t0,t1),(-w/2,w/2),(-h/2,h/2))])

def toolboxes(p):
    return [("plug stroke",0.,MATE_DEPTH+STROKE,MATE_WIDTH,MATE_THICKNESS),
            ("jaw access",MATE_DEPTH-GRIP,MATE_DEPTH+STROKE+REACH,TOOL_W,TOOL_H)]

if __name__=="__main__":
    supports()
