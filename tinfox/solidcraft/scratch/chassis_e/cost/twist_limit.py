#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""A twist limit with a purpose: the body's torsion mode against the leg control loops, and foot placement.

Inertias come from the model (export/mjcf/tinfox.xml: link masses and inertia tensors, legs at the stand pose,
hip 30 deg, knee -60 deg). The leg links are RS06 legs; the body entry there is the D body (5.62 kg), used only for
its roll inertia share, which is small next to the legs'.

Mode: the antisymmetric (twist) mode of the two end walls on the body torsion spring k. Each end carries its roll
motors and housings (rigid with the wall) and two legs, each joined to the wall by its roll servo (stiffness kp
about the roll axis, at y +-0.068 m). Per end, two coordinates: the wall's rotation theta about the body x axis,
and the legs' rotation phi relative to the wall about their roll axes; the inertia matrix is exact for rigid links.
The body's own roll inertia is lumped one fifth at each end (a uniform free-free torsion bar's first mode puts an
equivalent 2/pi^2 of it at each end).
Usage: twist_limit.py [k N m/deg ...]
"""
import sys, math, pathlib, numpy as np, xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[3]
P = np.array([0.068, 0.0])           # roll axis (y, z) of a left leg, m


def links():
    t = ET.parse(ROOT / "export/mjcf/tinfox.xml").getroot()
    out = []
    def frame(b):
        p = np.array([float(v) for v in b.get('pos', '0 0 0').split()])
        a = b.get('xyaxes')
        if not a:
            return np.eye(3), p
        a = np.array([float(v) for v in a.split()]); x = a[:3] / np.linalg.norm(a[:3]); y = a[3:] - x * (x @ a[3:])
        y /= np.linalg.norm(y); return np.stack([x, y, np.cross(x, y)], 1), p
    def walk(b, R0, p0):
        R, p = frame(b); Rw, pw = R0 @ R, p0 + R0 @ p
        i = b.find('inertial')
        if i is not None:
            m = float(i.get('mass')); c = np.array([float(v) for v in i.get('pos').split()])
            f = [float(v) for v in i.get('fullinertia').split()]
            I = np.array([[f[0], f[3], f[4]], [f[3], f[1], f[5]], [f[4], f[5], f[2]]])
            out.append((b.get('name'), m, pw + Rw @ c, (Rw @ I @ Rw.T)[0, 0]))
        for ch in b.findall('body'):
            walk(ch, Rw, pw)
    for b in t.find('worldbody').findall('body'):
        walk(b, np.eye(3), np.zeros(3))
    return out


def end_matrices():
    L = links()
    body = [l for l in L if l[0] == 'Body'][0]
    I_body = body[3] + body[1] * (body[2][1] ** 2 + body[2][2] ** 2)
    fixed = sum(l[3] + l[1] * (l[2][1] ** 2 + l[2][2] ** 2) for l in L if l[0] == 'FL_rollfixed')
    Mtt = Mtp = Mpp = 0.0
    for n, m, c, Io in L:
        if not n.startswith('FL_') or n == 'FL_rollfixed':
            continue
        r = np.array([c[1], c[2]]) - P
        Mtt += m * (P @ P + r @ r + 2 * P @ r) + Io
        Mtp += m * (r @ r + P @ r) + Io
        Mpp += m * (r @ r) + Io
    # one end: the wall with two roll-fixed groups, two legs, one fifth of the body
    Ie = 2 * fixed + I_body / 5
    return Ie, 2 * Mtt, 2 * Mtp, 2 * Mpp, I_body


def mode_hz(k_Nm_deg, kp):
    """Lowest antisymmetric mode, Hz. k: body torsion stiffness (N m/deg); kp: one roll servo (N m/rad), inf = rigid."""
    Ie, Mtt, Mtp, Mpp, _ = end_matrices()
    kh = 2 * k_Nm_deg * 180 / math.pi          # half model: the mid-section is a node, each half spring is 2k
    if kp == math.inf:
        return math.sqrt(kh / (Ie + Mtt)) / 2 / math.pi
    M = np.array([[Ie + Mtt, Mtp], [Mtp, Mpp]])
    K = np.array([[kh, 0.0], [0.0, 2 * kp]])
    w2 = np.linalg.eigvals(np.linalg.solve(M, K)).real
    # the twist mode is the one whose shape moves the wall most; report both
    return sorted(math.sqrt(max(x, 0)) / 2 / math.pi for x in w2)


if __name__ == "__main__":
    Ie, Mtt, Mtp, Mpp, Ib = end_matrices()
    print(f"one end: walls + roll groups {Ie:.4f} kg m2 (body share {Ib/5:.4f}); two legs about the body axis {Mtt:.4f}, "
          f"about their own roll axes {Mpp:.4f}, coupling {Mtp:.4f}")
    print(f"rigid legs: end inertia {Ie + Mtt:.4f} kg m2")
    for kp in (50, 100, 200, 500):
        print(f"   leg roll resonance on its servo alone (kp {kp}): {math.sqrt(kp / (Mpp / 2)) / 2 / math.pi:.1f} Hz")
    ks = [float(a) for a in sys.argv[1:]] or [10.5, 17.1, 23.3, 26.4, 33.8, 280]
    for k in ks:
        row = [f"rigid legs {mode_hz(k, math.inf):5.1f}"]
        for kp in (50, 100, 200, 500):
            f = mode_hz(k, kp)
            row.append(f"kp {kp}: {f[0]:4.1f}/{f[1]:5.1f}")
        print(f"k {k:6.1f} N m/deg ({33.8 / k:.2f} deg at 33.8 N m): " + "  ".join(row))
    # foot placement: at the stand pose the foot is about 0.139 m out and 0.28 m below the roll axes' line
    for th in (1.0, 1.3, 2.0, 3.0):
        h = math.radians(th / 2)
        print(f"twist {th} deg: each end turns {th/2} deg from the mean; a foot moves {h*139:.1f} mm vertically, {h*280:.1f} mm sideways")
    # The limit. The physical failure is a structural mode inside, or close above, the joint loops' band, where the
    # loops would excite it. With the legs on their servos the twist mode (the upper root) is lowest at the lowest gain,
    # so the limit asks for it at twice the 20 Hz top of a joint loop band at a low roll gain (learned policies run
    # roughly kp 20..100 N m/rad on legs of this size; kp 500 is the RS06's ceiling). Rigid legs (the old 30 Hz
    # reading) would need locked servos, which do not occur.
    from scipy.optimize import brentq
    print("\nlimit: twist mode with the legs on their servos at 40 Hz (2 x 20 Hz):")
    for kp in (20, 50, 100):
        k40 = brentq(lambda k: mode_hz(k, kp)[1] - 40.0, 1.0, 200.0)
        print(f"   kp {kp:3d}: k >= {k40:.1f} N m/deg, twist <= {33.8 / k40:.2f} deg at 33.8 N m")
    for k in (16.2, 17.1, 21.9):
        loss = [1 - mode_hz(k, kp)[0] / math.sqrt(kp / (Mpp / 2)) * 2 * math.pi for kp in (50, 100, 200, 500)]
        print(f"   k {k} ({33.8 / k:.2f} deg): leg roll resonance lowered by " +
              ", ".join(f"{100 * l:.0f} % at kp {kp}" for l, kp in zip(loss, (50, 100, 200, 500))))
