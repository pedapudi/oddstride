"""Rated pdn2 parts under the hat: re-solved board model against pdn2_face.py's hand-corrected estimate.

Source: thermal.json in this folder (bay_thermal.py with --face-h and --plate-k-w), max-Miller-charge corner cases,
worst steady case per part. Limits and the steady case list are pdn2_face.py's (parts(), STEADY). Every heat term in
the board model is fixed (winding loss at 125 C, copper at 100 C resistivity), so each temperature moves 1:1 with
inlet air: T(47.8) = T(35) + 12.8 and the inlet ceiling is 35 + limit - T(35).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[5] / 'tinfox/solidcraft/scratch/layout_2deck'
sys.path.insert(0, str(STUDY))
import pdn2_face as PF  # noqa: E402  (constants and parts() only; no side effects)

HOT = 47.8
NAMES = {'R_BUCK_DAMP_1 land': 'R_BUCK_DAMP_1', 'C_BUCK_IN polymer': 'C_BUCK_IN', 'inductor winding': 'Inductor winding',
         'Q_BUCK_HS junction': 'Q_BUCK_HS junction', 'C_RAW bank': 'C_RAW bank'}
FACE = 'radiation to the logic board at top-band air + 10 K (design case)'


def worst(corner):
    out = {}
    for case in PF.STEADY:
        for name, t, lim in PF.parts(corner[case]):
            ceiling = 35 + lim - t
            if name not in out or ceiling < out[name]['inlet_ceiling_C']:
                out[name] = dict(case=case, at_35C=t, at_47_8C=t + HOT - 35, limit=lim, inlet_ceiling_C=ceiling)
    return out


def main():
    th = json.loads((HERE / 'thermal.json').read_text())
    face = json.loads((STUDY / 'pdn2_face.json').read_text())
    est = face['variants']['fix_noopi']['faces'][FACE]['parts']
    parts = worst(th['max_miller_charge_cases'])
    rows = {}
    for name, p in sorted(parts.items(), key=lambda kv: kv[1]['inlet_ceiling_C']):
        e = est.get(name)
        rows[name] = dict({k: round(v, 2) if isinstance(v, float) else v for k, v in p.items()},
                          within_at_47_8=p['at_47_8C'] <= p['limit'],
                          pdn2_face_at_35C=e and e['at_35C'], pdn2_face_ceiling_C=e and e['inlet_ceiling_C'],
                          delta_vs_pdn2_face_K=e and round(p['at_35C'] - e['at_35C'], 2))
    binding = min(parts.items(), key=lambda kv: kv[1]['inlet_ceiling_C'])
    res = dict(board_sha256=th['board_sha256'], face_h_w_m2k=th['face_h_w_m2k'],
               plate_to_inlet_k_w=th['plate_to_ambient_k_w'], plate_face_to_mean_air_k_w=th['plate_face_to_mean_air_k_w'],
               air_rise_k_w=th['air_rise_k_w'], estimate_source='tinfox/solidcraft/scratch/layout_2deck/pdn2_face.json '
               '(fix_noopi, design face), board ' + face['board_model_sha256'][:4],
               binding=binding[0], binding_case=binding[1]['case'], inlet_ceiling_C=round(binding[1]['inlet_ceiling_C'], 2),
               all_within_at_47_8=all(r['within_at_47_8'] for r in rows.values()), parts=rows)
    (HERE / 'summary.json').write_text(json.dumps(res, indent=1) + '\n')
    print(f"board {res['board_sha256'][:12]}  face h {res['face_h_w_m2k']:.3f} W/m2K  plate {res['plate_to_inlet_k_w']} K/W")
    print(f"{'part':24s} {'case':28s} {'35C':>7s} {'47.8C':>7s} {'limit':>7s} {'ceil':>6s} | {'face35':>7s} {'d':>6s}")
    for name, r in rows.items():
        mark = '*' if name in NAMES else ' '
        print(f"{mark}{name:23s} {r['case']:28s} {r['at_35C']:7.1f} {r['at_47_8C']:7.1f} {r['limit']:7.1f} "
              f"{r['inlet_ceiling_C']:6.1f} | {r['pdn2_face_at_35C'] or 0:7.1f} {r['delta_vs_pdn2_face_K'] or 0:+6.1f}")
    print('binding', res['binding'], res['binding_case'], 'ceiling', res['inlet_ceiling_C'])


if __name__ == '__main__':
    main()
