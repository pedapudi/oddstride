#!/usr/bin/env python3
"""Composite (print + 6061) section check of the shin at 2 x operating, same load model and stress sum as
scratch/shin2/sections_gov.py (s_lat + s_sag + s_ax at the extreme printed fibres, both halves one section), with the
aluminium spine transformed by n = E_6061 / E_print = 69 / 5 = 13.8 (strain compatibility; print E 5 GPa assumed).
usage: comp.py INNER.stl OUTER.stl SPINE.stl[,SPINE2.stl] [--tag NAME] [--n 13.8] [--yield 276]
   or  comp.py INNER.stl OUTER.stl none  (print only, same output format)
Stations z -172 .. -321 every 1 mm (the stub inside the foot socket included). Writes scratch/shin_spine/comp_<tag>_<case>_<zc>.txt"""
import sys, os, numpy as np, trimesh
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
N_MOD = float(opt('--n', '13.8')); YLD = float(opt('--yield', '276')); TAG = opt('--tag', 'x')
pr = [trimesh.load(a[0]), trimesh.load(a[1])]
SPEC = None
if a[2].startswith('spec:'):
    import json; from shapely.geometry import box as _box
    SPEC = json.load(open(a[2][5:])); al = []
    for e in SPEC:
        if e['type'] == 'xz': e['P'] = Polygon(e['outline'], e.get('holes', []))
else:
    al = [] if a[2] == 'none' else [trimesh.load(f) for f in a[2].split(',')]
def spec_sect(z):
    from shapely.geometry import box as _box
    out = []
    for e in SPEC:
        if e['type'] == 'xz':
            ln = e['P'].intersection(_box(-100, z - 1e-4, 100, z + 1e-4))
            for g in getattr(ln, 'geoms', [ln]):
                if g.is_empty or g.bounds[2] - g.bounds[0] < 1e-3: continue
                out.append(_box(g.bounds[0], e['y0'], g.bounds[2], e['y1']))
        elif e['z1'] <= z <= e['z0']:
            out.append(_box(e['x0'], e['y0'], e['x1'], e['y1']))
    return unary_union(out) if out else None
ALLOW, ZK, INCL = 15.0, -170.0, np.radians(30.0); M_K = 2 * 1030.0 * 28.0
CASES = [("gov", 300.0, 500.0, True), ("stand", 0.0, 42.0, False), ("abuse", 600.0, 0.0, True)]
def sect(ms, z):
    out = []
    for m in ms:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: continue
        T = np.eye(4); T[2, 3] = -z; p2, _ = s.to_2D(to_2D=T); out += [g.buffer(0) for g in p2.polygons_full]
    if not out: return None
    P = unary_union([g.buffer(0.02) for g in out]).buffer(-0.02)
    return P if not P.is_empty else None
def ring(c):
    x, y = np.asarray(c)[:, 0], np.asarray(c)[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); cr = x * y1 - x1 * y
    return np.array([cr.sum() / 2, ((x + x1) * cr).sum() / 6, ((y + y1) * cr).sum() / 6,
                     ((y * y + y * y1 + y1 * y1) * cr).sum() / 12, ((x * x + x * x1 + x1 * x1) * cr).sum() / 12])
def mom(P):
    t = np.zeros(5)
    if P is None: return t
    for g in (P.geoms if isinstance(P, MultiPolygon) else [P]):
        g = orient(g, 1.0); t += ring(g.exterior.coords) + sum(ring(r.coords) for r in g.interiors)
    return t
def pts(P):
    return np.vstack([np.asarray(g.exterior.coords) for g in (P.geoms if isinstance(P, MultiPolygon) else [P])])
def feat(z):
    if -233 >= z >= -267.75: return "channel"
    if abs(z + 207) <= 6: return "clamp z-207"
    if abs(z + 275) <= 6: return "clamp z-275"
    if z > -184: return "hub/bore"
    if z < -288: return "stub"
    return "blade"
secs = []
for z in np.arange(float(opt("--z0", "-175")), -321.5, -1.0):
    P = sect(pr, z)
    if P is None: continue
    Q = spec_sect(z) if SPEC else (sect(al, z) if al else None)
    if Q is not None: P = P.difference(Q.buffer(0.01)).buffer(0)
    mp, ma = mom(P), mom(Q)
    At = mp[0] + N_MOD * ma[0]; xc = (mp[1] + N_MOD * ma[1]) / At; yc = (mp[2] + N_MOD * ma[2]) / At
    Ixx = mp[3] + N_MOD * ma[3] - At * yc * yc; Iyy = mp[4] + N_MOD * ma[4] - At * xc * xc
    pp = pts(P); cyp, cxp = np.abs(pp[:, 1] - yc).max(), np.abs(pp[:, 0] - xc).max()
    if Q is not None: qa = pts(Q); cya, cxa = np.abs(qa[:, 1] - yc).max(), np.abs(qa[:, 0] - xc).max()
    else: cya = cxa = 0.0
    secs.append((z, mp[0], ma[0], At, Ixx, Iyy, cyp, cxp, cya, cxa, pp - [xc, yc]))
summary = []
for cname, FL, N, knee in CASES:
    for ZC in (-318.0, -340.0):
        Fn = N * np.sin(INCL); Fk = M_K / (ZK - ZC) if knee else 0.0; FS = max(Fn, Fk); AX = N * np.cos(INCL)
        L = [f"case {cname}: F_lat {FL:.0f} N, N {N:.0f} N, load z {ZC:.0f}; axial {AX:.0f} N; F_sag {FS:.0f} N; n {N_MOD}; spine {a[2]}",
             "    z  A_pr  A_al    Ixx_t    Iyy_t  M_lat  M_sag | print s_lat s_sag s_ax  SUM  (pointwise) | 6061 s_max  margin"]
        R = []
        for z, Ap, Aa, At, Ixx, Iyy, cyp, cxp, cya, cxa, rel in secs:
            if z < ZC + 0.5 and ZC == -318.0 and z < -318: continue
            arm = max(z - ZC, 0.0); Ml = FL * arm; Ms = FS * arm
            sl, ss, sa = Ml * cyp / Ixx, Ms * cxp / Iyy, AX / At
            pw = (np.abs(Ml * rel[:, 1] / Ixx) + np.abs(Ms * rel[:, 0] / Iyy)).max() + sa
            alm = N_MOD * (Ml * cya / Ixx + Ms * cxa / Iyy + AX / At) if Aa > 0 else 0.0
            R.append((z, Ap, Aa, At, Ixx, Iyy, Ml / 1e3, Ms / 1e3, sl, ss, sa, sl + ss + sa, pw, alm))
            L.append(f"{z:6.0f} {Ap:5.0f} {Aa:5.0f} {Ixx:8.0f} {Iyy:8.0f} {Ml/1e3:6.1f} {Ms/1e3:6.1f} | {sl:6.2f} {ss:5.2f} {sa:4.2f} {sl+ss+sa:6.2f} ({pw:5.2f}) |"
                     + (f" {alm:6.1f}  x{YLD/alm:4.1f}" if Aa > 0 else "    -"))
        Rr = np.array(R); i = Rr[:, 11].argmax(); j = Rr[:, 13].argmax()
        L.append(f"max print {Rr[i,11]:.2f} MPa at z {Rr[i,0]:.0f} ({feat(Rr[i,0])}), ratio {Rr[i,11]/ALLOW:.2f}; 6061 max {Rr[j,13]:.1f} MPa at z {Rr[j,0]:.0f}"
                 + (f", margin x{YLD/Rr[j,13]:.2f} on {YLD:.0f}" if Rr[j, 13] > 0 else ""))
        bad = Rr[Rr[:, 11] > ALLOW]
        if len(bad):
            zs = bad[:, 0]; groups = np.split(bad, np.where(np.diff(zs) < -1.5)[0] + 1)
            for g in groups:
                k = g[:, 11].argmax(); L.append(f"   over 15: z {g[0,0]:.0f}..{g[-1,0]:.0f}, peak {g[k,11]:.2f} at {g[k,0]:.0f} ({feat(g[k,0])})")
        else: L.append("   no printed station over 15 MPa")
        open(f"scratch/shin_spine/comp_{TAG}_{cname}_{int(-ZC)}.txt", "w").write("\n".join(L) + "\n")
        summary.append(f"{TAG:10s} {cname:5s} zc {ZC:.0f}: " + L[-1 - (len(bad) and len(groups)) ] .strip() + ("" if not len(bad) else " | " + " | ".join(l.strip() for l in L[-len(groups):])))
print("\n".join(summary))
