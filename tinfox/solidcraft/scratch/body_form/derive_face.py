"""v4 face: the face may not pass the front edge of the front thigh disks. For each camera width, find the lowest lens
height whose reserve (lens 2.9 behind the face: 0.5 air + 2.4 wall) clears
  legs (motion set, roll -45..+60, guard 5.25 + wall 3.4), the R70 fold lane, the depth view, and the static poses.
Widths: the design reserve (100 x 30 x 30 + 20 USB, Y +-60) and a 50 mm-baseline D435i (90 x 25 x 25 + right-angle
USB-C, Y +-57). Writes derive_face.json."""
import numpy as np, json, math
import derive_cam as dc      # reuses its kinematics, sweeps and pose clouds (its own scan is skipped by argv)
from sweptdist2 import swept
kin = dc.kin
# thigh disk front edge: FL thigh vertices near hip height at the stand pose (the disk is round about the hip axis)
lab, q0 = next(dc.poses(kin)); D = kin.deltas(q0); xs = []
for nm, (o, V, F) in dc.meshes.items():
    if kin.occ[o].startswith('FL_thigh'):
        M = D[o]; Q = V @ M[:3, :3].T + M[:3, 3]; m = np.abs(Q[:, 2]) < 25; xs.append(Q[m, 0].max() if m.any() else -1e9)
XF = float(max(xs)); print('thigh disk front edge X', round(XF, 1), flush=True)
def box(x, zL, W, H, Dp):
    n, u = dc.frame(zL)
    A, B, Y = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 7), np.linspace(-W, W, 25), indexing='ij')
    P = np.array([x, 0, zL])[None] - A.reshape(-1, 1) * Dp * n + B.reshape(-1, 1) * H * u; P[:, 1] = Y.reshape(-1); return P
out = dict(face_bound=round(XF, 1), rows=[])
for name, W, H, Dp in (('reserve 100x30x30+USB', 60., 15., 30.), ('D435i 90x25x25+USB', 57., 12.5, 25.)):
    xl = XF - 2.9
    for zL in np.arange(70., 106., 2.):
        P = box(xl, zL, W, H, Dp)
        legs = float(swept(P, 78., ('FL', 'FR'), fold=(-45, 60), full=(-45, 60), step=1.5).min())
        lane = float(dc.lane_d(P).min()); view = dc.view_ok(xl, zL)
        st = {k: round(float(t.query(P)[0].min()), 1) for k, t in dc.TREES.items()}
        ok = legs >= 8.65 and lane >= 5.4 and view and min(st.values()) >= 8.65
        r = dict(cam=name, lens_x=round(xl, 1), zL=float(zL), legs=round(legs, 1), lane=round(lane, 1), view=view, static=st, ok=ok)
        print(r, flush=True); out['rows'].append(r)
        if ok: break
json.dump(out, open('derive_face.json', 'w'), indent=1)
