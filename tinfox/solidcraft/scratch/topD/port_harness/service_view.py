"""Render the lower hip connector and puller with the belly pan removed."""
import time
import math
from dataclasses import replace
from PIL import Image, ImageDraw, ImageFont
from access import boxes
from bundles import pack_bows, pack_tails, sampled_commands
from port_layout import DIR, HERE, ROOT, ROLE, LEGS, MATE_WIDTH, MATE_THICKNESS, bounds, cmd, ins, layout, make, placed_frame, study
from port_routes import frontrear, harness, crossing_factory, park_front_can, service_guard_sections, SERVICE_GUARD_WALL
from study import paint
from verify import installation, np, json

def build():
    kin,_,_=installation()
    q={leg:(0.,30.,-60.) for leg in LEGS}
    leg="FL"
    commands=[]
    for role in ("Hip","Knee"):
        frame=placed_frame(leg,role)
        commands.append(cmd("component.insert_design",path=str(DIR/(leg+role+"Module.sc")),
                            name=role,matrix=frame[:3,:].ravel().tolist()))
    w=list(crossing_factory(kin,q,kin.deltas(q)))
    flex=next(c for c in w if c.name==leg+"PitchCAN")
    lead=park_front_can(leg,flex)
    guarded={id(s) for spans in service_guard_sections(lead) for s in spans}
    for index,section in enumerate(lead.sections):
        spans=[section]
        if hasattr(section,"radius_2d"):
            points=section.sample(max(2,math.ceil(section.length/math.sqrt(8*.025*section.radius))))
            spans=list(zip(points,points[1:]))
        for j,span in enumerate(spans):
            guard=id(section) in guarded
            diameter=lead.diameter+2*SERVICE_GUARD_WALL if guard else lead.diameter
            path=replace(lead,name=f"ParkedCAN{index}_{j}",sections=(span,),diameter=diameter)
            commands+=path.commands()+paint(path.name,"#b68e57" if guard else "#ed7848","PLA")
    for c in pack_bows(w):
        if c.leg==leg and c.joint=="pitch" and c.name!=flex.name:
            commands+=c.commands()
    tails=harness(kin)[0]
    for t in pack_tails(tails):
        if t.leg==leg and (t.name.startswith(("UnderCup","PortFLHip","PortFLKnee"))):
            commands+=(sampled_commands(t.name,t.leg,t.diameter,t.sections) if hasattr(t.sections[0],"radius_2d") else t.commands())
    p,_=frontrear(leg+"Hip")
    axis=np.column_stack((p.tangent,p.axial,p.outward))
    def rectangular_part(name,l,h,dt,da,width,thick,color):
        origin=p.mouth+l*p.outward+dt*p.tangent+da*p.axial
        return [cmd("sketch.create",name=name+"Profile",plane=dict(origin=origin.tolist(),
                    x_dir=axis[:,0].tolist(),y_dir=axis[:,1].tolist())),
                cmd("sketch.line",points=[[-width/2,-thick/2],[width/2,-thick/2],
                    [width/2,thick/2],[-width/2,thick/2]],closed=True),cmd("sketch.finish"),
                cmd("solid.extrude",distance=h-l,operation="new",body_name=name),*paint(name,color,"PLA")]
    commands+=rectangular_part("Plug",0.,12.7,0.,0.,MATE_WIDTH,MATE_THICKNESS,"#333c42")
    report=json.loads((DIR/"selected_service.json").read_text())["FL"]
    tool=report["tool"]
    if tool.startswith("inboard-offset"):
        for index,(name,l,h,dt,da,width,thick) in enumerate(boxes("FLHip",p)):
            if name!=tool or thick==24.:
                continue
            commands+=rectangular_part("Puller"+str(index),l,h-12.7,dt,da,width,thick,"#34a096")
    make("PanOffService",commands)
    cam=dict(target=[239.,44.,-45.],distance=365.,yaw=1.08,pitch=-.68,fov=.50)
    study.run("port_harness/PanOffServiceImage","snapshot","--in",DIR/"PanOffService.sc",
              "--out",DIR/"PanOffServiceImage.png","--width",1100,"--height",720,
              "--no-grid","--no-axes","--quality","normal","--camera",json.dumps(cam))
    image=Image.new("RGB",(1100,802),"#f1f5f4")
    draw=ImageDraw.Draw(image)
    draw.text((24,12),"Lower hip connector service",font=ImageFont.truetype("DejaVuSans-Bold.ttf",26),fill="#24363b")
    draw.text((25,47),"Pan-off access study   ·   CAN loop in orange   ·   abrasion guards in tan   ·   puller in teal",
              font=ImageFont.truetype("DejaVuSans.ttf",16),fill="#435c62")
    with Image.open(DIR/"PanOffServiceImage.png") as view:image.paste(view,(0,82))
    dest=ROOT/"renders/chassisD_harness_service.png"
    if dest.exists():
        former=DIR/"superseded"/str(time.time_ns());former.mkdir(parents=True);dest.rename(former/dest.name)
    image.save(dest)
if __name__=="__main__":
    build()
