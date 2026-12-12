"""v5 head block-out (massing only): v4 body with the nose, keel, visor, sensor plate and camera reserve removed; one
side-profile extrude carries the crown forward over the front drums and ends in a front cap ahead of the front hips.
Run on body_c.sc:  sc run head_v5q.json --in body_c.sc --save body_v5q.sc"""
import json, math
C, P = [], []
def cmd(c, **p): C.append(dict(command=c, params=p))
def par(n, e, note): P.append((n, e, note)); cmd('parameters.add', name=n, expression=e)
par('hv_xr', '272 mm', 'cap rear face: |Y|<=70, Z -40..100 keeps the 5.25 guard to FL/FR over the motion set at roll -45..+60 '
    'from X 271 (capmap.py: X 270 4.31, X 272 6.21)')
par('hv_w', '70 mm', 'cap half width: D435i + USB-C plug |Y| 57 + 0.5 + wall + ~10 for the R1 round; = the free bridge width above Z 80')
par('hv_zl', '36 mm', 'lens Z: middle of the face (hv_zb..hv_zt)')
par('hv_zt', '96 mm', 'face top: crown 112 sloped down into the cap')
par('hv_zb', '2*hv_zl - hv_zt', 'face bottom (-24): lens at mid-height')
par('hv_tilt', 'atan((hv_zl + 297.4 mm)/340 mm) - 29 deg', 'camera pitch: lower 29 deg FOV edge meets the ground 340 ahead (v4 rule)')
par('hv_xl', 'hv_xr + bf_t + 0.5 mm + cm_d*cos(hv_tilt) + cm_h*sin(hv_tilt)',
    'lens X: module lower-rear corner 0.5 inside the cap rear wall (derive_cam bound 300.3-301.1 is smaller)')
par('hv_xf', 'hv_xl + cm_h*sin(hv_tilt) + 0.5 mm + bf_t', 'vertical face: module top-front corner + air + wall')
par('hv_xc', '215 mm', 'crown flat ends at the lidar base front (X 170 + R45)')
par('hv_zu', '58 mm', 'bridge underside over the front drums')
par('hv_yb', '52 mm', 'bridge side plane |Y| at Z 60 (facemap Z 60: 52-58), leaning bf_beta outward')
cmd('solid.remove', bodies=['Nose', 'NoseKeel', 'Visor', 'SensorPlate', 'CameraReserve'])
# master side profile (X, Z), normal -Y
cmd('sketch.create', plane=dict(origin=['0 mm', '0 mm', '0 mm'], x_dir=[1, 0, 0], y_dir=[0, 0, 1]), name='HeadProfile')
cmd('sketch.line', closed=True, points=[['101 mm', 'bf_zc'], ['hv_xc', 'bf_zc'], ['hv_xf', 'hv_zt'], ['hv_xf', 'hv_zb'],
                                        ['hv_xr', 'hv_zb'], ['hv_xr', 'hv_zu'], ['101 mm', 'hv_zu']])
for k, r in ((1, '120 mm'), (2, '24 mm'), (3, '24 mm'), (4, 'bf_r1'), (5, 'bf_rc')):
    cmd('sketch.fillet', point=f'l{k}.end', radius=r)
cmd('sketch.finish')
cmd('solid.extrude', sketch='HeadProfile', distance='2*hv_w', direction='symmetric', operation='new', body_name='Head', name='HeadBlock')
# one R1 round on each side loop (tangent chain from the crown joint over the cap and back under the bridge)
cmd('solid.fillet', body='Head', edges=[[150., 70., 112.], [150., -70., 112.]], radius='bf_r1', name='HeadR1')
# bridge sides over the front drums: the v4 side plane (|Y| hv_yb at Z 60, leaning bf_beta), back of the cap rear face
tb = math.tan(math.radians(28)); Yp = lambda z: 52 + (z - 60) * tb; Zp = lambda y: 60 + (y - 52) / tb
for s, n in ((1, 'L'), (-1, 'R')):
    cmd('sketch.create', plane='YZ', offset='95 mm', name='BridgeTrim' + n)
    cmd('sketch.line', closed=True, points=[[f'{s*Yp(50):.3f} mm', '50 mm'], [f'{s*80} mm', '50 mm'], [f'{s*80} mm', f'{Zp(80):.3f} mm']])
    cmd('sketch.finish')
    cmd('solid.extrude', sketch='BridgeTrim' + n, distance='hv_xr - 95 mm', operation='cut', targets=['Head'], name='BridgeTrimCut' + n)
# dark camera window at the lens: recess 1.5, flush dark insert 1.0
for nm in ('WindowCut', 'WindowSk'):
    cmd('sketch.create', plane='YZ', offset='hv_xf - 1.5 mm', name=nm)
    cmd('sketch.line', closed=True, points=[['-46 mm', 'hv_zl - 13 mm'], ['46 mm', 'hv_zl - 13 mm'], ['46 mm', 'hv_zl + 13 mm'], ['-46 mm', 'hv_zl + 13 mm']])
    cmd('sketch.fillet', points=['l1.end', 'l2.end', 'l3.end', 'l4.end'], radius='4 mm')
    cmd('sketch.finish')
cmd('solid.extrude', sketch='WindowCut', distance='5 mm', operation='cut', targets=['Head'], name='WindowRecess')
cmd('solid.extrude', sketch='WindowSk', distance='1 mm', operation='new', body_name='Window', name='WindowInsert')
cmd('appearance.assign', bodies=['Head'], color='#e8e3d9')
cmd('appearance.assign', bodies=['Window'], color='#0e1216')
cmd('browser.visibility', visible=False, folder='sketches')
json.dump(dict(meta=dict(material='ASA', process='FDM'), commands=C), open('head_v5q.json', 'w'), indent=1)
json.dump([dict(name=n_, expression=e, note=t) for n_, e, t in P], open('head_v5q_params.json', 'w'), indent=1)
print(len(C), 'commands')
