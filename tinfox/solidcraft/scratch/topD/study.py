"""Parametric SolidCraft presentation of the stock-wheelbase D chassis."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / "scratch/top"
sys.path.insert(0, str(OLD))
from model import CAMERAS, box, cmd, cyl, ins, paint, rounded, shift

SC = ROOT / "bin/sc"
ENV = {**os.environ, "TINFOX_ASM_TAG": "chassisD", "SOLIDCRAFT_GPU": "software",
       "RAYON_NUM_THREADS": "2", "MESA_SHADER_CACHE_DISABLE": "true",
       "XDG_CACHE_HOME": str(HERE), "TMPDIR": str(HERE)}

R1, R2, R3 = 9, 4.5, .8
WALL, SHEET = 3, 3.175
YROLL, RROLL = 68, 49.25
RIM = YROLL + RROLL
HALF = 98 - R3
DECK = 47.225
BELLY = -69.06
SADDLE = 43.89
PACK_H, PACK_W, PACK_L = 88.9, 86.4, 134.6
FINGERS = 22
PACK_Y = (PACK_W+FINGERS)/2
PACK_X = -45.1
PACK_NOSE = PACK_X+PACK_L/2
PACK_BASE = SADDLE + 8
PACK_TOP = PACK_BASE + PACK_H
SEAT_X, SEAT = 165, PACK_TOP+2-21.5
SADDLE_HALF = 47/2 + R3
SADDLE_X = 65/2 + R3
BAY_FLOOR = DECK
BAY_X0 = PACK_NOSE + 3
BAY_XK = 98-43.5+2*R1  # two shoulder depths for the drafted aft corner
BAY_X2 = SEAT_X+25.5
BAY_NOSE = 221.9+52.5-37
BAY_DRAFT = 9
BAY_CORNER = R1+WALL+(SEAT-BAY_FLOOR)*math.tan(math.radians(BAY_DRAFT))
BAY_SKIRT = 104
BAY_SEAM = SEAT-R1
GRAPHITE, PAN, LID = "#687476", "#586466", "#b9bfc0"
CASE, RUBBER, RELEASE = "#744039", "#302d2b", "#d5824a"

def read(path):
    return json.loads(path.read_text())["commands"]

def run(label, *args, timeout=100):
    with (HERE / f"{label}.log").open("w") as output:
        p=subprocess.run([str(SC),*map(str,args)],cwd=ROOT,env=ENV,stdout=output,
                         stderr=output,timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"{label}: "+(HERE/f"{label}.log").read_text()[-2400:])

def build(name, commands, source=None, keep=True, results=False):
    path=HERE / f"{name}.json"
    path.write_text(json.dumps({"commands":commands},indent=1)+"\n")
    args=["run",path,"--quiet"]
    if source:
        args += ["--in",source]
    if keep:
        args += ["--save",HERE / f"{name}.sc"]
    if results:
        args += ["--results","--json-out",HERE / f"{name}_out.json"]
    run(name,*args)

def parameters():
    return [cmd("parameters.add",name=name,expression=f"{value} mm") for name,value in
            (("Shoulder",R1),("DetailRadius",R2),("EdgeBreak",R3),
             ("Wall",WALL),("RecessFloor",SADDLE),("LidarSeat",SEAT))]

def arcs_sketch(name,plane,offset,curves):
    # Curves share endpoints and their support circles share normals at
    # tangencies. Numeric master datums are fixed by the section equations.
    p=[cmd("sketch.create",plane=plane,offset=offset,name=name)]
    for typ,a,b,c in curves:
        if typ=="line":
            p.append(cmd("sketch.line",points=[a,b]))
        else:
            p.append(cmd("sketch.arc.center_point",center=c,start=a,end=b,clockwise=typ=="cw"))
    return p+[cmd("sketch.finish")]

def hull_curves(inset=0, split_roof=None):
    # The pan section is a common internal tangent between two opposite
    # R18 circles. Both ends are vertical tangents, at the split and at the
    # full-depth floor throat. The wall follows the outward normals.
    y_floor = 82.2/2+WALL
    z_start = BELLY+25+5-8-6
    r = 2*R1
    floor_r = R1+WALL
    c1=(y_floor+r,z_start)
    c2=(RIM-r,0)
    dx, dz = c2[0]-c1[0], -z_start
    angle=math.acos(-2*r/math.hypot(dx,dz))-math.atan2(dz,dx)
    n=(math.cos(angle),-math.sin(angle))
    a=(c1[0]-(r+inset)*n[0],c1[1]-(r+inset)*n[1])
    b=(c2[0]+(r-inset)*n[0],c2[1]+(r-inset)*n[1])
    f=(y_floor-floor_r,BELLY+floor_r)
    right=[
        ("ccw",(f[0],BELLY+inset),(y_floor-inset,f[1]),f),
        ("line",(y_floor-inset,f[1]),(y_floor-inset,z_start),None),
        ("cw",(y_floor-inset,z_start),a,c1),
        ("line",a,b,None),
        ("ccw",b,(RIM-inset,0),c2),
        ("ccw",(RIM-inset,0),(YROLL,RROLL-inset),(YROLL,0)),
    ]
    def flip(p): return (-p[0],p[1]) if p is not None else None
    left=[(t,flip(b),flip(a),flip(c)) for t,a,b,c in reversed(right)]
    return [("line",(-f[0],BELLY+inset),(f[0],BELLY+inset),None)]+right+[
        ("line",(YROLL,RROLL-inset),(-YROLL,RROLL-inset),None)]+left

def blank():
    # Axial rim is rounded before both the split and cavity. The workpiece
    # reaches beyond the window which trims the final 0.8 mm motor reveals.
    x = HALF + R1 - math.sqrt(R1**2-(R1-WALL/2)**2)
    name="RollShell"
    p=parameters()+arcs_sketch("HipToHipSection","YZ",-x,hull_curves())
    p += [cmd("solid.extrude",distance=2*x,operation="new",body_name=name,name="TubeBlank"),
          cmd("solid.fillet",body=name,faces=[[-x,0,0],[x,0,0]],
              radius="Shoulder",name="ContinuousAxialShoulders"),
          box("MotorBackEnds",[-HALF,-130,-80],[HALF,130,60],"intersect",name)]
    return p

def tube_pieces():
    n="RollShell"
    low_roof=SADDLE-SHEET
    half=HALF-WALL
    common=arcs_sketch("ThroughCavity","YZ",-half,hull_curves(WALL))
    common += [cmd("solid.extrude",distance=2*half,operation="new",body_name="CavityTool",name="WallOffset")]
    pan=[box("PanParting",[-99,-130,-80],[99,130,-R3/2],"intersect",n)]
    pan+=common+[cmd("solid.combine",target=n,tools=["CavityTool"],operation="cut")]
    build("Pan",pan+paint(n,PAN),HERE/"ShellBlank.sc")

    upper=[box("CrownParting",[-99,-130,R3/2],[99,130,DECK],"intersect",n)]
    upper+=common+[box("CrownFloor",[-99,-130,-8],[99,130,low_roof],"intersect","CavityTool"),
                   cmd("solid.combine",target=n,tools=["CavityTool"],operation="cut")]
    for sy in (-1,1):
        y=sy*PACK_Y
        upper+=rounded(f"ShallowSaddle{sy}","XY","RecessFloor",
                       [PACK_X-SADDLE_X,y-SADDLE_HALF],[PACK_X+SADDLE_X,y+SADDLE_HALF],
                       "DetailRadius",7,op="cut",target=n)
    build("Crown",upper+paint(n,GRAPHITE),HERE/"ShellBlank.sc")

def rounded_polygon(poly,r):
    """Use tangent trims on each convex corner of the construction outline."""
    turns=[]
    for i,v in enumerate(poly):
        before,after=poly[i-1],poly[(i+1)%len(poly)]
        def unit(p):
            dx,dy=p[0]-v[0],p[1]-v[1]
            d=math.hypot(dx,dy)
            return dx/d,dy/d
        u,w=unit(before),unit(after)
        h=math.acos(sum(a*b for a,b in zip(u,w)))/2
        d=r/math.tan(h)
        trim=lambda p: tuple(x+d*a for x,a in zip(v,p))
        c=tuple(x+r*(a+b)/math.sin(2*h) for x,a,b in zip(v,u,w))
        turns.append((trim(u),trim(w),c))
    curves=[]
    for i,(start,end,c) in enumerate(turns):
        curves += [("ccw",start,end,c),("line",end,turns[(i+1)%len(turns)][0],None)]
    return curves

def bay_poly(inset=0):
    # The widest half-span is fixed by the shoulders. At the front, ±37
    # preserves the published 68 mm throat after 3 mm walls, and 48 at the
    # cradle station covers the unchanged pedestal plus the wall.
    # At the back the taper's planar normal retains a floor next to the crown.
    x0=BAY_X0+inset
    xn=BAY_NOSE-inset
    hw=BAY_SKIRT-inset
    throat=38-inset
    return [(x0,-hw),(BAY_XK,-hw),(xn,-throat),(xn,throat),(BAY_XK,hw),(x0,hw)]

def bay():
    n="BayBlank"
    p=parameters()+arcs_sketch("ShoulderAndNeckPlan","XY","LidarSeat",
                               rounded_polygon(bay_poly(),BAY_CORNER))
    p += [cmd("solid.extrude",distance=SEAT-BAY_FLOOR,direction="negative",
              taper=-BAY_DRAFT,operation="new",body_name=n,name="TaperedBay"),
          cmd("solid.fillet",body=n,faces=[[SEAT_X,0,SEAT],[100,0,BAY_FLOOR]],radius="Shoulder",
              name="LidShoulder")]
    return p

def bay_pieces(lid=True):
    n="BayBlank"
    seam=BAY_SEAM
    # A single, top-access cavity follows the drafted outer wall. The bottom
    # is open round the stock cradle. Wall thickness is explicit.
    p=[box("LidParting",[18,-115,44],[241,115,seam],"intersect",n)]
    inner=arcs_sketch("BayTool","XY",SEAT,rounded_polygon(bay_poly(WALL+1),BAY_CORNER-WALL-1))
    inner += [cmd("solid.extrude",distance=SEAT-BAY_FLOOR-WALL,direction="negative",
                 taper=-BAY_DRAFT,operation="cut",targets=[n],name="ServiceCavity")]
    # From the motor-back shoulder forward, open the bottom into the stock
    # cradle. The raised front blister meets that arm around an open cut.
    p+=inner+[box("MountClearance",[113,-112,40],[243,112,BAY_FLOOR+WALL+R3],"cut",n)]
    p+= [cmd("sketch.create",plane="XZ",offset=-110,name="StockNeckRelief"),
         cmd("sketch.line",points=[[175,-47.225],[190.5,-50.1]]),
         cmd("sketch.spline.control_knots",degree=3,knots=[0,0,0,0,1,1,1,1],
             points=[[190.5,-50.1],[204,-(50.1+(50.1-47.225)*(204-190.5)/(190.5-175))],[214,-82],[234,-84]]),
         cmd("sketch.line",points=[[234,-84],[244,-85],[244,-36],[175,-36],[175,-47.225]]),
         cmd("sketch.finish"),
         cmd("solid.extrude",distance=220,operation="cut",targets=[n],name="OpenNeckChase")]
    build("BayShell",p+paint(n,GRAPHITE),HERE/"BayBlank.sc")
    if not lid:
        return
    p=[box("ShallowLid",[18,-115,seam+R3],[241,115,SEAT+1],"intersect",n)]
    build("BayLid",p+paint(n,LID),HERE/"BayBlank.sc")

def battery():
    n="Pack"
    # The upside-down bought envelope gets edge rounds and the visible
    # release feature. The retained 88.9 mm is the installed case height.
    p=parameters()+rounded(n,"XY",PACK_BASE,[-PACK_L/2,-PACK_W/2],[PACK_L/2,PACK_W/2],
                           "DetailRadius",PACK_H)
    p += [cmd("solid.fillet",body=n,faces=[[0,0,PACK_TOP],[0,0,PACK_BASE]],
              radius="DetailRadius",name="CaseRounds")]
    # Functional top rim recessed slightly into the pack envelope.
    p += rounded("BasePad","XY",PACK_TOP-.8,[-PACK_L/2+9,-PACK_W/2+8],
                 [PACK_L/2-9,PACK_W/2-8],R2,.8,op="cut",target=n)
    p += rounded("RubberBase","XY",PACK_TOP-.8,[-PACK_L/2+9.8,-PACK_W/2+8.8],
                 [PACK_L/2-9.8,PACK_W/2-8.8],R2,.6)
    for sy in (-1,1):
        x=-PACK_L/2+18
        lo,hi=sorted((sy*(PACK_W/2-1.5),sy*(PACK_W/2)))
        pocket=f"ReleasePocket{sy}"
        p += rounded(pocket,"XZ",lo,[x-10,-PACK_BASE-14],[x+10,-PACK_BASE-4],R3,
                     hi-lo+.05,op="cut",target=n)
        button=f"Release{sy}"
        p += rounded(button,"XZ",lo+.2,[x-9.4,-PACK_BASE-13.5],[x+9.4,-PACK_BASE-4.5],
                     R3,hi-lo-.4)
        p += paint(button,RELEASE,"PLA")
    return p+paint(n,CASE,"PLA")+paint("RubberBase",RUBBER,"PLA")

def receiver():
    n="Receiver"
    p=parameters()+rounded(n,"XY",SADDLE,[-32.5,-23.5],[32.5,23.5],"DetailRadius",8)
    p += [cmd("solid.fillet",body=n,faces=[[0,0,PACK_BASE]],radius="EdgeBreak",
              name="RailEdge")]
    # Straight rear-entry rail ways. The fronts stop short of the connector zone.
    for sy in (-1,1):
        y=sy*16.5
        p+=rounded(f"SlideRail{sy}","XY",PACK_BASE-2.5,[-35,y-2.5],[27,y+2.5],R3,4,
                   op="cut",target=n)
    return p+paint(n,"#283235")

def boards():
    # Massing's two board shelves and raised power board, with readable fuse
    # envelopes. The top shelf is lifted in the service preview. PDN2 remains
    # over the forward bay, lifted to show the unchanged neck underneath.
    low=-29.1
    pitch=20.6+8+4
    upper=low+pitch
    ps=BAY_FLOOR+WALL+4
    b=[]
    def pcb(name,x,y,z,l,w,color):
        b.extend(rounded(name,"XY",z,[x-l/2,y-w/2],[x+l/2,y+w/2],R3,1.6))
        b.extend(paint(name,color,"PLA"))
    pcb("MotorCore",-36.2,0,low,116,130,"#45816d")
    b.extend([box("CoreSink",[-66.7,-29,low-25],[-5.7,29,low]),*paint("CoreSink","#838d8e")])
    pcb("Logic",-39.2,0,upper,110,112,"#4e767b")
    pcb("ComputerPower",102.7,0,ps,142,76,"#4a626e")
    for name,lo,hi,col in [
        ("MotorStage",[-88,-51,low+1.6],[-5,51,low+20],"#54726b"),
        ("ProcessingModule",[-70,-40,upper+1.6],[-8,30,upper+13],"#7e9a93"),
        ("SupplyPlate",[55,-31,ps+1.6],[113,6,ps+16.5],"#94a0a2")]:
        b.extend([box(name,lo,hi),*paint(name,col)])
    for i,(x,y) in enumerate(((123,-20),(137,-20),(150,-3),(126,15),(143,23))):
        n=f"PowerCap{i}"
        b.extend([cyl(n,[x,y,ps+1.6],4,25),*paint(n,"#36434b")])
    for i,z in enumerate((low,upper)):
        for j,y in enumerate((-24,0,24)):
            for k,x in enumerate((48,74)):
                n=f"Fuse{i}{j}{k}"
                b.extend([box(n,[x-2.4,y-9,z+1.6],[x+2.4,y+9,z+20.6]),*paint(n,RELEASE,"PLA")])
        pcb(f"Breakout{i}",59.7,0,z,69,91,"#42725e")
    # Display offsets only. The underlying PCB footprints stay on the
    # massing datums while the open view shows the trays lifted for service.
    b += [cmd("solid.move",bodies=["Logic","ProcessingModule"],translate=[-5,9,41],
              name="LiftLogicTray"),
          cmd("solid.move",bodies=["Breakout1"]+[f"Fuse1{j}{k}" for j in range(3) for k in range(2)],
              translate=[-17,-36,43],name="LiftBreakoutTray"),
          cmd("solid.move",bodies=["ComputerPower","SupplyPlate"]+[f"PowerCap{i}" for i in range(5)],
              translate=[0,0,SEAT+12-ps],name="LiftPowerTray")]
    return b

def place(x,y):
    return [1,0,0,x,0,1,0,y,0,0,1,0]

def assembly(opened=False):
    source=read(ROOT/"scratch/cover_opts/studio_frame_b.json")
    body={"end_frame","sensor_fascia","roll_fixed"}
    moving={"carrier_group","thigh_group","thigh_group_R","shin_group","shin_group_R",
            "crank_group","crank_group_R","rod_group","rod_group_R"}
    p=[c for c in source if Path(c["params"]["path"]).stem in (body if opened else body|moving)]
    p += [ins(ROOT/"build/head_cradle.sc","StockNeck"),
          ins(HERE/"Pan.sc","FullPan"),ins(HERE/"BayShell.sc","ForwardBay")]
    if opened:
        p += [ins(HERE/"Boards.sc","ServiceView")]
    else:
        p += [ins(HERE/"Crown.sc","ContinuousCrown"),ins(HERE/"BayLid.sc","LidarLid"),
              ins(ROOT/"scratch/belly/puck_h0.sc","Lidar",shift(SEAT-100))]
        for sy in (-1,1):
            m=place(PACK_X,sy*PACK_Y)
            p += [ins(HERE/"Pack.sc",f"Pack{sy}",m),ins(HERE/"Receiver.sc",f"Receiver{sy}",m)]
    build("OpenD" if opened else "StandingD",p)

def capture(view):
    file="OpenD" if view=="open" else "StandingD"
    camera=CAMERAS[view] if view!="open" else dict(target=[15,0,32],distance=1460,
                                                    yaw=.52,pitch=.70,fov=.345)
    name=f"preview_{view}"
    run(name,"snapshot","--in",HERE/f"{file}.sc","--out",HERE/f"{name}.png",
        "--width",1000,"--height",810,"--camera",json.dumps(camera),"--no-grid","--no-axes",
        "--quality","coarse")

def compose(view):
    now_name={"quarter":"studio","side":"side"}[view]
    with Image.open(ROOT/"renders"/f"top_{now_name}.png") as im:
        today=im.crop((0,75,1000,885))
    proposed=Image.open(HERE/f"preview_{view}.png")
    canvas=Image.new("RGB",(2000,885),"#f2f5f4")
    canvas.paste(today,(0,75))
    canvas.paste(proposed,(1000,75))
    d=ImageDraw.Draw(canvas)
    f=ImageFont.truetype("DejaVuSans-Bold.ttf",31)
    for x,name in [(30,"Today"),(1030,"Chassis D")]:
        d.text((x,36),name,font=f,anchor="lm",fill="#26393d")
    d.line((999,0,999,884),fill="#aab8ba",width=2)
    canvas.save(ROOT/"renders"/f"chassisD_{now_name}.png")

def open_plate():
    im=Image.open(HERE/"preview_open.png")
    canvas=Image.new("RGB",(1000,885),"#f2f5f4")
    canvas.paste(im,(0,75))
    d=ImageDraw.Draw(canvas)
    f=ImageFont.truetype("DejaVuSans-Bold.ttf",31)
    caption=ImageFont.truetype("DejaVuSans.ttf",20)
    d.text((30,36),"Chassis D · service access",font=f,anchor="lm",fill="#26393d")
    d.text((965,40),"Upper trays lifted",font=caption,anchor="rm",fill="#52696e")
    canvas.save(ROOT/"renders/chassisD_open.png")

def parts():
    jobs={"ShellBlank":blank(),"BayBlank":bay(),"Pack":battery(),"Receiver":receiver(),
          "Boards":boards()}
    with ThreadPoolExecutor(3) as pool:
        futures=[pool.submit(build,n,c) for n,c in jobs.items()]
        for f in futures:
            f.result()
    with ThreadPoolExecutor(2) as pool:
        futures=[pool.submit(task) for task in (tube_pieces,bay_pieces)]
        for f in futures:
            f.result()

if __name__=="__main__":
    action=sys.argv[1]
    if action=="parts":
        parts()
    elif action=="refine":
        with ThreadPoolExecutor(2) as pool:
            skin=pool.submit(tube_pieces)
            build("BayBlank",bay())
            bay_pieces()
            skin.result()
    elif action=="details":
        bay_pieces(lid=False)
        build("Boards",boards())
    elif action=="assembly":
        assembly()
        assembly(True)
    elif action=="preview":
        capture("quarter")
        compose("quarter")
    elif action=="final":
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(capture,("side","open")))
        compose("side")
        open_plate()
