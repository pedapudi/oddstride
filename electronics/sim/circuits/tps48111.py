#!/usr/bin/env python3
"""Behavioural TPS48111-Q1 (the main switch controller, U_HOTSWAP), built from its datasheet because TI's model is
encrypted. Only what the circuit simulations need is modelled:

  - gate stage: PU sources from BST (3.75 A peak, I(PU)); PD sinks to SRC through R(PD) 0.69 typ / 1.34 max ohm with a
    4 A peak, I(PD). On the board PU and PD are tied together (HS_GATE_COMMON) and drive the three 22 ohm gate
    resistors. BST is held 12 V above SRC (charge pump, V(BST-SRC) 11.6-13 V turn-off level).
  - trip thresholds, from the datasheet's own equations: short circuit V(SNS_SCP) = I(ISCP) x (R_ISCP + 464 ohm)
    (eq. 11); overcurrent V(SNS_WRN) = 11.9 x R_SET / R_IWRN (eq. 6, offset neglected).
  - delays: the time from a trip (or INP low) to the PD command is a fixed delay, set so the datasheet's own test
    (47 nF from 12 V to 1 V) gives tSC 1.16 typ / 1.6 max us; tPD(INP_L) is 1 us max.
  - overcurrent timer: TMR charges at I(TMR_SRC_CB) 73/82/91 uA to V(TMR_OC) 1.112/1.2/1.3 V, after the 25-30 us
    detection time (tOC with CTMR = 0).

Validation (`python tps48111.py`): the equations and the timer are checked against datasheet numbers that were not
used to build them (V(SNS_SCP) at R_ISCP 2.1 k and 750 ohm, V(SNS_WRN) at R_IWRN 39.7 k and 120 k, tOC 370 us with
CTMR 22 nF), and the gate stage's 47 nF discharge is simulated. Writes results/tps48111-validation.json.
Sources: TI SLUSEE5E (refs.py 'TPS4811'), section 6.5 Electrical Characteristics, 6.6 Switching Characteristics,
8.3.3 equations 6 and 11.
"""
import json
from pathlib import Path
import numpy as np
import spice

HERE = Path(__file__).resolve().parent
R_PD = {'typ': 0.69, 'max': 1.34}        # ohm, SLUSEE5E 6.5 GATE DRIVER OUTPUTS
I_PD, I_PU = 4.0, 3.75                    # A peak
I_ISCP = (13.7e-6, 15.6e-6, 17.6e-6)      # A
V_BST = 12.0                              # V, test condition of 6.5 and 6.6


def v_scp(r_iscp, i=I_ISCP[1]):
    return i * (r_iscp + 464.0)


def v_wrn(r_iwrn, r_set=100.0):
    return 11.9 * r_set / r_iwrn


def gate_stage(name='TPS48111_GATE', rpd=R_PD['max'], ipd=I_PD, ipu=I_PU):
    """Subcircuit pins: cmd (1 V = on, 0 = off), pupd (PU and PD tied), src. PU is modelled as a 12 V source
    behind V_BST / I(PU) = 3.2 ohm (an estimate; the sheet gives only the peak), PD as R(PD) with a smooth 4 A limit."""
    rpu = V_BST / ipu
    return f""".subckt {name} cmd pupd src
BPU src pupd I={{V(cmd) * max(min(({V_BST} - V(pupd, src)) / {rpu}, {ipu}), 0)}}
BPD pupd src I={{(1 - V(cmd)) * max(min(V(pupd, src) / {rpd}, {ipd}), -{ipd})}}
.ends {name}"""


def discharge_47n(rpd):
    """Datasheet test load: 47 nF from PU/PD to SRC, charged to 12 V; time for PD to pull it to 1 V."""
    r = spice.robust(f"""tsc
{gate_stage(rpd=rpd)}
VC cmd 0 PWL(0 1 1u 1 1.001u 0)
X1 cmd g 0 TPS48111_GATE
CL g 0 47n
.tran 1n 3u 0 1n
.end""", ['time', 'v(g)'])
    t, v = r['time'], r['v(g)']
    return float(t[np.argmax((t > 1e-6) & (v < 1.0))] - 1.0005e-6)


def tmr(c_tmr, i_src, v_oc, t_det):
    r = spice.robust(f"""tmr
I1 0 tmr {i_src}
C1 tmr 0 {c_tmr} IC=0
.tran 1u 600u 0 1u UIC
.end""", ['time', 'v(tmr)'])
    t, v = r['time'], r['v(tmr)']
    return float(t[np.argmax(v >= v_oc)] + t_det)


def main():
    res = {}
    res['V_SNS_SCP_mV'] = {
        'R_ISCP 2.1k': dict(model=v_scp(2100) * 1e3, sheet='35 / 40 / 45 (6.5)'),
        'R_ISCP 750': dict(model=v_scp(750) * 1e3, sheet='19 typ (6.5)')}
    res['V_SNS_WRN_mV'] = {
        'R_IWRN 39.7k': dict(model=v_wrn(39.7e3) * 1e3, sheet='29.2 / 30.6 / 31.5 (6.5)'),
        'R_IWRN 120k': dict(model=v_wrn(120e3) * 1e3, sheet='8 / 10 / 12 (6.5)')}
    td = {k: discharge_47n(v) for k, v in R_PD.items()}
    res['PD_47nF_12V_to_1V_ns'] = {k: v * 1e9 for k, v in td.items()}
    res['internal_delay_us'] = dict(typ=1.16 - td['typ'] * 1e6, max=1.6 - td['max'] * 1e6,
                                    note='tSC (6.6) minus the simulated 47 nF discharge')
    res['tOC_22nF_us'] = dict(model_typ=tmr(22e-9, 82e-6, 1.2, 25e-6) * 1e6,
                              model_range=[tmr(22e-9, 91e-6, 1.112, 25e-6) * 1e6, tmr(22e-9, 73e-6, 1.3, 30e-6) * 1e6],
                              sheet='370 typ (6.6)')
    rs = 0.2e-3; risc = 2.2e3
    res['board'] = dict(trip_A=[v_scp(risc, i) / rs for i in I_ISCP],
                        trip_A_with_1pct_resistors=[I_ISCP[0] * (risc * .99 + 464) / (rs * 1.01 * 1.012),
                                                    I_ISCP[2] * (risc * 1.01 + 464) / (rs * .99 * .988)],
                        warn_A=v_wrn(47e3) / rs,
                        note='R_SHUNT 0.2 mohm, R_HS_ISCP 2.2 k, R_HS_IWRN 47 k, R_HS_SET 100 ohm (electronics/pdn/netlist.csv)')
    (HERE / 'results' / 'tps48111-validation.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1, default=lambda x: round(x, 3)))


if __name__ == '__main__':
    main()
