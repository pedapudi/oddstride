"""Leg self-interference and leg-to-end-frame sweeps on a lite leg assembly (FL on the end frame).
Roll runs over the current hard stops, -45 (inward) .. +60 (outward), at the stand and at the tuck.
usage: leg_motion2.py build/asm_lite_D.../leg.sc out.json"""
import json, subprocess, sys, time, pathlib
ROOT = pathlib.Path('/home/sunil/git/oddstride/tinfox/solidcraft'); SC = str(ROOT / 'bin/sc'); L = 'FL'
def study(name, steps, keys): return {"command": "motion.study", "params": {"name": name, "steps": steps, "keys": [{"joint": f"{L}_{j}", "points": p} for j, p in keys]}}
cmds = [
 {"command": "joint.limits", "params": {"joint": f"{L}_roll", "min": -45, "max": 60}},
 study("KneeSweep", 54, [("hip", [[0, 30], [54, 30]]), ("knee", [[0, -48], [54, -156]])]),
 {"command": "motion.interference", "params": {"study": "KneeSweep", "budget_s": 400}},
 study("HipSweep", 58, [("knee", [[0, -130], [58, -130]]), ("hip", [[0, -90], [58, 200]])]),
 {"command": "motion.interference", "params": {"study": "HipSweep", "budget_s": 400}},
 study("RollStand", 42, [("hip", [[0, 30], [42, 30]]), ("knee", [[0, -60], [42, -60]]), ("roll", [[0, -45], [42, 60]])]),
 {"command": "motion.interference", "params": {"study": "RollStand", "budget_s": 400}},
 study("RollTuck", 42, [("hip", [[0, 80], [42, 80]]), ("knee", [[0, -150], [42, -150]]), ("roll", [[0, -45], [42, 60]])]),
 {"command": "motion.interference", "params": {"study": "RollTuck", "budget_s": 400}},
]
for lo, hi in ((0, 60), (0, -45)):
    cmds.append({"command": "joint.sweep", "params": {"joint": f"{L}_roll", "from": lo, "to": hi, "step": 3,
        "occurrences": [f"{L}_thigh", f"{L}_shin", f"{L}_carrier"], "against": ["Frame"], "report_gaps": True}})
script = pathlib.Path(sys.argv[2]).with_suffix('.cmds.json'); script.write_text(json.dumps({"commands": cmds}, indent=1))
t = time.time()
r = subprocess.run(['bash', '-c', 'ulimit -v 20000000; exec "$@"', 'x', SC, 'run', str(script), '--in', sys.argv[1], '--results', '--quiet', '--json-out', sys.argv[2]], capture_output=True, text=True)
print('exit', r.returncode, f'{time.time()-t:.0f} s', r.stderr[-600:])
res = json.loads(pathlib.Path(sys.argv[2]).read_text()); res = res['results'] if isinstance(res, dict) else res
for c, x in zip(cmds, res):
    if c['command'] == 'motion.interference':
        print(c['params']['study'], 'clear' if x.get('clear') else 'COLLISIONS', 'pairs', json.dumps(x.get('pairs'))[:900])
    if c['command'] == 'joint.sweep':
        print('roll sweep', c['params']['from'], '->', c['params']['to'], json.dumps({k: v for k, v in x.items() if k != 'steps'})[:900])
