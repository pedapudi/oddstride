import json, subprocess, sys
sys.path.insert(0, '.')
from build import shared_params, SC
src = json.load(open(sys.argv[1]))['commands']
prev = None
for i, c in enumerate(src):
    if c['command'].startswith(('parameters', 'sketch.', 'material', 'appearance')):
        continue
    cmds = shared_params() + src[:i+1]
    r = subprocess.run([SC, 'eval', '-', '--quiet', '--json-out', '/dev/stdout'], input=json.dumps({'commands': cmds}), text=True, capture_output=True)
    try:
        b = json.loads(r.stdout)['bodies'][0]
        v = b['volume_mm3']
        print(f"{c['params'].get('name'):18s} V={v:10.1f} dV={(v-(prev or 0)):10.1f} faces={b['faces']} closed={b['closed']}")
        prev = v
    except Exception as e:
        print(c['params'].get('name'), 'ERR', r.stderr[-500:])
