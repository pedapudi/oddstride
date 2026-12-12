"""Native studio, exploded-body and build-sequence views."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

from study import HERE,ROOT,build,cmd,ins,run,CAMERAS
import study as d
from dfma_body import PARTS, SENSOR_SEAT

NAMES={key:key for key,_,_ in PARTS}
PART_ORDER=tuple(key for key in NAMES)
CAM=dict(target=[-7,0,6],distance=1430,yaw=.57,pitch=.53,fov=.36)

def translation(x=0,y=0,z=0):
    return [1,0,0,x,0,1,0,y,0,0,1,z]

def base(full=False, packs=False, optics=False, scatter=False):
    result=[]
    for c in d.read(HERE/"PanStanding.json"):
        p=c["params"]
        n=p.get("name","")
        path=p.get("path","")
        if n.startswith("EndFrame"):
            p["path"]=str(HERE/"DfmaEndFrame.sc")
            if scatter:
                m=p.get("matrix",translation())
                m[3]+=(-67 if n.endswith("Rear") else 67)
                p["matrix"]=m
            result.append(c)
        elif n.startswith(("FL_","FR_","RL_","RR_")) and full:
            result.append(c)
        elif packs and n.startswith("ExposedPack"):
            result.append(c)
        elif optics and (n=="Lidar" or path.endswith("sensor_fascia.sc")):
            if n=="Lidar":
                p["matrix"]=translation(z=SENSOR_SEAT-100)
            result.append(c)
    return result

def extra(keys,offsets=None):
    return [ins(HERE/(n+".sc"),n,translation(*offsets[n]) if offsets and n in offsets else None)
            for n in keys]

def boards(keys=("Front","Rear","Core","Logic","Power")):
    return [ins(HERE/f"DfmaBoard{k}.sc",f"Circuit{k}") for k in keys]

def assembled(kind):
    if kind=="Studio":
        p=base(full=True,packs=True,optics=True)+extra(PART_ORDER)+boards()
    elif kind=="Exploded":
        offsets={
            "DfmaHat":(0,0,26),"DfmaClosure":(0,0,-17),
            "DfmaBridge":(-19,0,90),"DfmaReceivers":(-19,0,132),
            "DfmaRack":(0,0,53),"DfmaUpper":(0,0,99),
            "DfmaBay":(12,0,79),"DfmaBayLid":(12,0,132),
            "DfmaHead":(58,0,32),"DfmaPan":(0,0,-99)}
        p=base(scatter=True)+extra(PART_ORDER,offsets)
    elif kind=="Step1":
        p=base()+extra(("DfmaHat","DfmaClosure"))
    elif kind=="Step2":
        p=base(optics=True)+extra(("DfmaHat","DfmaClosure","DfmaBridge",
                                   "DfmaRack","DfmaHead","DfmaReceivers"))
    elif kind=="Step3":
        p=base()+extra(("DfmaHat","DfmaClosure","DfmaRack"))+boards()
        p += [ins(HERE/"DfmaBellyHarness.sc","FixedWireTrial")]
    elif kind=="Step4":
        p=base(packs=True,optics=True)+extra(PART_ORDER)
    elif kind=="BellyOpen":
        p=base()+extra(("DfmaHat","DfmaClosure","DfmaRack","DfmaUpper",
                       "DfmaHead","DfmaBridge"))+boards(("Front","Rear"))
        p += [ins(HERE/"DfmaBellyHarness.sc","FixedWireTrial")]
    else:
        raise ValueError(kind)
    build("DfmaScene"+kind,p)

def capture(label,key,cam,w,h):
    run(label,"snapshot","--in",HERE/f"DfmaScene{key}.sc","--out",HERE/f"{label}.png",
        "--width",w,"--height",h,"--no-grid","--no-axes","--quality","coarse",
        "--camera",json.dumps(cam))

def comparison(view,label):
    name={"quarter":"studio","side":"side"}[view]
    out=Image.new("RGB",(2000,885),"#f2f5f4")
    with Image.open(ROOT/"renders"/f"top_{name}.png") as ref:
        out.paste(ref.crop((0,75,1000,885)),(0,75))
    out.paste(Image.open(HERE/f"{label}.png"),(1000,75))
    dr=ImageDraw.Draw(out)
    font=ImageFont.truetype("DejaVuSans-Bold.ttf",28)
    for x,t in ((30,"Today"),(1030,"Chassis D · folded skeleton")):
        dr.text((x,36),t,font=font,anchor="lm",fill="#26393d")
    dr.line((999,0,999,885),fill="#aab8ba",width=2)
    out.save(ROOT/"renders"/f"chassisD_{name}.png")

def views():
    cap=[("DfmaStudio","Studio",CAMERAS["quarter"],1000,810),
         ("DfmaSide","Studio",CAMERAS["side"],1000,810),
         ("DfmaExploded","Exploded",dict(target=[-4,0,35],distance=1510,yaw=.64,pitch=.46,fov=.48),1400,1000)]
    for i in range(1,5):
        camera=CAM
        if i==3: camera={**CAM,"pitch":-.53,"target":[-3,0,-11]}
        cap.append((f"DfmaStep{i}",f"Step{i}",camera,550,445))
    cap.append(("DfmaAccess","BellyOpen",{**CAM,"pitch":-1.17,"target":[-4,0,-12]},1100,645))
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda j:capture(*j),cap))
    comparison("quarter","DfmaStudio")
    comparison("side","DfmaSide")
    b=Image.new("RGB",(1400,1106),"#f2f5f4")
    b.paste(Image.open(HERE/"DfmaExploded.png"),(0,73))
    g=ImageDraw.Draw(b)
    large=ImageFont.truetype("DejaVuSans-Bold.ttf",31)
    small=ImageFont.truetype("DejaVuSans.ttf",20)
    g.text((24,23),"Chassis D · exploded body",font=large,fill="#26393d")
    g.text((24,1076),"Silver  retained CNC frames     ·     Tan  cut and folded sheet     ·     Graphite  PETG-CF prints",
           font=small,fill="#26393d")
    b.save(ROOT/"renders/chassisD_exploded.png")
    out=Image.new("RGB",(2200,588),"#f2f5f4")
    d0=ImageDraw.Draw(out)
    d0.text((24,20),"Chassis D · assembly sequence",font=large,fill="#26393d")
    for i,label in enumerate(("Join the folded skeleton to the frames",
                              "Locate bridge, rack and sensor mount",
                              "Mount boards, then plug the loom",
                              "Close the covers and slide packs on")):
        x=550*i
        out.paste(Image.open(HERE/f"DfmaStep{i+1}.png"),(x,67))
        d0.text((x+20,535),label,font=small,fill="#26393d")
    out.save(ROOT/"renders/chassisD_assembly.png")

if __name__=="__main__":
    if sys.argv[1]=="assembly":
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(assembled,("Studio","Exploded","Step1","Step2","Step3","Step4","BellyOpen")))
    else:
        views()
