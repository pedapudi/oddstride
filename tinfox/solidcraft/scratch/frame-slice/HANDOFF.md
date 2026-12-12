# Frame-slice handoff: design at a323c13, repository at abdffe4 (2026-12-11)

This note lets another agent continue the Tinfox machined-frame study without the earlier session. Paths are relative to `tinfox/solidcraft/scratch/frame-slice/` unless absolute. Read this note first, then `PROPOSAL.md`, the design record.

## 1. What this study is

This study designs the Tinfox chassis as machined and sheet parts in SolidCraft:
- two 6061 end walls;
- a ⅛-inch floor;
- a one-piece bent ⅛-inch 6061-T6 top;
- two 7075 roll stops with TPU bumper pads;
- four roll cradles, each a 7075 housing and a 6061 retainer carrying the hip-roll motor on two 6810 bearings.

The owner moved frame work from Fusion to SolidCraft on 2026-12-04, for rebuild speed and sculpted parts. Since 2026-12-11 SolidCraft is the source of truth (`AGENTS.md`, "CAD source of truth"); Fusion is a historical reference. The open items below still have to close before parts are ordered.

`PROPOSAL.md` is written for the owner and a third-party reviewer. Every adopted change gets a section that:
- quotes the owner's words;
- gives the numbers, with a "Considered and not adopted" record;
- links to the script and results file.

Superseded text stays in place, with an italic note pointing to its replacement.

## 2. Adopted design, newest first

| Commit | Change | Key numbers |
|---|---|---|
| a323c13 | **Flat housing back on wall bosses.** The cradle housing's whole back is one plane, 5 mm into a clearance pocket in each wall. Each ear has a Ø12.04 × 5.1 mm bore over a Ø12 wall boss (0.1 mm short of the wall face) round its M6. The thread starts at the wall face again, so the M6 stack is back to the pre-pocket one: M6 × 30 class 12.9, Ø12.4 × 8 mm counterbore, 17.2 mm engagement. The 20 mm column land carries the thread, so the inboard thread pads are gone and the tap drill runs through. The walls go back to **⅞-inch** plate. | Boss bearing 146 MPa (1.23× on the 181 MPa screen); boss root 70 / 97 MPa nominal shear / bending; ear ring shear-out 1.51×; twist **1.59°**; walls 249 / 231 g; housings 253 / 279 g (RS06 / RS02) |
| dbc8cdb | **20 mm wall columns.** An inboard land on both walls over \|y\| ≤ 19, \|z\| ≤ 44, R4, replacing the front 2 mm waist land. | Twist 1.82 → 1.56° |
| 7d39362, a46e402, 5a235df, d62d774 | **Rounded flat-key pockets:** R0.5 floors and roots, 0.6 mm breaks, ear pockets 5 mm and stop slot 6 mm deep. Viewers cache-bust. The ear pads are now superseded by the flat back. | Stop margin 1.21× (still current) |
| db50e8d | **Flat keys.** The stop key is the stop's own 12 mm rib over \|z\| ≤ 13 with R6 ends; this is still current. The ear pads are superseded. | |
| d44f86b | **One-piece top.** One bent sheet replaces the deck and spine. | |
| 1db6d7c and earlier | M6 counterbored cradle screws, the TPU stop pad, and others; see `git log` and `PROPOSAL.md`. | |

**Current margins:**
- **M6 screws** at ±25% preload scatter: separation 1.12×, proof 1.17×, thread 1.20×.
- **Withdrawal** (front-right RS06 at −50° roll, 6.6 mm axial pull, then sideways): minimum gaps 1.09 / 1.11 / 1.20 / 2.86 mm. The pull lifts the flat back 1.7 mm clear of the bosses.
- **Roll travel:** 0.47 mm from carrier to housing at +40°.

The owner's margin rule is 10–20% over the analysed worst case, at the physical bound, with no friction credit.

## 3. Owner preferences in this workstream (beyond AGENTS.md and memory)

- **No sharp stress concentrations.**
  - Every inside corner is rounded (R0.5 minimum with the corner-radius 4 mm end mill).
  - Edges get 0.6 mm chamfers, and each chamfer is sized to clear its partner part's round.
  - Avoid knife-edges where a pocket edge meets an outline at a shallow angle.
- **Minimise machined faces and setups.** Prefer the part's own outline as the key.
- **Confirm what the owner means before building.** I misread "flat ears", "lobe" and "letter C" before the owner clarified each one. When a request is geometric, describe the geometry back or render it first ("Show me an image").
- **Answer with renders made from the real CAD, labelled, sent with SendUserFile.** The owner views the 3D models in Chrome:
  - frame: `http://127.0.0.1:8765/` (or :8791);
  - exploded limb: `http://127.0.0.1:8765/limb.html`.

  Both servers run from `view/`. Rebuild the viewers after a geometry change.
- **Hardware:** do not model the square tube; the owner said so on 2026-12-11.
- **Commits:** I commit and push to origin main myself, with no AI or vendor attribution lines. Never delete files; move them to `superseded/` or the scratchpad.

## 4. Code map

Python is `/home/sunil/git/oddstride/tinfox/.venv/bin/python`; run it from this directory. `../../bin/sc` is the SolidCraft 0.55 CLI. Snapshot cameras take radians. `--view right` is the wall's outer face, face on.

| File | Role |
|---|---|
| `sculpt_profiles.py` | Master profiles and recipe edits, plus the design switches:<br>• `FLAT_KEYS = True` (stop key; pad code kept for the record)<br>• `FLAT_BACK = True`<br>• pocket constants: `FLAT_EAR_DEPTH 5`, `FLAT_STOP_DEPTH 6`, `POCKET_FLOOR_R .5`, `KEY_BREAK .6`, `BACK_GAP 1`, `BOSS_D 12`, `BORE_GAP .02`, `BOSS_TOP_DROP .1`<br>• columns: `COLUMN_T 20`, `COLUMN_HALF_Y 19`, `COLUMN_HALF_Z 44`, `COLUMN_R 4`<br>• `WALL_OUTLINE_X = 167.3`<br>Wall insets: `wall_insets()` → `flat_back_pockets()` and `flat_back_outline()`, plus `stop_key`. |
| `cradle_m6.py` | Builds the M6 walls and housings and runs the CAD checks: `walls`, `housings`, `fit`, `withdrawal`, `roll`, `loads`. `DROP`, `BACK` and `CB_DEPTH` set the screw stack. `housing()` copies the housing's `EarSketch` and extrudes it back `BACK` mm for the flat back, then cuts the boss bores. `wall()` adds the column land, moves the M4 taps onto it, and adds thread pads only when the land doesn't cover them. |
| `flat_keys.py` | Analytic screen:<br>• `twist()`: Prandtl finite-difference wall strip, rescaled into the frame model;<br>• `flat_back_cuts()`: the outer-face bands;<br>• `bearing()` → `boss_bearing()` (or `pad_bearing()`);<br>• `cad_check()`: CAD-vs-model removed area, now within 0.2%.<br>`report` writes `flat-keys-results.json` and keeps its hand-recorded `checks` block. |
| `one_piece.py`, `top_one_piece.py`, `top_study.py` | One-piece top and the frame twist reference, 1.84° at commit d44f86b. `current_frame()` reads the M6 wall outline at `WALL_OUTLINE_X`. |
| `sculpt_loads.py`, `joint_loads.py` | Loads, torsion models and the bearing screen. `BEARING_LIMIT` = 0.75 × 241 = 181 MPa; `AL_SHEAR` = 241/√3. |
| `stiffen_study.py` | Tube, channel, gusset and column screen (`stiffen-results.json`). Its `adopted` entry says 1.556°, the columns alone before the flat back. |
| `model.py` | Builds the whole frame and the renders (`frame.png`, `exploded.png`, `wall-stop.png`, …) and `view/frame.glb`, `view/inside-covers.glb`. |
| `limb_view.py` | Exploded-limb viewer parts: `view/limb-parts/`, `view/limb-parts.json`. |
| `check.py`, `bumper_loads.py`, `rs04_study.py`, `thin_sections.py`, `limb_attach.py` | Other checks and studies cited in `PROPOSAL.md`. |

**Rebuild order after a geometry change** (approximate times):
1. `cradle_m6.py walls` (about 2 min), then `housings` (under 1 min).
2. `cradle_m6.py fit` (under 1 min).
3. `withdrawal` (about 6 min), then `roll`, then `loads`. These only print JSON; copy what you need into `flat-keys-results.json` → `checks`, as a323c13 did.
4. `flat_keys.py report` (about 3 min).
5. `model.py`, then `limb_view.py` (about 5 min).
6. Reload the Chrome pages.

**Git:**
- `scratch/` is ignored except for whitelisted files listed in `.gitignore`. Add a new tracked file with `git add -f`, or whitelist it.
- `cad/` (the .sc, .json, .step and .stl files) is never committed.

## 5. Gotchas found in this session

- **The wall has no motor hole.** The 45.5 mm "window" (`frame_window_r`) is the scalloped side edge of the narrow wall around each hip axis at y = ±68. The ears sit at body y ±16.6, z ±25, near the wall's edges.
- **Coordinates:** the housing is built in local coordinates (body y = local y + 68; mating face `hx0` = −76.45 is body x 173.8, the wall's outer face). In body coordinates the wall's outer face is x 173.8 and the land face is 153.8.
- **Section depth.** Any model that takes the plate width from a section near the outer face must section below the pockets, because the flat-back pocket runs out through the wall's sides.
- **The `fit` command reports contacts too.** Seated faces show up as `near` pairs at distance 0.0; only `overlaps` matters.
- **SolidCraft fillet picks** take a point on the edge. Use `tangent_chain: false` for single edges. If a round fails, cut the script at the failing step (`sc run` on a truncated copy of `cad/<part>.json`) and render it.

## 6. Open items

0. **The 6810 bearing pair may be overloaded in the powered stop case. Resolve this first.** An independent review written by another agent on 2026-12-11 (`optimization/REVIEW.md`, "The load path to resolve first"; not committed, not written in this session) applies this study's stop case to the bearing pair. The case is roll +62°, 500 N normal, 300 N horizontal, a 36 N·m drive and the stop at r 47.2. The review finds radial reactions of **6.09 and 10.29 kN** at the 14 mm bearing spacing, against about 6.09 kN static for a generic 6810. I re-ran `optimization/screens.py` on 2026-12-11; it reproduces these numbers exactly from `joint_loads.hard_stop`. The mechanism is sound: the stop reacts 195 N·m of roll torque (foot moment plus the 36 N·m drive) as a 4.1 kN contact force at r 47.2, and with the foot force that leaves 4.7 kN of net transverse force plus a moment for the bearing pair to carry. `PROPOSAL.md` checks ears, stop keys and bosses, but never the bearings. Two things are not yet reviewed: the assumption that the motor's own bearing takes none of the load, and whether ground contact can actually produce this wrench at +62°. The review's direction is to bring the stop contact toward the bearing pair or enlarge its radius, before changing spacing (26–28 mm would be needed otherwise). Keep standard paired sealed bearings (`AGENTS.md`).
1. **The two-boss location is over-constrained.** Each housing has two round Ø12 bosses in two Ø12.04 bores, 50 mm apart, with 0.02 mm a side. That needs the boss pitch and the bore pitch held to about ±0.02 mm, or the housing won't seat. Usual practice is one round locator and one diamond (relieved) or slotted locator. Propose a fit class and a position tolerance, or a slotted second bore, to the owner. The review proposes one round bore and one short obround along the 50 mm boss pitch, with the slot travel derived from the shop's capability.
2. **Tolerance stack, flexible leads, preload verification and repeated impacts** are still open (`PROPOSAL.md`, fit section). The 0.47 mm carrier-to-housing gap at +40° is nominal and needs a tolerance check.
3. **A strip of pocket floor up to about 0.9 mm wide** runs along the wall's waist beside the stop land. It's open to the side and harmless, but untidy. It could be removed by extending the stop land outward wherever the housing barrel doesn't reach.
4. **Boss root:** R0.5 gives about 190 MPa local bending peak against 241 MPa yield. A larger root costs bearing band: R1 gives about 175 MPa bearing, 1.03×.
5. **Lid:** the E-stop bezel collides with the lid. The lid openings have not moved to the one-piece top's switch positions. The review gives the targets: openings at X −9 and +24 mm, first lid screw at +40 mm; check the E-stop with its real head.
6. **The brake-resistor body** is not yet checked; there is a mounting land only.
7. **SolidCraft is the source of truth (2026-12-11).** Manufacturing exports come from these scripts; record the source commit with each export.

## 7. Repository state after the 2026-12-11 tidy

The owner asked for every untracked file to be classified and the useful ones committed. Since then the working tree has no modified tracked files. What a continuing agent needs to know:

- **Source of truth.** SolidCraft (`AGENTS.md`, "CAD source of truth"). Fusion documents, `fusion_native/` audits and the sculpted-proposal generators are historical; their leftover outputs are ignored in `tinfox/.gitignore`. Frame A's laser-cut design is committed in `tinfox/proposals/sculpted/model/frame_a/` with its review `fusion_native/audits/frameA-review.md`.
- **Renders are ignored by default** (`tinfox/solidcraft/.gitignore`: `/renders/**`). Commit a render a document cites with `git add -f`. The same applies here: `frame-slice/.gitignore` is a whitelist, so new PNGs and JSON need `git add -f`.
- **Cited evidence gets committed.** If a tracked note links to a log, JSON or CSV, force-add that exact file; leave the rest of the work folder local. Electronics ignore rules name exact work folders, because smaller `*-checks` and `*-work` folders are tracked by convention; do not replace them with wildcards.
- **Vendor datasheets are not committed** (public repository; vendor copyright). `electronics/DATASHEETS.md` lists each cited datasheet with its source, an Internet Archive snapshot where one exists, its revision and the SHA-256 of the copy read. `electronics/XT30.md` transcribes the XT30 figures and the pad-1-plus polarity rule. **Open: check XT30 polarity with a meter on the first delivered parts** before any board is powered.
- **`electronics/tools/out/logic/post/post.json`** was overwritten after the 2026-12-10 release by a run on the superseded pre-fan-clamp board. It is restored to the released result; the stray run sits beside its board as `superseded/before-deep-stock-fan-clamps-2026-12-10/post/*-rerun-2026-12-10-1525.*`. A confirmation re-solve of the released board did not finish in 15 minutes (41 CPU-minutes), so the released numbers are still the release agent's own.
- **Left for the owner:** `tinfox/design/06-studio-concept.svg`, `tinfox/proposals/compact/analysis/` baselines, `tinfox/solidcraft/superseded/params_rs06.json`, and loose electronics renders and work trees.

## 8. Not mine; leave alone

- **`optimization/`** in this folder (REVIEW.md, three CSVs, screens.py), written 2026-12-11 22:20–22:25 by another agent. Read it; do not commit or edit it without the owner. Its PCB findings (LM5017 feedback ripple, 22 µF polymer cans back into assembly, contact C7429476, brake heat, two-set buy) belong to the electronics workstream.
- **`scratch/HANDOFF.md`** is a separate, older orchestration handoff from 2026-12-04.
- **PID 1303013 / 1303018:** an orphaned Codex sandbox serving the older copy `scratch/frame-slice-limb/view` on port 8796, still alive on 2026-12-11 evening. It's harmless; ask before stopping it, and kill only by PID.
- **Codex quota was below minimum on 2026-12-11**, so this session did all the work itself.

## 9. More detail

The full session transcript is `/home/sunil/.claude/projects/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a.jsonl`. It holds the owner's exact words, the rejected attempts (a window ring, a full-rib slot, flanged laps) and the numbers behind them.
