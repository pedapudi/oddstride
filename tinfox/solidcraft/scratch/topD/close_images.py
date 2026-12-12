"""Native studio, harness and exploded renders for the follow-up."""
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

from close_fixed import REPLACEMENTS, body
from close_routes import routed_crossings
from dfma_views import CAMERAS, PART_ORDER, base, extra, translation
from harness_images import headline
from overhang_bounds import read_parts
from study import HERE, ROOT, box, build, ins
from working_views import capture


def studio():
    capture("CloseStudioImage","CloseInstalled",CAMERAS["quarter"],(1000,810))
    out=Image.new("RGB",(2000,885),"#f2f5f4")
    with Image.open(ROOT/"renders/top_studio.png") as p:
        out.paste(p.crop((0,75,1000,885)),(0,75))
    out.paste(Image.open(HERE/"CloseStudioImage.png"),(1000,75))
    label=ImageDraw.Draw(out)
    for x,n in ((30,"Today"),(1030,"Chassis D · service and harness study")):
        label.text((x,38),n,font=ImageFont.truetype("DejaVuSans-Bold.ttf",27),
                   fill="#26393d",anchor="lm")
    label.line((999,0,999,885),fill="#aab8ba",width=2)
    out.save(ROOT/"renders/chassisD_studio.png")


def harness():
    cut_specs=(("CloseUpperWithLink","CrownWithTail"),("CloseBayChannel","PrintBay"),
               ("ClosePanLeadPass","ExtendedPan"))
    substitutions={}
    for i,(part,n) in enumerate(cut_specs):
        dest="CloseImageSection"+str(i)
        build(dest,[box("ImageSection",[-190,-145,-83],[150,-2.,131.],
                        "cut",n)],HERE/(part+".sc"))
        substitutions[part]=dest
    skip=("CloseBayLid","CloseSplitSeals","CloseRailCatches")
    p=[]
    for c in body(door=False):
        spec=c["params"]
        key=spec.get("name","")
        if (key in skip or key.endswith(("_shin","_rod","_crank"))
                or key.startswith("ExposedPack")):
            continue
        if key in substitutions:
            spec["path"]=str(HERE/(substitutions[key]+".sc"))
        p.append(c)
    k,_,_=read_parts()
    q={l:(0.,30.,-60.) for l in k.legs}
    cmds=[p for c in routed_crossings(k,q,k.deltas(q)) for p in c.commands()]
    build("CloseImageBows",cmds)
    p += extra(["CloseImageBows"])
    if (HERE/"CloseNominalTails.sc").exists():
        p += extra(["CloseNominalTails"])
    build("CloseHarnessDrawing",p)
    capture("CloseHarnessImage","CloseHarnessDrawing",
            dict(target=[-5,0,-1],distance=1430,yaw=.58,pitch=.61,fov=.435),(1350,825))
    out=Image.new("RGB",(1350,915),"#f2f5f4")
    headline(ImageDraw.Draw(out),"Chassis D · harness fit",
             "Power-link corridor, lower roll bows and nominal motor tails")
    out.paste(Image.open(HERE/"CloseHarnessImage.png"),(0,90))
    out.save(ROOT/"renders/chassisD_harness.png")


def exploded():
    p=base(scatter=True)
    move={"DfmaHat":(0,0,25),"DfmaClosure":(0,0,-20),
          "DfmaBridge":(-19,0,83),"DfmaReceivers":(-19,0,129),
          "DfmaRack":(0,0,52),"DfmaUpper":(0,0,92),
          "DfmaBay":(18,0,67),"DfmaBayLid":(18,0,127),
          "DfmaHead":(57,0,34),"DfmaPan":(0,0,-95)}
    for n in PART_ORDER:
        k=REPLACEMENTS.get(n,n)
        p += [ins(HERE/(k+".sc"),k,translation(*move[n]))]
    for n,off in (("CloseAccessDoor",(0,52,92)),
                  ("CloseSplitSeals",(0,0,-43)),
                  ("CloseRailCatches",(-19,0,146))):
        p += [ins(HERE/(n+".sc"),n,translation(*off))]
    build("CloseExploded",p)
    cam=dict(target=[-4,0,49],distance=1690,yaw=.66,pitch=.46,fov=.47)
    capture("CloseExplodedImage","CloseExploded",cam,(1450,940))
    out=Image.new("RGB",(1450,1030),"#f2f5f4")
    headline(ImageDraw.Draw(out),"Chassis D · covers and load path",
             "Tan  folded aluminium    ·    Grey  ASA and PAHT-CF    ·    Dark  split seals")
    out.paste(Image.open(HERE/"CloseExplodedImage.png"),(0,90))
    out.save(ROOT/"renders/chassisD_exploded.png")


if __name__=="__main__":
    with ThreadPoolExecutor(3) as workers:
        list(workers.map(lambda fn: fn(),(studio,harness,exploded)))
