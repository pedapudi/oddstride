from port_layout import *
from installed import installation
from port_routes import harness,crossing_factory,PALETTE
from fixed_design import fixed_design
from study import box,paint
from PIL import Image, ImageDraw, ImageFont
import time
import aft_clearance as aft

def model():
    kin=aft.sources()[0]["Kin"](json.loads((HERE/"AftScene.json").read_text()))
    tails,_,issues=harness(kin)
    if issues:raise ValueError(issues)
    q={l:(0,30,-60) for l in LEGS}
    from terminal_paths import Helix
    from dataclasses import replace
    commands=[]
    for t in tails:
        if any(isinstance(s,Helix) or hasattr(s,"radius_2d") for s in t.sections):
            for i,s in enumerate(t.sections):
                sections=[s]
                if isinstance(s,Helix) or hasattr(s,"radius_2d"):
                    # CAD display chords of the analytical helix, with a
                    # maximum 0.025 mm sagitta. The sweep retains the helix.
                    steps=max(2,math.ceil(s.length/math.sqrt(8*.025*s.radius)))
                    points=s.sample(steps);sections=list(zip(points,points[1:]))
                for j,v in enumerate(sections):
                    commands+=replace(t,name=t.name+f"Span{i}_{j}",sections=(v,)).commands()
        else:commands+=t.commands()
    make("MotorTails",commands)
    make("MovingBows",[c for b in crossing_factory(kin,q,kin.deltas(q)) for c in b.commands()])
    fixed,motors,_,_=fixed_design()
    make("BreakoutWires",[ins(DIR/(n+".sc"),n) for n in fixed]+
        [c for key,m in motors.items() for c in m.commands("Boot"+key)])
    make("SplitGlands",[ins((DIR/(leg+h+"GlandClear.sc")) if (DIR/(leg+h+"GlandClear.sc")).exists() else (DIR/(leg+h+"Gland.sc")) if (DIR/(leg+h+"Gland.sc")).exists() else
                            HERE/("CloseSeal"+leg+h+".sc"),leg+h) for leg in LEGS for h in ("Top","Bottom")])
    plugs=[]
    for label,(_,r,t,ports) in layout().items():
        for i,p in enumerate(ports):
            # The last knee uses one plug. The second port remains accessible.
            if label.endswith("Knee") and p.outward[2]>0:continue
            n=label+str(i+1)+"Plug"
            right_angle=(label=="FRRoll" or (label[0]=="F" and (label.endswith("Knee") or (label.endswith("Roll") and p.outward[2]>0))) or (label[0]=="R" and label.endswith("Hip") and p.outward[2]>0))
            depth=11.8 if right_angle else MATE_DEPTH
            thickness=4.2 if right_angle else MATE_THICKNESS
            plugs += [cmd("sketch.create",name=n+"Section",plane=dict(origin=p.mouth.tolist(),
                        x_dir=p.tangent.tolist(),y_dir=p.axial.tolist())),
                cmd("sketch.rectangle.rounded",p0=[-MATE_WIDTH/2,-thickness/2],
                    p1=[MATE_WIDTH/2,thickness/2],radius=.6),cmd("sketch.finish"),
                cmd("solid.extrude",distance=depth,body_name=n,operation="new"),*paint(n,"#3e4649","PLA")]
    make("MotorPlugs",plugs)
    replace={"CloseFixedOutlets":"BreakoutWires","CloseSplitSeals":"SplitGlands",
             "CloseUpperWithLink":"PortCrown","ClosePanLeadPass":"PortPan","CloseRack":"PortRack"}
    for source,stem in list(replace.items()):
        if (DIR/(stem+"Clear.sc")).exists():replace[source]=stem+"Clear"
    if (DIR/"PortPowerLink.sc").exists():replace["ClosePowerLink"]="PortPowerLink"
    if (DIR/"PortBayClear.sc").exists():replace["CloseBayChannel"]="PortBayClear"
    for leg in LEGS:
        for role,(group,motor,src) in ROLE.items():
            if leg[1]=="R" and role=="Knee":src+="_R"
            frame=placed_frame(leg,role); _,r,t,_=layout()[leg+role]
            mount=np.linalg.inv(frame)@np.vstack((np.column_stack((r,t)),[0.,0.,0.,1.]))
            recipe=read(ROOT/"assemblies"/(src+".json"))
            for c in recipe:
                p=c["params"]; stem=Path(p["path"]).stem
                if p.get("name")==motor:
                    p["path"]=str(VENDOR);p["matrix"]=mount[:3,:].ravel().tolist()
                elif stem.startswith("thigh_inner") or stem=="carrier":
                    p["path"]=str(DIR/(leg+role+"Support.sc"))
                elif leg+role=="FRRoll" and stem=="roll_housing":
                    p["path"]=str(DIR/"FRRollHousing.sc")
                elif leg+role=="FRRoll" and stem=="roll_retainer":
                    rclock=turn_x(face_clock(layout(False)["FRRoll"][3]))
                    p["matrix"]=np.column_stack((rclock,np.zeros(3))).ravel().tolist()
            name=leg+role+"Module";make(name,recipe);replace[leg+"_"+group]=name
    src=read(HERE/"TerminalInstalled.json")
    for c in src:
        n=c["params"].get("name")
        if n in replace:c["params"]["path"]=str(DIR/(replace[n]+".sc"))
    extra=[ins(DIR/(n+".sc"),n) for n in ("MotorTails","MovingBows","MotorPlugs")]
    make("Installed",src+extra)
    cut=[]
    for c in src:
        n=c["params"].get("name","")
        if n.startswith("ExposedPack") or n in ("CloseSplitSeals","CloseBayLid","CloseRailCatches","CloseAccessDoor") or n.endswith(("_shin","_rod","_crank")):continue
        if n in ("ClosePanLeadPass","CloseUpperWithLink","CloseBayChannel"):
            name="Image"+n
            target={"ClosePanLeadPass":"MachinedPan","CloseUpperWithLink":"CrownWithTail","CloseBayChannel":"PrintBay"}[n]
            make(name,[box("Cutaway",[-190,-150,-83],[150,-2,130],"cut",target)],Path(c["params"]["path"]))
            c["params"]["path"]=str(DIR/(name+".sc"))
        cut.append(c)
    make("Cutaway",cut+extra)

def render():
    cam=dict(target=[-2,0,-13],distance=1580,yaw=.55,pitch=.67,fov=.435)
    study.run("port_harness/HarnessView","snapshot","--in",DIR/"Cutaway.sc","--out",DIR/"HarnessView.png",
              "--width",1400,"--height",820,"--no-grid","--no-axes","--quality","normal","--camera",json.dumps(cam))
    # Show the three port positions at one hip without the housing in
    # front of them. All wire paths remain in installed coordinates.
    focus=[]
    for role in ROLE:
        _,r,t,_=layout()["FL"+role]
        focus.append(cmd("component.insert_design",path=str(VENDOR),name="Left"+role,
                         matrix=np.column_stack((r,t)).ravel().tolist()))
    for group in ("MotorTails","MovingBows","MotorPlugs"):
        include=False
        for c in read(DIR/(group+".json")):
            if c["command"] in ("sketch.create","sketch.create3d"):
                include="FL" in c["params"]["name"]
            if include:focus.append(c)
    focus += [ins(DIR/("FixedFL"+role+".sc"),"FixedFL"+role) for role in ROLE]
    make("PortDetail",focus)
    detail_cam=dict(target=[174.,63.,-12.],distance=435.,yaw=-.85,pitch=-.56,fov=.50)
    study.run("port_harness/PortDetailView","snapshot","--in",DIR/"PortDetail.sc","--out",DIR/"PortDetailView.png",
              "--width",720,"--height",600,"--no-grid","--no-axes","--quality","normal","--camera",json.dumps(detail_cam))
    canvas=Image.new("RGB",(1650,800),"#f1f5f4");draw=ImageDraw.Draw(canvas)
    draw.text((24,13),"Chassis D motor harness",font=ImageFont.truetype("DejaVuSans-Bold.ttf",28),fill="#24363b")
    draw.text((25,51),"Standing cutaway   ·   STEP-clocked motor ports and independent power leads   ·   clearance study",
              font=ImageFont.truetype("DejaVuSans.ttf",17),fill="#435c62")
    with Image.open(DIR/"HarnessView.png") as img:
        canvas.paste(img.crop((205,74,1160,820)).resize((930,726)),(0,74))
    with Image.open(DIR/"PortDetailView.png") as img:canvas.paste(img,(930,134))
    draw.text((954,91),"Front-left motor ports",font=ImageFont.truetype("DejaVuSans-Bold.ttf",23),fill="#24363b")
    draw.text((954,751),"Roll, hip pitch and knee motors with the carrier hidden.",
              font=ImageFont.truetype("DejaVuSans.ttf",18),fill="#435c62")
    dest=ROOT/"renders/chassisD_harness.png"
    archive=DIR/"superseded"/str(time.time_ns());archive.mkdir(parents=True)
    if dest.exists():dest.rename(archive/dest.name)
    canvas.save(dest)
if __name__=="__main__":
    model();render()
