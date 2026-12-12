"""SolidCraft cutaway views of the DFMA wiring study."""
from concurrent.futures import ThreadPoolExecutor
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from dfma_views import PART_ORDER, base, boards, extra, translation
from harness_crossings import crossings
from overhang_bounds import read_parts
from study import HERE, ROOT, box, build, ins, read
from working_views import capture


def assembly_view():
    tasks = (("HarnessLinkUpper","CrownWithTail"), ("HarnessLinkBay", "PrintBay"))
    for source, name in tasks:
        build("HarnessCut"+source, [box("Cutaway", [-150,-130,-5], [130,-2,130],
                                         "cut", name)], HERE/(source+".sc"))
    kin, _, _ = read_parts()
    q = {l:(0, 30, -60) for l in kin.legs}
    wire = [p for h in crossings(kin,q,kin.deltas(q)) for p in h.commands()]
    build("HarnessStandingCables", wire)
    skip = ("DfmaPan", "DfmaBay","DfmaBayLid","DfmaUpper","DfmaRack","DfmaBridge")
    c = [v for v in base(full=True, optics=True) if not v["params"].get("name","").endswith(
        ("shin","rod","crank"))]
    c += extra(k for k in PART_ORDER if k not in skip) + boards(("Front","Rear","Logic"))
    c += [ins(HERE/"HarnessBoardCore.sc","CircuitCore",translation(-5.5,0,0)),
          ins(HERE/"HarnessBoardPower.sc","CircuitPower")]
    c += [ins(HERE/(x+".sc"),x) for x in ("HarnessCutawayPan","HarnessCutHarnessLinkBay",
                                          "HarnessCutHarnessLinkUpper","HarnessLinkRack","HarnessPackBridge","HarnessBellyStubs",
                                          "HarnessStandingCables","HarnessLinkMates")]
    build("HarnessStandingView", c)
    capture("HarnessFullPreview","HarnessStandingView",
            dict(target=[-6,0,2],distance=1380,yaw=.59,pitch=.62,fov=.43),(1350,820))


def roll_view(job):
    pose, angle, kin, all_poses = job
    p = all_poses[pose]
    q = {l:kin.sc_values(l,(angle if l=="FL" else 0,p[l+"_hip"],p[l+"_knee"])) for l in kin.legs}
    t = kin.deltas(q)
    names = {n.split(":")[0]:o for o,n in kin.occ.items()}
    c = []
    for command in base(full=True):
        params = command["params"]
        key = params.get("name","")
        if not key.startswith("FL_") and key != "EndFrameFront":
            continue
        if key in names:
            frame = np.asarray(params.get("matrix",np.eye(4)[:3].ravel()),float).reshape(3,4)
            params["matrix"] = (t[names[key]] @ np.vstack((frame,[0,0,0,1])))[:3].ravel().tolist()
        c.append(command)
    c += [ins(HERE/"HarnessCutawayPan.sc","SectionedPan")]
    c += [cmd for h in crossings(kin,q,t) if h.leg=="FL" and h.joint=="roll" for cmd in h.commands()]
    tag = "HarnessPose"+pose+str(angle)
    build(tag,c)
    capture(tag+"View",tag,dict(target=[149,83,-20],distance=505,
                              yaw=2.80,pitch=.14,fov=.43),(512,380))
    return (pose,angle),tag+"View"


def compose():
    kin, all_poses, _ = read_parts()
    poses = ("Stand","Sit","Tuck")
    angles = (-62,0,62)
    with ThreadPoolExecutor(3) as workers:
        scenes = dict(workers.map(roll_view, [(p,a,kin,all_poses) for p in poses for a in angles]))
    width,height = 512,380
    im = Image.new("RGB",(width*3,80+3*(height+40)),"#f2f5f4")
    words = ImageDraw.Draw(im)
    headline(words,"Front-left roll crossing", "Split conductors in the fixed-length outward bow")
    small = ImageFont.truetype("DejaVuSans.ttf",20)
    for i,p in enumerate(poses):
        for j,a in enumerate(angles):
            x,y = j*width,80+i*(height+40)
            label = f"{p}, {a:+d}°" + (" · contact" if p == "Tuck" and a == 62 else "")
            words.text((x+20,y+8),label,font=small,fill="#374b50")
            im.paste(Image.open(HERE/(scenes[p,a]+".png")),(x,y+38))
    im.save(ROOT/"renders/chassisD_harness_roll.png")

    assembly_view()
    out = Image.new("RGB",(1350,910),"#f2f5f4")
    headline(ImageDraw.Draw(out),"Chassis D · harness fit study",
             "Breakout stubs and separate roll and pitch bows. Unconnected tails shown open.")
    out.paste(Image.open(HERE/"HarnessFullPreview.png"),(0,90))
    out.save(ROOT/"renders/chassisD_harness.png")


def headline(draw, title, definition):
    draw.text((24,14),title,font=ImageFont.truetype("DejaVuSans-Bold.ttf",30),fill="#26393d")
    draw.text((24,53),definition,font=ImageFont.truetype("DejaVuSans.ttf",19),fill="#4f666b")


if __name__ == "__main__":
    compose()
