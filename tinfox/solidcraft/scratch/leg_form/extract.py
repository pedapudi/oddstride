"""Extract thigh/shin/foot outline and section numbers from the cached Fusion Leg v46 meshes.
Component frames: thigh comp = leg frame (hip axis = Y through origin, knee (0,-170)) with y 3 mm inboard of ours;
shin comp = knee at origin, foot at (0,-148) when straight, y centre 68 (ours 71). Output in OUR leg frame."""
import sys, json, numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
sys.path.insert(0, 'scratch/leg_form'); from fusion_scene import fl
YSH = 3.0
def mesh(match):
    parts = [trimesh.Trimesh(v, f, process=False) for n, v, f, T in fl(match)]
    return trimesh.util.concatenate(parts)
def silhouette(m, axes=(0, 2)):
    tris = m.vertices[m.faces][:, :, axes]
    polys = [Polygon(t) for t in tris if Polygon(t).area > 1e-6]
    return unary_union(polys).buffer(0.05).buffer(-0.05)
def sections(m, zs, dz=0.0):
    out = []
    for z in zs:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None: out.append({'z': z + dz, 'none': True}); continue
        pl, _ = s.to_2D(to_2D=np.array([[1,0,0,0],[0,1,0,0],[0,0,1,-z],[0,0,0,1]]))
        P = unary_union([p for p in pl.polygons_full])
        b = P.bounds
        # outer crown height profile: max y at a few x positions
        prof = []
        for fx in np.linspace(b[0] + 0.5, b[2] - 0.5, 9):
            ln = P.intersection(Polygon([(fx-0.2, -500), (fx+0.2, -500), (fx+0.2, 500), (fx-0.2, 500)]))
            if not ln.is_empty: prof.append([round(fx, 1), round(ln.bounds[1] + YSH, 1), round(ln.bounds[3] + YSH, 1)])
        out.append({'z': round(z + dz, 1), 'x_rear': round(b[0], 1), 'x_front': round(b[2], 1),
                    'y_in': round(b[1] + YSH, 1), 'y_out': round(b[3] + YSH, 1), 'area': round(P.area, 0),
                    'n_regions': len(P.geoms) if isinstance(P, MultiPolygon) else 1, 'y_profile_x_ymin_ymax': prof})
    return out
res = {'source': 'Fusion Leg module v46 mesh cache (Tinfox v79 scene), tol 0.05 mm; read with numpy only',
       'frame': 'this build leg frame: hip axis = Y through origin, knee (0,-170), foot (0,-318); y = Fusion y + 3'}
th = mesh('motor cradle and thigh') ; th2 = mesh('secondary structural')
thigh = trimesh.util.concatenate([th, th2])
sil = silhouette(thigh)
res['thigh_side_outline_xz'] = [[round(x, 1), round(z, 1)] for x, z in np.array(sil.exterior.coords)[::3]]
res['thigh_sections'] = sections(thigh, [10, 0, -20, -40, -60, -80, -100, -120, -140, -160, -170, -180])
res['primary_y'] = [round(th.bounds[0][1] + YSH, 1), round(th.bounds[1][1] + YSH, 1)]
res['secondary_y'] = [round(th2.bounds[0][1] + YSH, 1), round(th2.bounds[1][1] + YSH, 1)]
sh = trimesh.util.concatenate([mesh('inner shin'), mesh('outer shin')])
ssil = silhouette(sh)
res['shin_side_outline_xz'] = [[round(x, 1), round(z - 170, 1)] for x, z in np.array(ssil.exterior.coords)[::3]]
res['shin_sections'] = sections(sh, [10, 0, -20, -40, -60, -80, -100, -120, -135], dz=-170)
ft = mesh('compliant foot')
fsil = silhouette(ft)
res['foot_side_outline_xz'] = [[round(x, 1), round(z - 170, 1)] for x, z in np.array(fsil.exterior.coords)[::2]]
res['foot_sections'] = sections(ft, [-130, -135, -140, -148, -155, -160, -165], dz=-170)
res['foot_bbox'] = (ft.bounds + [[0, YSH, -170]]).round(1).tolist()
json.dump(res, open('scratch/leg_form/fusion_leg_ref.json', 'w'), indent=1)
for k in ['thigh_sections', 'shin_sections', 'foot_sections']:
    print(k)
    for s in res[k]:
        print({a: b for a, b in s.items() if a != 'y_profile_x_ymin_ymax'})
print(res['primary_y'], res['secondary_y'], res['foot_bbox'])
