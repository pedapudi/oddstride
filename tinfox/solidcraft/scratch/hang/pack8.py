"""Published 8.0 Ah bodies, two rail layouts and provisional landing skids."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor

import centreline as axial
import study as s

LENGTH, WIDTH, HEIGHT = (inch*25.4 for inch in (5.3, 3.4, 3.5))
MASS = 1.08  # Published nominal mass; transport test summary lists 1.040 kg.
FIT = 2
RUNNER = 12
SETBACK = 4
SKID_GROSS_KG = 21
SIDE_X = s.MOTOR_BACK/2
END_X = (LENGTH + 2*FIT)/2
SIDE_TOP = s.PACK_TOP
END_TOP = axial.END_FRAME_BOTTOM-FIT
END_MOUNT = END_TOP+s.PLATE_THICK+s.RAIL_PROJECTION
VARIANTS = {
    "hanging": dict(x=SIDE_X, dx=WIDTH, dy=LENGTH, top=SIDE_TOP,
                    span=LENGTH/2+FIT, post=18,
                    skid_offset=SIDE_X+WIDTH/2+FIT+RUNNER/2, turn=0),
    "centreline": dict(x=END_X, dx=LENGTH, dy=WIDTH, top=END_TOP,
                       span=END_X+LENGTH/2+FIT, post=80,
                       skid_offset=WIDTH/2+FIT+RUNNER/2, turn=-90),
}

def pack():
    body = "Pack8Envelope"
    x, y, z = WIDTH/2, LENGTH/2, SIDE_TOP
    out = [
        s.cmd("sketch.create", name="PublishedOuterEnvelope", plane="XY", offset=z-HEIGHT),
        s.cmd("sketch.rectangle.rounded", p0=[-x,-y], p1=[x,y], radius=4),
        s.cmd("sketch.finish"),
        s.cmd("solid.extrude", name="PackCase", body_name=body, operation="new", distance=HEIGHT),
        s.cmd("solid.fillet", name="CaseEdgeBreak", body=body, radius=1,
              edges=[[0,y,z], [0,y,z-HEIGHT]]),
    ]
    out += s.paint(body, "#303a3d")
    # Published images locate the paired buttons on the upstream shoulders.
    # Insets and rail/latch details are diagrammatic until measured.
    for k, side in enumerate((-1, 1)):
        tab = f"PackRelease{k+1}"
        low, high = sorted((side*x, side*(x-.8)))
        out.extend([
            s.box(tab+"Seat", [low-(.1 if side < 0 else 0), y-26, z-21],
                  [high+(.1 if side > 0 else 0), y-6, z-11], body, "cut"),
            s.box(tab, [low,y-26,z-21], [high,y-6,z-11]),
        ])
        out += s.paint(tab, "#c46d3a")
    return out

def runner(variant):
    # Single plate profile. The flat contact face is 4 mm below the pack.
    a, p = variant["span"], variant["post"]
    z = variant["top"]-HEIGHT-SETBACK
    t, h = z+RUNNER, RUNNER/2
    b = "LandingSkid"
    points = [(-a,z),(a,z),(a,t),(p+h,t),(p+h,s.BASE),(p-h,s.BASE),
              (p-h,t),(-p+h,t),(-p+h,s.BASE),(-p-h,s.BASE),(-p-h,t),(-a,t)]
    return [
        s.cmd("sketch.create", name="SkidProfile", plane="YZ", offset=-h),
        s.cmd("sketch.line", points=points, closed=True),
        s.cmd("sketch.fillet", points=[f"l{i+1}.end" for i in range(len(points))], radius=3),
        s.cmd("sketch.finish"),
        s.cmd("solid.extrude", name="OnePiecePlateSkid", body_name=b,
              operation="new", distance=RUNNER),
    ] + s.paint(b, "#545d5b", True)

def skids(name, variant):
    for n, sign in enumerate((-1, 1)):
        offset = sign*variant["skid_offset"]
        position = (offset,0,0) if name == "hanging" else (0,offset,0)
        yield s.insert(s.D/f"pack8_{name}_skid.sc", f"{name}Skid{n+1}",
                       s.mat(s.rot("z", variant["turn"]), position), n > 0)

def hide_components(results, prefixes):
    comps = {q["component"] for q in results if q.get("name","").startswith(prefixes)}
    return [[q["occurrence"]] for q in results if q["component"] in comps]

def scene(name, variant):
    axial_layout = name == "centreline"
    base = "saved_centreline" if axial_layout else "saved_hang"
    prefixes = ("AxialPack", "AxialMount") if axial_layout else ("HangingPack",)
    placements = json.loads((s.D/f"{base}_results.json").read_text())[1:]
    out = [s.cmd("browser.visibility", visible=False, paths=hide_components(placements, prefixes))]
    for i, side in enumerate((-1,1)):
        rotation = s.rot("z", (-90*side if axial_layout else 180*(side<0)))
        if axial_layout:
            out.append(s.insert(s.D/"pack8_drop.sc", f"Pack8Mount{i+1}",
                                s.mat(rotation,(side*axial.RAIL_X,0,END_MOUNT-s.BASE)), i>0))
        out.append(s.insert(s.D/"pack8_case.sc", f"Pack8Case{i+1}",
                            s.mat(rotation,(side*variant["x"],0,variant["top"]-SIDE_TOP)), i>0))
    out.extend(skids(name,variant))
    s.run(f"pack8_{name}_standing", out, True, s.D/f"{base}.sc")

def build():
    parts = [(f"pack8_{name}_skid", runner(variant)) for name, variant in VARIANTS.items()]
    parts.extend([("pack8_case", pack()), ("pack8_drop", axial.drop_adapter(END_MOUNT))])
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(s.run, name, commands, True) for name, commands in parts]
        for job in jobs:
            job.result()
        jobs = [pool.submit(scene, name, variant) for name, variant in VARIANTS.items()]
        for job in jobs:
            job.result()

def render():
    def shot(job):
        name,view = job
        s.execute(f"pack8_{name}_{view}", ["snapshot","--in",s.D/f"pack8_{name}_standing.sc",
                  "--out",s.D/f"pack8_{name}_{view}.png","--width",1000,"--height",810,
                  "--camera",json.dumps(s.CAMERAS[view]),"--no-grid","--no-axes","--quality","coarse"],
                  timeout=75)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(shot, ((n,v) for n in VARIANTS for v in s.CAMERAS)))
    from PIL import Image, ImageDraw, ImageFont
    titles = ["Today", "V2 · Roll-section side beam", "Hanging packs", "Centreline front/back"]
    labels = ["Frame B · Cover H0", "Internal packs · Cover H0"] + [
        "8.0 Ah pack envelope · Published overall dimensions"]*2
    for view in s.CAMERAS:
        im = Image.new("RGB",(4000,908),"#e8eff2")
        draw = ImageDraw.Draw(im)
        paths = [s.BELLY/f"{view}_0.png",s.BELLY/f"{view}_2.png"]+[
            s.D/f"pack8_{n}_{view}.png" for n in VARIANTS]
        for i,(title,label,path) in enumerate(zip(titles,labels,paths)):
            x = i*1000
            with Image.open(path) as source:
                im.paste(source.convert("RGB"),(x,98))
            draw.text((x+32,31),title,font=ImageFont.truetype("DejaVuSans.ttf",31),anchor="lm",fill="#25343e")
            draw.text((x+32,68),label,font=ImageFont.truetype("DejaVuSans.ttf",21),anchor="lm",fill="#42535f")
            if i:
                draw.line((x,0,x,907),fill="#aab6c0",width=2)
        out = "studio" if view=="quarter" else "side"
        im.save(s.ROOT/"renders"/f"hang_{out}.png")

def check(pose_name, pose):
    legs = [s.leg_pose(q,pose) for q in s.script(s.BELLY/"standing_belly_2.json")
            if q["params"].get("name","")[:3] in ("FL_","FR_","RL_","RR_")
            and not q["params"]["name"].endswith("_rollfixed")]
    change = []
    targets = []
    for name,v in VARIANTS.items():
        for k,side in enumerate((-1,1)):
            n = f"{name}Pack{k+1}"
            x, a, b, z = side*v["x"], v["dx"]/2, v["dy"]/2, v["top"]
            change.append(s.box(n,[x-a,-b,z-HEIGHT],[x+a,b,z]))
            targets.append(n)
        change.extend(skids(name,v))
    first = s.run(f"pack8_pose_{pose_name}",legs+change+[s.cmd("inspect.clearance",
                  against=targets+["LandingSkid","LandingSkid (hangingSkid1:2)",
                                   "LandingSkid (2)","LandingSkid (2) (centrelineSkid1:2)"],
                  nearest=8,clearance=5)])[-1]
    nearest = [(e["distance_mm"],b,e["body"]) for b,entries in first["nearest"].items() for e in entries]
    for n in VARIANTS:
        rows = [e for e in nearest if e[2].startswith(n+"Pack")]
        print(pose_name,n,"leg",min(rows),"foot",min(e for e in rows if e[1].startswith("Foot")),flush=True)
    print(pose_name,"overlaps",[(e["a"],e["b"],e["volume_mm3"]) for e in first["overlaps"]],
          "unchecked",first["unchecked"],flush=True)

def checks():
    jobs = dict(roll_in=(-62,30,-60),roll_out=(62,30,-60),knee_min=(0,30,-156),knee_max=(0,30,-48),
                hip_min={l:(0,d[3][0],-130) for l,d in s.LEGS.items()},
                hip_max={l:(0,d[3][1],-130) for l,d in s.LEGS.items()})
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda p:check(*p),jobs.items()))

def ground_and_skids():
    sit = next(r["joints_deg"] for r in json.loads((s.ROOT/"checks/pose_sweep-B-results.json").read_text())["rows"]
               if r["motion"]=="sit")
    def foot(x, pose):
        roll,hip,knee = map(math.radians,pose)
        a,b = s.P["thigh_len"],s.P["shin_len"]
        return (x-a*math.sin(hip)-b*math.sin(hip+knee),
                s.P["shin_split_y"]*math.sin(roll)-(a*math.cos(hip)+b*math.cos(hip+knee))*math.cos(roll))
    for pose,f,r in (("stand",axial.STAND,axial.STAND),("tuck",axial.TUCK,axial.TUCK),
                     ("sit",sit["FL"],sit["RL"])):
        a,b = foot(s.P["hip_px"],f),foot(-s.P["hip_px"],r)
        dx,dz = a[0]-b[0],a[1]-b[1]
        d = math.hypot(dx,dz)
        nx,nz = -dz/d,dx/d
        ground = nx*a[0]+nz*a[1]-s.P["foot_r"]
        def margin(x,z):
            return -abs(nx)*x+nz*z-ground
        print(pose,"today",margin(142.5,-53.175),end=" ")
        for name,v in VARIANTS.items():
            z = v["top"]-HEIGHT
            x = v["x"]+v["dx"]/2
            skid_x = v["skid_offset"]+RUNNER/2 if name=="hanging" else v["span"]
            print(name,"pack/skid",[round(n,2) for n in (margin(x,z),margin(skid_x,z-SETBACK))],end=" ")
        print()
    force = SKID_GROSS_KG*3*9.81/2
    for name,v in VARIANTS.items():
        arm = max(v["span"]-v["post"],v["post"]/2)
        print(name,"load N",force,"moment Nmm",force*arm,"bending MPa",6*force*arm/RUNNER**3)

if __name__ == "__main__":
    {"build":build,"render":render,"check":checks,"metrics":ground_and_skids}[sys.argv[1]]()
