"""Integral rear crown cantilever and compact lidar mount."""
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import json
import math
import sys
import study as d
from study import (HERE,ROOT,WALL,R1,R2,R3,DECK,SEAT,SEAT_X,HALF,PACK_TOP,PACK_BASE,
                   PACK_Y,CAMERAS,build,run,rounded,box,cyl,cmd,paint,ins,shift)

FRAME_REAR_FACE=-132.45
TAIL=FRAME_REAR_FACE+R3
RAIL_HALF=32.5
CENTER=TAIL+WALL+R3+RAIL_HALF
CASE_REAR=CENTER-67.3
CASE_FRONT=CENTER+67.3
RAIL_REAR=CENTER-RAIL_HALF
TAIL_BOTTOM=43.5+1
COLOR="#687476"

def crown():
    n="CrownWithTail"
    pad=R1-math.sqrt(R1**2-(R1-WALL/2)**2)
    x0,x1=TAIL-pad,HALF+pad
    p=d.parameters()+d.arcs_sketch("ContinuousRollSection","YZ",x0,d.hull_curves())
    p += [cmd("solid.extrude",distance=x1-x0,operation="new",body_name=n,name="ContinuousBlank"),
          cmd("solid.fillet",body=n,faces=[[x0,0,0],[x1,0,0]],radius="Shoulder",
              name="AxialShoulders"),
          box("PartingAndEndFaces",[TAIL,-130,R3/2],[HALF,130,DECK],"intersect",n)]
    # The tangent undercut opens to the rear. Its quarter-circle terminates
    # inside the main tube so the fixed barrel remains behind the transition.
    a=-HALF
    b=a+R2
    z0=TAIL_BOTTOM
    p+=d.arcs_sketch("MotorCrownRelief","XZ",-130,[
        ("line",(x0-2,-z0),(a,-z0),None),
        ("ccw",(a,-z0),(b,-(z0-R2)),(a,-(z0-R2))),
        ("line",(b,-(z0-R2)),(b,15),None),
        ("line",(b,15),(x0-2,15),None),
        ("line",(x0-2,15),(x0-2,-z0),None),
    ])
    p+=[cmd("solid.extrude",distance=260,operation="cut",targets=[n],name="RollMotorClearance")]
    # The rear wall continues into the machined tongue. The cavity stops
    # ahead of its radius and is open to the same Z parting face as before.
    cavity_x=b+WALL
    p+=d.arcs_sketch("InnerRollSection","YZ",cavity_x,d.hull_curves(WALL))
    p+=[cmd("solid.extrude",distance=HALF-WALL-cavity_x,operation="new",body_name="CrownTool",
             name="CavityTool"),
        box("RoofThickness",[-110,-130,-10],[101,130,DECK-d.SHEET],"intersect","CrownTool"),
        cmd("solid.combine",target=n,tools=["CrownTool"],operation="cut")]
    # Small unmodeled connector leads leave the forward ends, into these
    # straight deck ports. The holes stay clear of the rear cantilever root.
    for y in (-PACK_Y,PACK_Y):
        p+=rounded(f"LeadPort{y}","XY",DECK-4,[CENTER+34,y-8],[CENTER+48,y+8],R2,6,
                   op="cut",target=n)
    build("OverhangCrown",p+paint(n,COLOR))

def receiver():
    n="OverhangReceiver"
    p=d.parameters()+rounded(n,"XY",DECK,[-RAIL_HALF,-23.5],[RAIL_HALF,23.5],
                            "DetailRadius",PACK_BASE-DECK)
    p+=[cmd("solid.fillet",body=n,faces=[[0,0,PACK_BASE]],radius="EdgeBreak",name="RailEdge")]
    for sy in (-1,1):
        y=sy*16.5
        p+=rounded(f"OpenRail{sy}","XY",PACK_BASE-2.5,[-35,y-2.5],[27,y+2.5],
                   R3,4,op="cut",target=n)
    build("OverhangReceiver",p+paint(n,"#283235"))

def collar():
    n="OpticalCollar"
    # Two R9 transitions join vertical cylindrical tangents. The upper
    # radius is the 45 mm base land plus its 0.8 mm break and 0.4 mm land.
    ra,rb=47.2,46.2
    za,zb=100,SEAT-R3
    c1=(-ra+R1,za)
    c2=(-rb-R1,zb)
    dx,dz=c2[0]-c1[0],zb-za
    theta=math.acos(-2*R1/math.hypot(dx,dz))-math.atan2(dz,dx)
    v=(math.cos(theta),-math.sin(theta))
    p1=(c1[0]-R1*v[0],c1[1]-R1*v[1])
    p2=(c2[0]+R1*v[0],c2[1]+R1*v[1])
    rz=[
        ("line",(-33,za),(-ra,za),None),
        ("cw",(-ra,za),p1,c1),
        ("line",p1,p2,None),
        ("ccw",p2,(-rb,zb),c2),
        ("ccw",(-rb,zb),(-(rb-R3),SEAT),(-(rb-R3),zb)),
        ("line",(-(rb-R3),SEAT),(-33,SEAT),None),
        ("line",(-33,SEAT),(-33,za),None),
    ]
    def at(p):
        return (SEAT_X-p[0],-p[1]) if p else None
    p=d.parameters()+d.arcs_sketch("TangentNeckHalfSection","XZ",0,
                                  [(op,at(p),at(q),at(c)) for op,p,q,c in rz])
    p+=[cmd("solid.revolve",axis={"origin":[SEAT_X,0,100],"dir":[0,0,1]},
            operation="new",body_name=n,name="AnnularNeckExtension")]
    for sx in (-1,1):
        for sy in (-1,1):
            q=41/math.sqrt(2)
            p.append(cyl("ThroughMount",[SEAT_X+q*sx,q*sy,99],1.7,SEAT-98,target=n))
    build("OpticalCollar",p+paint(n,"#e9e2d0"))

def service_boards():
    # Use the four previously located body PCBs. The previous raised
    # power tray leaves with the platform and has no assigned slot here.
    old=d.boards()
    pdn=("ComputerPower","SupplyPlate","PowerCap","LiftPowerTray")
    p=[]
    omit_sketch=False
    for c in old:
        item=c["params"]
        if c["command"]=="sketch.create":
            omit_sketch=item.get("name","").startswith(pdn)
        if omit_sketch:
            if c["command"]=="solid.extrude":
                omit_sketch=False
            continue
        if item.get("body_name","").startswith(pdn) or item.get("name","").startswith(
                ("ComputerPower","SupplyPlate","PowerCap","LiftPowerTray")):
            continue
        if any(name.startswith(pdn) for name in item.get("bodies",[])):
            continue
        p.append(c)
    build("OverhangBoards",p)

def assembly(opened=False):
    source=d.read(ROOT/"scratch/cover_opts/studio_frame_b.json")
    fixed={"end_frame","sensor_fascia","roll_fixed"}
    moving={"carrier_group","thigh_group","thigh_group_R","shin_group","shin_group_R",
            "crank_group","crank_group_R","rod_group","rod_group_R"}
    p=[c for c in source if d.Path(c["params"]["path"]).stem in (fixed if opened else fixed|moving)]
    p += [ins(ROOT/"build/head_cradle.sc","StockNeck"),ins(HERE/"Pan.sc","FullPan")]
    if opened:
        p += [ins(HERE/"OverhangBoards.sc","ServiceView")]
    else:
        p += [ins(HERE/"OverhangCrown.sc","PackCrown"),
              ins(HERE/"OpticalCollar.sc","Collar"),
              ins(ROOT/"scratch/belly/puck_h0.sc","Lidar",shift(SEAT-100))]
        for s in (-1,1):
            pos=d.place(CENTER,s*PACK_Y)
            p += [ins(HERE/"Pack.sc",f"ExposedPack{s}",pos),
                  ins(HERE/"OverhangReceiver.sc",f"Receiver{s}",pos)]
    build("OverhangOpen" if opened else "OverhangStanding",p)

def snapshot(view):
    filename="OverhangOpen" if view=="open" else "OverhangStanding"
    args=["snapshot","--in",HERE/f"{filename}.sc","--out",HERE/f"preview_{view}.png",
          "--width",1000,"--height",810,"--no-grid","--no-axes","--quality","coarse"]
    camera={**CAMERAS,
            "top":dict(target=[-25,0,0],distance=2050,yaw=0,pitch=math.pi/2,fov=.30),
            "open":dict(target=[0,0,18],distance=1460,yaw=.52,pitch=.70,fov=.345)}[view]
    run(f"Overhang_{view}",*args,"--camera",json.dumps(camera))

def supplementary():
    for view,title,note in (("top","Chassis D · plan",""),
                            ("open","Chassis D · service access","Body boards shown with crown removed")):
        canvas=Image.new("RGB",(1000,885),"#f2f5f4")
        canvas.paste(Image.open(HERE/f"preview_{view}.png"),(0,75))
        draw=ImageDraw.Draw(canvas)
        draw.text((30,36),title,font=ImageFont.truetype("DejaVuSans-Bold.ttf",31),
                  anchor="lm",fill="#26393d")
        if note:
            draw.text((965,40),note,font=ImageFont.truetype("DejaVuSans.ttf",17),
                      anchor="rm",fill="#52696e")
        canvas.save(ROOT/"renders"/f"chassisD_{view}.png")

if __name__=="__main__":
    if sys.argv[1]=="parts":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda f:f(),(crown,receiver,collar,service_boards)))
    elif sys.argv[1]=="assembly":
        assembly(); assembly(True)
    elif sys.argv[1]=="studio":
        snapshot("quarter"); d.compose("quarter")
    elif sys.argv[1]=="finish":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(snapshot,("side","top","open")))
        d.compose("side"); supplementary()
