"""End-frame part runs for the round-3 foot change: default, parameter edit and restore, roll_y 78 STEP for the body
frame, and the old recipe at roll_y 78 to confirm the STEP regeneration reproduces the existing endframe78.step."""
import json, sys, subprocess
ROOT = '/home/sunil/git/oddstride/tinfox/solidcraft'; sys.path.insert(0, ROOT)
import tinfox_params
O = sys.argv[1]
def script(path, name):
    C = tinfox_params.commands() + json.load(open(path))['commands']
    p = f'{O}/{name}.json'; json.dump(dict(commands=C), open(p, 'w')); return p
def run(p, outs, params=()):
    a = [ROOT + '/bin/sc', 'run', p, '--quiet']
    for k in params: a += ['--param', k]
    for o in outs: a += ['--out', o]
    r = subprocess.run(a, capture_output=True, text=True); print(p.split('/')[-1], params, r.returncode, r.stderr.strip()[-300:])
new = script(ROOT + '/parts/chassis_d_end_frame.json', 'efD'); old = script(O + '/../r3bak/chassis_d_end_frame.json', 'efD_old')
run(new, [f'{O}/efD.stl'])
run(new, [f'{O}/efD_edit.stl'], ('ef_foot_x0=115 mm', 'ef_floor_x0=123.7 mm'))
run(new, [f'{O}/efD_restore.stl'])
run(new, [f'{O}/endframe78_new.step', f'{O}/endframe78_new.stl'], ('roll_y=78 mm',))
run(old, [f'{O}/endframe78_old.stl'], ('roll_y=78 mm',))
b = script(ROOT + '/parts/end_frame.json', 'efB'); run(b, [f'{O}/efB.stl'])
json.dump(dict(commands=[dict(command='file.insert_step', params=dict(path=ROOT + '/scratch/body_form/endframe78.step', name='E', flatten=True, link=False))]), open(f'{O}/stepchk.json', 'w'))
run(f'{O}/stepchk.json', [f'{O}/endframe78_existing.stl'])
