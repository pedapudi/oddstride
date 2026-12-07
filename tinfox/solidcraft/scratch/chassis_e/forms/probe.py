#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Top heights of the skin (ray down) on a grid: the flat roof band must stay at the roof height."""
import sys, trimesh, numpy as np, pathlib
m = trimesh.load(pathlib.Path(__file__).with_name(sys.argv[1] if len(sys.argv) > 1 else 'skin.stl'))
print('bounds', m.bounds.round(1).tolist())
xs = range(-170, 330, 20)
for y in (0, 20, 40, 46, 55, 70, 90, 100):
    row = []
    for x in xs:
        locs, _, _ = m.ray.intersects_location([[x, y, 500]], [[0, 0, -1]])
        row.append(f'{locs[:, 2].max():6.1f}' if len(locs) else '     .')
    print(f'y{y:3d}', ' '.join(row))
print('x   ', ' '.join(f'{x:6d}' for x in xs))
