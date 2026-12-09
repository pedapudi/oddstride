#!/usr/bin/env python3
"""Precision-resistor margin audit for pdn2 and logic boards over -40..+85 C.

Reads electronics/pdn2/parts.csv and electronics/logic/parts.csv directly and
evaluates every 0.1% resistor at 0.1% vs 1% (both standard -40..+85 C datasheet
bounds and pdn2/verify.py's rated-power load-life allowance), plus retuned Basic
0603 values and structural alternatives.
"""
import csv
import itertools
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "../../.."))
PDN2 = os.path.join(REPO, "electronics/pdn2")
LOGIC = os.path.join(REPO, "electronics/logic")
sys.path.insert(0, PDN2)

import buck_loop
from buck_analysis import (
    DISCONNECT_SHARE,
    FET,
    FSW,
    HOT_RDS,
    L_TOL,
    L_TYP,
    RATED_A,
    disconnect_drop,
    fault_peak,
    losses,
)
from power_sequence import cutoff_time, undervoltage


def load_parts(board_dir):
    return {r["ref"]: r for r in csv.DictReader(open(os.path.join(board_dir, "parts.csv")))}


def parse_val(parts, ref):
    s = parts[ref]["value"].replace("ohm", "").replace(",", "")
    m = re.match(r"([\d.]+)\s*(p|n|u|m|k|M)?", s)
    return float(m[1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6, None: 1}[m[2]]


PDN2_P = load_parts(PDN2)
LOGIC_P = load_parts(LOGIC)

# Datasheet bounds over -40..+85 C (DeltaT = 65 K from 25 C):
# Resistors:
#   Yageo RT0603BRD07 (0.1%, 25 ppm/K): 0.1% + 65*25e-6 = 0.2625%
#   UNI-ROYAL 0603WAF / 0805W8F (1%, 100 ppm/K): 1.0% + 65*100e-6 = 1.65%
#   pdn2/verify.py adds rated-power 1000 h load-life (0.2% thin-film, 1.0% thick-film) to 100 C (75 K).
T01_65 = 0.001 + 25e-6 * 65
T1_65 = 0.010 + 100e-6 * 65
T01_VER = 0.001 + 25e-6 * 75 + 0.002
T1_VER = 0.010 + 100e-6 * 75 + 0.010

# ICs:
#   LM5146-Q1 (TI SNVSB32B, Jun 2021, Sec 7.5 p.8): VREF 0.792..0.808 V (-40..150 C), IFB +/-0.1 uA (-40..125 C), AVOL 94 dB
#   LM4040AIM3X-2.5 (TI SNOS633N, Aug 2025, Sec 5.8 p.12): +/-19 mV (+/-0.76%) over -40..85 C
#   LM2903BIDR (TI SLCS005AH, Apr 2025, Sec 5.6 p.7): VIO +/-4 mV, IB -50 nA, VCM <= VCC - 2.0 V (-40..125 C)
#   RT6243BGQVF (Richtek DS6243A/B-01, Jun 2019, p.10): VFB 0.594..0.606 V @ 25 C (typ p.20 +/-0.5 mV over -40..125 C, unguaranteed)
#   TPS25810RVCR (TI SLVSCR1C, Jul 2017, Sec 6.5 p.5): RDS(on) max 46 mOhm (TJ <= 85 C), 55 mOhm (TJ <= 125 C) @ 3 A
REF_65 = 19e-3 / 2.5
VIO_B = 4e-3
IB_B = 50e-9
IFB_5146 = 0.1e-6


def pdn2_buck_v(rt, rb, tt, tb):
    """LM5146-Q1 raw output min/nom/max including +/-0.1 uA FB bias."""
    vlo = 0.792 * (1.0 + rt * (1 - tt) / (rb * (1 + tb))) - IFB_5146 * rt * (1 + tt)
    vnom = 0.800 * (1.0 + rt / rb)
    vhi = 0.808 * (1.0 + rt * (1 + tt) / (rb * (1 - tb))) + IFB_5146 * rt * (1 + tt)
    return vlo, vnom, vhi


def pdn2_ov_bounds(rsr, rsg, rot, rob, tsr, tsg, tot, tob, ref_t=REF_65, vio=VIO_B, ib=IB_B):
    """Exact corner sweep of U_OV_CMP channel 1 overvoltage trip and max CMP_THRESHOLD."""
    trips = []
    th_max = 0.0
    for a, b, g, tt, tb, o, ibs in itertools.product(
        (-1, 1), (-1, 1), (-1, 1), (-1, 1), (-1, 1), (-1, 1), (0, 1)
    ):
        vr = 2.5 * (1 + a * ref_t)
        r1 = rsr * (1 + b * tsr)
        r2 = rsg * (1 + g * tsg)
        rt = rot * (1 + tt * tot)
        rb = rob * (1 + tb * tob)
        vth = vr * r2 / (r1 + r2) + ibs * ib * (r1 * r2 / (r1 + r2))
        th_max = max(th_max, vth)
        v_raw = (vth + o * vio - ibs * ib * (rt * rb / (rt + rb))) * (rt + rb) / rb
        trips.append(v_raw)
    vnom = 2.5 * (rsg / (rsr + rsg)) * (1.0 + rot / rob)
    return min(trips), vnom, max(trips), th_max


def pdn2_vcc_clamp(rtop_nom=33e3, rbot_nom=12e3):
    """2x MMBT5551 (C2145 Basic) + 4.7k / 33k / 12k Basic clamp referenced to CUT_REF (2.50 V)."""
    vs = []
    for a, b, c, vbe, vf in itertools.product(
        (-1, 1), (-1, 1), (-1, 1), (0.45, 0.85), (0.10, 0.45)
    ):
        vref = 2.5 * (1 + a * REF_65)
        rtop = rtop_nom * (1 + b * T1_65)
        rbot = rbot_nom * (1 + c * T1_65)
        ve1 = (vref + vbe) * (1.0 + rtop / rbot)
        vcc = ve1 - vf
        vs.append((ve1, vcc))
    return min(x[1] for x in vs), max(x[1] for x in vs)


def logic_rail(rt, rb, tt, tb, reg_rip=0.0):
    vlo = 0.594 * (1.0 + rt * (1 - tt) / (rb * (1 + tb))) - reg_rip
    vnom = 0.600 * (1.0 + rt / rb)
    vhi = 0.606 * (1.0 + rt * (1 + tt) / (rb * (1 - tb))) + reg_rip
    return vlo, vnom, vhi


def main():
    r_pdn2 = lambda ref: parse_val(PDN2_P, ref)
    # Switching ripple peak on BUCK_RAW (pdn2/verify.py lines 275-277)
    fsw_lo = FSW * 0.95 / 1.0175
    pp_max = 12.0 * (1 - 12.0 / 58.8) / (L_TYP * (1 - L_TOL) * 0.9 * fsw_lo)
    raw_rip = pp_max / 2 * (0.045 / 2 + 1 / (8 * fsw_lo * 2 * 220e-6 * 0.8))
    rel_28k = buck_loop.load_release(r_pdn2, r_pdn2, RATED_A)
    disc_drop = disconnect_drop(RATED_A)
    disc_s = cutoff_time(r_pdn2, r_pdn2)
    lf = L_TYP * (1 - L_TOL) * 0.8
    i_pk = RATED_A + 12.0 * (1 - 12.0 / 80.0) / (2 * FSW * lf)

    print("=== PDN2: LM5146 12 V FEEDBACK (R_BUCK_FB_T, R_BUCK_FB_B) ===")
    print(f"raw_ripple_peak={raw_rip:.3f} V, load_release(28k)={rel_28k:.3f} V, disconnect_drop(12.5A)={disc_drop:.3f} V")
    for lbl, rt, rb, tt, tb, rel in [
        ("Current 28k/2k 0.1% (-40..85C)", 28e3, 2e3, T01_65, T01_65, rel_28k),
        ("Current 28k/2k 0.1% (verify.py 100C)", 28e3, 2e3, 0.001 + 25e-6 * 75, 0.001 + 25e-6 * 75, rel_28k),
        ("28k/2k 1% (-40..85C)", 28e3, 2e3, T1_65, T1_65, rel_28k),
        ("28k/2k 1% (verify.py +1% life)", 28e3, 2e3, T1_VER, T1_VER, rel_28k),
        ("Mixed 28k(0.1%)/2k(1% Basic C22975) (-40..85C)", 28e3, 2e3, T01_65, T1_65, rel_28k),
        ("Mixed 28k(0.1%)/2k(1% Basic) (+1% life)", 28e3, 2e3, T01_VER, T1_VER, rel_28k),
        ("Basic 51k(C23196)/3.6k(C22980) 1% + Cz=100nF (-40..85C)", 51e3, 3.6e3, T1_65, T1_65, 0.510),
        ("Basic 51k/3.6k 1% (+1% life)", 51e3, 3.6e3, T1_VER, T1_VER, 0.510),
    ]:
        lo, nom, hi = pdn2_buck_v(rt, rb, tt, tb)
        pk = hi + raw_rip + rel
        vsup_min = lo - disc_drop
        vcc_min = lo - raw_rip - disc_drop - 0.45
        print(f"  {lbl:56s}: {lo:.3f}..{nom:.3f}..{hi:.3f} V | peak={pk:.3f} V | +12V_SUP_min={vsup_min:.3f} V | VCC_min={vcc_min:.2f} V")

    print("\n=== PDN2: OVER-VOLTAGE & STOP DIVIDER (R_OVP_OV_B, R_STOP_GND) ===")
    for lbl, args in [
        ("Current 5.1k(1%)/28k(0.1%), 150k(1%)/28k(0.1%) [-40..85C]", (5.1e3, 28e3, 150e3, 28e3, T1_65, T01_65, T1_65, T01_65)),
        ("Current [verify.py +life, 0.7% ref, 5mV]", (5.1e3, 28e3, 150e3, 28e3, T1_VER, T01_VER, T1_VER, T01_VER, 0.007, 0.005, 0.0)),
        ("R_STOP_GND->27k 1% Basic, R_OVP_OV_B kept 28k 0.1% [-40..85C]", (5.1e3, 27e3, 150e3, 28e3, T1_65, T1_65, T1_65, T01_65)),
        ("All 1% Basic 5.1k/27k, 150k/27k [-40..85C]", (5.1e3, 27e3, 150e3, 27e3, T1_65, T1_65, T1_65, T1_65)),
        ("All 1% Basic 15k/68k, 150k/27k [-40..85C, fits 0.1% FB]", (15e3, 68e3, 150e3, 27e3, T1_65, T1_65, T1_65, T1_65)),
        ("All 1% Basic 15k/68k, 150k/27k [+1% life]", (15e3, 68e3, 150e3, 27e3, T1_VER, T1_VER, T1_VER, T1_VER, 0.007, 0.005, 0.0)),
        ("All 1% Basic 15k/82k, 150k/27k [-40..85C, fits 51k/3.6k FB]", (15e3, 82e3, 150e3, 27e3, T1_65, T1_65, T1_65, T1_65)),
        ("All 1% Basic 15k/82k, 150k/27k [+1% life]", (15e3, 82e3, 150e3, 27e3, T1_VER, T1_VER, T1_VER, T1_VER, 0.007, 0.005, 0.0)),
    ]:
        lo, nom, hi, thm = pdn2_ov_bounds(*args)
        fp80 = fault_peak(80.0, i_pk, hi, disc_s)
        fp96 = fault_peak(96.8, i_pk, hi, disc_s)
        print(
            f"  {lbl:61s}: {lo:.2f}..{nom:.2f}..{hi:.2f} V (span {hi-lo:.2f} V, th_max={thm:.3f} V, VCC_hi={hi-0.10:.2f} V, fp80/96={fp80:.2f}/{fp96:.2f} V)"
        )

    print("\n=== PDN2: BATTERY UVLO WITH STOP DIVIDER OPTIONS ===")
    for lbl, rsr, rsg in [
        ("Current 5.1k / 28k", 5.1e3, 28e3),
        ("Basic 15k / 68k", 15e3, 68e3),
        ("Basic 15k / 82k", 15e3, 82e3),
    ]:
        def r_mod(ref, _rsr=rsr, _rsg=rsg):
            if ref == "R_STOP_REF":
                return _rsr
            if ref == "R_STOP_GND":
                return _rsg
            return r_pdn2(ref)
        uv = undervoltage(r_mod)
        print(
            f"  {lbl:20s}: nom on/off={uv['nominal'][0]:.2f}/{uv['nominal'][1]:.2f} V | "
            f"rising={uv['rising'][0]:.2f}..{uv['rising'][1]:.2f} V | "
            f"falling={uv['falling'][0]:.2f}..{uv['falling'][1]:.2f} V | hys_min={uv['hysteresis'][0]:.2f} V"
        )

    vcc_lo, vcc_hi = pdn2_vcc_clamp()
    print(f"\n=== PDN2: BASIC VCC CLAMP (2x MMBT5551 C2145 + 4.7k/33k/12k on CUT_REF) ===")
    print(f"  Clamped BUCK_VCC over -40..85 C: {vcc_lo:.2f}..{vcc_hi:.2f} V (rec 8.0..13.0 V, abs max 14.0 V)")

    print("\n=== PDN2: DNP D_GATE_BIAS (INTERNAL 7.5 V LDO) EXTRA LOSS ===")
    for vin in (42.0, 58.8):
        cur = losses(RATED_A, vin, slow_miller=True, winding_c=115.0)
        duty = 12.0 / vin
        rip = 12.0 * (1 - duty) / (FSW * L_TYP)
        rms_sq = RATED_A**2 + rip**2 / 12
        igate = 2 * 30e-9 * FSW
        p_ic = vin * (0.0021 + igate)
        d_hs = rms_sq * duty * (FET["r6"] - FET["r10"]) * HOT_RDS
        d_ls = rms_sq * (1 - duty) * (FET["r6"] - FET["r10"]) * HOT_RDS
        qm = FET["qgd"][1] * vin / 50.0
        d_sw = 0.5 * vin * FSW * (RATED_A - rip / 2) * (qm * 3.0 / (7.3 - 0.9 - 4.8) - qm * 3.0 / (11.0 - 0.9 - 4.8))
        tot = (p_ic - cur["U_BUCK"]) + d_hs + d_sw + d_ls
        print(f"  VIN={vin:4.1f} V: U_BUCK +{p_ic-cur['U_BUCK']:.2f} W, HS +{d_hs+d_sw:.2f} W, LS +{d_ls:.2f} W -> total +{tot:.2f} W")

    print("\n=== LOGIC: 5 V BUCKS (RT6243B, -40..+85 C) ===")
    # Drops at 3 A: TPS25810 46 mOhm (TJ<=85C) / 55 mOhm (TJ<=125C) + 40 mOhm board/connector
    d85 = 3.0 * (0.046 + 0.040)
    d125 = 3.0 * (0.055 + 0.040)
    d_pi = 1.4 * (0.046 + 0.040)
    print(f"  3 A drop: {d85*1e3:.0f} mV (TJ<=85C, 86 mOhm), {d125*1e3:.0f} mV (TJ<=125C, 95 mOhm); Pi 1.4 A drop: {d_pi*1e3:.0f} mV")
    print(f"  Note: RT6243B VFB 0.594..0.606 V (+/-1%) guaranteed at 25 C only; p.20 curve ~+/-0.5 mV typ; load/line reg + ripple ~+/-15 mV.")
    for lbl, rt, rb, tt, tb in [
        ("Bank 1 current 46.4k/6.2k 0.1% (-40..85C)", 46.4e3, 6.2e3, T01_65, T01_65),
        ("Bank 1 as-is 46.4k/6.2k 1% (-40..85C)", 46.4e3, 6.2e3, T1_65, T1_65),
        ("Bank 1 mixed 46.4k(0.1%)/6.2k(1% Basic) (-40..85C)", 46.4e3, 6.2e3, T01_65, T1_65),
        ("Bank 1 Basic 20k(C4184)/2.7k(C13167) 1% (-40..85C)", 20e3, 2.7e3, T1_65, T1_65),
        ("Bank 2 current 47k/6.2k 0.1% (-40..85C)", 47e3, 6.2e3, T01_65, T01_65),
        ("Bank 2 as-is 47k/6.2k 1% Basic (-40..85C)", 47e3, 6.2e3, T1_65, T1_65),
        ("Bank 2 retuned 30k(C22984)/3.9k(C23018) 1% Basic", 30e3, 3.9e3, T1_65, T1_65),
        ("Bank 2 retuned 39k(C23153)/4.99k(C23046) 1% Basic", 39e3, 4.99e3, T1_65, T1_65),
    ]:
        lo, nom, hi = logic_rail(rt, rb, tt, tb)
        lo_r, _, hi_r = logic_rail(rt, rb, tt, tb, reg_rip=0.015)
        print(
            f"  {lbl:52s}: {lo:.3f}..{nom:.3f}..{hi:.3f} V (w/15mV: {lo_r:.3f}..{hi_r:.3f}) | "
            f"@3A(85C)={lo-d85:.3f} V (w/15mV {lo_r-d85:.3f}), @3A(125C)={lo-d125:.3f} V, @1.4A={lo_r-d_pi:.3f} V"
        )

    print("\n=== EXTENDED PRECISION RESISTOR TYPE COUNTS ===")
    for name, pdict in (("pdn2", PDN2_P), ("logic", LOGIC_P)):
        ext_all = {r["lcsc"] for r in pdict.values() if r["populate"] == "1" and r["class"] == "Extended"}
        ext_res = {}
        for r in pdict.values():
            if r["populate"] == "1" and r["class"] == "Extended" and "0.1%" in r["value"] and r["ref"].startswith("R_"):
                ext_res.setdefault(r["lcsc"], []).append(f"{r['ref']} ({r['value']})")
        print(f"  {name}: {len(ext_all)} populated Extended types total; {len(ext_res)} are 0.1% resistors:")
        for lcsc, refs in sorted(ext_res.items()):
            print(f"    {lcsc}: {', '.join(refs)}")


if __name__ == "__main__":
    main()
