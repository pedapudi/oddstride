# Core rev B: precise undervoltage guards (design note)

Owner, 2026-12-09: "stop being so resistant to changing the PCBs. make the voltage check more precise on the core
board. cutting off too early means the robot runtime suffers."

Goal: firmware sets the main cutoff (the INA237's BUVL) anywhere from 2.6 to 2.8 V per cell with no board change.
Every analog guard must trip at or above 2.5 V per cell and below the main cutoff's lowest reading on balanced
packs. With the main cutoff at 2.6 V per cell (INA237 ±(0.6 % + 11 mV), SBOSA20A p.5: 25.83–26.17 V on 10S), each
guard's whole band must lie within 12.50–12.92 V per 5S pack and 25.00–25.83 V on 10S. The band runs from −20 °C to
85 °C and includes component life, on the stability basis of P59. The −40 °C case is kept for fail-safe behaviour.

This note gives the design as built (P62, coordinator's decision for architecture A on 2026-12-09) and the bands it
reaches. `pdn/verify.py` (closed form) and `revb.py` (ngspice, REPORT.md sections 4 and 4a) hold the numbers.

**Bands as built** (closed form; ngspice agrees within 9 mV; the 10S and 13S chain bands were corrected on 2026-12-09 to 24.97–25.75 V and 32.49–33.49 V, see REPORT.md 4a): 10S chain 25.07–25.81 V, 13S 32.59–33.55 V, 14S
40.32–42.04 V (start 42.18 V or more); lower pack 12.598–12.826 V, upper pack 12.543–12.869 V. Every band lies inside
its window, so the **lowest main cutoff is 2.60 V per cell** on 10S and 13S. The tightest margins are 12 mV (10S chain
top against 25.833 V) and 24 mV (13S top against 33.586 V), from −40 °C.

## What limits rev B today

1. **The reference.** The LM4040A is specified to ±0.9 % (SNOS633N 5.8). That is more than half of the ±1.6 %
   allowed on 10S.
2. **The resistor ratios.** Yageo RT0603 is ±1.26 % per resistor on the stability basis: 0.1 % tolerance, 25 ppm/K
   over 65 K, and ±0.5 % each for soldering heat and for life (V.16 pp.8–9). A two-resistor ratio therefore moves by
   up to ±2.3 %.
3. **The upper-pack stage.** It has a VBE mismatch between an NPN and a PNP of −0.10 to +0.20 V, and its PNP's α
   varies by ±1.5 % (hFE 30–300). These terms give a band of 12.68–14.32 V.

## Design

The stages stay analog and active at all times, as they are now. Each is made precise where it limits the band.

- **Reference.** `U_REF` LM4040A becomes a REF3425IDBVR series reference (C187836, 21,442 in stock). It is supplied
  from +5V_PRI with 100 nF at the input and 100 nF at the output (the sheet allows 0.1–10 µF), and `R_REF` goes. Its
  error totals ±0.15 %:
  - 0.05 % initial tolerance;
  - 6 ppm/K maximum by the box method over 65 K (0.04 %);
  - 30 ppm long-term drift, typical;
  - 30 ppm thermal hysteresis, typical;
  - 15 ppm/V line regulation;
  - a 0.05 % allowance for solder heat (our figure).

  Source: TI REF3425, English sheet SBOS806, read here as ZHCSGP2A (Dec 2017) §7.5. Every REF25 threshold narrows,
  including the over-voltage, ready and window stages. `U_CHOP_REF` on VCHOP stays an LM4040A.
- **Resistors.** Every resistor that sets a guard becomes Vishay TNPW0603 e3, 0.1 %, 25 ppm/K. Each is ±0.38 % on the
  stability basis: 0.1 % tolerance, 25 ppm/K over 65 K, soldering heat ±0.02 % (11.2, p.14), and endurance ±0.1 % for
  8000 h at 70 °C in the general mode (7.1, p.12; TNPW e3, doc 28758, rev. 10-Apr-2026). The test runs each part at
  P70 = 0.110 W (U = √(P70 × R), 1.5 h on, 0.5 h off). 8000 h covers this robot's powered life (hundreds to a few
  thousand hours) and these dividers dissipate microwatts; the RT0603 basis also counts its 1000 h figure. The
  225,000 h figure (±0.3 %) is 25 years of continuous operation and is not used.
- **Only three TNPW values**, so only three Extended types: 10k (C844890), 13.7k (C2075559) and 100k (C844888). Odd
  ratios are series and parallel legs of these: `R_UV_SER` 10k + 13.7k ‖ 13.7k = 16.85k, `R_UV_14S` 10k + 10k +
  10k ‖ 10k ‖ 10k = 23.33k, `R_MID_T` 100k + 100k + 10k ‖ 10k ‖ 10k = 203.3k, `R_MID_B` 100k ‖ 100k = 50k, `R_TOP_E`
  10k + 10k + 100k ‖ 100k = 70k, `R_TOP_L` 13.7k. 24 placements in all; each leg's parts take the same sign in the
  closed form, which is the extreme.
- **Whole-pack chain** (`U_CMP_A` half 1, through the E-stop loop). `R_LOOP_1`, `R_LOOP_2`, `R_LOOP_WET` and
  `R_UV_BOT` are TNPW 10k, `R_UV_SER` 16.85k (was 18k), `R_UV_14S` 23.33k (was 24k).
  The band includes the loop zener's leakage, an allowance of 0 to 5 µA (1SMA4744A: 5 µA at 11.4 V).
  - 10S: 25.07–25.81 V.
  - 13S: 32.59–33.55 V.
  - 14S is unchanged at 40.32–42.04 V, or 2.88–3.00 V per cell. H6 needs the 14S start level above a full 10S pair
    (42 V), and the chain's start/run ratio of 1.045 then sets the running level, as today.
  - 12S shares the 13S leg, so this chain stops a 12S pack at up to 2.80 V per cell, as today.
- **Lower pack.** `R_MID_T` 203.3k over `R_MID_B` 50k feed `U_CMP_MID` half 1. The total is 253.3k, so the adapter's
  1 kΩ shifts the reading by 0.39 % (it was 0.8 %). The band is 12.598–12.826 V.
- **Upper pack: an op-amp level shifter in place of the NPN/PNP pair.**
  - The parts: an LM358BIDR (C1850238, 48,984 in stock), a P-MOSFET `Q_TOP` (LBSS84LT1G, C8492, Preferred), `R_TOP_E`
    70k from VBAT_PROT to the source, `R_TOP_L` 13.7k as the drain load, and `R_TOP_IN` 10k from the middle wire
    to the op amp's input.
  - How it works: the op-amp holds the source at the middle wire, so the current is (VBAT − MID)/`R_TOP_E` with no α
    and no VBE term. The op-amp's input is high impedance (±50 nA), so the middle wire carries no extra load.
  - Error terms: the op-amp's offset is ±4 mV (TI SLOS068 §6.5), 0.03 % of the threshold. The ratio contributes
    ±0.67 %, the reference ±0.15 % and the comparator ±0.16 %.
  - Op-amp supply: `Q_TOPN` (MMBT5551, Basic) as a follower with `D_TOP` (BZT52C33, Preferred) at its base, fed by
    `R_TOP_BIAS` 47k (100k left the input range short for an upper pack of 4.1–4.8 V). The supply is about VBAT − 1 V,
    held at or below 34.15 V; the LM358B accepts 36 V. Its inputs take 40 V whatever the supply (§6.1), so the middle
    wire is safe when the main lead is out.
  - **Storage drain.** The op amp (up to 1.6 mA), the zener feed and the presence divider would add about 1.9 mA with
    the master off and break G9's 5 mA. `Q_TOPS` (MMBT5401) feeds `R_TOP_BIAS` only while `Q_TOPG` (2N7002) sees
    SYS_PWR_EN; with the master off the stage draws only its 0.5 mA sense leg (G9 4.28 mA).
  - The band is 12.543–12.869 V.
  - `D_TOPB` and `D_TOPC` go.
- **The upper comparator pulls FAULT_N directly** (`U_CMP_MID` pin 7 moves from MID_OK to FAULT_N). With the level
  shifter the upper stage reads weak only when a real middle wire (or stand-in) is present: without one the
  op-amp turns `Q_TOP` fully on and TOP_SNS sits at 0.16 × VBAT, at least 4.9 V. So a weak upper pack now stops
  the motors at once instead of switching to the 13S level, which a 10S pair above 32.6 V would not reach.
- **Weak lower pack with a full upper pack** (closed in hardware at the coordinator's request). `R_PRS_T`/`R_PRS_B`
  (100k/100k) halve `U_TOP`'s output, which is the middle wire less Q_TOP's VSG, onto `Q_LWEAK` half 1 (2N7002DW,
  already a board type); half 2 is gated by MODE14 (MID_OK low); in series they pull FAULT_N. No spare comparator half
  was needed. Against the fault list:
  - Open middle wire, or a 12S–14S two-wire pack: MID reads 0 V (the lower divider pulls it down), so the gate stays
    below 0.35 V; absent for certain below 2.0 V. Only MODE14 acts, as before.
  - G3 stand-in: MID about half the battery, MID_OK high, so half 2 is off.
  - Full upper with an empty lower pack: present for certain above 10.3 V, so the motors stop. Between 2.0 and 10.3 V
    it may read either way; the 12S/13S cutoff then stops the battery, because 21 V + 10.3 V is below its lowest
    level, 32.59 V. Below 2.0 V the lower pack is indistinguishable from an open wire, and the same cutoff stops it.
- **Two-wire 10S stand-in.** 49.9k over 61.9k, TNPW 0.1 %. That makes the halves equal under the board's 253.3k
  load, so such a battery stops at 25.20–25.89 V. Its two resistors add their own ratio error, so the top is 57 mV over
  the INA237's lowest 10S reading; firmware sets BUVL at 2.61 V per cell or more for a two-wire battery. CONTRACT.md
  changes, and stand-ins already built must be rebuilt.

Lowest main cutoff supported: 2.60 V per cell on 10S and 13S (10S chain top 25.81 V against 25.833 V; 13S 33.55 V
against 33.586 V). 12S and 14S stay limited by the chain's shared or start-limited legs, as before (soft items).

## Why not a second INA237, a handover, or a dedicated IC

The coordinator raised each of these. Every figure below was read from the datasheet named, and every stock count is
the live JLC/LCSC catalogue on 2026-12-09.

| Option | Precision (datasheet) | Stock | Verdict |
|---|---|---|---|
| Second INA237 on the middle wire (C2864837) | VBUS ±0.3 % + 50 ppm/K, ±5 mV + 100 µV/K (SBOSA20A p.5) | 9,983 | The lower pack is easy on VBUS. The upper pack needs a floating attenuator into IN+/IN−. RDIFF is 92 kΩ typical with no limits, so the attenuator must be a few kΩ. It then pushes about 1.5 mA through the adapter's 1 kΩ (a 1.5 V error), and with no middle wire it lifts the input toward VBAT, which looks like a middle wire is present. Rejected. |
| INA228 (C2887910) | VBUS and shunt ±0.05 % + 20 ppm/K (SLYS021A p.5) | 153 | The same attenuator problem, and stock is thin. |
| INA238 (C2868250) | same family | 1 | No stock. |
| HV supervisors: TPS37 65 V (C3685740) | 1 % at the 800 mV option, 1.5 % at fixed thresholds (ZHCSM86C p.1) | 619 | No better than reference + comparator. Ground-referenced, so no use for the upper pack. |
| LTC2965 or LTC2966 (C683866, C683878) | not read (no copy available) | 2–7 | No stock. |
| BMS AFE BQ76952 (C2862742) | per-cell | 10,339 | Needs a tap on every cell. The packs give B+, B− and the middle wire only. Not applicable. |
| ISL94202 | per-cell | 1 | Same as above, and no stock. |
| INA149 difference amp (C183089) | gain ±0.02 %, 10 ppm/K (SBOS579B p.1) | 6,654 | Unity gain, so it would output the 12.5–21 V pack voltage. That needs a supply rail above 23 V with a ±15 V-class part. Several dollars. Rejected. |
| REF3425 + TNPW + LM358B level shifter (chosen) | about ±1 % per pack | 21,442; 1,007–79,388; 48,984 | Firmware-free, always active, every stage under 1.1 % |

**Handover.** A handover gates the analog guards out once firmware has written BUVL. It needs those guards only
while they are wide, so it buys nothing once they are precise. It also opens a gap on a brownout:
- The INA237's power-on reset is at VS below 1.26 V typical, with no limits given (SBOSA20A 7.4.2).
- `Q_V5_OK` is a 2N7002 with a 1.0–2.5 V threshold (Changjiang 2N7002 sheet, C8545).
- A dip of +5V_PRI to about 1.0–1.3 V can therefore reset the INA237, clearing BUVL to 0, while `Q_V5_OK` still reads
  the rail as present.

With always-on precise guards that case costs only the step from the firmware's cutoff down to the analog floor
(2.51–2.57 V per cell). The cells stay at or above 2.5 V. The INA237 has no reset flag. Firmware should still read
BUVL back about once a second, rewrite it on a mismatch and log the event, so that the main cutoff returns.

**Cold-start dip** (`reviews/cutoff-runtime/REPORT.md`). At −20 °C and 20 A the cells dip to about 3.0 V per cell.
At −30 to −40 °C and 4.5 A they dip to 2.9–3.4 V. Every guard trips at 2.57 V per cell or lower, so a 1 s dip does not
reach any of them. The filters stay at 20.5 ms or more: `C_UV_FILT`, `C_MID` (1 µF with 40.1 kΩ, 24.6 ms at its
lowest) and `C_TOP` (4.7 µF with 13.7 kΩ, 39 ms at its lowest).

**APOL interlock** (the INA237's alert polarity bit, set so that a reset INA237 would hold FAULT_N): not added. It
needs a part to invert or latch the ALERT line, and it buys only the step from the firmware's cutoff to the analog
floor, which these guards already hold at 2.5 V per cell or more.

## Parts and cost

| Change | Parts | Fee classes |
|---|---|---|
| Reference | `U_REF` REF3425IDBVR (C187836, about $0.95) for the LM4040A; `C_REF_IN`, `C_REF` 100 nF; `R_REF` goes | REF3425 Extended (+1) |
| Upper stage | `U_TOP` LM358BIDR (about $0.09), `Q_TOP` LBSS84LT1G, `D_TOP` BZT52C33, `R_TOP_IN` 10k, `C_TOP_V` 100 nF, `R_TOP_BIAS` 47k, `Q_TOPS` MMBT5401, `Q_TOPG` 2N7002, `R_TOPS_E`/`R_TOPS_B` 100k; `D_TOPB`, `D_TOPC` go | LM358B Extended (+1); BSS84, BZT52C33 Preferred; the rest Basic |
| Presence | `R_PRS_T`, `R_PRS_B` 100k, `Q_LWEAK` 2N7002DW | Basic; 2N7002DW already on the board |
| Resistors | 24 TNPW0603 placements (about $0.08 each) of 10k, 13.7k, 100k | +3 Extended; RT0603 10k, 18k, 24k go (−3) |
| Filters | `C_MID` 1 µF 50 V, `C_TOP` 4.7 µF 25 V | Basic |

About $2 per board in parts; Extended types 36 → 38, about $6 per order at 1–5 sets. 25 parts added, 3 removed.

## Open

- The REF3425's solder-heat shift is an allowance here (§8.1 of the English sheet was not read).
- The presence thresholds' temperature widening (BSS84 0.6–2.3 V, 2N7002DW 0.7 V hot) is ours; it moves only the
  presence level, which the 12S/13S cutoff backs up.
- The bench must check every band (test-board S3, BRINGUP).
