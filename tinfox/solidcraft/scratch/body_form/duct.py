"""First-order duct sizing for one 60 x 25 mm high-speed fan (18 L/s free air, 135 Pa shut-off, linear curve) in
the Chassis D bay. Each element: free area A (mm^2) from the bay geometry, loss coefficient K on its own velocity.
Operating point where the fan curve meets sum K 1/2 rho v^2. Inlet 35 C (owner), rho 1.13, cp 1007."""
import math, json
rho, cp, P = 1.13, 1007., 16.6 + 20.8 + 19.0
def run(name, elems):
    def dp(Q): return sum(K * .5 * rho * (Q / (A * 1e-6)) ** 2 for _, A, K in elems)
    lo, hi = 0., 18e-3
    for _ in range(60):
        Q = (lo + hi) / 2; lo, hi = (Q, hi) if 18e-3 * (1 - dp(Q) / 135.) > Q else (lo, Q)
    v = {n: round(Q / (A * 1e-6), 2) for n, A, K in elems}
    r = dict(Q_Ls=round(Q * 1e3, 2), dp_Pa=round(dp(Q), 1), bay_air_C=round(35 + P / (rho * cp * Q), 1), v_ms=v)
    print(name, r); return r
# areas: grille 9 slots 4.4 x 40 per flank side; pdn2 band X -28..33 x Z 47..91 less the board and parts (30 %);
# side plenums Y 73..97.6 (rack edge to hood wall) over X -53..57; logic layer X -53..57 x (Z 2.6..23.5 + 25.1..40)
# less 10 % parts; logic fins 9 gaps 3 x 12.5; pdn fins 14 gaps 3 x 21 (needs the hat opened under the core)
series = [('intake grille', 1515, 2.0), ('pdn2 plate pass', 1880, 1.0), ('turn -Y plenum', 2706, 1.5),
          ('logic layer pass', 3546, 1.5), ('turn +Y plenum', 2706, 1.5), ('pdn fin pass', 882 + 400, 3.0),
          ('exhaust grille', 1515, 2.0)]
out = dict(series=run('series 3-pass', series))
# parallel: one transverse pass; a printed splitter shares the fan between the logic layer (both faces + fins)
# and the pdn2 band; pdn fins fed through the hat opening as a third branch. Two flank grilles.
par_elems = [('intake grille x2', 3030, 2.0), ('bay pass (logic 3546 + pdn2 1880 + pdn fins 1282)', 6708, 1.5),
             ('exhaust grille x2', 3030, 2.0)]
r = run('parallel 1-pass', par_elems); Q = r['Q_Ls']
r['branch_v_ms'] = {k: round(Q * a / 6708 / (a * 1e-3), 2) for k, a in (('logic', 3546), ('pdn2', 1880), ('pdn fins', 1282))}
r['branch_Q_Ls'] = {k: round(Q * a / 6708, 2) for k, a in (('logic', 3546), ('pdn2', 1880), ('pdn fins', 1282))}
out['parallel'] = r; print(r['branch_v_ms'], r['branch_Q_Ls'])
json.dump(out, open('duct.json', 'w'), indent=1)
# what closes: openings of 6000 mm^2 each side (flank grille 3030 + chest reveal), a splitter that sends the logic
# layer its 10.6 L/s (3 m/s over 3546 mm^2) and the rest to pdn2 and the pdn fins
big = [('intake 6000', 6000, 2.0), ('logic layer (split share)', 3546 / 0.76, 1.5), ('exhaust 6000', 6000, 2.0)]
r = run('parallel, large openings', big); Q = r['Q_Ls']
r['branch'] = {k: dict(Q_Ls=round(Q * f, 2), v_ms=round(Q * f / (a * 1e-3), 2)) for k, f, a in
               (('logic layer', .76, 3546), ('pdn2 plate', .15, 1880), ('pdn fins', .09, 882))}
out['parallel_large'] = r; print(r['branch']); json.dump(out, open('duct.json', 'w'), indent=1)
