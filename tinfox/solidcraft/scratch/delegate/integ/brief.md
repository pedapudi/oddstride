HARD RULES (read first)
- Work only inside /home/sunil/git/oddstride/tinfox/solidcraft (absolute paths). No git commits or pushes. Never touch Fusion or anything under fusion_native/. Do not edit ../../electronics or AGENTS.md. No sudo; do not kill processes by name. Do not delegate further.
- CAD CLI only through bin/sc. Heavy runs under `ulimit -v 24000000`; at most 8 build workers; the checker on 4 cores (the script already uses taskset).
- Fundamentals, not brute force: report what the checks measure. Never loosen a threshold, skip list or allowable to make something pass. Do not edit parts/, params.json or the checkers; if a part fails to build, stop and report the error.
- One run per check. Do not re-verify numbers recorded by others; cite the file. No design-company brand names in any text.

TASK: the single integration pass of the Tinfox quadruped SolidCraft model, on both frames (B and A). The method is fixed.

Read first (only these): GUIDE.md (skim); in scratch/phase2-notes.txt the lines starting "- ONE-COVER RE-GATE", "- KNEE SLOT INSTALLED", "- FINAL A vs B TABLE MUST INCLUDE" (grep; lines are long); checks/fastcheck-integration.sh; `checks/fastcheck.py --help` (run it directly: its shebang points at the project venv).

State: new leg (narrowed knee slot) and new one-cover body (enclosure with H = 63, head_cradle, lidar_puck, board_stack, upper_tray, deck, a_deck) are installed under real part names. The shared build in build/ is STALE and partly rebuilt. Expected by design: the four tray bolts sit in their deck taps (0.2 mm thread overlap). Anything else is a finding.

Steps
1. Full rebuild: `./build.py --all`, then `./assemble.py --lite all` and the frame A equivalent (`--frame=A`; read the scripts' usage for exact flags).
2. `FRAMES=B checks/fastcheck-integration.sh > scratch/integration/B.log 2>&1`, then the same for A. Once each. This covers static, the 698-pose sweep, leg removal x4, both packs, cover lift, door and panel slides, tool access (hip bolts, deck, cover). If the script's part-name patterns miss the new tray, report it; do not edit the script.
3. Frame A deck-to-bar screw access against the two-tier layout: the frame A `access --holes '^Deck$'` run skips only the cover, so boards and tray stay in. Identify the deck-to-bar screws (scratch/frame_a/gen_parts.py, a_deck holes) and state per screw whether a 4.5 mm straight tool path is clear with the boards and tray installed, with the tray lifted out, and what blocks it if not.
4. For pairs flagged as contact or within 0.1 mm of a limit (other than the tray bolts), confirm natively once with `checks/fastcheck.py compare` as the script header describes.
5. A vs B table items: (a) frame mass per frame from the final builds (B: floor, deck, 2 end frames; A: a_floor, a_deck, a_end_wall_front, a_end_wall_rear, a_stop_block x2, a_rear_block; list parts and quantities; upper_tray separately, common to both); (b) fastener counts per frame from the part hole lists and assemble.py (A was recorded as 24 screws and 7 pieces: confirm or cite); (c) stop-block strength at 590 N contact force: hand calculation from the block's actual section and lever taken from the part geometry; printed PETG-CF allowable 15 MPa with layer direction stated, 6061 as the alternative; show formula and numbers; (d) leg-swap minimum gaps (removal runs) and cover-off result with the closest gap, per frame; (e) fastcheck results per frame.

Outputs: scratch/integration/results.txt (short tables; checker, mesh tolerance, date, what was not run). Append lines starting "- INTEGRATION PASS:" to scratch/phase2-notes.txt.

Final report under 350 words, tables: per frame static overlaps, sweep collisions and minimum gap with pair and pose, removal x4, packs, cover, door, panel, access; frame A deck-to-bar access; items (a)-(e); every new failure with pair name and depth; wall time. Say plainly what failed or was not run.
