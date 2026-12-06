"""v8 derived values (run with study_python.sh): neck stations from the guard-inclusive free map, band vent spans.
Neck flank rule: at each station the flank is one straight line from the shoulder (plan cap, a straight taper from the
block front 67 to the head 60) down to the underside, at the smallest lean that keeps it REV inside the free map
(union RS02+RS06 sweep, guard 5.25) over its whole height. The reveal to the sweep is then REV where it binds and is
reported along the flank. -> derive_v8.json"""
import json, math, numpy as np
P = json.load(open('params_v8.json'))
d = np.load('freeneck.npz'); FX, FZ, FW = d['X'], d['Z'], d['w'].astype(float)
def free(x, z):
    i = np.clip(np.searchsorted(FX, x) - 1, 0, len(FX) - 2); j = np.clip(np.searchsorted(FZ, z) - 1, 0, len(FZ) - 2)
    tx = (x - FX[i]) / (FX[i + 1] - FX[i]); tz = (z - FZ[j]) / (FZ[j + 1] - FZ[j])
    return ((1 - tx) * (1 - tz) * FW[i, j] + tx * (1 - tz) * FW[i + 1, j] + (1 - tx) * tz * FW[i, j + 1] + tx * tz * FW[i + 1, j + 1])
X0, X1 = P['NECK_X0'], P['XFB']
def ztop(x): return P['ZPK'] + P['KTOP'] * (x - X0)
def cap(x): return P['W_FRONT'] - (P['W_FRONT'] - P['HW']) * (x - X0) / (X1 - X0)
US = P['NECK_UNDER']          # polyline of the underside (fillets drawn in the sketch; corners used here, conservative)
def under(x):
    for (xa, za), (xb, zb) in zip(US, US[1:]):
        if xa <= x <= xb: return za + (zb - za) * (x - xa) / (xb - xa)
    return US[-1][1]
REV = P['REV_NECK']
st = []
for x in P['NECK_X']:
    zc = ztop(x) - P['RSH']; zl = under(x); c = cap(x)
    zs = np.linspace(zl, zc, 60)
    lam = 0.0
    for lam in np.arange(0.0, 45.01, 0.1):
        y = c - (zc - zs) * math.tan(math.radians(lam))
        if np.all(y <= free(x, zs) - REV): break
    y = c - (zc - zs) * math.tan(math.radians(lam)); rv = free(x, zs) - y
    zb = zl - 12.0
    st.append(dict(x=x, zp=ztop(x), zb=zb, yb=c - (zc - zb) * math.tan(math.radians(lam)), lean=round(float(lam), 1),
                   cap=round(c, 2), zl=round(zl, 2), reveal=[round(float(rv.min()), 2), round(float(np.median(rv)), 2), round(float(rv.max()), 2)]))
    print(f"X {x:6.1f} top {ztop(x):6.1f} under {zl:5.1f} cap {c:5.1f} lean {lam:4.1f}  reveal min/med/max {rv.min():.1f}/{np.median(rv):.1f}/{rv.max():.1f}")
# band vents: developed length along the torso section between z0 and z1 (side Y > 0), from the section polyline
sec = np.array(P['SECTION'])                              # sampled outer half-section (y, z), belly centre -> side top
def dev(z0, z1):
    s = 0.0
    for (ya, za), (yb, zb) in zip(sec, sec[1:]):
        lo, hi = max(min(za, zb), z0), min(max(za, zb), z1)
        if hi > lo: s += math.hypot(yb - ya, zb - za) * (hi - lo) / abs(zb - za) if zb != za else 0.0
    return s
V = {}
for nm, need, x0, x1, z0 in (('inlet', P['INLET_GROSS'], *P['INLET_X'], P['INLET_Z0']), ('exhaust', P['EXH_GROSS'], *P['EXH_X'], P['EXH_Z0'])):
    L = need / (x1 - x0)
    z1 = next(z for z in np.arange(z0 + 1, 48, 0.1) if dev(z0, z) >= L)
    V[nm] = dict(x0=x0, x1=x1, z0=z0, z1=round(float(z1) + 0.05, 1), developed=round(dev(z0, z1), 1), gross=round(dev(z0, z1) * (x1 - x0)))
    print(nm, V[nm])
json.dump(dict(stations=st, vents=V), open('derive_v8.json', 'w'), indent=1)
