"""Assemblies for the body form: body group (frames, boards, packs, lidar on the head top), robot standing and at
full tuck. usage: asm_variants.py TAG lidar_x frame.sc FR_roll_at_tuck"""
import json, sys
B = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
V, XL, FRAME, ROLL = sys.argv[1], float(sys.argv[2]), sys.argv[3], float(sys.argv[4])
g = json.load(open(B + 'body_group_bf.json'))['commands']; out = []
for c in g:
    p = dict(c['params'])
    if p.get('name') in ('EndFrameFront', 'EndFrameRear'): p['path'] = FRAME
    if p.get('name') == 'BodyForm': p['path'] = B + 'body_form.sc'
    if p.get('name') == 'Lidar': p['matrix'] = [1, 0, 0, XL - 165., 0, 1, 0, 0, 0, 0, 1, 21.29]
    out.append(dict(command=c['command'], params=p))
json.dump(dict(commands=out), open(B + f'group_{V}.json', 'w'), indent=1)
for src, dst in (('tinfox_bf.json', f'tinfox_{V}.json'), ('tinfox_bf_tuck.json', f'tinfox_{V}_tuck.json')):
    C = json.load(open(B + src))['commands']
    for c in C:
        if c['params'].get('path', '').endswith('body_group_bf.sc'): c['params']['path'] = B + f'group_{V}.sc'
    if 'tuck' in dst:
        for c in C[83:]:
            if c['command'] == 'joint.drive' and c['params']['joint'] == 'FL_roll': c['params']['value'] = -ROLL
            if c['command'] == 'joint.drive' and c['params']['joint'] == 'FR_roll': c['params']['value'] = ROLL
    json.dump(dict(commands=C), open(B + dst, 'w'), indent=1)
