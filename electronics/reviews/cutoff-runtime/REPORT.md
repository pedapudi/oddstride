# Runtime against the loaded undervoltage cutoff

The motor core cuts the motors off when the battery voltage, averaged over about 1 s by the INA237, falls below a set level (pdn decision P60; the level is 2.8 V per cell today, decision D96). The question is how much run time each cutoff level from 3.0 down to 2.5 V per cell gives Tinfox, and whether the earlier claim holds that only "a few percent" of the charge lies between 2.8 and 2.6 V.

## Findings

- **At room temperature and walking currents, the claim holds.** The gain from lowering the cutoff is small but real. Going from 3.0 V to 2.8 V gives 3–4 % more run time, to 2.7 V 4–5 %, and to 2.5 V 5–6 %. Between 2.8 and 2.6 V lie 1.7–2.1 % of the charge. These figures are for a fresh cell at 23 °C carrying 3–8 A, which is Tinfox standing or trotting on two packs (Molicel P45B curves; a Samsung 40T, the second cell, shows less).
- **Under heavy load the claim fails.** At 20 A per cell, the level Tinfox's crouch-jump reaches in its hottest 1 s window on two packs, 2.8 to 2.6 V holds 3.3 % of the charge. Going from 3.0 to 2.7 V then adds 7.6 % run time, and 3.0 to 2.5 V adds 9.5 %.
- **In the cold under heavy load it fails badly.** For a Samsung 40T at −20 °C and 20 A, 3.0 V leaves 26 % of the charge in the cell. Going from 3.0 to 2.8 V adds 22 % run time, to 2.7 V 26 %, and to 2.5 V 31 %; 2.8 to 2.6 V holds 6.5 % of the charge. In the cold at a moderate 4.5 A, the P45B shows the opposite: 3.0 to 2.5 V adds only 3–4 %, because the cell warms itself and its end-of-discharge drop stays steep.
- **The rest-voltage reasoning behind the claim is right only at low current and room temperature.** A loaded cutoff trips when the cell's rest voltage has fallen to about the cutoff plus the current times the cell's resistance. With 0.1 V of sag a 3.0 V cutoff acts like a 3.1 V rest cutoff (9 % of the charge left); with 0.3 V it acts like 3.3 V (17 % left). At −20 °C the measured curves leave far less than this rule predicts at 4.5 A and somewhat less at 20 A, because the cells warm themselves.
- **Lower cutoffs cost cell protection, and the core watches only the string average.** It reads ten series cell groups as one voltage. When the average reaches 2.8 V, a group with 2 % less capacity than the others is already at 2.6–2.7 V. At an average of 2.7 V or lower, that group is below the cell makers' 2.5 V limit. The per-pack check (P60) guards against a weak pack; nothing guards a single weak group.
- **Recommendation from this evidence:** keep 2.8 V for normal running. Below 2.8 V the run-time gain at walking currents is 1–2 %, while a slightly weak cell group goes under 2.5 V. A 3.0 V cutoff would cost Tinfox 3–4 % of run time when walking at room temperature, and up to a fifth of the run time in a cold winter with heavy work.

How sure: high that the claim holds at room temperature and walking currents, because two makers' measured curves agree to within a few points and the result moves little with current. Medium for the heavy-load figures, which come from one cell's curves. Low for cold running at Tinfox's own walking currents (3–8 A per cell): the data exist only at 4.5 A for one cell and at 20 A for another, and they disagree by a factor of six. The robot's current comes from a scripted gait, not a measured one.

## Table: charge and energy delivered to each loaded cutoff

Each entry is the percentage of the same discharge continued to 2.5 V, then the charge and energy delivered by one pair of FORGE 8.0 packs in series (10S2P). The four-pack column under "The robot's current" is kept for reference only; no robot carries four packs (D96). The pair is scaled as 8.0 Ah and 288 Wh to 2.5 V at a low rate and 23 °C (Milwaukee's rating, 8 Ah × 18 V × 2). The robot rows are explained under "The robot's current".

| Cell, temperature, current per cell (robot case) | 3.0 V | 2.9 V | 2.8 V | 2.7 V | 2.6 V | 2.5 V |
|---|---|---|---|---|---|---|
| P45B, 23 °C, 3 A (trot, cool windings, two packs) | 94.1 %, 7.39 Ah, 275 Wh | 96.3 %, 7.56 Ah, 280 Wh | 97.8 %, 7.68 Ah, 284 Wh | 98.8 %, 7.76 Ah, 286 Wh | 99.5 %, 7.81 Ah, 288 Wh | 7.85 Ah, 289 Wh |
| P45B, 23 °C, 8 A (trot, hot windings, two packs) | 92.9 %, 7.26 Ah, 267 Wh | 95.4 %, 7.46 Ah, 273 Wh | 97.3 %, 7.61 Ah, 277 Wh | 98.5 %, 7.71 Ah, 280 Wh | 99.4 %, 7.77 Ah, 281 Wh | 7.82 Ah, 283 Wh |
| P45B, 23 °C, 20 A (jump, hottest 1 s, two packs) | 89.4 %, 7.05 Ah, 252 Wh | 93.0 %, 7.34 Ah, 260 Wh | 95.7 %, 7.55 Ah, 267 Wh | 97.7 %, 7.71 Ah, 271 Wh | 99.0 %, 7.82 Ah, 274 Wh | 7.89 Ah, 276 Wh |
| P45B, 0 °C, 4.5 A | 96.7 %, 7.22 Ah | 98.1 %, 7.33 Ah | 99.0 %, 7.40 Ah | 99.6 %, 7.44 Ah | 99.8 %, 7.46 Ah | 7.47 Ah |
| P45B, −20 °C, 4.5 A | 95.3 %, 6.82 Ah | 97.5 %, 6.98 Ah | 98.7 %, 7.06 Ah | 99.3 %, 7.11 Ah | 99.7 %, 7.14 Ah | 7.16 Ah |
| 40T, −20 °C, 20 A | 73.6 %, 5.65 Ah | 84.5 %, 6.48 Ah | 91.6 %, 7.02 Ah | 95.5 %, 7.32 Ah | 98.1 %, 7.53 Ah | 7.67 Ah |

Run-time gain over a 3.0 V cutoff, as energy (at constant power, run time follows energy), with the added Wh for one pair:

| Case | 2.9 V | 2.8 V | 2.7 V | 2.6 V | 2.5 V |
|---|---|---|---|---|---|
| 23 °C, 3 A | +1.9 %, +5 Wh | +3.1 %, +9 Wh | +4.0 %, +11 Wh | +4.4 %, +13 Wh | +4.8 %, +14 Wh |
| 23 °C, 8 A | +2.3 %, +6 Wh | +3.9 %, +10 Wh | +4.9 %, +13 Wh | +5.6 %, +14 Wh | +6.0 %, +16 Wh |
| 23 °C, 20 A | +3.4 %, +8 Wh | +5.9 %, +15 Wh | +7.6 %, +19 Wh | +8.8 %, +22 Wh | +9.5 %, +24 Wh |
| 0 °C, 4.5 A | +1.2 %, +3 Wh | +2.0 %, +5 Wh | +2.4 %, +6 Wh | +2.6 %, +7 Wh | +2.7 %, +7 Wh |
| −20 °C, 4.5 A | +2.0 %, +5 Wh | +3.1 %, +7 Wh | +3.6 %, +8 Wh | +3.9 %, +9 Wh | +4.0 %, +9 Wh |
| −20 °C, 20 A (40T) | +13.7 %, +25 Wh | +22.1 %, +40 Wh | +26.4 %, +48 Wh | +29.1 %, +53 Wh | +30.8 %, +56 Wh |

Notes on the table:
- The 23 °C rows are exact integrals of Molicel's vector curves, interpolated linearly in current between the measured 2.25, 4.5, 10 and 20 A curves. The 2.5 V column can exceed 288 Wh by about 1 %: different test cells differ by that much.
- The cold energy gains value the added charge at the mean of the two cutoffs, and the 3.0 V energy at the chart's average cell voltage (3.5 V at 0 °C, 3.35 V at −20 °C and 4.5 A, 3.2 V for the 40T). They are good to about a twentieth of the gain.
- The cold Ah are scaled against the same cell type's 23 °C discharge at the same current. The two cold columns at −20 °C come from different cells, so they bracket the robot's cold walking case rather than measure it.
- The P45B at 45 A and above stops at about 3.15 V on its 80 °C cut-off, so no current above 30 A appears in the table.

![End of discharge](figures/knee.png)

*Left: Molicel P45B at 23 °C, cell voltage under constant current against the fraction of the same curve's charge to 2.5 V. Right: the same fraction at each cutoff for the P45B at 4.5 A (23, 0 and −20 °C) and the Samsung 40T at 20 A and −20 °C.*

## The cell

Which cell is in a FORGE 8.0 is not confirmed. Two sources name Ampace: a blog names the JP40, and a pack owner names the maker without a photo (`electronics/BATTERIES.md` [6], [7]). No teardown with a readable cell marking was found. Ampace's own specification calls the part "21700A"; only the hosting file name says JP40.

Ampace's specification gives tables to 2.5 V and no curves [A-SPEC]:
- 40 A delivers 98 % of the 0.8 A charge to 2.5 V (p. 6, 5.1.3).
- At 40 A, −20 °C delivers 90 % of the 25 °C charge, and 0 °C 95 % (p. 6, 5.1.2).
- AC resistance is at most 4 mΩ (p. 5, 4.14).

The curves therefore come from two comparable 4–4.5 Ah high-drain 21700 cells whose makers publish them:
- **Molicel INR-21700-P45B** (4.5 Ah, 45 A): discharge at 0.9–54 A at 23 °C, at 4.5 A from 60 to −40 °C, and pulse resistance against charge [M-DECK].
- **Samsung INR21700-40T** (4.0 Ah, 35 A): discharge at 5–40 A at 23 °C and at 20 A at −20 °C [S-DECK].

The JP40's resistance is about half the P45B's: AC at most 4 mΩ [A-SPEC] against 7 mΩ typical [M-DECK slide 3]. A bench tester reports 5.4 mΩ DC for the JP40 (Battery Mooch, cited in a forum search summary; not opened). Sag scales with current times resistance, so to first order a JP40 at a given current behaves like a P45B at half that current. At 3–8 A that changes the table by less than a point, because the P45B's percentages barely move between 2 and 8 A. The shape of the last few percent also differs between cells. At 5 A, 3.0 V leaves 3.4 % of the 40T's charge in the cell against 6.0 % for the P45B. The P45B figures are therefore the larger of the two estimates of what a lower cutoff gains.

## The robot's current

`robot_current.py` reruns Tinfox's scripted MuJoCo scenarios (`electronics/sim/scenarios/REPORT.md` section 4) through the validated RS06 battery-power model (section 3). The traces reproduce the committed work figures exactly. Two ends bound the unpublished losses: cool windings (25 °C, no driver loss) and hot windings (145 °C, the winding limit, with gear, driver and drag losses). Real sustained walking lies between them. Electronics add 30 W, an unmeasured guess; 15 W or 60 W shifts these currents by 0.1–0.3 A per cell. Per-cell current is battery power divided by the bus voltage (28 V, 2.8 V per cell) and by the number of cells in parallel: 2 for one pair of packs, 4 for two pairs.

| Activity (1× gains) | Battery power, cool to hot windings | Per cell, two packs (10S2P) | Per cell, four packs (10S4P) |
|---|---|---|---|
| Standing | 74–164 W | 1.3–2.9 A | 0.7–1.5 A |
| Trot in place | 156–398 W | 2.8–7.1 A | 1.4–3.6 A |
| Trot forward, about 0.4 m/s | 184–467 W | 3.3–8.3 A | 1.6–4.2 A |
| Trot down a 15° slope | 113–306 W | 2.0–5.5 A | 1.0–2.7 A |
| Crouch-jump, hottest 1 s window | 464–1292 W | 8.3–23 A | 4.1–12 A |

Every robot, Tinfox included, carries at most two packs (owner, 2026-12-09; D96). The four-pack column is kept for reference only.

The cutoff acts on the 1 s average, so a jump late in a discharge sets the current at which it trips. If the trip latches, as P60's wiring of ALERT to FAULT_N suggests, a robot that jumps runs to the jump-current row of the table, not the trot row.

The FORGE 8.0 chainsaw log in `BATTERIES.md` (725 s above 60 A) shows what the pack can deliver in a tool. It does not describe the robot's load, so it is not used here.

The INA237 reads the battery at the board, so the pack contacts, adapter leads and fuse lie between the cells and the reading. With 10–30 mΩ in that loop (our estimate), the cells sit 7–50 mV above the board's per-cell reading when trotting on two packs and 50–140 mV above it at the hot jump peak. That raises the effective cutoff at the cells by the same amount. At walking currents it is worth under 1 % of run time; at the jump peak, up to about 3 %.

## Rest-voltage reasoning against the measured curves

The loaded voltage can be estimated as the rest voltage at the same charge minus current times resistance. The rest voltage comes from the 0.9 A curve plus 0.9 A times the resistance. The resistance is Molicel's 10 s pulse resistance, 13.0 mΩ at mid-charge, rising to 19.7 mΩ at the last plotted point [M-DECK slide 6].

- **Effective resistance falls with current.** At 2000 mAh discharged, the measured curves give 18.4, 16.8, 14.0, 11.5 and 10.2 mΩ at 2.25, 4.5, 10, 20 and 30 A. The low-current values carry cell-to-cell scatter of a few millivolts; the fall at high current is self-heating plus the nonlinear electrode response.
- **The estimate leaves slightly more charge behind than the cells do.** With a constant 13.0 mΩ, the fraction delivered to each cutoff is within 1.4 points of the measurement up to 10 A, and 2.4–4.7 points low at 20–30 A. With the resistance rising toward the end of discharge, as the pulse test shows, it is within 2.4 points at every current.
- **The estimate fails in the cold.** At −20 °C and 4.5 A, the P45B sags about 0.27 V below its 23 °C curve in mid-discharge. Rest-voltage reasoning then puts the 3.0 V trip at a rest voltage of about 3.27 V, leaving about 15 % of the charge. The measured curve leaves 4.7 %. The cell warms itself during the discharge, its resistance falls, and the end of the curve becomes as steep as at room temperature.
- **The estimate also fails at the start of a cold discharge.** At 20 A and −20 °C, the 40T dips to about 3.0 V in its first 0.1 Ah before it warms. At −30 and −40 °C the P45B dips to 2.9–3.4 V at only 4.5 A. A 3.0 V cutoff averaged over 1 s could stop a cold robot as it starts to move.

The table above uses the measured curves throughout. The resistance estimate serves only to check the cell data and to estimate ageing.

How much charge lies below a given rest voltage (P45B, 0.9 A curve): 3.4 V 22 %, 3.3 V 17 %, 3.2 V 13 %, 3.1 V 9.2 %, 3.0 V 6.3 %, 2.9 V 4.1 %, 2.8 V 2.5 %, 2.7 V 1.4 %, 2.6 V 0.6 %.

## Ageing

No maker publishes discharge curves of aged cells, so this section uses the resistance estimate with the pulse resistance doubled. That is a typical end-of-life rise, our assumption, not a source. Under that assumption the fraction delivered to 3.0 V falls by under a point at 3 A, 1.5 points at 8 A and 13 points at 20 A. Ageing therefore widens the gap between cutoffs mainly under heavy load. An aged cell also holds less charge overall, which this fraction does not show.

## Safety and wear

- **Makers' limits.** All three makers give 2.5 V as the discharge cut-off and do not separate a loaded limit from a rest limit. Ampace requires discharge to stop "when the voltage of any Cell in a battery pack is lower than 2.5V" [A-SPEC p. 12, 8.3.2]. Molicel says "Avoid discharge to voltage less than 2.5V per single cell" [M-SPEC p. 9] and allows a lower cut-off only from −20 to −40 °C [M-SPEC p. 3, 11.2]. Samsung gives 2.5 V [S-SPEC 3.8].
- **Loaded 2.5 V is within the makers' own tests.** Each maker rates capacity and cycle life to 2.5 V at high current: Ampace at 30 and 40 A, Molicel at up to 20 A, Samsung at 35 A [A-SPEC 4.12, M-SPEC 5.3, S-SPEC 3.9]. At those currents 2.5 V under load leaves charge in the cell. A loaded 2.5 V cutoff on a healthy, balanced string is therefore inside the rated use.
- **Weak groups.** The core reads the sum of ten series groups. The analysis takes the P45B at 23 °C and gives some groups less capacity than the others, with the same current and resistance. It then finds each weak group's loaded voltage at the moment the string average reaches the cutoff.

  | Weak groups | Average 3.0 V | 2.9 V | 2.8 V | 2.7 V |
  |---|---|---|---|---|
  | One group 2 % weaker, 4.5 A | 2.93 V | 2.79 V | 2.59 V | below 2.5 V |
  | One group 2 % weaker, 10 A | 2.94 V | 2.82 V | 2.67 V | below 2.5 V |
  | One group 5 % weaker, 4.5 A | 2.77 V | below 2.5 V | below 2.5 V | below 2.5 V |
  | One pack (5 groups) 5 % weaker, 4.5 A | 2.91 V | 2.77 V | 2.62 V | below 2.5 V |

  Near the end of discharge the voltage falls so steeply that the string average hides a weak group. The per-pack analog check (P60: 12.52–13.43 V on the lower pack, 2.50–2.69 V per cell) stops a weak pack. No check sees a single weak group inside a pack.
- **Wear.** One study varied only the lower cut-off: a Samsung 35E, an NCA 18650 with a silicon-containing anode, cycled at 0.3 C and 25 °C [BURRELL Fig. 1a, Table II]. After 528 cycles it kept about 91.3 % at a 3.4 V cut-off, 90.6 % at 3.1 V and 87.3 % at 2.5 V; these values were read off the plot. 3.1 V corresponded to 1.5 % charge left, so the last 1.5 % cost 3–4 points of capacity. That cell is a high-energy design at low current, where 2.5 V loaded is close to truly empty. At Tinfox's currents a loaded cutoff trips with more charge left, so the wear penalty should be smaller; no study measured it. Preger et al. found full 0–100 % cycling 5–10 % worse than narrower windows, but that change moves both ends of the window, and the authors mainly blame the 4.2 V top [PREGER].
- **Storage.** After a run to a low cutoff the cells rest near empty. Ampace asks for storage between 3.50 and 3.95 V [A-SPEC p. 11, 8.2.3]; Molicel calls 2.5 V "0 % SOC" and asks for a recharge to 30 % [M-SPEC p. 9].

## Method

1. **Cell curves.** Molicel's characteristics deck draws its 23 °C rate chart and pulse-resistance chart as vector graphics. `digitize_p45b_vector.py` reads every line segment and maps it to mAh and volts with the chart's own gridlines; no pixel reading is involved. The temperature chart is a 1718 × 1200 JPEG. `digitize_p45b_tempmap.py` assigns pixels to curves by colour and takes the median crossing of each target voltage. The 23 °C and −20 °C curves, whose colours JPEG blurs together, were read by eye from 5× crops with a 25 mAh by 0.05 V grid, to about ±15 mAh. The 40T −20 °C curve is a clean blue line, read by colour to about ±0.02 Ah. The 40T 23 °C points at 5 and 20 A were read by eye, because temperature traces of the same colours cross the voltage curves.
2. **Cutoffs.** For each curve, the charge to a cutoff is where the loaded voltage first falls below it after 1500 mAh, which skips the cold start dip. The energy is the integral of voltage over charge to that point.
3. **Robot.** See "The robot's current".
4. **Cross-check.** See "Rest-voltage reasoning against the measured curves".
5. **Sources not used.** Battery Mooch's bench tests discharge to 2.5 V, but the reports are on Patreon and the forum copies refuse automated access. lygte-info's tests stop at 2.8 V, and its 40T test hit its temperature limit at 30 A. A hobby 40 A test of the JP40 reports 4084 mAh to 2.5 V with no usable curve, and its own forum questions its readings.

## Sources

Maker documents (third-party copies of documents the makers mark confidential; read 2026-12-09):
- [A-SPEC] Ampace, Product Specification 21700A, revision A, 2023-06-19, 18 pages: pp. 4–6 (4.1, 4.2, 4.11, 4.12, 4.14, 5.1.2, 5.1.3), p. 11 (8.2.3), p. 12 (8.3.2). https://ch-ampx.com/wp-content/uploads/2026/07/AMPACE-21700-JP40.pdf
- [M-DECK] Molicel, "Molicel INR-21700-P45B 4.5Ah Power cell Characteristics" (PDF of a PowerPoint, created 2023-01-03): slide 3 data sheet, slide 6 pulse resistance, slide 7 rate chart, slides 9–13 cycle life, slide 15 temperature chart. https://cdn.taniey.pl/user_jNpm6aGegA/6491143/I0rFREfJWQcgEVu7geXUyAELIAuo3X-metaUmFwb3J0IHogdGVzdMOzdy5wZGY-.pdf
- [M-SPEC] Molicel (E-One Moli Energy), Cell Specifications of INR-21700-P45B, document INR21700P45B-01, version 0.2: p. 3 (items 8, 11.2), p. 5 (5.2, 5.3), p. 9, p. 13. https://www.kronium.cz/uploads/p45b-datasheet.pdf
- [S-SPEC] Samsung SDI, Specification of Product INR21700-40T, version 0.0 (PDF dated 2018-03-07): 3.8, 3.9, 7.6, 7.9. https://piekarz.pl/pdf/50840
- [S-DECK] Samsung SDI Energy Business Division, "Introduction of New 40T", March 2020: p. 7 rate chart (5–40 A, 23 °C), p. 11 low-temperature discharge (20 A, −20 °C). https://cdn.shopify.com/s/files/1/0481/9678/0183/files/Samsung_Introduction_of_New_40T_v3.pdf

Studies:
- [BURRELL] Burrell et al., J. Electrochem. Soc. 167, 130544 (2020), doi:10.1149/1945-7111/abbce1, Fig. 1a and Table II; accepted manuscript https://eprints.lancs.ac.uk/id/eprint/153172/
- [PREGER] Preger et al., J. Electrochem. Soc. 167, 120532 (2020), doi:10.1149/1945-7111/abae37, Fig. 5f; https://www.osti.gov/pages/biblio/1650174

Repository (ours, claims to check): `electronics/DECISIONS.md` D20 and D96; `electronics/pdn/DECISIONS.md` P60; `electronics/BATTERIES.md`; `electronics/sim/scenarios/REPORT.md` sections 3–5, `motor.py`, `tinfox_scenarios.py`.
