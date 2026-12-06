"""Round 3b pan loads: the tab lands bear up on the end plates' flat bottom (X 127.2..145.45, Z -46) at the X 139 taps.
Cases: power-off rest (1 g) and a 3 g drop onto the pan, robot 16.7 kg. The floor foot carries no pan load any more.
Pan beam bound: ground reaction uniform over the bottom flat (|X| <= lower-bend tangent 109.5), the body's weight
entering only at the two lands (contact centroid X 139); the band flanges that also rest on the pan are ignored."""
import json, math, trimesh
G, M_R, t = 9.81, 16.7, 3.175
pan = trimesh.load('out/BellyPan.stl'); m_pan = pan.volume * 2.68e-3
X_LAND, X_FLAT, X_BEND, W_PAN, W_TAB = 139.0, 109.5, 111.0, 78.3, 44.0
R = {}
for case, g in (('rest', 1.0), ('drop_3g', 3.0)):
    W = g * M_R * G; F_end = W / 2
    M_mid = F_end * X_LAND - F_end * X_FLAT / 2
    R[case] = dict(end_reaction_N=round(F_end), pan_midspan_MPa=round(M_mid / (W_PAN * t ** 2 / 6), 1),
                   tab_at_lower_bend_MPa=round(F_end * (X_LAND - X_BEND) / (W_TAB * t ** 2 / 6), 1), pan_yield_5052H32_MPa=193,
                   land_bearing_on_plate_MPa=round(F_end / (18.25 * W_TAB), 2), screw_tension_per_screw_N=round(g * m_pan / 1000 * G / 4, 1))
R['notes'] = dict(pan_mass_g=round(m_pan, 1), thread_strip_M4_in_6061_6p8mm_N=round(0.5 * math.pi * 3.24 * 6.8 * 0.6 * 276),
                  screw='M4 x 10 ISO 4762 from below: 3.175 tab + 6.8 thread in the plate tap (9 deep)',
                  hole_edges='hole 4.5 at X 139: 4.2 to the tab end (145.45), 5.75 to the tab side (|Y| 22); land flat 18.25; hole edge 9.5 (2t + R) from the upper bend',
                  floor_foot='carries no pan load in v8; its X 125.3 taps are unused by v8')
json.dump(R, open('foot_r3.json', 'w'), indent=1); print(json.dumps(R, indent=1))
