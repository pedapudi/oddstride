# Body v10 concept (Neon rounds 1-4)

These are concept studio renders of a slimmer Tinfox body, made after the owner rejected v10 ("really boxy and bulky", "the upside down lidar mount is unwieldy"). Each round is one generator revision and one render set. The renders are in `tinfox/solidcraft/renders/body_v10_concept/round*/`.

| File | Role |
|---|---|
| `gen_v10.py` | Body generator. It writes a SolidCraft command script (`body_v10.json`, the `cap` argument gives the C1 build, and `body_v10_params.json`). Every dimension is derived in its comments. |
| `asm_v10.py` | Places the body with the RS06 legs, packs, end frames and the `layout_belly_top` internals (DL 56.7). |
| `render.sh N` | Regenerates and renders round N under the heavy-job lock (`HEAVY_LOCK`, default `$TMPDIR/tinfox-heavy.lock`). |
| `snap.sh` | Camera presets: studio, side, front, top, under and rear. |
| `BRIEF1.md`, `BRIEF.md`, `FEEDBACK2-4.md` | Briefs per round, with the owner's words. |
| `REPORT.md` | The agent's report for the latest round. |

**Status, 2026-12-06:**
- Round 3 had a flat top at 124.93, set by the L2 eye in the nose. The owner judged it "still way, way too boxy and bulky".
- Round 4 lowers the top to the board limit, derives a real cross-section, and puts the L2 on a neck ahead of the front limbs.
- The chassis ideas in `tinfox/solidcraft/design-notes/chassis-ideas/` (upright PDN2 leading) supersede this generator's internal layout.
- The L2 maker photos used as reference are not kept here. Their sources are listed in `lidars.json`.
