"""Centerlines for installed harness plus inherited axis-wrap service loops."""
from layout import *
from math import cos,sin,atan2,radians,hypot,sqrt,pi
import json

def length(points):
    return sum(math.dist(a,b) for a,b in zip(points,points[1:]))

def loop_length(a,b,sy):
    # Worst chord over the closed roll range; only the ends and the stationary
    # minimum dot product can maximize chord length.
    dy,dz=a[1]-68*sy,a[2]
    ey,ez=b[1]-68*sy,b[2]
    c,s=dy*ey+dz*ez,dz*ey-dy*ez
    lim=radians(62)
    phase=atan2(s,c)
    critical=(phase+pi,phase-pi)
    angles=[-lim,lim,*[t for t in critical if abs(t)<lim]]
    return 1.12*sqrt((a[0]-b[0])**2+dy**2+dz**2+ey**2+ez**2 -
                     2*min(c*cos(t)+s*sin(t) for t in angles))+5

def motor(sx,sy):
    def w(x,y,z):
        return (sx*x,sy*y,z)
    # PCB connector mated face and 15 mm beyond each straight boot.
    # Both knee leads take the outer edge; the hip with the longer final wrap
    # uses its center socket. Each roll motor has a short direct branch from
    # the inner edge through the motor-back clearance.
    edge=(93,24) if sx==1 else (96,27)
    z= (FRONT_Z if sx==1 else UPPER_Z)+8.6
    below=sx==1
    hip_long=((sx*sy>0)==below)
    g=-1 if below else 1
    gate=w(169,44,g*55)
    carrier=w(183,26,g*38.9)
    loop=loop_length(gate,carrier,sy)
    slack=12
    roll_y=68+(1 if sx*sy>0 else -1)*54/sqrt(2)
    roll_tip=68+(1 if sx*sy>0 else -1)*42/sqrt(2)
    roll_start=w(edge[1]-9.5,23.5,z)
    roll_boot=w(edge[1]-24.5,23.5,z)
    roll_port=w(104,roll_tip,-42/sqrt(2))
    if below:
        roll_path=[roll_start,roll_boot,w(edge[1]-25,43,-31),
                   w(94,43,-44),w(104,roll_y,-54),
                   w(104,roll_y,-54/sqrt(2)),roll_port]
    else:
        # Over the rear board from the inner boot, outside its short edge,
        # then down the service seam upstream of the motor back.
        roll_path=[roll_start,roll_boot,w(10,61,25),w(89,65.5,33),
                   w(94.8,68,25),w(94.8,68,-31),w(94.8,roll_tip,-34),roll_port]

    def gate_run(outer,slot):
        edge_x=edge[0 if outer else 1]
        s=1 if outer else -1
        start=w(edge_x+s*9.5,slot,z)
        boot=w(edge_x+s*24.5,slot,z)
        if below:
            # The center run passes the end-frame foot on its inboard side
            # through the floor gland and crosses to the lower relief below it.
            if outer:
                return [start,boot,w(120,23,-49),w(150,43,-54),gate]
            return [start,boot,w(0,9,-42),w(110,14,-44),w(129,27,-52),gate]
        # Original upper relief is open into the end-frame top gate.
        if outer:
            return [start,boot,w(131,29,49),w(150,40,54),gate]
        return [start,boot,w(2.5,17,24),w(92,17,28),w(131,29,49),
                w(150,40,54),gate]

    # Keep the final leg routing from the earlier actuator layout. The upper
    # rear takeoff is its geometrical mirror, with a recalculated pitch arc.
    knee_fixed=gate_run(True,23.5)
    hip_fixed=gate_run(hip_long,0)
    port_high=sx*sy>0
    pz=29.7 if port_high else -29.7
    port=w(192.2,29,pz)
    stub=w(185.1,29,math.copysign(36.8,pz))
    hip_tail=[carrier,stub,port] if pz*g>0 else [
        carrier,w(184,10,g*16),w(184,10,-g*12),w(186,22,-g*44),stub,port]
    angle=math.degrees(atan2(carrier[2],carrier[0]-sx*221.9))
    mid=55 if sx>0 else 115
    port_angle=300 if sx>0 else 120
    offset=(port_angle-mid-angle+180)%360-180
    max_wrap=radians(145+abs(offset))
    ring=(sx*221.9+50*cos(radians(angle)),sy*26,50*sin(radians(angle)))
    arc=hypot(50*max_wrap,54)+8
    return {"roll":{"length":length(roll_path)+slack,"path":roll_path},
            "hip":{"length":length(hip_fixed)+loop+length(hip_tail)+slack,
                   "path":hip_fixed+hip_tail,"roll_loop_mm":loop},
            "knee":{"length":length(knee_fixed)+loop+math.dist(carrier,ring)+arc+slack,
                    "path":knee_fixed+[carrier,ring],"roll_loop_mm":loop,
                    "pitch_guide_radius_mm":50,"pitch_wrap_mm":arc}}

def link(sx,v):
    lug=brk(sx,12.6,v,PCB+10)
    tie=brk(sx,-12.4,v,PCB+10)
    x={11.5:-41,34.5:-18,57.5:5}[v]
    if sx>0:
        path=[lug,tie,(tie[0],-80,-20),(x,-80,-5),(x,-65,-5),(x,-53.5,-5)]
    else:
        path=[lug,tie,(tie[0],-80,24),(x,-80,-5),(x,-65,-5),(x,-53.5,-5)]
    return {"path":path,"length":length(path)+12}

def pdn_link():
    x,y,z=pdn(0,40.7,8.6)
    path=[(x,y,z),(x-10,y,z),(-88,66,-10),(-65,66,-10),(-65,55,-5)]
    return {"path":path,"length":length(path)+12}

def can(sx,sy,n):
    key=positions("tools/out/logic/positions.csv","J_CAN_BUS")[f"J_CAN_BUS_{n}"]
    start=logic(*key,PCB+9)
    # Grip from above after lifting the hinged logic carrier; installed loom
    # exits toward the matching end and then follows its breakout corridor.
    target=(sx*183,sy*26,-38.9 if sx==1 else 38.9)
    gate=(sx*169,sy*44,-55 if sx==1 else 55)
    path=[start,(start[0],start[1],24),(sx*95,sy*16,24),gate,target]
    # Region from the fixed cable clamp to the carrier is sized for roll.
    return {"path":path,"length":length(path[:-1])+loop_length(gate,target,sy)+30,
            "local_jumpers_mm":[70,110]}

if __name__=="__main__":
    signs=[("FL",1,1),("FR",1,-1),("RL",-1,1),("RR",-1,-1)]
    routes={"motor":{n:motor(x,y) for n,x,y in signs},
            "links":{str(s):[link(s,v) for v in (11.5,34.5,57.5)] for s in (1,-1)},
            "PDN_link":pdn_link(),
            "CAN":{n:can(x,y,i) for i,(n,x,y) in enumerate(signs,1)}}
    for n,d in routes["motor"].items():
        print(n,{key:round(r["length"],1) for key,r in d.items()})
    print("links",[[round(l["length"]) for l in x] for x in routes["links"].values()])
    print("CAN",[round(c["length"]) for c in routes["CAN"].values()])
    (HERE/"routes.json").write_text(json.dumps(routes,indent=1)+"\n")
