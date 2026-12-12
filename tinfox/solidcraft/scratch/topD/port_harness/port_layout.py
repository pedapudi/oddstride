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
STOCK_KNEE_PORTS = os.environ.get("TINFOX_STOCK_KNEE_PORTS") == "1"
# Straight-exit XT30U(2+2)-F, including the 3 mm solder terminals.
MATE_DEPTH, MATE_WIDTH, MATE_THICKNESS = 12.70, 13.30, 4.50
# One-sided allowances from the XT30U(2+2)-F drawing and printed guide fit.
PRINT_GUIDE_TOLERANCE = 0.30
MATE_BODY_TOLERANCE = 0.30
MATE_TERMINAL_AXIAL_TOLERANCE = 0.50
WITHDRAWAL_CLEARANCE = PRINT_GUIDE_TOLERANCE + max(MATE_BODY_TOLERANCE, MATE_TERMINAL_AXIAL_TOLERANCE)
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

@lru_cache(None)
def layout(stock_knee_ports=STOCK_KNEE_PORTS):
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
            if role == "Knee" and stock_knee_ports:
                # The stock thigh's lower R3 opening is cut along the
                # local 300-degree radial datum. Use the nearest allowed
                # motor clock in each unchanged stator hole pattern.
                target = occurrence[:3,:3] @ np.array([.5, 0., -math.sqrt(.75)])
            want = frame[:3,:3].T @ target
            wanted = math.degrees(math.atan2(want[1],want[0]))
            base_phase = hole_clock+phase
            index = round((wanted-base_phase)/20.)
            aim = base_phase+20*index+(180. if index%2 else 0.)
            rot = frame[:3,:3]@rz(aim+ao)@np.diag([1.,-1.,-1.])
            shift = frame[:3,3]-rot@center
            pp = tuple(Port(rot@p.mouth+shift,rot@p.outward,rot@p.tangent,rot@p.axial,p.powers,p.signal)
                       for p in ports)
            items[leg+role]=(group,rot,shift,pp)
    return items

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
    y0=-18. if role=="Hip" else -23. if p.outward[2]<0 else -h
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
            if role=="Knee" and leg.startswith("F"):
                # Both hands share the same medial clearance pocket. Cut
                # toward the printed side wall from the open cheek face.
                sy=float(LEGS[leg][1])
                low,high=sorted((139.*sy,109.*sy))
                parts += [cmd("sketch.create",name="ReturnClearanceProfile",
                    plane=dict(origin=[0.,40.*sy,0.],x_dir=[1.,0.,0.],y_dir=[0.,0.,-sy])),
                    cmd("sketch.rectangle.rounded",p0=[-19.,low],p1=[4.,high],radius=3.2),
                    cmd("sketch.finish"),
                    cmd("solid.extrude",distance=7.05,operation="cut",name="ReturnClearance")]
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
