"""v7 assemblies: chassis group (frames, spine, pack dock, packs; the boards and the old lidar stand-in are left out: the
layout study places every board below the deck) + v7 body; RS02 legs at the nominal stand (tinfox_v5q joints), the
power-off settled rest (settle_v5q.json: roll 29, hip 64, knee -154), the RS06 variant (legs moved from roll_y 68 to 78),
and the open view (neck piece, lid and head module hidden)."""
import json, copy
H = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
S = '/home/sunil/git/oddstride/tinfox/solidcraft/'
DROP = {'BoardRack', 'CircuitFront', 'CircuitRear', 'CircuitLogic', 'CircuitCore', 'CircuitPower', 'Lidar'}
def group(body, out):
    g = json.load(open(H + 'group_v5q.json'))
    g['commands'] = [c for c in g['commands'] if c['params'].get('name') not in DROP]
    for c in g['commands']:
        if c['params'].get('name') == 'BodyForm': c['params']['path'] = H + f'v7/{body}.sc'
    json.dump(g, open(H + f'v7/{out}.json', 'w'), indent=1)
def asm(grp, out, rest=False):
    t = json.load(open(H + 'tinfox_v5q.json'))
    for c in t['commands']:
        if c['params'].get('name') == 'Body': c['params']['path'] = H + f'v7/{grp}.sc'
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
    json.dump(t, open(H + f'v7/{out}.json', 'w'), indent=1)
group('body_v7', 'group_v7'); asm('group_v7', 'tinfox_v7'); asm('group_v7', 'tinfox_v7_rest', rest=True)
group('body_v7_open', 'group_v7_open'); asm('group_v7_open', 'tinfox_v7_open')
# RS06 variant: the fit recipe carries the legs at roll_y 68; shift every leg insert and joint point by 10 outboard
r = json.load(open(S + 'build/asm_lite_D_rs06_rs06fit/recipes/tinfox-lite-D-rs06fit.json'))
for c in r['commands']:
    p = c['params']
    if p.get('name') == 'Body': p['path'] = H + 'v7/group_v7.sc'; continue
    if c['command'] == 'component.insert_design' and 'matrix' in p:
        p['matrix'][7] += 10 if p['matrix'][7] > 0 else -10
    if c['command'] == 'joint.create':
        for k in ('a', 'b'):
            pt = p[k]['point']; pt[1] += 10 if pt[1] > 0 else -10
json.dump(r, open(H + 'v7/tinfox_v7_rs06.json', 'w'), indent=1)
# open body: neck piece, lid and the head module hidden; reserves shown
b = json.load(open(H + 'v7/body_v7.json'))
b['commands'].append(dict(command='browser.visibility', params=dict(visible=False, items=['BayLid', 'CrownFrontLight', 'CrownFront (1)', 'CrownFront (2)',
    'HeadShell', 'VisorPane', 'L2HeadBase', 'L2HeadWindow', 'CamReserve', 'SensorPlate', 'C1SideBase', 'C1SideRotor'])))
b['commands'].append(dict(command='browser.visibility', params=dict(visible=True, items=['RadioReserve', 'GnssReserve', 'SubGhzReserve', 'WifiReserve'])))
json.dump(b, open(H + 'v7/body_v7_open.json', 'w'), indent=1)
print('ok')
