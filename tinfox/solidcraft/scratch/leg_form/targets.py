"""Write scratch/leg_form/targets.json: numeric form targets for the Tinfox leg from the cached Fusion Leg v46 meshes
(read with numpy/trimesh only, no Fusion connection), in this build's leg frame (hip pitch axis = Y through the origin,
leg straight down, knee z -170, foot centre z -318, y = Fusion y + 3)."""
import sys, json, math, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union
sys.path.insert(0, 'scratch/leg_form'); from fusion_scene import fl
YSH, KZ, FZ = 3.0, -170.0, -318.0
r1 = lambda v: round(float(v), 1)
def mesh(match):
    return trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for n, v, f, T in fl(match)])
def silhouette(m):
    P = unary_union([Polygon(t) for t in m.vertices[m.faces][:, :, [0, 2]] if Polygon(t).area > 1e-6]).buffer(0.05).buffer(-0.05)
    return max(P.geoms, key=lambda g: g.area) if isinstance(P, MultiPolygon) else P
def outline(P, n, dz=0.0):
    ring = LineString(P.exterior.coords); L = ring.length
    return [[r1(p.x), r1(p.y + dz)] for p in (ring.interpolate(L * i / n) for i in range(n))]
def corner_r(P):
    """mean corner radius from the bbox-corner-to-outline gap along each corner diagonal (rounded-rectangle model)"""
    x0, y0, x1, y1 = P.bounds; rs = []
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):
        ray = LineString([(cx, cy), (cx + sx * 60, cy + sy * 60)]); hit = ray.intersection(P.boundary)
        if hit.is_empty: continue
        pts = [hit] if hit.geom_type == 'Point' else list(getattr(hit, 'geoms', [hit]))
        d = min(Point(cx, cy).distance(p) for p in pts); rs.append(d / (math.sqrt(2) - 1))
    return r1(np.mean(rs)) if rs else None
def section(m, z, dz=0.0):
    """station numbers from the convex hull of the mesh section (the outer envelope; the meshes are not watertight,
    so filled polygons are unreliable); crown = rise of the outboard face above its value 1 mm in from each edge"""
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return None
    v = np.asarray(s.vertices)[:, :2]
    if len(v) < 4: return None
    from shapely.geometry import MultiPoint
    P = MultiPoint([tuple(p) for p in v]).convex_hull
    x0, y0, x1, y1 = P.bounds
    def ymax_at(x):
        ln = P.intersection(LineString([(x, -500), (x, 500)]))
        return None if ln.is_empty else ln.bounds[3]
    ym = [ymax_at(x) for x in np.linspace(x0 + 1.0, x1 - 1.0, 15)]; ym = [q for q in ym if q is not None]
    crown = max(ym) - 0.5 * (ym[0] + ym[-1]) if len(ym) > 2 else None
    return {'z': r1(z + dz), 'x_front': r1(x1), 'x_rear': r1(x0), 'half_w_front': None, 'half_w_rear': None,
            'y_in': r1(y0 + YSH), 'y_out': r1(y1 + YSH), 'crown_out_mm': r1(crown) if crown is not None else None,
            'corner_r_mm': corner_r(P), 'hull_area_mm2': round(P.area)}
T = {'source': 'Fusion Leg module v46 meshes (Tinfox v79 scene cache), read with numpy/trimesh; outlines resampled evenly by arc length; station numbers from the convex hull of each mesh section (outer envelope)',
     'frame': "this build's leg frame: hip pitch axis = Y through the origin, leg straight down, knee (0, -170), foot centre (0, -318), "
              "y = Fusion y + 3 (outboard +y). x: + front. Half-widths are measured from the link's joint line x = 0 (straight leg)."}
thigh = trimesh.util.concatenate([mesh('motor cradle and thigh'), mesh('secondary structural')])
shin = trimesh.util.concatenate([mesh('inner shin'), mesh('outer shin')])
foot = mesh('compliant foot')
ts, ss, fs = silhouette(thigh), silhouette(shin), silhouette(foot)
ss = Polygon([(x, z + KZ) for x, z in ss.exterior.coords]); fs = Polygon([(x, z + KZ) for x, z in fs.exterior.coords])
T['outlines_xz'] = {'thigh': outline(ts, 140), 'shin': outline(ss, 110), 'foot': outline(fs, 80)}
def stations(m, zs, dz):
    out = []
    for z in zs:
        s = section(m, z, dz)
        if s: s['half_w_front'], s['half_w_rear'] = s['x_front'], r1(-s['x_rear']); out.append(s)
    return out
T['thigh_stations'] = stations(thigh, [0, -20, -45, -70, -95, -120, -145, -165], 0.0)
T['shin_stations'] = stations(shin, [-8, -25, -45, -65, -85, -105, -125, -140], KZ)
# (c) hub, knee boss, waist
pts = np.array(ts.exterior.coords)
up = pts[pts[:, 1] > 5]; hub_r = np.median(np.hypot(up[:, 0], up[:, 1]))
lo = pts[pts[:, 1] < KZ - 3]; knee_r = np.median(np.hypot(lo[:, 0], lo[:, 1] - KZ))
ws = []
for z in np.arange(-40, -150, -1.0):
    ln = ts.intersection(LineString([(-200, z), (200, z)])); b = ln.bounds; ws.append((b[2] - b[0], z, b[0], b[2]))
w = min(ws)
T['thigh_key'] = {'hub_r': r1(hub_r), 'hub_centre_xz': [0, 0], 'knee_boss_r': r1(knee_r), 'knee_centre_xz': [0, KZ],
                  'waist_width_x': r1(w[0]), 'waist_z': r1(w[1]), 'waist_x_rear_front': [r1(w[2]), r1(w[3])],
                  'y_primary_half': [r1(mesh('motor cradle and thigh').bounds[0][1] + YSH), r1(mesh('motor cradle and thigh').bounds[1][1] + YSH)],
                  'y_secondary_half': [r1(mesh('secondary structural').bounds[0][1] + YSH), r1(mesh('secondary structural').bounds[1][1] + YSH)]}
# (d) shin bow and channel
cl = []
for z in np.arange(KZ - 15, FZ + 15, -2.0):
    ln = ss.intersection(LineString([(-200, z), (200, z)])); b = ln.bounds
    if not ln.is_empty: cl.append((z, 0.5 * (b[0] + b[2])))
cl = np.array(cl); k = np.argmax(np.abs(cl[:, 1]))
outer = mesh('outer shin'); chan = None
best = (0, None)
for z in np.arange(-30, -130, -5.0):
    s = outer.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: continue
    pl, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]])); P = unary_union(pl.polygons_full)
    if P.is_empty: continue
    x0, _, x1, _ = P.bounds; xs = np.linspace(x0 + 1.5, x1 - 1.5, 41); ym = []
    for x in xs:
        ln = P.intersection(Polygon([(x - .15, -500), (x + .15, -500), (x + .15, 500), (x - .15, 500)])); ym.append(ln.bounds[3] if not ln.is_empty else np.nan)
    ym = np.array(ym); env = np.maximum.accumulate(ym); env2 = np.maximum.accumulate(ym[::-1])[::-1]; dep = np.minimum(env, env2) - ym
    if np.nanmax(dep) > best[0]:
        i = np.where(dep > 0.4)[0]
        best = (np.nanmax(dep), {'z': r1(z + KZ), 'x_centre': r1(xs[i].mean()), 'width': r1(xs[i].max() - xs[i].min()), 'depth': r1(np.nanmax(dep))})
zs_ch = []
for z in np.arange(-10, -140, -2.0):
    s = outer.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: continue
    pl, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]])); P = unary_union(pl.polygons_full)
    if P.is_empty: continue
    x0, _, x1, _ = P.bounds; xs = np.linspace(x0 + 1.5, x1 - 1.5, 41)
    ym = np.array([(lambda ln: ln.bounds[3] if not ln.is_empty else np.nan)(P.intersection(Polygon([(x - .15, -500), (x + .15, -500), (x + .15, 500), (x - .15, 500)]))) for x in xs])
    env = np.maximum.accumulate(ym); env2 = np.maximum.accumulate(ym[::-1])[::-1]
    if np.nanmax(np.minimum(env, env2) - ym) > 0.4: zs_ch.append(z + KZ)
T['shin_key'] = {'bow_max_offset_mm': r1(abs(cl[k, 1])), 'bow_direction': 'front (+x)' if cl[k, 1] > 0 else 'rear (-x)',
                 'bow_station_z': r1(cl[k, 0]), 'bow_station_fraction_knee_to_foot': round((KZ - cl[k, 0]) / (KZ - FZ), 2),
                 'centreline_x_by_z': [[r1(z), r1(x)] for z, x in cl[::6]],
                 'channel_outer_face': ({**best[1], 'z_range': [r1(max(zs_ch)), r1(min(zs_ch))]} if best[1] and zs_ch else
                                        'none found deeper than 0.4 mm on the Fusion outer shin face')}
# (e) foot pad
fb = foot.bounds + np.array([[0, YSH, KZ], [0, YSH, KZ]])
fp = np.array(fs.exterior.coords); sole = fp[fp[:, 1] < FZ - 8]
A = np.c_[2 * sole[:, 0], 2 * sole[:, 1], np.ones(len(sole))]; b = (sole ** 2).sum(1); cx, cz, c = np.linalg.lstsq(A, b, rcond=None)[0]
T['foot_key'] = {'length_x': r1(fb[1][0] - fb[0][0]), 'width_y': r1(fb[1][1] - fb[0][1]), 'height_z': r1(fb[1][2] - fb[0][2]),
                 'bbox_min': [r1(v) for v in fb[0]], 'bbox_max': [r1(v) for v in fb[1]],
                 'sole_radius_side_fit': r1(math.sqrt(c + cx * cx + cz * cz)), 'sole_centre_xz_fit': [r1(cx), r1(cz)],
                 'toe_offset_x': r1(fb[1][0]), 'heel_offset_x': r1(fb[0][0]), 'bottom_below_centre': r1(FZ - fb[0][2]),
                 'top_above_centre': r1(fb[1][2] - FZ), 'centre': [0, 71.0, FZ]}
T['studio_deviations'] = {
    'note': 'departures from the Fusion meshes adopted from the studio reference and the owner brief; numbers are design targets',
    'thigh_section_corner_r_min_mm': 12.0, 'thigh_outer_crown_mm': {'hub': 3.0, 'limb': 3.0, 'knee': 1.5},
    'thigh_sections': 'rounded all round (superellipse n 3.5..4.5 above the parting rail, n 3 below), no flat cheek plates above z -110',
    'thigh_hub_face': 'domed (n 4.5) instead of flat; dome rises 37.5 mm above the parting rail y 61.5 to y 99',
    'thigh_knee_boss_r_mm': 21.5, 'thigh_waist': 'kept from Fusion (front edge minimum about x -1 at z -110)',
    'shin_bow_mm': 3.5, 'shin_bow_direction': 'front (+x), single arc, peak at mid-length',
    'shin_half_width_x_mm': {'top': 22.0, 'bottom': 12.0}, 'shin_half_thickness_y_mm': {'top': 16.2, 'bottom': 13.0},
    'shin_channel': {'face': 'outer (and inner) face', 'span_fraction': [0.42, 0.80], 'half_width_mm': [4.5, 3.0], 'depth_mm': 1.8},
    'foot': 'tapered rounded pad: top radius 14.5 at the socket, tangent to the R22 sole sphere'}
T['functional_deviations'] = {
    'note': 'outline departures forced by clearance; compare.py excludes these z bands up to the stated bound',
    'thigh_front_flank': {'z_range': [-15, -65], 'max_inside_mm': 6.5, 'why': 'folded foot at knee -156 (1.8 mm clearance)'},
    'thigh_rear_mid': {'z_range': [-60, -120], 'max_outside_mm': 4.5, 'why': 'pushrod sweep to x -35.5 at knee -102 inside a 3 mm wall'}}
T['interfaces_fixed'] = {
    'joints': {'hip_axis': 'Y through origin', 'knee': [0, KZ], 'foot_centre': [0, 71.0, FZ], 'thigh_len': 170, 'shin_len': 148},
    'hip_seam': {'r': 44.0, 'y': 6.8, 'slope': 0, 'cup': 'crowned barrel falling to R42.1 at its inboard rim', 'cup_gap_mm': 0.8},
    'hip_output_hub': {'screws': '6 x M4', 'bc_r': 12.0, 'hub_t': 'knee_motor_back_y (12)'},
    'knee_motor': {'d': 78.5, 'depth': 45.4, 'back_y': 12.0, 'cradle_bore_r': 39.6, 'axis': 'hip pitch axis'},
    'stator_ring': {'lugs': 3, 'holes': 6, 'stator_bc_r': 36.5, 'y': [57.4, 61.4], 'lug_ro': 43.8},
    'cable_ports_deg': [120, 300],
    'knee_axle': {'bolt': 'M8', 'sleeve_d': 12, 'cheek_inner_faces_y': [54.0, 88.0], 'cheeks_y': [[46, 54], [88, 96]],
                  'shin_y': [54.6, 87.4], 'shin_split_y': 71.0, 'shin_side_clearance': 0.6},
    'bearing_seats': '6001 (12 x 28 x 8) pair in the shin hub',
    'crank_sweep': {'r': 36.1, 'deg': [126, 234], 'y': [63.7, 83.0], 'crank_r': 28},
    'pushrod': {'plate_t': 6.35, 'y': 73.0, 'eye_d': 15, 'x_nominal': [-28, -16.5], 'x_swept': [-35.5, -8.7],
                'note': 'parallel to the hip-knee line at every knee angle; knee range -48 .. -156'},
    'fork': {'thigh_fork_top_z': -110, 'open_band_y': [54, 88]},
    'foot_sphere': {'r': 22, 'centre': [0, 71.0, FZ]}}
json.dump(T, open('scratch/leg_form/targets.json', 'w'), indent=1)
print(json.dumps({k: T[k] for k in ['thigh_key', 'shin_key', 'foot_key']}, indent=0)[:3000])
for s in T['thigh_stations'] + T['shin_stations']: print(s)
