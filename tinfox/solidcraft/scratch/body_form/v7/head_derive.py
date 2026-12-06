"""L2 head lidar pitch from the view (owner brief 2026-12-06). Hemisphere about the L2 +z axis, plus 6 deg below its
optical plane in negative-angle mode: a point P is in view when angle(P - O, a) <= 96 deg.
Given the optical centre O (from the head stack), the pitch beta (axis below horizontal, forward) is the largest that
keeps the standing front legs (nominal stand, stand pose rows[0]) out of view; the near-ground boundary follows."""
import sys, json, numpy as np, os
os.chdir('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form'); sys.path.insert(0, os.getcwd())
from common import *
kin, meshes = kinematics()
rows = json.loads((ROOT / 'checks/fastcheck-sweep-asm_lite_p1.json').read_text())['rows']
LEG = []
for l in ('FL', 'FR'):
    st = rows[0]['joints_deg'][l]; D = kin.deltas({l: kin.sc_values(l, (0, st[1], st[2]))})
    for nm, (o, V_, F_) in meshes.items():
        if not kin.occ[o].startswith(l + '_'): continue
        M = D[o].copy(); M[1, 3] += 10 if l[1] == 'L' else -10
        LEG.append(V_ @ M[:3, :3].T + M[:3, 3])
LEG = np.vstack(LEG)
GROUND = -297.4
print('front leg extent at stand: X', LEG[:, 0].min().round(1), LEG[:, 0].max().round(1), 'Z', LEG[:, 2].min().round(1), LEG[:, 2].max().round(1))
c6 = np.cos(np.radians(96))
def margin(O, beta):
    a = np.array([np.cos(np.radians(beta)), 0, -np.sin(np.radians(beta))]); d = LEG - O
    cosang = d @ a / np.linalg.norm(d, axis=1)
    return float(np.degrees(np.arccos(cosang.max())) - 96)       # >= 0: legs out of view
def ground_x(O, beta):          # nearest ground point straight ahead inside the 96 deg cone (in the XZ plane)
    t = np.radians(beta + 96 - 90)  # boundary ray below horizontal pointing backward-down: angle from -Z
    h = O[2] - GROUND
    # boundary ray in XZ plane on the lower side: direction at angle (96 deg) from axis, rotated toward -Z
    ang = np.radians(-beta - 96)     # from +X
    dx, dz = np.cos(ang), np.sin(ang)
    return float(O[0] + dx * h / -dz)
out = {}
for XO, ZO in [(float(a), float(b)) for a in sys.argv[1::2] for b in sys.argv[2::2]][:1] or [(330., 64.)]:
    O = np.array([XO, 0., ZO]); best = None
    for beta in np.arange(0, 60.5, 0.5):
        if margin(O, beta) >= 2.0: best = beta
    out = dict(O=[XO, ZO], beta_max=best, ground_x=round(ground_x(O, best), 1), margin=round(margin(O, best), 2),
               ground_ahead_of_feet=round(ground_x(O, best) - 210.9, 1),
               legs=dict(x=[float(LEG[:, 0].min()), float(LEG[:, 0].max())]))
    for b in (0, 10, 20, 30, 40): out[f'beta{b}'] = dict(margin=round(margin(O, b), 2), ground_x=round(ground_x(O, b), 1))
    print(json.dumps(out))
json.dump(out, open('v7/head_derive.json', 'w'), indent=1)
