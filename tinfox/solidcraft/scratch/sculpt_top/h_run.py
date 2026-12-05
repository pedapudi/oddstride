import sys, json
sys.path.insert(0, "/home/sunil/git/oddstride/tinfox/solidcraft/scratch/sculpt_top")
from lab import run, measure, summ
import h_cradle
stage = sys.argv[1]
ok, out, dt, r = run(h_cradle.cradle(stage), save=f"h_cr_{stage}.sc", name=f"h_cr_{stage}")
if ok:
    print(json.dumps(summ(measure(f"h_cr_{stage}.sc"))))
    print([(t['command'], round(t['ms'])) for t in out.get('timings', []) if t['ms'] > 30], out.get('total_ms'))
