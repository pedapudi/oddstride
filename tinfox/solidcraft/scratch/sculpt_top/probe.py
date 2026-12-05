"""Vertical/horizontal ray probe on an STL export: python probe.py file.sc 'x,y' ... -> Z hits."""
import sys, subprocess, struct, pathlib, numpy as np
SC = str(pathlib.Path(__file__).resolve().parents[2] / "bin" / "sc")
def load(sc, body=None):
    stl = pathlib.Path(sc).with_suffix(".probe.stl")
    args=[SC, "run", "--in", sc, "--out", str(stl), "--quiet", "--chord", "0.02"]
    subprocess.run(args, check=True, capture_output=True)
    b = stl.read_bytes()
    if b[:5] == b"solid" and b"facet" in b[:300]:
        v = [list(map(float, l.split()[1:])) for l in b.decode().splitlines() if l.strip().startswith("vertex")]
        return np.array(v).reshape(-1, 3, 3)
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(float)
def hits(T, o, d):
    o = np.asarray(o, float); d = np.asarray(d, float)
    v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]
    e1, e2 = v1 - v0, v2 - v0
    p = np.cross(d, e2); det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - v0; u = (s * p).sum(1) * inv
    q = np.cross(s, e1); v = (q * d).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    return np.unique(np.round(np.sort(t[m]), 3))
if __name__ == "__main__":
    T = load(sys.argv[1])
    for a in sys.argv[2:]:
        x, y = map(float, a.split(","))
        print(a, "Z hits from below:", list(np.round(hits(T, [x, y, 0.0], [0, 0, 1]), 2)))
