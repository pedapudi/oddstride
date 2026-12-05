import sys, json
sys.path.insert(0, "/home/sunil/git/oddstride/tinfox/solidcraft/scratch/sculpt_top")
from lab import run, measure, summ, C
import h_cradle
o = dict(az="76.5 mm", aw0="34 mm", ah0="21 mm", ar0="18 mm", aw1="18 mm", ah1="12.5 mm", ar1="10 mm")
cm = h_cradle.cradle("all", o)
name = sys.argv[1]
pts = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
if pts:
    cm.insert(len(cm) - 1, C("solid.fillet", edges=pts, radius=sys.argv[3] if len(sys.argv) > 3 else "8 mm", body="HeadCradle", name="ArmBlend"))
ok, out, dt, r = run(cm, save=f"{name}.sc", name=name)
if ok:
    print(json.dumps(summ(measure(f"{name}.sc"))))
    print([(t['command'], round(t['ms'])) for t in out.get('timings', []) if t['ms'] > 30])
