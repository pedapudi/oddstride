import json, sys, subprocess
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft')
import build, tinfox_params as T
d = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/parts/chassis_d_carrier.json'))
mods = json.loads(sys.argv[1])  # {name: params-patch or null to drop}
C = []
for c in d['commands']:
    n = c['params'].get('name')
    if n in mods:
        if mods[n] is None: continue
        c = {**c, 'params': {**c['params'], **mods[n]}}
    C.append(c)
cmds = T.resolve_picks(build.shared_params() + C)
r, dt = build.run_script(cmds, save=sys.argv[2] if len(sys.argv) > 2 else None)
print('rc', r.returncode, r.stderr[-400:])
