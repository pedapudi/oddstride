"""Thin libngspice wrapper for these simulations: XSPICE code models and PSpice compatibility, so TI's and Infineon's
models run unchanged. libngspice.so.0 is KiCad's (45.2); the code models are the same version's (fetch_vendor.py)."""
import ctypes as C
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
VENDOR = HERE / 'vendor'
CM = VENDOR / 'ngspice-root/usr/lib/x86_64-linux-gnu/ngspice'


class _Vec(C.Structure):
    _fields_ = [('n', C.c_char_p), ('t', C.c_int), ('f', C.c_short), ('r', C.POINTER(C.c_double)),
                ('c', C.c_void_p), ('l', C.c_int)]


_L = C.CDLL('libngspice.so.0')
_L.ngGet_Vec_Info.restype = C.POINTER(_Vec)
_out = []
_F = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
_X = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
_pr = _F(lambda s, i, u: (_out.append(s.decode(errors='replace')), 0)[1])
_st = _F(lambda s, i, u: 0)
_ex = _X(lambda *a: 0)
_L.ngSpice_Init(_pr, _st, _ex, None, None, None, None)
for _cm in ('analog', 'digital', 'spice2poly', 'xtradev', 'xtraevt', 'table'):
    _L.ngSpice_Command(f'codemodel {CM}/{_cm}.cm'.encode())
_L.ngSpice_Command(b'set ngbehavior=psa')


def cmd(c):
    _L.ngSpice_Command(c.encode())


# Solver settings tried in turn when a run stops on "timestep too small". They change tolerances and the integration
# method, never the circuit; robust() records which one each result used. rshunt (1 Gohm from every node to ground)
# is what Infineon's MOSFET models need to start in ngspice.
FALLBACKS = ('rshunt=1e9', 'rshunt=1e9 method=gear', 'rshunt=1e9 method=gear reltol=2e-3 abstol=1e-7',
             'rshunt=1e9 reltol=2e-3 abstol=1e-6 chgtol=1e-12', 'rshunt=1e9 method=gear reltol=5e-3 abstol=1e-6',
             'reltol=2e-3 abstol=1e-6 chgtol=1e-12 gmin=1e-9', 'rshunt=1e9 reltol=2e-3 abstol=1e-6 chgtol=1e-12 gmin=1e-9',
             'reltol=2e-3 abstol=1e-6 chgtol=1e-12 gmin=1e-9 trtol=1')
used = []


def robust(net, vectors=None):
    """run() with the FALLBACKS solver settings in turn; the one used is appended to spice.used."""
    err = None
    for o in FALLBACKS:
        n = net.strip()
        k = n.rfind('.end')
        try:
            r = run(n[:k] + f'.options {o}\n' + n[k:], vectors)
            used.append(o)
            return r
        except RuntimeError as e:
            err = e
            _L.ngSpice_Command(b'destroy all'); _L.ngSpice_Command(b'remcirc')
    raise err


def run(net, vectors=None):
    """Run a netlist (a string with .tran/.dc/... and .end). Returns {vector name: numpy array}."""
    _out.clear()
    lines = net.strip().split('\n')
    a = (C.c_char_p * (len(lines) + 1))(*[x.encode() for x in lines], None)
    if _L.ngSpice_Circ(a) != 0:
        raise RuntimeError('\n'.join(_out[-12:]))
    _L.ngSpice_Command(b'run')
    bad = [o for o in _out if 'Timestep too small' in o or 'aborted' in o or o.startswith('stderr Error')
           or 'singular matrix' in o.lower() or 'MIF-ERROR' in o]
    if bad:
        raise RuntimeError('\n'.join(bad[:5]))
    res = {}
    for n in (vectors or []):
        p = _L.ngGet_Vec_Info(n.encode())
        if not p:
            raise KeyError(n)
        v = p.contents
        if v.r:
            res[n] = np.ctypeslib.as_array(v.r, shape=(v.l,)).copy()
        else:  # complex vector (AC analysis): pairs of doubles
            z = np.ctypeslib.as_array(C.cast(v.c, C.POINTER(C.c_double)), shape=(2 * v.l,)).copy()
            res[n] = z[0::2] + 1j * z[1::2]
    _L.ngSpice_Command(b'destroy all')
    _L.ngSpice_Command(b'remcirc')
    return res


def log():
    return list(_out)


def lib(name):
    return str(VENDOR / name)


def ring_frequency(t, v, k, span=0.3e-6):
    """Frequency (Hz) of the ringing that follows the peak at index k: zero crossings of v about its settled value
    (median over the following 0.3-1 us) within `span` after the peak. NaN when fewer than three crossings occur,
    i.e. the ring is damped within a cycle."""
    t = np.asarray(t); v = np.asarray(v)
    base = np.median(v[(t > t[k] + span) & (t < t[k] + 1e-6)])
    w = (t >= t[k]) & (t <= t[k] + span)
    s = np.sign(v[w] - base); tt = t[w]
    c = np.where(np.diff(s) != 0)[0]
    if len(c) < 3:
        return float('nan')
    tc = tt[c]
    return float((len(tc) - 1) / (2 * (tc[-1] - tc[0])))
