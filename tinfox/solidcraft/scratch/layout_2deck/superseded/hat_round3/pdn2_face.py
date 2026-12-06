"""pdn2 component face under the hat: still air, fins-only vents. Component temperatures against their ratings.

Method (no board re-solve; the pdn2 board model is the source for every board temperature):
  1. Board model (electronics/layout/pdn2/bay_thermal.py, run in tools/out/pdn2/ext-work/thermal) gives, per load case at
     35 C inlet, each part's land temperature with the component face cooled at h = 10 W/m2K to bay air and the plate at
     1.9 K/W to the inlet. Its max-Miller-charge corner cases are used.
  2. Under the hat the face looks down through the deck window into the top band. The 22 mm layer between the PCB face and
     the deck plane is heated from above, so it is stably stratified: conduction only, h_cond = k / gap. Radiation to the
     surfaces seen through the window (logic board, printed walls) adds h_rad = eps_eff sigma (T1^2+T2^2)(T1+T2).
  3. Face heat the board model sent out by the face but the hat face cannot carry, (1 - h'/10) Q_face, goes to the plate:
     plate rises R_hat * dQ, and each land's rise above the plate grows by the same fraction of board heat that moves to
     the plate path (Q_board/Q_plate - 1, scaled by (1 - h'/10)). The adiabatic face (h' = 0) is the bound.
  4. The plate resistance to the inlet comes from cooling2 (fin flow), not the board model's 1.9 K/W.
Limits (electronics/pdn2/DECISIONS.md P38, P41; bay_thermal.py): FET junction 125, board surface 130, winding 115,
polymer capacitors 105, 2512 resistors loss <= 3 W x min(1, (170 - T) / 100).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EL = HERE.parents[3] / 'electronics'
TH = EL / 'tools/out/pdn2/ext-work/thermal/thermal.json'
SIG = 5.67e-8
K_AIR = 0.0287          # W/m K at 60 C
GAP = 0.022             # PCB face 74.425 to deck top 52.425 (layout.py)
H_MODEL = 10.0          # board model face coefficient
STEADY = ('Orange Pi', 'Jetson', 'Normal-line current trip', 'Rated with 12V EXT off', 'Brake-shed edge',
          'Braking with 12V EXT off', 'Rated before 12V EXT shed', 'Rated at minimum pack')


def h_face(eps_below, t_face=75.0, t_below=40.0):
    """Still-air face coefficient: conduction across the stratified layer plus radiation to what the window shows."""
    e = 1 / (1 / 0.9 + 1 / eps_below - 1)
    a, b = t_face + 273.15, t_below + 273.15
    return K_AIR / GAP + e * SIG * (a * a + b * b) * (a + b)


def h_still(t_face=75.0, t_partner=47.0, t_air=40.0):
    """Face coefficient referred to bay air when the window shows the logic board's top face (solder mask, eps 0.9)
    at about top-band air + 10 K (layout.json: the logic PCB lies under 75 % of the pdn2 footprint). Net radiation
    falls with the partner's own rise, so the radiative part is scaled by (t_face - t_partner) / (t_face - t_air)."""
    e = 1 / (1 / 0.9 + 1 / 0.9 - 1)
    a, b = t_face + 273.15, t_partner + 273.15
    return K_AIR / GAP + e * SIG * (a * a + b * b) * (a + b) * (t_face - t_partner) / (t_face - t_air)


_CORNER = {}


def ceiling(R, h):
    """Inlet air at which the first rated pdn2 part reaches its limit, for plate resistance R and face coefficient h."""
    if not _CORNER:
        _CORNER.update(json.loads(TH.read_text())['max_miller_charge_cases'])
    best = None
    for case in STEADY:
        c = _CORNER[case]; f = shift(c, R, h)
        for name, t, lim in parts(c):
            allowed = 35 + lim - f(t)
            if best is None or allowed < best[2]:
                best = (name, case, allowed)
    return best


def derate(t):
    return 3 * min(1.0, (170 - t) / 100)


def parts(c):
    """(name, temperature, limit) for each rated part in one board-model case."""
    out = [('board surface', c['board_hot_c'], 130.0), ('inductor winding', c['inductor_winding_c'], 115.0),
           ('C_BUCK_IN polymer', c['reservoir_land_c'], 105.0), ('C_RAW bank', c['raw_bank_land_c'], 105.0)]
    out += [(f'{k} junction', v, 125.0) for k, v in c['fet_junction_c'].items()]
    # resistor limit as the land temperature where the derating line meets the actual loss
    out.append(('R_BUCK_CS land', c['buck_shunt']['land_c'], 170 - 100 * c['buck_shunt']['loss_w'] / 3))
    for k, d in c.get('damper', {}).items():
        out.append((f'{k} land', d['land_c'], 170 - 100 * d['loss_w'] / 3))
    return out


def shift(c, R, h_new):
    """Temperature shift of every land from the board-model mount to the hat mount at the same inlet."""
    loss = 1 - h_new / H_MODEL
    q_face = c['board_heat_w'] - c['plate_heat_w']
    d_plate = c['plate_heat_w'] * (R - 1.9) + R * loss * q_face
    grow = loss * (c['board_heat_w'] / c['plate_heat_w'] - 1)
    return lambda t: t + d_plate + grow * (t - c['plate_c'])


def main():
    th = json.loads(TH.read_text())
    corner = th['max_miller_charge_cases']
    faces = {'radiation to solder mask / printed walls (eps 0.9)': h_face(0.9),
             'radiation to the logic board at top-band air + 10 K (design case)': h_still(),
             'radiation to bare 6061 (eps 0.1)': h_face(0.1), 'adiabatic face (bound)': 0.0}
    res = dict(source=str(TH.relative_to(EL.parent)), board_model_sha256=th['board_sha256'],
               h_face_W_m2K={k: round(v, 2) for k, v in faces.items()}, variants={})
    for var in ('fix', 'fix_noopi'):
        cj = json.loads((HERE / f'cooling2_{var}.json').read_text())
        R = cj['thermal']['pdn2']['R_plate']
        vr = res['variants'][var] = dict(R_plate=R, ceiling_cooling2_C=min(cj['ceilings'].values()), faces={})
        for fname, h in faces.items():
            worst = {}
            for case in STEADY:
                c = corner[case]; f = shift(c, R, h)
                for name, t, lim in parts(c):
                    t35 = f(t); allowed = 35 + lim - t35
                    if name not in worst or allowed < worst[name]['inlet_ceiling_C']:
                        worst[name] = dict(case=case, at_35C=round(t35, 1), limit=round(lim, 1),
                                           inlet_ceiling_C=round(allowed, 1))
            order = sorted(worst.items(), key=lambda kv: kv[1]['inlet_ceiling_C'])
            vr['faces'][fname] = dict(binding=order[0][0], inlet_ceiling_C=order[0][1]['inlet_ceiling_C'],
                                      parts=dict(order))
    (HERE / 'pdn2_face.json').write_text(json.dumps(res, indent=1))
    for var, vr in res['variants'].items():
        print(var, 'R_plate', round(vr['R_plate'], 3), 'cooling2 ceiling', vr['ceiling_cooling2_C'])
        for fname, d in vr['faces'].items():
            print(f'  {fname:52s} h {res["h_face_W_m2K"][fname]:5.2f}  binding {d["binding"]} ceiling {d["inlet_ceiling_C"]}')
            for n, p in list(d['parts'].items())[:5]:
                print(f'      {n:22s} {p["at_35C"]:6.1f} C at 35 / limit {p["limit"]:6.1f}  ceiling {p["inlet_ceiling_C"]:5.1f}  ({p["case"]})')


if __name__ == '__main__':
    main()
