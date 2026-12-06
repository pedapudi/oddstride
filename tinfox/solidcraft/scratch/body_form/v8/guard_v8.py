"""L2 guard bail sizing (face-first fall) and the head-module load path. Method:
1. Fall: the robot pitches about the front feet line (X 210.9, Z -297.4) from the tipping point (CoG over the feet) at
   rest. The guard touches when the ground line through the pivot reaches the guard's lowest-elevation point. KE at
   contact = m g dh; rotation about the pivot gives the contact speed and the effective mass at the guard m_eff = I/r^2.
2. Strike (owner brief): F = 3 g x m_eff along the ground normal at the contact angle (stop distance it implies stated),
   plus friction mu 0.3 across the bail plane as a margin (the contact point moves along the normal, so no sliding).
3. Bail = U frame: crossbar span 2 GY between legs, legs GS long fixed in the bracket (rotational springs 4EI/L).
   Candidate stock sections, allowable = yield / 1.5; the lightest passing tapped-end rod is chosen.
4. Load path: legs bear on the 5052 bracket (cantilever from the plate's front edge), the bracket on the sensor plate's
   tabs, the plate to the cradle pad (2 M4). The L2 sits on the bracket's other face and carries none of it.
Robot: 16.7 kg, CoG at (0, 0, 0) +- the v8 head shift; pitch inertia about the CoG 0.25 kg m^2 (v7 estimate)."""
import json, math, numpy as np, trimesh
P = json.load(open('body_v8_params.json'))
G, PIV = 9.81, np.array([210.9, -297.4])
M_R, I_CG, CG = 16.7, 0.25, np.array([0.0, 0.0])
bail = trimesh.load('out/GuardBail.stl'); l2 = [trimesh.load(f'out/{n}.stl') for n in ('L2Head', 'L2Window', 'L2Base')]
head = trimesh.load('out/HeadShell.stl')
def elev(V): f = V[:, 0] > PIV[0]; return np.degrees(np.arctan2(V[f, 2] - PIV[1], V[f, 0] - PIV[0]))
eb = elev(bail.vertices); i = int(np.argmin(eb)); pc = bail.vertices[bail.vertices[:, 0] > PIV[0]][i]
e_l2 = min(elev(m.vertices).min() for m in l2); e_hd = elev(head.vertices).min()
phi = math.radians(float(eb.min()))                    # ground line angle at contact (body frame)
rc = np.array([pc[0], pc[2]]) - PIV; r_c = np.linalg.norm(rc) / 1000
rg = CG - PIV; r_g = np.linalg.norm(rg) / 1000; ang_g = math.atan2(rg[1], rg[0])
h0 = r_g; h1 = r_g * math.sin(ang_g - phi)              # CoG height above the pivot at tipping and at contact
KE = M_R * G * (h0 - h1)
I_p = I_CG + M_R * r_g ** 2
w = math.sqrt(2 * KE / I_p); v = w * r_c; m_eff = I_p / r_c ** 2
F = 3 * G * m_eff; stop = v ** 2 / (2 * 3 * G) * 1000
n_g = np.array([-math.sin(phi), math.cos(phi)])        # ground normal (pushes the guard toward the body side)
b = math.radians(P['BETA']); axv = np.array([math.cos(b), -math.sin(b)])
cos_axial = float(-n_g @ axv)
MU = 0.3
Lc, Ll = 2 * P['guard']['GY'], P['guard']['GS']
# candidate US-stock round bar: (name, d, d_in, yield MPa, E MPa, density g/cc, ends, minimum elongation % in the temper
# bent). Cold bend at R = GBEND (to the rod axis): outer-fibre strain d / (2 R); it must stay <= min elongation / 1.5.
# Minimums: 6061-T6 rod 10 % (ASTM B221), 6061-O 16 % (bent soft, then solution treated and aged to T6), 304 / 316
# annealed 40 % (ASTM A276 cond. A), Ti grade 2 20 % (B348), 1018 cold drawn 12 % (A108). Strength in the final temper.
CAND = [('6061-T6 rod 1/4 in', 6.35, 0, 276, 68900, 2.70, 'tapped'), ('6061-T6 rod 5/16 in', 7.94, 0, 276, 68900, 2.70, 'tapped'),
        ('6061-T6 rod 3/8 in', 9.525, 0, 276, 68900, 2.70, 'tapped'), ('304 rod 6 mm', 6.0, 0, 215, 193000, 7.93, 'tapped'),
        ('304 rod 8 mm', 8.0, 0, 215, 193000, 7.93, 'tapped'), ('304 rod 10 mm', 10.0, 0, 215, 193000, 7.93, 'tapped'),
        ('316 rod 3/8 in', 9.525, 0, 205, 193000, 8.0, 'tapped'), ('Ti gr2 rod 5/16 in', 7.94, 0, 275, 105000, 4.51, 'tapped'),
        ('Ti gr2 rod 3/8 in', 9.525, 0, 275, 105000, 4.51, 'tapped'), ('1018 CD rod 5/16 in', 7.94, 0, 370, 200000, 7.87, 'tapped'),
        ('6061-O bent, then T6, rod 3/8 in', 9.525, 0, 276, 68900, 2.70, 'tapped'), ('304 rod 3/8 in', 9.525, 0, 205, 193000, 7.93, 'tapped')]
ELONG = {'6061-T6': 10, '304': 40, '316': 40, 'Ti': 20, '1018': 12, '6061-O': 16}
path_len = 2 * (Ll - P['guard']['GBEND']) + (Lc - 2 * P['guard']['GBEND']) + math.pi * P['guard']['GBEND']
rows = []
for nm, do, di, sy, E, rho, end in CAND:
    A = math.pi / 4 * (do ** 2 - di ** 2); I = math.pi / 64 * (do ** 4 - di ** 4); Z = I / (do / 2)
    k = 4 * E * I / Ll; kr = k * Lc / (2 * E * I)
    M_end = F * Lc / 8 * kr / (kr + 1); M_mid = F * Lc / 4 - M_end
    s_bar = math.hypot(M_mid, MU * F * Lc / 4) / Z
    M_leg = math.hypot(M_end, MU * F / 2 * Ll); s_leg = M_leg / Z + F / 2 / A
    s = max(s_bar, s_leg); ok = s <= sy / 1.5
    defl = F * Lc ** 3 / (192 * E * I) + F / 2 * Ll / (E * A)
    eps = 100 * do / (2 * P['guard']['GBEND']); el = next(v for k, v in ELONG.items() if nm.startswith(k))
    rows.append(dict(section=nm, mass_g=round(A * path_len * rho / 1000, 1), stress_MPa=round(s, 1), allow_MPa=round(sy / 1.5, 1), passes=ok,
                     crossbar_deflection_mm=round(float(defl), 2), ends=end, bend_strain_pct=round(eps, 1), elong_min_pct=el, bends_cold=bool(eps <= el / 1.5)))
best = min((r for r in rows if r['passes'] and r['ends'] == 'tapped' and r['bends_cold']), key=lambda r: r['mass_g'])
# bracket: each leg pushes F/2 at y = GY from the plate's front edge (line support along y = 0); 5052 3.175, b ~ 2 x GY
tb = 3.175; Mb = F / 2 * P['guard']['GY']; s_brk = 6 * Mb / (2 * P['guard']['GY'] * tb ** 2)
# plate: the strike line of action about the pad (X 160, Z 44); plate root depth at the pad end and the 2 M4 pad pair
_r = np.array([pc[0], pc[2]]) - np.array([160.0, 44.0]); d_line = abs(_r[0] * n_g[1] - _r[1] * n_g[0])
M_pad = F * d_line; pl = trimesh.load('out/SensorPlate.stl')
sec = pl.section(plane_origin=[180.0, 0, 0], plane_normal=[1, 0, 0]); zs = sec.vertices[np.abs(sec.vertices[:, 1]) < 2.5][:, 2]; hp = float(zs.max() - zs.min())
s_plate = 6 * M_pad / (4.763 * hp ** 2)
# root block (6061) on the pad: nose-up moment M_pad. Plate-to-block: the plate's bottom edge bears on the slot floor at the
# rear (X 148) and the front cross bolt (X 172) takes the couple in shear; block-to-pad: the block's rear edge (X 146.5)
# bears on the pad and the front screw pair (X 165) takes it in tension, the rear pair (X 157) shares by lever ratio.
A_s4 = 8.78
t_pl = 4.763                                   # 5052 3/16 in plate
V_cross = M_pad / (171.5 - 148.6)               # rear end bears on the closed slot end: no horizontal share in the bolts
T_front = M_pad / (160.0 - 146.5) / 2           # the frame's 2 existing root taps (160, +-28) take the tension alone
root = dict(cross_bolt_shear_N=round(V_cross), cross_bolt_shear_MPa=round(V_cross / A_s4), allow_12_9_shear_MPa=round(0.6 * 1220 / 1.5),
            plate_bearing_MPa=round(V_cross / (4.0 * t_pl)), allow_5052_bearing_MPa=round(1.5 * 193 / 1.5),
            plate_bearing_margin_vs_allowable=round(193 / (V_cross / (4.0 * t_pl)), 2), front_screw_tension_N=round(T_front), front_screw_stress_MPa=round(T_front / A_s4), allow_12_9_proof_MPa=round(970 / 1.5),
            thread_strip_6061_8mm_N=round(0.5 * math.pi * 3.24 * 8.0 * 0.6 * 276), note='12.9 screws in the root block; pad thread engagement 8 of the 8.8 pad')
# 3 g on the head module (inertial, any direction): moment at the pad from the module mass and CoG
gate = json.load(open('gate_v8.json')) if False else None
R = dict(contact_point=[round(float(pc[0]), 1), round(float(pc[1]), 1), round(float(pc[2]), 1)], contact_elev_deg=round(math.degrees(phi), 1),
         L2_elev_deg=round(float(e_l2), 1), headshell_elev_deg=round(float(e_hd), 1), margin_deg=round(float(e_l2) - math.degrees(phi), 1),
         bail_deflection_allowed_before_L2_touches_mm=round(r_c * 1000 * math.radians(float(e_l2) - math.degrees(phi)), 1),
         KE_J=round(KE, 2), I_pivot_kgm2=round(I_p, 2), v_contact_m_s=round(v, 2), m_eff_kg=round(m_eff, 1), F_design_N=round(F), implied_stop_mm=round(stop, 1),
         strike_vs_L2_axis_cos=round(cos_axial, 3), mu=MU, crossbar_span_mm=Lc, leg_mm=Ll, bail_path_mm=round(path_len, 1), candidates=rows, chosen=best,
         bracket=dict(moment_Nmm=round(Mb), stress_MPa=round(s_brk, 1), allow_5052H32_MPa=round(193 / 1.5, 1)),
         plate=dict(strike_moment_at_pad_Nmm=round(M_pad), root_depth_mm=round(hp, 1), stress_MPa=round(s_plate, 1), allow_MPa=round(193 / 1.5, 1)),
         root_block=root,
         bail_to_L2_min_mm=round(float(min(trimesh.proximity.signed_distance(m, bail.vertices[::5]).max() * -1 for m in l2)), 1))
json.dump(R, open('guard_v8.json', 'w'), indent=1); print(json.dumps({k: v for k, v in R.items() if k != 'candidates'}, indent=1))
for r in rows: print(r)
