import math, numpy as np, sys
HX, RY, R = 221.9, 68.0, 44.0
Y0, Y1 = 19.6, 74.0
def gap(theta_deg, x0=175.5, x1=184.0, zb=31.0, zt=42.8, yh=40.8):
    # min signed distance from block to cup surface (positive = clear); block in body frame, cup rotated by theta about X through (RY,0)
    t = math.radians(theta_deg)
    xs = np.linspace(x0, x1, 60); ys = np.linspace(-yh, yh, 120); zs = np.linspace(zb, zt, 40)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    # only surface points needed but volume fine
    # transform block point into cup frame: rotate by -theta about roll axis
    y = Y - RY; z = Z
    c, s = math.cos(-t), math.sin(-t)
    yc = y*c - z*s; zc = y*s + z*c
    Yc = yc + RY
    rr = np.sqrt((X-HX)**2 + zc**2)
    # distance to solid finite cylinder
    dr = rr - R
    dy = np.maximum(Y0 - Yc, Yc - Y1)
    d = np.where((dr>0)&(dy>0), np.sqrt(np.maximum(dr,0)**2+np.maximum(dy,0)**2), np.maximum(dr, dy))
    return d.min()
args = dict(zip(['x0','x1','zb','zt','yh'], map(float, sys.argv[1:]))) if len(sys.argv)>1 else {}
for th in [0, -3, -5, -8, -9, -10, -10.5, -11, -11.5, -12, -13, -15]:
    print(th, round(gap(th, **args),2))
