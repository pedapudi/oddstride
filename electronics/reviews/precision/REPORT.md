# Precision-Margin Review of the Motor Core Board

The motor core (`electronics/pdn/`) fits 18 precision parts across five JLCPCB Extended types: sixteen 0.1% resistors (`C122538` 100k, `C95204` 10k, `C513565` 4.7k), `LM4040AIM3X-2.5` (`C111866`), and `ADR02ARZ` (`C34740`). `calc.py` checks every threshold over −40..+85 °C (ΔT=65K) using datasheet bounds: `LM2903BIDR` ±4mV / −50nA (SLCS005AH p.7), `LM4040A` ±19mV / ±0.76% (SNOS633N p.12), `ADR02A` ±0.18% (Rev.R Table 3), `RT0603` ±0.26% (25ppm/°C), and `0603WAF` ±1.65% (100ppm/°C).

## Part 1: Comparator Threshold Audit

Six `LM2903BIDR` dual comparators implement 9 functions across 12 halves:

| Circuit (IC) | Protects | Window & origin | Current (`verify.py`/full-T) | 1% (init/full-T) | 1% |
|---|---|---|---|---|---|
| **Midpoint** (`U_CMP_MID` 1–2) | Weak 5S pack; `MODE14` | ≥12.5V @27.83V (cell sheet+assumption) → ±5.1%; G3 47k/82k (soft) | ≥12.56V / ≥12.50V (5×0.1%) | ≥12.13V / ≥11.74V | **Fail** |
| **UVLO** (`U_CMP_A` 1) | Over-discharge; open `BAT_ID` (H6) | 10S 26–30V (D1a/D96), ≤33V start; 13S ≥36.4V; 14S ≥39.2V / ≥42V start (soft) | 10S 27.83–29.84V / 27.36–30.36V | Already 1% | **Pass** (`verify.py`) |
| **Precharge ready** (`U_CMP_B` 1) | `Q_HS` step vs. 177A short | Step ≤6V (soft); <`V_bat`−0.5V (physics), ≤0.75s | 0.935–0.943 / 0.929–0.949 (4×0.1%) | 0.904–0.976 / **0.882–1.0002** | **Fail full-T** |
| **OV cutoff** (`U_CMP_C` 1) | Opens `Q_HS`; 10S blocks 12S (B1-3) | 14S ≥59.1V (D34+0.3V soft) & >brake (K2) to ≤62.0V (soft); 10S 43.2–49.4V | 60.18–61.85V / 60.07–61.96V (2×0.1%) | 59.4–62.6V / 58.6–63.6V | **Fail** @62V; **pass** raised |
| **Brake track** (`U_CHOP_COMP` 1) | Regen 30–58.8V | Clear 0.28V hys @30V (physics, ≥1.011×); ≤1.03× (soft) | 1.012–1.028× (+22mV) / **1.009–1.031× (−59mV)** (5×0.1%) | 0.983–1.058× / 0.960–1.083× | **Fail** (fails 0.1% full-T) |
| **Brake fixed** (`U_CHOP_COMP` 2) | `VBUS_MOTOR` <60V trip (D34) | ≥59.10V (58.8V+0.3V soft), rel >58.8V (physics), ≤59.95V (60V trip) | 59.16–59.93V / **59.09–60.00V** (0.1%+`ADR02A`) | 58.3–60.8V / 57.6–61.5V | **Fail** |
| **Window, latch, `MODE14`, button** (`U_CMP_A` 2, `B` 2, `C` 2, `U_OFF_CMP` 1–2) | `Q_PCH` SOA (P47); `DONE`; logic; 4–8.46s off (D91/P46) | 0.75–1.90s & ≥3s re-arm (X5R); digital; 4–8.46s (owner) | 0.86–1.90s; 4.12–7.95s; digital | Already 1% or none | **Pass** |

Findings:
- **Physics vs. soft limits:** Only the brake fixed ceiling (58.8V pack to 60.0V motor trip) and 30V hysteresis clearance are pinned by physics. The 62.0V OV ceiling is soft. Midpoint (±5.1%) and precharge-ready (±3%) are tight only because they subtract two high-voltage dividers.
- **Hidden 0.1% block:** Precharge-ready (`R_VB_*`, `R_VP_*`) uses four 0.1% parts; 1% passes at 25 °C (`0.904–0.976`) but reaches `1.0002` at full temperature, stalling precharge.
- **`verify.py` gaps:** It uses legacy 9mV offset on `SEQ` (fitted part is 4mV `LM2903B`), omits 1% TCR, and uses 45K instead of 65K on `LM4040A`. Over −40..+85 °C, the fitted 0.1% chopper (−59mV at 30V; 59.09–60.00V fixed) and 10S UVLO (30.36V vs. 30.0V) already miss limits.

## Part 2: Verdicts on Coordinator Proposals

### 1. Weak-Pack Direct Per-Pack Check — Sound, With Three Fixes

Sensing each 5S pack directly against `REF25` widens the window to 12.5–15.0V (±9.1%), where 1% Basic parts suffice. Existing `MID_OK`→`MODE14` logic holds: either weak pack drops `MID_OK`, switches UVLO to 13S (≥36.5V), and trips any 10S pair (≤35V). Missing middle wires (12S/13S) and open `BAT_ID` (14S via `Q_MID_OFF`) still pull `MID_SNS` to 0V. D45's 1kΩ adapter resistor stays valid because a 100k/24k divider draws ~120µA (0.12V drop, offset by nominal scaling).

Required fixes:
- **Cancel `V_BE` drift:** One `MMBT5401` drifts 0.45–0.85V (12.49–14.35V). Pairing `MMBT5551` (`C2145`, Basic, on core) as an emitter follower with `MMBT5401` (`C8326`, Basic, on core) cancels `V_BE(T)`, giving **13.08–14.76V** top (100k/18k) and **12.56–13.50V** bottom (100k+1k/24k). The bias resistor must return to ground; pulling from `VBAT_PROT` biases an open wire high and misreads 12S/13S as 10S.
- **Re-match G3 stand-in:** The 47k/82k stand-in puts `V_top_seen` at 14.68V at 30V under 124kΩ load, overlapping 14.76V. Use a low-impedance equal-ratio pair (e.g., 10k/10k).
- **Open-wire swing:** At 58.8V open-wire, the top collector hits ~10.5V on 5V `LM2903B`, within its 38V rating (SLCS005AH p.4) with `REF25` inside `V_CM`, blocking rail-clamped CMOS parts.

Cost: 5 Basic resistors + 2 Basic transistors replace 7 resistors (5 Extended 0.1%)—zero net parts, zero new Extended types.

### 2. Over-Voltage Cutoff on Pack Side — Split Verdict

The 62.0V cap is soft; no part fails at 62V. Because `U_CMP_C` opens `Q_HS` rather than `Q_ID`, protection splits by fault:
- **Wrong pack (16S 67.2V, 20S 84V):** `Q_ID` conducts forward unconditionally, so OV protects only `VBUS_MOTOR` (60V motors and `D_TVS_VBUS`).
- **Dead brake or >27A regen (`Q_HS` closed):** `Q_ID` blocks reverse current while `VBAT_PROT` rises with `VBUS_MOTOR`. Sensing `VBAT_PROT` opens `Q_HS` and shields `INA237` (85V abs, SBOSA20A p.3), `LM5050-1` (75V rec. op., 100V abs, SNVS629F p.4), `TPS2490` and `TPS48111` (80V rec. op., 100V abs, SLVS503F p.5; SLUSEE5E p.7), and `pdn2` (100V `LM5146-Q1`, SNVSB32B p.6). `SMDJ60CA` conducts from 66.7V min at 25 °C (62.4V at −40 °C).

**Verdict:** Raising the ceiling to ~66.5V is right; **moving OV to `VBAT_RAW` is wrong.** On `VBAT_RAW`, OV misses dead-brake regen (exposing `INA237` past 85V, `verify.py` line 653) and duplicates `OPEN F02` reverse-battery clamp current. Keeping OV on `VBAT_PROT` with 1% Basic `100k+15k/4.7k` and `R_OV_10S=1.8k` gives **61.11–66.33V** (14S) and **44.87–48.66V** (10S), clearing the brake by >1.1V, rejecting 16S and 12S-in-10S packs, and protecting every IC with zero added parts.

### 3. Brake Chopper — Fix (a), Pair With (b), Reject (c)

- **(a) Direct relative sense — sound only across `VBUS_MOTOR−VBAT_RAW`.** Sensing across the ideal diode (`VBAT_PROT−VBAT_RAW`) fails when `Q_HS` opens on E-stop or fault while motors regenerate. Sensing `VBUS_MOTOR−VBAT_RAW` passes every test:
  - *Ideal diode:* Motoring drops `VBUS_MOTOR` 22–190mV below `VBAT_RAW` (`V_SD(REG)` 4.4–37mV, SNVS629F p.6, plus FET/shunt `I·R`), away from turn-on. On regen, `LM5050-1` snaps `Q_ID` off at +16..41mV (`V_SD(REV)`) in ≤350ns, ten times below a +500mV trigger.
  - *Hysteresis and brake bank:* A high-side `ΔV` stage (2×`MMBT5401`, 2×`BAT46W` 100V blockers, `R_BIAS=1M`, `R_E=20k` as two Basic 10k 1206, `R_L=100k`, `R_HYS=1.5M` from `CHOP_DRV_OUT`) yields **`ΔV_on=0.450–0.616V`** over −40..+85 °C with 1% Basic parts and ±60mV mismatch. Hysteresis stays ≤0.208V (≥+0.242V release at 30V and 58.8V). At 58.8V, braking starts at **59.25–59.42V**, tighter than today's 59.16–59.93V, leaving 0.58V under 60.0V.
  - *Faults:* `BAT46W` blocks −58.8V during precharge and reverse battery (resolving `OPEN F02`). At 60V pack-absent (`VBAT_RAW=0V`), `R_E` takes 180mW across two 1206 parts, a `1N4148W` clamps the collector to `VCHOP`, and braking fires once `VCHOP` wakes (~12V).
  - *When fixed ceiling acts:* Today, only above ~57.8V packs. With (a), **never** for valid packs ≤58.8V—only on >59.4V packs or a broken relative leg.
- **(b) Fixed backup >60V — breaks D34 alone; sound with (a).** Alone, current tracking hits 60.48V at 58.8V and trips motors first. With (a), a second `LM4040A` on `VCHOP` (capacitor-free stable, SNOS633N p.1) and 1% Basic `115k/4.7k` sets backup braking at **61.1–66.3V**, deleting `ADR02A` (`C34740`) and three passives. Only simultaneous pack-absent (or >59.4V) plus relative-stage fault exceeds 60V, where motors self-trip per D34.
- **(c) Charge 14S to 4.1V/cell (57.4V) — reject.** Even at 25 °C with `ADR02A`, a 1% divider spans 2.46V (57.63–60.09V) vs. 2.25V available (57.70–59.95V); over −40..+85 °C it spans 3.86–4.80V. It violates D34, breaks EGO chargers, and risks burning the brake resistor on a 58.8V pack.

## Part 3: Ranked Alternatives

All use on-board Basic/Preferred parts and pass −40..+85 °C:

1. **OV on `VBAT_PROT` (`100k+15k/4.7k`, `R_OV_10S=1.8k`, 1% Basic)** — Removes 2×0.1%; 0 added parts; lowest risk.
2. **Direct `VBUS_MOTOR−VBAT_RAW` brake + `LM4040A` on `VCHOP` + `115k/4.7k` backup** — Removes 5×0.1%, `ADR02A`, and 3 passives (+2 net parts); fixes 30V and 59.92V full-T failures; medium risk (verify BJT matching and `dV/dt`).
3. **Direct `VBAT_PROT−VBUS_MOTOR` precharge-ready (`U_CMP_B` 1)** — Replaces 4×0.1% (`R_VB_*`, `R_VP_*`) + 3 passives with `MMBT5401`, `BAT46W`, `1N4148W` clamp to `+5V_PRI`, 2×100k Basic, and 1 cap (−1 net part); hands off at `ΔV=2.95–3.76V`, deleting `C513565` (4.7k) with Rank 1; low risk.
4. **Compensated direct per-pack check (`MMBT5551`+`MMBT5401`+1% Basic)** — Removes final 5×0.1%, deleting `C122538` (100k) and `C95204` (10k); 0 net parts; medium risk (update G3 stand-in).

**Keep `LM4040AIM3X-2.5` (`C111866`):** shared with `pdn2` and rated −40..+85 °C (Basic `CJ431` stops at −25 °C). Ranks 1–4 eliminate **all sixteen 0.1% resistors and `ADR02A`** (four of five precision Extended types) with zero added Extended types.

## Open Questions

- **Motor 60V trip tolerance and hardware ceiling** (`ACTUATORS.md` Sec.5): unpublished; measure RS02–06.
- **Discrete `MMBT5401`/`BAT46W` matching** (±60mV assumed): verify across lots or fit a matched dual PNP.
- **High-side `dV/dt` coupling** into the brake `ΔV` stage during `Q_ID` snap-off and `Q_CHOP` edges: needs SPICE and scope checks.
- **10S UVLO** reaches 30.36V at −40..+85 °C with 1% TCR: lower `R_UV_SER` slightly below 24kΩ.
- **M18 FORGE cutoff** (2.5V/cell assumption) and existing two-wire G3 adapters remain unverified.

## Citations

- TI `SLCS005AH` (Apr. 2025) *LM393B/LM2903B* pp.4,7; TI `SNOS633N` (Aug. 2025) *LM4040-N* pp.1,12; ADI *ADR01/02/03/06* Rev.R Table 3.
- TI `SNVS629F` (Dec. 2019) *LM5050-1* pp.4,6; TI `SBOSA20A` (May 2022) *INA237* pp.3–4; TI `SLVS503F` (Feb. 2020) *TPS2490* p.5; TI `SLUSEE5E` (Apr. 2026) *TPS4811-Q1* pp.6–7; TI `SNVSB32B` (Jun. 2021) *LM5146-Q1* p.6.
- Littelfuse *SMDJ* (`SMDJ60CA`); Yageo *RT0603*; UNI-ROYAL *0603WAF*.
- Repo: `electronics/pdn/{netlist.csv,parts.csv,verify.py,sim.py,DECISIONS.md}`, `electronics/{DECISIONS.md,ACTUATORS.md,BATTERIES.md}`, `electronics/reviews/precision/calc.py`.

## Coordinator's analysis (2026-12-08)

Checked against the netlist and `verify.py`; accepted with the points below. This review is the basis of the core's next revision (pdn P59).

- **Topology confirmed.** The main path is VBAT_RAW → Q_ID → VBAT_PROT → R_SHUNT → Q_HS → VBUS_MOTOR (`pdn/netlist.csv`). The brake's ratio comparator already compares VBUS_MOTOR with VBAT_RAW (R_CB_T1, R_CR_T), so the relative trigger senses the same two nodes. The coordinator's "across the ideal diode" wording was wrong; the review's VBUS_MOTOR − VBAT_RAW is right.
- **The over-voltage cutoff stays on VBAT_PROT.** The coordinator's proposal to sense the pack side was wrong: it would miss a dead brake lifting VBAT_PROT through a closed Q_HS. Raising its soft 62 V ceiling to about 66 V is accepted, bounded by the SMDJ60CA clamps (66.7 V minimum at 25 °C, lower when cold) and the INA237's 85 V.
- **The 30 V tracking margin is the real defect today.** The ratio trigger's lead over the pack at 30 V is a fixed ratio, while the hysteresis is a fixed 0.26 V. A ratio low enough to fit under 60 V at 58.8 V leaves only tens of millivolts at 30 V, and less over temperature. A relative trigger in volts (0.45–0.62 V on, release at least 0.24 V above the pack) holds the same margin at every pack voltage. That is the structural fix, not tighter resistors.
- **Temperature range.** The review uses −40..+85 °C, the parts' rating; `verify.py` allows 40–60 K of drift. The brake's dividers sit in the hot CHOPPER corner, so the hot end is credible. The redesign should pass over the parts' full range, so no robot temperature has to be argued.
- **The discrete high-side ΔV stages are the new risk.** They rely on two discrete transistors matching (±60 mV assumed) and on rejecting dV/dt at Q_ID's snap-off and the chopper edges. They need TI's validated LM2903B model in ngspice and a bench measurement. The test board, not yet ordered, should carry the new stages in place of the old comparator copy.
- **Rejected:** charging 14S packs to 4.1 V per cell as a design measure (D34 stands).
