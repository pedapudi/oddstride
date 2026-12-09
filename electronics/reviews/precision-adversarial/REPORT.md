# Adversarial check of the 0.1 % to 1 % resistor moves

This review asks whether any 0.1 % resistor on the motor core (rev B, `core-revb` c7cb883), pdn2 or logic was removed wrongly, or should be added back. Neon's pdn2 and logic proposals are on `onepct-neon` (dc3d606). `calc.py` recomputes every threshold from the datasheets over −40..+85 °C, and `calc.out` holds its output. The basis is:

1 % parts ±1.65 % and 0.1 % parts ±0.26 % (tolerance plus TCR over 65 K); LM4040A ±0.9 %; LM2903B ±4 mV and 50 nA; VBE from onsemi's models ±30 mV, the DMMT5401 pair ±20 mV; gain at least 50 at 1 mA, with the model's shape when cold. Margin is the distance from the worst case to the edge that fails.

## Motor core rev B

| Parts | Window (edge that fails) | Recomputed | Verdict |
|---|---|---|---|
| `R_OV_TOP`+`R_OV_T2` / `R_OV_BOT` (was 0.1 %) | ≥60.1 V, the worst brake peak at a 58.8 V pack (below it, braking latches the motors off). ≤66.7 V (SMDJ60CA) is soft: a cold clamp (≈62 V) conducting first is harmless, as the motors trip at 60 V and the VBAT_PROT ICs take 75 V or more | 61.03–66.42 V | **Correct** |
| same + `R_OV_10S` | 43.0 V (full 10S + 1 V) to 49.4 V (refuse 12S) | 44.81–48.73 V | **Correct** |
| `R_CB_*` + LM4040A (was 0.1 % + ADR02A) | Backup brake: on and release above the highest pack, or it drains the pack | on 59.54–64.80 V, release ≥59.25 V | **Correct** (0.45 V over 58.8 V; rev A 0.36 V) |
| `Q_BK`, `R_BK_E/S/L/HYS` (was 5 × 0.1 %) | Release >0 V (else the pack feeds the brake); trigger plus overshoot ≤60 V at 58.8 V (soft, D34/D115); hysteresis ≥0.29 V hot (chopping rate sets Q_CHOP heat) | trigger 0.696–0.906 V, release ≥0.288 V, hysteresis ≥0.295 V at 85 °C | **Correct**; resistors are ±25 mV of the ±105 mV spread |
| `Q_PR`, `R_PR_*` (was 4 × 0.1 %) | ≥3.0 V is soft (rev A; the physical floor is the standby drop, under 1 V); ≤6 V, the switch-on step under the short trip (`pdn/sim.py`) | 3.16–4.43 V below the pack | **Correct** |
| `R_MID_T` / `R_MID_B` (was 0.1 %) | ≥12.5 V (2.5 V/cell, assumed); ≤15.0 V (a 30 V pair runs, D96); the two-wire stand-in share at 30 V clears the trip | wired 13.46–14.52 V; stand-in margin **+0.077 V**, 0.00 V with the adapter resistors' TCR | **Thin**; adapter 51k → 49.9k gives +0.24/+0.32 V |
| `Q_TOP`/`Q_TOPN`, `R_TOP_*` | as above | wired 12.74–14.59 V; stand-in margin +0.49 V | **Correct** |
| `R_UV_*`, `R_LOOP_*` (always 1 %) | 10S cutoff ≤30.0 V (D96); 13S ≥36.4 V (2.8 V/cell, ours); 12S starts by 42.0 V (ours); 14S start ≥42.0 V | 10S 27.32–**30.40** V; 13S **35.82**–39.99 V, start ≤41.91 V; 14S start ≥42.09 V | **Fails two soft bounds** (finding 5) |
| `R_CW_*`, `R_PCH_SENSE_TOP` | Timers, current limit | set by ±30 % capacitors or the TPS2490's ±32 % | **Correct** |

## pdn2

| Parts | Window | Recomputed | Verdict |
|---|---|---|---|
| `R_BUCK_FB_B` 2k → 1 % (Neon: swap now) | D84: a full 12.5 A release stays under the overvoltage trip, which drops both 12 V outlets | **+0.094 V** (fitted +0.255 V); on `pdn2/verify.py`'s basis with stability terms **−0.228 V** (fitted +0.083 V) | **Thin**: keep 0.1 % (about $3 per order) |
| `R_OVP_OV_B`, `R_STOP_GND` 28k 0.1 % (kept) | ≤14.1 V (LM5146 VCC 14 V absolute via D_GATE_BIAS) | 13.06–13.83 V | **Keep** (agree) |
| Rev B option: VCC clamp + 51k/3.6k + 15k/82k, 150k/27k | D84; held-fault rail on the 12 V loads | **+0.014 V**; held fault 14.46 V | **Reject** |

## logic

| Parts | Window | Recomputed | Verdict |
|---|---|---|---|
| Bank 2: 47k/6.2k 0.1 % → 30k/3.9k 1 % (Neon: swap now) | ≥4.75 V at the port at 3 A (vSafe5V) after the TPS25810's 46 mΩ and 40 mΩ of board; ≤5.5 V | 5.015–5.424 V; **+7 mV** at 3 A, before regulation and ripple | **Wrong**: keep 0.1 % (a best-centred 1 % pair leaves about 20 mV per side) |
| Bank 1: 46.4k/6.2k 0.1 % (as fitted) | Port 1 ≥4.75 V at 3 A; hubs ≤5.25 V | 5.016–5.165 V; port 1 **+8 mV** at 3 A | **Thin today** |
| Move port 1 to bank 2 (Neon: next revision) | Bank 2 ≤10.91 A; a shorted port under the valley limit | 9.01 A; 9.65 A of 11.33 A; port 1 +65 mV | **Sound**, for port 1; frees no type (bank 1 at 20k/2.7k 1 %: +1/+4 mV inside 4.85–5.25 V) |

## Findings ranked by consequence

1. **The logic bank 2 swap is wrong.** At 3 A, ports and the Pi sit 7 mV above 4.75 V, and the margin goes negative with Neon's own 15 mV allowance for regulation and ripple. RT6243B's VFB is guaranteed only at 25 °C. Keep `C326725`.
2. **The pdn2 VCC clamp option is unsound.** It leaves 14 mV between a full-load release and the overvoltage trip. A held fault can put 14.46 V on the fans and the L2. It feeds clamp current into CUT_REF, the overvoltage reference: the LM4040A shifts up to 8 mV between 1 and 15 mA (SNOS633N 5.8). One Extended type is the cheaper choice.
3. **Port 1 is thin as fitted** (+8 mV at 3 A). Moving it to bank 2 fixes this (+65 mV), provided the bank 2 copper to port 1 stays at 40 mΩ or less. Neon's claim that the move removes all five 0.1 % types is wrong, because both banks still need 0.1 %. At most `C861420` goes, if bank 1 takes bank 2's 47k/6.2k pair. That gives 5.073–5.224 V, 26 mV under the CH334R's 5.25 V recommended maximum, which L73 declined; this is the owner's call.
4. **The pdn2 `R_BUCK_FB_B` swap is thin.** Its margin is +0.094 V on a 1.24 V stack (the full-load release model is 0.52 V of it), and it fails pdn2's own verify basis.
5. **The core undervoltage cutoff fails our soft bounds over −40..+85 °C.** P59 requires that basis, but core `verify.py` still checks the cutoff at ±1 % without temperature drift, with the reference at ±0.55 % and 9 mV of offset.
   - **10S:** the cutoff can sit at 30.4 V. A ratio about 3 % lower fixes it: `R_UV_SER` 23.2k (E96; check Basic) gives 26.78–29.79 V. It lowers the 13S leg too, so re-centre `R_UV_14S` with it.
   - **13S:** with 1 % parts the spread (6.1 V) exceeds the 5.6 V between 36.4 V and 42.0 V. 0.1 % on the chain would fit (37.18–38.52 V, start ≤40.37 V), but that needs about four Extended types. The cells are rated to 2.5 V/cell, and the worst case is 2.76 V/cell, so relaxing our 2.8 V/cell is the sound choice.
6. **The weak-pack stand-in margin is thin, and its contract is stale.** At 30 V the stand-in clears the lower trip by +0.077 V; 49.9k fixes it. `CONTRACT.md` still says 47k/82k and a 110 kΩ divider. An adapter built to it trips the upper pack early (−0.13 V at 30 V).
7. **Core `verify.py`'s stand-in check** adds Q_TOPN's base current to the middle node (it loads it) and omits the adapter resistors' TCR.
8. **Stale notes:** the P59 row (0.45–0.62 V trigger, backup above 60 V; rev B has 0.70–0.91 V and 59.5–64.8 V, the safe direction); `Q_PR`'s notes (3.3–4.5 V; the band is 3.13–4.48 V); the rev B report's 14.67 V weak-pack ceiling (the 47k share).
9. **VCHOP** (13.1–15.3 V) seems to omit the zener's temperature coefficient (about +0.08 %/K, typical, unchecked) and its 0.75–2.2 mA current. At 12.5–16 V hysteresis falls to 0.282 V only when cold; hot, where heat binds, it stays ≥0.295 V.

**0.1 % parts to add back:** none on the core. On pdn2 and logic, keep the 2k and the bank 2 47k rather than removing them.

## Open questions

- **Stability terms.** UNI-ROYAL's thick-film sheet (V.3, pp.6–7) allows ±1 % after soldering heat and ±1 % load life at rated power; pdn2's verify counts such a term, the core and logic do not. A further 1 % on the core moves the overvoltage low edge to 59.87 V (under the 60.1 V brake peak) and the backup release to 58.12 V (under a 58.8 V pack); the transistor stages barely move. Pick one basis for all boards (real shifts are usually 0.1–0.2 %, low confidence).
- The 4.75 V at 3 A source limit (Type-C §4.4.2) was not re-read; the Orange Pi's floor is unknown. RT6243B VFB drift with temperature. Bank 2 copper to port 1 after the move.
- DMMT5401 matching at 1 mA: the 2 % match is specified on VBE(sat) at 10 mA (DS30437 Rev. 9-2, note 9); already a bench item.

## Sources

TI SNOS633N (Aug 2025) 5.8 p.12; SLCS005AH (Apr 2025) 5.6 p.7; SNVSB32B (Jun 2021) 7.1–7.5; SLVSCR1C 6.3, 6.5. Diodes DS30437 Rev. 9-2 p.2. onsemi MMBT5401LT1/MMBT5551LT1 models. UNI-ROYAL thick-film sheet V.3 (12 Feb 2019). Richtek DS6243A/B-01 p.10. Repo: `electronics/DECISIONS.md` (D34, D96, D115), `pdn/DECISIONS.md` (P55, P57, P59), `CONTRACT.md`, `logic/DECISIONS.md` L73, the boards' `verify.py`, `core-revb:electronics/sim/circuits/revb/`.
