import json
from common import *
d=json.loads((HERE/'limbs/tree.json').read_text())[-2]['components']
names=[]
for p in d:
    for o in p['occurrences']:
        if o['name'] in ('Body:1',) or o['name'].endswith('rollfixed:1'):
            names+=p['bodies']
(HERE/'fixed').mkdir(exist_ok=True)
idx={n:i for i,n in enumerate(names)}
(HERE/'fixed/index.json').write_text(json.dumps(idx,indent=0))
todo=[cmd('file.export',path=str(HERE/f'fixed/{i}.stl'),bodies=[n],chord=.1) for n,i in idx.items() if not (HERE/f'fixed/{i}.stl').exists()]
print(len(names))
if todo: run_recipe('fixed/export',todo,'--in',REF_ASM,'--quiet')
