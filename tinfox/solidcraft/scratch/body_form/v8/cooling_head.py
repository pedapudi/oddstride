"""Head cooling (cooling/REPORT.md method): flow from the heat and the hottest part's rating at 35 C outside air; vents
sized last, each held to 7.5 % of the fan pressure: A = Q sqrt(K rho/2 / (0.075 p)).
Heat into the head air: Orange Pi 7 W (COMPUTE.md) + the share of the L2's 10 W that leaves through its base (the base is
24 of its 65 mm height and sits in the bore; its head rotates in open air): 10 x 24/65 = 3.7 W.
Rating: the L2 base air (head exhaust) <= 50 C (L2 operating ambient, maker figure, to confirm); the Pi draws fresh 35 C
air through the inlet directly over its fan, so its own rating is untouched by the head air.
Fan: the maker's kit fan, 30 x 30 class, linear curve 1.4 L/s free / 20 Pa shut-off (assumed; measure the kit)."""
import json, math, sys
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/cooling')
import cooling as C
Q_HEAT = 7.0 + 10.0 * 24 / 65
T_AMB, T_LIM = 35.0, 50.0
Qmax, Pmax = 1.4e-3, 20.0
Q = Q_HEAT / (C.RHO * C.CP * (T_LIM - T_AMB))
p = Pmax * (1 - Q / Qmax)
A = lambda K: Q * math.sqrt(K * 0.5 * C.RHO / (C.VENT_FRAC * p)) * 1e6
K_IN = C.screen_K(C.MESH_BETA) + C.perf_K(C.FRAME_PHI)      # dust mesh + rib frame (the Pi fan's intake)
K_OUT = C.screen_K(C.EXH_BETA)                               # insect mesh in the bore annulus, no ribs
R = dict(heat_W=round(Q_HEAT, 2), flow_L_s=round(Q * 1e3, 3), fan_p_Pa=round(p, 2), air_rise_K=T_LIM - T_AMB,
         inlet_gross_mm2=round(A(K_IN)), outlet_gross_mm2=round(A(K_OUT)), annulus_gross_mm2=round(math.pi * (40.5 ** 2 - 37.5 ** 2)),
         inlet_panel=dict(x0=284.5, x1=315.5, y0=-14.0, y1=14.0), K_in=round(K_IN, 2), K_out=round(K_OUT, 2),
         fan_flow_margin=round(Qmax / Q, 2))
R['inlet_panel_gross_mm2'] = round((31 * 28) - (4 - math.pi) * 16)
json.dump(R, open('cooling_head.json', 'w'), indent=1); print(R)
