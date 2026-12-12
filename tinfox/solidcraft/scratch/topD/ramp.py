"""A guided, editable SolidCraft crown and the rearward D installation."""
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import json
import math
import sys
import study as d
from study import (HERE, ROOT, WALL, R1, R2, R3, DECK, SEAT, SEAT_X, HALF,
                   PACK_TOP, PACK_BASE, SADDLE, PACK_Y, CAMERAS, build, run,
                   rounded, box, cyl, cmd, paint, ins, shift)

# Rear stop is the aft tube wall plus the open-ended rail mortise allowance.
CENTER=-HALF+WALL+32.5+R3
FRONT=CENTER+67.3
REAR=CENTER-67.3
START=FRONT+3
PLATE_REAR=SEAT_X-45
MID=(START+PLATE_REAR)/2
END=221.9+52.5-37
WIDE=104
COLOR="#687476"
HEIGHTS=(DECK,(DECK+SEAT)/2,SEAT,SEAT-6)
WIDTHS=(79,WIDE,95,39)
FLOORS=(25,40,55,86)
X=(START,MID,PLATE_REAR,END)
PLAN_SLOPE=(0,0,-.31,-.38)
FLOOR_SLOPE=(0,.37,.125,.28)
PLATE_FRONT=SEAT_X+45
TRAY_Z=49.25+R3
TRAY_X=START+(PLATE_REAR-START)/4

def profile(name,x,width,lo,hi,r):
    # Locate each tangent from fixed outer datums so a radius edit cannot
    # pull the shoulder away from a guide rail.
    yl=f"-{width} mm + ({r})"
    yr=f"{width} mm - ({r})"
    zb=f"{lo} mm + ({r})"
    zt=f"{hi} mm - ({r})"
    return d.arcs_sketch(name,"YZ",x,[
        ("line",(yl,lo),(yr,lo),None),
        ("ccw",(yr,lo),(width,zb),(yr,zb)),
        ("line",(width,zb),(width,zt),None),
        ("ccw",(width,zt),(yr,hi),(yr,zt)),
        ("line",(yr,hi),(yl,hi),None),
        ("ccw",(yl,hi),(-width,zt),(yl,zt)),
        ("line",(-width,zt),(-width,zb),None),
        ("ccw",(-width,zb),(yl,lo),(yl,zb)),
    ])

def rail(name,plane,nodes,coordinate):
    # Piecewise cubic Hermite with shared endpoint derivatives. The guide is
    # exactly tangent at each station and has a horizontal saddle and seat.
    poles=[]
    for (x,y,s),(x1,y1,s1) in zip(nodes,nodes[1:]):
        h=(x1-x)/3
        points=((x,y),(x+h,y+h*s),(x1-h,y1-h*s1),(x1,y1))
        poles.extend(coordinate(a,b) for a,b in (points if not poles else points[1:]))
    knots=[0]*4
    for j in range(1,len(nodes)-1):
        knots.extend([j]*3)
    knots.extend([len(nodes)-1]*4)
    return [cmd("sketch.create",plane=plane,name=name),
            cmd("sketch.spline.control_knots",points=poles,degree=3,knots=knots),
            cmd("sketch.finish")]

def ruled(name,inset=0):
    sections=[]
    p=[]
    for i,(x,w,b,t) in enumerate(zip(X,WIDTHS,FLOORS,HEIGHTS)):
        label=f"{name}Section{i}"
        sections.append({"sketch":label})
        p+=profile(label,x,w-inset,b-(1 if inset else 0),t-inset,
                   "Shoulder" if not inset else "Shoulder-Wall")
    top=((START,DECK-inset,0),(MID,HEIGHTS[1]-inset,(SEAT-DECK)*1.5/(PLATE_REAR-START)),
         (PLATE_REAR,SEAT-inset,0),(PLATE_FRONT,SEAT-inset,0),(END,HEIGHTS[-1]-inset,-.41))
    bottom=list(zip(X,[f-(1 if inset else 0) for f in FLOORS],FLOOR_SLOPE))
    p+=rail(name+"Roof","XZ",top,lambda x,z:[x,-z])
    p+=rail(name+"Sill","XZ",bottom,lambda x,z:[x,-z])
    y0z=36
    slope=.26
    plane={"origin":[START,0,y0z],"x_dir":[1,0,slope],"y_dir":[0,1,0]}
    for sign,side in [(-1,"Right"),(1,"Left")]:
        nodes=[(x,sign*(w-inset),sign*s) for x,w,s in zip(X,WIDTHS,PLAN_SLOPE)]
        p+=rail(name+side,plane,nodes,lambda x,y:[(x-START)*math.hypot(1,slope),y])
    p += [cmd("solid.loft",sections=sections,rails=[
        {"sketch":name+k,"curves":["s1"]} for k in ("Roof","Sill","Right","Left")],
        operation="new",body_name=name,name=name)]
    return p

def loft_shape():
    n="ForwardCrown"
    p=d.parameters()+ruled(n)
    build("RampOuter",p)
    p=ruled("BayCavity",WALL)
    p += [box("NoseWall",[START-1,-130,10],[END-WALL,130,140],"intersect","BayCavity"),
          cmd("solid.combine",target=n,tools=["BayCavity"],operation="cut"),
          box("CrownMatingHeight",[START-2,-120,10],[END+2,120,DECK],"cut",n),
          cyl("CradleClearance",[SEAT_X,0,DECK-1],49.5,101-DECK+1,target=n),
          box("NeckExit",[199,-19,60],[END+1,19,84],"cut",n),
          cyl("FlatLidarSeat",[SEAT_X,0,SEAT],45+R3,5,target=n)]
    build("RampCover",p+paint(n,COLOR),HERE/"RampOuter.sc")

def rear_crown():
    n="RollShell"
    half=HALF-WALL
    common=d.arcs_sketch("ThroughCavity","YZ",-half,d.hull_curves(WALL))
    common+=[cmd("solid.extrude",distance=2*half,operation="new",body_name="CavityTool",name="WallOffset")]
    p=[box("CrownParting",[-99,-130,R3/2],[99,130,DECK],"intersect",n)]
    p+=common+[box("CrownFloor",[-99,-130,-8],[99,130,SADDLE-d.SHEET],"intersect","CavityTool"),
               cmd("solid.combine",target=n,tools=["CavityTool"],operation="cut")]
    for sign in (-1,1):
        y=sign*PACK_Y
        p+=rounded(f"Saddle{sign}","XY","RecessFloor",
                   [CENTER-d.SADDLE_X,y-d.SADDLE_HALF],[CENTER+d.SADDLE_X,y+d.SADDLE_HALF],
                   "DetailRadius",7,op="cut",target=n)
    p+=rounded("BayAccess","XY",38,[START+14,-56],[87,56],R2,12,op="cut",target=n)
    build("CrownAft",p+paint(n,COLOR),HERE/"ShellBlank.sc")

def bay_tray():
    n="ServiceTray"
    # The enclosed working floor spans the fore rollers. An open neck chase
    # takes the unchanged cradle as a keepout, direct through the horizontal tray.
    p=rounded(n,"XY",TRAY_Z,[TRAY_X,-58],[190,58],R1,d.SHEET)
    p+=[cyl("NeckOpening",[SEAT_X,0,TRAY_Z-1],49.5,d.SHEET+2,target=n)]
    build("RampTray",p+paint(n,"#738184"))

def assembly(opened=False):
    source=d.read(ROOT/"scratch/cover_opts/studio_frame_b.json")
    fixed={"end_frame","sensor_fascia","roll_fixed"}
    moving={"carrier_group","thigh_group","thigh_group_R","shin_group","shin_group_R",
            "crank_group","crank_group_R","rod_group","rod_group_R"}
    p=[c for c in source if d.Path(c["params"]["path"]).stem in (fixed if opened else fixed|moving)]
    p += [ins(ROOT/"build/head_cradle.sc","StockNeck"),
          ins(HERE/"Pan.sc","FullPan"),ins(HERE/"RampTray.sc","BayTray")]
    if opened:
        p += [ins(HERE/"Boards.sc","ServiceView")]
    else:
        p += [ins(HERE/"CrownAft.sc","ContinuousCrown"),ins(HERE/"RampCover.sc","LidarCrown"),
              ins(ROOT/"scratch/belly/puck_h0.sc","Lidar",shift(SEAT-100))]
        for sign in (-1,1):
            m=d.place(CENTER,sign*PACK_Y)
            p += [ins(HERE/"Pack.sc",f"Pack{sign}",m),ins(HERE/"Receiver.sc",f"Receiver{sign}",m)]
    build("AftOpen" if opened else "AftStanding",p)

def snapshot(view):
    filename="AftOpen" if view=="open" else "AftStanding"
    args=["snapshot","--in",HERE/f"{filename}.sc","--out",HERE/f"preview_{view}.png",
          "--width",1000,"--height",810,"--no-grid","--no-axes","--quality","coarse"]
    if view=="top":
        args += ["--camera",json.dumps(dict(target=[-25,0,0],distance=2050,
                                             yaw=0,pitch=math.pi/2,fov=.30))]
    else:
        camera=CAMERAS[view] if view!="open" else dict(target=[15,0,32],distance=1460,
                                                       yaw=.52,pitch=.70,fov=.345)
        args += ["--camera",json.dumps(camera)]
    run(f"Ramp_{view}",*args)

def top_plate():
    im=Image.open(HERE/"preview_top.png")
    canvas=Image.new("RGB",(1000,885),"#f2f5f4")
    canvas.paste(im,(0,75))
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("DejaVuSans-Bold.ttf",31)
    draw.text((30,36),"Chassis D · plan",font=font,anchor="lm",fill="#26393d")
    canvas.save(ROOT/"renders/chassisD_top.png")

if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="shape":
        with ThreadPoolExecutor(3) as p:
            list(p.map(lambda f:f(),(loft_shape,rear_crown,bay_tray)))
    elif mode=="crown":
        loft_shape()
    elif mode=="tray":
        bay_tray()
    elif mode=="assembly":
        assembly(); assembly(True)
    elif mode=="studio":
        snapshot("quarter"); d.compose("quarter")
    elif mode=="finish":
        with ThreadPoolExecutor(3) as p:
            list(p.map(snapshot,("side","open","top")))
        d.compose("side"); d.open_plate(); top_plate()
