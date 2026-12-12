"""MJCF forward kinematics: link masses and world centres of mass at given joint values (radians, MJCF convention)."""
import numpy as np, xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
X = ET.parse(str(ROOT / 'export/mjcf/tinfox.xml')).getroot()
def T(el):
    p = np.array([float(v) for v in el.get('pos', '0 0 0').split()]); a = np.array([float(v) for v in el.get('xyaxes', '1 0 0 0 1 0').split()])
    x, y = a[:3], a[3:]; z = np.cross(x, y); M = np.eye(4); M[:3, :3] = np.c_[x, y, z]; M[:3, 3] = p; return M
def Rz(t): c, s = np.cos(t), np.sin(t); M = np.eye(4); M[:2, :2] = [[c, -s], [s, c]]; return M
def walk(el, W, q, acc, chain):
    for b in el.findall('body'):
        Wb = W @ T(b); j = b.find('joint'); ch = chain
        if j is not None and j.get('type') == 'hinge':
            Wb = Wb @ Rz(q.get(j.get('name'), float(j.get('ref', 0))) - float(j.get('ref', 0)))
            ch = chain + [(j.get('name'), Wb[:3, 3].copy(), Wb[:3, 2].copy())]
        i = b.find('inertial')
        if i is not None:
            acc.append((b.get('name'), float(i.get('mass')), (Wb @ np.r_[[float(v) for v in i.get('pos').split()], 1])[:3], ch))
        walk(b, Wb, q, acc, ch)
root = X.find('worldbody').find('body')
def links(q):
    acc = []; walk(root, np.eye(4), q, acc, []); return acc
