#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Core cable routes in the closed body (belly and nose on): does each thick cable fit along its path?

Each cable is a centre line through corner points, every corner rounded at the bend radius given for it (stated
against 5 x the outer diameter, D41's working assumption). Spheres of the cable's radius every 1 mm along the line are
tested against every body of the assembly (fastcheck cache of build/asm_lite_E_e) and against the core's underside:
the board and plate as one slab (x +-65, y +-58, z -25.33..-16.13) and every footprint courtyard from core_map.json
as a block hanging to its part height (heights by part type below; small SMD parts 3 mm). The first and last few
mm (the cable's own lug or plug) skip the item it is fixed to.

Not modelled, so the routes end at them: the pack adapters (leads end at the pack's underside, where the adapter sits),
the breakouts' input posts (the leads end at the breakout's face) and PDN2's link plug (the link ends over PDN2's
top edge). Writes checks/fastcheck-core-routes-asm_lite_E_e.json.
"""
import json, math, sys, pathlib
import numpy as np, fcl
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "checks"))
import fastcheck_kernels as K

ZP, ZPLATE = -25.33, -16.13
HEIGHT = {"CP_Radial_D12.5mm_P5.00mm": 17.0, "CP_Radial_D8.0mm_P3.50mm": 11.5, "CP_Radial_D6.3mm_P2.50mm": 11.0,
          "FUSE_ATO_BODY": 18.5, "FUSE_CLIP_ATO_L": 9.0, "FUSE_CLIP_ATO_R": 9.0, "LINK_M5_STANDOFF": 14.0,
          "PAC05_Vertical_7.62": 13.0, "KF950-9.5-2P": 10.0, "XT30PW-2P2-M": 10.0, "L_TaiTech_TMPC1265_13.5x12.5mm": 6.2,
          "IND_CDRH105": 5.4, "TO-263-3_TabPin2": 4.8, "TO-263-7_TabPin8": 4.8, "Infineon_PG-HSOF-8-1": 2.4,
          "SK12D07VG3": 6.0}
TALL = {"C_PROT_DAMP": 25.0}        # 12.5 x 25 (parts.csv)
OFF = {"Core", "CoreCap"}           # replaced by the slab and the footprint blocks


def lug_block(x, y):
    """M5 ring lug and its M5 x 8 with washers under a post: Ø12 from the post end down to the bolt head."""
    return (x - 6, x + 6, y - 6, y + 6, ZP - 22.2, ZP - 14.0)


# ---------------------------------------------------------------- the routes
# (name, outer diameter, bend radius, start item, end item, corner points); corners are rounded at the bend radius
R8, R10, R12, R16 = 6.5, 5.3, 3.8, 6.0       # 8 AWG, 10 AWG, 12 AWG silicone; link: 2 x 16 AWG + GH5 lead bundle
ROUTES = [
    # battery -: lug pointing toward (90.8, 59), under the KF950, out past the board's front-left corner into the free
    # corner beside the front breakout (x 65..117, y 40..64), up, then rear along the left wall above the plate (y 59,
    # z 16, outboard of the Orange Pi) and up through the deck's left notch to the left pack's front end
    ("battery-", R8, 32.5, "P_BAT_MINUS", "Pack", [(71.9, 34.6, -43), (90.8, 59, -43), (90.8, 59, 16), (-68, 59, 16), (-68, 59, 57)]),
    # battery +: lug pointing -x; S-bend under the board's right half (only low parts there) to the right channel below
    # the plate, rear past the link plugs, up the column behind the booster and through the deck's right notch
    ("battery+", R8, 32.5, "P_BAT_PLUS", "Pack", [(30, -31, -43), (12, -31, -43), (-20, -61.5, -43), (-106, -61.5, -43), (-106, -61.5, 57)]),
    # outputs to the rear breakout: one lug of each post pointing -x straight to the breakout's face (x -90)
    ("out+ rear", R10, 26.5, "P_OUT_PLUS", "BreakoutRear", [(-79, 43, -42), (-90.5, 43, -42)]),
    ("out- rear", R10, 26.5, "P_OUT_MINUS", "BreakoutRear", [(-79, 20, -42), (-90.5, 20, -42)]),
    ("out-2 rear", R10, 26.5, "P_OUT_MINUS_2", "BreakoutRear", [(-79, -3, -42), (-90.5, -3, -42)]),
    # outputs to the front breakout, the second lug of each post:
    # + : lug toward +x+y past the board's left edge, forward beside it, up above the plate and over to the breakout's
    #     +y end (its input posts are not placed; the lead ends at that face)
    ("out+ front", R10, 26.5, "P_OUT_PLUS", "BreakoutFront", [(-30.9, 56, -42), (-15, 62.3, -42), (20, 62.3, -42), (45, 62.3, 26),
                                                              (102, 62.3, 26), (102, 43.2, 5)]),
    # - : under the board between the BAT- post and the KF950, stepping up over the BAT- lug at x 55
    ("out- front", R10, 26.5, "P_OUT_MINUS", "BreakoutFront", [(-27.5, 20, -42), (0, 25, -42), (30, 25, -42), (55, 25, -35), (90.5, 25, -35)]),
    # -2: under the board between the BAT+ lead and the BAT- post
    ("out-2 front", R10, 26.5, "P_OUT_MINUS_2", "BreakoutFront", [(-28, -3, -42), (-10, -14, -42), (40, -14, -42), (70, -20, -42), (90.5, -20, -42)]),
    # link to PDN2 (2 x 16 AWG, OD 2.3 each, and the GH5 lead, taken as a 6 mm bundle; bend ratios below are of the
    # bundle, 2.6 times that for each 16 AWG wire): plug back at x -82 with the rear breakout 8 mm behind it, so it
    # turns at once toward -y, out past the GH5,
    # the column behind the booster beside battery +, across under the deck over the rear breakout, forward beside the
    # booster, up past the deck's front edge to PDN2's top edge (its plug is not placed; the lead ends over PDN2)
    ("link", R16, 30.0, "J_LINK_PWR", "PDN2", [(-82, -33, -30), (-86.5, -33, -30), (-86.5, -50, -30), (-108, -50, -30),
                                               (-108, -50, 42, 12.0), (-108, 2, 42, 12.0), (-20, 2, 42), (-20, 2, 55, 8.0), (-20, -40, 55)]),
    # brake resistor: KF950 wires leave along +x, rise before the front breakout, over it under the logic board, through
    # the front tunnel end wall's grommet and down to the resistor land on the front frame (x 160.8, y +-10, z -30..-12)
    ("brake", R12, 19.0, "J_BRAKE_DUMP", "resistor", [(65, 39.5, -30), (85, 39.5, -30), (85, 39.5, 38), (105, 10, 38), (135, 10, 38),
                                                       (135, 10, -21), (158, 10, -21)]),
]


def fillet_path(pts, R, step=1.0):
    """Corner points -> samples along straight runs joined by arcs of radius R (the largest that fits is used where
    two corners are too close; the radius used is returned per corner)."""
    Rs = [p[3] if len(p) > 3 else R for p in pts]
    P = [np.array(p[:3], float) for p in pts]
    if len(P) == 2:
        n = max(2, int(np.linalg.norm(P[1] - P[0]) / step) + 1)
        return np.linspace(P[0], P[1], n), []
    out, used = [P[0]], []
    cur = P[0]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u = (b - a) / np.linalg.norm(b - a); v = (c - b) / np.linalg.norm(c - b)
        th = math.acos(max(-1, min(1, float(u @ v))))
        if th < 1e-6:
            continue
        R = Rs[i]
        t = R * math.tan(th / 2)
        lim = min(np.linalg.norm(b - a) / (2 if i > 1 else 1), np.linalg.norm(c - b) / (2 if i < len(P) - 2 else 1))
        r = R if t <= lim else lim / math.tan(th / 2)
        t = r * math.tan(th / 2)
        p0, p1 = b - u * t, b + v * t
        n = max(2, int(np.linalg.norm(p0 - cur) / step) + 1)
        out += list(np.linspace(cur, p0, n))[1:]
        # arc from p0 to p1 about centre
        w = v - u; w /= np.linalg.norm(w)
        cen = b + w * (r / math.cos(th / 2))
        e0 = (p0 - cen) / r; e1 = (p1 - cen) / r
        m = max(3, int(r * th / step) + 1)
        for s in np.linspace(0, 1, m)[1:]:
            q = math.sin((1 - s) * th) * e0 + math.sin(s * th) * e1
            out.append(cen + r * q / math.sin(th))
        used.append(round(r, 1)); cur = p1
    n = max(2, int(np.linalg.norm(P[-1] - cur) / step) + 1)
    out += list(np.linspace(cur, P[-1], n))[1:]
    return np.array(out), used


def boxes_from_core(cm):
    out = [("CoreBoard", (-65, 65, -58, 58, ZP, ZPLATE))]
    for ref, p in cm["parts"].items():
        if ref.startswith("H_MOUNT") or ref.startswith("TP"):
            continue
        h = TALL.get(ref, HEIGHT.get(p["fp"], 3.0))
        x0, x1, y0, y1 = p["box"]
        out.append((ref, (x0, x1, y0, y1, ZP - h, ZP)))
        if p["fp"] == "LINK_M5_STANDOFF":
            out.append((ref + " lug", lug_block(*p["body"])))
    return out


def box_obj(b):
    import trimesh
    x0, x1, y0, y1, z0, z1 = b
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return fcl.CollisionObject(K.bvh(np.asarray(m.vertices, float), np.asarray(m.faces)))


def main(cache):
    cm = json.loads((HERE / "core_map.json").read_text())
    S = json.loads((cache / "scene.json").read_text()); z = np.load(cache / "meshes.npz")
    obs = []
    for i, b in enumerate(S["bodies"]):
        if b["name"] in OFF:
            continue
        v = z[f"v{i}"].astype(float)
        obs.append((b["name"], fcl.CollisionObject(K.bvh(v, z[f"f{i}"])), v.min(0), v.max(0)))
    for n, b in boxes_from_core(cm):
        obs.append((n, box_obj(b), np.array(b[0::2]), np.array(b[1::2])))
    rows = []
    for name, od, R, a, e, pts in ROUTES:
        P, used = fillet_path(pts, R)
        L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        r = od / 2
        worst = (1e9, None, None)
        for k, p in enumerate(P):
            s = fcl.CollisionObject(fcl.Sphere(r), fcl.Transform(p))
            end = k < 4 or k > len(P) - 5
            for n, o, lo, hi in obs:
                if (lo > p + r + 30).any() or (hi < p - r - 30).any():
                    continue
                if end and (n.startswith(a) or n.startswith(e) or n == "CoreBoard"):
                    continue
                d, _ = K.dist(s, o)
                if d < worst[0]:
                    worst = (d, n, np.round(p, 1).tolist())
        ok = worst[0] > 0.05       # mesh chord 0.05: below this the cable is taken to touch
        rows.append(dict(cable=name, od_mm=od, bend_r_wanted=R, bend_r_used=used, r_over_od=[round(u / od, 1) for u in used],
                         length_mm=round(L), from_=a, to=e, clear_mm=round(worst[0], 2), nearest=worst[1], at=worst[2], ok=bool(ok)))
        print(f"{name:12s} OD {od:3.1f} bends {used} ({[round(u / od, 1) for u in used]} x OD) length {L:4.0f}  "
              f"{'ok ' if ok else 'HIT'} {worst[0]:6.2f} to {worst[1]} at {worst[2]}")
    out = dict(check="core cable routes, closed body", assembly=S["assembly"], assembly_sha256=S["assembly_sha256"],
               method=__doc__.strip(), heights_mm=HEIGHT, routes=rows, all_ok=all(r["ok"] for r in rows))
    (ROOT / "checks" / "fastcheck-core-routes-asm_lite_E_e.json").write_text(json.dumps(out, indent=1))
    print("all ok" if out["all_ok"] else "FAILURES")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
