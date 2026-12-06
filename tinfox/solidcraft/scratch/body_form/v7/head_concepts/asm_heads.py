"""Assemblies for the head concepts: v7 chassis group (asm_v7.py recipe) with body_{A,B,C}[_cap].sc; RS02 legs at the nominal stand."""
import json
H = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
D = H + 'v7/head_concepts/'
DROP = {'BoardRack', 'CircuitFront', 'CircuitRear', 'CircuitLogic', 'CircuitCore', 'CircuitPower', 'Lidar'}
for c in ('A', 'B', 'C', 'A_cap', 'B_cap', 'C_cap'):
    g = json.load(open(H + 'group_v5q.json'))
    g['commands'] = [k for k in g['commands'] if k['params'].get('name') not in DROP]
    for k in g['commands']:
        if k['params'].get('name') == 'BodyForm': k['params']['path'] = D + f'body_{c}.sc'
    json.dump(g, open(D + f'group_{c}.json', 'w'), indent=1)
    t = json.load(open(H + 'tinfox_v5q.json'))
    for k in t['commands']:
        if k['params'].get('name') == 'Body': k['params']['path'] = D + f'group_{c}.sc'
    json.dump(t, open(D + f'tinfox_{c}.json', 'w'), indent=1)
