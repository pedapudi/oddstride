# TPS48111 hot-swap: what TI's published measurements settle

**Result.** The enable threshold (test board H1) is settled by the datasheet, with high confidence. BST and gate holding (H5) is settled for steady holding with high confidence, and for the turn-on dip with moderately high confidence. The short-trip delay and turn-off (H4) are settled in part, with moderate confidence. TI's measured waveforms do not contradict `sim/circuits/tps48111.py`; where they differ, the model is conservative. Each test keeps a multimeter check at 36 V that proves the pins and the divider.

## Sources

- [DS] TI, TPS4811-Q1 datasheet, SLUSEE5E, rev E, April 2026. https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf. The repository copy matches the hash in `sim/circuits/REPORT.md`.
- [EVM] TI, TPS48111Q1EVM user's guide, SLUUCK8A, rev A, December 2022. https://www.ti.com/lit/ug/sluuck8a/sluuck8a.pdf.
- TI's E2E forums refused automated access (HTTP 403), so no forum answer is used. No app note or reference design with these waveforms was found. TI does not say that the TPS4810 or TPS4800 share this part's gate drive, so neither is used.

**The EVM's measurement set-up.** Four IAUS300N08S5N012 MOSFETs (231 nC each) with 2.21 Ω on each gate. PD through 0 Ω and PU through 10 Ω. C_BST 470 nF. A 0.5 mΩ shunt with R_ISCP 1.47 kΩ, for a short trip of about 60 A.

**Labelling.** [DS] Figs 9-2 to 9-5 and 9-13 are the same scope captures as [EVM] Figs 5-3 to 5-6 and 5-9, but the datasheet labels them TPS48110Q1. The EVM guide's attribution to the TPS48111 is used here; that is about 85 % sure. The timings below are pixel readings of those captures, good to about ±0.05 µs.

## H1: enable threshold

- **Specification.** [DS] §6.5 (tested): V(UVLOR) 1.16 / 1.18 / 1.20 V; leakage 61 nA typical, 320 nA maximum. [DS] Fig 6-14 (typical): about 1.178 V, flat from −40 to 150 °C.
- **Computed for the test board.** With the 100 kΩ / 10 kΩ divider at 1 %, the gates turn on at 12.53–13.44 V. Leakage adds at most 32 mV.
- **Corrections to the old procedure.**
  - Its 12.8–13.2 V band left out the resistor tolerance.
  - It cited "table 7.5", which is §6.5 in rev E.
- **Bearing on the core.** On the core, EN/UVLO is driven by SYS_PWR_EN, a logic signal, so the 13 V level does not carry over to it.
- **What is still checked at 36 V.**
  1. With INP high, HS_EN reads 3.21–3.33 V and the gates read about 12 V above VOUT_HS.
  2. With HS_EN clipped to ground, the gates go off.
  3. When the clip is released, the gates return after about 0.1 s, the time BST takes to recharge (C_BST × 7.6 V / 100 µA).

## H4: short-trip delay and turn-off

- **Specification.** [DS] §6.6 gives tSC as 1.16 µs typical and 1.6 µs maximum, into a 47 nF load and down to 1 V. [DS] Fig 7-1 shows the delay is measured with only 10 mV above the threshold. [DS] Fig 6-12 (typical): about 1.0 µs at 25 °C.
- **Turn-off by INP, measured at 48 V ([EVM] Fig 5-6).**
  - PD starts about 0.49 µs after INP falls.
  - The gate falls from about 11 V to 1 V in 0.2–0.35 µs.
  - `tps48111.py`'s gate stage, run on that load, gives 278–395 ns, which agrees.
- **Hot short, measured ([EVM] Fig 5-9).**
  - The current ramps at about 80 A/µs.
  - FLT_I falls about 0.1 µs after the current starts.
  - The FETs are off within about 0.5 µs of the trip, after a peak of about 43 A.
  - That peak is below the nominal trip. It probably fired on di/dt in the sense loop, which [DS] §9.2.2.4 warns about; this is our inference.
  - The model uses 1.02 µs typical and 1.42 µs maximum before PD even starts, so it is pessimistic for hard shorts. The 993 A turn-off figure from `sim.py` (`sim/circuits/REPORT.md` §7) is therefore likely an overestimate.
- **Not covered by the sources.**
  - The test board's 0.47 µs Kelvin filter. It is passive and can be computed: τ·ln(V_step / (V_step − V_th)), about 0.36–0.97 µs for H4's step.
  - The gate fall through 3 × 120 Ω into the HYG015s. Each gate draws at most 0.1 A, far below the 4 A PD limit, so this belongs to the HYG015 model's validation, not the controller's.
- **What still covers it on the bench.** H3's trip and latch prove the short-trip path and the pins.

## H5: BST and gate holding with three gates

- **Specification.** [DS] §6.5: the charge pump gives 80–126 µA and regulates BST at 11.6–13 V. The BST UVLO is 7.0–8.1 V rising and 6.0–6.9 V falling. [DS] §9.2.2.7 eq 20 sizes C_BST at the total gate charge divided by 1 V or more.
- **Measured ([EVM] Fig 5-4, 48 V, 470 nF, gate charge 0.92 µC).** The gate comes on at the UVLO level with no droop visible at 5 V/div, so under about 0.2 V, and no dropout. BST then regulates in an 11.7–12.3 V sawtooth.
- **The core's arrangement.**
  - Three HYG015 gates hold about 0.62–0.7 µC, on 2 × 1 µF of BST capacitance (about 1.0–1.4 µF after DC bias, an estimate).
  - Charge balance gives about 0.3–0.45 V of droop at turn-on, against about 1.1 V of typical hysteresis.
  - Only the unlikely corner of UVLO at 7.0 V rising and 6.9 V falling would chatter briefly, and that would not cause damage.
- **What is still checked at 36 V.** With INP high and no load, BST to VOUT_HS and the Q1 gate to VOUT_HS both read 11.6–13 V, and VOUT_HS equals VIN. A 10 MΩ meter draws 1.2 µA against the 100 µA pump, so it does not disturb the reading.

## Differences from the model, all on the safe side

1. At large overdrive the trip acts within about 0.5 µs, which is shorter than the model's delay.
2. [DS] Fig 6-12 suggests an internal delay nearer 0.86 µs than the model's 1.02 µs.
3. [DS] §9.3.2 states a 1 µF C_BST, while the EVM fits 470 nF. The EVM is trusted here.
