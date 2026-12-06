#!/usr/bin/env python3
"""Validate a motor-complex variant against the chassis <-> motor-complex contract (INTERFACES.md,
"Chassis and motor-complex contract").

  TINFOX_PARAMS=params_rs06.json checks/motor_complex.py [--cloud CLOUD.npz] [--skin SKIN.stl]

1. Interface: the fixed chassis values must equal params.json's; the derived motor-side envelope is checked
   against the fixed end frame (roll window, stop bar, inboard limit). Numbers only; one second.
2. Swept clearance (with --cloud): the leg clouds of the variant (scratch/rs06_fit/cloud_variant.py on the
   variant's four-leg lite assembly) are swept over continuous roll between the hard stops (-45 .. +60,
   all postures of the motion set) against the body skin, by scratch/body_form/sweptdist3 at roll_y 78
   (the v4 body), and reported against the 5.25 mm guard.
Exit status 1 if any item fails."""
import json, math, os, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import tinfox_params as T

GUARD = 5.25
FIXED = ("hip_px", "roll_y", "frame_face_x", "frame_t", "hx0", "ear_y", "ear_z", "ear_t", "sleeve_od", "frame_window_r",
         "brg_od", "brg_id", "brg_w", "brg_gap", "barrel_r", "pilot_r", "hip_back_y", "frame_half_y", "frame_z0", "frame_z1",
         "pad_x1", "pad_half_y", "pad_z0", "pad_z1", "deck_z", "floor_z")


def frame_param(name):
    for c in json.loads((ROOT / "parts/chassis_d_end_frame.json").read_text())["commands"]:
        if c["command"] == "parameters.add" and c["params"]["name"] == name:
            return T.evaluate(c["params"]["expression"], {})
    raise KeyError(name)


def interface():
    v = T.values()
    ov = os.environ.pop("TINFOX_PARAMS", None)
    base = T.values()
    if ov:
        os.environ["TINFOX_PARAMS"] = ov
    rows = []
    for k in FIXED:
        rows.append((f"fixed {k}", abs(v[k] - base[k]) < 1e-9, f"{v[k]:.2f} (contract {base[k]:.2f})"))
    # roll motor and the housing pilot pass the R42.8 window with 1.5 mm radial clearance
    need = max(v["roll_m_r"], v["pilot_r"]) + 1.5
    rows.append(("roll motor in the frame window", need <= v["frame_window_r"] + 1e-9,
                 f"motor r {v['roll_m_r']:.2f} + 1.5 = {need:.2f} vs window R{v['frame_window_r']:.2f}"))
    # hip motor inboard of the leg frame no further than hip_back_y (FL-FR gap, head package)
    back = v["hip_out_y"] - v["hip_m_depth"]
    rows.append(("hip motor inboard limit", back >= v["hip_back_y"] - 1e-9,
                 f"rear at y {back:.2f} vs limit {v['hip_back_y']:.2f}; FL-FR motor gap {2*(v['roll_y'] + back):.1f} at roll_y {v['roll_y']:.0f}, "
                 f"{2*(78 + back):.1f} at 78"))
    # cup -X reach against the end-frame stop bar (bar ends 1 mm short of the cup)
    # (the bar spans X ef_stop_x0 .. ef_stop_x1 inboard of |Y| = roll_y - ef_stop_r cos(ef_stop_b)): the cup must either
    # end 1 mm short of it in X, or keep its back rim 1 mm outboard of the bar's inner edge
    x1 = frame_param("ef_stop_x1"); reach = v["hip_px"] - v["cup_r_out"]
    bar_y = -frame_param("ef_stop_r") * math.cos(frame_param("ef_stop_b"))      # bar inner edge, leg y
    ok_x, ok_y = reach >= x1 + 1.0 - 1e-9, v["cup_back_y"] >= bar_y + 1.0 - 1e-9
    rows.append(("cup clear of the stop bar", ok_x or ok_y,
                 f"cup -X extreme X {reach:.2f} vs bar end X {x1:.2f} + 1 ({'clear' if ok_x else 'inside by %.2f' % (x1 + 1 - reach)}); "
                 f"cup back rim y {v['cup_back_y']:.2f} vs bar edge y {bar_y:.2f} + 1 ({'clear' if ok_y else 'inside'})"))
    # stator screws: M3 x 8 through the 6 flange less the 3.4 counterbore engages 4.6 <= tap depth
    for j in ("hip", "knee"):
        rows.append((f"{j} stator tap depth", v[f"{j}_m_thread"] >= 4.6, f"tap {v[f'{j}_m_thread']:.1f} >= 4.6 engagement"))
    return rows


def swept(cloud, skin):
    import numpy as np, trimesh
    sys.path.insert(0, str(ROOT / "scratch/body_form"))
    import sweptdist2 as s2
    s2._c = np.load(cloud); s2._T = {}
    import sweptdist3
    m = trimesh.load(skin); P, _ = trimesh.sample.sample_surface_even(m, 60000); P = np.vstack([P, m.vertices])
    w = dict(fold=(-45., 60.), full=(-45., 60.))
    d = np.minimum(sweptdist3.swept(P, 78., ("FL", "FR"), **w), sweptdist3.swept(P, 78., ("RL", "RR"), **w))
    i = int(np.argmin(d)); low = P[d < GUARD]
    where = (f"; under the guard: X {low[:, 0].min():.0f}..{low[:, 0].max():.0f}, |Y| {np.abs(low[:, 1]).min():.0f}.."
             f"{np.abs(low[:, 1]).max():.0f}, Z {low[:, 2].min():.0f}..{low[:, 2].max():.0f}" if len(low) else "")
    return [("swept clearance to the body", d.min() >= GUARD,
             f"min {d.min():.2f} mm at {np.round(P[i], 1).tolist()}; {(d < GUARD).sum()} of {len(d)} samples under {GUARD}{where}")]


if __name__ == "__main__":
    a = sys.argv[1:]
    rows = interface()
    if "--cloud" in a:
        skin = a[a.index("--skin") + 1] if "--skin" in a else str(ROOT / "scratch/body_form/out_C_skin.stl")
        rows += swept(a[a.index("--cloud") + 1], skin)
    print(f"variant: {T.variant_tag() or 'baseline'}  motors: {T.selection()}")
    for name, ok, note in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {note}")
    sys.exit(0 if all(ok for _, ok, _ in rows) else 1)
