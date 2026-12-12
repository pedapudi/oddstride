import json, subprocess, sys
d = json.load(open('body_form.json')); C = d['commands']
k = next(i for i, c in enumerate(C) if c['params'].get('name') == 'LidarCollar') + 1
trials = json.loads(sys.argv[1]); ok = []
for name, pts, r in trials:
    f = [dict(command='solid.fillet', params=dict(body='Body', edges=p, radius=rr, name=n)) for n, p, rr in ok + [(name, pts, r)]]
    t = dict(d, commands=C[:k] + f + C[k:])
    json.dump(t, open('/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/f.json', 'w'))
    p = subprocess.run(['../../bin/sc', 'eval', '/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/f.json', '--quiet'], capture_output=True, text=True)
    err = [l for l in (p.stdout + p.stderr).splitlines() if 'error' in l.lower()]
    print(name, r, 'OK' if not err else err[0][:260], flush=True)
    if not err: ok.append((name, pts, r))
json.dump([dict(command='solid.fillet', params=dict(body='Body', edges=p, radius=r, name=n)) for n, p, r in ok], open('fillets.json', 'w'), indent=1)
