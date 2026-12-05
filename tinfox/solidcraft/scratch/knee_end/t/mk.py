import sys, json; sys.path.insert(0,'scratch/knee_end'); sys.path.insert(0,'.')
import build as B, importlib
import form2, os
for k in ('NH','NK','STEP'):
    if os.environ.get(k): setattr(form2, k, int(os.environ[k]))
from gen_thigh import PARAMS as TP
extra = json.loads(sys.argv[2]) if len(sys.argv) > 2 else []
cmds = B.shared_params() + list(TP) + form2.PARAMS + form2.form("F", int(sys.argv[1])) + extra
json.dump({"commands": cmds}, open('scratch/knee_end/t/run.json', 'w'))
