#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Core service from below with the belly and nose off: every connector, post, fuse, switch and the brake terminal.

For each item (positions from core_map.json, body coordinates) it checks boxes that must be free of every other body
in the assembly (fastcheck cache of build/asm_lite_E_e): the plug or lug itself where it mates, its withdrawal
travel along the real mating direction, and the room the hand or tool needs, which comes up from below through the
floor windows. The core's own envelope (Core, CoreCap) is the item's board and is not an obstacle; the belly, its fan
and the nose are off. Writes checks/fastcheck-core-access-asm_lite_E_e.json.
Heights: PCB underside z -25.33 (e_core_top - plate - gap - PCB); posts 14 tall (lug face -39.3, M5 x 8 head to -47.5);
horizontal GH plugs and switches 6 below the PCB; the XT30 (2+2) plug 10 below; KF950 10 below. Tool and hand sizes:
the M5 lug (ring OD 12) and the 4 mm hex bit in its holder in a 12 mm cylinder on the post axis; fuse puller jaws 2 mm
on each broad face; a fingertip 10 wide under a GH latch or switch. The XT30 link plug is taken as 16 mm long (body
and solder cups, from the receptacle face; an assumption, the cable plug is not modelled): reported is how far it
withdraws before it meets anything, and whether it then drops out through the floor window.
The core's own envelope (Core) is the board the item sits on and is not an obstacle; CoreCap (the damping capacitor
hanging through the floor) is.
"""
import json, sys, pathlib
import numpy as np, trimesh, fcl
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "checks"))
import fastcheck_kernels as K

ZP = -25.33          # PCB underside
LOW = -140.0         # below the belly line: open air with the belly off
OFF = {"Core", "Belly", "BellyFan", "Nose"}


def items(cm):
    S = cm["service"]; out = []
    def bx(n, x0, x1, y0, y1, z0, z1, what):
        out.append(dict(item=n, what=what, shape="box", box=[min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)]))
    def cyl(n, x, y, d, z0, z1, what):
        out.append(dict(item=n, what=what, shape="cyl", centre=[x, y], d=d, z=[z0, z1]))
    for r in ("P_BAT_PLUS", "P_BAT_MINUS", "P_OUT_PLUS", "P_OUT_MINUS", "P_OUT_MINUS_2"):
        x, y = S[r]["body"]
        cyl(r, x, y, 12.0, LOW, -39.3, "lug on the post end, M5 x 8 and 4 mm hex bit from below")
    for r in ("F_BRAKE", "F_AUX"):
        x0, x1, y0, y1 = S[r]["box"]
        if (x1 - x0) < (y1 - y0):      # broad faces normal to x
            bx(r, x0 - 2, x1 + 2, y0, y1, LOW, -45.8, "fuse pulled straight down, puller jaws on the broad faces, full length")
            if r == "F_AUX":
                out[-1]["required"] = False     # informational: the capacitor beside it; the next row is the grip used
            if r == "F_AUX":   # C_PROT_DAMP (radial 12.5, y -41.0..-28.0) stands 1.2 from the fuse's -x face over mid-length
                bx(r, x0 - 2, x1 + 2, -27.5, y1, LOW, -45.8, "puller jaws on the fuse's +y end, beyond the capacitor")
        else:
            bx(r, x0, x1, y0 - 2, y1 + 2, LOW, -45.8, "fuse pulled straight down, puller jaws on the broad faces")
    for ys in (34.5, 44.5):
        cyl("J_BRAKE_DUMP", 57.5, ys, 6.0, LOW, -35.3, "terminal screw from below (3.5 blade)")
    x0, x1, y0, y1 = S["J_BRAKE_DUMP"]["box"]
    bx("J_BRAKE_DUMP", x1, x1 + 20, 33, 46, -35.3, ZP, "wires fed in along -x at the board edge")
    for r in ("J_BAT_MID", "J_ESTOP", "J_MASTER_PWR", "SW_ONBOARD_ARM", "SW_ONBOARD_MASTER_PWR"):
        x0, x1, y0, y1 = S[r]["box"]
        bx(r, x0, x1, -58.1, -66.0, -31.3, ZP, "plug (or actuator) and its withdrawal along -y")
        xm = (x0 + x1) / 2
        bx(r, xm - 5, xm + 5, -58.1, -64.0, LOW, -31.3, "fingertip from below on the latch (or switch)")
    x0, x1, y0, y1 = S["J_LINK_SIG"]["box"]
    bx("J_LINK_SIG", -65.1, -79.0, y0, y1, -31.3, ZP, "GH5 plug and 8 mm withdrawal along -x")
    bx("J_LINK_SIG", -66.0, -74.0, y0, y1, LOW, -31.3, "fingertip from below on the latch")
    return out


def mesh_of(it):
    if it["shape"] == "cyl":
        (x, y), (z0, z1) = it["centre"], it["z"]
        m = trimesh.creation.cylinder(radius=it["d"] / 2, height=z1 - z0, sections=24); m.apply_translation([x, y, (z0 + z1) / 2])
    else:
        x0, x1, y0, y1, z0, z1 = it["box"]
        m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return fcl.CollisionObject(K.bvh(np.asarray(m.vertices, float), np.asarray(m.faces)))


def nearest(o, objs, lo, hi):
    best = (1e9, None)
    for n, ob, blo, bhi in objs:
        if (blo > hi + 20).any() or (bhi < lo - 20).any():
            continue
        d, _ = K.dist(o, ob)
        if d < best[0]:
            best = (d, n)
    return best


def link_plug(cm, objs):
    """The XT30 link plug: 16 mm long from the receptacle face (x -66) toward -x, z -35.3..ZP, over the receptacle's
    y span. Slides along -x until it meets something; then drops straight down out of the floor window."""
    x0, x1, y0, y1 = cm["service"]["J_LINK_PWR"]["box"]
    L = 16.0
    def plug_at(dx, dz=0.0):
        m = trimesh.creation.box(extents=[L, y1 - y0, ZP + 35.3]); m.apply_translation([-66.0 - L / 2 - dx, (y0 + y1) / 2, (ZP - 35.3) / 2 + dz])
        return fcl.CollisionObject(K.bvh(np.asarray(m.vertices, float), np.asarray(m.faces))), m.bounds
    free = 0.0
    for dx in np.arange(0.0, 30.01, 0.25):
        o, b = plug_at(dx)
        d, n = nearest(o, objs, b[0], b[1])
        if d <= 0.0:
            break
        free = dx
    # after 7 mm (the contacts clear at about 6), the drop
    drop_min = 1e9; drop_hit = None
    for dz in np.arange(0.0, -100.01, -1.0):
        o, b = plug_at(7.0, dz)
        d, n = nearest(o, objs, b[0], b[1])
        if d < drop_min:
            drop_min, drop_hit = d, n
    return dict(item="J_LINK_PWR", what="XT30 (2+2) plug, 16 mm: free withdrawal along -x, then dropped 100 mm after 7 mm",
                withdrawal_free_mm=free, drop_clear_mm=round(drop_min, 2), drop_nearest=drop_hit,
                ok=bool(free >= 7.0 and drop_min > 0))


# each item's own cable-side plug and cable(s) (routes.py): they are fitted to it, so they are not obstacles to it
PLUG_OF = {"J_BAT_MID": "BatMidPlug", "J_ESTOP": "EStopPlug", "J_MASTER_PWR": "PowerPlug", "J_LINK_PWR": "CoreLinkPlug",
           "J_LINK_SIG": "CoreLinkPlug"}


def own(item):
    import routes
    a = PLUG_OF.get(item, item)
    names = {"Cable_" + routes.tag(r["name"]) for r in routes.ROUTES if a in (r["a"], r["e"])}
    if item in PLUG_OF:
        names.add(PLUG_OF[item])
        if item.startswith("J_LINK"):
            names.add("CoreLinkSigPlug")
    return names


def main(cache):
    sys.path.insert(0, str(HERE))
    cm = json.loads((HERE / "core_map.json").read_text())
    S = json.loads((cache / "scene.json").read_text()); z = np.load(cache / "meshes.npz")
    objs = []
    for i, b in enumerate(S["bodies"]):
        if b["name"].split(" (")[0] in OFF:
            continue
        v = z[f"v{i}"].astype(float); f = z[f"f{i}"]
        objs.append((b["name"], fcl.CollisionObject(K.bvh(v, f)), v.min(0), v.max(0)))
    rows = []
    for it in items(cm):
        o = mesh_of(it)
        if it["shape"] == "cyl":
            (x, y), (z0, z1) = it["centre"], it["z"]; r = it["d"] / 2
            lo, hi = np.array([x - r, y - r, z0]), np.array([x + r, y + r, z1])
        else:
            b = it["box"]; lo, hi = np.array(b[0::2]), np.array(b[1::2])
        mine = own(it["item"])
        d, n = nearest(o, [q for q in objs if q[0] not in mine], lo, hi)
        it.update(clear_mm=round(d, 2) if n else None, nearest=n, ok=bool(n is None or d > 0))
        rows.append(it)
        print(f"{it['item']:22s} {'ok ' if it['ok'] else 'HIT'} {str(it['clear_mm']):>7s} to {str(it['nearest']):18s} {it['what']}")
    lp = link_plug(cm, [q for q in objs if q[0] not in own("J_LINK_PWR")]); rows.append(lp)
    print(f"{'J_LINK_PWR':22s} {'ok ' if lp['ok'] else 'HIT'} withdraws {lp['withdrawal_free_mm']} mm free; drop clear {lp['drop_clear_mm']} to {lp['drop_nearest']}")
    out = dict(check="core service from below, belly and nose off", assembly=S["assembly"], assembly_sha256=S["assembly_sha256"],
               mapping=cm["mapping"], method=__doc__.strip(), all_ok=all(r["ok"] for r in rows if r.get("required", True)), items=rows)
    (ROOT / "checks" / "fastcheck-core-access-asm_lite_E_e.json").write_text(json.dumps(out, indent=1))
    print("all ok" if out["all_ok"] else "FAILURES")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
