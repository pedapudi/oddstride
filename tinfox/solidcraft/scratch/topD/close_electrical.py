"""40 A screening calculation for the routed lead lengths and the 400 mm case."""
import json
import math

import numpy as np
from scipy.linalg import eig

from study import HERE

COPPER_OHM_PER_M = .01317
COPPER_TEMPERATURE_COEFFICIENT = .00393
COPPER_DIAMETER_MM = 1.291
CAPACITANCE = 220.e-6
ESR = .030
STEP = 40.


def inductance_per_m(spacing):
    return 1.e-6 * (.40 * math.acosh(spacing / COPPER_DIAMETER_MM) + .10)


def transient(inductance, resistance, capacitance, upstream=0.):
    # Incremental series-loop model. The 40 A current perturbation is
    # coupled back to the breakout rail after a load release.
    loop = inductance + upstream
    a = np.array([[-(resistance+ESR)/loop, -1./loop],
                  [1./capacitance, 0.]])
    eigvals, basis = eig(a)
    coeff = np.linalg.solve(basis,[STEP,0.])
    t = np.linspace(0., 80.e-6, 3201)
    x = np.real(basis @ (coeff[:,None]*np.exp(eigvals[:,None]*t)))
    voltage = x[1]+ESR*x[0]
    i = int(voltage.argmax())
    return {"peak_v":float(voltage[i]),"time_us":float(t[i]*1.e6),
            "undamped_v":STEP*math.sqrt(loop/capacitance)}


def evaluate(lengths, split):
    loop_l = sum(lengths)*.001
    shared = loop_l/2
    resistance = COPPER_OHM_PER_M*loop_l
    lead_inductance=shared*inductance_per_m(2.34)
    lead_inductance += sum(length*.001*(inductance_per_m(spacing)-inductance_per_m(2.34))
                           for length,spacing in split)
    return {"wire_lengths_mm":lengths,
            "loop_inductance_uH":lead_inductance*1.e6,
            "wire_drop_V_20C":STEP*resistance,
            "wire_drop_V_80C":STEP*resistance*(1+60*COPPER_TEMPERATURE_COEFFICIENT),
            "LC_release_screen_220uF":transient(lead_inductance,resistance,CAPACITANCE),
            "LC_release_screen_176uF_0p25uH_upstream":
                transient(lead_inductance,resistance,.8*CAPACITANCE,.25e-6)}


def main():
    native=json.loads((HERE/"CloseLeadLengths.json").read_text())
    result={}
    for n,pair in native.items():
        if not n.endswith("Knee"):
            continue
        lengths=[pair[e]["nominal_mm"] for e in ("Positive","Return")]
        split=pair["Positive"]["separation_sections"]
        result[n]=evaluate(lengths,split)
        result[n+" 400mm reference"]=evaluate([400.,400.],split)
    (HERE/"CloseElectrical.json").write_text(json.dumps(result,indent=1)+"\n")
    for n,r in result.items():
        print(n, round(r["loop_inductance_uH"],3), round(r["wire_drop_V_20C"],3),
              round(r["wire_drop_V_80C"],3),
              round(r["LC_release_screen_220uF"]["peak_v"],3),
              round(r["LC_release_screen_176uF_0p25uH_upstream"]["peak_v"],3))


if __name__ == "__main__":
    main()
