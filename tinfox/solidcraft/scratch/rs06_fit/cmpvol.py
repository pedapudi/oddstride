"""compare volume, area and faces of built parts between two build folders"""
import json, subprocess, sys, pathlib
a, b = map(pathlib.Path, sys.argv[1:3]); names = sys.argv[3:]
def ev(f):
    r = subprocess.run(['bash', '-c', 'ulimit -v 16000000; exec "$@"', 'x', '/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc', 'eval', str(f), '--quiet', '--json-out', '/dev/stdout'], capture_output=True, text=True)
    d = json.loads(r.stdout); return [(x['name'], round(x['volume_mm3'], 2), round(x['area_mm2'], 2), x['faces']) for x in d['bodies']]
for n in names:
    x, y = ev(a / f'{n}.sc'), ev(b / f'{n}.sc')
    print(n, 'SAME' if x == y else 'DIFF', x if x == y else (x, y))
