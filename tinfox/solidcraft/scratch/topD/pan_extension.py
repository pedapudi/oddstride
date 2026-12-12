"""One SolidCraft pan, swept under fixed roll housings and relieved by the moving envelope."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import study as d
import overhang as installed
from study import HERE, ROOT, BELLY, HALF, R1, R2, R3, WALL, CAMERAS, build, run, cmd, box, paint

NOSE=132.45-R3
TAIL=-(176.9-R3)
POCKET_RIM=-46-R3
FLOOR_HALF=41.8
PAN="ExtendedPan"

def section(inset=0):
    # Same pair of R18 shoulder arcs and the original floor radius. Only
    # the floor width is set by the inward-rolled thigh and shin clearance.
    y_floor=FLOOR_HALF
    z_start=BELLY+25+5-8-6
    r=2*R1
    rf=R1+WALL
    c1=(y_floor+r,z_start)
    c2=(d.RIM-r,0)
    a=math.acos(-2*r/math.hypot(c2[0]-c1[0],z_start))-math.atan2(-z_start,c2[0]-c1[0])
    n=(math.cos(a),-math.sin(a))
    p=(c1[0]-(r+inset)*n[0],c1[1]-(r+inset)*n[1])
    q=(c2[0]+(r-inset)*n[0],c2[1]+(r-inset)*n[1])
    f=(y_floor-rf,BELLY+rf)
    right=[
        ("ccw",(f[0],BELLY+inset),(y_floor-inset,f[1]),f),
        ("line",(y_floor-inset,f[1]),(y_floor-inset,z_start),None),
        ("cw",(y_floor-inset,z_start),p,c1),
        ("line",p,q,None),
        ("ccw",q,(d.RIM-inset,0),c2),
        ("ccw",(d.RIM-inset,0),(d.YROLL,d.RROLL-inset),(d.YROLL,0)),
    ]
    def mirror(p): return (-p[0],p[1]) if p is not None else None
    left=[(t,mirror(b),mirror(a),mirror(c)) for t,a,b,c in reversed(right)]
    return [("line",(-f[0],BELLY+inset),(f[0],BELLY+inset),None)]+right+[
        ("line",(d.YROLL,d.RROLL-inset),(-d.YROLL,d.RROLL-inset),None)]+left

def shell_blank():
    pad=R1-math.sqrt(R1**2-(R1-WALL/2)**2)
    x0,x1=TAIL-pad,NOSE+pad
    p=d.parameters()+d.arcs_sketch("ExtendedMasterSection","YZ",x0,section())
    p += [cmd("solid.extrude",distance=x1-x0,operation="new",body_name=PAN,name="ShallowExtension"),
          cmd("solid.fillet",body=PAN,faces=[[x0,0,0],[x1,0,0]],radius="Shoulder",
              name="ContinuousAxialShoulders"),
          box("PartingPlane",[TAIL,-130,-80],[NOSE,130,-R3/2],"intersect",PAN)]
    return p

def motor_relief(side):
    # A straight negative-Z opening above each wing. Its R4.5 root
    # starts on the body side of the barrel face; no cutting reaches a hip.
    t=NOSE+4 if side>0 else -TAIL+4
    a=HALF
    b=a-R2
    def point(x,z): return (side*x,-z)
    p=[("line",point(b,5),point(b,POCKET_RIM+R2),None),
       ("cw" if side>0 else "ccw",point(b,POCKET_RIM+R2),point(a,POCKET_RIM),
        point(a,POCKET_RIM+R2)),
       ("line",point(a,POCKET_RIM),point(t,POCKET_RIM),None),
       ("line",point(t,POCKET_RIM),point(t,5),None),
       ("line",point(t,5),point(b,5),None)]
    return d.arcs_sketch(f"BarrelRelief{side}","XZ",-130,p)+[
        cmd("solid.extrude",distance=260,operation="cut",targets=[PAN],name="UnderBarrelStep")]

def front_relief(target=PAN, wall=0, prefix="Skin"):
    # A single oblique surface protects the rolled thigh above the toe.
    # Its upper land is inside the 107.40 mm swept support. The slope
    # satisfies the intermediate supports at −18 and −9; lower down,
    # the narrower YZ master already clears the shin.
    slope=.60
    x0,x1=12,39.5
    outer=d.RIM+R2
    inner=106.3
    derivative=1.5*(outer-inner)/(x1-x0)
    inset=wall*math.sqrt(1+slope*slope+derivative*derivative)
    p=[]
    for sign,tag in ((1,"Left"),(-1,"Right")):
        name=prefix+tag+"ShoulderTool"
        sections=[]
        for z,stamp in ((-80,"Lower"),(10,"Upper")):
            profile=name+stamp
            sections.append({"sketch":profile})
            y_out=outer+slope*(z+R3/2)-inset
            y_in=inner+slope*(z+R3/2)-inset
            points=[[x0,sign*y_out],[x0+(x1-x0)/3,sign*y_out],
                    [x1-(x1-x0)/3,sign*y_in],[x1,sign*y_in]]
            p += [cmd("sketch.create",plane="XY",offset=z,name=profile),
                  cmd("sketch.spline.control_knots",points=points,degree=3,
                      knots=[0,0,0,0,1,1,1,1]),
                  cmd("sketch.line",points=[points[-1],[NOSE+3,sign*y_in],
                     [NOSE+3,sign*145],[x0,sign*145],points[0]]),
                  cmd("sketch.finish")]
        p += [cmd("solid.loft",sections=sections,operation="new",body_name=name,name=name),
              cmd("solid.combine",target=target,tools=[name],operation="cut")]
    return p

def void(name,x0,x1,outline):
    p=d.arcs_sketch(name+"CrossSection","YZ",x0,outline)
    p += [cmd("solid.extrude",distance=x1-x0,operation="new",body_name=name,name=name)]
    return p

def solid():
    p=shell_blank()+motor_relief(-1)+motor_relief(1)+front_relief()
    build("PanExtensionOuter",p)
    hole=void("ClearCavity",TAIL+WALL,NOSE-WALL,section(WALL))
    hole+=front_relief("ClearCavity",WALL,"Liner")
    build("PanExtended",hole+[cmd("solid.combine",target=PAN,tools=["ClearCavity"],operation="cut")]
          +paint(PAN,d.PAN),HERE/"PanExtensionOuter.sc")
    build("PanExtensionVolume",hole+[cmd("solid.combine",target="ClearCavity",tools=[PAN],
                                          operation="intersect"),
                                     cmd("inspect.measure")],HERE/"PanExtensionOuter.sc",
          keep=False,results=True)
    p=[box("BaselineParting",[-99,-130,-80],[99,130,-R3/2],"intersect","RollShell")]
    p+=void("BaselineCavity",-HALF+WALL,HALF-WALL,d.hull_curves(WALL))
    p += [cmd("solid.combine",target="BaselineCavity",tools=["RollShell"],operation="intersect"),
          cmd("inspect.measure")]
    build("PanOriginalVolume",p,HERE/"ShellBlank.sc",keep=False,results=True)

def assemblies():
    for source,dest in (("OverhangStanding","PanStanding"),("OverhangOpen","PanOpen")):
        p=d.read(HERE/(source+".json"))
        for c in p:
            v=c["params"]
            if v["path"]==str(HERE/"Pan.sc"):
                v["path"]=str(HERE/"PanExtended.sc")
        build(dest,p)

def capture(view):
    file="PanOpen" if view=="open" else "PanStanding"
    camera={**CAMERAS,
            "open":dict(target=[0,0,16],distance=1470,yaw=.52,pitch=.72,fov=.345),
            "under":dict(target=[-8,0,-35],distance=2300,yaw=.42,pitch=-1.05,fov=.31)}[view]
    run(f"Pan_{view}","snapshot","--in",HERE/f"{file}.sc","--out",HERE/f"preview_{view}.png",
        "--width",1000,"--height",810,"--no-grid","--no-axes","--quality","coarse",
        "--camera",json.dumps(camera))

def panel(view,title):
    canvas=Image.new("RGB",(1000,885),"#f2f5f4")
    canvas.paste(Image.open(HERE/f"preview_{view}.png"),(0,75))
    p=ImageDraw.Draw(canvas)
    p.text((30,36),title,font=ImageFont.truetype("DejaVuSans-Bold.ttf",31),anchor="lm",fill="#26393d")
    canvas.save(ROOT/"renders"/f"chassisD_{view}.png")

if __name__=="__main__":
    task=sys.argv[1]
    if task=="part":
        solid()
    elif task=="assembly":
        assemblies()
    elif task=="studio":
        capture("quarter"); d.compose("quarter")
    elif task=="finish":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(capture,("side","open","under")))
        d.compose("side"); panel("open","Chassis D · service access"); panel("under","Chassis D · underside")
