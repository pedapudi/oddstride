"""Builds scratch/leg_form/form_law.json from the cached Fusion Leg v46 meshes (numpy only, no Fusion connection)."""
import sys, json, numpy as np, trimesh, pathlib
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from fusion_scene import fl
from legsec import measure
T = json.load(open(H/'targets.json'))
def mesh(m, dz=0.0):
    M = trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for n, v, f, _ in fl(m)])
    M.apply_translation([0, 3.0, dz]); return M
leg = [mesh('motor cradle and thigh'), mesh('secondary structural'), mesh('inner shin', -170), mesh('outer shin', -170), mesh('compliant foot', -170)]
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
OUT = unary_union([Polygon(T['outlines_xz'][k]).buffer(0) for k in ('thigh', 'shin', 'foot')])
def xext(z):
    ln = OUT.intersection(LineString([(-300, z), (300, z)]))
    return None if ln.is_empty else (ln.bounds[0], ln.bounds[2])
def sm(a, k=3):   # 3-point binomial smoothing, ends kept
    a = np.array(a, float); o = a.copy(); o[1:-1] = 0.25*a[:-2] + 0.5*a[1:-1] + 0.25*a[2:]; return o
S = list(range(0, 341, 10)); raw = []
for s in S:
    z = -s if s < 340 else -339.5
    raw.append(measure(leg, z))
def col(k): return [None if r is None or r[k] is None else r[k] for r in raw]
def fill(a):
    a = np.array([np.nan if v is None else v for v in a], float); i = np.arange(len(a)); g = ~np.isnan(a)
    return np.interp(i, i[g], a[g])
XE = [xext(-s if s < 340 else -339.5) for s in S]
front = np.array([e[1] if e else 0.0 for e in XE]); rear = -np.array([e[0] if e else 0.0 for e in XE])
area = fill(col('area')); yin = fill(col('y_in')); yout = fill(col('y_out')); crown = fill(col('crown'))
rf = fill(col('r_front')); rr = fill(col('r_rear'))
fS, rS, aS = sm(front), sm(rear), sm(area)
aS = (fS + rS) * (yout - yin)   # area proxy: side width x Y thickness envelope (section polygons are hollow/split)
def rmed(vals_f, vals_r, half=3):
    out = []
    for i in range(len(S)):
        pool = [v for j in range(max(0, i-half), min(len(S), i+half+1)) for v in (vals_f[j], vals_r[j]) if v is not None and 2.0 < v < 30.0]
        out.append(float(np.median(pool)) if pool else np.nan)
    o = np.array(out); g = ~np.isnan(o); return np.interp(np.arange(len(o)), np.arange(len(o))[g], o[g])
rS2 = rmed(col('r_front'), col('r_rear'))   # rolling median over +-30 mm of valid fits (2 < r < 30)
crown = np.array([float(np.median(np.maximum(crown[max(0,i-2):i+3], 0))) for i in range(len(S))])
def link(s): return 'thigh' if s <= 170 else ('shin' if s <= 288 else 'foot')
width = [dict(s=s, link=link(s), z=-s, front=round(float(fS[i]), 2), rear=round(float(rS[i]), 2), total=round(float(fS[i]+rS[i]), 2),
              front_raw=round(float(front[i]), 2), rear_raw=round(float(rear[i]), 2), area_envelope=round(float(aS[i]), 0)) for i, s in enumerate(S)]
thick = [dict(s=s, y_in=round(float(yin[i]), 2), y_out=round(float(yout[i]), 2), thickness=round(float(yout[i]-yin[i]), 2),
              crown_out=round(float(crown[i]), 2)) for i, s in enumerate(S)]
radius = [dict(s=s, fusion_front=None if raw[i]['r_front'] is None else round(raw[i]['r_front'], 1),
               fusion_rear=None if raw[i]['r_rear'] is None else round(raw[i]['r_rear'], 1), fusion_smoothed=round(float(rS2[i]), 1)) for i, s in enumerate(S)]
# step statistics, thigh hub to foot centre (s 0..318 -> stations 0..310) and knee-to-foot (s 120..310)
def steps(lo, hi):
    idx = [i for i, s in enumerate(S) if lo <= s <= hi]
    ds = lambda a: [(S[i], S[i+1], float(a[i+1]-a[i])) for i in idx[:-1]]
    tot = fS + rS
    out = {}
    for nm, a, pct in [('width', tot, False), ('area', aS, True), ('edge_radius', rS2, False)]:
        d = ds(a)
        if pct: d = [(a0, a1, 100.0*v/float(aS[S.index(a0)])) for a0, a1, v in d]
        d.sort(key=lambda t: -abs(t[2]))
        out[nm] = dict(max_abs=round(abs(d[0][2]), 2), at_s=[d[0][0], d[0][1]], limit=round(1.25*abs(d[0][2]), 2),
                       top3=[dict(s0=t[0], s1=t[1], step=round(t[2], 2)) for t in d[:3]])
    return out
neck_i = int(np.argmin((fS+rS)[:18])); 
th_tot = (fS+rS)
law = {
 'notes': ("Arc-length s is mm from the hip axis down the thigh line to the knee (s=170, z=-170), then down the shin line to the foot centre "
  "(s=318, z=-318), then to the sole (s=340); for the straight leg z = -s and the limb centreline is x = 0. Stations are every 10 mm. "
  "width_x: Fusion whole-leg side view, front (+x) and rear (-x) half widths measured on x = 0, total = front + rear; smoothed only with a "
  "3-point binomial filter (1/4,1/2,1/4, ends kept) to remove mesh noise; raw values are kept beside. The front half width goes slightly negative "
  "at the thigh waist where the Fusion front edge crosses the centreline. thickness_y: Fusion part thickness across Y (inner face to outer face, our y "
  "= Fusion y + 3); crown_out is how far the outer face centre stands above the outer face at 80 percent of the half width. edge_radius: radius of the "
  "outer-face corner (front and rear) fitted by a least-squares circle to the section outline within 1.1 r of both tangent edges; values over 40 are "
  "single-section fits are noisy (ribs, pockets, cut shapes), so the smoothed series is the rolling median over +-30 mm of fits between 2 and 30 mm; crown is a 5-station median. Proposed law r(s) = piecewise linear through the "
  "listed knots, with equal values at the knee (s=170) and ankle (s=288) so mating ends match. joints: required end matches (mm). limits: no neck below the "
  "Fusion neck; step limits are 1.25 x the largest Fusion step between neighbouring 10 mm stations (all = hub to foot centre, knee_to_foot = s 120..310; "
  "sole cap excluded). interfaces_fixed is copied unchanged from targets.json."),
 'arc_length': dict(origin='hip axis', knee_s=170, foot_centre_s=318, sole_s=340, z_of_s='z = -s (straight leg)', stations_mm=10),
 'width_x': dict(smoothing='3-point binomial (1/4,1/2,1/4)', stations=width,
    hub_radius_mm=T['thigh_key']['hub_r'], hub_half_width_at_axis_mm=width[0]['front'],
    fusion_neck=dict(width_mm=round(float(th_tot[:18].min()), 2), s=S[neck_i], note='narrowest total side-view thigh width (s 0..170)'),
    knee_hub_width_mm=width[17]['total'], knee_boss_r_mm=T['thigh_key']['knee_boss_r'],
    shin_top_width_mm=width[18]['total'], shin_widths=[dict(s=w['s'], total=w['total']) for w in width if 170 <= w['s'] <= 288],
    ankle_width_mm=width[29]['total'], ankle_s=290, foot_top_width_mm=width[29]['total'], foot_centre_width_mm=width[32]['total']),
 'thickness_y': thick,
 'edge_radius': dict(stations=radius,
    method='circle fit to the outer-face corners of each z section (see notes)',
    proposed=None),
 'joints': {}, 'limits': {}, 'interfaces_fixed': T['interfaces_fixed']}
# edge radius law from data: shin/foot values
def mean_r(lo, hi): return float(np.mean([rS2[i] for i, s in enumerate(S) if lo <= s <= hi]))
r_thigh = mean_r(60, 150); r_shin = mean_r(180, 280)
r_knee = 12.0
law['edge_radius']['proposed'] = dict(kind='piecewise linear in s', knots=[[0, 12.0], [318, 12.0]],
    note=f'constant 12 mm from hub to foot centre: the studio minimum thigh section corner radius is 12 and the Fusion smoothed outer-corner median is {r_thigh:.1f} (thigh s60-150) and {r_shin:.1f} (shin s180-280), so 12 is a single value at both the knee (s170) and the ankle (s288); the hub face keeps its R4 rim.')
law['joints'] = dict(
  knee=dict(thigh_end_width_mm=width[17]['total'], shin_top_width_mm=width[18]['total'], required='equal within 1 mm (Fusion difference %.2f)' % abs(width[17]['total']-width[18]['total']), edge_radius_mm=r_knee),
  ankle=dict(shin_ankle_width_mm=width[29]['total'], foot_top_width_mm=width[29]['total'], required='equal within 1 mm', edge_radius_mm=r_knee),
  front_rear_offsets_mm=dict(knee=[width[17]['front'], width[17]['rear']], ankle=[width[29]['front'], width[29]['rear']]))
law['limits'] = dict(min_neck_width_mm=law['width_x']['fusion_neck']['width_mm'], step_limits_all=steps(10, 310), step_limits_knee_to_foot=steps(120, 310),
  rule='limit = 1.25 x the largest Fusion step; the edge-radius step is on the smoothed radius')
json.dump(law, open(H/'form_law.json', 'w'), indent=1)
print(json.dumps({k: law[k] for k in ['joints', 'limits']}, indent=1)[:3500])
print('neck', law['width_x']['fusion_neck'], 'knee', width[17], 'shin top', width[18], 'ankle', width[29])
for w, t, r in zip(width, thick, radius): print(w['s'], w['front'], w['rear'], w['total'], t['y_in'], t['y_out'], t['crown_out'], r['fusion_front'], r['fusion_rear'], r['fusion_smoothed'])
