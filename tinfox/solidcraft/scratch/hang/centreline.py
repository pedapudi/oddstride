"""Centreline pack proposal and continuous front and rear envelope checks."""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor

import study as s

WIDTH = s.PACK_LENGTH
LENGTH = s.PACK_WIDTH
END_GAP = 4  # Two 2 mm assembly allowances where the inner pack ends meet.
CENTRE_X = (LENGTH + END_GAP) / 2
FIXED_GAP = 2
ROLL_BOTTOM = -43.5  # Measured standing roll housing and retainer.
END_FRAME_BOTTOM = -46
CARRIER_BOTTOM = -47.5  # Conservative full-carrier bound at roll zero.
TOP = min(ROLL_BOTTOM, END_FRAME_BOTTOM, CARRIER_BOTTOM) - FIXED_GAP
BOTTOM = TOP - s.PACK_HEIGHT
MOUNT_TOP = TOP + s.RAIL_PROJECTION + s.PLATE_THICK
RAIL_OFFSET = 86.15 - 67.3  # Current reference rail midpoint relative to case midpoint.
RAIL_X = CENTRE_X - RAIL_OFFSET  # Rail is inboard with latch end pointing out.
FRONT_LIMIT, REAR_LIMIT = 292.4389, 265.9  # Front fascia tip and aft carrier extent.
LATCH_BACK = 16  # Illustrative latch inset, unmeasured.
FINGER = 18  # Allowance per side for a pinch grip during a standing change.
STAND, TUCK = (0, 30, -60), (0, 80, -150)

def pack():
    out = [q for q in s.pack() if q["params"].get("name") not in ("ReleaseSeat", "ReleaseTab")
           and q["params"].get("bodies") != ["ReleaseTab"]]
    # Local +Y is the outward end. Actual paired side buttons are approximated.
    y = LENGTH / 2 - LATCH_BACK
    z = s.PACK_TOP - 17
    for sign in (-1, 1):
        name = "ReleaseLatchL" if sign < 0 else "ReleaseLatchR"
        a, b = sorted((sign * WIDTH/2, sign * (WIDTH/2-.8)))
        out.extend([s.box(name+"Pocket", [(a-.1 if sign < 0 else a), y-10, z-5],
                          [(b+.1 if sign > 0 else b), y+10, z+5], "ProvisionalPack", "cut"),
                    s.box(name, [a, y-10, z-5], [b, y+10, z+5])])
        out += s.paint(name, "#c46d3a")
    return out

def drop_adapter(mount_top=MOUNT_TOP):
    # Same plate and rail datum, with an integral web and tube mounting flange.
    # Pocketed across the local X direction and drilled from the flat faces.
    out = [q for q in s.adapter() if q["command"] not in ("appearance.assign", "material.assign")
           and not q["params"].get("name", "").startswith(("Clear", "Head"))]
    b = "RailAdapter"
    rise = s.BASE-mount_top
    out.extend([
        s.box("DropWeb", [-9, -31, s.BASE-.5], [9, 31, s.BASE+rise-5], b, "join"),
        s.box("TubeSeat", [-39, -36, s.BASE+rise-6], [39, 36, s.BASE+rise], b, "join"),
    ])
    # Reuse the shallow tube's tapped holes. A short key approaches through
    # either open side of the web with the pack removed.
    for x in (-24, 24):
        for y in (-30, 30):
            local_y = y+s.PACK_X-RAIL_X
            out.append(s.drill(f"MountClear{x}_{y}", b,
                               [x, local_y, s.BASE+rise-6.1], 4.5, 6.2))
    return out + s.paint(b, "#515956", True)

def design():
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(s.run, n, c, True, None) for n, c in
                [("centre_pack", pack()), ("centre_drop_adapter", drop_adapter())]]
        for future in jobs:
            future.result()
    results = json.loads((s.D / "saved_hang_results.json").read_text())[1:]
    drop_components = {q["component"] for q in results
                       if q.get("name", "").startswith(("SlideAdapter", "HangingPack"))}
    updates = [s.cmd("browser.visibility", visible=False,
                     paths=[[q["occurrence"]] for q in results if q["component"] in drop_components])]
    for i, sign in enumerate((-1, 1)):
        # Rail and body transform from the lateral study to the front/rear axis.
        rotation = s.rot("z", -90*sign)
        updates.extend([
            s.insert(s.D/"centre_drop_adapter.sc", f"AxialMount{i+1}",
                     s.mat(rotation, [RAIL_X*sign, 0, MOUNT_TOP-s.BASE]), i > 0),
            s.insert(s.D/"centre_pack.sc", f"AxialPack{i+1}",
                     s.mat(rotation, [CENTRE_X*sign, 0, TOP-s.PACK_TOP]), i > 0),
        ])
    s.run("saved_centreline", updates, True, s.D/"saved_hang.sc")

def axial_query(sign):
    old = s.script(s.BELLY / "standing_belly_2.json")
    # Stand and tuck duplicates share the body datum. One native query checks
    # both against the sweep, without testing the different poses against each other.
    source = []
    for q in old:
        p = q["params"]
        name = p.get("name", "")
        if name.startswith(("FL_", "FR_", "RL_", "RR_")):
            source.append(("Stand" if not name.endswith("_rollfixed") else "Fixed", q))
        elif (name.startswith("EndFrame") or name=="Lidar"
              or s.Path(p["path"]).stem in ("sensor_fascia", "head_today")):
            source.append(("Fixed", q))
    for stage, q in list(source):
        if stage == "Stand":
            tuck = s.leg_pose(q, TUCK)
            tuck["params"]["name"] += "_Tuck"
            source.append(("Tuck", tuck))
    limit = FRONT_LIMIT if sign > 0 else REAR_LIMIT
    start = END_GAP/2
    far = limit + FIXED_GAP + LENGTH  # Trailing face beyond the body by the allowance.
    x0, x1 = sorted((sign*start, sign*far))
    fringe = CENTRE_X + LENGTH/2
    g0, g1 = sorted((sign*(fringe-LATCH_BACK-10), sign*far))
    # A rectangular envelope swept along its own axis is exactly the larger box.
    name = "Front" if sign > 0 else "Rear"
    targets = [s.box("PackPath", [x0,-WIDTH/2,BOTTOM], [x1,WIDTH/2,TOP]),
               s.box("PinchGripPath", [g0,-WIDTH/2-FINGER,TOP-33],
                     [g1,WIDTH/2+FINGER,TOP-4])]
    commands = [q for _, q in source] + targets
    data = s.run(f"centre_path_{name.lower()}", commands + [
        s.cmd("inspect.clearance", against=["PackPath", "PinchGripPath"],
              nearest=2, clearance=15) ])[-1]
    # The duplicate groups retain name suffixes from native insertion order.
    result = [(e["distance_mm"], body, e["body"])
              for body, entries in data["nearest"].items() for e in entries]
    for kind in ("PackPath", "PinchGripPath"):
        matches = sorted(row for row in result if row[2] == kind)
        print(name, kind, matches[:5], flush=True)
    print(name, "overlaps", data["overlaps"], "unchecked", data["unchecked"], flush=True)

def capture(view):
    s.execute(f"centre_{view}", ["snapshot", "--in", s.D/"saved_centreline.sc",
              "--out", s.D/f"centre_{view}.png", "--width", 1000, "--height", 810,
              "--camera", json.dumps(s.CAMERAS[view]), "--no-grid", "--no-axes",
              "--quality", "coarse"], timeout=75)

def compose(view):
    from PIL import Image, ImageDraw, ImageFont
    width, height, header = 1000, 810, 98
    original = "studio" if view == "quarter" else "side"
    path = s.ROOT / "renders" / f"hang_{original}.png"
    image = Image.new("RGB", (4*width, height+header), "#e8eff2")
    with Image.open(path) as current:
        image.paste(current.crop((0, 0, 3*width, height+header)), (0, 0))
    with Image.open(s.D/f"centre_{view}.png") as shot:
        image.paste(shot.convert("RGB"), (3*width, header))
    draw = ImageDraw.Draw(image)
    draw.text((3032, 31), "Centreline front/back", font=ImageFont.truetype("DejaVuSans.ttf", 31),
              anchor="lm", fill="#25343e")
    draw.text((3032, 68), "Pack envelope provisional · 94 × 134 × 89 mm each",
              font=ImageFont.truetype("DejaVuSans.ttf", 21), anchor="lm", fill="#42535f")
    draw.line((3000, 0, 3000, image.height), fill="#aab6c0", width=2)
    image.save(path)

def ground():
    data = json.loads((s.ROOT/"checks/pose_sweep-B-results.json").read_text())
    sit = next(row["joints_deg"] for row in data["rows"] if row["motion"]=="sit")
    def foot(x, pose):
        roll, hip, knee = map(math.radians, pose)
        t, u = s.P["thigh_len"], s.P["shin_len"]
        return (x-t*math.sin(hip)-u*math.sin(hip+knee),
                s.P["shin_split_y"]*math.sin(roll)
                -(t*math.cos(hip)+u*math.cos(hip+knee))*math.cos(roll))
    for name, front, rear in (("Stand", STAND, STAND), ("Tuck", TUCK, TUCK),
                              ("Sit", sit["FL"], sit["RL"])):
        a = foot(s.P["hip_px"], front)
        b = foot(-s.P["hip_px"], rear)
        dx, dz = a[0]-b[0], a[1]-b[1]
        d = math.hypot(dx, dz)
        nx, nz = -dz/d, dx/d
        plane = nx*a[0]+nz*a[1]-s.P["foot_r"]
        print(name, -abs(nx)*(CENTRE_X+LENGTH/2)+nz*BOTTOM-plane)
    print("rail release stroke", s.RAIL_ENGAGEMENT+FIXED_GAP,
          "full front and rear withdrawal", FRONT_LIMIT+FIXED_GAP-END_GAP/2,
          REAR_LIMIT+FIXED_GAP-END_GAP/2)

if __name__ == "__main__":
    task = sys.argv[1]
    if task == "build":
        design()
    elif task == "check":
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(axial_query, (1, -1)))
    elif task == "render":
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(capture, s.CAMERAS))
        for view in s.CAMERAS:
            compose(view)
    elif task == "ground":
        ground()
