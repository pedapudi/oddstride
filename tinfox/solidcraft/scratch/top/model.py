"""Build and capture the private top-pack proposal with SolidCraft."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from layout import *
import os
import subprocess
import sys

SC = ROOT / "bin/sc"
TAG = "top_packs"
ENV = {**os.environ, "TINFOX_ASM_TAG": TAG, "SOLIDCRAFT_GPU": "software",
       "RAYON_NUM_THREADS": "2", "MESA_SHADER_CACHE_DISABLE": "true",
       "XDG_CACHE_HOME": str(HERE), "TMPDIR": str(HERE)}
DARK, IVORY, AL, ORANGE = "#3c4344", "#e9e2d0", "#9a9b98", "#c4622d"
CAMERAS = {
    "quarter": dict(target=[-14,0,-90], distance=2300, yaw=.68, pitch=.235, fov=.30),
    "side": dict(target=[-14,0,-90], distance=12000, yaw=0, pitch=0, fov=.055),
    "open": dict(target=[-9,0,1], distance=1250, yaw=.55, pitch=.80, fov=.285),
}
R1, R2, R3 = 9, 4.5, .8

def cmd(command, **params):
    return dict(command=command, params=params)

def run(label, *args, timeout=110):
    log_path = HERE / (label + ".log")
    with log_path.open("w") as log:
        p = subprocess.run([str(SC), *map(str,args)], cwd=ROOT, env=ENV,
                           stdout=log, stderr=log, timeout=timeout)
    if p.returncode:
        raise RuntimeError(label + ": " + log_path.read_text()[-2000:])

def script(name, commands, *, source=None, save=True, results=False):
    path = HERE / (name + ".json")
    path.write_text(json.dumps(dict(commands=commands), indent=1) + "\n")
    args = ["run", path, "--quiet"]
    if source:
        args += ["--in", source]
    if save:
        args += ["--save", HERE / (name + ".sc")]
    if results:
        args += ["--results", "--json-out", HERE / (name + "_out.json")]
    run(name, *args)

def box(name, lo, hi, op="new", body=None):
    args = dict(name=name, corner=list(lo), length=hi[0]-lo[0],
                width=hi[1]-lo[1], height=hi[2]-lo[2], operation=op)
    if op == "new":
        args["body_name"] = name
    else:
        args["targets"] = [body]
    return cmd("solid.box", **args)

def cyl(name, base, r, length, axis="Z", target=None):
    args = dict(name=name, base=base, radius=r, height=length, axis=axis)
    args.update(operation="cut", targets=[target]) if target else args.update(operation="new", body_name=name)
    return cmd("solid.cylinder", **args)

def paint(name, color, material="Aluminum"):
    return [cmd("material.assign", bodies=[name], material=material),
            cmd("appearance.assign", bodies=[name], color=color)]

def appearance(names, color):
    return cmd("appearance.assign", bodies=names, color=color)

def rounded(name, plane, offset, p0, p1, radius, depth, *, op="new", target=None):
    params = dict(distance=depth, operation=op, name=name)
    params.update(body_name=name) if target is None else params.update(targets=[target])
    return [cmd("sketch.create", plane=plane, offset=offset, name=name+"Profile"),
            cmd("sketch.rectangle.rounded", p0=p0, p1=p1, radius=radius),
            cmd("sketch.finish"), cmd("solid.extrude", **params)]

def capsule(name, x, r):
    return [cmd("sketch.create", plane="YZ", offset=x, name=name),
            cmd("sketch.line", points=[[-ROLL_Y,-r],[ROLL_Y,-r]]),
            cmd("sketch.arc.center_point", center=[ROLL_Y,0], start=[ROLL_Y,-r],
                end=[ROLL_Y,r], clockwise=False),
            cmd("sketch.line", points=[[ROLL_Y,r],[-ROLL_Y,r]]),
            cmd("sketch.arc.center_point", center=[-ROLL_Y,0], start=[-ROLL_Y,r],
                end=[-ROLL_Y,-r], clockwise=False), cmd("sketch.finish")]

def belly_master():
    # Round the unbroken axial loops before hollowing or splitting. Trimming the
    # last little arc at each open X end retains 1.5 mm radial edge stock.
    h = END_X + R1 - math.sqrt(R1**2 - (R1-WALL/2)**2)
    body = "Capsule"
    commands = [cmd("parameters.add", name="Shoulder", expression="8.999 mm")]
    commands += capsule("RollSection", -h, ROLL_R)
    commands += [cmd("solid.extrude", distance=2*h, operation="new", body_name=body, name="Blank"),
                 cmd("solid.fillet", body=body, faces=[[-h,0,0],[h,0,0]], radius="Shoulder", name="EndShoulders")]
    commands += capsule("ToolCavity", -h-1, ROLL_R-WALL)
    commands += [cmd("solid.extrude", distance=2*h+2, operation="cut", targets=[body], name="Hollow"),
                 box("OpenRims", [-END_X,-120,-51],[END_X,120,51],"intersect",body)]
    return commands

def belly_half(upper):
    name = "UpperCollar" if upper else "LowerPan"
    b = "Capsule"
    p = [box("HorizontalParting", [-END_X-1,-120,0 if upper else -51],
             [END_X+1,120,DECK_UNDER if upper else 0],"intersect",b)]
    for x0,x1 in [(-97,-79),(79,97)]:
        p += rounded(f"AirPort{x0}", "XZ", 99,[x0,-18],[x1,18],R2,21,op="cut",target=b)
    if not upper:
        # Existing floor screws use the center tongues. Open the ends of the
        # lower centerline only where the original frame feet take over.
        for sign in (-1,1):
            xs = sorted((sign*106,sign*145.45))
            p.append(box("FloorTongue", [xs[0],-24,-49.175],[xs[1],24,-46],"join",b))
            for u in (118,139):
                for y in (-14,14):
                    p.append(cyl("FrameFloor", [sign*u,y,-50],2.25,6,target=b))
    script(name, p+paint(b,DARK), source=HERE/"BellyMaster.sc")

def lid():
    name = "ServiceDeck"
    p = rounded(name,"XY",DECK_UNDER,[-112,-DECK_Y],[112,DECK_Y],R2,SHEET)
    # Finger paths open from opposite sides. At each lower button, the low
    # rail shoe sits inboard of the finger path on the edge of the slot.
    for sign in (-1,1):
        x = sign*16
        yr = sorted((sign*-32,sign*-105))
        p += rounded(f"ReleaseFinger{sign}", "XY", DECK_UNDER-1,[x-11,yr[0]],[x+11,yr[1]],
                     R2,SHEET+2,op="cut",target=name)
    for x,y in [(x,y) for x in (-104,0,104) for y in (-62,62)]:
        p.append(cyl("LidM4",[x,y,DECK_UNDER-1],2.25,SHEET+2,target=name))
    for sign in (-1,1):
        for y in (sign*(65-PACK_L/2),sign*(109-PACK_L/2)):
            for x in (sign*(PACK_X+PACK_H/2-81),sign*(PACK_X+PACK_H/2-91)):
                p.append(cyl("ReceiverM4",[x,y,DECK_UNDER-1],2.25,SHEET+2,target=name))
    return p+paint(name,IVORY)

def mounts():
    p = []
    for sx in (-1,1):
        for sy in (-1,1):
            n = f"FrameShoe_{sx}_{sy}"
            rx,ry = sorted([sx*113,sx*145.45]),sorted([sy*51,sy*94])
            p += rounded(n,"XY",ROLL_R,[rx[0],ry[0]],[rx[1],ry[1]],R2,SHEET)
            # Z-facing milled step reaches the end of the aluminum collar.
            rx2 = sorted([sx*116,sx*127])
            ry2 = sorted([sy*53,sy*92])
            p.append(box("ShoeStep",[rx2[0],ry2[0],DECK_UNDER],[rx2[1],ry2[1],ROLL_R+.1],"join",n))
            for y in (56,72,88):
                p.append(cyl("FrameM4",[sx*138.95,sy*y,ROLL_R-1],2.25,SHEET+2,target=n))
            p += paint(n,AL)
    # A forward sheet extension lifts the cradle foot off its original pad by
    # one sheet thickness. It shares both roots and adds a captive cable slot.
    n="ForwardExtension"
    p += rounded(n,"XY",42.8,[105,-36],[175.45,36],R2,SHEET)
    # The extension passes through the released center gate in the fixed
    # front frame and its rear tongue slips under the removable deck.
    p.append(box("ExtensionLap",[104,-37,DECK_UNDER],
                 [112.2,37,42.8+SHEET+1],"cut",n))
    for y in (-28,28):
        p.append(cyl("CradleM4",[160,y,41.8],2.25,SHEET+2,target=n))
    p += rounded("NeckFeed","XY",41.8,[153,-9],[167,9],R2,SHEET+2,op="cut",target=n)
    return p+paint(n,AL)

def receiver(sign):
    # Build in pack axes: pack width becomes Z, rail insertion is -local Y,
    # rail height becomes X. A straight Y-axis end mill opens the whole T-slot.
    n = "RailReceiver"
    lo, hi = 54.5, 118.0
    p = [box(n,[-33,lo,67.1],[33,hi,84.2])]
    shared = (lo-1,hi+1)
    p += [box("NeckOpening",[-19.5,shared[0],66],[19.5,shared[1],72.7],"cut",n),
          box("RailHead",[-23.75,shared[0],72.0],[23.75,shared[1],80.1],"cut",n),
          box("Shoe",[-46.2,lo,79.9],[-32,hi,95],"join",n)]
    # T-slot dimensions are CAD stand-ins with 0.5 mm flank and 0.6 mm
    # head-roof gaps. Terminal and latch cassette land is open to +local Y.
    for y in (65,109):
        for z in (81,91):
            p.append(cyl("FootTap",[-47,y,z],1.65,8,"X",n))
    return p+paint(n,DARK)

def boards():
    p = []
    def board(n, lo, hi, holes, axis="Z"):
        p.append(box(n,lo,hi))
        for h in holes:
            q=list(h); q["XYZ".index(axis)] -= .3
            p.append(cyl("BoardMount",q,1.6,2.2,axis,n))
        p.append(appearance([n],"#27644d"))
    def proxy(n,lo,hi,color="#779f82"):
        p.extend([box(n,lo,hi),appearance([n],color)])
    board("MotorCore",[-96,-65,CORE_Z],[20,65,CORE_Z+PCB],
          [(x,y,CORE_Z) for x,y in CORE_HOLES])
    proxy("CoreComponents",[-91,-60,CORE_Z+PCB],[14,60,CORE_TOP])
    proxy("CoreHeatsink",[-68.5,-29,CORE_Z-25],[-7.5,29,CORE_Z],AL)
    board("ControlLogic",[-23,-56,LOGIC_FACE],[87,56,LOGIC_TOP],
          [(*logic(u,v)[:2],LOGIC_FACE) for u,v in LOGIC_HOLES.values()])
    logic_plugs = positions("tools/out/logic/positions.csv", ("J_CAN_BUS","J_USBC","J_ORIN","J_UMBILICAL","F_ORIN"))
    for name,(u,v) in logic_plugs.items():
        x,y,_=logic(u,v)
        width,depth,height=(18.6,5,20) if name=="F_ORIN" else (8,8,10)
        q = [x-width/2,y-depth/2,LOGIC_FACE-height]
        proxy("Logic_"+name,q,[x+width/2,y+depth/2,LOGIC_FACE],ORANGE if name=="F_ORIN" else AL)
    for sign in (1,-1):
        n = "Front" if sign==1 else "Rear"
        p0=brk(sign,0,0)
        p1=brk(sign,91,69,PCB)
        board(n+"Breakout",p0,p1,[brk(sign,u,v) for u,v in BRK_HOLES])
        for i,(u,v) in enumerate(((32.08,19.15),(55.58,26.95),(79.08,26.95),
                    (32.08,34.25),(55.58,42.05),(79.08,42.05))):
            proxy(n+f"Fuse{i+1}",brk(sign,u-9.6,v-2,PCB),brk(sign,u+9.6,v+2,20.6),ORANGE)
        for i,u in enumerate((32.08,55.58,79.08)):
            for row,(a,b) in enumerate([(0.45,13.08),(55.92,68.55)]):
                name=n+f"Outlet{1+i+3*row}"
                proxy(name,brk(sign,u-7.6,a,PCB),brk(sign,u+7.9,b,PCB+14),"#d5ac54")
        # The three top link lugs are visibly distinct from blade fuses.
        for v in (11.5,34.5,57.5):
            p.append(cyl(n+"LinkLug", brk(sign,12.6,v,PCB),4,10))
    board("ComputerPower",pdn(0,0),pdn(142,76,PCB),[pdn(u,v) for u,v in PDN_HOLES.values()],"Y")
    for name,(u,v) in CAPS.items():
        p.append(cyl("PDNCap_"+name,pdn(u,v,PCB),4,CAP_HEIGHT,"Y"))
        p.append(appearance(["PDNCap_"+name],"#414c4c"))
    x,y,z = pdn(57.65,55.7,PCB)
    proxy("SupplyPlate",[x-29.2,y,z-18.4],[x+29.2,y+14.9,z+18.4],AL)
    proxy("ThermalPad",[x-29.2,y+14.9,z-18.4],[x+29.2,y+15.4,z+18.4],"#6a8494")
    return p

def cooling():
    n="FinnedSpreader"
    y=PDN_Y+PCB+15.4
    p=[box(n,[-79,y,-15],[16,y+4,33])]
    for k in range(14):
        z=-15+k*3.5
        tip = min(y+18.5, ROLL_Y+math.sqrt((ROLL_R-WALL-1)**2-(z+1)**2))
        p.append(box("Fin",[-79,y+3.95,z],[16,tip,z+1],"join",n))
    # Fan axis X; central air opening and four through-holes.
    f="AxialFan"
    p+=rounded(f,"YZ",74,[69,-20],[109,20],R2,10)
    p.append(cyl("FanClear", [73,89,0],17,12,"X",f))
    for y in (73,105):
        for z in (-16,16):
            p.append(cyl("FanM3",[73,y,z],1.65,12,"X",f))
    return p+paint(n,AL)+paint(f,DARK,"PLA")

def neck():
    # Retain the proven tangent cone/arm and fascia geometry. Move its tower
    # seat by adjusting the original parameters and raise only its root plane.
    raw=json.loads((ROOT/"params.json").read_text())
    commands=[cmd("parameters.add",name=n,expression=v) for n,v in raw.items() if not n.startswith("_")]
    commands += read(ROOT/"parts/head_cradle.json")
    delta = SEAT-100
    edits={"hd_lz":f"{SEAT} mm","hd_ptz":f"{96+delta} mm",
           "hd_m3seat":f"{95+delta} mm"}
    for c in commands:
        p=c["params"]
        if c["command"]=="parameters.add" and p["name"] in edits:
            p["expression"]=edits[p["name"]]
    # Transform the proven cradle upward by the thickness of the extension.
    # The fascia land receives the same assembly offset in the preview.
    for c in commands:
        p=c["params"]
        if c["command"]=="parameters.add" and p["name"] in ("hd_lz","hd_ptz","hd_m3seat"):
            p["expression"]=f"({p['expression']}) - {SHEET} mm"
    return commands

def ins(path,name=None,matrix=None):
    args=dict(path=str(path))
    if name: args["name"]=name
    if matrix: args["matrix"]=matrix
    return cmd("component.insert_design", **args)

def shift(z):
    return [1,0,0,0,0,1,0,0,0,0,1,z]

def pack_matrix(sign):
    return [0,0,-sign,sign*(PACK_X+PACK_H/2),
            0,sign,0,-sign*PACK_L/2,
            1,0,0,PACK_BOTTOM+PACK_W/2]

def placements(open_view=False, with_boards=True):
    reference=read(ROOT/"scratch/cover_opts/studio_frame_b.json")
    keep={"end_frame","sensor_fascia","roll_fixed","carrier_group",
          "thigh_group","thigh_group_R","crank_group","crank_group_R",
          "rod_group","rod_group_R","shin_group","shin_group_R"}
    p=[]
    for c in reference:
        item=c["params"]
        part=Path(item["path"]).stem
        if part not in keep: continue
        if open_view and part not in {"end_frame","roll_fixed"}: continue
        if part=="sensor_fascia":
            item["matrix"]=shift(SHEET)
        p.append(c)
    p += [ins(HERE/"LowerPan.sc","LowerPan"),ins(HERE/"FrameMounts.sc","Mounts")]
    if with_boards:
        e = "ServiceElectronics.sc" if open_view else "Electronics.sc"
        p += [ins(HERE/e,"Electronics"),ins(HERE/"Cooling.sc","AirPath")]
    if not open_view:
        p += [ins(HERE/"UpperCollar.sc","UpperCollar"),ins(HERE/"ServiceDeck.sc","Lid"),
              ins(HERE/"Neck.sc","Neck",shift(SHEET)),
              ins(ROOT/"scratch/belly/puck_h0.sc","Lidar",shift(SEAT-100))]
        for sign,name in [(-1,"Rear"),(1,"Front")]:
            m=pack_matrix(sign)
            p += [ins(ROOT/"build/m18_pack.sc",name+"Pack",m),ins(HERE/"Receiver.sc",name+"Receiver",m)]
    return p

def build():
    tasks = {"BellyMaster":belly_master(), "ServiceDeck":lid(), "FrameMounts":mounts(),
             "Receiver":receiver(1), "Electronics":boards(), "Cooling":cooling(),"Neck":neck()}
    failures=[]
    with ThreadPoolExecutor(3) as pool:
        futures={n:pool.submit(script,n,p) for n,p in tasks.items()}
        for n,f in futures.items():
            try: f.result()
            except Exception as e: failures.append(str(e))
    if failures: raise RuntimeError("\n".join(failures))
    belly_half(False)
    belly_half(True)

def assemble():
    script("standing_"+TAG,placements())
    script("open_"+TAG,placements(open_view=True))

def capture(view):
    path=HERE/(("open_" if view=="open" else "standing_")+TAG+".sc")
    run(view,"snapshot","--in",path,"--out",HERE/(view+".png"),"--width",1000,
        "--height",810,"--camera",json.dumps(CAMERAS[view]),"--no-grid","--no-axes",
        "--quality","coarse")

if __name__=="__main__":
    action=sys.argv[1]
    if action=="build": build()
    elif action=="finish":
        script("FrameMounts",mounts())
        script("Receiver",receiver(1))
        script("Electronics",boards())
        logic_names=["ControlLogic"]+[p["params"]["body_name"] for p in boards()
                     if p["params"].get("body_name","").startswith("Logic_")]
        script("ServiceElectronics",[cmd("solid.move",bodies=logic_names,
                                         origin=[87,0,LOGIC_TOP],axis=[0,1,0],angle=52,
                                         translate=[16,0,8])],source=HERE/"Electronics.sc")
        assemble()
    elif action=="assemble": assemble()
    elif action=="render":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(capture,sys.argv[2:] or CAMERAS))
