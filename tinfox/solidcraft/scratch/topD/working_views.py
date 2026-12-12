"""Native study assemblies and plates for the harness and boards."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFont
from study import HERE, ROOT, build, box, cmd, ins, run
import study as d


def existing():
    return d.read(HERE/"LiftedBayStanding.json")


def board_layer(filename,keys):
    source=d.read(HERE/"WorkingBoards.json")
    # Every board starts with its PCB box, followed by bodies belonging to it.
    p=[]
    keep=False
    starts=("Core","Logic","FrontBreakout","RearBreakout","ComputerPower")
    for c in source:
        v=c["params"]
        if c["command"]=="solid.box" and v.get("body_name") in starts:
            keep=v["body_name"] in keys
        if v.get("body_name")=="CoreSinkBase":
            keep="Core" in keys
        if v.get("body_name")=="ComputerPowerSpreader":
            keep="ComputerPower" in keys
        if keep:
            p.append(c)
    build(filename,p)


def parts():
    tasks=(
        ("WorkingCutPan","PanExtended","ExtendedPan",(-220,-140,-84),(220,-4,80)),
        ("WorkingCutCrown","LiftedCrown","CrownWithTail",(-160,-150,-10),(155,4,85)),
        ("WorkingCutBay","LiftedBayBody","RectangularBay",(-16,-106,40),(125,-26,155)))
    for dest,src,body,lo,hi in tasks:
        build(dest,[box("Cutaway",lo,hi,"cut",body)],HERE/f"{src}.sc")
    board_layer("WorkingUpperBoards",("Logic","ComputerPower"))
    board_layer("WorkingLowerBoards",("Core","FrontBreakout","RearBreakout"))


def assembly(kind):
    keep=[]
    for c in existing():
        p=c["params"]
        n=p.get("name","")
        if kind!="Final":
            if n in ("BayLid",):
                continue
            hidden = ("crank","rod","shin") if kind == "Harness" else (
                "carrier","thigh","crank","rod","shin")
            if n.endswith(hidden):
                continue
            if kind!="BoardsUpper" and n.startswith(("ExposedPack","Receiver")):
                continue
            if kind=="BoardsLower" and n=="BayBody":
                continue
            alt={"FullPan":"WorkingCutPan","PackCrown":"WorkingCutCrown","BayBody":"WorkingCutBay"}
            if n in alt:
                p["path"]=str(HERE/f"{alt[n]}.sc")
        keep.append(c)
    which={"BoardsUpper":"WorkingUpperBoards","BoardsLower":"WorkingLowerBoards",
           "Harness":"WorkingBoards","Final":"WorkingBoards"}[kind]
    keep += [ins(HERE/f"{which}.sc","CircuitBoards")]
    if kind in ("Harness","Final"):
        keep += [ins(HERE/f"{h}.sc",h) for h in ("WorkingHarnessFixed","WorkingHarnessRoll0")]
    build("Working"+kind,keep)


def capture(name, source, camera, size):
    run(name,"snapshot","--in",HERE/f"{source}.sc","--out",HERE/f"{name}.png",
        "--width",*size[:1],"--height",size[1],"--no-grid","--no-axes","--quality","coarse",
        "--camera",json.dumps(camera))


def panel(dest, title, rows, size):
    width,height=size
    out=Image.new("RGB",(width*len(rows),height+92),"#f2f5f4")
    dr=ImageDraw.Draw(out)
    f1=ImageFont.truetype("DejaVuSans-Bold.ttf",28)
    f2=ImageFont.truetype("DejaVuSans.ttf",19)
    dr.text((25,21),title,font=f1,fill="#26393d")
    for i,(name,label) in enumerate(rows):
        out.paste(Image.open(HERE/f"{name}.png"),(i*width,62))
        dr.text((i*width+24,height+69),label,font=f2,fill="#35484c")
    out.save(ROOT/"renders"/f"chassisD_{dest}.png")


def views():
    cam=dict(target=[10,0,25],distance=1300,yaw=.36,pitch=.66,fov=.34)
    upper=dict(target=[24,0,40],distance=1300,yaw=.36,pitch=.94,fov=.32)
    with ThreadPoolExecutor(3) as pool:
        jobs=[pool.submit(capture,"view_upper","WorkingBoardsUpper",upper,(900,720)),
              pool.submit(capture,"view_lower","WorkingBoardsLower",cam,(900,720)),
              pool.submit(capture,"view_harness","WorkingHarness",cam,(1250,875))]
        for j in jobs:
            j.result()
    panel("boards","Chassis D · boards in place",
          (("view_upper","Upper tube  Logic   ·   Raised front bay  pdn2"),
           ("view_lower","Middle tube  Motor core   ·   Lower pan  Front and rear breakouts")),(900,720))
    panel("harness","Chassis D · rejected harness route",
          (("view_harness","Front left  coral   ·   Front right  blue   ·   Rear left  gold   ·   Rear right  green"),),
          (1250,875))


if __name__=="__main__":
    if sys.argv[1]=="parts":
        parts()
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(assembly,("Final","BoardsUpper","BoardsLower","Harness")))
    else:
        views()
