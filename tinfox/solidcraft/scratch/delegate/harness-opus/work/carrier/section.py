"""Section check of the lane relief with the carrier recipe's own method and load case
(build/chassis_d_match/carrier_section.py: 250 N vertical, +/-150 N lateral, 17 N m hip peak)."""
import json,sys,pathlib
import numpy as np, gmsh, trimesh
work=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(work.parents[4]/'scratch/topD'))
from mechanical_strength import properties, require_mesh, section, warping
src=(work.parents[4]/'build/chassis_d_match/carrier_section.py').read_text()
ns={**globals(),'WORK':work,'__file__':str(work/'x.py')}
exec(src.split('gmsh.initialize()')[0].replace('work = Path(__file__).resolve().parent','work = WORK'),ns)
compute=ns['compute']
for n in ('carrier_shared','carrier_lane'):
    m=trimesh.load(work/f'{n}.stl');print(n,'volume mm3',round(m.volume,1),'watertight',m.is_watertight)
gmsh.initialize();gmsh.option.setNumber("General.Terminal",0);gmsh.option.setNumber("General.NumThreads",1)
rows=[]
try:
    for st in (-60.,-55.6,-53.6,-53.0,-52.0,-50.0,-46.0):
        row={'axis':'X','at_mm':st}
        for n in ('carrier_shared','carrier_lane'):
            try: row[n]=compute(n,'X',st,.35)
            except Exception as e: row[n]={'error':str(e)[:120]}
        rows.append(row)
        print(st,[(n,round(row[n].get('area_mm2',0),1),round(row[n].get('equivalent_mpa',0),2),round(min(np.linalg.eigvalsh(row[n]['inertia_mm4'])) if 'inertia_mm4' in row[n] else 0)) for n in ('carrier_shared','carrier_lane')],flush=True)
finally: gmsh.finalize()
(work/'section.json').write_text(json.dumps(rows,indent=1))
