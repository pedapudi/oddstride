"""Harness envelopes from the installed PCB outlets and the existing hip datums."""
import json
import math
import sys
from dataclasses import dataclass

import numpy as np

from study import HERE, build, cmd, paint
from working_boards import PLACED

POWER, DATA, BAT = 3.6, 2.1, 6.2
FILL = .72
ROLL_LIMIT = math.radians(62)
PALETTE = {"FL":"#d06343","FR":"#4a93ba","RL":"#b49642","RR":"#72a16a"}
LEGS = {"FL":(1,1),"FR":(1,-1),"RL":(-1,1),"RR":(-1,-1)}
ROLES = ("Roll","Hip","Knee")


def bundle(*wire):
    return math.sqrt(sum(d*d for d in wire)/FILL)


P = bundle(POWER,POWER)
CAN = bundle(DATA,DATA)
TRUNK = bundle(*([POWER]*6),DATA,DATA)
CROSS = bundle(*([POWER]*4),DATA,DATA)
BATT = bundle(BAT,BAT)
MOVING_R = 15*POWER+(CROSS-POWER)/2
FIXED_R = 5*POWER+(P-POWER)/2

# Carrier window on the lower inward diagonal. Its centre comes from the
# 45-degree cup ports and the 14 mm window out of the 48.4 mm back wall.
END = np.array([221.9-39.0,68-42, -39.0])
GATE = np.array([148.,42.,-41.])
BEND_TRAVEL = math.hypot(END[1]-68,END[2])*2*ROLL_LIMIT
LOOP_LENGTH = BEND_TRAVEL+20.0


@dataclass
class Run:
    name: str
    leg: str
    diameter: float
    length: float
    radius: float
    commands: list
    points: list


def unit(v):
    return v/np.linalg.norm(v)


def linework(name,leg,points,diameter,radius):
    p=np.asarray(points,dtype=float)
    sides=np.diff(p,axis=0)
    lengths=np.linalg.norm(sides,axis=1)
    u=sides/lengths[:,None]
    angle=np.arccos(np.clip((u[:-1]*u[1:]).sum(axis=1),-1,1))
    turns=np.tan(angle/2)
    # A straight segment only needs the sum of its two tangent setbacks.
    # Reserve five percent straight length, allocating the rest in the
    # ratio of the adjacent setbacks. An isolated turn uses the whole land.
    requested=radius*turns
    total=np.r_[0,requested]+np.r_[requested,0]
    scale=np.divide(.95*lengths,total,out=np.ones_like(lengths),where=total>1.e-8)
    scale=np.minimum(1.,scale)
    rs=radius*np.minimum(scale[:-1],scale[1:])
    path=f"Path_{name}"
    c=[cmd("sketch.create3d",name=path)]
    wire=[]
    prior=p[0]
    sample=[p[0]]
    for i,r in enumerate(rs):
        if angle[i]<1.e-5:
            continue
        corner=p[i+1]
        a=corner-u[i]*r*turns[i]
        b=corner+u[i+1]*r*turns[i]
        mid=corner+unit(u[i+1]-u[i])*r*(1./math.cos(angle[i]/2)-1)
        c += [cmd("sketch.line3d",points=[prior.tolist(),a.tolist()]),
              cmd("sketch.arc3d",start=a.tolist(),end=b.tolist(),through=mid.tolist())]
        wire.extend((f"w{len(wire)+1}",f"w{len(wire)+2}"))
        prior=b
        sample.extend((a,mid,b))
    c += [cmd("sketch.line3d",points=[prior.tolist(),p[-1].tolist()]),
          cmd("sketch.finish"),
          cmd("solid.pipe",path_sketch=path,path=wire+[f"w{len(wire)+1}"],
              diameter=diameter,body_name=name,name=name)]
    c += paint(name,PALETTE.get(leg,"#a469a4"),"PLA")
    length=float(lengths.sum()-np.dot(rs,2*turns-angle))
    return Run(name,leg,diameter,length,float(rs.min()) if len(rs) else math.inf,
               c,[v.tolist() for v in sample]+[p[-1].tolist()])


def landmarks(leg,theta):
    sx,sy=LEGS[leg]
    yaw=theta
    w=END-np.array([0,68,0])
    rotated=np.array([w[0], math.cos(yaw)*w[1]-math.sin(yaw)*w[2],
                      math.sin(yaw)*w[1]+math.cos(yaw)*w[2]])
    return GATE*np.array([sx,sy,1]),(rotated+[0,68,0])*np.array([sx,sy,1])


def roll_curve(leg,theta,n=65):
    a,b=landmarks(leg,theta)
    chord=np.linalg.norm(b-a)
    axis=unit(b-a)
    down=np.array([0.,0.,-1.])
    across=unit(down-np.dot(down,axis)*axis)
    # The unique circular bow of this length has d/L = sin(t)/t.
    lo,hi=0.,math.pi
    for _ in range(48):
        t=(lo+hi)/2
        if math.sin(t)/t > chord/LOOP_LENGTH:
            lo=t
        else:
            hi=t
    r=LOOP_LENGTH/(lo+hi)
    ts=np.linspace(-t,t,n)
    middle=(a+b)/2
    p=middle + (r*np.sin(ts))[:,None]*axis + (r*(np.cos(ts)-math.cos(t)))[:,None]*across
    return p,r,axis,across,t


def moving_loop(leg,theta):
    path=f"LoopPath_{leg}"
    p,r,_,_,_=roll_curve(leg,theta)
    name=f"RollLoop_{leg}"
    cmds=[cmd("sketch.create3d",name=path),
          cmd("sketch.arc3d",start=p[0].tolist(),through=p[len(p)//2].tolist(),end=p[-1].tolist()),
          cmd("sketch.finish"),
          cmd("solid.pipe",path_sketch=path,path=["w1"],diameter=CROSS,body_name=name)]
    return cmds+paint(name,PALETTE[leg],"PLA")


def fixed_runs(exit_datums=None):
    result=[]
    for leg,(sx,sy) in LEGS.items():
        board=PLACED["Front" if sx>0 else "Rear"]
        row=0 if sx*sy>0 else 3
        y=lambda a: sy*a
        x=lambda a: sx*a
        pts=lambda *p: [[x(a),y(b),z] for a,b,z in p]
        gate=[x(GATE[0]),y(GATE[1]),GATE[2]]
        sgn= -1 if sx*sy>0 else 1
        roll_in=pts((98,68-30.,sgn*30.))[0]
        roll_out=pts((98,68+30.,-sgn*30.))[0]
        if exit_datums is None:
            splice=gate
        else:
            exit_x,exit_y,exit_z=exit_datums[leg]
            ax=abs(exit_x)
            splice=pts((ax-20,abs(exit_y),exit_z))[0]
            out=pts((ax+12,abs(exit_y),exit_z))[0]
            between=pts((max(ax+17,152),35,-47))[0]
            result.append(linework(f"{leg}_CrossingSleeve",leg,
                         [splice,[exit_x,exit_y,exit_z],out,between,gate],
                         CROSS,5*POWER+(CROSS-POWER)/2))
        for i,role in enumerate(ROLES):
            socket=f"J_LIMB_XT30_2P2_{1+i+row}"
            start=board.ref(socket,8.5)
            start=[start[0],y(44.5),start[2]] # breakout mating edge plus 10 mm boot
            lane=58+7*i
            throat=33+6*i
            lead=[start,*pts((abs(start[0]),lane,start[2]),(85,lane,start[2]),
                             (96,throat,-44),(119,throat,-50))]
            if role=="Roll":
                # Opposite roll ports are the two rear-cover radial diagonals.
                # Use the inboard port for the isolated logic feed and its Y.
                lead += pts((119,30,sgn*44),(103,26,sgn*41))+[roll_in]
            else:
                if exit_datums is None:
                    lead += [gate]
                else:
                    lead = lead[:-1] + [splice]
            result.append(linework(f"{leg}_{role}_feed",leg,lead,P,FIXED_R))
        ctrl=PLACED["Logic"].ref(f"J_CAN_BUS_{list(LEGS).index(leg)+1}",6)
        result.append(linework(f"{leg}_LogicCAN",leg,[ctrl,[ctrl[0],ctrl[1],36],
                         *pts((66,75,36),(86,73,18),(90,42,-32),(112,27,-43),
                              (102,25,-44)),roll_in],CAN,5*DATA))
        a,b=landmarks(leg,0)
        # The hip port is at the carrier window. The knee stage sits on
        # the moving fork and must also cross the hip pitch joint.
        hip=pts((221.9-30,26,-30))[0]
        knee=pts((221.9-28,76,-18))[0]
        result.append(linework(f"{leg}_Hip_tail",leg,[b,*pts((189,24,-40),(183,24,-32)),hip],P,FIXED_R))
        result.append(linework(f"{leg}_Knee_tail",leg,[b,*pts((194,27,-46),(206,49,-47),
                            (213,68,-31)),knee],P,FIXED_R))
        result.append(linework(f"{leg}_RollCAN",leg,[roll_out,*pts((109,103,-sgn*42),
                            (126,105,6),(142,69,-44)),splice],CAN,5*DATA))
        hip_out=pts((221.9+30,26,30))[0]
        result.append(linework(f"{leg}_HipCAN",leg,[hip_out,*pts((260,38,17),
                            (249,65,-28),(216,71,-36)),knee],CAN,5*DATA))
    for i,(start,ref) in enumerate((([-51,-58.7,50],"P_BAT_PLUS"),
                                     ([-51,58.7,50],"P_BAT_MINUS"))):
        end=PLACED["Core"].ref(ref,13)
        s=1 if start[1]>0 else -1
        result.append(linework(f"Battery_{i+1}","BAT",[start,[-56,s*54.2,42],[-72,s*65,30],
                              [-82,s*65,13],end],BAT,5*BAT))
    result.append(linework("SeriesJumper","BAT",[[-51,-49.7,50],[-66,-49.7,46],[-77,-33,41],
                         [-77,33,41],[-66,49.7,46],[-51,49.7,50]],BAT,5*BAT))
    for key in ("Front","Rear","Power"):
        if key=="Power":
            start=PLACED["Power"].ref("J_LINK",8)
            mid=[[65,60,102],[58,30,97],[43,0,64],[44,0,35],[52,-27,10]]
            end=PLACED["Core"].ref("J_LINK",8)
            diameter=9
        else:
            start=PLACED[key].ref("P_IN_PLUS",13)
            mid=[[start[0]+(-12 if key=="Front" else 12),start[1],start[2]],
                 [56 if key=="Front" else -46,-50,-16],[38,-48,-2]]
            end=PLACED["Core"].ref("P_OUT_PLUS",13)
            diameter=bundle(BAT,BAT,BAT)
        result.append(linework(f"{key}_link","BAT",[start,*mid,end],diameter,5*BAT))
    return result


def native():
    runners=fixed_runs()
    data={r.name:{"leg":r.leg,"diameter_mm":r.diameter,"length_mm":r.length,
                  "minimum_bend_mm":r.radius,"points_mm":r.points} for r in runners}
    for leg in LEGS:
        for role in ROLES:
            tail=data.get(f"{leg}_{role}_tail",{}).get("length_mm",0)
            feed=data[f"{leg}_{role}_feed"]["length_mm"]
            data[f"{leg}_{role}_feed"]["complete_nominal_mm"]=feed+tail+(LOOP_LENGTH if role!="Roll" else 0)+20
    (HERE/"WorkingHarnessRoutes.json").write_text(json.dumps(data,indent=1)+"\n")
    build("WorkingHarnessFixed",[c for r in runners for c in r.commands])
    build("WorkingHarnessRoll0",[c for leg in LEGS for c in moving_loop(leg,0)])


if __name__=="__main__":
    native()
