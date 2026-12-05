# Layout orchestration handoff (2026-12-04 23:40)

Paths: `E` = `/home/sunil/git/oddstride/electronics`, `SP` = `/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad`, `S` = `~/.agents/skills/agent-delegate/scripts`.

## 1. Running jobs

Only one job of mine is running. The other `codex exec` processes on the host (PIDs 2952121, 2999572) belong to the SolidCraft team.

| Job | Agent, model | PID | Id | Works in | Brief | Log | Result |
|---|---|---|---|---|---|---|---|
| Independent layout review of the motor core (pdn), reviewer 2 of 2 | Neon, `gemini-4-neon-high`, via `agy` | agy 2961681 (launch.py 2961383) | conversation id is in `out.json` when it ends | read-only copy `SP/review-neon-b/` | `SP/review-neon-b/BRIEF.md` | `SP/review-neon-b/err.txt`, `quota.log` | `SP/review-neon-b/REVIEW.md` (already written at 23:39; wait for the process to end) and `out.json` |

Resume template (Neon): `cd SP/review-neon-b && $S/launch.py neon --nested --log quota.log -- agy -p "<follow-up>" --conversation <id from out.json> --model gemini-4-neon-high --dangerously-skip-permissions --output-format json --print-timeout 60m > out2.json 2> err2.txt`

Finished Codex sessions that can be resumed (all ran with `-C E -s workspace-write -c sandbox_workspace_write.network_access=true`):

| Session | Id | Model | Folder with brief, logs, reports |
|---|---|---|---|
| Motor core closing passes | `01a244cd-61f9-7cc3-b8e2-d75e491c578d` | gpt-6.2-sol | `SP/codex-pdn-close/` (`brief.md`, `followup*.md`, `report*.md`) |
| Logic circuit changes and layout | `01a244de-1463-7683-bbd3-224824c9bd25` | gpt-6.2-astra | `SP/codex-logic/` (`brief.md`, `followup.md`, `report.md`, `report-2.md`) |
| pdn2 post-layout checks and via fix | `01a244c9-8027-7211-854f-f8c85aeecac7` | gpt-6.2-sol | `SP/codex-pdn2-post/` |
| Review fixes on breakout6 and pdn2, USB4105 trim | `01a244fa-4f45-7f92-8614-35a43bdc393a` | gpt-6.2-sol | `SP/codex-fix-a/` |
| Codex review A (breakout6, pdn2) | `01a244e4-d541-7563-aeb2-fd741223f21a` | gpt-6.2-sol | copy `SP/review-codex-a/` |
| Codex review B (motor core) | `01a24510-df27-7e90-80f9-6b855dabf265` | gpt-6.2-sol | copy `SP/review-codex-b/` |
| Neon review A | conversation `d2b679cc-aaa6-49f3-ad13-0463517a9c21` | gemini-4-neon-high | copy `SP/review-neon-a/` |

Resume template (Codex, run in the background from `E`):
```
cd E && $S/launch.py codex --nested --also claude --log "$D/quota.log" -- codex exec resume <session id> \
  -c sandbox_mode='"workspace-write"' \
  -c 'sandbox_workspace_write.writable_roots=["SP/layout","SP/trayjlc"]' \
  -c sandbox_workspace_write.network_access=true \
  -o "$D/report-N.md" - < "$D/followupN.md" > "$D/codex-N.log" 2>&1
```
Add `-m gpt-6.2-astra` is not needed on resume (the session keeps its model). New launches: `codex exec -C E --add-dir SP/layout -s workspace-write -c sandbox_workspace_write.network_access=true --color never -o "$D/report.md" - < "$D/brief.md"`. A running `codex exec` cannot take a follow-up; stop it by PID and relaunch, or wait and resume. Review copies are made with `rsync -a --exclude .venv --exclude .cache --exclude .work --exclude __pycache__ --exclude build --exclude 'ref*' --exclude reviews E SP/<copy>/`; the review brief templates are `SP/review-brief-a.md` and `SP/review-brief-b.md`.

## 2. Queued follow-ups, not sent

| Follow-up | Covers | Brief | Trigger |
|---|---|---|---|
| Motor core convergence | Compare `E/layout/reviews/review-b-codex.md` with Neon's `SP/review-neon-b/REVIEW.md` (copy it to `E/layout/reviews/review-b-neon.md`); add rows to `E/layout/reviews/CONVERGENCE.csv` | none | Neon review B ends |
| Motor core fix pass | Codex S2: 4.6 mm copper keep-out at every H_MOUNT hole (7 mm hardware overlaps copper at H_MOUNT_1/2/6); add via rows where VBUS and ground vias model 3.65/3.70 A at 60 A and about 6.1 A at 100 A; anything valid from Neon; then DRC, `measure.py`, `post.py` at 60 A once | not written; resume session `01a244cd…` | after convergence |
| Focused re-check of breakout6 and pdn2 | LOOP rule: fixes of valid STOPs get a recheck of what they touched: breakout6 hole keep-outs (4.60 mm), pdn2 thermal vias, e-fuse feeds, USB4105 trim, silk marks, fiducials | not written; resume Neon conversation `d2b679cc…` on a fresh copy, or a new Neon run with `SP/review-brief-a.md` narrowed | any time; mind Neon's 5-hour window |
| Logic routing | 345 opens after the one full custom-router pass; my recommendation is one time-boxed Freerouting bulk run with pairs, power copper, fan-outs and the isolation gap locked (jar: `E/tools/.cache/freerouting/freerouting-2.6.0.jar`; earlier trial command in `E/layout/TOOLS-LOG.md`, 21:15 line). Not started: it contradicts the earlier "drop Freerouting" instruction | not written; resume session `01a244de…` | coordinator or owner decision on the routing tool |
| Logic reviews | Two independent reviews (Neon and Codex) once logic is routed and DRC clean | template `SP/review-brief-a.md` | logic routed |
| Post-layout checks for logic | `post.py` with `E/layout/logic/post-spec.json`, `pair_check.py`, `power_check.py` | in the logic brief | logic routed |
| Manufacturing files, all boards | Gerbers, drills, JLC BOM and CPL, stock recheck (two breakout6 per robot; motor core now 5 FETs; logic part list changed), outline drawings, cost for 2 and 4 sets. `tools/fab.py` reruns `check.py`, whose per-via current screen fails on every board: the exporter needs a defined way to take the `post.py` result as the current evidence | not written | boards reviewed |
| `E/layout/REPORT.md` | The final report the original task asks for; not started | none | all of the above |

## 3. Open owner decisions, with my provisional rulings

| Item | Evidence | Provisional ruling |
|---|---|---|
| Precharge resistor fault pulse (motor core, Codex B8) | 364 W per resistor for 0.25 s against about 30 W on the maker's pulse curve | Circuit-stage question, not layout. Owner to decide; bench: fault-pulse survival |
| Battery-monitor pin pitch (motor core, Codex S1) | U_BAT_MON pin 8 at 58.8 V, 0.20 mm from pins 7 and 9; IPC-2221B asks 0.50 mm uncoated | Not a layout fault (the chip's own pitch). Downgrade to BENCH; local conformal coating is the fix if wanted |
| H_BRK_2 washer (breakout6) | Link pad copper reaches 4.02 mm from the hole centre | Assembly rule: nylon washer or no washer at H_BRK_2. Owner to accept |
| Breakout6 clip spacing | 2.89 mm pad to pad (2.59 mm to the clip body) against 3 mm | Accept, or use an 0805 resistor; puller check on the first board |
| Breakout6 outlet spokes | Three spokes on the positive pads, about 75 A/mm2 at 30 A; rise estimate 26 to 56 K at 25.7 A | BENCH; a fourth spoke needs a footprint change |
| pdn2 H_MOUNT_6 | Moving it beside the USB-C plugs leaves fan header 2 at 45 mm from a screw (rule 40 mm); every plug meets its screw distance now | Leave it; owner to accept the hole pattern |
| pdn2 placement distances | C_ISO12_IN 18.9/27.2 mm, Q_BRICK 8.9 mm, C_ISO12_OUT_C 23.7 mm from the parts they should be beside | BENCH (brick transients). No move |
| pdn2 cooling | 12 V brick 21 W needs a plate or about 300 LFM; USB-C stages model 138 C in still air at 4 W each | Body-side item; board must not run at full load without it |
| pdn2 input capacitor height | 25 mm part sets the cover height; lay-flat or SMD options are 10.5 to 13 mm (unverified parts) | Owner to choose; needs a stock and datasheet lookup |
| pdn2 length | 76 x 142 mm, not 140 | Told to the body team; owner informed |
| Logic board routing tool | See section 2 | Freerouting bulk run, or a larger board |
| Logic: U_ORIN_MON footprint | Pad gaps 0.15 mm against the 0.16 mm rule: the only 6 DRC errors | Needs an owner-approved footprint fix, as for USB4105 |
| Logic: screw holes moved | H3, H5, H7 (from, to, why in `E/layout/logic/NOTES.md`); hole rings under 3 mm at five holes | Owner to accept |
| Logic: notes-fixed rule conflicts | Antenna keep-out, oscillator 22.8 mm (rule 25), regulators near USB pairs, isolation minimum 2.4 mm at the south transition (notes allow 2.6 mm at C_Y_ISO1) | Check the 2.4 mm figure first; the rest are owner items |
| Logic: kept after datasheet checks | External eFuses and FETs on USB ports 1 and 2 (TPS25810 margin 1.0x at 3 A); hub crystals | Kept; recorded as L43, L45 |
| Logic: FDCAN bootloader | ROM uses PB6, the module wires PB13 | Recovery over USB DFU only; owner informed |
| D79 scope in `pdn/verify.py` | Post, cable, copper and shunt-heat checks still use 100 A steady | Owner to say whether 60 A applies to them |
| Core link screws | Two lugs stacked per M5 post need M5 x 10 (or a 15 mm post with M5 x 12); my arithmetic, not bench-checked | Hardware note; BENCH |
| Tinfox lead lengths | D80: every Tinfox lead 0.4 m; rear-right hip estimated 10 mm over | Body-side; not re-estimated |
| Burst check inputs | 2.0 K/W junction to heatsink and 34 J/K heat capacity are assumptions in `pdn/verify.py` | BENCH |

## 4. Acceptance method

- **DRC under the committed rules.** Copy the board and its schematic sheets to a scratch folder, take the project and rule files from git, run KiCad DRC with parity; accept only 0 errors, 0 unconnected, 0 parity. Also check `git diff --stat HEAD -- tools/out/<b>/<b>.kicad_pro tools/out/<b>/<b>.kicad_dru` is empty.
```
cd E && b=pdn && W=SP/layout/$b-check && rm -rf $W && mkdir -p $W
cp tools/out/$b/$b.kicad_pcb tools/out/$b/*.kicad_sch $W/ && cp -r tools/out/$b/lib.pretty tools/out/$b/fp-lib-table $W/
git show 6710c31:electronics/tools/out/$b/$b.kicad_pro > $W/$b.kicad_pro
git show 6710c31:electronics/tools/out/$b/$b.kicad_dru > $W/$b.kicad_dru
cd $W && XDG_CONFIG_HOME=E/tools/.work/config kicad-cli pcb drc --format json --severity-all --schematic-parity --units mm -o drc.json $b.kicad_pcb
```
  Use `HEAD` in place of `6710c31` only after checking the rule files have not changed since. Add `--refill-zones` if fills may be stale.
- **Real-copper checks:** `cd E/tools && <env from tools/README.md> .venv/bin/python post.py ../<board folder> --spec ../layout/<board>/post-spec*.json`. Acceptance: copper rise 20 K or less per high-current net at the rated current (motor core 60 A, D79; breakout6 30 A; pdn2 class currents), vias under 3 A (0.4 mm) and 2 A (0.3 mm), isolation at or above the board's rule. `check.py`'s per-via current screen fails on every board by construction; I report its counts and do not treat them as faults.
- **Circuit scripts:** `python3 verify.py`, `cross_check.py`, `sim.py` in `E/pdn`; `verify.py`, `test_verify.py`, `pair_check.py`, `power_check.py`, `sim_*.py` in `E/logic`; `rules_pdn2.py` in `E/layout/pdn2`; `review.py`, `measure.py` in `E/layout/pdn`. A check is never loosened; a check that names a changed part is rewritten for the new part.
- **Reviews:** two reviewers of different model families, each in its own read-only copy, neither seeing the other. A finding counts only with evidence. I am the arbiter: STOP means cannot work, can damage hardware in normal use, or cannot be built; a claimed STOP that is a settled owner decision, a part's own property or a body-side requirement is downgraded with the reason. Rulings go in `E/layout/reviews/CONVERGENCE.csv`. A valid STOP is fixed and gets a focused recheck.
- **Router budget:** no repeated router runs as a search; fix causes in placement and layer plan, script critical nets, then one run.

## 5. Board state

| Board | Commit | State | Uncommitted |
|---|---|---|---|
| Breakout6 (91 x 69 mm) | `e6d4727` | Routed, DRC 0/0/0 under committed rules, heat 8.0 K at 30 A far outlets, reviewed twice, fixes applied; focused recheck pending | none |
| Motor core, pdn (130 x 116 mm) | `8b58303` | Routed, DRC 0/0/0 under committed rules, 60 A rise 5.3 to 10.4 K, `verify.py` 0 not met; Codex review in, Neon review running; fix pass pending | `layout/reviews/review-b-codex.md` (new) |
| Computer power, pdn2 (76 x 142 mm) | `f1f9e85` | Routed, DRC 0/0/0 under committed rules, 43 filled vias in pads, USB4105 trim done, reviewed twice, fixes applied; focused recheck pending | none |
| Logic (110 x 112 mm) | not committed since `6710c31` | Circuit changes done and verified (`verify.py` 694/694, 382 parts); NOT routed: 345 opens, 7 DRC errors | `logic/*` circuit files, `tools/out/logic/*`, `layout/logic/*` (see `git status`); do not commit as finished |
| Old 163 x 69 breakout | in `6710c31` | Superseded by D77; reference only | none |

Also uncommitted: `CAPABILITIES.md`, `layout/STATUS.md`, this file. I did not edit `CAPABILITIES.md`; a Codex job did (check the diff before committing).

## 6. Half-done or fragile

- `pdn/verify.py` reads `logic/netlist.csv` for the D74 header check. I updated it for GH headers (numeric pads carry the pair, no net on the tabs). It will break again if the logic netlist changes those headers.
- `layout/pdn2/rules_pdn2.py` execs `pdn/verify.py`.
- pdn2 and motor core fixes live in final scripts (`layout/pdn2/finish_pdn2.py`; the pdn scripts named in its NOTES rebuild order). A rebuild that skips them loses the hand copper. `place_pdn2.py` regenerates `positions.csv` without four small part moves; `finish_pdn2.py` re-applies them.
- `layout/pdn2/via-in-pad.csv` must be regenerated (`via_in_pad.py`, run from `tools/`) if pdn2 copper changes.
- The custom router can save a board without its project settings (KiCad defaults: clearance 0, hole clearance 0.25). Codex patched `route.py` (`--open-from`, logged in `TOOLS-LOG.md`); that fix was not replayed. Always re-check DRC under the committed rule files.
- The pdn2 thermal model is two-dimensional: added vias do not change its result.
- Logic `l47-l48-checks/` and `group1-checks/` hold Codex's evidence; `ref*` folders are ignored by git.
- The stock files in `layout/stock/` predate D77, D79 and the logic changes.
- `SP/layout/COMMON-BRIEF.md` is the standing brief the Claude board agents used; its lock rule was amended (single-core jobs under 10 minutes run without the lock).
- Quota at 23:39: Claude 16 % (week), Codex 48 %, Neon about 95 %.

## 7. Job log after handoff

- 23:43 Neon layout review of the motor core (task bsmlajgib): exit 0; report /tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/review-neon-b/REVIEW.md (conversation id in out.json beside it)
