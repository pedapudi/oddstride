import json, numpy as np, trimesh
idx = json.load(open('fixed/index.json'))
DROP = ('AccessDoor', 'Camera', 'CameraClamp', 'ColorLens', 'Crown', 'Fascia', 'LensLeft', 'LensRight', 'Neck',
        'NoseLid', 'Pan', 'Projector', 'RoundedShell', 'SensorBracket', 'RubberBase')
rows=[]
for n,i in idx.items():
    b=n.split(' (')[0]
    m=trimesh.load(f'fixed/{i}.stl'); lo,hi=m.bounds
    rows.append((b in DROP, n, np.round(lo,1).tolist(), np.round(hi,1).tolist()))
for r in sorted(rows,key=lambda r:-r[3][2]): print(('DROP ' if r[0] else '     ')+r[1][:40].ljust(40), r[2], r[3])
