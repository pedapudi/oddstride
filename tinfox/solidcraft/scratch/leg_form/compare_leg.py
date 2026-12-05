#!/usr/bin/env python3
"""Whole-leg side silhouette and width-law comparison of built leg links against the Fusion leg (form_law.json).

usage: .venv/bin/python scratch/leg_form/compare_leg.py --out IMAGE.png [--pose straight|stand] FILE...
  FILE: built SolidCraft parts (.sc, meshed with bin/sc) or .stl/.step of the leg links in the leg frame (thigh halves,
  fork plates, shin halves, foot). Links are told apart by the file name (thigh / shin / foot). Straight leg only: the
  Fusion outline and law are for the straight leg, so --pose stand is accepted but compares the files as given."""
import sys, json, argparse, pathlib, numpy as np
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import compare as C
from legsec import measure
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

def link_of(f):
    n = pathlib.Path(f).stem.lower()
    return 'thigh' if 'thigh' in n else 'shin' if 'shin' in n else 'foot' if 'foot' in n else 'other'
def rmed(vals, half=3):
    out = []
    for i in range(len(vals)):
        pool = [v for j in range(max(0, i-half), min(len(vals), i+half+1)) for v in vals[j] if v is not None and 2.0 < v < 30.0]
        out.append(float(np.median(pool)) if pool else np.nan)
    o = np.array(out); g = ~np.isnan(o)
    return np.interp(np.arange(len(o)), np.arange(len(o))[g], o[g]) if g.any() else o
def xext(P, z):
    ln = P.intersection(LineString([(-300, z), (300, z)]))
    return (np.nan, np.nan) if ln.is_empty else (-ln.bounds[0], ln.bounds[2])   # rear half, front half

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--pose', default='straight', choices=['straight', 'stand'])
    ap.add_argument('files', nargs='+'); a = ap.parse_args()
    T = json.load(open(H/'targets.json')); L = json.load(open(H/'form_law.json'))
    meshes = [(f, C.load(f)) for f in a.files]; ms = [m for _, m in meshes]
    B = C.silhouette(ms)
    F = unary_union([Polygon(T['outlines_xz'][k]).buffer(0) for k in ('thigh', 'shin', 'foot')])
    F = max(F.geoms, key=lambda g: g.area) if F.geom_type == 'MultiPolygon' else F
    # deviation (signed, + build outside Fusion)
    dev = []
    for p in C.sample(B, 0.5): d = F.exterior.distance(p); dev.append((p.x, p.y, d if not F.contains(p) else -d))
    for p in C.sample(F, 0.5): d = B.exterior.distance(p); dev.append((p.x, p.y, -d if not B.contains(p) else d))
    dev = np.array(dev)
    bands = [v for v in T['functional_deviations'].values() if isinstance(v, dict) and 'z_range' in v]
    dj = H.parents[0]/'shin2'/'deviations.json'
    if dj.exists(): bands += [v for k, v in json.load(open(dj)).items() if isinstance(v, dict) and 'z_range' in v]
    ok = np.zeros(len(dev), bool)
    for b in bands:
        z1, z0 = max(b['z_range']), min(b['z_range']); sd = b.get('side', 'both'); sg = 1 if sd == 'front' else -1
        inb = (dev[:, 1] <= z1) & (dev[:, 1] >= z0) & ((sd == 'both') | (np.sign(dev[:, 0] + 1e-9) == sg))
        ok |= inb & (dev[:, 2] >= -b.get('max_inside_mm', 0) - 1e-6) & (dev[:, 2] <= b.get('max_outside_mm', 0) + 1e-6)
    ad = np.abs(dev[:, 2]); r = ad[~ok]
    mx, rms = ad.max(), np.sqrt((ad**2).mean()); mx2, rms2 = (r.max(), np.sqrt((r**2).mean())) if len(r) else (0, 0)
    i = int(np.argmax(ad))
    print(f"whole-leg side outline vs Fusion: max {mx:.2f} mm (x {dev[i,0]:.1f} z {dev[i,1]:.1f}, {'outside' if dev[i,2]>0 else 'inside'}), RMS {rms:.2f} mm;"
          f" excluding deliberate-deviation bands: max {mx2:.2f}, RMS {rms2:.2f}")
    # per-station numbers
    S = [w['s'] for w in L['width_x']['stations']]; Fw = L['width_x']['stations']
    bf = np.zeros(len(S)); br = np.zeros(len(S)); area = np.zeros(len(S)); yth = np.zeros(len(S)); rad = []
    for k, s in enumerate(S):
        z = -s if s < 340 else -339.5
        rr, ff = xext(B, z); br[k], bf[k] = rr, ff
        m = measure(ms, z)
        rad.append([m['r_front'], m['r_rear']] if m else [None, None])
        yth[k] = (m['y_out'] - m['y_in']) if m else np.nan
    bt = bf + br; area = bt * yth; rS = rmed(rad)
    ft = np.array([w['total'] for w in Fw]); fa = np.array([w.get('area_envelope', 0) for w in Fw])
    frs = np.array([x['fusion_smoothed'] for x in L['edge_radius']['stations']])
    print(f"\n{'s':>4} {'build':>7} {'Fusion':>7} {'diff':>6} | {'b front':>7} {'b rear':>7} {'F front':>7} {'F rear':>7} | {'b r':>5} {'F r':>5}")
    for k, s in enumerate(S):
        print(f"{s:4d} {bt[k]:7.1f} {ft[k]:7.1f} {bt[k]-ft[k]:+6.1f} | {bf[k]:7.1f} {br[k]:7.1f} {Fw[k]['front']:7.1f} {Fw[k]['rear']:7.1f} | {rS[k]:5.1f} {frs[k]:5.1f}")
    # violations
    viol = []; lim = L['limits']
    neck = lim['min_neck_width_mm']; th = [k for k, s in enumerate(S) if s <= 170 and not np.isnan(bt[k])]
    for k in th:
        if S[k] >= 90 and bt[k] < neck - 0.05: viol.append(('neck narrower than Fusion', S[k], round(bt[k], 2), neck))
    flagged = []
    for k in range(1, len(S)):
        if S[k] > 310 or np.isnan(bt[k]) or np.isnan(bt[k-1]): continue
        sl = lim['step_limits_all'] if S[k] <= 120 else lim['step_limits_knee_to_foot']
        for nm, arr in (('width', bt), ('area %', area), ('edge radius', rS)):
            if nm == 'area %': st = 100*(arr[k]-arr[k-1])/arr[k-1] if arr[k-1] else 0; key = 'area'
            else: st = arr[k]-arr[k-1]; key = 'width' if nm == 'width' else 'edge_radius'
            if abs(st) > sl[key]['limit']:
                viol.append((f'{nm} step', f'{S[k-1]}->{S[k]}', round(float(st), 2), sl[key]['limit'])); flagged.append((S[k], bt[k], nm))
    def sub(link, z):
        mm = [m for f, m in meshes if link_of(f) == link]
        if not mm: return None
        P = C.silhouette(mm); rr, ff = xext(P, z); me = measure(mm, z)
        return rr + ff, (None if not me else np.nanmean([v for v in (me['r_front'], me['r_rear']) if v is not None] or [np.nan]))
    for nm, (l1, z1, l2, z2) in {'knee': ('thigh', -165, 'shin', -175), 'ankle': ('shin', -285, 'foot', -292)}.items():
        A, Bv = sub(l1, z1), sub(l2, z2)
        if A and Bv:
            dw = A[0]-Bv[0]; dr = (A[1]-Bv[1]) if A[1] == A[1] and Bv[1] == Bv[1] else float('nan')
            print(f"\njoint {nm}: {l1} width {A[0]:.1f} (z {z1}) vs {l2} width {Bv[0]:.1f} (z {z2}): mismatch {dw:+.1f} mm; edge radius {A[1]:.1f} vs {Bv[1]:.1f} mm: mismatch {dr:+.1f} mm")
            if abs(dw) > 1.0: viol.append((f'{nm} joint width mismatch', f'{l1}/{l2}', round(dw, 2), 1.0))
            if dr == dr and abs(dr) > 1.0: viol.append((f'{nm} joint edge radius mismatch', f'{l1}/{l2}', round(dr, 2), 1.0))
        else: print(f"\njoint {nm}: missing {l1} or {l2} file, not checked")
    print('\nVIOLATIONS (kind, station/s range, value, limit):')
    for v in viol: print('  ', *v)
    if not viol: print('   none')
    # figure
    fig, ax = plt.subplots(1, 2, figsize=(16, 9), dpi=100, gridspec_kw={'width_ratios': [1, 1.25]})
    a0 = ax[0]
    for b in bands:
        z1, z0 = max(b['z_range']), min(b['z_range']); sd = b.get('side', 'both')
        x0, x1 = (0, 60) if sd == 'front' else (-60, 0) if sd == 'rear' else (-60, 60)
        a0.axhspan(z0, z1, xmin=0, xmax=1, color='#f3d9a4', alpha=0.25, lw=0) if sd == 'both' else a0.fill_between([x0, x1], z0, z1, color='#f3d9a4', alpha=0.4, lw=0)
    a0.fill(*F.exterior.xy, color='#1b6ca8', alpha=0.35, label='Fusion v46'); a0.plot(*F.exterior.xy, color='#1b6ca8', lw=1.2)
    a0.plot(*B.exterior.xy, color='#d1495b', lw=1.6, label='build')
    a0.plot([], [], color='#f3d9a4', lw=6, label='deliberate-deviation bands')
    a0.set_aspect('equal'); a0.set_xlabel('x, front + (mm)'); a0.set_ylabel('z (mm)'); a0.legend(loc='lower left')
    a0.set_title(f'side silhouette: max {mx:.1f} mm, RMS {rms:.2f} mm (outside bands: {mx2:.1f} / {rms2:.2f})', fontsize=10)
    a1 = ax[1]; s_ = np.array(S)
    a1.plot(s_, ft, color='#1b6ca8', lw=2, label='Fusion total'); a1.plot(s_, bt, color='#d1495b', lw=2, label='build total')
    a1.plot(s_, [w['front'] for w in Fw], '--', color='#1b6ca8', lw=1, label='Fusion front half'); a1.plot(s_, [-w['rear'] for w in Fw], ':', color='#1b6ca8', lw=1, label='Fusion rear half (neg.)')
    a1.plot(s_, bf, '--', color='#d1495b', lw=1, label='build front half'); a1.plot(s_, -br, ':', color='#d1495b', lw=1, label='build rear half (neg.)')
    a1.axhline(neck, color='k', lw=0.8, ls='-.'); a1.text(2, neck + 1, f'Fusion neck minimum {neck:.1f}', fontsize=8)
    for x, lab in ((170, 'knee'), (288, 'ankle'), (318, 'foot centre')): a1.axvline(x, color='grey', lw=0.6); a1.text(x + 1, -45, lab, fontsize=8, rotation=90)
    if flagged: a1.scatter([f[0] for f in flagged], [f[1] for f in flagged], marker='v', s=70, color='k', zorder=5, label='step over limit')
    a1.set_xlabel('s along the leg from the hip axis (mm)'); a1.set_ylabel('side-view width (mm)'); a1.legend(fontsize=8, ncol=2); a1.grid(alpha=0.3)
    a1.set_title(f'{len(viol)} violations', fontsize=10)
    fig.tight_layout(); fig.savefig(a.out); print('wrote', a.out)
if __name__ == '__main__': main()
