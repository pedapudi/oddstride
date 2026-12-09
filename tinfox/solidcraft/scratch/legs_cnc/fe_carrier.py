#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Linear-elastic check of the carrier cup and flange (quadratic tetrahedra, gmsh mesh of the built STEP).

Why: the hand bound in strength.py for the cup ring (the +x half's whole load through one open section at +-z) is
too crude to judge (it gives 293 MPa, an upper bound that ignores the closed ring and the stiff motor). Here the
hip motor is a rigid body tied to the flange underside where its stator face seats (r 29..44, y hip_seat_y):
the stator screws stay preloaded at the worst case (strength.py: 329 N against about 2 kN), so the joint acts glued.
The journal's O50 bearing seat is held (the 6810 pair; it also takes the roll torque, which in the robot goes
through the six M4). Loads at the motor (point C on the hip axis at the seat plane), 2x operating, signed cases:
Fz +500, a 300 N side load along +-x or +-y, M_x and M_y each +-36 N m (RS06 peak: what the roll and pitch motors
can hold), M_z from the side load on its foot lever (x_f +-100 for F_y, y_f 81.2 for F_x).
Output: largest von Mises stress (element centroid) per region, leaving out elements that touch a held or tied node.
6061-T6 E 69 GPa, nu 0.33.   Usage: fe_carrier.py [STEP] [h_mm]
"""
import sys, math, time, itertools, pathlib
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl, gmsh

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import tinfox_params as T
V = T.values()
STEP = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "build/step/carrier.step")
H = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
E, NU = 69000.0, 0.33

t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
gmsh.model.occ.importShapes(STEP); gmsh.model.occ.synchronize()
gmsh.option.setNumber("Mesh.MeshSizeMax", H); gmsh.option.setNumber("Mesh.MeshSizeMin", H / 3)
gmsh.option.setNumber("Mesh.ElementOrder", 2); gmsh.option.setNumber("Mesh.SecondOrderLinear", 1)
gmsh.model.mesh.generate(3)
tags, xyz, _ = gmsh.model.mesh.getNodes()
X = np.zeros((int(tags.max()) + 1, 3)); X[tags.astype(int)] = xyz.reshape(-1, 3)
et, ets, enodes = gmsh.model.mesh.getElements(3)
k = list(et).index(11)
C10 = enodes[k].astype(int).reshape(-1, 10)
gmsh.finalize()
used = np.unique(C10); remap = -np.ones(X.shape[0], int); remap[used] = np.arange(len(used))
X = X[used]; C10 = remap[C10]; nn = len(X); ne = len(C10)
print(f"mesh h {H}: {ne} tet10, {nn} nodes ({time.time() - t0:.1f} s)")

# mid-node edge pairs from the first element (straight-sided)
cor = X[C10[0, :4]]
pairs = []
for m in range(4, 10):
    p = X[C10[0, m]]
    pairs.append(next((i, j) for i, j in itertools.combinations(range(4), 2) if np.allclose((cor[i] + cor[j]) / 2, p, atol=1e-6)))

# barycentric gradients per element
P = X[C10[:, :4]]                                   # (ne,4,3)
A = np.concatenate([np.ones((ne, 4, 1)), P], axis=2)  # rows: [1 x y z] per corner
Ainv = np.linalg.inv(A)                             # L = [1 x y z] @ Ainv  -> grads = Ainv[:,1:,:]
G = np.transpose(Ainv[:, 1:, :], (0, 2, 1))         # (ne,4,3): grad L_i
vol = np.abs(np.linalg.det(A)) / 6.0

lam, mu = E * NU / ((1 + NU) * (1 - 2 * NU)), E / (2 * (1 + NU))
D = np.zeros((6, 6)); D[:3, :3] = lam; D[np.arange(3), np.arange(3)] += 2 * mu; D[3:, 3:] = np.eye(3) * mu


def dNdL(L):
    d = np.zeros((10, 4))
    for i in range(4):
        d[i, i] = 4 * L[i] - 1
    for m, (i, j) in enumerate(pairs):
        d[4 + m, i] = 4 * L[j]; d[4 + m, j] = 4 * L[i]
    return d


def Bmat(L):
    dN = np.einsum("nk,ekc->enc", dNdL(L), G)       # (ne,10,3)
    B = np.zeros((ne, 6, 30))
    B[:, 0, 0::3] = dN[:, :, 0]; B[:, 1, 1::3] = dN[:, :, 1]; B[:, 2, 2::3] = dN[:, :, 2]
    B[:, 3, 0::3] = dN[:, :, 1]; B[:, 3, 1::3] = dN[:, :, 0]
    B[:, 4, 1::3] = dN[:, :, 2]; B[:, 4, 2::3] = dN[:, :, 1]
    B[:, 5, 0::3] = dN[:, :, 2]; B[:, 5, 2::3] = dN[:, :, 0]
    return B


a, b = 0.5854101966249685, 0.1381966011250105
Ke = np.zeros((ne, 30, 30))
for q in range(4):
    L = np.full(4, b); L[q] = a
    B = Bmat(L)
    Ke += np.einsum("eij,jk,ekl->eil", np.transpose(B, (0, 2, 1)), D, B) * (vol / 4)[:, None, None]
dof = (3 * C10[:, :, None] + np.arange(3)).reshape(ne, 30)
rr = np.repeat(dof, 30, axis=1).ravel(); cc = np.tile(dof, (1, 30)).ravel()
ndof = 3 * nn + 6                                   # + rigid motor (u, theta) at C
K = sp.coo_matrix((Ke.ravel(), (rr, cc)), shape=(ndof, ndof)).tocsr()
del Ke

# held: journal O50 seat (x -76.25 .. -55.45, r 25 about X)
r_x = np.hypot(X[:, 1], X[:, 2])
held = np.where((X[:, 0] > V["hx0"] - 0.1) & (X[:, 0] < V["hx0"] + 21.1) & (np.abs(r_x - V["brg_id"] / 2) < 0.05))[0]
# tied to the motor: flange underside (stator seat) r 29..44 about Y
r_y = np.hypot(X[:, 0], X[:, 2])
tied = np.where((np.abs(X[:, 1] - V["hip_seat_y"]) < 1e-3) & (r_y >= V["cup_hole_r"] - 0.01) & (r_y <= 44.0))[0]
print(f"held {len(held)} nodes, tied {len(tied)} nodes")
Cpt = np.array([0.0, V["hip_seat_y"], 0.0]); m0 = 3 * nn
kp = 1e7
rows, cols, vals = [], [], []
for n_ in tied:
    r = X[n_] - Cpt
    # constraint: u_n - u_m - theta x r = 0 ; theta x r = [ty rz - tz ry, tz rx - tx rz, tx ry - ty rx]
    Bc = np.zeros((3, 9)); Bc[:, :3] = np.eye(3); Bc[:, 3:6] = -np.eye(3)
    Bc[:, 6:9] = -np.array([[0, r[2], -r[1]], [-r[2], 0, r[0]], [r[1], -r[0], 0]])
    idx = np.r_[3 * n_ + np.arange(3), m0 + np.arange(3), m0 + 3 + np.arange(3)]
    kk = kp * Bc.T @ Bc
    rows.append(np.repeat(idx, 9)); cols.append(np.tile(idx, 9)); vals.append(kk.ravel())
K = K + sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(ndof, ndof)).tocsr()
fixed = (3 * held[:, None] + np.arange(3)).ravel()
free = np.setdiff1d(np.arange(ndof), fixed)
Kf = K[free][:, free].tocsc()
t1 = time.time(); lu = spl.splu(Kf, permc_spec="COLAMD"); print(f"factorised {len(free)} dof in {time.time() - t1:.1f} s")

yf = V["shin_y"] + V["hip_out_y"] - V["hip_seat_y"]
cases = []
for side in ("x", "y"):
    for s in (1, -1):
        for mx in (1, -1):
            for my in (1, -1):
                for xs in ((1, -1) if side == "y" else (1,)):
                    F = np.array([300.0 * s if side == "x" else 0, 300.0 * s if side == "y" else 0, 500.0])
                    Mz = (100.0 * xs * F[1] - yf * F[0])
                    cases.append(np.r_[F, 36000.0 * mx, 36000.0 * my, Mz])
R = np.zeros((ndof, len(cases)))
for c, L6 in enumerate(cases):
    R[m0:m0 + 6, c] = L6
U = np.zeros((ndof, len(cases))); U[free] = lu.solve(R[free])

# centroid stress
Bc = Bmat(np.full(4, 0.25))
bad = np.zeros(nn, bool); bad[held] = True; bad[tied] = True
ok = ~bad[C10].any(axis=1)
cen = X[C10[:, :4]].mean(axis=1)
regions = {
    "cup ring at +-z (|x| < 15, |z| > 35)": (np.abs(cen[:, 0]) < 15) & (np.abs(cen[:, 2]) > 35),
    "flange and strip over the key window (x > 30, |z| < 25)": (cen[:, 0] > 30) & (np.abs(cen[:, 2]) < 25),
    "neck to cup saddle (-56 < x < -36, |z| < 30)": (cen[:, 0] > -56) & (cen[:, 0] < -36) & (np.abs(cen[:, 2]) < 30),
    "journal (x < -55.45)": cen[:, 0] < V["hx0"] + 21,
    "cup wall below the neck (y < -28)": cen[:, 1] < -28,
}
vm_max = np.zeros(ne)
for c in range(len(cases)):
    ue = U[dof, c]                                     # (ne,30)
    eps = np.einsum("eij,ej->ei", Bc, ue); sig = eps @ D.T
    sx, sy, sz, txy, tyz, txz = sig.T
    vm = np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * (txy ** 2 + tyz ** 2 + txz ** 2))
    vm_max = np.maximum(vm_max, vm)
print(f"{len(cases)} load cases; tip rotation of the motor (worst) {np.abs(U[m0 + 3:m0 + 6]).max() * 180 / math.pi:.3f} deg, "
      f"deflection {np.abs(U[m0:m0 + 3]).max():.3f} mm")
print(f"max von Mises, elements away from held/tied nodes: {vm_max[ok].max():.1f} MPa at {np.round(cen[ok][vm_max[ok].argmax()], 1).tolist()}")
for name, m in regions.items():
    mm = m & ok
    if mm.any():
        i = np.argmax(np.where(mm, vm_max, -1))
        print(f"  {name}: {vm_max[i]:.1f} MPa at {np.round(cen[i], 1).tolist()}")
print(f"all elements incl. held/tied: {vm_max.max():.1f} MPa;  total {time.time() - t0:.0f} s")
