import json, sys
H = '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/'
for k in 'ABC':
    up, lo = ('Shell', 'Belly') if k == 'A' else ('Crown', 'Band')
    C = [dict(command='file.export', params=dict(path=H + f'v6/out_{k}_{b}.stl', bodies=[b], chord=0.1)) for b in (up, lo, 'Keel', 'Visor')]
    json.dump(dict(commands=C), open(H + f'v6/export_{k}.json', 'w'))
