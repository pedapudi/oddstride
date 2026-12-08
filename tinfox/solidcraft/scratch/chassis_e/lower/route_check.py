#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Core cable routes in the closed body (belly and nose on): does each thick cable fit along its path?

The routes are in routes.py (the same centre lines fit.py models as pipes): every corner rounded at 2 x the cable's
outer diameter (D41), straight runs kept past each lug's or plug's heat-shrink. Spheres of the cable's radius every
1 mm along the line are tested against every body of the assembly (fastcheck cache of build/asm_lite_E_e; the cable
pipes themselves left out) and against the core's underside: the board and plate as one slab (x +-65, y +-58,
z -25.33..-16.13) and every footprint courtyard from core_map.json as a block hanging to its part height (heights by
part type below; small SMD parts 3 mm). Along each end's straight run the item it is fixed to (lug post, plug, pack,
board) is skipped. Each cable is also checked against the other cables (centre-line distance less the two radii).
Writes checks/fastcheck-core-routes-asm_lite_E_e.json with each cable's length, bend radii and smallest clearance.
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


import routes as RT
# lengths before the 2 x OD re-route (5 x OD radii; the old routes started 26 mm out from the posts and ended at the
# pack underside, the breakout face or over PDN2), for the report
BEFORE = {"battery-": 253, "battery+": 235, "out+ rear": 12, "out- rear": 12, "out-2 rear": 12, "out+ front": 189,
          "out- front": 119, "out-2 front": 122, "link": 284, "brake": 204}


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
        if b["name"] in OFF or b["name"].startswith("Cable_"):
            continue
        v = z[f"v{i}"].astype(float)
        obs.append((b["name"], fcl.CollisionObject(K.bvh(v, z[f"f{i}"])), v.min(0), v.max(0)))
    for n, b in boxes_from_core(cm):
        obs.append((n, box_obj(b), np.array(b[0::2]), np.array(b[1::2])))
    rows, samples = [], {}
    for r in RT.ROUTES:
        name, kind, a, e = r["name"], r["kind"], r["a"], r["e"]
        od, Rw = RT.OD[kind], RT.R[kind]
        P, used, L, st0, st1 = RT.sample(r["pts"], Rw)
        samples[name] = (P, od / 2)
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        rad = od / 2
        worst = (1e9, None, None)
        hits = {}
        for k, p in enumerate(P):
            s = fcl.CollisionObject(fcl.Sphere(rad), fcl.Transform(p))
            near0, near1 = cum[k] <= max(r["s0"], 4), cum[-1] - cum[k] <= max(r["s1"], 4)
            for n, o, lo, hi in obs:
                if (lo > p + rad + 30).any() or (hi < p - rad - 30).any():
                    continue
                if (near0 and (n.startswith(a) or n == "CoreBoard")) or (near1 and (n.startswith(e) or n == "CoreBoard")):
                    continue
                if (near0 or near1) and (n.startswith("Pack") or n.startswith("ContactBlock") or n.startswith("Dock")) and "Pack" in (a, e):
                    continue
                d, _ = K.dist(s, o)
                if d <= 0.05 and n not in hits:
                    hits[n] = np.round(p, 1).tolist()
                if d < worst[0]:
                    worst = (d, n, np.round(p, 1).tolist())
        ok = worst[0] > 0.05       # mesh chord 0.05: below this the cable is taken to touch
        bend_ok = all(u >= Rw - 0.05 for u in used if u is not None)
        rows.append(dict(cable=name, kind=kind, od_mm=od, bend_r_wanted=Rw, bend_r_used=[round(u, 1) for u in used],
                         r_over_od=[round(u / od, 2) for u in used], length_mm=round(L), length_before_mm=BEFORE.get(name),
                         straight_start_mm=round(st0, 1), straight_start_wanted_mm=r["s0"], straight_end_mm=round(st1, 1),
                         straight_end_wanted_mm=r["s1"], from_=a, to=e, clear_mm=round(worst[0], 2), nearest=worst[1],
                         at=worst[2], hits=hits, ok=bool(ok), bends_ok=bool(bend_ok)))
        print(f"{name:15s} OD {od:3.1f} bends {[round(u, 1) for u in used]} length {L:4.0f} (before {BEFORE.get(name, '-')}) "
              f"straights {st0:4.1f}/{st1:4.1f}  {'ok ' if ok else 'HIT'} {worst[0]:6.2f} to {worst[1]} at {worst[2]}"
              + (f"\n{'':17s}hits: " + "; ".join(f"{n} {v}" for n, v in hits.items()) if hits else ""))
    # cable against cable
    names = list(samples)
    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            (A, ra), (Bp, rb) = samples[names[i]], samples[names[j]]
            if (A.min(0) > Bp.max(0) + ra + rb).any() or (Bp.min(0) > A.max(0) + ra + rb).any():
                continue
            d = np.linalg.norm(A[:, None, :] - Bp[None, :, :], axis=2)
            k = np.unravel_index(np.argmin(d), d.shape)
            gap = float(d[k]) - ra - rb
            ra_, rb_ = RT.route(names[i]), RT.route(names[j])
            if ra_["a"] == rb_["a"] and min(np.linalg.norm(A[k[0]] - A[0]), np.linalg.norm(Bp[k[1]] - Bp[0])) <= max(ra_["s0"], rb_["s0"]):
                continue           # two lugs on one post: their barrels part along their straights
            if gap < 0.5:
                pairs.append(dict(a=names[i], b=names[j], gap_mm=round(gap, 2), at=np.round(A[k[0]], 1).tolist()))
                print(f"  cables {names[i]} / {names[j]}: gap {gap:5.2f} at {np.round(A[k[0]], 1).tolist()}")
    out = dict(check="cable routes, closed body", assembly=S["assembly"], assembly_sha256=S["assembly_sha256"],
               method=__doc__.strip(), heights_mm=HEIGHT, routes=rows, cable_pairs_under_0p5=pairs,
               all_ok=all(r["ok"] for r in rows) and not [q for q in pairs if q["gap_mm"] < 0])
    (ROOT / "checks" / "fastcheck-core-routes-asm_lite_E_e.json").write_text(json.dumps(out, indent=1))
    print("all ok" if out["all_ok"] else "FAILURES")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
