import sys, json; sys.path.insert(0,'scratch/knee_end'); sys.path.insert(0,'.')
import build as B, form3
from gen_thigh import PARAMS as TP
cmds = B.shared_params() + list(TP) + form3.PARAMS + form3.form("F", int(sys.argv[1]))
json.dump({"commands": cmds}, open('scratch/knee_end/t/run3.json', 'w'))
