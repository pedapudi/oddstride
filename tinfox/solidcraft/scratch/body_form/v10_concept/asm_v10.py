"""v10 assemblies (from v9/asm_v9.py): internals (layout_belly_top boxes moved to the v9 frame), the chassis group (current end frames, pack
dock and packs, v9 body, internals) and the RS06 legs of build/asm_lite_D at hips +-HIP (roll_y 68, no Y shift).
Writes internals_v9.json, group_v9{,_cap,_open}.json, tinfox_v9{,_rest,_cap,_open}.json."""
import os
import json
D = os.path.dirname(os.path.abspath(__file__)) + '/'
S = '/home/sunil/git/oddstride/tinfox/solidcraft/'
P = json.load(open(D + 'body_v10_params.json'))
SH = P['DL'] / 2
LAY = json.load(open(S + 'scratch/layout_2deck/layout_belly_top.json'))
# ---- internals: plates, webs, rear deck, fans, receiver, boards (pcb + parts). Owner follow-up (c): the front stepped
# plate and everything on it sit 0.6 higher (tongue on the frame top 49.25).
KEEP = {'plate', 'web', 'fan', 'recv', 'resistor', 'pcb', 'part', 'hw'}
COLS = {'plate': '#9a9b98', 'web': '#9a9b98', 'deck': '#9a9b98', 'fan': '#1b1c1e', 'recv': '#55585b', 'resistor': '#6a5a3a',
        'pcb': '#2d5a3a', 'part': '#c9962c', 'hw': '#b8bbbd'}
C = []; groups = {}
for i, q in enumerate(LAY['boxes']):
    k = q['kind']
    a, b = list(q['a']), list(q['b'])
    if k == 'deck' and a[0] < -100: pass                       # the rear deck stays; the old top deck strips are the rails' seat now
    elif k not in KEEP: continue
    if min(b[j] - a[j] for j in range(3)) < 0.05: continue
    if a[2] >= 48.6 and a[0] >= 51.0 - 1e-6 and k not in ('deck',): a[2] += 0.6; b[2] += 0.6
    a[0] -= SH; b[0] -= SH
    n = f'I{i}'
    C.append(dict(command='solid.box', params=dict(length=f'{b[0]-a[0]:.3f} mm', width=f'{b[1]-a[1]:.3f} mm', height=f'{b[2]-a[2]:.3f} mm',
                  corner=[f'{a[0]:.3f} mm', f'{a[1]:.3f} mm', f'{a[2]:.3f} mm'], operation='new', body_name=n, name=n + 'X')))
    groups.setdefault('deck' if k == 'deck' else k, []).append(n)
for k, ns in groups.items():
    for j in range(0, len(ns), 400):
        C.append(dict(command='appearance.assign', params=dict(bodies=ns[j:j + 400], color=COLS[k])))
pass  # internals unchanged from v9: v9/internals_v9.sc
# ---- chassis group
def tx(m, dx):
    m = list(m) if m else [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
    m[3] += dx; return m
def group(body, out, internals=True):
    src = json.load(open(S + 'build/asm_lite_D/recipes/body_group-lite-D.json'))['commands']
    cmds = []
    for c in src:
        p = dict(c['params']); n = p.get('name', '')
        if c['command'] != 'component.insert_design': continue
        if n == 'EndFrameFront': p['matrix'] = tx(p.get('matrix'), SH)
        elif n == 'EndFrameRear': p['matrix'] = tx(p.get('matrix'), -SH)
        elif n in ('PackBridge', 'PackReceiver', 'PackCapture', 'PackRight', 'PackLeft'): p['matrix'] = tx(p.get('matrix'), -SH)
        else: continue
        cmds.append(dict(command='component.insert_design', params=p))
    cmds.append(dict(command='component.insert_design', params=dict(path=D + f'{body}.sc', name='BodyForm')))
    if internals: cmds.append(dict(command='component.insert_design', params=dict(path='/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9/internals_v9.sc', name='Internals')))
    json.dump(dict(meta=dict(material='ASA'), commands=cmds), open(D + f'{out}.json', 'w'), indent=1)
def asm(grp, out, rest=False):
    t = json.load(open(S + 'build/asm_lite_D/recipes/tinfox-lite-D.json'))
    for c in t['commands']:
        p = c['params']
        if p.get('name') == 'Body': p['path'] = D + f'{grp}.sc'; continue
        if c['command'] == 'component.insert_design':
            p['matrix'][3] += SH if p['matrix'][3] > 0 else -SH
        if c['command'] == 'joint.create':
            for k in ('a', 'b'):
                pt = p[k]['point']; pt[0] += SH if pt[0] > 0 else -SH
    t['commands'] = [c for c in t['commands'] if c['command'] != 'joint.list']
    if rest:
        for c in t['commands']:
            if c['command'] == 'joint.drive':
                leg, jn = c['params']['joint'].split('_')
                v = {'roll': 29, 'hip': 64, 'knee': -154}[jn]
                c['params']['value'] = -v if (jn == 'roll' and leg[1] == 'R') else v
            if c['command'] == 'joint.limits': c['params']['min'] = -156
        zf = P['ZF']
        t['commands'].append(dict(command='solid.box', params=dict(length='1100 mm', width='840 mm', height='3 mm', corner=['-550 mm', '-420 mm', f'{zf - 3:.3f} mm'],
                                                                   operation='new', body_name='Ground', name='GroundX')))
        t['commands'].append(dict(command='appearance.assign', params=dict(bodies=['Ground'], color='#d9dcde')))
    json.dump(t, open(D + f'{out}.json', 'w'), indent=1)
group('body_v10', 'group_v10'); asm('group_v10', 'tinfox_v10')
group('body_v10_cap', 'group_v10_cap'); asm('group_v10_cap', 'tinfox_v10_cap')
for tag, hide in (('open', ['Shell', 'Grommets', 'TrackL', 'TrackR', 'RadioBlock', 'GnssBlock', 'KnobRadio', 'KnobGnss']), ('under', ['BottomPanel'])):
    b = json.load(open(D + 'body_v10.json'))
    cmds = [c for c in b['commands'] if c['command'] != 'file.export'] + [dict(command='browser.visibility', params=dict(visible=False, items=hide))]
    json.dump(dict(meta=b['meta'], commands=cmds), open(D + f'body_v10_{tag}.json', 'w'))
    group(f'body_v10_{tag}', f'group_v10_{tag}')
print('ok')
