"""Rest-pose assemblies from rest.json (SolidCraft joint values per leg): tinfox_rest_{belly,sphinx}.json."""
import json
B = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
R = json.load(open(B + 'rest.json'))
base = json.load(open(B + 'tinfox_A.json'))['commands']
for pose, legs in R.items():
    C = [dict(c) for c in base]
    for l, r in legs.items():
        for j, v in zip(('knee', 'hip', 'roll'), (r['sc'][2], r['sc'][1], r['sc'][0])):
            C.append(dict(command='joint.drive', params=dict(joint=f'{l}_{j}', value=v)))
    json.dump(dict(commands=C), open(B + f'tinfox_rest_{pose}.json', 'w'), indent=1)
