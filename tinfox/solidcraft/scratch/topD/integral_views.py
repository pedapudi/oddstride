"""Private assembly and views of the integral bay and sensor head."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont
import study as d
from study import HERE, ROOT, CAMERAS, box, build, cmd, cyl, ins, paint, run
from pan_extension import NOSE, TAIL
import integral_head as h

OUTLET_Y, OUTLET_Z = 20, -57.6
OUTLET_R, PACKED_POWER_R = 8.5,4.59


def pan():
    n="ExtendedPan"
    p=[]
    for sx,x in ((1,NOSE),(-1,TAIL)):
        for sy in (-1,1):
            a=x-5 if sx>0 else x-1
            p += [cyl(f"Transit{sx}_{sy}",[a,sy*OUTLET_Y,OUTLET_Z],
                      OUTLET_R,6,"X",target=n)]
    build("IntegratedPan",p+paint(n,h.GRAPHITE),HERE/"PanExtended.sc")


def grommets():
    p=[]
    for sx,x in ((1,NOSE),(-1,TAIL)):
        for sy in (-1,1):
            n=f"Transit_{sx}_{sy}"
            a=x-3 if sx>0 else x-.6
            p += [cyl(n,[a,sy*OUTLET_Y,OUTLET_Z],OUTLET_R,3.6,"X"),
                  cmd("solid.cylinder",name=f"{n}Lip",base=[x-.15 if sx>0 else x-.6,sy*OUTLET_Y,OUTLET_Z],
                      radius=9.15,height=.75,axis="X",operation="join",targets=[n]),
                  cyl(f"{n}Cable",[x-4,sy*OUTLET_Y,OUTLET_Z],PACKED_POWER_R,8,"X",target=n)]
            p += paint(n,"#353e3f","PLA")
    build("IntegratedTransits",p)


def scene(kind):
    p=[]
    for c in d.read(HERE/"WorkingFinal.json"):
        v=c["params"]
        n=v.get("name","")
        if n in ("StockNeck","Collar","BayShell","BayBody","BayLid","WorkingHarnessFixed"):
            continue
        if v.get("path","").endswith("sensor_fascia.sc"):
            continue
        if n=="WorkingHarnessRoll0" and kind not in ("Final","Harness"):
            continue
        if n=="Lidar":
            v["matrix"]=[1,0,0,h.LIDAR_X-165,0,1,0,0,0,0,1,h.SEAT-100]
        if n=="FullPan":
            v["path"]=str(HERE/("IntegralCutPan.sc" if kind=="Harness" else "IntegratedPan.sc"))
        if n=="PackCrown":
            v["path"]=str(HERE/("IntegralCutCrown.sc" if kind=="Harness" else "IntegratedCrown.sc"))
        if n.startswith("Receiver"):
            v["path"]=str(HERE/"IntegralReceiver.sc")
        if n=="CircuitBoards" and kind not in ("Final","Open","Harness"):
            continue
        if kind in ("Open","Front") and n.endswith(("crank","rod","shin")):
            continue
        p.append(c)
    shell="IntegralOpenHead.sc" if kind=="Open" else "IntegratedHead.sc"
    p += [ins(HERE/shell,"IntegralShell"),
          ins(HERE/"IntegratedSensors.sc","CameraPackage"),
          ins(HERE/"IntegratedHatch.sc","HeadHatch"),
          ins(HERE/"IntegratedTransits.sc","CableTransits")]
    if kind not in ("Open","Harness"):
        p += [ins(HERE/"IntegratedHeadLid.sc","IntegralLid")]
    if kind in ("Final","Open","Harness") and (HERE/"IntegratedWiring.sc").exists():
        p += [ins(HERE/"IntegratedWiring.sc","SensorWiring")]
    if kind in ("Final","Harness"):
        harness=HERE/"IntegratedMotorTrial.sc"
        p += [ins(harness if harness.exists() else HERE/"WorkingHarnessFixed.sc","MotorHarness")]
    p += [cmd("appearance.assign",bodies=["EndFrame","EndFrame (EndFrameFront:2)"],color=h.GRAPHITE)]
    build("Integral"+kind,p)


def parts():
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda f:f(),(pan,grommets)))
    build("IntegralReceiver",paint("OverhangReceiver",h.GRAPHITE),HERE/"OverhangReceiver.sc")
    cut = (("IntegralCutPan","IntegratedPan","ExtendedPan",[-195,-127,-79],[150,-5,55]),
           ("IntegralCutCrown","IntegratedCrown","CrownWithTail",[-151,-130,-5],[144,5,90]))
    for name,src,n,lo,hi in cut:
        build(name,[box("NearSideCut",lo,hi,"cut",n)],HERE/f"{src}.sc")


def capture(view):
    cams={**CAMERAS,
          "open":dict(target=[105,0,85],distance=1000,yaw=.33,pitch=.94,fov=.34),
          "front":dict(target=[205,0,100],distance=900,yaw=-math.pi/2+.10,pitch=.12,fov=.30),
          "harness":dict(target=[13,0,28],distance=1700,yaw=.42,pitch=.70,fov=.32)}
    src={"quarter":"Standing","side":"Standing","open":"Open","front":"Front","harness":"Harness"}[view]
    run(f"integral_{view}","snapshot","--in",HERE/f"Integral{src}.sc","--out",HERE/f"integral_{view}.png",
        "--width",1000,"--height",810,"--no-grid","--no-axes","--quality","coarse",
        "--camera",json.dumps(cams[view]))


def compose(view,publish=False):
    today={"quarter":"studio","side":"side"}.get(view)
    canvas=Image.new("RGB",(2000 if today else 1000,885),"#f2f5f4")
    if today:
        with Image.open(ROOT/"renders"/f"top_{today}.png") as ref:
            canvas.paste(ref.crop((0,75,1000,885)),(0,75))
    canvas.paste(Image.open(HERE/f"integral_{view}.png"),(1000 if today else 0,75))
    dr=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("DejaVuSans-Bold.ttf",28)
    if today:
        dr.text((30,36),"Today",font=font,anchor="lm",fill="#26393d")
        dr.line((999,0,999,885),fill="#aab8ba",width=2)
    title={"front":"Chassis D · sensor face","open":"Chassis D · lid off and head sectioned",
           "harness":"Chassis D · motor routing trial"}.get(view,"Chassis D")
    dr.text((1030 if today else 30,36),title,font=font,anchor="lm",fill="#26393d")
    root=ROOT/"renders" if publish else HERE
    canvas.save(root/f"chassisD_{today or view}.png")


if __name__=="__main__":
    task=sys.argv[1]
    if task=="parts":
        parts()
    elif task=="assembly":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(scene,sys.argv[2:]))
    elif task=="render":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(capture,sys.argv[2:]))
        for view in sys.argv[2:]:
            compose(view,True)
    elif task=="section":
        build("IntegralOpenHead",[box("PresentationSection",[114,42,113],
              [237,101,h.SEAT+5],"cut",h.NAME)],HERE/"IntegratedHead.sc")
        scene("Open")
    elif task=="review":
        capture("quarter")
        compose("quarter")
