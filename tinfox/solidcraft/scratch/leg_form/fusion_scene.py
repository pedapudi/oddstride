"""Read-only access to the cached Fusion Leg v46 meshes (no Fusion connection)."""
import gzip, json, numpy as np, pathlib
K = pathlib.Path('/home/sunil/git/oddstride/tinfox/proposals/sculpted/model/fusion_native/kit/cache')
def scene():
    p = json.loads((K/'scenes'/'latest.json').read_text())['path']
    return json.load(gzip.open(p, 'rt'))
def fl(match):
    out = []
    for i in scene()['instances']:
        if 'FL' in i['key'] and match in i['key']:
            z = np.load(K/'meshes'/f"{i['mesh']}.npz")
            T = np.array(i['T'], float).reshape(4, 4)
            out.append((i['key'].split('|')[-1], z['v'].astype(float), z['f'], T))
    return out
def world(v, T):
    return v @ T[:3, :3].T + T[:3, 3]
