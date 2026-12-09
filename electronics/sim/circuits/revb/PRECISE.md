# Core rev B: precise undervoltage guards (design note)

Owner, 2026-12-09: "stop being so resistant to changing the PCBs. make the voltage check more precise on the core
board. cutting off too early means the robot runtime suffers."

Goal: firmware sets the main cutoff (the INA237's BUVL) anywhere from 2.6 to 2.8 V per cell with no board change.
Every analog guard must trip at or above 2.5 V per cell and below the main cutoff's lowest reading on balanced
packs. With the main cutoff at 2.6 V per cell (INA237 ±(0.6 % + 11 mV), SBOSA20A p.5: 25.83–26.17 V on 10S), each
guard's whole band must lie within 12.50–12.92 V per 5S pack and 25.00–25.83 V on 10S. The band runs from −20 °C to
85 °C and includes component life, on the stability basis of P59. The −40 °C case is kept for fail-safe behaviour.

This note gives the chosen design and the bands it reaches. The figures here are from the closed form; `pdn/verify.py`
and `revb.py` hold the final numbers.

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
- **Resistors.** Every resistor that sets a guard becomes Vishay TNPW0603 e3, 0.1 %, 25 ppm/K. Each is ±0.33 % on the
  stability basis: 0.1 % tolerance, 25 ppm/K over 65 K, soldering heat ±0.02 %, and endurance ±0.05 % for 1000 h at
  70 °C in the general mode (TNPW e3, doc 28758, rev. 10-Apr-2026, pp.1 and 12–13). Ten of these values are well
  stocked at LCSC, from about 1,000 to 79,000 parts.
- **Whole-pack chain** (`U_CMP_A` half 1, through the E-stop loop). `R_LOOP_1` and `R_LOOP_2` are TNPW 10k,
  `R_LOOP_WET` TNPW 10.1k, `R_UV_SER` TNPW 16.9k (was 18k), `R_UV_BOT` TNPW 10k and `R_UV_14S` TNPW 23.2k (was 24k).
  The band includes the loop zener's leakage, an allowance of 0 to 5 µA (1SMA4744A: 5 µA at 11.4 V).
  - 10S: about 25.0–25.7 V.
  - 13S: about 32.6–33.5 V.
  - 14S is unchanged at about 40–42 V, or 2.9–3.0 V per cell. H6 needs the 14S start level above a full 10S pair
    (42 V), and the chain's start/run ratio of 1.045 then sets the running level, as today.
  - 12S shares the 13S leg, so this chain stops a 12S pack at about 2.71–2.79 V per cell, as today.
- **Lower pack.** `R_MID_T` TNPW 205k and `R_MID_B` TNPW 50.5k feed `U_CMP_MID` half 1. The total is 255.5k, so the
  adapter's 1 kΩ shifts the reading by 0.39 % (it was 0.8 %). The band is about 12.59–12.81 V.
- **Upper pack: an op-amp level shifter in place of the NPN/PNP pair.**
  - The parts: an LM358BIDR (C1850238, 48,984 in stock), a P-MOSFET `Q_TOP` (LBSS84LT1G, C8492, Preferred), `R_TOP_E`
    TNPW 49.9k from VBAT_PROT to the source, and `R_TOP_L` TNPW 9.76k as the drain load.
  - How it works: the op-amp holds the source at the middle wire, so the current is (VBAT − MID)/`R_TOP_E` with no α
    and no VBE term. The op-amp's input is high impedance (±50 nA), so the middle wire carries no extra load.
  - Error terms: the op-amp's offset is ±4 mV (TI SLOS068 §6.5), 0.03 % of the threshold. The ratio contributes
    ±0.67 %, the reference ±0.15 % and the comparator ±0.16 %.
  - Op-amp supply: an MMBT5551 follower (the board's `Q_TOPN` part, Basic) with a BZT52C33 zener (Preferred) at its
    base, fed by 100k from VBAT_PROT. The supply is about VBAT − 4 V and is held at or below 34 V. The LM358B
    accepts 36 V. Its inputs take 40 V whatever the supply (§6.1), so the middle wire is safe when the main lead is
    out.
  - The band is about 12.56–12.87 V.
  - The NPN buffer, the three 1N4148W clamps and the bias and trim resistors go: `Q_TOPN`, `D_TOP`, `D_TOPB`,
    `D_TOPC`, `R_TOP_BIAS` and `R_TOP_E2`.
- **The upper comparator pulls FAULT_N directly** (`U_CMP_MID` pin 7 moves from MID_OK to FAULT_N). With the level
  shifter the upper stage reads weak only when a real middle wire (or stand-in) is present: without one the
  op-amp turns `Q_TOP` fully on and TOP_SNS sits at 0.16 × VBAT, at least 4.9 V. So a weak upper pack now stops
  the motors at once instead of switching to the 13S level, which a 10S pair above 32.6 V would not reach.
- **Two-wire 10S stand-in.** 49.9k over 61.9k, 0.1 % thin film. That makes the halves equal under the board's 255.5k
  load, so such a battery stops at about 25.2–25.8 V. CONTRACT.md changes, and stand-ins already built must be
  rebuilt.

Lowest main cutoff supported: about 2.6 V per cell on 10S. The highest guard is the whole-pack chain, about
25.7 V; the INA237's lowest reading must stay above that, so the cutoff must be at least 2.59 V per cell. On 13S the
limit is about 2.59 V per cell. 12S and 14S stay limited by the chain's shared or start-limited legs, as before.
Those are recorded as soft items.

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
reach any of them. The filters stay at 20.5 ms or more: `C_UV_FILT`, `C_MID` (2.2 µF with 40.5 kΩ) and `C_TOP`
(10 µF with 9.76 kΩ).

## Parts and cost

| Change | Parts | Fee classes |
|---|---|---|
| Added | REF3425 (≈$0.9), LM358BIDR (≈$0.08), LBSS84LT1G, BZT52C33, one MMBT5551 kept as the supply follower, two 100 nF capacitors, 100k zener feed, 10k op-amp input | REF3425 and LM358B are Extended (+2 types). BSS84 and BZT52C33 are Preferred. The rest are Basic. |
| Resistors to TNPW0603 0.1 % | `R_LOOP_1`, `R_LOOP_2`, `R_LOOP_WET`, `R_UV_SER`, `R_UV_BOT`, `R_UV_14S`, `R_MID_T`, `R_MID_B`, `R_TOP_E`, `R_TOP_L` | 8 TNPW values (+8 Extended types). RT0603 18k and 24k leave the board (−2). |
| Removed | `R_REF`, `Q_TOPN` (its role moves to the follower), `D_TOP`, `D_TOPB`, `D_TOPC`, `R_TOP_BIAS`, `R_TOP_E2` | Basic |

The added cost is about $1.5 in parts per board and about 8 Extended types net, roughly $24 per order at about $3
each. At 1–5 sets the fees dominate. The piece count is about even: 8 parts added and 6 removed.

## Open, carried into the work

- **A weak lower pack with a near-full upper pack.** The upper pack is fixed above. A weak lower pack still works
  through MID_OK, because a missing middle wire also reads 0 V there: it switches MODE14, and the chain then cuts at
  the 13S level (32.6–33.5 V). If the upper pack holds more than about 20 V (4.0 V per cell) at that moment, the lower
  pack can fall below 2.5 V before the chain stops it. That needs a full pack paired with an empty one. The case
  existed before this change (P60 lowered the 13S leg). The fix is firmware: it knows the battery is a pair from
  boot, and it disarms if MID_OK falls. A hardware fix needs another comparator, and that choice is the owner's.
- The REF3425's solder-heat shift is an allowance here (§8.1 of the English sheet was not read).
- The bench must check every band (test-board S3, BRINGUP).
