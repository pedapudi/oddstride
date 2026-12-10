# Computer power board changes

D81 replaces the isolated supply with a 100 V synchronous buck, an independent high-side overvoltage disconnect and a power-off high-impedance I²C translator. J_LINK retained its pinout until D102 (2026-12-06), which replaced it with J_LINK_PWR and J_LINK_SIG. Five ground contacts connect the board return to the motor-core star point. AUX_EN enables the buck and the output switch. Since 2026-12-07 the board feeds two outlets, the logic outlet and 12V EXT, from one 150 W supply.

The prior isolated design is recorded in [the archived changes](superseded/changes-isolated.md). The active design calculations and layout status are in [layout notes](../layout/pdn2/NOTES.md).

## 2026-12-10 · Clamp the core 5 V link at the pdn2 connector

P47 fits `D_LINK_CLAMP`, an ST SM6T12A, on the component side behind `J_LINK_SIG`. Its cathode branches from pin 5 on a 0.60 mm trace, and its anode reaches the ground planes through two nearby vias. A welded core LM5017 high-side switch can drive that link from a 58.8 V pack through two parallel branches of two 100 Ω resistors each. The coordinator accepted the existing resistors as the sacrificial disconnect for this fault on 2026-12-10. [Owner decision P47](DECISIONS.md#board-2-computer-power-decisions) · [Fault review](../reviews/readiness/NETS-FILL-2026-12-10.md#single-part-failures)

| Path from `+5V_LINK` on pdn2 | Governing limit |
| --- | --- |
| `J_LINK_SIG` pin 5 | JST GH working rating 50 V. [JST GH drawing p. 1](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf) |
| `R_PROT_FEED` (10 Ω) to `PROT_5V`, then `R_CUT_REF` (1.2 kΩ) and `R_OVP_INP_PU` (10 kΩ) | Each 0603 resistor has a 75 V working-voltage ceiling and 0.10 W dissipation at 70 °C, with derating above 70 °C. At 13.9 V, the 1.2 kΩ resistor can briefly dissipate about 0.11 W during the accepted clearing interval. [UNI-ROYAL V.3, 2019-02-12 pp. 3, 5–6](https://datasheet.lcsc.com/lcsc/2206010130_UNI-ROYAL-Uniroyal-Elec-0603WAF1000T5E_C22775.pdf) |
| `C_OV_CMP` and `U_OV_CMP` on `PROT_5V` | Capacitor rated 50 V. LM2903B supply absolute maximum 38 V. [Yageo CC0603KRX7R9BB104, 2023-10-23 p. 1](https://docs.rs-online.com/2c5d/A700000010199210.pdf) · [TI SLCS005AH §5.1](https://www.ti.com/lit/ds/symlink/lm2903b.pdf) |
| `U_CUT_REF` through `R_CUT_REF` | LM4040-N reverse current 20 mA absolute maximum and 15 mA recommended. At 13.9 V, the feed is below 10 mA at the resistor and reference tolerances. [TI SNOS633N §§5.1, 5.3](https://www.ti.com/lit/ds/symlink/lm4040-n.pdf) |
| `U_OVP` pin 3 through `R_OVP_INP_PU` | TPS48111-Q1 INP is limited to 20 V absolute maximum. This sets the link's voltage ceiling when the comparator output is open. [TI SLUSEE5E §6.1](https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf) |
| `Q_I2C_SDA` and `Q_I2C_SCL` drains through the core's 4.7 kΩ bus pull-ups to `+5V_LINK` | BSS138 has 50 V drain-to-source and ±20 V gate-to-source limits. The gates and sources are on the telemetry side. [R+O BSS138 rev. 2.1 p. 1](https://datasheet.lcsc.com/datasheet/pdf/514e3e5ec4f4cdec2b1076b59af25652.pdf) |

P63 sets the lower bound on standoff at 5.65 V. The TPS48111-Q1 INP sets the upper bound on fault clamping at 20 V. The SM6T12A has a 10.2 V standoff, 1 µA maximum leakage there at 85 °C, and 11.4–12.6 V breakdown at 1 mA. The diode adds at most 0.104 mV of normal droop through the core feed at its high resistance corner. With both bus pull-ups low, the comparator's 4.15 V design floor corresponds to about 4.67 V at the source, below the 4.73 V P63 minimum. The divider uses the regulated 2.5 V reference. The diode adds only a few nF on the 100 nF bypass scale, or less than 1 µs on a 104 Ω startup time constant using a 5 nF estimate. The maker's 10/1000 µs dynamic-resistance formula gives a 13.9 V screening value at up to 0.61 A and 150 °C junction temperature. JLC listed 4,845 units of C133698 on 2026-12-10. The part is Extended and adds $3.07 per type on Economic assembly. [Core P63](../pdn/DECISIONS.md) · [ST DS0684 rev. 15 pp. 3–5](https://www.st.com/resource/en/datasheet/sm6t12a.pdf) · [JLC C133698](https://jlcpcb.com/partdetail/C133698) · [Assembly fees](https://jlcpcb.com/help/article/pcb-assembly-price)

At 58.8 V, a 13.9 V clamp puts about 5.0 W in each 100 Ω resistor, or 0.50 J in 100 ms. A shorted clamp raises this to 8.64 W and 0.86 J in 100 ms. At the 28 V low end, a 13.9 V clamp gives about 0.50 W per resistor. One open resistor disconnects its branch and leaves the other branch under the same voltage stress. The coordinator expects the 1.6 × 0.8 mm, 0.10 W thick-film chips to open in milliseconds to seconds at the high-pack 50–90× overload. The chips have little fuel, and the coordinator accepted local board charring as the expected worst result of this rare weld. The core's 20 A auxiliary fuse sees less than 0.61 A from the link fault. The TVS can dissipate about 6.5 W in avalanche at the worst resistance corner. The coordinator accepted the SMB diode surviving until the feed opens or failing short. ST rates it for 600 W on a 10/1000 µs waveform at 25 °C and lists short as the typical overstress failure. Clearing time and flame behavior are engineering judgments. [UNI-ROYAL V.3 pp. 3, 5–6](https://datasheet.lcsc.com/lcsc/2206010130_UNI-ROYAL-Uniroyal-Elec-0603WAF1000T5E_C22775.pdf) · [ST DS0684 rev. 15 pp. 1–5](https://www.st.com/resource/en/datasheet/sm6t12a.pdf)

KiCad DRC found zero errors, unconnected items or schematic mismatches. The anode vias are 1.4 mm from the pad center. The land uses ST's 1.62 × 2.07 mm pads on a 4.22 mm pitch. JLC's diode pin labels prove the placement polarity. The regenerated BOM and CPL each add only `D_LINK_CLAMP`. The previous PCB is archived in `tools/out/pdn2/superseded/before-pdn2-link-clamp/`. [ST DS0684 rev. 15 p. 7](https://www.st.com/resource/en/datasheet/sm6t12a.pdf#page=7)

## 2026-12-10 · The input dampers carry the pack insertion pulse

- `R_BUCK_DAMP_1` and `R_BUCK_DAMP_2` use Vishay WSL2512R2200FEA (C844292), 0.22 Ω ±1% each. The 0.44 Ω series resistance damps the battery lead inductance and reservoir capacitance as specified in P35. The 0.94 W rating at 70 °C includes the value derating. At 150 W full service, each damper dissipates 0.50 W. Treating the mounted model's 105.2 °C board maximum as the ambient for the datasheet derating curve gives a 0.61 W limit. [P35](DECISIONS.md) · [Mounted thermal solve](../layout/pdn2/heatsink/thermal.json) · [Vishay 30100 rev. 20-Nov-2026 pp. 1–3](https://www.vishay.com/docs/30100/wsl.pdf)
- The extended P08 model gives 128.5 A at the high corner, or 3.63 kW peak and 0.235 J per damper. With 20% margin the design pulse is 4.36 kW and 0.282 J. The maker's WSL2512 single-pulse curve at 0.22 Ω and 125 °C gives 0.659 J, or 6.59 kW for 100 µs. A 100 µs rectangle at the design peak would deposit 0.436 J. Vishay applies the single-pulse curve to events spaced far enough apart for the resistor to cool. The curve qualifies isolated pack insertions, and it gives no lifetime cycle count for a rapid pulse train. [P08 extension](../reviews/readiness/NETS-FILL-2026-12-10.md#battery-insertion-and-fast-rail-loss) · [Vishay pulse calculator, linked from 30100 p. 3](https://www.vishay.com/en/resistors/power-metal-strip-calculator/) · [Vishay MS9702509-2401 pp. 1–2](https://www.vishay.com/docs/48516/_ms9702509-2401-vishaychecklistpulseload.pdf)
- The resistors keep their 2512 body positions and use Vishay's 1.65 × 3.68 mm lands with a 4.06 mm gap. The 0.35 mm series trace bends west and below the enlarged land on `R_BUCK_DAMP_1`. At 1.741 A in the field solve, the drop between the two resistors is 32.72 mV. KiCad DRC found zero errors, unconnected items or schematic mismatches. The assembly placement file is byte-identical and the BOM changes only the line for the two dampers. The prior board is in `tools/out/pdn2/superseded/before-pdn2-input-dampers/`. [Vishay 30100 rev. 20-Nov-2026 p. 2](https://www.vishay.com/docs/30100/wsl.pdf#page=2)
- JLC reported 9,711 in stock on 2026-12-10 and zero catalogue attrition, against ten fitted parts for five sets. The part is Extended. JLC lists $3.07 per type on Economic assembly, the same fee category as the outgoing part. [JLC catalogue](https://jlcpcb.com/partdetail/C844292) · [Assembly fees](https://jlcpcb.com/help/article/pcb-assembly-price)

## Neon pin review fixes (2026-12-09)

Risks R1-R5 from `reviews/neon-pinreview/REVIEW-pdn2.md`, each checked against TI's sheets before it was applied. All new parts are JLC Basic types already on this board or its sister boards. Script: `layout/pdn2/neon_fixes.py` (uses `boards_finish.add_parts` and `adopt`). The previous board is kept in `tools/out/pdn2/superseded/before-neon-fixes/`.

- **12V EXT waits for the output switch (R2).** C_USBC_EN goes from 10 nF to 10 µF (CL10A106KP8NNNC, C19702, 10 V X5R 0603, on the same land; the node sees 2.28 V at most).
  - Why: with 10 nF the TPS25982 enable crossed its 1.18-1.23 V rising threshold (SLVSEI3D 6.5) at +12V_SUP of about 6.5-6.8 V. After tD,ON the outlet conducted from about 7.2 V, with Q_OVP_FWD still 4.8 V from fully on and 10 ms of its ramp left. In startup the eFuse regulates at its limit (7.72 A at most) with no timer (7.3.3 note 1), so a short or heavy load on 12V EXT at power-up would put about 37 W for a 5 ms equivalent on one linear MOSFET, against 32.8 W of SOA at the 50.3 C bay ceiling by the design's own reading. P8 delays the logic outlet for the same reason; 12V EXT had no delay.
  - Now: the enable RC starts with the +12V_SUP rise and reaches 1.18 V no sooner than 66.5 ms (1.75 % resistors at the corner that raises the divided voltage, 12.28 V, capacitor at 50 % for bias, temperature and tolerance), against a 39.9 ms worst ramp (27.4 ms slow ramp plus the gate charge). Nominal about 146 ms. Releasing the soft-off or the thermal shed brings the outlet back about 0.15 s after ALERT releases.
  - R_TEMP_ALERT 1 kΩ (0603WAF1001T5E, C21190) goes between the TMP1075 ALERT pin (new net TEMP_ALERT) and USBC_EN. Without it ALERT would discharge 10 µF at about 40 mA; SBOS854F gives no output-current limit and specifies VOL only at 3 mA. The peak is now 2.30 mA, and the enable still falls to 0.53 V at most, under the eFuse's 1.08 V falling threshold. ALERT now pulls 12V EXT off about 10 ms after it asserts (9.5 ms time constant); the soft-off is asserted only after the computer's shutdown acknowledgement, so firmware needs no change beyond allowing that time.
  - Layout: R_TEMP_ALERT sits on the existing ALERT track at (29.5, 25.9), just east of U_BUCK_TEMP's courtyard. The track is cut at the resistor and keeps its route; the 30 mm run to the eFuse stays USBC_EN. The VBAT_AUX patch under C_BUCK_HF_6 gives up about 0.4 mm along its north edge.
- **TPS48111 CS+ through 100 Ω (R4).** R_OVP_SET 100 Ω (0603WAF1000T5E, C22775) from BUCK_RAW to U_OVP pin 18, new net OVP_CSP. SLUSEE5E Table 5-1: "Connect a 50 - 100 Ω resistor across CS+ to the external current sense resistor", with no exception for an unused sense input; tied straight to VS, the sense amplifier's loop cannot close and its sink current is set only by an unpublished internal limit. With 100 Ω it is bounded by the 200 µV offset, 2 µA, plus the rail drop between the tap and CS- over 100 Ω (tens of µA), which goes to the grounded IMON.
  - Layout: the resistor sits east of the pins between C_OVP_IN and C_OVP_BST; pin 18 reaches it by a 1.9 mm track, and its BUCK_RAW end joins the C_OVP_IN-to-C_RAW_3 track 2 mm north.
  - CS- (17) and ISCP (19) must stay at one potential. ISCP on CS- disables the short-circuit comparator (Table 5-1), but its threshold with no R_ISCP is only 464 Ω x 15.6 µA, about 7 mV (equation 11). The old stub joining pins 17-20 carried rail current: pin 17 had its own via (65.25, 47.7) to In2 and an In3 track to the BUCK_RAW pour at (65.25, 53.75), and pin 20 its tracks to C_OVP_IN, C_RAW_3 and R_OVP_OV_T's via. The field solve put up to 135 A/mm² in that 0.2 mm under-chip track. A first version of this edit cut pin 17 off pins 19 and 20 and would have left the plane drop between the two ends across CS- and ISCP; it was not kept. Now pin 17 joins pin 19 under the package, 0.33 mm clear of pin 18's inner end, and pin 17's via, In3 track and diagonal go. CS-, ISCP and VS meet BUCK_RAW only at pin 20's inner end, where the raw-rail tracks arrive, so the stub to pins 17 and 19 carries no current.
- **12V EXT clamp in SMA (R5, owner approved).** D_EXT_CLAMP B5819W (SOD-123, 9 A surge) becomes SS210 (C14996, D_SMA, 50 A surge), the part D_LOGIC_OUT already uses, so both outlets match. At the fast trip (210 % of the limit, 12.3-16.2 A, rising to about 20-25 A at the cut into a 1 µH lead) the clamp carries a triangle of about 12 µs. The larger die roughly halves its drop, but no Schottky of this size holds OUT at the TPS25982's -0.8 V minimum (SLVSEI3D 6.1) at 25 A, so the bring-up guide asks for the dip to be scoped.
  - Layout: no SMA land fits nearer the outlet than the old site. East of the eFuse, the free ground between the XT30 body, the H_MOUNT_2 copper keepout and C_USBC_DVDT is 3.9 x 4.9 mm; the SMA courtyard is 3.6 x 7.1 mm. The SMA takes the old site at (71.0, 28.45): cathode west, joined by a 1 mm track to the existing +12V_EXT feed via (70.99, 28.45), which now sits between the pads under the body. Two ground vias beside the anode join its return to the planes. The cathode still reaches the eFuse output by the 13 mm, 0.4 mm B.Cu feed it had before.
- **LM4040 tolerance 0.75 % (R3).** `verify.py` and `power_sequence.py` used 0.70 % for the LM4040A over -40 to 85 C; SNOS633N gives ±19 mV, 0.75 % (5.8 note). Recomputed: OV trip 12.89-14.02 V (was 14.01); LM2903B reference 2.146 V against its 2.15 V common-mode limit; LM5146 VCC 13.92 V in a held regulation fault against 14 V; battery UVLO re-enable at most 28.52 V, release at least 24.37 V. `switch_ratings.csv` rates the protected-rail parts at 14.02 V. The LM4040 grade I is rated to 85 C; the board runs past that only in the bay-ceiling corner (82.8 C modelled), where its drift moves the trip by a few mV. No part change.
- **I2C low level at the motor-core INA237 (R1).** `verify.py` now also holds the master-driven low against the INA237's fixed 0.4 V VIL (SBOSA20A 6.5): ESP32-S3 VOL scaled from 0.1 x VDD at 20 mA, plus the 0.15 V ground-shift allowance, plus the BSS138 channel at 10 Ω (estimate) gives 0.21 V. Lows that this board's TMP1075 drives can reach about 0.47 V at the INA237, but only while another device answers, when the INA237 is not addressed and SDA does not change while SCL is high. No board change. The logic board's `verify.py` (l.784-792) holds the same bus against the ESP32-S3 VIL only.
- **Bring-up guide** (`reviews/readiness/BRINGUP-pdn2.md`): unplug J_LINK_SIG when the logic board runs on USB with pdn2 unpowered (R6: the BSS138 body diodes divide the bus to about 2.25-2.5 V), and unplug the battery before J_LINK_SIG (R7: the LM5146 can sit in standby at up to 2 mA); new 12V EXT start and soft-off times; OV trip to 14.02 V; the outlet spike check.

Checks:
- KiCad DRC with schematic parity: 0 errors, 0 unconnected, 0 parity, 9 warnings, the same 9 as before.
- `tools/check.py ../pdn2`: 0 failures.
- `verify.py`: 177 checks pass (173 before), none fail. New checks: the 12V EXT enable delay against the ramp, the ALERT discharge peak and the enable low level through R_TEMP_ALERT, and the INA237 low level.
- Field solve (`tools/post.py`, post-spec.json), rerun: the BUCK_RAW inductor-to-disconnect path rises from 2.442 to 2.494 mΩ (drop 59.8 to 61.3 mV), as the sneak path through the 0.2 mm tracks at U_OVP goes; its In2 peak rises from 217 to 228 A/mm² at the same place (65.7, 54.1). Peak copper rise 14.33 K (14.16 K before).
- Renders of the three areas: each part sits next to the pin it serves, no keepout is entered, and the pours refill around the new pads.
- `rotation_offsets.csv` gains 0603WAF1000T5E (from pdn's green row, same footprint) and CL10A106KP8NNNC (footprint match with this board's green 0603 capacitors). C19702 is not yet in `reviews/readiness/data/easyeda-cache.json`; `check_orientation.py` and the order files still need rerunning for the four changed parts.

## Readiness fixes (2026-12-08)

Should-fix items from `reviews/readiness/REPORT.md`, each the smallest change that clears it.

- **Supervisor bus map.** The motor core's TMP1075 (0x48) left with pdn P52; its INA237 at 0x40 is now also the core temperature. `verify.py` checks this board's TMP1075 address (0x4A, from its strap pins) against 0x21, 0x22, 0x3C and 0x40. No clash. No board change.

- **XT30(2+2) signal holes (REPORT.md S1).** `XT30PW-2P2-M` pads 3 and 4 (J_LINK_PWR, the LINK_LOOP pins) are drilled 1.0 mm on 1.52 mm pads; they were 0.9 mm on 1.42 mm. Amass's drawing (C19268030 p.3) gives the signal pins as 0.60 x 0.60 mm square, a 0.85 mm diagonal, and no hole size. A 0.9 mm drill finishes at 0.82 mm at JLC's -0.08 mm plated-hole tolerance, under the diagonal; 1.0 mm finishes at 0.92 mm or more. The copper ring stays 0.26 mm, over the 0.254 mm of LAY-3 and `tools/check.py`. The same footprint file is used on breakout6; pdn uses the same change on its own branch. Checks: DRC with parity 0/0/0 after refill, 9 warnings as before; `verify.py` passes; `check_footprints.py` now passes this footprint against the drawing; the exported Excellon file has the two 1.0 mm holes at the J_LINK_PWR signal positions; JLC's footprint still lands (`check_cpl.py`, 86 of 86). `layout/boards_finish.py xt30-holes`; previous board in `tools/out/pdn2/superseded/before-xt30-holes/`.

- **Bring-up test pads on BUCK_EN and OVP_INP (readiness review).** TP_BUCK_EN (9.6, 38.3) joins R_BUCK_EN_PD pad 1 by a 0.2 mm F.Cu track that stays east of the H_MOUNT_4 keepout; TP_OVP_INP (61.0, 36.0) drops 0.8 mm onto the OVP_INP track west of U_OV_CMP. Both are 1.5 mm bare F.Cu pads (KiCad `TestPoint_Pad_D1.5mm`), populate 0, so nothing is ordered or placed; silk `EN` and `INP` beside them. Checks: DRC with parity 0/0/0 after refill, 9 warnings as before; `verify.py` passes; the exported F.Cu Gerber carries both pads with their nets (TO.N BUCK_EN, OVP_INP) and F.Mask opens over them; the render shows them clear of their neighbours. `layout/boards_finish.py pdn2-testpads`; previous board in `tools/out/pdn2/superseded/before-pdn2-testpads/`.

- **Umbilical polarity follows the moulded marks (2026-12-09, Neon pin review pdn2 E1 and logic E1).** J_UMBILICAL_PDN had +12V_LOGIC on the contact Amass moulds - beside, mirrored on purpose to match the logic board's inlet. A stock lead worked, but its black wire carried +12 V. Worse, the umbilical and the 12V EXT outlet beside it are the same female part with opposite polarity: a lidar lead in the umbilical, or the logic lead in 12V EXT, would see the supply reversed. Both outlets now use one footprint, `XT30PW-F` (pad 1, +, at the +x contact; it is the former `XT30PW-F_EXT`, which is kept as `.old` with the old `XT30PW-F`). J_UMBILICAL_PDN's pads moved in place: +12V_LOGIC is now the east contact (x 90.75), GND the west (85.75). The +12V_LOGIC pours on F.Cu and B.Cu moved east over the new + contact. Below the connector they keep the eFuse OUT pins and the four stitching vias. A ground corridor stays open to TP_GND (92.22, 20.2), an F.Cu pad fed from the north. The west contact joins the F/B ground pours and all four ground planes. Checks:
  - DRC with parity 0/0/0, 9 warnings (11 before);
  - `check_footprints.py` passes XT30PW-F (reference rows moved to it);
  - the field solve copper rise is 14.16 K, against 14.15 K before;
  - the render shows each contact in its pour.

  `layout/boards_finish.py umbilical-polarity`; previous board in `tools/out/pdn2/superseded/before-umbilical-polarity/`. The logic board's inlet changed with it. Confidence that the east contact is +: high, with three sources agreeing: LCSC's photos of the moulded marks, KiCad's AMASS_XT30PW-F, and Neon's reading of the Amass drawings. Check the moulded + against the silk before soldering (BRINGUP-pdn2.md).

- **12V EXT outlet polarity (readiness finding 2).** J_PDN_EXT_XT30 now carries +12V_EXT on its east contact (x 66.9) and GND on the west (x 61.9); it was the reverse. Evidence: Amass's XT30PW-F drawing (V1.2) has no polarity mark, and JLC's EasyEDA footprint has none. LCSC's listing photos of C2913282 show `+ XT30PW-F -` moulded on the flange face the pegs and tails leave, the face that sits on the board; seen from the board top with the mating face toward the north edge, the + is at the east contact. KiCad's stock AMASS_XT30PW-F marks + at the same contact. About 80 % sure: it rests on reading which face a photo shows, not on a drawing. The outlet feeds third-party leads (computer, lidar) wired to the moulded marks, so its pins follow them. New footprint `XT30PW-F_EXT` (holes as XT30PW-F, pad 1 square at +x, silk + beside it); the placed instance was edited in place, so the +12V_EXT pour, which covers both contacts, now joins the east pad, and the west pad is cleared on F.Cu and joins the ground planes through its barrel. No track or zone outline changed. The umbilical J_UMBILICAL_PDN keeps XT30PW-F: the logic board's XT30PW-M is mirrored against KiCad's the same way (+ at +x there, at -x in KiCad), so a stock + to + extension lead still joins +12V_LOGIC to the logic + pad; its silk +/- read opposite to the moulded marks. The description text in `XT30PW-F.kicad_mod` ("as the KiCad pair") is not accurate on this point and is left so as not to touch the umbilical. Checks: DRC with parity 0/0/0 after refill, 9 warnings as before; `verify.py` passes; `check_footprints.py` passes XT30PW-F_EXT against the drawing (reference rows added); the exported F.Cu Gerber has pad 1 (TO.N +12V_EXT) at X66.9; the render shows the east pad in the pour, the west pad on the In1 GND plane, and +/- silk under the matching contacts. BRINGUP-pdn2.md has the bench check before soldering. `layout/boards_finish.py pdn2-ext-polarity`; previous board in `tools/out/pdn2/superseded/before-pdn2-ext-polarity/`.

- **Order gate: LED_12V rotation verified.** It is the same KT-0603R (C2286) on the same KiCad 0603 footprint as logic's LEDs. JLC's EasyEDA data puts the cathode on our pad 1, which is GND here, at rotation 0, so `rotation_offsets.csv` marks it verified with that evidence. `fab.py` now holds no pdn2 part.

- **Current screening by the field solve (readiness item 6).** `tools/check.py` now judges plane and pour nets by `post.py` on this board's load case, and keeps the IPC-2221 width only for plain tracks. It reports 0 failures; it reported 463 before. Three inputs changed:
  - **`+5V_LINK` class current: 1 A → 0.1 A.** The core feeds it through four 100 Ω resistors, two in series and two in parallel (core P13), so even a short on this board draws at most 52 mA.
  - **The input damper branches join `layout/pdn2/post-spec.json`.** BUCK_DAMP_LOW (C_BUCK_IN.2 to R_BUCK_DAMP_1.1) and BUCK_DAMP_A (R_BUCK_DAMP_1.2 to R_BUCK_DAMP_2.1) carry 1.741 A each. That is the RMS current the spec's own 0.6668 W per 0.22 Ω resistor implies. On the old 3.5 A class figure (the polymer's ripple rating), the IPC curve failed the 0.35 mm and 0.2 mm tracks beside the 2512 resistors, whose own heat dominates there. Their copper loses 0.03 W and 0.06 W.
  - **The rerun.** `post.py` was rerun on the current board; the result is in `tools/out/pdn2/post/post.json`. The copper's own heating peaks at 14.2 K at (65.0, 53.8), which is 64.5 °C at the 50.3 °C ceiling (D92), against 130 °C.
  - **Still-air figure with part heat.** With the spec's 13.0 W of part heat in still air and no floor plate, the model's hottest point is 161 K above ambient at Q_BUCK_HS (27.4, 41.8). That is not a design figure: the spec has no `heatsinks` entry for the plate. The MOSFET and board temperatures are held by the plate work (P38, `layout/pdn2/heatsink/`).

## U_BUCK land pattern (2026-12-08)

The readiness review (`reviews/readiness/REPORT.md`, must-fix 1) found that `board:VQFN-20_RGY0020G` did not match the LM5146-Q1 package. It had nine pads on each long side and pins 10/11 at x = ±0.375, so every side lead fell between two pads and pins 1, 20, 10 and 11 had no pad. The footprint is now TI's RGY0020E land pattern (SNVSB32B p.56; RGY0020B on p.59 is the same):

| Feature | Value |
|---|---|
| Pins 2-9 and 12-19 | x = ∓1.65, y = ∓1.75 to ±1.75 at 0.5 mm pitch, 0.6 × 0.25 mm, R0.05 |
| Pins 1, 20 (north) and 10, 11 (south) | x = ∓0.75, y = ∓2.15, 0.25 × 0.6 mm |
| Exposed pad 21 | 1.7 × 2.7 mm; paste margin -0.11 mm, a 1.48 × 2.48 mm aperture, which is the 80 % printed coverage of TI's stencil example (p.57) in one opening |
| Courtyard | ±2.2 × ±2.7 mm, 0.25 mm beyond the pads |

KiCad's stock `Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm` has the same perimeter but a 2.05 × 3.05 mm exposed pad (RGY0020A) and 0.24 mm pads, so it is not used. The old footprint is kept in `superseded/before-rgy-land/`.

**Board.** `layout/pdn2/rgy_land.py` places the part 0.25 mm south (y 44.45 to 44.70). The 16 long-side pads then sit exactly where the old pads 2-9 and 12-19 were, so the SW, HO, LO, BST, PGND, VCC, FB, COMP, RT and SS copper and the power-stage loop are unchanged. Only four pads move:

- Pin 1 (EN) joins the existing EN via north of it. The west EN track now ends at that via.
- Pin 20 (VIN) leaves north from the new pad, then follows its old diagonal to the VIN bias.
- Pin 11 (ILIM) starts its existing track to R_BUCK_ILIM from the new pad.
- Pin 10 (PGOOD) is not connected.

The four exposed-pad GND vias stay where they were. They remain inside the pad by 0.15 mm or more; moving them with the pad would hit the B.Cu BUCK_RAW track. `pin1_buck.py` redraws the pin-1 dot at the package's north-west corner. No back-side mask window or through-hole pad moved: `heatsink/board_features.py` reads the same features as before, so the heatsink template is unchanged.

**Checks.**

- DRC with parity after zone refill: 0 errors, 0 unconnected, 0 parity, with the same 9 warnings as before.
- `tools/check.py` gives the same failure list as before; all of it is the known current-screening failures.
- `verify.py` and `sim.py` pass.
- `reviews/readiness/check_pins.py pdn2`: U_BUCK passes.

**Independent geometry check.** A separate script compares the board's U_BUCK pads with numbers typed from TI's drawing; all 21 pads match exactly. JLC's EasyEDA footprint for C1850329, overlaid by the readiness resolver (`reviews/readiness/jlc_rotation.py`), now grades green, `fits`, high confidence, with CPL rotation 270° and no origin shift. Before the fix it graded red, `pitch`, with 0 % worst overlap.

## Buck loss model and the output short (2026-12-07, P46)

The owner asked whether a larger inductor should be used. A Neon review (its file is outside the repository) recommends keeping the 6.8 µH MTP2915-6R8MC at 239.8 kHz, and its section 4 lists errors in our own models. Each was checked here against the datasheets; the evidence and numbers below are ours. No part, value or copper changed.

| Item | Before | After |
|---|---|---|
| Buck switch on-resistance | 6 V maximum, 10.2 mΩ | 10 V maximum, 7.0 mΩ (× 1.7 hot). The low side is driven from VCC (11.15 V or more), the high side from the bootstrap (VCC less the 0.9 V boot diode). The 6 V figure dated from the LP2951 bias |
| Body-diode recovery | Scaled to the peak current | Scaled to the valley current, where the high side turns on into the low side's diode. Double-pulse testing must still check the linear scaling |
| Core loss | 0.65 W allowance × ripple / 11.46 A | The same allowance, scaled as ferrite: (f / 110 kHz)^1.4 × (ripple / 11.46 A)^2.6. Linear in ripple matched the frequency trend at a fixed input but not the input trend at a fixed clock. ±0.05 W at 239.8 kHz |
| VCC lower bound | One disconnect MOSFET, 11.9 mΩ | The pair with its copper (57/43 % share): 0.113 V at 12.5 A. 11.11 V -> 11.15 V |
| Output short | 52.56 µV·s pulse, 28.99 A against the 31.2 A hot 20 % point | Cycle-by-cycle model, 47.6 A at 42 V and 57.7 A at 58.8 V, against 205 A (below) |
| Welded high-side switch | Inductance held at 80 % of nominal | The collapsing L(I): 15.90 V at 80 V and 16.17 V at 96.8 V (was 15.06 and 15.20) against 17 V |

**Losses** (12.5 A, slow-switching corner, 115 °C winding; input damping not included):

| | 42 V | 58.8 V |
|---|---|---|
| Q_BUCK_HS | 2.80 -> 2.32 W | 3.98 -> 3.43 W |
| Q_BUCK_LS | 2.06 -> 1.44 W | 2.29 -> 1.60 W |
| L_BUCK | 0.73 -> 0.68 W | 0.76 -> 0.77 W |
| Total, buck and disconnect | 7.44 -> 6.30 W | 8.99 -> 7.76 W |
| Board heat at 150 W, with input damping, eFuses and copper | 9.8 -> 8.7 W | 11.6 -> 10.4 W |

**High-side junction** (`layout/pdn2/heatsink/`, rerun; 40 / 50.3 °C bay):

| Case | Before | After |
|---|---|---|
| SK 630 kit, 150 W, 58.8 V | 114.4 / 124.7 °C | 104.7 / **115.0 °C** |
| SK 630 kit, 150 W, 42 V | 96.2 / 106.5 °C | 87.5 / 97.8 °C |
| Bare Tinfox, 42 V, still air | 104.9 / 114.0 °C | 95.0 / **104.2 °C** |
| Bare Tinfox, 42 V, belly flow 0.5 m/s | 96.2 / 105.8 °C | 87.0 / 96.6 °C |
| Bare Tinfox, 58.8 V (not reached on its 42 V packs), still air / belly flow, 50.3 °C | 137.4 / 127.8 °C | 125.4 / 116.5 °C |
| Old 1.9 K/W mounted model, 150 W, 58.8 V (`copper/1-05-model-mounted.json`) | 116.5 / 126.8 °C | 106.5 / 116.8 °C |

On the SK 630 the 125 °C target (P38; the device maximum is 150 °C) now has 10 K to spare at the ceiling, and the agile biped bare keeps 11 K in still air (it sat on the limit). The TMP1075 full-load reading at the ceiling falls from 85.5 to 82.8 °C, so the 92 °C THIGH margin grows from 5.5 to 8.2 K; at the trip the high-side junction is about 138 °C (143 °C before). The heavy robots still need the kit.

**Output short.** A hard short on the raw rail, worked from the LM5146-Q1 datasheet (SNVSB32B) and our compensation network:

- **Pulse width.** The LM5146 is voltage mode with line feedforward: the ramp rises by VIN/15 per period from 0.3 V, so a pulse carries 15 × (V_COMP − 0.3) / fsw volt-seconds, whatever VIN does during it.
- **COMP.** The short pulls FB down through the feed-forward pair, and the error amplifier drives COMP up into 1 nF and 1.2 kΩ with 220 nF. Its output current is published only as "5 V at 1 mA". At 1 mA, COMP rises about 0.4 V within a few microseconds and then 4.5 mV/µs. At a few milliamps it reaches the duty-cycle clamp within the first pulse. The clamp is therefore the bound.
- **Duty-cycle clamp.** CLAMP sits 0.2 + VIN/75 V above COMP (typical; no limits published). A pulse after the short therefore carries at most the full-load pulse plus that offset: 106 µV·s at 42 V and 121 µV·s at 58.8 V at the low clock. The reviewer's 104.5 and 119.5 µV·s omit the full-load drop. CLAMP then folds down with each further limit event, towards 10 % duty. No fold rate is published, so none is credited.
- **Valley limit.** While the low-side current is above the threshold, the next pulse is skipped, so every pulse starts at or below the 17.6 A maximum valley. In a short the current decays only through the low side, the shunt and the winding. Each cycle therefore trips the comparator, and the hiccup comes after 128 cycles (0.57 ms at the low clock), followed by 8192 cycles off (36.6 ms) and a soft start.
- **Minimum off time and maximum duty.** At 42–58.8 V the clamp duty is 0.46–0.57, far from both.
- **Inductance.** Up to its 20 % point the model uses the MTP2915-6R8MC's own data: the 25 °C curve on page 5 (flat to 24 A, 9.5 % down at 30 A) and the table's 40 A. Past the point it uses the family's 15 and 22 µH curves: same body, winding and DCR, with L × Isat 240–270 µV·s across the range, so one core with different gaps. Those curves fall to 19–22 % of their inductance at 1.33 times their point, then to 1.5–3.5 µH. The model takes a straight fall to 1.5 µH at 1.33 times the point. Gapped ferrite collapses; it does not roll off gradually.
- **Hot derating.** The current axis is scaled by 0.78 for a 100 °C core. MnZn power ferrites keep 0.76–0.82 of their saturation flux from 25 to 100 °C (TDK N87, N97, PC40, PC95; Ferroxcube 3C90, 3C95), and a gapped core saturates at a fixed flux. The maker does not name the material, and 40 A is typical, so read the hot point as 28–34 A. Confidence is moderate.
- **Tolerance corners.** −20 % inductance at the typical point. +20 % inductance with its point 1/1.2 lower, because the narrower gap reaches the same flux sooner. The worse corner is taken.

Results:

- The worst pulse starts at the maximum valley with the unfolded clamp. It peaks at **47.6 A at 42 V and 57.7 A at 58.8 V**, with three pulses before the hiccup.
- The first pulse from the full-load valley peaks at 29.6 and 32.6 A.
- If the collapse completes at 1.2 times the point and leaves 1.0 µH, the peaks are 59.9 and 75.0 A. A larger gap sharpens the collapse, so this is plausible.
- On the 25 °C curve the peaks are 38.9 and 42.4 A.

**What fails, against 57.7 A** (inductance falling is not itself a failure):

- **LM5146 ILIM.** While the low side conducts, the shunt pulls the pin negative: 100 µA × 680 Ω − I × 5 mΩ. The pin's −1 V absolute minimum is reached at **205 A** over the tolerances. This is the lowest limit.
- **BSC070N10NS5.** Both switches are rated 320 A pulsed for the drain and the body diode. Conduction is deep in the on-resistance region of the SOA. The turn-off at under 60 A lasts a few ns, against a 1 µs SOA line above 150 A even at 100 V.
- **Shunt (HoYLR2512, 3 W).** Its short-time overload rating is 5 × rated power for 5 s, which is 55 A for 5 s or 75 J. The short puts a few mJ into it before the hiccup.
- **Input ceramics.** With the polymer behind its damper, they supply under 0.1 mC per pulse. The input dips by about 10 V for about 2 µs. No rating is approached.
- **LM5146 SW.** In the 14 ns dead time after turn-off at the peak, SW sits about −1.3 V below PGND, inside the −5 V 20 ns rating.

Verdict: the peak stays well under every physical rating, with nearly four times headroom to the lowest. The check now reads "Output short at 42 V and 58.8 V … under the current that takes LM5146 ILIM to its −1 V absolute minimum". It replaces "First pulse into an output short, 52.56 µV·s … under the 31.2 A hot 20 % drop point".

Where 52.56 µV·s came from: the motor-core surge runs before `C_PROT_DAMP`. It described a held-width pulse during an input surge with the output regulated, not an output short. With line feedforward, a surge does not lengthen a pulse's volt-seconds.

**Unchanged checks.** The D1a (58.8 V) and 80 V regulated-width checks keep the hot 20 % point (26.14 and 26.78 A against 31.2 A). Their stated basis changes: below the point the inductor is on its published curve, so in an overload held at the valley limit the ripple and limit calculations hold. The point is not where anything fails. P45's text calling the roll-off gradual is corrected in place.

**Reviewer's claims, as checked:**

- Confirmed: 6 V on-resistance (1); diode recovery at the peak (2); a stale and mislabelled 52.56 µV·s (4), with the clamp bound recomputed with the full-load drop; the gradual roll-off and the held inductance in `limited_peak()` (5); the single MOSFET in the VCC bound (6).
- Qualified: core loss (6). Linear in ripple is right for ferrite in frequency, but not with input voltage at a fixed clock. The Steinmetz form is adopted. It is unrelated to the reviewer's powder-core point, since no powder core is fitted.
- Not used: the re-simulated 47.76 µV·s surge figure. The surge model no longer sets the check.
- Not applicable to main: the second low-side MOSFET (3). Main has one low side.
- Not taken: the reviewer's junction figures, which are for a two-low-side board. Ours are from the reruns above.

**New open items:**

- Measure L(I) hot through the collapse, to about 60 A.
- Scope a hard short at 58.8 V (the clamp offset is typical only).
- The welded-switch model takes a stiff source and a 1.5 µH collapsed inductance, and the current runs to hundreds of amps. At 1.0 µH the 96.8 V case reads 16.76 V, still under 17 V. The feed impedance it leaves out limits the current first.

**Checks.** `verify.py` passes with 24 open items (22 before). `sim.py` passes. Reruns, all on board sha256 `502156e7…`: `heatsink/thermal.py`, `sk630.py` (now also 42 V), `bare.py` (now also 58.8 V), and `copper_weight.py spec pdn2` and `run pdn2 1-05-model`. The drilling template is unchanged.

## Current limit, stop divider and the 12 V budget (2026-12-07, P45)

Owner (2026-12-07), on the two review items the previous change kept: "Merged precision resistor and current limit resistor: reassess. are you overengineering? accept the PDN2 power budget." The evidence below is ours. `layout/pdn2/relax.py` applies the part changes (values and part numbers only, on the same 0603 lands; no copper moved). Replaced sources are in `superseded/before-relax/`, the replaced board and outputs in `tools/out/pdn2/superseded/before-relax/`.

Charged Extended types 18 -> 16 (C861514, C861541 gone). Fitted parts: unchanged in number.

| Item | Result | Deciding number against its limit |
|---|---|---|
| 1. `R_BUCK_ILIM` | 665 Ω 0.1 % (C861514) -> 680 Ω 1 % (C23228, Basic) | Minimum average limit 12.51 A at 30 V against the 12.5 A of D107. First-pulse peak 28.99 A against the 31.2 A estimated hot 20 % drop point (was 28.25 A) |
| 2. Stop divider | `R_STOP_REF` 6.9k 0.1 % (C861541) -> 5.1k 1 % (C23186, Basic); `R_STOP_GND` and `R_OVP_OV_B` stay 28k 0.1 % (C705756, also `R_BUCK_FB_T`) | OV trip 12.89-14.01 V (was 12.37-13.14 V). Lowest trip over the 12.81 V full-load release; LM5146 VCC 13.91 V against its 14 V maximum in a held regulation fault; comparator reference 2.145 V against 2.15 V |
| 3. 12 V budget | Accepted | 12.46 A with every load at its peak (12.54 A with constant-power fans) against the 12.5 A rating and the 12.51 A minimum limit |

**1. Current limit.** The LM5146 ILIM pin sources 90-110 µA (±10 %), so a 0.1 % resistor bought little. The Basic part is modelled at 1 % initial, 100 ppm/K to 125 °C and the UNI-ROYAL load-life change of 1 % + 0.05 Ω. That life figure is a rated-power test; this resistor carries 100 µA. The clock stays at 239.8 kHz, because the first pulse needs no more room. Maximum valley 17.6 A (was 16.9 A). Inductor peaks: 26.88 A at 58.8 V and 27.54 A at the 80 V screen.

The first-pulse check now compares with the hot 20 % drop point itself (31.2 A), not 10 % under it (28.36 A). The peak is already computed with every corner at once: −20 % inductance, the hot curve, the highest ILIM current and resistor, the lowest shunt and the low clock. So no further margin is taken. How sure: the 40 A point is typical, not a minimum, and the 0.78 hot factor is our estimate; the open item to measure L(I) hot stays. The 58.8 V and 80 V peak checks use the same limit.

*Corrected later the same day (P46).* This paragraph first argued that gapped ferrite rolls off gradually past the 20 % point, so that hard saturation lay beyond 31.2 A. That is wrong. The MTP2915 family's own curves collapse to about a fifth of their inductance within a third more current. The collapse is not a failure either: it adds current, which the switches, shunt and controller take. The output-short check is now judged at what fails physically; see [the buck loss model and the output short](#buck-loss-model-and-the-output-short-2026-12-07-p46).

**2. Stop divider.** The previous change kept 6.9k 0.1 % because LM5146 VCC reached 14.10 V in the 96.8 V welded-switch fault. That check is removed. With the high-side switch welded, `Q_BUCK_HS` has already failed shorted, so the buck needs repair whatever happens to its controller. 96.8 V is the core-clamp surge level, so the case is two faults at once. VCC comes through `D_GATE_BIAS`, so controller damage cannot reach the loads. The check that protects the loads stays: the protected-rail peak with a welded switch is 15.06 V at 80 V and 15.20 V at 96.8 V, under 17 V. 17 V is the RT6243's recommended maximum input (20 V absolute, `logic/switch_ratings.csv`); `verify.py` had called it an 18 V operating maximum. The 13.40 V OV ceiling and the 12.35 V OV floor, which had no stated basis beyond that VCC check, are gone.

Two limits set the window now:

- **No nuisance trip.** The lowest trip must exceed regulation (12.29 V with ripple) plus the rise when the full 12.5 A load is released at once. The comparator divides the raw rail. `buck_loop.load_release` gives 0.516 V over all corners; that corner has the liquid capacitor open, and 0.458 V is the figure with it fitted. Total 12.81 V. The previous window, 12.37 V at its lowest, would have tripped on a full release once the protected-rail cans were removed. `layout/pdn2/release_check.py` integrates the same equations with the switch node held at or above 0 V and with no negative inductor current; neither changes the peak.
- **A held regulation fault.** A drifting or cracked feedback resistor can hold the rail just under the highest trip indefinitely. Every part on the rail must take that continuously. The lowest such limit is LM5146 VCC and BST-SW, 14 V absolute (13 V recommended); VCC sits about 0.10 V under the rail. The next is the 12 V fans behind the logic board's TPS259470A outlets, which pass the rail straight through. 12 V DC fans usually allow 13.8 V; no fan model is chosen yet. The RT6243 allows 17 V and the TPS259470A 23 V. The TPS25982 allows 24 V. Orin modules take up to 20 V (reported); no carrier is chosen yet. The Unitree L2 manual gives "12V DC" and no range. Cameras, radios, GNSS and the Orange Pi run from the logic board's 5 V. A first version of this change fitted 7.5k over a 24k 1 % `R_OVP_OV_B`, with a 13.41-15.24 V trip. The held-fault case ruled it out: 15.24 V exceeds VCC's 14 V maximum and the fans' usual 13.8 V.

With 1 % on both the stop reference and the OV bottom, the window is about 1.8 V wide. That is too wide to fit between 12.81 V and 14.1 V. `R_OVP_OV_B` therefore keeps the 28k 0.1 % type, which costs nothing: the board still carries that type on `R_BUCK_FB_T` and `R_STOP_GND`. The reference leg is then the one free choice. 5.1k gives 12.89-14.01 V, with the LM2903B reference at most 2.145 V against its 2.15 V common-mode limit at the 4.15 V lowest supply. Neon's §2.12, a 28k merge, has a 12.36-13.28 V window, which trips on a full release. Its all-Basic variant has a 12.92-14.63 V window, which breaks the held-fault limit. A single Basic resistor in `R_STOP_REF`'s place cannot meet both limits with a 1 % `R_OVP_OV_B`.

Battery UVLO moves to 27.16 V on, 25.91 V off nominal (24.38-27.75 V falling over the corners). It was 25.75 V on, 24.51 V off, and designed as 25.0 and 24.0 V. Its purpose (`COST-AUDIT.md`) is to protect the pack from the computer load while the motors are off, since a pack may not cut off by itself (`BATTERIES.md`). 25.91 V is 2.59 V per cell for the 10S pair, which keeps the cells above their 2.5 V sheet cutoff under the light computer load; 24.0 V had been 2.4 V per cell. The cost is less room for pack sag. Near the 30 V bottom of the running range, motor current may sag the feed by up to 2.25 V before the highest falling corner opens the buck. Pack resistance is unmeasured. Rising stays at or below 30 V (28.51 V at most), so a pack in the running range always starts. A Basic `R_VBAT_UV_B` cannot bring it back: 15k breaks the floating-enable check (1.231 V against 1.164 V), and 14k is Extended.

**3. 12 V budget.** The [12 V load budget](#12-v-load-budget) table now carries the logic board's figures. Every load at its peak at once is 12.46 A against the 12.5 A rating, and 12.54 A if the four fans draw constant power at 11.4 V. The owner accepted this: "accept the PDN2 power budget". `verify.py` prints it as an accepted condition. If it is ever reached, the buck holds its limit (12.51 A minimum average) and then hiccups after 128 cycles, dropping both outlets until the load falls. Nothing is damaged.

**Checks whose limits changed (ours).**

- The first-pulse and the two inductor-peak limits are now the 31.2 A hot point, not 28.36 A.
- The welded-fault LM5146 VCC check, its open item, and the 12.35 V and 13.40 V OV bounds are removed.
- New: a full-load release below the lowest trip.
- New: LM5146 VCC in a held regulation fault.
- New open items: the fan model's maximum voltage, and the L2's input range.
- The current-limit flag names C23228; the divider flag names C23186.
- The F5 table rows pass, and the supply-margin open item became the accepted condition.
- `switch_ratings.csv` rates the protected-rail parts at 14.01 V (was 13.2 V).

**Results.** Board: DRC 0 errors, 0 unconnected, 0 parity, 9 warnings, as before, after the zone refill (`tools/out/pdn2/relax/`). `verify.py` passes with 22 open items (3 failures and 23 open items before). `sim.py` passes. The renders of the three lands show the same footprints and copper.

## Review items and a second disconnect MOSFET (2026-12-07, P44)

Owner (2026-12-07): "yes adopt pdn2 review items as recommended. PDN2 temperature sensor should stay." and, on the disconnect, "a second disconnect transistor seems fine." The evidence below is ours. Applied by `layout/pdn2/review_adopt.py` (sources, board, route, adopt); the replaced sources are in `superseded/before-review-adopt/`, the replaced board and outputs in `tools/out/pdn2/superseded/before-review-adopt/`.

Charged Extended types 20 -> 18 (C46550469, C162249). Fitted parts: -3 cans, +1 C0G, +1 MOSFET, +1 gate resistor.

| Item | Result | Deciding number |
|---|---|---|
| 1. Protected-rail cans `C_12V_B/C/D` | Removed. `C_12V_1/2` (22 µF, Basic) moved to the two eFuse inputs, each with a via into the In3 plane | Loop: worst phase margin 48.96° (liquid branch open), crossover at most 25.4 kHz under 30 kHz. Load step: 47.9 mV/A worst corner, 11.22 V at a full 0-12.5 A step against a 6.78 V floor (1.1 × the 12V EXT eFuse off threshold) |
| 2. `R_BUCK_ILIM` to Basic | Not adopted (layout) | Astra's three 2 k 0.1 % pass (12.53 A minimum, 28.29 A first pulse against 28.36 A). The BUCK_LO gate track runs between R_BUCK_ILIM's pads and the plate-contact mask windows bar vias there, so the two added resistors had no Kelvin route short of a 20 mm detour. Neon's 680 Ω 1 % gives 28.99 A first pulse, over 28.36 A |
| 3. `C_BUCK_FF` | 6.8 nF X7R (C1631) + 2.2 nF C0G 0805 (`C_BUCK_FF_2`, C28260), both Basic | 6.77-10.92 nF over X7R bias, ageing, temperature and tolerance; worst loop 48.96° over all corners together with item 1 |
| 4. `R_STOP_REF` onto 28 k | Not adopted | LM5146 VCC in the welded-switch fault reaches 14.10 V (14 V maximum); OV window 0.924 V against 0.85 V available |
| 5. 2S3P 1206 damping | Not adopted | Plug-in pulse 51-76 mJ per 1206 against about 10 mJ; 190-372 K adiabatic rise |
| 6. `D_RAW_CLAMP` | Not adopted | SS510B: 323-342 A peak with a stiff source, I²t 0.54 × its scaled rating; 158-165 A with the link and battery impedance but 2.2 × I²t over the longer pulse. SS210 fails both |
| TMP1075 (kept) | Check corrected; firmware writes THIGH 92 °C, TLOW 87 °C | See below |
| Second disconnect MOSFET | `Q_OVP_FWD_2` (BSC070N10NS5, C534364, the fitted type) on the freed `C_12V_D` site, away from `Q_BUCK_HS`; `R_OVP_G2` 10 Ω (C22859) in its gate | Thermal and timing below |

**Items 1 and 3.** `buck_loop.py` now models the protected bank as two 22 µF X5R (12 V bias to 40 % of nominal, the maker's curve read as an estimate, with tolerance, temperature and ageing) behind the two paralleled MOSFETs, and runs a closed-loop load step (state space with a Padé half-period modulator delay over the L, clock, capacitor, ESR, liquid-branch and disconnect corners). Both reviews' methods agree on the loop; we followed Astra's placement of the two existing ceramics at the eFuse inputs because the load step passes without Neon's two extra parts. Item 3 follows Astra (both Basic) because it keeps the tuned compensation unchanged; Neon's 4.7 nF X7R saves the same type but needs retuned compensation resistors and a new loop design.

**Second disconnect MOSFET.** Fully enhanced, the two share by the resistance of each MOSFET plus its copper: 3.9 mΩ to `Q_OVP_FWD`, 8.7 mΩ to `Q_OVP_FWD_2` (its drain feeds through the 0.5 oz In2 plane), 57/43 % (`tools/post.py` path solve, `buck_analysis.DISCONNECT_SHARE`). During the ramp one MOSFET is taken to carry it all: output-ramp SOA × 34 (the protected bank is now 48.9 µF, was 841 µF). Gate: both Qg on the bootstrap, 1.60 × (was 2.04); pass-gate ramp at most 100.1 ms against the 148.3 ms group delay; overvoltage turn-off 2.95 µs (two gate charges through the 4 A pull-down). Welded-switch fault: LM5146 VCC 13.97 V against 14 V (13.92 V before).

| 58.8 V, 12.5 A, mounted plate model | One MOSFET | Two MOSFETs |
|---|---|---|
| Board heat | 12.53 W | 11.62 W |
| High-side junction, 40 °C / 50.3 °C bay | 118.1 / 128.4 °C | 116.5 / 126.8 °C |
| Board surface peak, 40 °C / 50.3 °C bay | 111.8 / 122.1 °C | 110.2 / 120.5 °C |
| Disconnect junctions, 50.3 °C bay | 99.4 °C | 82.5 / 89.1 °C |
| TMP1075 land, 50.3 °C bay | 86.8 °C | 85.5 °C |

Results in `layout/pdn2/copper/1-05-review-mounted.json`. The via feeding `Q_OVP_FWD_2`'s drain path at (65.25, 53.75) carries 3.77 A against the 2 A screen and rises 0.55 K over the board.

**TMP1075.** The failing check compared the 80 °C power-up limit with the full-load reading, a case that does not occur: the board starts cold, and firmware writes the limits at STARTING before 12V EXT carries load. The check now reads (a) the power-up limit against a cold start at the bay ceiling, 28.7 K margin; (b) THIGH 92 °C less 1 °C against the 85.5 °C full-load reading, 5.5 K against 10 % of the sensor rise (3.5 K, D3); (c) the high-side junction at the trip, 143.1 °C against the 150 °C maximum. TLOW 87 °C. Firmware tables: `pdn_mcu/FIRMWARE.md`, `CONTROLLERS.md`, `POWER-SEQUENCE.md`.

**Also fixed.** `sim.py` at 150 W with the ceramics, the polymer and its damping resistors (impedance peak 0.26-0.44 Ω; plug-in peak 66.4 V at 58.8 V); `verify.py` names the logic board's RT6243 (18 V operating maximum) in place of the TPS56C215; `bay_thermal.py` and `check_power.py` (240 W scenarios, a removed import and an old `post.json` format) moved to `layout/pdn2/superseded/before-review-adopt/`; `HAND-FIT.md` copper weight; the NTC-comparator paragraph below; `placement_notes.md` (TMP1075, one shunt, the telemetry header's vertical mating, the two disconnect MOSFETs).

Limits changed (ours): the 470 µF output check (from the retired Murata converter) is replaced by the loop and load-step checks; the D84 check by the three checks above; the bootstrap check counts both gate charges; the welded-switch disconnect time is computed (2.95 µs) rather than taken as 2.8 µs.

Board: DRC 0 errors, 0 unconnected, 0 parity, 9 warnings (12 before). `verify.py`: 3 failures (F5 and the two table rows from the read-only logic table), was 4. `sim.py` passes. `tools/check.py` fails on PDN2's current-screening widths across all power nets (reported before this change by the copper work), so `fab.py` does not run; the Extended count is the populated parts on the board grouped by LCSC code with `parts.csv`'s class, the selection `fab.py` uses.

## Copper weight: 1 oz outer, 0.5 oz inner (2026-12-07)

Owner: "continue driving PCB prices down. remember, don't overengineer the PCBs". D6's 2 oz outer copper was a provisional blanket choice; at 1/0.5 oz the board takes Economic assembly, about $76 less per order ([JLC prices](../JLC-PRICES.md)). The copper derivation is ours: [layout notes](../layout/pdn2/NOTES.md#copper-weight-1-oz-outer-05-oz-inner-2026-12-07), results in `layout/pdn2/copper/`.

- **Stack.** `tools/out/pdn2/layout.json` sets `copper_oz` [1, 0.5]; `tools/common.py` derives the stack (dielectric scaled to keep 1.6 mm, an estimate until the fabricator confirms) and `gen.py`, `fab.py`, `check.py` and `verify.py` read it. The board file was restacked in place.
- **Copper.** Three 0.4/0.8 mm through vias: the high-side drain at (27.00, 40.55), +12V_SUP at (68.05, 57.00) and BUCK_LS_SOURCE at (25.30, 53.05). Nothing else moved. DRC 0 errors, 12 warnings, 0 unconnected, 0 parity, as before.
- **Limits.** The 2 A per 0.4 mm via screen is judged by temperature: the five +12V_SUP vias at 2.03–2.31 A rise at most 0.21 K over the board. OUT12 and EXT12 netclass notes give the 1 oz IPC-2221 widths (5.3 and 3.4 mm) as screens.

| 12.5 A at 58.8 V | 2/1 oz | 1/0.5 oz, adopted |
|---|---|---|
| High-side junction, 40 °C / 50.3 °C bay | 104.3 / 114.6 °C | 118.1 / 128.4 °C |
| Board surface, 40 °C / 50.3 °C bay | 98.0 / 108.3 °C | 111.8 / 122.1 °C |
| Disconnect to logic eFuse | 25.0 mV | 45.7 mV |
| TMP1075 land, 50.3 °C bay | 84.0 °C | 86.8 °C |

At the bay ceiling the high-side junction passes P38's 125 °C target by 3.4 K and sits 21.6 K under the 150 °C maximum. `verify.py`: the same four failures (F5 and two table rows from the read-only logic table; D84 TMP1075 power-up limit, now -7.8 K against -3.4 K).

## Circuit cuts: gate-bias regulator, expander, second thermal stage, I2C buffer (2026-12-07)

Owner (2026-12-07): "Continue simplifying the circuits too, because it's possible you need extended parts because the circuit itself is over engineered and can be simplified because it's solving problems that don't exist."

Charged Extended types 24 -> 20 (LP2951 C7987, TCA9534 C783615, NCP18 NTC C13564, TCA9517 C182421); fitted parts 104 -> 86. Applied by `layout/pdn2/circuit_cuts.py` (sources, board, route, adopt); the replaced sources are in `superseded/before-circuit-cuts/`, the replaced board and outputs in `tools/out/pdn2/superseded/before-circuit-cuts/`.

- **A. Gate bias.** `U_GATE_BIAS` (LP2951) with `R_GATE_BIAS_TOP/BOTTOM` and `C_GATE_BIAS_IN/OUT` removed. `D_GATE_BIAS` now feeds LM5146 VCC straight from `+12V_SUP`, the datasheet's connection (LM5146 Figure 8-2, external bias 8-13 V). VCC is 11.11-12.19 V in operation (was 8.29-10.42 V). In the 96.8 V welded-switch fault it reaches about 13.92 V against the 14 V absolute maximum, an estimate that is now an open item. The bias still keeps the gate charge off the 58.8 V input. Modeled buck loss at 58.8 V and 12.5 A: 9.21 -> 8.83 W (the LP2951 dropout leaves; the gate driver runs at the higher bias).
- **B. 12V EXT soft-off.** `U_USB_IOX` (TCA9534 0x20), `C_USB_IOX`, `Q_USB_SEQUENCE_OFF` and `R_USB_SEQUENCE_PD` removed. `U_BUCK_TEMP` ALERT already pulls the 12V EXT enable low. For the D85 soft-off the supervisor writes THIGH = TLOW = -128 C (0x8000) to the TMP1075 at 0x4A. In comparator mode ALERT then stays active (SBOS854). Writing the limits back releases the outlet. The power-up defaults (80/75 C, active low) leave the outlet on, as the expander's reset state did. Firmware change: no 0x20 on the bus.
- **C. Second thermal stage.** `RT_BUCK`, `R_THERM_GND`, `R_STOP_IN`, `R_STOP_HYS`, `R_STOP_PU`, `Q_OTP`, `U_OTP` and `C_OTP` removed. The TMP1075 stage sheds 12V EXT, the load that makes the full-load case. The supervisor reads the sensor and can release AUX_EN, and the LM5146 and eFuses have their own thermal shutdown. The removed stage's 90.2-99.3 C window sat 2.1 K above the modeled full-load reading. The battery UVLO moves pin for pin to the parked `U_OV_CMP` channel 2 (IN2+ `VBAT_UV_SENSE`, IN2- threshold, OUT2 `BUCK_EN`), with unchanged values and thresholds. The bare 2.5 V reference was compared and rejected: it sits above the LM2903B common-mode limit (VCC - 2.0 V, 2.15 V at the 4.15 V lowest `PROT_5V`). The `R_STOP_REF`/`R_STOP_GND` divider (2.006 V) therefore stays, and its net is renamed `CMP_THRESHOLD`.
- **D. Link I2C.** `U_LINK_I2C` (TCA9517), `C_LINK_5V` and `C_LINK_3V3` removed. `Q_I2C_SDA` and `Q_I2C_SCL` (BSS138, LCSC C7420339, Preferred, 573,043 in stock on 2026-12-07) form the usual FET shifter: gate on `+3V3_TELEM`, source on the telemetry side, drain on the link side. They sit where the TCA9517 was. Without the buffer the two segments are joined, so a driver sinks every pull-up: 3.25 mA at 0.4 V, 8 % over the 3 mA specification point. `verify.py` now checks the purpose of that point. The estimated low level is 0.43 V against VIL less noise margin (0.66 V), and the current is inside the fast-mode 6 mA point. The joined rise time is 462 ns. The shifter does not isolate a powered-down 5 V side the way the TCA9517 did. If `+5V_LINK` failed while `+3V3_TELEM` was up, the dead core's pull-ups would drag the telemetry bus to about 1.3-2.4 V, and the display would not read. In the normal order that state does not arise: the core's `+5V_LINK` comes up before AUX_EN starts the 12 V that powers the logic board, and the supervisor's bus loads run from `+3V3_CLEAN` (D109). The reverse case, with the logic board off and the core on, leaves the 5 V bus free: the FET is off and its body diode is reverse biased.
- **E evaluated, not adopted.** Owner, 2026-12-07: "logic board short cutting power to the 12V seems fine, but does the PDN2 fail without recovery if the logic board fails?", then "pdn2 logic efuse: proceed with relying on the buck limit". The approval answered the recovery question before the result below was known. Given that result, the owner chose to keep it: "fine, keep the logic outlet e-fuse." (2026-12-07). Nothing latches: the TPS48111 current sense is unused, and the LM5146 hiccup (128 cycles in limit, 8192 off) restarts by itself. The buck and inductor are bounded in a short: the valley is at most 16.9 A, and the first-pulse peak is 28.2 A, 10 % under the inductor's hot saturation estimate. Hiccup duty is about 1.5 %. The disconnect MOSFET is the problem. During each 34 ms hiccup off time the raw rail falls below the TPS48111 VS reset (2.65-3.1 V), so every restart ramps Q_OVP_FWD's gate into the shorted outlet. The MOSFET then carries the buck current, up to about 16.9 A, with 12 V across it, for as long as the gate takes to rise about 0.55 V through the BSC070N10NS5 transfer curve (typical curve, an estimate): 0.25-1.14 ms across the gate-ramp corners. Against the sheet's 12 V SOA (OptiMOS 5 is not rated for linear mode; its lines fall as 1/V^2), the slowest corner reaches 1.06x at a 25 C case and 0.85x at the 50.3 C bay ceiling. The nominal corner reaches 1.00x at 75 C. The pulse repeats every 40-50 ms, about 1.7 W average at the slow corner, so the case warms with each pulse. A sustained logic-board short could therefore destroy the MOSFET, and PDN2 would not recover. Normal start-up with the logic board on the ramp would pass (1.49x, fastest corner, 50.3 C). U_LOGIC_EFUSE stays: it opens a logic-board short in microseconds and keeps that load off the ramp (P27). E saved no Extended type (the 12V EXT eFuse is the same part), only the $3.70 part per board and 7 placements. A `verify.py` check now holds the as-built output ramp inside the MOSFET SOA: 2.0x at the 50.3 C ceiling.
- **Not done.** F (1 % feedback and OV dividers): the regulation floor would fall to about 11.24-11.48 V, under the 11.4 V the logic board uses and the 12V EXT budget's low line. It would also widen the OV window by about 0.1 V, which takes LM5146 VCC past 14 V in the welded-switch fault.

verify.py margins that changed (ours):
- LP2951 bounds and headroom are replaced by LM5146 VCC 8-13 V in operation, plus the new 14 V fault check.
- The per-segment pull-up limit of 3 mA is replaced by the joined-bus low level and the 6 mA point.
- The stage-2 window and hysteresis checks are gone.

Checks:
- DRC with parity 0/0/0 after refill; 12 warnings, as before.
- verify: the same 4 failures as before (the F5 logic-board table row, the logic-outlet and worst-case table rows, and the D84 TMP1075 power-up margin -3.4 K), and 23 open items.
- `sim.py` passes.

The core's `pdn/cross_check.py` and `pdn_mcu/cross_check.py` still expect the TCA9517 and fail that one check. `pdn_mcu/verify.py` and the firmware address lists still name 0x20. These are left for the core's owner.

## Copper weight check (2026-12-07, on the board before the circuit cuts)

The routed board fails at 1 oz outer and 0.5 oz inner copper because the disconnect and shunt vias exceed their current screen and the high-side MOSFET exceeds its junction limit. [Copper-weight comparison](../layout/pdn2/superseded/copper-1oz-before-circuit-cuts/summary.md)

## Rounded outline corners (2026-12-07)

R3 tangent arcs on all four outline corners, for handling and the fit inside the rounded body (`corner_radius_mm` in `tools/out/pdn2/layout.json`, applied by `layout/round_corners.py`): no part, hole, track or via moved, pours refilled, DRC with parity 0/0/0 and 12 warnings as before. The nearest pads allow 8.6 mm (H_MOUNT_1); the top plug courtyards reach the corners only through their hand-room margin, the plug bodies stay 4.2 mm and more inside (`tools/out/pdn2/corners.json`). Previous board: `tools/out/pdn2/superseded/before-round-corners/`.

## Fewer JLC loading fees (2026-12-07)

Owner: "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder most SMD parts." JLC charges a fee for each Extended type per order. Extended types fall from 29 to 24 here. Only values, part numbers and populate flags changed, so no copper moved. `layout/jlc_fees.py` applies the change. The previous sources are in `superseded/before-jlc-fees/` and the previous outputs in `tools/out/pdn2/superseded/before-jlc-fees/`.

- **Stop divider on one 0.1 % type fewer.** `R_STOP_REF` changes from 29.4k to 6.9k (RT0603BRD076K9L, C861541), and `R_STOP_GND` from 120k to 28k, the `R_BUCK_FB_T` type. The ratio becomes 0.80229, 0.11 % below the old 0.80321. Worst-case stacks from `verify.py`, new against old:
  - stage-2 cutoff: 90.2–99.3 °C against 90.4–99.6 °C, which leaves 2.1 K above full load and 0.9 K below the junction-limit reading (were 2.3 K and 0.6 K);
  - output overvoltage trip: 12.37–13.14 V against 12.38–13.16 V, inside the 12.35–13.40 V window;
  - battery UVLO: 25.75 V on, 24.51 V off (were 25.78 V and 24.54 V).

  The divider now draws 72 µA from the LM4040A, against 17 µA before.
- **Hand-fitted through-hole parts.** `C_BUCK_IN`, `C_RAW_1`, `C_RAW_2`, `C_RAW_3`, `J_UMBILICAL_PDN`, `J_PDN_EXT_XT30` and `J_LINK_PWR` now have `populate` 0 and DNP: 20 joints and four types. They were the board's only through-hole parts, so JLC's through-hole charge also goes. [HAND-FIT.md](HAND-FIT.md) lists them for the LCSC cart.
- **Kept:**
  - `C_BUCK_FF` stays an 8.2 nF C0G. Basic has no C0G near that value. Basic X7R at 4.7, 6.8, 8.2 and 10 nF each fails a `buck_loop.py` corner: a phase margin under 45°, more than one unity crossing, or a crossover above fsw/8.
  - `R_BUCK_ILIM` 665 Ω stays 0.1 %. The valley window is 12.50 A minimum against 12.5 A, and the first-pulse peak is 28.2 A against a 28.36 A limit.
  - `R_BUCK_FB_T`/`_B` stay 0.1 %. Feedback plus ripple reaches 12.29 V against a 12.37 V minimum trip.
- DRC: 0 errors, 0 unconnected, 0 parity, 12 warnings as before. `verify.py` gives the same 4 failures as before this change: the logic-table rows and the TMP1075 thermal limit. `sim.py` passes.

## Re-placed at 100 × 64 mm (2026-12-07)

The board was re-placed for the 2026-12-07 circuit (owner: PDN2 stands on edge on the right side, so its height is roof height; about 100 mm long or less; plugs on the top edge). `layout/pdn2/replace_150w.py` builds it from the previous board (`layout/pdn2/ref-before-replace/`); the previous outputs are in `tools/out/pdn2/superseded/before-replace-2026-12-07/`.

- Outline 100 × 64 mm, 6,400 mm² (124 × 76 = 9,424 mm² before), six layers as before. All five plugs mate upward through the top edge: J_LINK_PWR x 11.8, J_LINK_SIG 29.5, J_PDN_TELEM_QWIIC 40.5, J_PDN_EXT_XT30 64.4, J_UMBILICAL_PDN 88.25 (XT30 pitch 23.85 mm). Nothing is placed for plugs in the lowest 17 mm.
- Holes: four M3 (H_MOUNT_1–4) and the four M2 plate clamps (H_THERM_1–4). H_MOUNT_5 and H_MOUNT_6 left the parts list: eight holes satisfy the service rule (at least six) and every XT30 has a screw within 25 mm.
- Heat (plate model, option F losses, 58.8 V, 12.5 A, 50.3 °C bay ceiling): high-side junction 112.9 °C (unchanged), disconnect MOSFET 93.2 °C, inductor winding 104.0 °C, LM5146 81.6 °C, plate 69.2 °C; plate contact 309 mm² on one spreader. The board away from the contacts runs near 80 °C.
- Stage-2 cutoff moved with the layout: the thermistor now reads 88.1 °C at full load and 100.2 °C when the high-side junction reaches 125 °C (24.8 K under the junction against 20.8 K before). R_THERM_GND 4.7 kΩ → 5.1 kΩ (Basic) sets the window to 90.4–99.6 °C: 2.3 K over full load, 0.6 K under the 125 °C point (the BSC070 is rated 175 °C). R_STOP_REF stays at 29.4 kΩ because it also sets the overvoltage trip. A 5.23 kΩ (C23068, Extended) would balance the gaps at 1.4 and 1.6 K.
- Open: the TMP1075 reads 82.4 °C at full load at the ceiling, over its 80 °C power-up limit, so until firmware writes THIGH the first stage would cut 12V EXT at rated load in a hot bay. Either the supervisor writes THIGH before load (it already owns THIGH/TLOW), or the sensor moves to the plate-contact corner (about 75 °C, long I²C and ALERT runs). `verify.py` reports this one check as failed.
- Via budget for the 12 V paths, at about 2 A per 0.4 mm via for a 10 K barrel rise (estimate): seven 0.4 mm vias from the disconnect source to the In3 plane, three 0.4 mm in each eFuse input pad and three more beside the logic eFuse input pins; the disconnect drain has the 4 × 4 heat-via grid.
- Parts (owner: popular, Basic, supply is part of DFMA; `electronics/PARTS-ALTERNATIVES.csv`): R_STOP_GND ERA3AEB124V (1,300 in stock) → RT0603BRD07120KL (C705720, 40,458), same 0.1 % 25 ppm/K; D_BUCK_VIN BAV21W → SM4007PL (C64898, Basic, SOD-123F); C_BUCK_VCC 0805 25 V → 1206 50 V X7R (C29823, Basic). Gate-bias shutdown check for the SM4007PL: its leakage (50 µA assumed, the 1N4007-class rating at 100 °C) into the 163 kΩ undervoltage bleed holds the battery input at 8.2 V at most, under the 23.0 V lowest UVLO release. Every fitted part's notes now carry its documented fallback LCSC code. 111 fitted parts, 63 distinct LCSC codes, 29 distinct Extended types (31 before).
- DRC 0 errors, 0 unconnected, 0 parity (12 warnings: track stubs, silk over copper and the link plug's silk past the edge).

## 150 W simplification (2026-12-07; proposed decision row D107)

Two independent reviews found circuits kept from the 300 W and 240 W revisions. Each change below was checked against the hard rules with the board's own models (`verify.py`, `buck_analysis.py`, `buck_loop.py`, `ramped_input.py`, `power_sequence.py`, `protection.py`) before it was applied. 136 rows (124 fitted parts) became 123 rows (111 fitted). Distinct LCSC codes fell from 71 to 62 and distinct Extended types from 45 to 31. The previous records are in `superseded/before-simplify-2026-12-07/`; `layout/pdn2/simplify_150w.py` makes the change from them. The layout was re-placed afterwards (section above).

Proposed D107 row: *PDN2 at 150 W: MTP2915-6R8MC at 240 kHz; TPS48111 output disconnect switched by an LM2903B overvoltage comparator; one MOSFET type (BSC070N10NS5); 12V EXT on the TPS259827O; brake shed and comparator thermal shed removed, the TMP1075 ALERT is the first thermal stage; stays a separate 6-layer board.*

**Inductor and clock.** MTP2915-6R8MC (C881788), 6.8 µH ±20 %, 2.0 mΩ, typical 20 % drop at 40 A and 25 °C, at 239.8 kHz from a Basic 39 kΩ plus 2.7 kΩ timing pair, with the current-limit resistor at 665 Ω 0.1 % (C861514). Its one published point is at 25 °C. A gapped ferrite saturates earlier hot; 0.78 × 40 A = 31.2 A is taken as the 100 °C point, an estimate. The first pulse into an output short peaks at 28.2 A on that hot curve (10 % under it); the hot L(I) is an open item for the first parts.

Why not a molded inductor or a peak-mode controller: common molded power inductors are rated 30 V across the part, and the buck applies 46.8 V at 58.8 V. The LM5148 peak-mode controller has an 85 V absolute maximum against the 96.8 V core-clamp figure.

Open item: the 96.8 V core-clamp figure leaves 3 % under the 100 V ratings of the LM5146, the MOSFETs, the TPS48111 VS pin and the raw clamp diode. The motor-core SPICE model gives 82.3 V at plug-in (21 % under). Measure the auxiliary-feed peak.

**1. Brake shed removed** (U_BRAKE_SHED and seven parts). It cut 12V EXT at 42.94–46.63 V rising, which is ordinary 14S operation, against D96, and dropped a Jetson during braking. Its D84 purpose (shedding load near the 240 W limit while braking) ended with the 150 W rating.

**2. First thermal stage is the TMP1075 ALERT.** The comparator shed (U_USB_CUT's thermal channel, four resistors and D_USB_SHED) tripped at 75–84 °C at the thermistor, which reads about 92 °C at full load at the 50.3 °C bay ceiling. The TMP1075 ALERT now pulls the 12V EXT eFuse enable low. At power-up the sensor runs as a comparator with THIGH 80 °C and TLOW 75 °C (±1 °C); the plate model puts the sensor at 75.0 °C at 58.8 V, 12.5 A and the bay ceiling. The non-N part's ALERT pin is rated 6.5 V without a clamp to its supply, so an unpowered sensor leaves the enable alone; the enable divider holds it at 2.3 V or less. The spare comparator channel became the overvoltage comparator (item 3). Stage 2 (thermistor, U_OTP, Q_OTP) stays. Its stop resistor changed from 33 kΩ to 29.4 kΩ 0.1 % (C861288): the 33 kΩ window (88.8–97.7 °C) tripped below the modelled full-load reading. The new window is 93.5–103.0 °C, between that reading (92.1 °C) and the thermistor reading at the 125 °C high-side junction limit (about 104 °C). Both gaps are 1–1.5 K, inside the model's ±15 % uncertainty, so measuring at 58.8 V and 12.5 A and setting THIGH from firmware are open items. With 1 % Basic resistors the window would widen to about 12.5 K and could not fit.

**3. Output disconnect: TPS48111 (C17558994) for the LTC4368-2.** The TPS48111 has no overvoltage pin, so the parked LM2903B channel (renamed U_OV_CMP) compares the divided raw rail (150 kΩ Basic over 28 kΩ 0.1 %) with the stop threshold and drives INP. Trip 12.38–13.16 V (nominal 12.77) against the required 12.35–13.40 V. Turn-off is estimated at 2.8 µs (comparator 1.5 µs, of which only 1 µs typical is published; INP to PD 1 µs maximum; gate discharge 0.3 µs), against 10.5 µs for the LTC4368. A welded high-side switch then lifts the protected rail to 13.94 V at 80 V and 14.04 V at 96.8 V, under the 17 V limit, with the three existing raw capacitors; a fourth is not needed. Reverse blocking (Q_OVP, the 1 mΩ shunt) left: nothing downstream sources 12 V since the USB-C converters left. If an accessory ever back-feeds 12V EXT, it must return. The LTC4368 raw-rail UVLO and the fault readback on expander P3 also left. The gate ramps at 0.8 V/ms nominal through 1 MΩ and 10 nF. The charge pump on a 470 nF bootstrap capacitor may take up to about 60 ms to start from a 12 V VS; that is within the sequencing budget but should be scoped.

**4. One MOSFET type.** Q_BUCK_HS, Q_BUCK_LS and Q_OVP_FWD are BSC070N10NS5 (C534364, 32,142 in stock); the BSC027N10NS5 (1,050 in stock) left. At 12.5 A and 58.8 V this adds 1.46 W against the mixed set (11.74 W against 10.28 W), mostly in the low side and the disconnect. It lowers typical-load heat (3.15 W against 3.55 W at 4.95 A and 42 V) and the hottest junction (112.9 °C against 117.4 °C, because the smaller gate charge cuts high-side and controller loss). The LP2951 gate-bias block stays: without it the LM5146 draws gate charge from 58.8 V and dissipates about 1 W more, lifting the stage-2 thermistor about 4 K into its trip window.

**5. 12V EXT eFuse: TPS259827O** (the logic outlet's part) with a Basic 220 Ω (C22962) limit resistor, 5.86–7.72 A (nominal 6.75 A); the label stays 5.7 A (1.19 times the 4.77 A load). Its 4.5 mΩ switch cuts the heat at 5.73 A from the TPS25970A's 0.85 W to 0.19 W. The XT30 sees 1.94 times the highest limit (D3: 10–20 % over the analysed worst case). A 10 nF retry-delay capacitor was added; retries are unlimited.

**6. Passives.**
- To Basic: the timing pair, the compensation pole capacitor (1 nF X7R; phase margin unchanged at 55.6°), three 100 nF 100 V capacitors, the 0 Ω high-side gate link, the 12V EXT limit resistor, the battery undervoltage divider (150 kΩ over 13 kΩ, 25.8 V on and 24.5 V off nominal) and the overvoltage divider top.
- D_RAW_CLAMP to MBRB20100CT (C7502751, 3,968 in stock).
- Kept: the 0.1 % feedback divider (1 % would make the overvoltage window impossible), C_BUCK_FF in C0G (X7R gives 49.8° with ambiguous crossings), C_BUCK_VCC in X7R (X5R is rated to 85 °C), R_BUCK_ILIM 0.1 %.
- Input ceramics stay at seven. Four would keep the input polymer under its ripple rating (2.72 A of 3.5 A) but put 3.3 W instead of 1.0 W in the 0.44 Ω damper at 58.8 V.

Kept with reasons: the TCA9534 P2 12V EXT-off request (D85 soft-off for a computer, asserted only after the shutdown acknowledgement) and the battery undervoltage cutoff (P32: VBAT_AUX stays live while a pack is attached).

**Not adopted: LM5148 behind a TPS48111 input cutoff with the FC-SE2918-100M.**
- Guaranteeing 12.5 A needs a 2.7 mΩ or smaller peak-limit shunt, which gives a 27.6–29.0 A fault peak, not 21 A; a 21 A ceiling guarantees only 8.7 A.
- The input cutoff needs an overvoltage input, which the TPS48111 lacks (the TPS48110 has one; 135 in stock). Its VS pin and MOSFET still see 96.8 V, which needs a 150 V MOSFET.
- The controller would sit at about 78 V against its 85 V absolute maximum. Its 5 V drive cannot drive the BSC070 (4.8 V plateau), and it adds 0.8–1.0 W at 12.5 A, about seven placements and one or two Extended types.

Heat (model, 12.5 A): 11.74 W at 58.8 V, 10.18 W at 42 V. At the typical 4.95 A: 3.15 W at 42 V, 4.0 W at 58.8 V.

## 150 W supply, two outlets, no fan feeds and no total-current shed (2026-12-06)

Owner: fans move to the logic board; "future robots power computers like a jetson from the 12V EXT"; on the rating, "proceed with 150W". The board now feeds two outlets from one 150 W (12.5 A) supply: the logic outlet and 12V EXT, the computer outlet.

Removed: both fan electronic fuses with their limit resistors and capacitors, the MAX31790 fan controller and its bypass capacitor, the four drive and four speed-signal transistors with their resistors, both 4-pin fan headers, the INA190A3 total-current monitor with its filter, threshold and pull-up resistors, R_LOGIC_ILM_B, eight of the fifteen 2.2 µF input capacitors and one 220 µF polymer on the raw rail. 182 parts became 136.

Kept: both temperature channels (the first sheds 12V EXT, the second turns off the buck and the output switch). The comparator half that compared total current is parked like the spare half of the brake comparator: + input to ground, - input to the 2.5 V reference, output open. D_USB_SHED keeps the thermal leg into the 12V EXT enable; its other cathode is open. The TMP1075 board sensor stays, because the supervisor reads it to set the logic-board fan speed. The enable delay keeps its FAN_EN net name; it now drives only the logic outlet.

Buck, re-derived for 12.5 A:
- Inductor FC-SE2918-100M (C3037600, Extended, 2,504 in stock, about $1.98), 10 µH ±20 %, 2.6 mΩ maximum, 30 A for a 40 °C rise, typical 30 % inductance drop at 32.1 A. It uses the existing three-pad land. The Coilcraft SER2918H-682KL (20 in stock, $8.25) leaves. The SMMS1770-100M was rejected: its sheet limits it to 30 V across the part and the buck applies 46.8 V at 58.8 V.
- Clock 133.3 kHz from a Basic 75 kΩ (C23242). This is the lowest clock at which the first pulse into an output short stays on the inductor's published curve: worst valley 21.9 A plus 94.4 µV·s at the low clock corner gives 31.8 A against 32.1 A. The maker gives that point at 25 °C only. The part's sharp knee suggests a gapped ferrite core, which saturates earlier hot: about 0.78 of the 25 °C current at a 100 °C core, so about 25 A (an estimate from typical power ferrite, about ±5 points). No clock up to 500 kHz keeps the first pulse 10 % under 25 A at 150 W, because the worst valley limit alone reaches 16.5–18.6 A. This is open: see the follow-up below.
- Current limit 649 Ω 0.1 % (C705791, 7,419 in stock): at least 12.61 A average at 30 V over all corners.
- Seven input ceramics keep the input polymer under its 3.5 A ripple rating (3.25 A worst). Two output polymers and the 330 µF liquid part give 616 µF at −20 %; the 80 V high-side short screen gives 16.36 V against the 17 V limit, which needs about 455 µF. Phase margin 45.4° worst with the existing compensation.
- MOSFETs stay. A high-side part with less Miller charge saves little: the BSC098N10NS5 saves 0.08 W at 58.8 V and full load, because most switching loss is the low-side part's output and recovery charge, which a smaller low-side part would trade for conduction loss.
- Loss (maximum Miller charge and gate resistance): 6.1 W at 42 V and 7.2 W at 58.8 V at 12.5 A, against 12.7 W for the 240 W design at 20 A. With the Orange Pi computer (about 4.95 A) it is 2.4 W at 42 V and 3.2 W at 58.8 V, about what the old design lost at that load. The copper strap to the floor plate (P41) was sized for 20 A; the inductor now loses 0.9 W at full load, and rescaling the 240 W thermal solve puts the winding at or below 100 °C at a 40 °C inlet through its terminals alone, against 115 °C, so the strap is not needed there; at a 55 °C inlet it reaches about 115 °C. Decide after measuring (see the layout notes).

Outlets, labelled by voltage and guaranteed current (D105):
- Logic outlet "12V LOGIC 8.5A": one 150 Ω (Basic C22808) gives 8.51–10.81 A. It carries the logic board's 5.61 A plus four 5 W fans (1.67 A, two daisy-chained on each of its two fan headers), 7.28 A, with 17 % margin.
- 12V EXT "12V EXT 5.7A": 910 Ω (C23264) gives 5.73–6.81 A. It carries a Jetson capped at 45 W and an L2 lidar at 10 W at the 11.53 V low line, 4.77 A, with 20 % margin.
- The two limits add to 17.6 A, above the rating. That much can flow only with a fault on one outlet while the other runs near its limit. The buck then holds its valley current limit and, after 128 cycles in limit, enters hiccup, which drops both outlets until the fault clears. That is acceptable for a fault; normal loads stay inside the rating.

Link: the 150 W supply draws 5.2 A at 30 V (150 W plus 5.5 W loss), so the link power plug reads "LINK PWR 5.2A". Each pole has one XT30(2+2) contact, rated 15 A in the Amass drawing: 5.2 A against 15 A.

Follow-up, open: the hot first pulse. A part with more saturation headroom meets 10 % under its hot point. The MTP2915-6R8MC (Coilmx, C881788, Extended, 1,187 in stock; 6.8 µH ±20 %, 2.0 mΩ, 40 A typical for a 20 % drop, 31.2 A hot by the same 0.78) does it from 240 kHz: a 665 Ω limit (C861514) gives a 28.2 A peak. Loss rises to 7.3 W at 42 V and 9.3 W at 58.8 V at 12.5 A, 3.2 and 4.5 W at the Orange Pi load (+1.2 to +2.1 W). With 6.8 µH the existing compensation gives at least 52.4° phase margin, crossover 2.2–10.7 kHz across the modeled corners, and four input ceramics suffice. The D81 short screen then needs 675 µF, so C_RAW_4 returns (792 µF). Its terminals land on the existing pads, but its 28 × 27 mm body fills the corners the current land leaves free and overlaps C_RAW_3 by about 6 mm (`tools/out/pdn2/outlets-work/mtp-collision.png`). Moving C_RAW_3 and its raw-rail copper is a layout change beyond this edit, so it waits for a decision.

Board: changes are local. The removed parts, their copper and their zones went; the board's finisher router joined the two re-assigned comparator pins. Each outlet label now sits under its own plug. The old board, sources and notes are in `superseded/before-140w/`.

## D102 link, and XT60 leaves Tinfox (2026-12-06)

Owner: "sure, switch to XT30 2+2 and JST GH"; and, for the logic feed, "proceed".

The board-to-board link moves from one 16-pin Mini-Fit Jr (DLL-5569-16AW, C22365661) to two plugs, the same parts on both boards, wired pin n to pin n:

| Plug | Pins | Why this order |
|---|---|---|
| `J_LINK_PWR` XT30PW(2+2)-M.G.B, C19268030, Extended, 68,250 in stock | 1 VBAT_AUX, 2 ground, 3 and 4 the arm loop out and back | The pin roles are fixed by the part: plus, minus, and two signal contacts beside the minus. A shorted loop pin touches only ground or the other loop pin, which opens the loop (motors off). |
| `J_LINK_SIG` JST GH 5, SM05B-GHS-TB(LF)(SN), C189896, Extended, 22,541 in stock | 1 AUX_EN, 2 ground, 3 SDA, 4 SCL, 5 +5V_LINK | AUX_EN has only ground beside it: a short there turns the computer supply off (obvious), never on. A short to 5 V or a pulled-up bus line could back-feed SYS_PWR_EN through D_AUX_OFF. +5V_LINK is at the end, beside SCL only; its 100 ohm feed limits that short to 54 mA and stops the bus (obvious, harmless). |

Gender: VBAT_AUX is live whenever the pack is connected, master on or off (LM5050 OFF pin grounded, fuse feed unswitched). The live end would normally take the female, but no right-angle female XT30(2+2) board part is sold, so both boards carry the male (the leg-outlet part). The pins sit inside the XT30 shroud; undo the link with the battery out.

Cable (buy or make): two Amass XT30(2+2)-F.G.B plugs (C19268028), 16 AWG 200 C silicone on pins 1 and 2 (one wire per pole: about 104 C at 27 A, 1.35 x the 20 A F_AUX, by the D45 wire model; 16 AWG is the largest the XT30 cup takes), 24 AWG on pins 3 and 4. GH: a same-direction 5-way GH cable, 30 AWG. Its ground wire parallels the 16 AWG return and takes at most R16/(R16+R_GH) of it: 3.7 % (0.56 A at 15 A) at 30 AWG, against 9 % (1.34 A, over the 1 A GH contact) at 26 AWG.

One XT30 contact per pole carries the feed (owner's choice of part): 15 A rated against 9 A at the 240 W rating, 5.2 A since the 150 W rating, well inside D3. Soft rules relaxed, with reasons: the link plugs keep the LINK service rule (40 mm screw, rarely undone, battery out) instead of the 25 mm XT rule; the GH signal ground is a second board-to-board ground path beside the power return (D81 asks for one), carrying at most 3.7 % of it.

Logic feed: `J_UMBILICAL_PDN_XT60` is now an XT30PW-F (XT30PW-F20.G.Y, C2913282, Extended, 78,363 in stock), the same part as `J_PDN_EXT_XT30`, on the same east edge with the same mating direction. It is rated 15 A against the 10.7 A logic load of the time (7.28 A since the 150 W rating), inside D3 (owner's choice). The reference keeps its XT60 name because `logic/verify.py` looks it up by name. The logic board's mating XT60PW-M is unchanged until the logic agent finishes.

Results: DRC with schematic parity gives 0 errors, 0 unconnected and 0 parity. There are 16 warnings, against 22 before. Post check (`tools/out/pdn2/post.json`):
- Link to buck: 1.41 mΩ, previously 1.26 mΩ; 13.4 mV at 9.5 A.
- Buck to link return: 0.22 mΩ, previously 0.14 mΩ.
- Logic fuse to the XT30 (the 17.5 A strip): 0.620 mΩ, previously 0.635 mΩ; 10.8 mV.
- No via is over its limit. The copper peak rise is 14.2 K, previously 14.3 K.

Space freed:
- Link: the courtyards drop from 796.2 to 394.7 mm², freeing 401.5 mm².
- Logic outlet: 30.6 mm² of courtyard. The 23.5 mm service pitch sets that courtyard, so most of the smaller body's saving stays as hand room.

The link label now reads "LINK PWR  20 A". The longer "LINK TO BOARD 1" text read as "1+" against the plug's pin-1 mark.

Files:
- Script: `layout/pdn2/link_xt30.py pdn2`.
- Previous board: `layout/pdn2/ref-before-link/`.
- Previous sources: `superseded/before-link-xt30/`.
- Renders: `layout/pdn2/renders/link/`.

## D81 parts availability before the 240 W revision

The board now uses the pin-compatible LM5146-Q1, a stocked listing for the identical low-side and disconnect MOSFETs, and the exact MSOP-10 LTC4368-2 assembly listing. The BOM corrects the catalog codes for the buck timing, gate, feed-forward and bypass parts and the protection dividers. The buck current limit remains at least 26.07 A at 30 V input. The maximum calculated overvoltage threshold is 13.38 V with resistor drift included.

The fan PWM transistors, USB-C bootstrap capacitors and USB-C cutoff trim now use Basic parts. The 4.7 Ω cutoff trim yields a 12.95–14.01 A threshold. The [parts availability audit](../layout/pdn2/parts-availability.md) records the part codes, observed stock and remaining sourcing constraints.

## 12 V load budget

The supply is rated 150 W at 12 V (12.5 A). Worst case is every load at its peak at once.

<!-- 12V-BUDGET START -->
| Load | A |
|---|---|
| Logic board with both 15 W camera ports | 6.04 |
| Fans on the logic board, four at 5 W (three planned) | 1.67 |
| Logic outlet worst case | 7.71 |
| 12V EXT: Jetson at 45 W and L2 lidar at 10 W, 11.53 V | 4.77 |
| Worst case, every load at its peak | 12.48 |
| Supply rating | 12.50 |
<!-- 12V-BUDGET END -->

The table holds the logic board's figures (its `CHANGES.md`: 6.02 A since D81, 6.04 A since logic L79 on 2026-12-09, when USB-C port 1 moved to the logic board's 5 V bank 2, which is set 59 mV higher). Every load at its peak at once is 12.48 A against the 12.5 A rating, or 12.56 A if the four fans draw constant power at 11.4 V; 12.06 A with the three planned fans. This happens only when the logic board, both cameras, every fan and the Jetson peak together; ordinary use sits far lower (below). The owner accepted it on 2026-12-07: "accept the PDN2 power budget" (P45). If they do peak together, the buck holds its current limit (at least 12.51 A average at 30 V) and after 128 cycles in limit enters hiccup, dropping both outlets until the load falls. Nothing is damaged.

The INA190A3 total-current shed was removed with the 150 W rating: the outlet limits and the buck's own limit now bound an overload. The TMP1075 ALERT sheds 12V EXT at its limit (THIGH 92 °C written by firmware at STARTING, 80 °C at power-up); the thermistor stage that turned off the buck and the disconnect left on 2026-12-07, and the LM5146 and eFuses keep their own thermal shutdown. The [floor plate interface](../layout/pdn2/NOTES.md#floor-plate-interface) and [thermal acceptance results](../layout/pdn2/report-noiso.md#thermal) specify the mounting and cooling conditions.

## Operating loads

Estimates for the two computer configurations. The Orange Pi configuration has nothing on 12V EXT.

| Amps at 12 V | Orange Pi only | Jetson |
|---|---|---|
| Orange Pi 3 A at 5 V | 1.4 | 0 |
| Rest of logic, guess | 1.4 | 1.4 |
| Two cameras, 5 W each, guess | 0.9 | 0.9 |
| Three fans at 5 W | 1.25 | 1.25 |
| Jetson at 45 W, on 12V EXT | 0 | 3.9 |
| L2 lidar at 10 W, on 12V EXT | 0 | 0.87 |
| **Total** | **4.95** | **8.32** |

## D85 soft start and power release

The LM5146 charges the raw rail in 8.0 ms nominal. Its 100 nF soft-start capacitor and the fitted raw capacitance bound the charging current at 3.73 A. A Basic 47 nF gate capacitor and the existing 22 kΩ series resistor limit the LTC4368 output turn-on. The pass MOSFETs share sources and oppose each other's body diodes. The added MOSFET blocks charge from the protected rail into the buck when the gate is off.

A 22 µF capacitor delays the logic and fan enables at least 148 ms from the start of the protected-rail rise. The three branches use 10 nF slew capacitors. The USB-C eFuse retains its 10 nF capacitor. The logic-board Orin eFuse retains its own slew capacitor. P27 sets the connection capacitance allowance.

At a normal off request the supervisor asserts P2 on the 0x20 expander and stops the USB-C heartbeat. An AO3400A pulls the fast-charge eFuse enable low independent of the current and temperature cutoffs. P2 defaults inactive at reset so the supervisor can program the charging controllers. This board keeps the computers and fans powered while the motor core maintains the link feed, 5 V reference supply and AUX_EN. The motor core must implement its own timeout and release. P28 records the interface and undervoltage limits.

The spare LM2903B channel compares a divided battery voltage with the thermostat reference. Positive feedback sets 24.0 V falling and 25.0 V rising nominal. The LTC4368 opens at 10.52 V falling on the raw rail. It rearms at 11.05 V nominal after 22–45 ms of valid supply. The output switch blocks reverse flow into the raw rail after cutoff.

The schematic and board contract retain the Basic 4.7 nF feed-forward capacitor. See the startup calculation, assembly stock and pending bench checks in the [D85 report](../layout/pdn2/report-noiso.md#soft-on-and-soft-off).

## Bay plate thermal revision

The 146 × 76 mm board fits the Coilcraft SER2918H-682KL without changing the USB-C plug row spacing or trim. The lower switching frequency and protected 11.36 V gate-bias supply reduce switching and internal regulator heat. The 40 V reverse-blocking switch reduces output loss. The forward switch still blocks the full battery fault voltage. Both pass MOSFETs use opposing body diodes. The buck still delivers 20 A electrically.

The current cutoff senses the complete protected 12 V feed. It sheds USB-C at 16.67–18.17 A, with hysteresis greater than the USB-C branch current limit. At a rising battery voltage above normal use, an independent comparator opens the USB-C eFuse directly. Both computer configurations retain their full loads at 42 V. The 16.63 A branch allocation remains as specified by D84.

The body bay uses the existing buck spreader and two additional raised faces, with insulating compression pads at the buck, disconnect and USB-C. The model uses the chassis study's 1.9 K/W plate-to-inlet-air bound, 1.68 L/s airflow and 40 °C inlet. The updated thermal report records temperatures, stock, model assumptions and the checks still required on hardware. [Bay thermal report](../layout/pdn2/report-noiso.md#thermal)

## JLCPCB stock follow-up

The LM5146-Q1 valley current-limit check now uses the datasheet's −8 mV and +3.5 mV comparator limits and the regulated-voltage corners. The 430 Ω resistor allowed a modeled peak above the fitted inductor's 45.9 A saturation point. Fit a 402 Ω thin-film resistor, C666875, rated 0.1% and 25 ppm/K. The calculated minimum average current limit is 20.12 A at 30 V, and the modeled peak is 45.64 A at 80 V. The footprint is the existing 0603. [LM5146-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), [Assembly inventory](https://jlcpcb.com/partdetail/C666875)

## Winding and cold-loop margins

Three 220 µF polymers and one 330 µF liquid capacitor now populate the raw rail. The existing footprints fit both parts. The mixed bank gives 792 µF at initial minimum tolerance and cuts the maximum raw-bank charging current from 3.73 A to 2.80 A. The revised Type III compensation yields at least 52.06° of modeled phase margin at −20 °C and 85 °C, including a fivefold cold rise in liquid ESR. The 220 Ω feed-forward resistor joins the two existing fan-limit trim resistors on the Basic C22962 listing. [Phase margin and sourcing](../layout/pdn2/report-noiso.md#inductor-and-cold-loop-margins)

The 5 mΩ Kelvin shunt and 976 Ω trip resistor supersede the 2 mΩ and 402 Ω pair. The new values keep the 30 V minimum average trip above 20 A and bound the modeled coincident first-pulse peak to 45.14 A at 25 °C. The D87 inductor stays in its footprint. An electrically insulated copper strap carries heat from its exposed winding to the bay plate through H_THERM_3. The model gives 106.65 °C at 42 V and 20 A, an 18.35 K margin. Qualify the strap and the hot first-pulse inductance on the first assembly. [Floor plate interface](../layout/pdn2/NOTES.md#floor-plate-interface)

The whole-output thermostat uses 0.1%, 25 ppm/K parts for its 33 kΩ and 120 kΩ divider. The new tolerance bounds give 88.83–97.68 °C at the same nominal setpoint. The brake-shed edge keeps the guaranteed loads enabled in the mounted model. The post-layout copper, thermal and DRC checks pass. [Mounted results](../layout/pdn2/report-noiso.md#mounted-thermal-results)

The fitted inductor and output-protection controller still fall below the 1,000-unit assembly threshold. The stock report records the candidate loss and saturation checks and the protection functions that still need a qualified circuit. [Stock report](../layout/pdn2/report-noiso.md#jlcpcb-stock-follow-up)

## Fault-current and protection-controller swap

The motor short drives the auxiliary feed above 58.8 V in SPICE. Aligning the excursion with the longest applicable switching pulse gives 112 µV·s against the 58 µV·s lower-inductance budget to the C881788 data limit. The LM5146 hiccup starts after 128 consecutive current-limit cycles. Its first-pulse clamp has no guaranteed maximum pulse width in the datasheet. The fitted inductor remains in the BOM pending a first-pulse fault bound for a stocked part.

The staged TPS48111 circuit uses the existing opposing FETs, adds 24 components and retains the 2.15 A calculated startup charging current. The first-pulse fault calculation, stock and remaining TPS48111 checks are in the [report](../layout/pdn2/report-noiso.md#first-pulse-fault-current-and-swaps).

## Input ripple and 45 W USB-C review

The original input reservoir exceeded its ripple rating. The input ceramics and polymer branch described below replace it. The initial USB-C check screened a range of efficiency values before the converter loss was split among the package and external parts. D87 still needs a decision on the low-stock USB-C converter. [Review results](../layout/pdn2/report-noiso.md#neon-review-fixes)

The USB-C heat path and two hardware temperature inputs are fitted. I²C skirts the USB-C switch copper, the seven listed stubs are removed and the link has polarity markings. Hot package loss from the vendor curves puts both 45 W fixed profiles below 135 °C, including the retained input reservoir’s ripple heat. All fixed profiles are preserved. [Updated review results](../layout/pdn2/report-noiso.md#neon-review-fixes)

## Input damping, front assembly and fault telemetry

The motor core ramps the feed after the link is mated. The computer input uses fifteen ceramics and a 220 µF polymer behind 0.44 Ω. At 2.0 V/ms, maximum capacitive inrush is 0.612 A. The feed requires 0.50–2.30 µH total series inductance to meet the modeled switching-ripple limits. [Motor-core feed requirements](../layout/pdn2/NOTES.md#motor-core-feed-requirements)

All eight underside parts move to the component face. The LM2903B now handles brake shedding. An added 10 kΩ pull-up routes LTC4368 FAULT to P3 on the telemetry expander. The 45 W USB-C profiles and board outline are preserved. [Review results](../layout/pdn2/report-noiso.md#neon-review-fixes)

## Part temperature limits and Kelvin pickups

The six-layer Tg155 stackup sets a 130 °C board-surface limit. The power MOSFETs have a 125 °C junction limit (P38, our target; the BSC070N10NS5 maximum is 150 °C, Infineon Rev. 2.3 Table 2, corrected 2026-12-07 from 175 °C). The verification retains the separate reservoir, winding, damping-resistor and USB-C ratings. The buck and output disconnect use shunt-pad Kelvin routes. The brake and thermistor comparators use the existing hardware shutdown paths.

## Buck review acceptance

The positive pad of C_BUCK_HOT now has a 2.15 mm, 1.75 mm-wide connection to the high-side drain. A third ground stitch connects the bypass return to the planes. The gate and protected-rail routes use In3 and In2. In1 and In4 each retain a connected ground fill under the switch node, with no signal traces crossing its projection. [Routing rules and checks](../tools/out/pdn2/routing-drc.json), [LM5146 layout guide](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf)

The 6.8 kΩ trim gives at least 1.15 V LP2951 headroom at 20 A and 8.29 V at LM5146 VCC. The protected-rail supply saves about 0.40 W at 42 V relative to internal bias. The 220 mΩ high-side gate resistor offsets the extra switching loss from reduced gate voltage. [Bias check](../tools/out/pdn2/verify.log), [LP2951 data](https://www.onsemi.com/pdf/datasheet/lp2950-d.pdf)

The 42 V, 20 A case gives 116.65 °C board surface, 113.41 °C hottest MOSFET junction and 124.91 °C winding. The 20 A copper solve gives 12.61 K maximum rise and zero overloaded vias. The −20 °C phase margin and installed winding temperature require bench validation. [Review results](../layout/pdn2/report-noiso.md#last-review-items)

## Pre-fab audit: U_BUCK pin-1 mark (2026-12-05)

`U_BUCK` (LM5146, VQFN-20 RGY) had no pin-1 mark on silk or fab. `layout/pdn2/pin1_buck.py` adds board graphics, as for the MPQ4242B dots, so the footprint still equals its library:

| Layer | Mark | Position |
|---|---|---|
| F.SilkS | Filled dot, 0.20 mm radius | (33.75, 54.05): 0.60 mm W, 0.45 mm N of pad 1 (EN/UVLO); 0.24 mm to the pad-1 mask opening, 0.31 mm to the BUCK_RT via |
| F.Fab | 0.5 mm chamfer across the pin-1 body corner | (34.25, 54.75) to (34.75, 54.25) |

KiCad DRC with parity: before 0 errors / 0 unconnected / 0 parity, 36 warnings; after the same, 36 warnings (no new silk warning).

## 45 W Jetson cap: USB-C shed threshold (2026-12-05)

Owner: "orin nano / orin nx. cap at 45W." The logic board's Orin eFuse maximum falls from 7.02 A to 5.04 A, so the D84 guaranteed load falls from 16.63 A to 14.65 A. Two resistors lower the total-current shed by the same 1.98 A. `layout/pdn2/total_trip_45w.py` makes the change; it is rerunnable from `layout/pdn2/ref-before-45w/`.

| Part | Before | After | LCSC | Class | JLC stock (2026-12-05) |
|---|---|---|---|---|---:|
| R_TOTAL_GND | 14k 1 % (C22803, Extended) | 8.2k 1 % 0603WAF8201T5E | C25981 | Basic | 464,342 |
| R_TOTAL_HYS | 11k 1 % (C25950, Extended) | 5.6k 1 % 0603WAF5601T5E | C23189 | Basic | 726,648 |

| Quantity (`protection.thresholds`, all tolerance corners) | Before | After | Requirement |
|---|---:|---:|---|
| Shed (trip) | 16.67–18.17 A | 14.75–16.17 A | low corner ≥ 14.65 + 0.033 A |
| Re-arm | 9.05–11.43 A | 5.89–8.43 A | — |
| Minimum hysteresis | 6.16 A | 7.04 A | ≥ 5.97 A (USB-C limiter maximum) |
| Buck loss at the shed high corner, 42 V (`buck_analysis.losses`, maximum Miller charge, 125 °C winding) | 10.82 W | 9.03 W | — |
| Same at the 46.63 V brake-shed edge | 11.07 W | 9.27 W | — |
| Same with USB-C off at the guaranteed load, 42 V | 9.43 W | 7.82 W | — |

The owner's 39 W assumes 3.75 A of Jetson load. The guarantee has to hold at the eFuse maximum (5.04 A), so the shed falls by 23.8 W, not 39 W. The 20 A converter rating, the brake shed and the thermostats are unchanged. The D84 load constants in `bay_thermal.py` and `d84_thermal.py` now use 10.65 A of computer load and a 14.65 A guaranteed load. The mounted thermal solve was not rerun.

KiCad DRC with parity: before, 0 errors, 0 unconnected and 0 parity, with 36 warnings; after, the same. [DRC](../tools/out/pdn2/total-trip-45w/)

## 12V EXT outlet replaces the USB-C PD section (2026-12-05)

Owner: "it's meant for small computers. how about this: can this circuit be replaced with extensibility in mind? can a through hole XT30 (or XT60) footprint be added in this place?"

`layout/pdn2/ext_outlet.py` patches the board from `layout/pdn2/ref-before-ext/`. It removes 88 parts: 87 move with their copper to the optional usbpd board (`../usbpd/`), and R_USBC_ILM2 is dropped. It adds J_PDN_EXT_XT30 (Amass XT30PW-F, C2913282, silk "12V EXT", + and −) and D_EXT_CLAMP (B5819W, C8598, Basic) on the outlet.

- U_USBC_EFUSE (TPS25970A) stays. R_USBC_ILM is 1.2 kΩ, so I_LIM = 5747/R gives 4.34–5.17 A at the datasheet corners (4.79 A nominal). The physical bound is 20 − 14.65 = 5.35 A. The outlet rating is 4.3 A (about 52 W). Worst-case continuous current is 5.17 A.
- The shed rule is unchanged: 14.65 A guaranteed, shed at 14.75–16.17 A. Its 7.04 A hysteresis exceeds 5.17 A.
- U_USB_IOX stays: P2 is the 12V EXT off request (Q_USB_SEQUENCE_OFF, P28) and P3 the LTC4368 fault input. P0, P1 and P4–P7 are unconnected and driven low by firmware. The port enable and fast-charge off functions went with the PD ports.
- `verify.py` replaces the PD offer, heartbeat and CC checks with outlet checks. The thermal models (`bay_thermal.py`, `d84_thermal.py`) use the 35 °C design inlet (D92), the outlet at 4.3 A in the computer cases and at 5.17 A in the rated case.

## Board temperature sensor for fan control (2026-12-05)

Owner request: the supervisor reads this board's temperature and sets the fan speed through the MAX31790. `layout/pdn2/board_temp.py` patches the board from `layout/pdn2/ref-before-temp/` and adds two parts. The existing routing finisher connected the new pads; no other copper changed.

| Part | Value | LCSC | Class | JLC stock (2026-12-04 lookup) |
|---|---|---|---|---:|
| U_BUCK_TEMP | TMP1075DGKR, as U_PDN_TEMP on pdn | C2864807 | Extended | 20,316 |
| C_BUCK_TEMP | 100 nF 50 V X7R 0603 | C14663 | Basic | 34,378,633 |

- **Address 0x4A.** A1 is tied to 3.3 V and A2 and A0 to ground. The supervisor bus already holds 0x20, 0x21, 0x22, 0x2E, 0x3C, 0x40 and 0x48, the pdn TMP1075. Only the middle address pin is high, so the address does not depend on which end pin is taken as the low bit.
- **ALERT is unconnected.** U_USB_IOX P4–P7 have no internal pull-ups, so an alert input there would need an extra resistor. The supervisor polls the temperature register instead.
- **Placement.** The sensor sits on the front ground pour at (42.8, 33.9), just north of the buck input bank and about 15 mm from Q_BUCK_HS. The pour connects to the In1 ground plane, which spreads the buck heat. A position south of the low-side switch would be closer to the shunt, but its I²C would have to cross the switch node and the gate routes. SDA, SCL and 3.3 V join the bus at U_USB_IOX, about 5 mm away.
- **Readings.** The sensor measures the board near the buck, not the MOSFET junction. Under load, it reads below the RT_BUCK thermistor beside the high-side drain. RT_BUCK and the LM2903B thermostat remain the hardware over-temperature path. Calibrate the fan curve against RT_BUCK on the first assembly.
- **Neon cut #5.** None of the listed low-use Extended parts remain on pdn2. The EXT change dropped R_USBC_ILM2 (38.3 Ω). The 220 nF parts are Basic C21120, and the MPQ4242B units moved to usbpd. No parts were swapped.

`verify.py` passes and includes the bus membership, wiring and free-address checks. KiCad DRC with parity reports 0 errors, 0 unconnected items and 0 parity errors. It also reports 25 warnings, the same count as the reference board. [DRC](../tools/out/pdn2/routing-drc.json)
