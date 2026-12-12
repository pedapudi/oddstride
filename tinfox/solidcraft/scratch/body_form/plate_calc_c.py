"""v4 sensor plate (5052-H32, 4.83 mm = 0.190 in, riser 32 mm wide, gen_body_c.py) and roll-stop pad calculations, from first principles.
Beam model: foot clamped at the screws; riser (h 57) and deck (cantilever from the riser at X 118.8) in bending about Y."""
import math
E, SY, RHO, g = 70e3, 193., 2.68e-6, 9.81           # MPa, MPa, kg/mm^3, m/s^2 ; 5052-H32 typical
b, t = 32., 4.83                                     # riser +-16 (the deck is +-36: the riser governs)
I = b * t**3 / 12; Zs = I / (t / 2); Mp = SY * b * t**2 / 4; EI = E * I
My = SY * Zs                                         # N*mm
x0, h = 114. + 4.83, 104.3 - 49.3                     # riser front face X (deck root), riser height
xc, xf, xl = 240., 228., 170.                        # D435i CG (lens 252, depth 25, tilt 18.7), flange, lidar
L = xf - x0
# 3 g walking: deck self weight, flange, camera 0.15 kg, half the nose skin 0.10 kg at X 260 (assumed)
G = 3 * g * 1e-3                                     # N per gram -> N/g
w = b * t * RHO * 1e3 * G                            # N/mm
pts = [(xc, 72 * G), (xf, 72 * t * 30 * RHO * 1e3 * G), (230., 100 * G)]   # D435i 72 g
def M(x):  # moment at section x from everything ahead of it
    return w * (max(xf, xc) - x)**2 / 2 + sum(P * (xp - x) for xp, P in pts if xp > x)
N = 2000
xf = max(xf, xc)
dx = (xf - x0) / N
theta_root = M(x0) * h / EI                          # riser rotation (end moment over its height)
rot = lambda a, c: sum(M(a + (i + .5) * (c - a) / N) for i in range(N)) * (c - a) / N / EI
rel = rot(xl, xc)                                    # lidar seat to camera: relative rotation
abs_c = theta_root + rot(x0, xc)
defl = theta_root * (xc - x0) + sum(M(x0 + (i + .5) * dx) * (xc - (x0 + (i + .5) * dx)) for i in range(N) if x0 + (i + .5) * dx < xc) * dx / EI
print(f'I {I:.0f} mm4  My {My/1e3:.1f} N.m  Mp {Mp/1e3:.1f} N.m')
print(f'3 g: root M {M(x0)/1e3:.2f} N.m stress {M(x0)/Zs:.1f} MPa; camera deflection {defl:.3f} mm; '
      f'camera rotation vs body {math.degrees(abs_c):.3f} deg; vs lidar seat {math.degrees(rel):.4f} deg')
# face-plant: robot pivots about the planted rear feet, nose drops from standing height onto rigid ground
m, hn = 16.7, 0.346                                  # kg, m (standing lens height: v3 0.336 at lens Z 66, v4 lens Z 76)
Eimp = m * g * hn / 2                                # CG mid-length falls half the nose height
lev = xf - x0 + 0.                                   # vertical ground force at the face lower edge -> riser moment
Fy = My / lev                                        # N, first yield at the riser/deck root
dy = Fy * lev**3 / (3 * EI) + (My * h / EI) * lev    # mm at the face
Uel = 0.5 * Fy * dy / 1e3                            # J
skin = 2.9                                           # mm of printed skin ahead of the flange
Fskin = Eimp / (skin / 1e3)
print(f'face-plant: E {Eimp:.1f} J; plate first-yield face load {Fy:.0f} N at {dy:.1f} mm, stores {Uel:.1f} J')
print(f'  skin crush {skin} mm only -> {Fskin/1e3:.1f} kN mean, root stress {Fskin*lev/Zs:.0f} MPa vs yield {SY:.0f}')
print(f'  elastic needs a crush element of {(Eimp-Uel)/(Fy/1e3):.0f} mm at <= {Fy:.0f} N; '
      f'else plastic hinge at the riser: {math.degrees((Eimp-Uel)*1e3/Mp):.0f} deg permanent bend')
# frontal hit (walking into a wall): load along the deck, riser lever 57 mm
print(f'frontal: first-yield face load {My/h:.0f} N (riser lever {h:.0f} mm)')
# roll-stop pad: 90A polyurethane, Gent E = 0.0981(56+7.62336 S)/(0.137505(254-2.54 S))
S = 90; Epu = 0.0981 * (56 + 7.62336 * S) / (0.137505 * (254 - 2.54 * S))
A, tp, eps, r = 10 * 11.4, 4.76, 0.30, 46.3          # pad on the full stop-block face, 3/16 in sheet
Upad = 0.5 * Epu * eps**2 * A * tp / 1e3; Fpad = Epu * eps * A
Eup = 1.6 * g * 0.1 * (math.cos(math.radians(45)) - math.cos(math.radians(60)))
Eside = 1.6 * g * 0.1 * (1 - math.cos(math.radians(105)))
print(f'pad 90A E {Epu:.1f} MPa, {A:.0f} mm2 x {tp} mm: {Upad:.2f} J at 30 %, {Fpad:.0f} N = {Fpad*r/1e3:.0f} N.m, '
      f'extra travel {math.degrees(eps*tp/r):.1f} deg; power-off upright {Eup:.2f} J, robot on its side <= {Eside:.2f} J')
for Ileg in (0.012, 0.045):
    wpad = math.sqrt(2 * Upad / Ileg); a = 0.7 * 17 / Ileg
    print(f'  I {Ileg}: pad takes {wpad:.1f} rad/s; brake 0.7 peak = {a:.0f} rad/s2; envelope w <= sqrt({wpad**2:.0f} + {2*a:.0f}*dtheta)'
          f' -> 10 deg {math.sqrt(wpad**2+2*a*math.radians(10)):.1f}, 30 deg {math.sqrt(wpad**2+2*a*math.radians(30)):.1f} rad/s')
