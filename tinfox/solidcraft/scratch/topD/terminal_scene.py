"""Private installed scene and harness review image from the motor datums."""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from close_fixed import body, runs
from harness_images import headline
from motor_terminals import mate_solid
from study import HERE, ROOT, box, build, ins, read, run
from terminal_paths import rear_roll_release, routed_ports
from terminal_verify import cad
from working_views import capture


def installed():
    ports = routed_ports()
    fixed = {r.name:r for r in runs()[0]}
    trimmed = {"Path_Fixed"+leg+"Roll": rear_roll_release(fixed["Fixed"+leg+"Roll"],
               ports[leg+"Roll"][3])[0].tolist() for leg in ("RL","RR")}
    fixes = read(HERE/"CloseFixedOutlets.json")
    for i, c in enumerate(fixes):
        name = c["params"].get("name")
        if c["command"] == "sketch.create3d" and name in trimmed:
            end = next(j for j in range(i+1,len(fixes)) if fixes[j]["command"]=="sketch.finish")
            fixes[end-1]["params"]["points"][-1] = trimmed[name]
    build("TerminalFixedOutlets", fixes)
    src = body()
    for c in src:
        if c["params"].get("name") == "CloseFixedOutlets":
            c["params"]["path"] = str(HERE/"TerminalFixedOutlets.sc")
    build("TerminalInstalled", src)


def draw():
    cut_parts = []
    for i,(source,n) in enumerate((("CloseUpperWithLink","CrownWithTail"),
                                  ("CloseBayChannel","PrintBay"),("ClosePanLeadPass","ExtendedPan"))):
        label = "TerminalCut"+str(i)
        cutter = box("Cutaway",[-190,-145,-83],[150,-2.,131.],"cut",n)
        build(label,[cutter],HERE/(source+".sc"))
        cut_parts.append((source,label))
    replace = dict(cut_parts) | {"CloseFixedOutlets":"TerminalFixedOutlets"}
    p = []
    for c in body(door=False):
        key = c["params"].get("name","")
        if key in ("CloseBayLid","CloseRailCatches","CloseSplitSeals") or key.endswith(
                ("_shin","_rod","_crank")) or key.startswith("ExposedPack"):
            continue
        if key in replace:
            c["params"]["path"] = str(HERE/(replace[key]+".sc"))
        p.append(c)
    p += [ins(HERE/(v+".sc"),v) for v in ("TerminalCandidateTails","TerminalCandidateBows")]
    # Show the two front hip connector keep-ins. Both travel with the
    # carrier so their standing interference is enough to block release.
    fixed = routed_ports()
    mates = [c for i,port in enumerate(fixed["FLHip"][3]) for c in
             mate_solid("FrontHipMate"+str(i+1),port,"FL")]
    build("TerminalImageMates",mates)
    p += [ins(HERE/"TerminalImageMates.sc","FrontHipMates")]
    build("TerminalHarnessCutaway",p)
    capture("TerminalHarnessImage","TerminalHarnessCutaway",
            dict(target=[-5,0,-20],distance=1570,yaw=.58,pitch=.61,fov=.435),(1350,825))
    carrier = next(c for c in read(HERE/"PanStanding.json")
                   if c["params"].get("name")=="FL_carrier")["params"]["matrix"]
    _, rot, translation, _ = fixed["FLHip"]
    mount = np.column_stack((rot,translation)).ravel().tolist()
    build("TerminalHipDetail",[ins(ROOT/"build/carrier.sc","CarrierDetail",carrier),
                               ins(ROOT/"purchased/rs02_step.sc","MotorDetail",mount),
                               ins(HERE/"TerminalImageMates.sc","FrontHipMates")])
    run("TerminalHipDetailImage","snapshot","--in",HERE/"TerminalHipDetail.sc",
        "--out",HERE/"TerminalHipDetailImage.png","--width",330,"--height",174,
        "--no-grid","--no-axes","--quality","normal",
        "--body","Carrier:opacity=0.32,color=#667c81",
        "--camera",json.dumps(dict(target=[244,36,-20],distance=154,yaw=.52,pitch=.60,fov=.40)))
    output = Image.new("RGB",(1350,915),"#f2f5f4")
    headline(ImageDraw.Draw(output),"Chassis D · motor tail fit",
             "STEP port positions · revised front bends · hip connector clearance open")
    output.paste(Image.open(HERE/"TerminalHarnessImage.png"),(0,90))
    label=ImageDraw.Draw(output)
    label.rectangle((24,112,356,326),fill="#f2f5f4",outline="#b4c0c3")
    output.paste(Image.open(HERE/"TerminalHipDetailImage.png"),(25,113))
    label.text((35,296),"Hip mate envelope overlaps carrier",fill="#26393d",
               font=ImageFont.truetype("DejaVuSans.ttf",16))
    output.save(ROOT/"renders/chassisD_harness.png")


if __name__ == "__main__":
    if "draw" in sys.argv:
        draw()
    else:
        installed()
        cad()
