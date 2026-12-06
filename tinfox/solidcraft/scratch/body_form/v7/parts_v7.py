"""Purchased lidar envelopes (lidars.json; mounting face at z 0, +x = cable side) and the blank cap that closes the
head eye when only the C1 is fitted. Envelopes are reference solids (primitives allowed); the cap is a revolved profile."""
import json, math
LID = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/lidars.json'))['models']
def recipe(name, C): json.dump(dict(meta=dict(material='ASA'), commands=C), open(f'{name}.json', 'w'), indent=1)
mm = lambda v: f'{v:.4f} mm'
# C1: base 55.6 square x 23.1, rotor ~50 x 18.2 (total 41.3), 4 x M2.5 on a 43 square (45 + k90), cable +x
c1 = LID['C1']; b = c1['base']['size']; hb = c1['base']['height']; C = []
C.append(dict(command='solid.box', params=dict(length=mm(b), width=mm(b), height=mm(hb), corner=[mm(-b / 2), mm(-b / 2), mm(0)], operation='new', body_name='C1Base')))
C.append(dict(command='solid.cylinder', params=dict(diameter=mm(c1['rotor']['d']), height=mm(c1['height'] - hb), base=[mm(0), mm(0), mm(hb)], axis='Z', operation='new', body_name='C1Rotor')))
for k, a in enumerate(c1['holes']['angles_deg']):
    r = c1['holes']['pitch'] / math.sqrt(2); x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    C.append(dict(command='solid.cylinder', params=dict(diameter=mm(2.05), height=mm(c1['holes']['max_engagement']), base=[mm(x), mm(y), mm(0)], axis='Z', operation='cut', targets=['C1Base'], name=f'M25_{k}')))
C.append(dict(command='solid.box', params=dict(length=mm(8), width=mm(6), height=mm(4), corner=[mm(b / 2), mm(-3), mm(4)], operation='new', body_name='C1CableExit')))
C.append(dict(command='appearance.assign', params=dict(bodies=['C1Base'], color='#2a2c2e')))
C.append(dict(command='appearance.assign', params=dict(bodies=['C1Rotor'], color='#151617')))
C.append(dict(command='appearance.assign', params=dict(bodies=['C1CableExit'], color='#b07a2a')))
recipe('lidar_c1', C)
# L2: base 75 x 24, window head 75 to 65, optical centre z 44.5; 4 x M3 x 6 on PCD 51 (22.5 + k90); 4 slots 3.5 on 60; outlet +x
l2 = LID['L2']; d = l2['base']['d']; C = []
C.append(dict(command='solid.cylinder', params=dict(diameter=mm(d), height=mm(l2['base']['height']), base=[mm(0), mm(0), mm(0)], axis='Z', operation='new', body_name='L2Base')))
C.append(dict(command='solid.cylinder', params=dict(diameter=mm(d), height=mm(l2['height'] - l2['base']['height']), base=[mm(0), mm(0), mm(l2['base']['height'])], axis='Z', operation='new', body_name='L2Window')))
for k, a in enumerate(l2['holes']['angles_deg']):
    r = l2['holes']['pcd'] / 2; x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    C.append(dict(command='solid.cylinder', params=dict(diameter=mm(2.5), height=mm(l2['holes']['depth']), base=[mm(x), mm(y), mm(0)], axis='Z', operation='cut', targets=['L2Base'], name=f'M3_{k}')))
for k in range(4):
    a = math.radians(45 + 90 * k); r = l2['locating']['pcd'] / 2
    C.append(dict(command='solid.cylinder', params=dict(diameter=mm(l2['locating']['width']), height=mm(2), base=[mm(r * math.cos(a)), mm(r * math.sin(a)), mm(0)], axis='Z', operation='cut', targets=['L2Base'], name=f'Slot{k}')))
C.append(dict(command='solid.box', params=dict(length=mm(6), width=mm(20), height=mm(12), corner=[mm(d / 2), mm(-10), mm(4)], operation='new', body_name='L2Outlet')))
C.append(dict(command='appearance.assign', params=dict(bodies=['L2Base'], color='#3b3e42')))
C.append(dict(command='appearance.assign', params=dict(bodies=['L2Window'], color='#101214')))
C.append(dict(command='appearance.assign', params=dict(bodies=['L2Outlet'], color='#b07a2a')))
recipe('lidar_l2', C)
# blank cap (C1-only builds): a shallow dome on the L2 face (z 0 = L2 mounting face in the eye), skirt 76 (1 air inside the
# 77 eye bore - fits the bore with 0.5 radial), flush with the eye lip (axial 24), 4 bosses on the L2 PCD 51 for M3
# heat-set inserts: the same 4 M3 that hold the L2 hold the cap from inside the head. R3 lip break, 2.4 wall.
R0, ZL, RISE, T = 37.75, 24.0, 6.0, 2.4
prof = [(0, 0), (R0, 0), (R0, ZL), (0, ZL + RISE)]
C = [dict(command='sketch.create', params=dict(plane='XZ', name='CapSk')),
     dict(command='sketch.line', params=dict(points=[[mm(0), mm(-(ZL + RISE))], [mm(0), mm(0)]])),
     dict(command='sketch.line', params=dict(points=[[mm(0), mm(0)], [mm(R0), mm(0)]])),
     dict(command='sketch.line', params=dict(points=[[mm(R0), mm(0)], [mm(R0), mm(-ZL)]])),
     dict(command='sketch.arc.three_point', params=dict(start=[mm(R0), mm(-ZL)], through=[mm(R0 * 0.55), mm(-(ZL + RISE * 0.72))], end=[mm(0), mm(-(ZL + RISE))])),
     dict(command='sketch.finish', params={}),
     dict(command='solid.revolve', params=dict(sketch='CapSk', axis={'origin': [mm(0), mm(0), mm(0)], 'dir': [0, 0, 1]}, angle='360 deg', operation='new', body_name='BlankCap')),
     dict(command='solid.cylinder', params=dict(radius=mm(R0 - T), height=mm(ZL - T), base=[mm(0), mm(0), mm(0)], axis='Z', operation='cut', targets=['BlankCap'], name='CapHollow'))]
for k, a in enumerate(l2['holes']['angles_deg']):
    r = l2['holes']['pcd'] / 2; x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    C.append(dict(command='solid.cylinder', params=dict(diameter=mm(8), height=mm(ZL - T), base=[mm(x), mm(y), mm(0)], axis='Z', operation='join', targets=['BlankCap'], name=f'Boss{k}')))
    C.append(dict(command='solid.cylinder', params=dict(diameter=mm(4.0), height=mm(6), base=[mm(x), mm(y), mm(0)], axis='Z', operation='cut', targets=['BlankCap'], name=f'Insert{k}')))
C.append(dict(command='solid.fillet', params=dict(edges=[[R0, 0, ZL]], radius='0.8 mm', body='BlankCap', name='CapLip')))
C.append(dict(command='appearance.assign', params=dict(bodies=['BlankCap'], color='#e8e3d9')))
recipe('blank_cap', C)
print('ok')
