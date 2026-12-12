"""Rounded-rectangle power bay on the established roll shell."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont

import overhang
import study as d
from study import HERE, ROOT, DECK, R1, R2, R3, WALL, CAMERAS
from study import box, build, cmd, cyl, ins, paint, rounded, run

NAME = "RectangularBay"
X0 = overhang.CASE_FRONT + d.FINGERS
X1 = d.SEAT_X - 48 - 2
HALF_WIDTH = d.PACK_Y + d.PACK_W / 2
XC = (X0 + X1) / 2
OUTER_CORNER = 2 * R1
APEX = 112
CROWN_R = 1400
BOTTOM = DECK - 2 * R2
SEAM = 98
FLOOR = DECK + WALL
PCB_Z = FLOOR + 5


def crowned_profile(name, base, offset=0):
    roof = name + "CrownTool"
    skin = f"{offset} mm"
    half = HALF_WIDTH - offset
    p = rounded(name, "XY", base, [X0+offset,-half], [X1-offset,half],
                f"2 * Shoulder - {skin}", f"BayApex - {base-2} mm")
    p += [cyl(roof, [X0-3,0,"BayApex - CrownRadius"],
              f"CrownRadius - {skin}", X1-X0+6, "X"),
          cmd("solid.combine", target=name, tools=[roof], operation="intersect"),
          cmd("solid.fillet", body=name, faces=[[XC,0,APEX-offset]],
              radius=f"Shoulder - {skin}", name=f"{name}ContinuousShoulder")]
    return p


def blank():
    p = d.parameters() + [cmd("parameters.add", name=k, expression=f"{v} mm")
                          for k, v in (("BayApex", APEX), ("CrownRadius", CROWN_R))]
    return p + crowned_profile(NAME,BOTTOM) + [
        cmd("solid.fillet", body=NAME, faces=[[XC,0,BOTTOM]],
            radius="DetailRadius", name="DeckRoot")]

LID_BOTTOM = SEAM + R3
POST_X = (X0 + 15.5, X1 - 15.5)
MOUNTS = [(x, y) for x in (19, 83) for y in (-63, 63)]
PORT = ([32, -7], [57, 7])
PDN = "PDN2"
LAYOUT = ROOT.parent.parent / "electronics/tools/out/pdn2/positions.csv"


def seat_tool():
    name = "RollCrownSeatTool"
    p = d.arcs_sketch("RollCrownMatingSection", "YZ", X0-2, d.hull_curves())
    return p + [cmd("solid.extrude", distance=X1-X0+4, operation="new",
                    body_name=name, name=name),
                box("DeckMatingLand", [X0-3,-130,-80], [X1+3,130,DECK],
                    "intersect", name),
                cmd("solid.combine", target=NAME, tools=[name], operation="cut")]


def lower_pocket(name):
    p = rounded(name, "XY", FLOOR, [X0+WALL,-HALF_WIDTH+WALL],
                [X1-WALL,HALF_WIDTH-WALL], OUTER_CORNER-WALL, SEAM-FLOOR+2)
    return p + [cmd("solid.fillet", body=name, faces=[[XC,0,FLOOR]],
                    radius="DetailRadius", name="PocketFloorCorners")]


def shell():
    void = "BayPocketTool"
    p = seat_tool()
    p += [box("BelowLidReveal", [X0-1,-100,BOTTOM-1], [X1+1,100,SEAM],
              "intersect", NAME)]
    p += lower_pocket(void) + [cmd("solid.combine", target=NAME, tools=[void], operation="cut")]
    for i, x in enumerate(POST_X):
        p += [cmd("solid.cylinder", name=f"LidThreadLand{i}", base=[x,0,FLOOR-.25],
                  radius=R2, height=SEAM-FLOOR+.25, axis="Z",
                  operation="join", targets=[NAME]),
              cyl(f"LidThreadPilot{i}", [x,0,SEAM-9], 1.25, 10, target=NAME)]
    for i, (x,y) in enumerate(MOUNTS):
        p += [cyl(f"CrownMount{i}", [x,y,DECK-1], 2.25, WALL+2, target=NAME)]
    p += rounded("HarnessPassage", "XY", DECK-1, PORT[0], PORT[1], R2, WALL+2,
                 op="cut", target=NAME)
    return p + paint(NAME, d.GRAPHITE)


def lid():
    p = [box("AboveLidReveal", [X0-1,-100,LID_BOTTOM], [X1+1,100,APEX+5],
             "intersect", NAME)]
    # An offset crown and R6 inner shoulder follow the 3 mm lid skin.
    void = "LidVoid"
    p += crowned_profile(void, LID_BOTTOM-2, WALL)
    p += [cmd("solid.combine", target=NAME, tools=[void], operation="cut")]
    for i,x in enumerate(POST_X):
        p += [cmd("solid.cylinder", name=f"LidClampPad{i}", base=[x,0,SEAM],
                  radius=R2, height=f"BayApex - {SEAM+2.5} mm", axis="Z",
                  operation="join", targets=[NAME]),
              cyl(f"LidM3Bore{i}", [x,0,LID_BOTTOM-1], 1.65,
                  f"BayApex - {LID_BOTTOM-6} mm", target=NAME),
              cyl(f"LidFlatSpotface{i}", [x,0,"BayApex - 3.05 mm"], 3.1, 7,
                  target=NAME)]
    return p + paint(NAME,d.LID)


def revised_crown():
    n = "CrownWithTail"
    p = rounded("BayHarnessTransfer", "XY", DECK-d.SHEET-1, PORT[0], PORT[1], R2,
                d.SHEET+2, op="cut", target=n)
    for i,(x,y) in enumerate(MOUNTS):
        p += [cyl(f"BayBoltPassage{i}", [x,y,DECK-d.SHEET-6], 2.25,
                  d.SHEET+7, target=n)]
    return p


def board():
    from csv import DictReader
    with LAYOUT.open() as source:
        parts = {r["ref"]:(float(r["x"]),float(r["y"])) for r in DictReader(source)}
    board_x = XC - 38
    top = PCB_Z + 1.6
    def xy(ref):
        u,v = parts[ref]
        return board_x+v, 71-u
    p = [box(PDN,[board_x,-71,PCB_Z],[board_x+76,71,top])]
    for i in range(1,7):
        x,y = xy(f"H_MOUNT_{i}")
        p += [cyl(f"BoardMount{i}", [x,y,PCB_Z-.1], 1.6, 1.8, target=PDN),
              cyl(f"BoardPost{i}", [x,y,FLOOR], 2.9, PCB_Z-FLOOR)]
        p += paint(f"BoardPost{i}", "#a4adb0")
    p += paint(PDN, "#32645b", "PLA")
    # Clearance proxies at the current PCB's published component centres.
    for ref, r, h in (("C_RAW_1",5,16),("C_RAW_2",5,16),("C_RAW_3",5,16),
                      ("C_RAW_4",5,16),("C_12V_B",4.1,25),("C_12V_C",4.1,25),
                      ("C_12V_D",4.1,17)):
        x,y = xy(ref)
        p += [cyl(ref,[x,y,top],r,h)] + paint(ref,"#263339","PLA")
        p += [cyl(ref+"Cap",[x,y,top+h],r-.5,.25)] + paint(ref+"Cap","#adb7b7")
    for ref, w, l, h, color in (
            ("L_BUCK",13.5,22,13,"#343f3e"),
            ("L_PD_1",7.5,7.5,5,"#343f3e"),("L_PD_2",7.5,7.5,5,"#343f3e"),
            ("J_LINK",11.5,17.5,11,"#d0aa71"),
            ("J_PDN_USBC_PD_1",8.8,6.5,3.5,"#a5b0b2"),
            ("J_PDN_USBC_PD_2",8.8,6.5,3.5,"#a5b0b2"),
            ("J_UMBILICAL_PDN_XT60",9.5,15.6,13,"#bd9350")):
        x,y = xy(ref)
        p += [box(ref,[x-w/2,y-l/2,top],[x+w/2,y+l/2,top+h])]
        p += paint(ref,color,"PLA")
    return p


def parts():
    jobs = (("RectBayBody", shell(), HERE/"RectBayBlank.sc"),
            ("RectBayLid", lid(), HERE/"RectBayBlank.sc"),
            ("RectBayCrown", revised_crown(), HERE/"OverhangCrown.sc"),
            ("RectBayPdn", board(), None))
    with ThreadPoolExecutor(4) as pool:
        future = [pool.submit(build, name, p, source) for name,p,source in jobs]
        for f in future:
            f.result()


def assembly(opened=False):
    p = d.read(HERE/"PanStanding.json")
    if opened:
        moving = ("carrier","thigh","crank","rod","shin")
        p = [c for c in p if not c["params"].get("name","").endswith(moving)]
    for c in p:
        if c["params"].get("name") == "PackCrown":
            c["params"]["path"] = str(HERE/"RectBayCrown.sc")
    p += [ins(HERE/"RectBayBody.sc","BayShell")]
    if opened:
        p += [ins(HERE/"RectBayPdn.sc","BayElectronics")]
    else:
        p += [ins(HERE/"RectBayLid.sc","BayLid")]
    build("RectBayOpen" if opened else "RectBayStanding",p)


def capture(view):
    camera = {**CAMERAS,
              "top":dict(target=[-25,0,0],distance=2050,yaw=0,pitch=math.pi/2,fov=.30),
              "open":dict(target=[47,0,64],distance=935,yaw=.28,pitch=1.04,fov=.33)}[view]
    source = "RectBayOpen" if view == "open" else "RectBayStanding"
    run(f"rectbay_{view}", "snapshot", "--in", HERE/f"{source}.sc",
        "--out", HERE/f"rectbay_{view}.png", "--width", 1000, "--height", 810,
        "--no-grid", "--no-axes", "--quality", "coarse", "--camera", json.dumps(camera))


def plate(view, publish=False):
    today = {"quarter":"studio", "side":"side"}.get(view)
    right = Image.open(HERE/f"rectbay_{view}.png")
    canvas = Image.new("RGB",(2000 if today else 1000,885),"#f2f5f4")
    if today:
        with Image.open(ROOT/"renders"/f"top_{today}.png") as ref:
            canvas.paste(ref.crop((0,75,1000,885)), (0,75))
    canvas.paste(right,(1000 if today else 0,75))
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf",31)
    if today:
        draw.text((30,36),"Today",font=title,anchor="lm",fill="#26393d")
        draw.line((999,0,999,884),fill="#aab8ba",width=2)
    draw.text((1030 if today else 30,36),
              "Chassis D" if today else {"open":"Chassis D · bay open","top":"Chassis D · plan"}[view],
              font=title,anchor="lm",fill="#26393d")
    if view == "open":
        detail = ImageFont.truetype("DejaVuSans.ttf",20)
        draw.text((967,38),"pdn2 · 76 × 142 mm",font=detail,anchor="rm",fill="#52696e")
    path = ROOT/"renders"/f"chassisD_{today or view}.png" if publish else HERE/f"RectBayReview_{view}.png"
    canvas.save(path)


def volume():
    lower, upper = "LowerClearVolume", "UpperClearVolume"
    p = lower_pocket(lower) + [
        box("LowerMeterLimit", [X0-1,-100,FLOOR-1], [X1+1,100,SEAM],
            "intersect", lower)]
    p += crowned_profile(upper,LID_BOTTOM-2,WALL) + [
        box("UpperMeterLimit", [X0-1,-100,LID_BOTTOM], [X1+1,100,APEX+1],
            "intersect", upper)]
    for name, bottom in ((lower,FLOOR),(upper,LID_BOTTOM)):
        for i,x in enumerate(POST_X):
            p += [cyl(f"{name}Lug{i}",[x,0,bottom-1],R2,APEX-bottom+2,target=name)]
    p += [cmd("inspect.measure",bodies=[lower,upper])]
    build("RectBayAir",p,HERE/"RectBayBlank.sc",keep=False,results=True)


def review():
    standing = HERE/"RectBayStanding.sc"
    build("RectBayCheckNames", [cmd("inspect.measure",names_only=True)],
          standing, keep=False, results=True)
    names = [b["name"] for b in
             json.loads((HERE/"RectBayCheckNames_out.json").read_text())[-1]["bodies"]]
    changed = [n for n in names if n.startswith("RectangularBay")]
    peers = [n for n in names if n not in changed]
    checks = [cmd("inspect.interference",bodies=changed,against=peers,budget_s=20),
              cmd("inspect.interference",bodies=changed,budget_s=8),
              cmd("inspect.measure",bodies=changed)]
    build("RectBayStandingClearance", checks, standing, keep=False, results=True)
    for label,source in (("RectBayBodyGate","RectBayBody"),("RectBayLidGate","RectBayLid")):
        run(label, "run", HERE/f"{source}.sc", "--param", "BayApex=113 mm", "--quiet",
            "--json-out", HERE/f"{label}.json")


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "blank":
        build("RectBayBlank", blank())
    elif action == "parts":
        parts()
    elif action == "assembly":
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(assembly,(False,True)))
    elif action == "preview":
        views = sys.argv[2:]
        with ThreadPoolExecutor(min(3,len(views))) as pool:
            list(pool.map(capture,views))
        for view in views:
            plate(view)
    elif action == "review":
        review()
    elif action == "volume":
        volume()
    elif action == "publish":
        for view in ("quarter","side","top","open"):
            plate(view, publish=True)
