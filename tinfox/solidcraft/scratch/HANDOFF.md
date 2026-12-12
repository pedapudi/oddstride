# Handoff: SolidCraft orchestration, 2026-12-04

Paths are relative to `/home/sunil/git/oddstride/tinfox/solidcraft` (W) unless absolute. `S=~/.agents/skills/agent-delegate/scripts`. `D=W/scratch/delegate`.

## 1. Running jobs (both Codex, detached with nohup; no harness notification of their own)

| | V2 body task | Packs on top |
|---|---|---|
| What | Owner body direction on V2: bay size, cover+belly one form, joint, sections, forward deck extension, breakouts under cover, pdn2 heat | Fourth body study: two 8.0 packs on top, electronics bin-packed below deck |
| Model | gpt-6.2-astra | gpt-6.2-sol |
| PIDs | launcher 2951974 (sh 2951972), codex 2952121 | launcher 2999487 (sh 2999485), codex 2999572 |
| Session id | 01a244e9-e449-7a72-8019-9f3763f894ab (resumed; first run = belly study) | 01a24520-0898-73b2-9095-dc27d7430351 |
| Started | about 23:13 | about 23:36 |
| Brief | `D/belly/followup.md` (first brief `D/belly/brief.md`) | `D/top/brief.md` |
| Log | `D/belly/codex2.log` | `D/top/codex.log` (stopped Astra attempt: `codex-astra-stopped.log`) |
| Report | `D/belly/report2.md` | `D/top/report.md` |
| Quota log | `D/belly/quota.log` | `D/top/quota.log` |
| Writes | `scratch/belly/`, `scratch/body2/` | `scratch/top/` |
| Renders | `renders/body2_studio.png`, `body2_side.png`, `body2_open.png`, `body2_sections.png` (files already exist; may still change) | `renders/top_studio.png`, `top_side.png`, `top_open.png`, `top_sections.png` |
| Caveat | Sized the bay for the 12.0 Ah pack (withdrawn). Needs the 8.0 follow-up | Uses the 8.0 pack from the start |

The log's last line is `exit <code>` when a job ends. The report file is written only at the end.

New job:
```sh
cd W && nohup sh -c "python3 $S/launch.py codex --nested --log $D/<t>/quota.log -- codex exec -C W --add-dir /home/sunil/git/solidcraft -s workspace-write -c sandbox_workspace_write.network_access=true --color never -o $D/<t>/report.md - < $D/<t>/brief.md > $D/<t>/codex.log 2>&1; echo exit \$? >> $D/<t>/codex.log" >/dev/null 2>&1 &
```
Add `-m gpt-6.2-astra` after `codex exec` for Astra. Resume (run from W; no `-C`, `-s`, `--add-dir`):
```sh
cd W && nohup sh -c "python3 $S/launch.py codex --nested --log $D/<t>/quota.log -- codex exec resume <session-id> -c sandbox_mode=workspace-write -c 'sandbox_workspace_write.writable_roots=[\"/home/sunil/git/solidcraft\"]' -c sandbox_workspace_write.network_access=true -o $D/<t>/reportN.md - < $D/<t>/followupN.md > $D/<t>/codexN.log 2>&1; echo exit \$? >> $D/<t>/codexN.log" >/dev/null 2>&1 &
```
`--nested` is needed only because I was a delegated agent. To wait without polling I ran `tail --pid=<launcher pid> -f /dev/null` as a background shell command. My two waiters are still attached to launcher PIDs 2951974 and 2999487; when one fires I only append a line to section 7.

Not mine: another Codex session (resume 01a244de-..., PID 2951698) is running in the repo; it has touched `scratch/layout2/` and `releases/quote-limbs/`.

## 2. Queued follow-ups, not sent

| File | Resumes | Trigger |
|---|---|---|
| `D/belly/followup2.md` | 01a244e9-... on Sol (owner: Sol for this follow-up; add `-m gpt-6.2-sol`) | When the V2 body task reports. Carries: "back" = dorsal top; tube (-Y side beam) as a third breakout home; pack corrected to FORGE 8.0 (keep form work, re-derive what the pack drives) |
| `D/stop/followup.md` | void | Rear-block laser conversion cancelled. Do not send |
| `D/hang/` | session 01a2450c-daa3-77f0-9997-22ea5c671731 | Nothing queued; all three runs reported |

## 3. Open owner decisions and what is held

| Decision | Held pending it |
|---|---|
| Body concept: V2 (packs inside) vs hanging packs vs packs on top; centreline variant failed | Everything below the leg: bay, deck, cover, neck, lidar seat, breakout home, tray, harness |
| Breakout home: under cover (after forward deck extension) vs in the V2 tube vs under the floor vs below deck (packs on top) | One reply to the electronics team (agent `aa08aded1a3e64027`; its last answer: comp power board 76 x 142, asymmetric holes, bolts 8 mm clear; it has NOT been told the one-cover layout was dropped) |
| Frame A vs B, after the belly form and JLCCNC prices | Second shop-file drop (decks), frame A rear deck screw move (approved, to be placed clear of the logic board), frame A/B table final, stop-block choice |
| Stop block: printed web 18.24 MPa at 590 N > 15 MPa; laser plate dropped; frame A keeps CNC blocks from JLCCNC | Part is still the printed/CNC block geometry; material decision = 6061 CNC per owner quotes |
| B end frame sharp inside corner (roll-stop web, 21.9 mm long) needs a radius <= 3 mm | STEP exported as modelled; part not changed |
| Thigh open to iteration; cover/head/hip defect lists only after leg review | No work started |

Not started at all: harness redo (D80 routing), REPORT.md phase 2 section, print package, MuJoCo foot contact update, URDF/MJCF re-export.

## 4. Gates I applied

- Every report: does it state the requirement that sets each value (no search or fit)? Are owner limits met as numbers? What was not built or not run? I opened each render before relaying and said so.
- Body studies: cover height against today (H 0, apex Z 113); ground clearance stand/tuck/sit against 244.2 / 49.0 / 151.1 mm; pack-to-motor clearance >= 2 mm; leads <= 0.4 m and links <= 500 mm as routed paths; lidar scan plane clear (old plane Z 121.5, from the Fusion review only; no field-of-view data in the repo); 1 mm to cover inner surface including board corners under the end shoulders (the failure that sank the one-cover build); mass, pieces, screws against today (frame B 1510.5 g, 28 screws; A 1458.7 g, 24).
- V2 body task specifically: check its one-line reading of "back" (must be the dorsal top); check whether it moved hips (should not be needed: the 8.0 is the pack already modelled, 3.8 mm to motor); bonded web replaced or justified.
- Strength: printed PETG-CF 15 MPa at 2x operating load, layer direction stated; never loosened.
- Pack figures: 134.6 x 86.4 x 88.9 mm, 1.08 kg, published; rail/latch/button dimensions unknown (`design-notes/battery-pack.md`).
- Integration results (H 63 body, still valid below the cover): `scratch/integration/results.txt`; 698 poses, 0 collisions, min gap 1.199 mm on both frames. Must be re-run after any body is installed.

## 5. Conventions

- CLI only through `bin/sc` (`SOLIDCRAFT_CLI`). `./build.py` (8 workers; selected parts or `--all`), `./assemble.py [--lite] [--frame=A] all`, private assemblies with env `TINFOX_ASM_TAG=<tag>`. Fast checker `checks/fastcheck.py` (shebang uses `tinfox/.venv`), full set `FRAMES=B checks/fastcheck-integration.sh`. Heavy runs under `ulimit -v 24000000`.
- Studies build privately in their own scratch folder and never write `parts/`, `frames/`, `build/`, `params.json`. Shared parts are at the accepted "today" state (commit d8f40e9); rollbacks by git. Agents do not commit or push.
- Never touch `fusion_native/`, `/home/sunil/git/oddstride/electronics/` (read-only), `AGENTS.md`, the Isaac Sim install. The Codex sandbox could not read `proposals/sculpted/model/fusion_native/kit/data/joint_range.json`: run `checks/fastcheck.py sweep --frame B|A` yourself (15 s each).
- Keep updated: `scratch/phase2-notes.txt` (every decision and result), `STATUS.md` (milestones only), `design-notes/`. Reports and .md files by Bash heredoc.
- Model rule: Sol by default; Astra only after a Sol run fails on a hard problem. No new Claude workers. Codex floor 10%; last reading 54%.
- One agent owns one part family. Hard rules go first in every brief (folder limits, no git, no Fusion, fundamentals rule, no design-brand names).

## 6. Half-done or fragile

- `scratch/top/` briefly had two writers (Astra for about 80 s, then Sol). One file existed at the switch.
- V2 body task results will be for the 12.0 pack until `followup2.md` is run.
- Renders from Codex sometimes reuse older geometry after a timeout; each report says so. `hang_*.png` four-column versions not viewed by me.
- `releases/quote-frames/`: first drop only. Decks there include the lead slots and stud taps of the first one-cover edit, which no longer match the restored `parts/deck.json` and `a_deck.json` (39 and 33 holes). README, NOTES and TABLE carry the owner quotes. Re-export the decks before anyone quotes them again.
- Obsolete, keep as reference only: `scratch/elec_layout/install/` (tray revision), `scratch/h63_reference/`, V3 in `scratch/cover_opts/`, `scratch/frame_a/stop_plate_candidate.*`, `scratch/layout2/` candidates.
- `parts/harness.json` is the first, invalid harness model.
- `REPORT.md` has phase 1 only; drafts for phase 2 are `scratch/report-phase2-draft.md` and `scratch/report-sections.md`, both predating the hybrid limbs, the functional-layout leg and everything above.

## 7. Job completions after handoff (time, job, exit status, report path)
- 23:50 V2 body task (Astra, session 01a244e9-...): exit 0; report /home/sunil/git/oddstride/tinfox/solidcraft/scratch/delegate/belly/report2.md (3003 bytes). Follow-up followup2.md NOT sent.
- 23:55 Packs-on-top study (Sol, session 01a24520-...): exit 0; report /home/sunil/git/oddstride/tinfox/solidcraft/scratch/delegate/top/report.md (3286 bytes).
