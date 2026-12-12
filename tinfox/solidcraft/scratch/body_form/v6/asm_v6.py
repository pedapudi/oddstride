"""Assemblies for the v6 concepts: chassis group (frames, spine, pack dock, packs, boards, lidar) + v6 shell, then the
four RS02 legs at the nominal stand (tinfox_v5q.json joints) and at the power-off settled rest (settle_v5q.json)."""
import json, sys
H = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
ZT = dict(A=112., B=112., C=141.)
for k in sys.argv[1:] or 'ABC':
    g = json.load(open(H + 'group_v5q.json'))
    for c in g['commands']:
        p = c['params']
        if p.get('name') == 'Lidar': p['matrix'] = [1, 0, 0, 5.0, 0, 1, 0, 0, 0, 0, 1, ZT[k] - 100.0]
        if p.get('name') == 'BodyForm': p['path'] = H + f'v6/body_v6_{k}.sc'
    json.dump(g, open(H + f'v6/group_v6_{k}.json', 'w'), indent=1)
    t = json.load(open(H + 'tinfox_v5q.json'))
    for c in t['commands']:
        if c['params'].get('name') == 'Body': c['params']['path'] = H + f'v6/group_v6_{k}.sc'
    json.dump(t, open(H + f'v6/tinfox_v6_{k}.json', 'w'), indent=1)
    r = json.loads(json.dumps(t))
    for c in r['commands']:
        if c['command'] == 'joint.drive':
            j = c['params']['joint']; leg, jn = j.split('_')
            v = {'roll': 29, 'hip': 64, 'knee': -154}[jn]
            c['params']['value'] = -v if (jn == 'roll' and leg[1] == 'R') else v
        if c['command'] == 'joint.limits': c['params']['min'] = -156
    b = json.load(open(H + 'tinfox_v5q_belly.json'))['commands']
    i = [n for n, c in enumerate(b) if c['params'].get('name') == 'GroundSk'][0]
    r['commands'] += b[i:i + 6]
    json.dump(r, open(H + f'v6/tinfox_v6_{k}_rest.json', 'w'), indent=1)
