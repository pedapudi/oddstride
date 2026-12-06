"""Belly-flat stand-up: knee and hip-pitch joint torque from the foot reaction (leg frame, body level).
Hip 80, knee -150 / -154 / -156 (stop); roll 0 (leg plane vertical, the longest lever) and +60 (belly-rest roll).
Mass 14.5 kg + the RS06 delta (motors 8 x 216 g + custom parts 4 x 61.0 g, scratch/rs06_fit/mass.py).
Foot load: symmetric W/4, and the outside audit's 55 % front bias, 0.55 W/2. Knee motor = knee joint (ratio 1.000,
linkage.py); rod force F = tau / (r_pin sin mu), mu from linkage.py (36 deg at -156)."""
import numpy as np
THIGH, SHIN, FOOT_R, RPIN = 0.170, 0.148, 0.022, 0.028
m = 14.5 + (8*0.216 + 4*0.0610); W = m*9.81
def R(a):  # right-handed about +Y on (x, y, z)
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rx(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
print('mass %.2f kg, W %.1f N; per foot: symmetric %.1f N, front-biased %.1f N' % (m, W, W/4, 0.55*W/2))
for roll in (0, 60):
    for kd in (-150, -154, -156):
        h, k, r = np.radians(80), np.radians(kd), np.radians(roll)
        K = Rx(r) @ (R(h) @ np.array([0, 0, -THIGH]))
        Fc = Rx(r) @ (R(h) @ (np.array([0, 0, -THIGH]) + R(k) @ np.array([0, 0, -SHIN])))
        Pc = Fc - np.array([0, 0, FOOT_R])            # lowest point of the foot sphere
        ay = Rx(r) @ np.array([0, 1, 0])               # knee and hip axes
        mu = np.radians(90 - abs(-102 - kd))           # transmission angle (linkage.py: 90 at -102, 36 at -48 / -156)
        for lab, F in (('sym', W/4), ('bias', 0.55*W/2)):
            f = np.array([0, 0, F])
            tk = abs(np.cross(Pc - K, f) @ ay); th = abs(np.cross(Pc, f) @ ay)
            print('roll %3d knee %5d %-4s  knee %.2f N m (x1.25 breakaway %.2f)  hip pitch %.2f N m  rod %.0f N (x1.25 %.0f)' %
                  (roll, kd, lab, tk, 1.25*tk, th, tk/(RPIN*np.sin(mu)), 1.25*tk/(RPIN*np.sin(mu))))
print('rod force at the RS06 peak 36 N m at -156: %.0f N; at RS02 peak 17: %.0f N' % (36/(RPIN*np.sin(np.radians(36))), 17/(RPIN*np.sin(np.radians(36)))))
