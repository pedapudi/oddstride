"""v8 assemblies (as v7/asm_v7.py): chassis group (frames, spine, pack dock, packs; boards and the old lidar stand-in left
out) + v8 body; RS02 legs at the nominal stand, the power-off settled rest, the RS06 variant (legs to roll_y 78), the
open view (hat turned 90 deg about its hinge, belly pan and head hatch off) and the C1-only build (blank cap)."""
import json
H = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
D = H + 'v8/'
S = '/home/sunil/git/oddstride/tinfox/solidcraft/'
DROP = {'BoardRack', 'CircuitFront', 'CircuitRear', 'CircuitLogic', 'CircuitCore', 'CircuitPower', 'Lidar'}
P = json.load(open(D + 'body_v8_params.json'))
def group(body, out):
    g = json.load(open(H + 'group_v5q.json'))
    g['commands'] = [c for c in g['commands'] if c['params'].get('name') not in DROP]
    for c in g['commands']:
        if c['params'].get('name') == 'BodyForm': c['params']['path'] = D + f'{body}.sc'
    json.dump(g, open(D + f'{out}.json', 'w'), indent=1)
def asm(grp, out, rest=False):
    t = json.load(open(H + 'tinfox_v5q.json'))
    for c in t['commands']:
        if c['params'].get('name') == 'Body': c['params']['path'] = D + f'{grp}.sc'
    if rest:
        for c in t['commands']:
            if c['command'] == 'joint.drive':
                j = c['params']['joint']; leg, jn = j.split('_')
                v = {'roll': 29, 'hip': 64, 'knee': -154}[jn]
                c['params']['value'] = -v if (jn == 'roll' and leg[1] == 'R') else v
            if c['command'] == 'joint.limits': c['params']['min'] = -156
        b = json.load(open(H + 'tinfox_v5q_belly.json'))['commands']
        i = [n for n, c in enumerate(b) if c['params'].get('name') == 'GroundSk'][0]
        t['commands'] += b[i:i + 6]
    json.dump(t, open(D + f'{out}.json', 'w'), indent=1)
group('body_v8', 'group_v8'); asm('group_v8', 'tinfox_v8'); asm('group_v8', 'tinfox_v8_rest', rest=True)
group('body_v8_open', 'group_v8_open'); asm('group_v8_open', 'tinfox_v8_open')
group('body_v8_cap', 'group_v8_cap'); asm('group_v8_cap', 'tinfox_v8_cap')
r = json.load(open(S + 'build/asm_lite_D_rs06_rs06fit/recipes/tinfox-lite-D-rs06fit.json'))
for c in r['commands']:
    p = c['params']
    if p.get('name') == 'Body': p['path'] = D + 'group_v8.sc'; continue
    if c['command'] == 'component.insert_design' and 'matrix' in p:
        p['matrix'][7] += 10 if p['matrix'][7] > 0 else -10
    if c['command'] == 'joint.create':
        for k in ('a', 'b'):
            pt = p[k]['point']; pt[1] += 10 if pt[1] > 0 else -10
json.dump(r, open(D + 'tinfox_v8_rs06.json', 'w'), indent=1)
# open: the hat and everything on it turned 90 deg about the hinge axis (front up, against the pack fronts)
b = json.load(open(D + 'body_v8.json'))
cmds = [c for c in b['commands'] if c['command'] != 'file.export']
hx, hz = P['HINGE']
cmds.append(dict(command='solid.move', params=dict(bodies=['Hat', 'HatPlate', 'C1Base', 'C1Rotor', 'GnssReserve'], axis=[0, 1, 0], angle='-90 deg',
                                                   origin=[f'{hx} mm', '0 mm', f'{hz} mm'], name='HatOpen')))
cmds.append(dict(command='browser.visibility', params=dict(visible=False, items=['BellyPan', 'HeadHatch'])))
cmds.append(dict(command='browser.visibility', params=dict(visible=True, items=['GnssReserve', 'SubGhzReserve', 'OpiCsi'])))
# rear breakout (layout_2deck round 3, placements.breakout6: turned 180 deg, XT30 row to the rear end) as its layout boxes
LB = [q for q in json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout.json'))['boxes'] if q.get('board') == 'breakout6']
names = []
for i, q in enumerate(LB):
    a_, b_ = q['a'], q['b']
    if min(b_[k] - a_[k] for k in range(3)) < 0.05: continue
    n = 'Breakout6PCB' if q['kind'] == 'pcb' else f'B6P{i}'
    cmds.append(dict(command='solid.box', params=dict(length=f'{b_[0] - a_[0]:.3f} mm', width=f'{b_[1] - a_[1]:.3f} mm', height=f'{b_[2] - a_[2]:.3f} mm',
                     corner=[f'{a_[0]:.3f} mm', f'{a_[1]:.3f} mm', f'{a_[2]:.3f} mm'], operation='new', body_name=n, name=n + 'X')))
    if n != 'Breakout6PCB': names.append(n)
cmds.append(dict(command='solid.combine', params=dict(target=names[0], tools=names[1:], operation='join', name='B6Join')))
cmds.append(dict(command='body.rename', params=dict(body=names[0], name='Breakout6Parts')))
cmds.append(dict(command='appearance.assign', params=dict(bodies=['Breakout6PCB'], color='#2d5a3a')))
cmds.append(dict(command='appearance.assign', params=dict(bodies=['Breakout6Parts'], color='#c9962c')))
json.dump(dict(meta=b['meta'], commands=cmds), open(D + 'body_v8_open.json', 'w'), indent=1)
print('ok')
