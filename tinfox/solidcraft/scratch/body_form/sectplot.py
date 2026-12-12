"""YZ sections of a mesh at given X stations (debug view of the nose form)."""
import sys, trimesh, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
m = trimesh.load(sys.argv[1]); xs = [float(v) for v in sys.argv[3].split(',')]
fig, ax = plt.subplots(1, len(xs), figsize=(4 * len(xs), 4))
for a, x in zip(np.atleast_1d(ax), xs):
    L = trimesh.intersections.mesh_plane(m, [1, 0, 0], [x, 0, 0])
    for seg in L: a.plot(seg[:, 1], seg[:, 2], 'k-', lw=1)
    t = np.linspace(0, 2 * np.pi, 200)
    for sy in (1, -1): a.plot(sy * 78 + 77 * np.cos(t), 77 * np.sin(t), 'r:', lw=.6); a.plot(sy * 78 + 66 * np.cos(t), 66 * np.sin(t), 'b:', lw=.6)
    a.set_xlim(-110, 110); a.set_ylim(-20, 125); a.set_aspect('equal'); a.set_title(f'X {x:.0f}'); a.grid(lw=.3)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=70)
