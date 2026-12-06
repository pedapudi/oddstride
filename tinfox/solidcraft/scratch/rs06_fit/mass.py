"""leg part masses: baseline build/ vs variant build/v_rs06/ (left-hand parts; per leg)"""
import json, subprocess
ROOT = '/home/sunil/git/oddstride/tinfox/solidcraft'
parts = {"chassis_d_carrier": 1, "knee_stator_ring": 1, "input_crank": 1, "thigh_inner": 1, "thigh_outer": 1, "shin_inner": 1,
         "shin_outer": 1, "foot": 1, "knee_stock": 1, "shin_spine": 1, "pushrod": 1, "thigh_fork_plate": 2, "pivot_sleeve": 2}
def m(f):
    r = subprocess.run(['bash', '-c', 'ulimit -v 8000000; exec "$@"', 'x', ROOT + '/bin/sc', 'eval', f, '--quiet', '--json-out', '/dev/stdout'], capture_output=True, text=True)
    d = json.loads(r.stdout); return sum(b['mass_g'] for b in d['bodies']), {b['name']: b.get('material') for b in d['bodies']}
tot = [0, 0]; rows = []
for p, n in parts.items():
    a, mat = m(f'{ROOT}/build/{p}.sc'); b, _ = m(f'{ROOT}/build/v_rs06/{p}.sc')
    tot[0] += n*a; tot[1] += n*b; rows.append((p, n, round(a, 1), round(b, 1), round(n*(b-a), 1), list(mat.values())))
for r in rows: print(*r)
print('custom parts per leg: RS02 %.1f g, RS06 %.1f g, delta %.1f g' % (tot[0], tot[1], tot[1]-tot[0]))
print('motors per leg: +2 x (621 - 405) = +432 g; robot: 4 x (%.1f + 432) = %.0f g' % (tot[1]-tot[0], 4*(tot[1]-tot[0]+432)))
