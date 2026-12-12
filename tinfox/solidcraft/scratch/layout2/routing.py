"""Lead budgets on routed centerlines. Bend and service conclusions remain provisional."""
import json
import math
from model import D, point

def runlength(p):
    return sum(math.dist(a,b) for a,b in zip(p,p[1:]))

def roll_chord(a,b,hip_y):
    # Extremum of the rotating radial dot product on the closed roll interval.
    dy,dz = a[1]-hip_y,a[2]
    ey,ez = b[1]-hip_y,b[2]
    c,s = dy*ey+dz*ez, dz*ey-dy*ez
    lim = math.radians(62)
    angles = [-lim,lim]
    opposite = math.atan2(s,c)+math.pi
    angles += [t for t in (opposite,opposite-2*math.pi) if -lim<t<lim]
    return math.sqrt((a[0]-b[0])**2+dy**2+dz**2+ey**2+ez**2
                     -2*min(c*math.cos(t)+s*math.sin(t) for t in angles))

def motor_routes(tag,sx,sy):
    def p(x,y,z):
        return (sx*x,sy*y,z)
    # Use edgeward power sockets on each board, with knee at the socket nearest
    # the joint path. The rear plate is the front plate rotated 180 degrees.
    krow = -10 if sx*sy>0 else 79
    outward = -1 if krow<0 else 1
    sockets = (32.08,55.58,79.08)
    if tag == "ends":
        # The roll's fixed supply enters below the frame. Knee gets the upper socket.
        order = (32.08,55.58,79.08)
    else:
        # The roll is axially farther inboard than the carrier.
        order = sockets
    start = [point(tag,sx,(x,krow,8.6)) for x in order]
    lead = [point(tag,sx,(x,krow+outward*15,8.6)) for x in order]
    # Power to the fixed roll motor takes the cable corridor beneath the barrel.
    # Connector tips are R42 at +/-45 degrees on the rear cap.
    low = 1 if sx*sy>0 else -1
    roll_outer = p(104,68+low*54/math.sqrt(2),-54/math.sqrt(2))
    roll_port = p(104,68+low*42/math.sqrt(2),-42/math.sqrt(2))
    below = p(104,105 if low>0 else 31,-54)
    skid = p(119,60,-57)
    fixed_route = [start[0],lead[0],skid,below,roll_outer,roll_port]
    gate = p(169,44,-55)
    c = p(183,26,-38.9)
    # Lead off the stock lower end-frame gate, outside the R43.5 barrel.
    # 12% compliance and 5 mm retained at the clamped transition.
    loop = 1.12*roll_chord(gate,c,sy*68)+5
    fixed_runs = [[a,b,p(152,54,-57),gate] for a,b in zip(start[1:],lead[1:])]
    high = sx*sy>0
    port = p(221.9-29.7,29,29.7 if high else -29.7)
    port_stub = p(221.9-36.8,29,36.8 if high else -36.8)
    hip = ([c,p(184,10,-16),p(184,10,12),p(186,22,44),port_stub,port] if high
           else [c,port_stub,port])
    # Move from the carrier clamp to the R50 sleeve coaxial with the pitch axis.
    # Use the knee socket clocking closest to the guide at mid-travel. The
    # developed length includes the swing and the 54 mm axial traverse.
    angle = math.degrees(math.atan2(c[2],c[0]-sx*221.9))
    mid_pitch = 55 if sx>0 else 115
    port_angle = 300 if sx>0 else 120
    offset = (port_angle - mid_pitch-angle+180)%360-180
    max_wrap = math.radians(145+abs(offset))
    ring = (sx*221.9+50*math.cos(math.radians(angle)),sy*26,50*math.sin(math.radians(angle)))
    pitch_budget = math.hypot(50*max_wrap,54)+8
    allowance = 12
    result = [runlength(fixed_route)+allowance,
              runlength(fixed_runs[0])+loop+runlength(hip)+allowance,
              runlength(fixed_runs[1])+loop+math.dist(c,ring)+pitch_budget+allowance]
    return dict(lengths_mm=[round(t,1) for t in result], outlets=start, straight_boots=lead,
                fixed_roll=fixed_route, roll_crossing=[gate,c], roll_loop_mm=round(loop,1),
                fixed_moving=fixed_runs, hip=hip, knee_start=[c,ring],
                knee_max_arc_deg=round(math.degrees(max_wrap),1), knee_pitch_budget_mm=round(pitch_budget,1))

def links(tag,end):
    paths = []
    for y, core_x in zip((57.5,34.5,11.5),(84,61,38)):
        lug = point(tag,end,(12.6,y,11.85))
        west = point(tag,end,(-12.4,y,11.85))
        # West exit and a fixed tie. Rear route enters the existing cover gate,
        # continues alongside the lowered logic and approaches the core from -Y.
        tie = (west[0],west[1],west[2]+(12 if tag=="ends" else 0))
        if tag == "ends":
            # Rise in the vacated side bay, inside the end frame and outside the packs.
            feed = [(126,-68,-48),(63,-68,55)] if end>0 else [
                    (-125,-68,-47),(-95,-68,55),(20,-68,94)]
        else:
            # Across the underside to the same side corridor, inboard of the rollout.
            # Feedthroughs are proposed in the deck beside the board outlines.
            feed = [(62,-68,-72),(63,-68,55)] if end>0 else [
                    (-44,-68,-72),(-44,-68,55),(-37,-68,89)]
        path = [lug,west,tie,*feed,(core_x,-67,94.025),(core_x,-53.5,94.025)]
        paths.append(dict(path=path, length_mm=round(runlength(path)+12,1)))
    return paths

if __name__ == "__main__":
    data={}
    for tag in ("ends","belly"):
        motors={leg:motor_routes(tag,sx,sy) for leg,sx,sy in
                (("FL",1,1),("FR",1,-1),("RL",-1,1),("RR",-1,-1))}
        data[tag]={"motors": motors, "links": {end:links(tag,end) for end in (1,-1)}}
        print(tag,[(leg,route["lengths_mm"]) for leg,route in motors.items()],
              [[i["length_mm"] for i in links(tag,end)] for end in (1,-1)])
    (D / "routing.json").write_text(json.dumps(data,indent=1)+"\n")
