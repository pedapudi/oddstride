#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Can an 8 mm open-end spanner hold each M5 post's hex while the lug screw is torqued from below?

Each post is an M5 x 10 brass hex standoff, 8 mm across flats (electronics/pdn/parts.csv), standing down from the
core's underside (z -25.33) to its end at z -35.33, where the ring lug sits; the M5 x 8 lug screw is driven up from
below through the floor window with a socket or hex bit, so the spanner only has to hold the hex against 2 N m (20 N
at 100 mm), not turn it. The spanner lies flat in the floor-to-core gap on the flats, just above the lug, and is tested
in the plane: its head a disc of the head width round the post, its handle a strip of the handle width out to its
length, at every handle direction in 1 degree steps, against the sections of every assembly body through the
spanner's thickness (belly, its fan and the nose off; the cables in) and the core's underside parts that hang into
that band (core_map.json courtyards with route_check's part heights), with 0.5 clearance. Another post is its hex
(circumscribed, 9.24). An open-end jaw is offset 15 degrees and can be flipped, so it engages a hex at any rotation
when the free sector is at least 30 degrees wide; 60 degrees also leaves the 30-degree swing that turns a post.
The hand holds the handle outside the body side (|y| > 64, open with the belly off) or, through a floor window from
below, on at least 20 mm of handle over the window. For each post the result is the longest spanner that fits over a
whole 30-degree sector of handle directions. Writes checks/fastcheck-spanner-asm_lite_E_e.json.
"""
import json, sys, pathlib
import numpy as np, trimesh
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
from route_check import HEIGHT, TALL, ZP

POST_END = ZP - 10.0                 # M5 x 10 standoff
OFF = {"Core", "CoreCap", "Belly", "BellyFan", "Nose"}
HEX_R = 8.0 / np.sqrt(3)             # circumscribed radius of an 8 AF hex
# spanner sizes: head width, handle width, thickness, length from the jaw centre. Typical catalogue values for 8 mm,
# not measured: a standard combination spanner (DIN 3113 type, e.g. Tekton or GearWrench 8 mm) and a thin stubby
# one (ignition / tappet pattern, about 3 thick, 16 head, 80 to 100 long)
SPANNERS = {"standard 8 mm combination": dict(head=19.0, handle=9.0, t=4.5, L=115.0),
            "thin stubby 8 mm (ignition pattern)": dict(head=16.0, handle=7.0, t=3.0, L=85.0)}
CLEAR = 0.5
BODY_HW = 64.0


def sections(S, z, zs):
    polys = []
    for i, b in enumerate(S["bodies"]):
        if b["name"] in OFF:
            continue
        v = z[f"v{i}"]
        if v[:, 2].min() > max(zs) or v[:, 2].max() < min(zs):
            continue
        m = trimesh.Trimesh(v, z[f"f{i}"], process=False)
        for zz in zs:
            s = m.section(plane_origin=[0, 0, zz], plane_normal=[0, 0, 1])
            if s is None:
                continue
            p2, _ = s.to_2D(to_2D=np.eye(4))
            polys += [p.buffer(0) for p in p2.polygons_full]
    return unary_union(polys)


def windows(S, z):
    i = next(k for k, b in enumerate(S["bodies"]) if b["name"] == "Floor")
    v = z[f"v{i}"]
    m = trimesh.Trimesh(v, z[f"f{i}"], process=False)
    s = m.section(plane_origin=[0, 0, v[:, 2].mean()], plane_normal=[0, 0, 1])
    p2, _ = s.to_2D(to_2D=np.eye(4))
    return unary_union([Polygon(h) for P in p2.polygons_full for h in P.interiors])


def sectors(free):
    """contiguous free runs (degrees) on the circle."""
    n = len(free)
    if all(free):
        return [(0, 360)]
    start = next(i for i in range(n) if not free[i])
    runs, cur = [], None
    for k in range(1, n + 1):
        i = (start + k) % n
        if free[i] and cur is None:
            cur = i
        if not free[i] and cur is not None:
            runs.append((cur, (i - cur) % n))
            cur = None
    return runs


def main(cache):
    cm = json.loads((HERE / "core_map.json").read_text())
    S = json.loads((cache / "scene.json").read_text()); z = np.load(cache / "meshes.npz")
    win = windows(S, z)
    posts = {r: p for r, p in cm["service"].items() if r.startswith("P_")}
    out = dict(check="8 mm spanner on the M5 posts", assembly=S["assembly"], assembly_sha256=S["assembly_sha256"],
               method=__doc__.strip(), spanners=SPANNERS, posts=[])
    for sname, sp in SPANNERS.items():
        z1 = POST_END + 0.5 + sp["t"]            # spanner band: just above the lug, on the flats
        zs = [POST_END + 0.6, (POST_END + z1) / 2, z1 - 0.1]
        obs = [sections(S, z, zs)]
        for ref, p in cm["parts"].items():
            if ref.startswith("H_MOUNT") or ref.startswith("TP") or p["fp"] == "LINK_M5_STANDOFF":
                continue
            h = TALL.get(ref, HEIGHT.get(p["fp"], 3.0))
            if ZP - h < z1:
                x0, x1, y0, y1 = p["box"]
                obs.append(sbox(x0, y0, x1, y1))
        for ref, p in posts.items():
            obs.append(Point(*p["body"]).buffer(HEX_R))
        for ref, p in posts.items():
            x, y = p["body"]
            O = unary_union([o for o in obs if not o.equals(Point(x, y).buffer(HEX_R))]).buffer(CLEAR)
            # longest spanner (head + handle) that fits at each handle direction, 1 degree steps
            Lmax = []
            for a in range(360):
                u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
                head = Point(x, y).buffer(sp["head"] / 2)
                if head.intersects(O):
                    Lmax.append(0.0); continue
                lo, hi = sp["head"] / 2, 200.0
                for _ in range(14):
                    mid = (lo + hi) / 2
                    tip = np.array([x, y]) + u * mid
                    if LineString([(x, y), tuple(tip)]).buffer(sp["handle"] / 2, cap_style=2).intersects(O):
                        hi = mid
                    else:
                        lo = mid
                Lmax.append(lo)
            Lmax = np.array(Lmax)
            # best 30-degree sector: the shortest of the longest lengths inside it (any hex rotation engages)
            win30 = np.array([min(Lmax[(a + k) % 360] for k in range(31)) for a in range(360)])
            a30 = int(np.argmax(win30)); L30 = float(win30[a30])
            u = np.array([np.cos(np.radians(a30 + 15)), np.sin(np.radians(a30 + 15))])
            end = np.array([x, y]) + u * L30
            seg = LineString([tuple(np.array([x, y]) + u * (sp["head"] / 2 + 3)), tuple(end)])
            over = seg.intersection(win.buffer(-2.0)).length
            where = "out of the body side" if abs(end[1]) > BODY_HW else (
                f"held from below through a floor window ({over:.0f} mm of handle over it)" if over >= 20 else
                "no grip: the handle stays over the floor sheet")
            free = Lmax >= sp["L"]
            fr = sectors(list(free))
            best = max([w for _, w in fr], default=0)
            row = dict(post=ref, spanner=sname, at=[x, y], band_z=[round(POST_END + 0.5, 2), round(z1, 2)],
                       full_length_free_sectors_deg=fr, widest_full_length_deg=best,
                       best_30deg_sector_from_deg=a30, longest_in_that_sector_mm=round(L30, 1),
                       handle_end=np.round(end, 1).tolist(), handle_end_is=where,
                       missing_mm=round(max(0.0, sp["L"] - L30), 1), fits=L30 >= sp["L"])
            out["posts"].append(row)
            print(f"{ref:14s} {sname:36s} full length over {best:3d} deg; best 30-deg sector at {a30:3d}-{a30 + 30:3d} deg "
                  f"takes {L30:5.1f} of {sp['L']:.0f} (end {where})")
    (ROOT / "checks/fastcheck-spanner-asm_lite_E_e.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
