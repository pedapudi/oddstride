# Upper-pack guard protection, 2026-12-10

The core reads the lower pack through a divider and the upper pack by measuring the difference between battery
positive and the middle wire. The guard must trip between 12.500 V and 12.9165 V per 5S pack over −40 to 85 °C
and the P59 resistor life allowance. The guard supply may be off when the battery is connected. The middle
wire can stay live after the protected battery rail disappears. [P59 and P62](../../../pdn/DECISIONS.md),
[adapter wiring](../../../CONTRACT.md)

## The supply switch tolerates the full input clamp

With the master off, two 100 kΩ resistors connect the switch drain to the protected battery rail. The original
60 V 2N7002 had 81.37 V of prospective drain stress in the P08 plug-in calculation. Replaying the 82.2 V
protected-rail peak gives 81.65 V in the fitted circuit model. The fitted and revised switches see 96.76 V and
96.71 V respectively on the separate 96.8 V clamp pulse. The revised switch is the 160 V MMBT5551 already on the
board. Its base receives current through 100 kΩ, and a 47 kΩ base-to-emitter resistor diverts collector-base
leakage. The resistor pair and transistor are Basic parts. [Original spot checks](../../../pdn/TOP-GUARD-VERIFY-2026-12-10.md),
[CJ MMBT5551 Rev. C p. 1](https://datasheet.lcsc.com/datasheet/pdf/fbe794687e874b67878cb4333bd9a287.pdf)

At a cold 5.3 V enable, the drive resistor supplies approximately 44 µA, including the current through the
47 kΩ shunt. With 0.8 V across the shunt, about 26 µA remains to drive the transistor. The collector sinks
about 0.24 mA at 25 V and 0.96 mA at the 96.8 V peak. The saturated driver holds its collector below 0.10 V
in the clamp simulation. Even treating the 100 kΩ as connected straight to ground, the loaded enable is
6.05 V at a 28 V battery. The computer converter sees 1.74 V against its 1.50 V design floor. The master hold
transistor's forced gain is 20.59 against the design limit of 24. The existing 100 kΩ PNP driver resistor
dissipates less than 36 mW continuously and sees up to about 96 V during the pulse, within the maker's 150 V
short-time overload test. [Master checks](../../../pdn/verify.py),
[UNI-ROYAL 0603WAF V.3 pp. 5–6](https://datasheet.lcsc.com/szlcsc/Uniroyal-Elec-0603WAF2200T5E_C22962.pdf)

CJ specifies 50 nA maximum collector-base leakage at 120 V and 25 °C. The hot screen applies the P62 depletion
generation estimate of 51 times that figure at 85 °C, with no credit for operation below 120 V. The 47 kΩ
shunt in parallel with the 100 kΩ feed and the 22 kΩ master pull-down keeps the base below 0.10 V at that
2.55 µA corner. The same current drops at most 0.27 V in the PNP's base pull-up. The leakage multiplier is an
engineering estimate because the fitted transistor datasheet specifies leakage at 25 °C. The decks inject the
full 2.55 µA independently of the transistor model. A plug-in pulse can turn the PNP on briefly through its
junction capacitance. The guard supply stays below its own limit and the master remains off. [CJ MMBT5551 Rev. C p. 1](https://datasheet.lcsc.com/datasheet/pdf/fbe794687e874b67878cb4333bd9a287.pdf)

## The input clamp preserves the two pack thresholds

A middle wire touching battery positive on the board side of the adapter resistor can drive the amplifier
input up to the full battery voltage. The amplifier accepts at most 40 V at either input. The 39 kΩ input
resistor and TVS2700DRVR limit the simulated positive input to 35.1 V at the 96.8 V battery clamp.
The cases include a middle-wire contact first closing on pack positive during the peak and a short already
in place as the pack voltage rises. The resistor limits total input feed to 2.58 mA even with zero volts at
the input. Once the clamp reaches standoff, the 96.8 V event drives less than 1.86 mA. The TVS permits
12 mA continuous breakdown current, and the 58.8 V steady fault draws less than 0.85 mA. The 27 V standoff exceeds
the 21.1 V maximum normal midpoint. TI specifies 450 nA maximum leakage at 27 V and 85 °C.
[TI TVS2700 SLVSED6A §§7.1 and 7.6](https://www.ti.com/lit/ds/symlink/tvs2700.pdf),
[TI LM358B SLOS068AB §§5.1 and 7.3.4](https://www.ti.com/lit/ds/symlink/lm358.pdf)

A reversed 5S lead can drive the pin below −0.3 V. Even if the TVS carries none of the current, 21 V divided
by the minimum 37.58 kΩ input resistor gives 0.56 mA. The LM358B datasheet §7.3.4 specifies a 1 mA limit for
negative inputs. The output phase is undefined while the wire is reversed. The scalar pin audit reports the
−0.3 V table limit and keeps that row visible. The board's pin acceptance record applies the current limit
from the detailed device description. The −21 V source represents one 5S pack, including the case of a middle
wire that stays referenced to board ground after the main power connection opens. [TI SLOS068AB §§5.1 and 7.3.4](https://www.ti.com/lit/ds/symlink/lm358.pdf),
[pin acceptance](../../../reviews/pcbcheck/accepted.csv)

The lower divider trip comes from the 2.5 V reference plus comparator offset and source current. The adapter
resistor raises the pack-terminal trip by its drop under the loaded divider and clamp current. The upper
stage drops the sense-resistor current across the 70 kΩ feed. The amplifier offset, the two input bias currents
and both clamp leakages modify that drop. The 450 nA input clamp moves the upper trip down by at most
18.7 mV through the input and adapter resistors together. The 80 nA gate catch diode moves it up by at most
5.6 mV through the 70 kΩ leg. The bounds retain an additional 10 nA allowance for MOSFET gate leakage.

| Circuit | Lower 5S trip | Upper 5S trip | Two-wire 10S stand-in |
| --- | ---: | ---: | ---: |
| Previous fitted circuit, recalculated | 12.588–12.836 V | 12.540–12.873 V | 25.194–25.903 V |
| Revised circuit | 12.588–12.837 V | 12.519–12.880 V | 25.152–25.917 V |
| Required by P62 | 12.500–12.9165 V | 12.500–12.9165 V | At least 25.000 V |

The calculation treats comparator offset and bias as independent even on the lower divider. Their combined
effect explains most of the difference from the prior report's 12.598–12.827 V lower window. The stand-in uses
its own loaded divider impedance. Its upper trip stays below the INA237's 25.932 V low corner at the existing
2.61 V/cell firmware setting. The two nominal filter time constants remain approximately 40 and 64 ms.
The shortest stacked time constant is 24.56 ms against 20.5 ms required. [Corner calculation](../../../pdn/top_guard_limits.py),
[computed results](corners.json), [Nexperia BAV199 1 April 2023 Table 7](https://assets.nexperia.com/documents/data-sheet/BAV199.pdf)

## The clamps carry the stored charge when the rail falls

- **Main plug opened under load.** The 220 µF protected-rail polymer supplies the load after the ideal diode
  stops receiving battery current. A 100 A short-duration operating load and 176 µF minimum capacitance give
  a conservative initial fall of 0.57 V/µs. Holding that slope to zero drops 42 V in 74 µs. In the board,
  undervoltage disconnects the motor load and the fitted damper and ceramic bank can slow the fall.
- **Protected rail shorted at the board.** The nearby ceramics can discharge before the bulk capacitor and
  battery current respond through their loop inductance. A low-capacitance estimate of 5.75 µF from the four
  4.7 µF ceramics and a 5 nH short loop give a quarter-cycle of 0.27 µs. The LC peak rate
  (V/sqrt{LC}) is approximately 248 V/µs at 42 V and 347 V/µs at 58.8 V. The decks use 250 and 350 V/µs
  over the entire fall. The 5 nH is a local millimetre-scale loop estimate, and the sustained linear fall is
  faster than the first part of the LC trajectory. A protected-rail short is on the battery side of the motor
  hot-swap switch.
- **Master switched off.** The pack still drives VBAT_PROT through the input ideal diode. The guard supply
  feed switches off as the amplifier supply capacitor discharges. The case exercises this difference between
  supply capacitor voltage and follower bias without imposing a battery-rail fall.

The original 2 ms screen found reverse base-emitter demand on the follower and excessive positive gate-source
voltage on the sense MOSFET. The result depends on how much current the amplifier draws while its supply
falls, so the exact peaks vary with the model. The faster fall also leaves the PNP supply switch's base
momentarily above its emitter. The revised board puts a 1N4148WS across each transistor's base and emitter. The largest modeled reverse base-emitter voltages are 0.87 V on the follower and 0.86 V on the PNP, against 6 V and 5 V.
A third 1N4148WS in the follower's collector feed blocks the supply capacitor from dumping through the
forward collector-base junction into a hard short. Without isolation, forcing 0.126 µF to follow a
250 V/µs edge could demand more than 30 A. With isolation, the remaining reverse pulse is junction
displacement charge. At 2 pF and 58.8 V that charge is below 0.12 nC. Plug-in forward current in the
collector diode is below 0.46 A in the simulations. The part rates 2 A at 1 µs and 1 A at 1 s. [CJ
1N4148WS Rev. A pp. 1–2](https://datasheet.lcsc.com/datasheet/pdf/460cf88f750c4519b4ed435068ee729e.pdf),
[original 2 ms result](../../../pdn/TOP-GUARD-VERIFY-2026-12-10.md)

One junction of the BAV199 shunts positive gate-source voltage on the LBSS84. Its published 80 nA hot leakage
bound preserves the upper trip. A 10 kΩ resistor limits source or sink current at the amplifier output to
less than 3.6 mA even when the gate and the output start at opposite ends of the supply. For negative
gate-source voltage, an 18 V magnitude would put the MOSFET source at 18 V or higher with the drain filter
at 16 V or lower. At that gate drive the channel can sink the divider feed and pull its source down.
At 25 °C the maker specifies at most 10 Ω on-resistance with only 5 V of gate drive. Even a factor-of-two
increase permits 100 mA at 2 V drain-source and covers the divider and the small capacitive current as the
gate falls through 10 kΩ. The fast decks force both amplifier output states and a falling gate. Across the cases, gate-source voltage stays between −9.65 and +0.82 V against ±20 V.
[Nexperia BAV199 Table 7](https://assets.nexperia.com/documents/data-sheet/BAV199.pdf),
[LRC LBSS84LT1G Rev. A pp. 1–3](https://datasheet.lcsc.com/datasheet/pdf/2fce21cac7574851b15aa3a06ace5caa.pdf)

## The 30 V clamp keeps the feedback input within range

The 47 kΩ supply feed can deliver less than 2 mA at the 30 V zener's upper knee even with 96.8 V on the input.
The 31.5 V maximum bin, 29.4 mV/K temperature coefficient and resistor-limited heat give 33.81 V at the
follower base. That bound precedes the base-emitter drop and is below the amplifier's recommended 36 V
ceiling. With the gate at 33.81 V, a 39 V feedback node has more than 5 V of gate drive against less than
0.83 mA from the 70 kΩ feed. The conducting MOSFET therefore holds the feedback node below 39 V, under
the 40 V input limit. [R+O BZT52C series Rev. 2.1 pp. 1–3](https://datasheet.lcsc.com/datasheet/pdf/02a7f2c734d5d8407bcaa05ee2a504ab.pdf),
[SLOS068AB §§5.1, 5.5 and 7.3.4](https://www.ti.com/lit/ds/symlink/lm358.pdf)

At 25 V total, the cold simulation gives 23.79 V of amplifier supply for a roughly 12.45 V board midpoint
and a 14.45 V supply requirement. At 33.5 V total with a 21 V lower pack, it gives at least 2.81 V of
common-mode margin above the required two volts. The latter is the limiting valid midpoint case. A base
voltage near 23.9 V leaves approximately 170 µA to feed the zener after follower base current at that
condition. The cold model uses the lower zener bin shifted down by the published temperature coefficient.
The maker gives impedance at 0.5 mA and a typical knee curve, so the exact voltage at the smaller current
remains a model estimate. The already-recorded 10S backstop soft corner for a deeply discharged upper pack
remains in [verify.py](../../../pdn/verify.py).

The guard reaches valid input common mode within 66 µs of cold enable in the startup envelope. The model
gives the two LM358B channels their combined maximum 1.6 mA load and uses both the cold low and hot high
zener bins. The powered-loop decks exercise the guard with TI's amplifier model. With a settled 42 V input,
a 1 ms drop to 32 V and a retained 21 V midpoint, the upper comparator crosses its threshold in
109–115 ms across temperature. The 10 kΩ gate resistor works inside the amplifier feedback loop and adds no
DC threshold shift. Before the comparator supply reaches valid common mode, the model holds its fault
output low. Charged sense filters can temporarily read healthy after a master-on command on a weak pack.
The existing P31 permit sequence keeps the motors inhibited pending supervisor checks. The startup envelope
does not establish the comparator's exact output during its supply ramp. [P31](../../../pdn/DECISIONS.md)

## Models, placement and release evidence

The primary models are TI LM358B SLOM472C and onsemi's MMBT5401LT1, MMBT5551LT1 and 1N4148WT family models.
The gate diode uses the Diodes BAV199 model. The room-temperature maker models and the hot leakage limits
serve different purposes. Current and voltage bounds above use the fitted parts' specifications. The
positive-input protection uses a datasheet-based diode model because TI distributes the TVS2700 PSpice and
TINA models encrypted. The shallow BSS84 model is checked against its channel resistance and has no
avalanche action. Gate-envelope cases bound stress when amplifier phase or output is undefined. The
transient results are available with their solver settings. [TI SLOM472C](https://www.ti.com/lit/zip/slom472),
[Diodes BAV199 SPICE model](https://www.diodes.com/spice/download/1519/BAV199.spice.txt),
[results](results.json)

| Model | SHA-256 |
| --- | --- |
| TI LM358B | `fe8f4aa3ce85692504cc95d50373828b20c7d42fa15aed644b5c13f1576575bb` |
| onsemi MMBT5401LT1 | `50770a74b8f840a6e7d9ae47bc09364e5c9db2e72f3487a3784ff9800e2271fd` |
| onsemi MMBT5551LT1 | `6c2ecc752bccb8ef92bfdd75836d340d2f50586da74e4550f1ac58316ebd7c42` |
| onsemi 1N4148WT | `f96cb71a2bb9de8848f4069cd9f14754b5182ffb39a5c4f05a25d5113784e68c` |
| Diodes BAV199 | `02fa139632be8876485863198d61fd3dddc077c9732c8d6565dd425709165ff8` |

The electrical simulation has no footprint or copper model. KiCad checks parity and geometry after the
four guard changes. The five copper field solves use the adopted board. The top, bottom and isometric
renders show that all new parts fit on the assembly side and preserve the nearby power-bank pads and
silkscreen. The WSON land and stencil use TI DRV0006A drawing 4222173/D. Vias sit outside its solderable
pads. The three new rotation rows are based on the assembler's EasyEDA pad models. The coordinator still
needs the order-gate polarity proof for the symmetric 30 V zener and WSON. [Board script](../../../layout/pdn/top_guard.py),
[guard render](../../../layout/pdn/renders/top-guard/guard-detail.png)

A meter check at bring-up can confirm that the middle-wire voltage is positive and between the two pack
terminals before the harness is connected. A second static check can confirm that the guard supply is
above the live midpoint by at least 2 V when powered. The saved analysis covers the capacitor discharge
edges and the plug-in pulse.

## Parts and release review, 2026-12-10

The live JLC parts search provides both the library type and the Preferred flag. The part-detail record can omit
the flag. The five-set quantities below include JLC's fixed attrition allowance and minimum placement quantity.

| Fitted part | Live JLC class | In stock | Needed for five core boards |
| --- | --- | ---: | ---: |
| [C523797 TVS2700DRVR](https://jlcpcb.com/partdetail/TexasInstruments-TVS2700DRVR/C523797) | Extended | 4,231 | 5 |
| [C40919 BAV199,215](https://jlcpcb.com/partdetail/Nexperia-BAV199215/C40919) | Extended | 35,686 | 9 |
| [C19077418 BZT52C30](https://jlcpcb.com/partdetail/hongjiacheng-BZT52C30/C19077418) | Preferred Extended | 224,154 | 15 |

- **Input clamp.** At 21.1 V working voltage the input clamp can draw about 0.92 µA at most before the lowest
  upper trip falls below 12.500 V. It must carry 2 mA continuously during a wiring fault, with the amplifier pin
  below 40 V. The Preferred H24VL10B quotes 0.2 µA at
  25 °C only. The Preferred SMF24A quotes 1 µA even at 25 °C. The fitted supply zener likewise gives a 25 °C
  leakage bound. The Basic TVS entries inspected have standoff below 21.1 V. The previously checked TVS2200DRVR
  (C523793, Extended, 2,875 in stock) remains a same-land alternate with a 0.40 µA hot guarantee. The
  TVS2700 meets both limits, has greater stock and costs $0.5773 per part at these quantities. The TVS2200
  costs $3.2086 per part and JLC requires at least five even on a two-board run.
  [TI TVS2200 §§7.1, 7.6](https://www.ti.com/lit/ds/symlink/tvs2200.pdf),
  [JLC C523793](https://jlcpcb.com/partdetail/TexasInstruments-TVS2200DRVR/C523793),
  [R+O H24VL10B p. 2](https://pdf.elecfans.com/p/11013416.html),
  [JLC SMF24A](https://jlcpcb.com/partdetail/C19077514),
  [TI TVS2700 §§7.1, 7.6](https://www.ti.com/lit/ds/symlink/tvs2700.pdf),
  [JLC C523797](https://jlcpcb.com/partdetail/TexasInstruments-TVS2700DRVR/C523797)
- **Gate clamp.** The 2.61 V/cell stand-in setting leaves about 0.19 µA for the diode after the MOSFET's 10 nA
  allowance. Nexperia limits BAV199 leakage to 80 nA at 75 V and 150 °C. The gate uses one junction. Each
  on-board Basic CJ 1N4148WS has a 25 °C limit and a typical hot curve. Two in series carry the same leakage
  current and add their forward drops. The Preferred R+O BAS416 also lacks a guaranteed hot limit. The single
  Nexperia BAS116,215 has suitable hot leakage but remains Extended and uses a different pin assignment.
  The Nexperia BAV199,235 (C549304, Extended, 1,751 in stock) provides a second reel code for the same
  SOT-23 device if required. Confirm that reel code's JLC placement before substituting it.
  [Nexperia BAV199 Tables 5 and 7](https://assets.nexperia.com/documents/data-sheet/BAV199.pdf),
  [CJ C2128 pp. 1–2](https://datasheet.lcsc.com/lcsc/1810101110_Changjiang-Electronics-Tech--CJ-1N4148WS_C2128.pdf),
  [R+O BAS416 limits](https://whatic.io/parts/bas416/),
  [Nexperia BAS116](https://assets.nexperia.com/documents/data-sheet/BAS116.pdf),
  [JLC C549304](https://jlcpcb.com/partdetail/Nexperia-BAV199235/C549304)
- **Supply clamp.** Keep the 30 V Preferred part on the existing SOD-123 land. The former C19077419 33 V
  zener is also Preferred and leaves less hot margin. The 30 V part gives 33.81 V at the hot base corner and
  2.81 V of extra common-mode headroom at the cold valid midpoint. Two already-used 15 V C19077482 SMA
  zeners need two larger lands and specify their voltage limits at 17 mA. Their series voltage in the
  170 µA cold knee lacks the evidence needed to qualify the swap. The Basic search found no equivalent 30 V
  part. [R+O BZT52C series Rev. 2.1](https://datasheet.lcsc.com/datasheet/pdf/02a7f2c734d5d8407bcaa05ee2a504ab.pdf),
  [JLC C19077482](https://jlcpcb.com/partdetail/C19077482)

JLC's exact CPL check shows BAV199 at 180° by its asymmetric three-pad geometry. GND and IN distinguish
the two pad rows and prove 90° on each TI TVS. The zener's K and A labels prove 0°. TI drawing 4222173/D, TVS2700 SLVSED6A
PDF p. 20, matches all seven DRV0006A lands to 0.000 mm. [Orientation audit](../../../reviews/readiness/data/orientation.csv),
[footprint audit](../../../reviews/readiness/FOOTPRINT-AUDIT.csv)

| Robot sets | Core boards assembled | Added parts | Added Economic order cost | Added cost per assembled core |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 2 | $1.51 | $7.72 | $3.86 |
| 2 | 2 | $1.51 | $7.72 | $3.86 |
| 5 | 5 | $3.49 | $9.80 | $1.96 |

The P53 core uses 1 oz copper throughout with ENIG and Economic assembly. The estimate counts two
chargeable Extended types at $3.07 each, plus 22 SMT joints a board at $0.0016 each. It compares the
archived and current core BOMs at the same prices. The same orders with TVS2200 would add $22.61, $22.61
and $22.96. Breakout6 BOM and CPL are byte-identical to their previous exports, so the breakout adds no
cost. [JLC public assembly rates](https://jlcpcb.com/help/article/pcb-assembly-price),
[P53](../../../pdn/DECISIONS.md)

All 85 ngspice cases passed the checks for the revised part. The worst input was 35.032 V when the middle
contact touched pack positive during the 96.8 V clamp pulse with the master off. Both `fab.py` checks passed
on the released board files. The core CPL adds eight placements and the BOM changes three existing
selections. Every existing core CPL entry matches the pre-P64 export. [Saved cases](results.json)
