"""Estimate operating-load board rise using the stored copper and declared airflow."""
import json
import sys

from build_noiso import OUTPUT, ROOT_DIR, hashfile
import post

sys.path.insert(0,str(ROOT_DIR/'pdn2'))
from buck_analysis import losses

path=OUTPUT/'pdn2.kicad_pcb'
spec=json.loads((ROOT_DIR/'layout/pdn2/post-spec.json').read_text())
post.fill=lambda board:None
board=post.Board(path,spec['cell_mm'])
results={}
for setup,current,logic in [('Orange Pi',8.6,3.7),('Jetson',12.6,7.7)]:
    # The operating budget gives 23.5 W out per USB-C stage at 92%.
    stage_loss=23.5*(1/.92-1)
    loads=losses(current,48)
    loads.update(U_PDN_PD_1=stage_loss,U_PDN_PD_2=stage_loss,U_LOGIC_EFUSE=logic**2*.005)
    spec['thermal']['sources']=[dict(ref=ref,w=w) for ref,w in loads.items()]
    solved,_=post.thermal_check(board,spec,None,[])
    results[setup]=dict(buck_loss_w=sum(losses(current,48).values()),**solved)
(OUTPUT/'thermal-operating.json').write_text(json.dumps(dict(board_sha256=hashfile(path),results=results),indent=2)+'\n')
for setup,r in results.items():
    print(setup,r['peak_rise_c'],r['at_mm'])
