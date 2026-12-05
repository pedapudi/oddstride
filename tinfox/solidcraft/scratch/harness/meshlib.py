"""Load the fastcheck mesh cache of an assembly (world coordinates at the saved pose)."""
import json, pathlib, numpy as np, trimesh
ROOT = pathlib.Path(__file__).resolve().parents[2]
def load(cache):
    d = ROOT / "build" / "fastcheck_cache" / cache
    s = json.loads((d / "scene.json").read_text()); m = np.load(d / "meshes.npz")
    out = []
    for i, b in enumerate(s["bodies"]):
        out.append(dict(b, mesh=trimesh.Trimesh(m[f"v{i}"], m[f"f{i}"], process=False)))
    return s, out
